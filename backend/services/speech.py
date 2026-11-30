from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import struct
import time
from typing import Any
from urllib.parse import urlparse

import httpx
from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger("gramsetu.speech")

CONFIGURATION_URL = "https://meity-auth.ulcacontrib.org/ulca/apis/v0/model/getModelsPipeline"
INFERENCE_URL = "https://dhruva-api.bhashini.gov.in/services/inference/pipeline"
SERVICES = {
    "asr": "ai4bharat/conformer-multilingual-indo_aryan-gpu--t4",
    "tts": "ai4bharat/indic-tts-coqui-indo_aryan-gpu--t4",
    "translation": "ai4bharat/indictrans-v2-all-gpu--t4",
}
TTS_CANDIDATE_SERVICES: dict[str, tuple[str, ...]] = {
    "hi": ("ai4bharat/indic-tts-coqui-indo_aryan-gpu--t4", "ai4bharat/indic-tts-hi-gpu--t4", "Bhashini/IITM/TTS"),
    "mr": ("ai4bharat/indic-tts-coqui-indo_aryan-gpu--t4", "Bhashini/IITM/TTS"),
    "pa": ("ai4bharat/indic-tts-coqui-indo_aryan-gpu--t4", "Bhashini/IITM/TTS"),
    "or": ("ai4bharat/indic-tts-coqui-indo_aryan-gpu--t4", "Bhashini/IITM/TTS"),
    "bn": ("ai4bharat/indic-tts-coqui-indo_aryan-gpu--t4", "Bhashini/IITM/TTS"),
}

_model_cache: dict[str, dict[str, Any]] = {}
_resolved_tts_service: dict[str, str] = {}


def bhashini_configured() -> bool:
    return bool(
        (os.environ.get("BHASHINI_INFERENCE_API_KEY") or "").strip()
        or (
            os.environ.get("BHASHINI_USER_ID")
            and os.environ.get("BHASHINI_API_KEY")
            and os.environ.get("BHASHINI_PIPELINE_ID")
        )
    )


def wispr_configured() -> bool:
    return bool((os.environ.get("WISPR_API_KEY") or "").strip())


def _silent_probe_wav_b64() -> str:
    # Minimal 0.05s 16kHz mono PCM WAV for lightweight ASR endpoint health probe.
    samples = 800
    data_size = samples * 2
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + data_size,
        b"WAVE",
        b"fmt ",
        16,
        1,
        1,
        16000,
        32000,
        2,
        16,
        b"data",
        data_size,
    )
    return base64.b64encode(header + (b"\x00\x00" * samples)).decode("ascii")


_PROBE_TEXT: dict[str, str] = {
    "hi": "नमस्ते",
    "pa": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ",
    "or": "ନମସ୍କାର",
    "bn": "নমস্কার",
    "mr": "नमस्कार",
}


async def check_bhashini_languages(timeout: float = 5.0) -> dict[str, dict[str, bool]]:
    """Probe per-language Bhashini ASR and TTS availability with a short timeout."""
    status: dict[str, dict[str, bool]] = {lang: {"asr": False, "tts": False} for lang in SUPPORTED_SPEECH_LANGS}
    if not bhashini_configured():
        return status

    inference_key = (os.environ.get("BHASHINI_INFERENCE_API_KEY") or "").strip()
    probe_wav = _silent_probe_wav_b64() if inference_key else ""

    async def _probe_one(lang: str, task: str) -> tuple[str, str, bool]:
        try:
            if inference_key:
                candidates = TTS_CANDIDATE_SERVICES.get(lang, (SERVICES["tts"],)) if task == "tts" else (SERVICES[task],)
                async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
                    for service_id in candidates:
                        config: dict[str, Any] = {"language": {"sourceLanguage": lang}, "serviceId": service_id}
                        if task == "tts":
                            config["gender"] = "female"
                            input_data: dict[str, Any] = {"input": [{"source": _PROBE_TEXT.get(lang, "नमस्ते")}]}
                        else:
                            config.update({"audioFormat": "wav", "samplingRate": 16000})
                            input_data = {"audio": [{"audioContent": probe_wav}]}
                        payload: dict[str, Any] = {
                            "pipelineTasks": [{"taskType": task, "config": config}],
                            "inputData": input_data,
                        }
                        res = await client.post(
                            INFERENCE_URL,
                            headers={"Content-Type": "application/json", "Authorization": inference_key},
                            json=payload,
                        )
                        if res.status_code < 400:
                            if task == "tts":
                                _resolved_tts_service[lang] = service_id
                            return lang, task, True
                        logger.warning(
                            "Bhashini probe non-200 lang=%s task=%s service=%s status=%s",
                            lang,
                            task,
                            service_id,
                            res.status_code,
                        )
                return lang, task, False
            cfg = await _request_json(
                CONFIGURATION_URL,
                {"userID": os.environ["BHASHINI_USER_ID"], "ulcaApiKey": os.environ["BHASHINI_API_KEY"]},
                {
                    "pipelineTasks": [{"taskType": task, "config": {"language": {"sourceLanguage": lang}}}],
                    "pipelineRequestConfig": {"pipelineId": os.environ["BHASHINI_PIPELINE_ID"]},
                },
                timeout=timeout,
            )
            entry = next((e for e in cfg.get("pipelineResponseConfig", []) if e.get("taskType") == task), None) or {}
            found = any(m.get("language", {}).get("sourceLanguage") == lang and m.get("serviceId") for m in entry.get("config", []))
            return lang, task, found
        except Exception as exc:
            logger.warning("Bhashini health probe failed lang=%s task=%s err=%s", lang, task, type(exc).__name__)
            return lang, task, False

    checks = [_probe_one(lang, task) for lang in SUPPORTED_SPEECH_LANGS for task in ("asr", "tts")]
    for lang, task, ok in await asyncio.gather(*checks):
        status[lang][task] = ok
    return status


async def _request_json(url: str, headers: dict[str, str], payload: dict[str, Any], timeout: float = 9.0) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
        res = await client.post(url, headers={"Content-Type": "application/json", **headers}, json=payload)
    if res.status_code >= 400:
        raise RuntimeError("Speech service unavailable")
    return res.json()


async def _model_for(task: str, language: dict[str, str]) -> dict[str, Any]:
    inference_key = (os.environ.get("BHASHINI_INFERENCE_API_KEY") or "").strip()
    if inference_key:
        src = language.get("sourceLanguage", "")
        svc = _resolved_tts_service.get(src, SERVICES["tts"]) if task == "tts" else SERVICES[task]
        return {"url": INFERENCE_URL, "headers": {"Authorization": inference_key}, "model": {"serviceId": svc}}

    cache_key = json.dumps([task, language], sort_keys=True)
    cached = _model_cache.get(cache_key)
    if cached and cached["until"] > time.time():
        return cached

    config = await _request_json(
        CONFIGURATION_URL,
        {"userID": os.environ["BHASHINI_USER_ID"], "ulcaApiKey": os.environ["BHASHINI_API_KEY"]},
        {
            "pipelineTasks": [{"taskType": task, "config": {"language": language}}],
            "pipelineRequestConfig": {"pipelineId": os.environ["BHASHINI_PIPELINE_ID"]},
        },
    )
    task_entry = next((entry for entry in config.get("pipelineResponseConfig", []) if entry.get("taskType") == task), None) or {}
    model = next(
        (
            entry
            for entry in task_entry.get("config", [])
            if entry.get("language", {}).get("sourceLanguage") == language["sourceLanguage"]
            and (not language.get("targetLanguage") or entry.get("language", {}).get("targetLanguage") == language["targetLanguage"])
        ),
        None,
    )
    service = config.get("pipelineInferenceAPIEndPoint") or {}
    callback_url = service.get("callbackUrl") or ""
    parsed = urlparse(callback_url)
    api_key_obj = service.get("inferenceApiKey") or {}
    if parsed.scheme != "https" or not (model or {}).get("serviceId") or not api_key_obj.get("value"):
        raise RuntimeError("Model unavailable")
    info = {
        "url": callback_url,
        "headers": {api_key_obj["name"]: api_key_obj["value"]},
        "model": model,
        "until": time.time() + 120,
    }
    _model_cache[cache_key] = info
    return info


async def infer(task: str, language: dict[str, str], input_data: dict[str, Any], audio_settings: dict[str, Any] | None = None) -> dict[str, Any]:
    if audio_settings is None:
        audio_settings = {"audioFormat": "wav", "samplingRate": 16000}
    info = await _model_for(task, language)
    config: dict[str, Any] = {"language": language, "serviceId": info["model"]["serviceId"]}
    if task == "tts":
        voices = info["model"].get("supportedVoices") or ["female"]
        config["gender"] = str(voices[0]).lower()
    if task == "asr":
        config.update(audio_settings)
    data = await _request_json(info["url"], info["headers"], {"pipelineTasks": [{"taskType": task, "config": config}], "inputData": input_data})
    out = next((entry for entry in data.get("pipelineResponse", []) if entry.get("taskType") == task), None)
    if not out:
        raise RuntimeError("Empty inference")
    return out


async def transcribe_note(raw_bytes: bytes, lang: str, mime_type: str) -> str:
    if not bhashini_configured():
        raise RuntimeError("Speech service unavailable")
    fmt = {"audio/ogg": "ogg", "audio/wav": "wav", "audio/mpeg": "mp3"}[mime_type]
    out = await infer(
        "asr",
        {"sourceLanguage": lang},
        {"audio": [{"audioContent": base64.b64encode(raw_bytes).decode("ascii")}]},
        {"audioFormat": fmt},
    )
    text = (out.get("output") or [{}])[0].get("source", "").strip()
    if not text or len(text) > 1200:
        raise RuntimeError("Could not transcribe this note")
    return text


def _is_canonical_16khz_mono_wav(wav: bytes) -> bool:
    if len(wav) <= 44:
        return False
    if wav[0:4] != b"RIFF" or wav[8:16] != b"WAVEfmt " or wav[36:40] != b"data":
        return False
    audio_format, channels = struct.unpack_from("<HH", wav, 20)
    sample_rate = struct.unpack_from("<I", wav, 24)[0]
    bits_per_sample = struct.unpack_from("<H", wav, 34)[0]
    data_size = struct.unpack_from("<I", wav, 40)[0]
    return audio_format == 1 and channels == 1 and sample_rate == 16000 and bits_per_sample == 16 and data_size == len(wav) - 44


async def _read_json_body(request: Request, limit: int = 1_600_000) -> dict[str, Any]:
    body = await request.body()
    if len(body) > limit:
        raise ValueError("Input too large")
    return json.loads(body.decode("utf-8"))


SUPPORTED_SPEECH_LANGS = ("hi", "mr", "pa", "or", "bn")


async def _wispr_dictation(request: Request) -> JSONResponse:
    key = (os.environ.get("WISPR_API_KEY") or "").strip()
    if not key:
        return JSONResponse({"error": "Wispr Flow API key is not configured."}, status_code=503)
    try:
        data = await _read_json_body(request)
    except Exception:
        return JSONResponse({"error": "Invalid dictation request."}, status_code=400)

    if data.get("lang") not in SUPPORTED_SPEECH_LANGS or data.get("workspace") not in ("helper", "officer", "claim"):
        return JSONResponse({"error": "Choose a supported dictation language and workspace."}, status_code=400)

    audio_b64 = data.get("audio")
    try:
        wav = base64.b64decode(audio_b64, validate=True) if isinstance(audio_b64, str) else b""
    except Exception:
        wav = b""
    if not _is_canonical_16khz_mono_wav(wav):
        return JSONResponse({"error": "A 16 kHz mono WAV recording is required."}, status_code=400)

    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=False) as client:
            response = await client.post(
                "https://platform-api.wisprflow.ai/api/v1/dash/api",
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
                json={
                    "audio": audio_b64,
                    "language": [data["lang"], "en"],
                    "context": {
                        "app": {"name": "GramSetu", "type": "other" if data["workspace"] == "officer" else "ai"},
                        "dictionary_context": ["GramSetu", "कपास", "कापूस", "सफेद मक्खी", "पांढरी माशी", "गेहूँ", "गहू", "खेड", "सोनगाँव", "बारिश", "पाऊस", "एकड़", "एकर"],
                    },
                },
            )
        if response.status_code >= 400:
            errors = {
                401: "Wispr Flow rejected the server API key.",
                403: "This API key does not have Wispr Flow dictation access.",
                429: "Wispr Flow has reached its usage limit. Try again later.",
            }
            status = 429 if response.status_code == 429 else 502
            return JSONResponse({"error": errors.get(response.status_code, "Wispr Flow could not transcribe this recording.")}, status_code=status)

        text = response.json().get("text")
        if not isinstance(text, str) or not text.strip():
            return JSONResponse({"error": "Wispr Flow heard no speech. Try dictating again."}, status_code=422)
        return JSONResponse({"text": text.strip()}, status_code=200)
    except Exception as exc:
        logger.warning("Wispr dictation failed: %s", type(exc).__name__)
        return JSONResponse({"error": "Wispr Flow is unavailable. Try again or enter the text yourself."}, status_code=502)


async def handle_voice(request: Request, task: str) -> JSONResponse:
    if task == "status" and request.method == "GET":
        return JSONResponse({"bhashini": bhashini_configured(), "wispr": wispr_configured()}, status_code=200)
    if task == "wispr" and request.method == "POST":
        return await _wispr_dictation(request)
    if request.method != "POST" or task not in ("asr", "tts", "translate"):
        return JSONResponse({"error": "Unknown voice endpoint"}, status_code=404)
    if not bhashini_configured():
        return JSONResponse({"error": "Bhashini is not configured"}, status_code=503)

    try:
        body = await _read_json_body(request)
    except Exception:
        return JSONResponse({"error": "Invalid request"}, status_code=400)

    lang = body.get("lang")
    if lang not in SUPPORTED_SPEECH_LANGS:
        return JSONResponse({"error": "Choose a supported Indian language"}, status_code=400)
    language = {"sourceLanguage": lang}

    try:
        if task == "asr":
            audio = body.get("audio")
            if not isinstance(audio, str) or not audio.startswith("UklG") or len(audio) > 1_550_000:
                return JSONResponse({"error": "16 kHz mono WAV audio required"}, status_code=400)
            out = await infer("asr", language, {"audio": [{"audioContent": audio}]})
            text = (out.get("output") or [{}])[0].get("source", "").strip()
            if not text:
                raise RuntimeError("Empty transcription")
            normalized = ""
            if lang == "mr":
                try:
                    nmt = await infer("translation", {**language, "targetLanguage": "hi"}, {"input": [{"source": text}]})
                    normalized = (nmt.get("output") or [{}])[0].get("target", "")
                except Exception:
                    pass
            return JSONResponse({"text": text, "normalized": normalized}, status_code=200)

        text_val = body.get("text")
        if not isinstance(text_val, str) or not text_val.strip() or len(text_val) > 1400:
            return JSONResponse({"error": "A short utterance is required"}, status_code=400)
        input_data = {"input": [{"source": text_val}]}
        if task == "tts":
            out = await infer("tts", language, input_data)
            audio_out = (out.get("audio") or [{}])[0].get("audioContent")
            if not audio_out:
                raise RuntimeError("Empty audio")
            return JSONResponse({"audio": audio_out}, status_code=200)

        target = body.get("target")
        if target not in SUPPORTED_SPEECH_LANGS:
            return JSONResponse({"error": "Unsupported target"}, status_code=400)
        out = await infer("translation", {**language, "targetLanguage": target}, input_data)
        translated = (out.get("output") or [{}])[0].get("target")
        if not translated:
            raise RuntimeError("Empty translation")
        return JSONResponse({"text": translated}, status_code=200)
    except Exception as exc:
        _model_cache.clear()
        logger.warning("Bhashini %s failed for lang=%s: %s", task, lang, type(exc).__name__)
        return JSONResponse({"error": "Bhashini could not complete this request"}, status_code=502)


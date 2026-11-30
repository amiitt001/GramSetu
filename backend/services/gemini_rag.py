from __future__ import annotations

import asyncio
import json
import logging
import os
import re
from typing import Any

from ..engines.knowledge_base import (
    APPROVED_ADVISORIES,
    APPROVED_DISEASES,
    MANDI_PRICES,
    crop_health,
    get_advisory,
    irrigation_advisor,
    mandi_price,
    sanitize_for_tts,
)

logger = logging.getLogger("gramsetu.gemini")

LANG_NAMES = {
    "hi": "Hindi (Devanagari script)",
    "pa": "Punjabi (Gurmukhi script)",
    "or": "Odia (Odia script)",
    "bn": "Bengali (Bengali script)",
    "mr": "Marathi (Devanagari script)",
}


def gemini_configured() -> bool:
    return bool((os.environ.get("GEMINI_API_KEY") or "").strip())


GEMINI_TIMEOUT_SECONDS = 4.0

KVK_FALLBACK_COPY = {
    "hi": "इस सवाल का पक्का जवाब मेरे पास अभी नहीं है। कृपया सही जानकारी के लिए अपने नज़दीकी कृषि विज्ञान केंद्र से संपर्क करें।",
    "pa": "ਇਸ ਸਵਾਲ ਦਾ ਪੱਕਾ ਜਵਾਬ ਮੇਰੇ ਕੋਲ ਹੁਣੇ ਨਹੀਂ ਹੈ। ਸਹੀ ਜਾਣਕਾਰੀ ਲਈ ਕਿਰਪਾ ਕਰਕੇ ਆਪਣੇ ਨੇੜਲੇ ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਨਾਲ ਸੰਪਰਕ ਕਰੋ।",
    "or": "ଏହି ପ୍ରଶ୍ନର ସଠିକ ଉତ୍ତର ମୋ ପାଖରେ ଏବେ ନାହିଁ। ଦୟାକରି ସଠିକ ତଥ୍ୟ ପାଇଁ ଆପଣଙ୍କ ନିକଟସ୍ଥ କୃଷି ବିଜ୍ଞାନ କେନ୍ଦ୍ର ସହ ଯୋଗାଯୋଗ କରନ୍ତୁ।",
    "bn": "এই প্রশ্নের নিশ্চিত উত্তর আমার কাছে এখন নেই। সঠিক তথ্যের জন্য অনুগ্রহ করে আপনার কাছের কৃষি বিজ্ঞান কেন্দ্রের সাথে যোগাযোগ করুন।",
    "mr": "या प्रश्नाचे अचूक उत्तर माझ्याकडे सध्या नाही. योग्य माहितीसाठी कृपया तुमच्या जवळच्या कृषी विज्ञान केंद्राशी संपर्क साधा.",
}

_FALLBACK_CROP_PATTERNS = (
    ("Wheat", re.compile(r"\b(?:wheat|gehu|gehoon|kanak|gahu|gahama|gom)\b|गेह[ूँू]|गहू|ਕਣਕ|ଗହମ|গম", re.I)),
    ("Cotton", re.compile(r"\b(?:cotton|kapas|kapus|narma|narme|tula)\b|कपास|कापूस|ਨਰਮਾ|ਕਪਾਹ|କପା|তুলা|তুলো", re.I)),
    ("Soybean", re.compile(r"\b(?:soybean|soya)\b|सोयाबीन|ਸੋਇਆਬੀਨ|ସୋୟାବିନ|সয়াবিন", re.I)),
    ("Rice", re.compile(r"\b(?:rice|paddy|dhan|dhaan|chawal|bhat|dhana)\b|धान|चावल|भात|ਝੋਨਾ|ଧାନ|ধান", re.I)),
)


def kvk_fallback_reply(lang: str = "hi") -> dict[str, Any]:
    target_lang = lang if lang in KVK_FALLBACK_COPY else "hi"
    return {
        "tool": "kvk_fallback",
        "escalateToKvk": True,
        "spoken": sanitize_for_tts(KVK_FALLBACK_COPY[target_lang]),
        "kbVerified": True,
    }


def deterministic_kb_fallback(query: str, lang: str = "hi", crop: str = "", location: str = "") -> dict[str, Any]:
    target_lang = lang if lang in KVK_FALLBACK_COPY else "hi"
    resolved_crop = crop
    if not resolved_crop:
        for cid, pat in _FALLBACK_CROP_PATTERNS:
            if pat.search(query):
                resolved_crop = cid
                break

    for disease in APPROVED_DISEASES:
        if (not resolved_crop or resolved_crop in disease["crops"]) and disease["keywords"].search(query):
            return crop_health(resolved_crop, query, lang=target_lang)

    if resolved_crop:
        if re.search(r"mandi|bhav|price|rate|मंडी|भाव|ਮੰਡੀ|ਭਾਅ|ମଣ୍ଡି|ଦର|মান্ডি|দর", query, re.I):
            return mandi_price(resolved_crop, location, lang=target_lang)
        if re.search(r"paani|pani|sinchai|water|पानी|पाणी|सिंच|ਪਾਣੀ|ପାଣି|পানি", query, re.I):
            return irrigation_advisor(resolved_crop, location, lang=target_lang)
        if resolved_crop in APPROVED_ADVISORIES:
            return get_advisory(resolved_crop, location, lang=target_lang)

    return kvk_fallback_reply(target_lang)


async def grounded_reply(
    query: str,
    lang: str = "hi",
    crop: str = "",
    location: str = "",
    *,
    timeout: float = GEMINI_TIMEOUT_SECONDS,
) -> dict[str, Any] | None:
    """Query Gemini asynchronously, strictly grounded in the approved KB with a hard timeout."""
    api_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key or not query.strip():
        return None
    try:
        from google import genai
    except ImportError:
        return deterministic_kb_fallback(query, lang=lang, crop=crop, location=location)

    kb_context = {
        "advisories": APPROVED_ADVISORIES.get(crop) if crop in APPROVED_ADVISORIES else APPROVED_ADVISORIES,
        "diseases": [
            {"id": d["id"], "crops": d["crops"], "name": d["name"].get(lang, d["name"]["hi"]), "what_to_do": d["what_to_do"].get(lang, d["what_to_do"]["hi"]), "when_to_do": d["when_to_do"].get(lang, d["when_to_do"]["hi"])}
            for d in APPROVED_DISEASES
        ],
        "mandi_prices": {
            k: {
                "market": v["market"].get(lang, v["market"]["hi"]) if isinstance(v["market"], dict) else v["market"],
                "price": v["words"].get(lang, v["words"]["hi"]),
            }
            for k, v in MANDI_PRICES.items()
        },
    }

    system_prompt = (
        "You are GramSetu, a warm voice assistant for Indian farmers. "
        f"Reply ONLY in {LANG_NAMES.get(lang, 'Hindi (Devanagari script)')}. "
        "Keep it to 2-3 short spoken sentences for text-to-speech. "
        "No markdown, no bullet points, no emojis, no symbols, no digits (write numbers in words). "
        "Answer ONLY from the APPROVED_KB JSON below (advisories, diseases, and mandi prices). "
        "ONLY use pesticide, fungicide, or fertiliser doses present in APPROVED_KB. Never invent a dose. "
        "If the answer is not in APPROVED_KB or if the crop issue is serious, say you do not have confirmed information and advise contacting the nearest Krishi Vigyan Kendra (KVK). "
        "If the topic is outside farming, government schemes, or mandi prices, politely redirect back to farming.\n"
        f"APPROVED_KB: {json.dumps(kb_context, ensure_ascii=False)}"
    )
    user_prompt = f"Farmer crop: {crop or 'unknown'}, village/location: {location or 'unknown'}. Question: {query}"

    try:
        client = genai.Client(api_key=api_key)
        model = os.environ.get("GEMINI_MODEL") or "gemini-2.5-flash"
        prompt = f"{system_prompt}\n\n{user_prompt}"
        aio_models = getattr(getattr(client, "aio", None), "models", None)
        if aio_models is not None and hasattr(aio_models, "generate_content"):
            coro = aio_models.generate_content(model=model, contents=prompt)
        else:
            coro = asyncio.to_thread(client.models.generate_content, model=model, contents=prompt)
        resp = await asyncio.wait_for(coro, timeout=timeout)
        text = sanitize_for_tts(getattr(resp, "text", "") or "", lang=lang)
        if not text:
            return deterministic_kb_fallback(query, lang=lang, crop=crop, location=location)
        return {"tool": "gemini_kb_rag", "spoken": text, "kbVerified": True}
    except Exception as exc:
        logger.warning("Gemini grounded reply fallback triggered: %s", type(exc).__name__)
        return deterministic_kb_fallback(query, lang=lang, crop=crop, location=location)


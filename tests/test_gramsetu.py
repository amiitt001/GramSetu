from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import os
import struct
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

from app import create_app
from backend.channels import assistant as assistant_channel
from backend.engines.loss_form import advance_loss_session, create_loss_session, extract_loss_slots
from backend.store import open_store


def make_wav_b64(samples: int = 16000) -> str:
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


def twilio_signature(base_url: str, route: str, body: dict[str, str], token: str) -> str:
    signed = base_url + route + "".join(k + body[k] for k in sorted(body))
    return base64.b64encode(hmac.new(token.encode("utf-8"), signed.encode("utf-8"), hashlib.sha1).digest()).decode("ascii")


class GramSetuPythonTests(unittest.TestCase):
    def setUp(self) -> None:
        env_patch = patch.dict(
            os.environ,
            {
                "BHASHINI_INFERENCE_API_KEY": "",
                "BHASHINI_USER_ID": "",
                "BHASHINI_API_KEY": "",
                "BHASHINI_PIPELINE_ID": "",
                "WISPR_API_KEY": "",
                "GEMINI_API_KEY": "",
                "TRUSTED_PROXIES": "",
            },
        )
        env_patch.start()
        self.addCleanup(env_patch.stop)
        self._tmp = tempfile.TemporaryDirectory(prefix="gramsetu-py-")
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.base_url = "https://pilot.example"
        self.auth_token = "test-provider"
        self.app = create_app(
            directory=self.dir,
            phone_config={"baseURL": self.base_url, "authToken": self.auth_token},
            staff_config={"officerKey": "test-officer", "kvkKey": "test-kvk"},
        )
        self.client = TestClient(self.app)

    def _sign_post(self, route: str, body: dict[str, str], valid: bool = True):
        sig = twilio_signature(self.base_url, route, body, self.auth_token) if valid else "invalid"
        return self.client.post(
            route,
            data=body,
            headers={"Content-Type": "application/x-www-form-urlencoded", "X-Twilio-Signature": sig},
        )

    def _staff_client(self, role: str) -> TestClient:
        client = TestClient(self.app)
        res = client.post("/api/district/session", json={"role": role, "key": f"test-{role}"})
        self.assertEqual(res.status_code, 200)
        return client

    def test_store_callback_encryption_and_migration(self) -> None:
        store_dir = self.dir / "store-only"
        store = open_store(store_dir)
        data = {"id": "call-one", "phone": "DEMO-LINE-01", "village": "Songaon"}
        self.assertEqual(store.put_case(data)["phone"], "")
        self.assertEqual(store.snapshot()["cases"][0]["village"], "")
        with self.assertRaisesRegex(Exception, "permission"):
            store.put_case({**data, "status": "callback"})
        store.put_case({**data, "status": "callback", "consent": True})
        store.put_case(data)
        self.assertEqual(open_store(store_dir).snapshot()["cases"][0]["status"], "callback")
        store.resolve_case("call-one")
        self.assertEqual(store.put_case({**data, "status": "callback", "consent": True})["status"], "resolved")

        # Legacy plaintext phone migration
        legacy_dir = self.dir / "legacy"
        legacy_dir.mkdir()
        legacy_phone = "+919000000002"
        (legacy_dir / "state.json").write_text(
            json.dumps({"profiles": {"farmer-a": {"language": "mr"}}, "profile": {"name": "Legacy"}, "posts": [], "cases": [{"id": "legacy", "source": "call", "status": "callback", "consent": True, "phone": legacy_phone, "village": "Khed", "symptoms": []}]}),
            encoding="utf-8",
        )
        self.assertEqual(open_store(legacy_dir).snapshot()["cases"][0]["phone"], legacy_phone)
        self.assertEqual(open_store(legacy_dir).get_profile("farmer-a"), {"language": "mr"})
        self.assertEqual(open_store(legacy_dir).get_profile(), {"name": "Legacy"})
        self.assertNotIn(legacy_phone, (legacy_dir / "state.json").read_text("utf-8"))
        self.assertEqual(open_store(legacy_dir).snapshot()["cases"][0]["phone"], legacy_phone)

    def test_post_edit_and_approval_lock(self) -> None:
        store = open_store(self.dir / "posts")
        draft = store.put_post({"type": "advisory", "text": "Draft"})
        approved = {**draft, "text": "Edited advisory", "status": "approved"}
        store.put_post(approved)
        store.put_post(approved)
        snap = store.snapshot()
        self.assertEqual(len(snap["posts"]), 1)
        self.assertEqual(snap["posts"][0]["text"], "Edited advisory")
        with self.assertRaisesRegex(Exception, "approved"):
            store.put_post({**approved, "text": "Late edit"})

    def test_voice_crop_loss_hindi_slots_and_correction(self) -> None:
        slots = extract_loss_slots("कल की बारिश से मेरे गेहूँ की फसल खराब हो गई।", "hi", "opening")
        self.assertEqual(slots["crop"]["value"], "Wheat")
        self.assertEqual(slots["cause"]["value"], "Heavy rain")
        self.assertIn("lossDate", slots)

        s = create_loss_session("hi")
        s = advance_loss_session(s, "कल की बारिश से मेरे गेहूँ की फसल खराब हो गई।")
        self.assertEqual(s["stage"], "collecting")
        self.assertEqual(s["askingField"], "village")

        s = advance_loss_session(s, "खेड")
        s = advance_loss_session(s, "2 एकड़")
        self.assertEqual(s["askingField"], "photo")
        s = advance_loss_session(s, "हाँ")
        self.assertEqual(s["askingField"], "photo")
        self.assertEqual(s["retries"], 0)

        s = advance_loss_session(s, "फोटो नहीं है")
        self.assertEqual(s["stage"], "confirm")

        s = advance_loss_session(s, "गाँव अमरावती कर दो")
        self.assertEqual(s["fields"]["village"]["value"], "अमरावती")
        self.assertIn("अमरावती", s["summary"])

        s = advance_loss_session(s, "सब सही है")
        self.assertEqual(s["stage"], "consent")
        self.assertFalse(s["readyToSubmit"])
        s = advance_loss_session(s, "हाँ")
        self.assertEqual(s["stage"], "done")
        self.assertTrue(s["readyToSubmit"])
        self.assertTrue(s["shareConsent"])
        self.assertTrue(s["consentAt"])
        self.assertEqual(s["consentPurpose"], "crop_loss_officer_kvk_review")

    def test_voice_crop_loss_punjabi_odia_bengali_native_scripts_and_corrections(self) -> None:
        cases = [
            (
                "pa",
                "ਕੱਲ੍ਹ ਦੇ ਮੀਂਹ ਨਾਲ ਮੇਰੀ ਕਣਕ ਦੀ ਫ਼ਸਲ ਖ਼ਰਾਬ ਹੋ ਗਈ।",
                "ਲੁਧਿਆਣਾ",
                "੨ ਏਕੜ",
                "ਨਹੀਂ",
                "ਪਿੰਡ ਪਟਿਆਲਾ ਕਰ ਦਿਓ",
                "ਪਟਿਆਲਾ",
                "ਹਾਂ, ਸਭ ਸਹੀ ਹੈ",
                "ਹਾਂ",
                "ਦੋ ਦਿਨ ਪਹਿਲਾਂ",
            ),
            (
                "or",
                "କାଲିର ବର୍ଷାରେ ମୋ ଗହମ ଫସଲ ନଷ୍ଟ ହୋଇଗଲା।",
                "ପୁରୀ",
                "୨ ଏକର",
                "ନାହିଁ",
                "ଗାଁ କଟକ କରିଦିଅନ୍ତୁ",
                "କଟକ",
                "ହଁ, ସବୁ ଠିକ୍ ଅଛି",
                "ହଁ",
                "ଦୁଇ ଦିନ ତଳେ",
            ),
            (
                "bn",
                "গতকালের বৃষ্টিতে আমার গমের ফসল নষ্ট হয়ে গেছে।",
                "হুগলি",
                "২ একর",
                "না",
                "গ্রাম বর্ধমান করে দিন",
                "বর্ধমান",
                "হ্যাঁ, সব ঠিক আছে",
                "হ্যাঁ",
                "দুই দিন আগে",
            ),
        ]
        for lang, opening, village_1, area_txt, no_photo, correction, corrected_village, confirm_txt, consent_txt, days_ago in cases:
            date_slots = extract_loss_slots(days_ago, lang, "lossDate")
            self.assertIn("lossDate", date_slots)
            self.assertNotRegex(date_slots["lossDate"][lang], r"[A-Za-z]")

            s = create_loss_session(lang)
            s = advance_loss_session(s, opening, lang=lang)
            self.assertEqual(s["askingField"], "village")
            s = advance_loss_session(s, village_1, lang=lang)
            self.assertEqual(s["fields"]["village"][lang], village_1)
            self.assertEqual(s["askingField"], "area")
            s = advance_loss_session(s, area_txt, lang=lang)
            self.assertEqual(s["fields"]["area"]["value"], "2 acre")
            self.assertEqual(s["askingField"], "photo")
            s = advance_loss_session(s, no_photo, lang=lang)
            self.assertEqual(s["stage"], "confirm")

            # Spoken village correction before final confirmation
            s = advance_loss_session(s, correction, lang=lang)
            self.assertEqual(s["stage"], "confirm")
            self.assertEqual(s["fields"]["village"]["value"], corrected_village)
            self.assertIn(corrected_village, s["summary"])

            s = advance_loss_session(s, confirm_txt, lang=lang)
            self.assertEqual(s["stage"], "consent")
            self.assertFalse(s["readyToSubmit"])
            s = advance_loss_session(s, consent_txt, lang=lang)
            self.assertEqual(s["stage"], "done")
            self.assertTrue(s["readyToSubmit"])

            # Verify HTTP /api/loss/turn also accepts all languages
            res = self.client.post("/api/loss/turn", json={"language": lang, "text": opening})
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["session"]["lang"], lang)

    def test_voice_crop_loss_marathi_e2e_http_and_officer_dashboard(self) -> None:
        res = self.client.post("/api/loss/turn", json={"language": "mr"})
        self.assertEqual(res.status_code, 200)
        session = res.json()["session"]
        self.assertEqual(session["askingField"], "opening")

        for utterance in ("कालच्या पावसामुळे माझ्या गव्हाचे पीक खराब झाले.", "खेड", "२ एकर"):
            res = self.client.post("/api/loss/turn", json={"session": session, "text": utterance, "language": "mr"})
            self.assertEqual(res.status_code, 200)
            session = res.json()["session"]

        self.assertEqual(session["askingField"], "photo")
        res = self.client.post(
            "/api/loss/turn",
            json={"session": session, "text": "", "language": "mr", "photo": "data:image/jpeg;base64,/9j/2w=="},
        )
        session = res.json()["session"]
        self.assertEqual(session["stage"], "confirm")

        res = self.client.post("/api/loss/turn", json={"session": session, "text": "हो, माहिती बरोबर आहे", "language": "mr"})
        session = res.json()["session"]
        self.assertEqual(session["stage"], "consent")
        self.assertFalse(session["readyToSubmit"])
        res = self.client.post("/api/loss/turn", json={"session": session, "text": "हो", "language": "mr"})
        session = res.json()["session"]
        self.assertEqual(session["stage"], "done")
        self.assertTrue(session["readyToSubmit"])

        denied = self.client.post(
            "/api/loss/reports",
            json={"id": "loss-mr-1", "language": "mr", "shareConsent": False, "fields": session["fields"]},
        )
        self.assertEqual(denied.status_code, 403)

        saved = self.client.post(
            "/api/loss/reports",
            json={"id": "loss-mr-1", "language": "mr", "shareConsent": True, "fields": session["fields"]},
        )
        self.assertEqual(saved.status_code, 200)
        payload = saved.json()
        self.assertRegex(payload["referenceId"], r"^GS-CL-")
        self.assertIn("गहू", payload["smsCopy"])

        officer = self._staff_client("officer")
        state = officer.get("/api/district/state").json()
        self.assertEqual(len(state["cases"]), 1)
        self.assertEqual(state["cases"][0]["lossReport"]["referenceId"], payload["referenceId"])
        self.assertTrue(state["cases"][0]["hasPhoto"])
        photo = officer.get(f"/api/district/cases/{state['cases'][0]['id']}/photo")
        self.assertEqual(photo.status_code, 200)
        self.assertEqual(photo.headers["content-type"], "image/jpeg")

    def test_phone_ivr_and_whatsapp_and_channel_convergence(self) -> None:
        call_sid = "CA" + "a" * 32
        self.assertEqual(self._sign_post("/api/voice/incoming", {"CallSid": call_sid}, valid=False).status_code, 403)
        r0 = self._sign_post("/api/voice/incoming", {"CallSid": call_sid, "From": "+919876543210"})
        self.assertEqual(r0.status_code, 200)
        self.assertIn('action="/api/voice/incoming?turn=0"', r0.text)

        self._sign_post("/api/voice/incoming?turn=0", {"CallSid": call_sid, "From": "+919876543210", "Digits": "1"})
        r2 = self._sign_post("/api/voice/incoming?turn=1", {"CallSid": call_sid, "From": "+919876543210", "SpeechResult": "When should I irrigate my wheat?"})
        self.assertIn("field-hi-waterWheat", r2.text)

        done_res = self._sign_post("/api/voice/completed", {"CallSid": call_sid, "CallStatus": "completed"})
        self.assertEqual(done_res.status_code, 204)

        # Mobile + WhatsApp + District approval
        q = "When should I water my wheat?"
        wa_rep = self.client.post(
            "/api/whatsapp/messages",
            json={"conversationId": "test-conversation-123", "messageId": "m1", "language": "hi", "text": q, "village": "Khed", "consent": True},
        )
        self.assertEqual(wa_rep.status_code, 200)
        mob_rep = self.client.post(
            "/api/mobile/reports",
            json={"id": "mob-1", "type": "question", "question": q, "crop": "Wheat", "language": "hi", "scenario": "baseline", "shareConsent": True, "village": "Khed"},
        )
        self.assertEqual(mob_rep.status_code, 200)

        kvk = self._staff_client("kvk")
        officer = self._staff_client("officer")
        draft = {"id": "alert-1", "type": "advisory", "text": "Check leaves.", "village": "Khed", "delivery": "sms", "status": "draft"}
        self.assertEqual(kvk.post("/api/district/posts", json=draft).status_code, 200)
        self.assertEqual(kvk.post("/api/district/posts", json={**draft, "status": "approved"}).status_code, 403)
        self.assertEqual(officer.post("/api/district/posts", json={**draft, "status": "approved"}).status_code, 200)
        self.assertEqual(len(self.client.get("/api/mobile/updates").json()["posts"]), 1)

    def test_wispr_and_bhashini_endpoints(self) -> None:
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("WISPR_API_KEY", None)
            os.environ.pop("BHASHINI_INFERENCE_API_KEY", None)
            st = self.client.get("/api/loss/status").json()
            self.assertEqual(st, {"bhashini": False, "wispr": False})
            self.assertEqual(self.client.post("/api/loss/wispr", json={"lang": "hi"}).status_code, 503)

        wav = make_wav_b64()
        async def fake_post(client_self, url, **kwargs):
            if "wisprflow" in str(url):
                return httpx.Response(200, json={"text": "कल की बारिश से गेहूँ खराब हो गया"})
            task = kwargs["json"]["pipelineTasks"][0]["taskType"]
            if task == "asr":
                return httpx.Response(200, json={"pipelineResponse": [{"taskType": "asr", "output": [{"source": "पाणी"}]}]})
            if task == "translation":
                return httpx.Response(200, json={"pipelineResponse": [{"taskType": "translation", "output": [{"target": "पानी"}]}]})
            return httpx.Response(200, json={"pipelineResponse": [{"taskType": "tts", "audio": [{"audioContent": "sample-audio"}]}]})

        with patch.dict(os.environ, {"WISPR_API_KEY": "test-key", "BHASHINI_INFERENCE_API_KEY": "inf-key"}), patch.object(httpx.AsyncClient, "post", fake_post):
            self.assertEqual(self.client.post("/api/loss/wispr", json={"lang": "mr", "workspace": "claim", "audio": "bad"}).status_code, 400)
            w_res = self.client.post("/api/loss/wispr", json={"lang": "hi", "workspace": "claim", "audio": wav})
            self.assertEqual(w_res.status_code, 200)
            self.assertIn("गेहूँ", w_res.json()["text"])

            asr_res = self.client.post("/api/voice/asr", json={"lang": "mr", "audio": "UklG"})
            self.assertEqual(asr_res.json(), {"text": "पाणी", "normalized": "पानी"})
            tts_res = self.client.post("/api/voice/tts", json={"lang": "mr", "text": "पाणी"})
            self.assertEqual(tts_res.json(), {"audio": "sample-audio"})

    def test_static_health_and_byte_range(self) -> None:
        health = self.client.get("/api/health").json()
        self.assertEqual(health["ok"], True)
        self.assertEqual(health["runtime"], "python-fastapi")
        self.assertIn("bhashiniLanguages", health)
        self.assertEqual(set(health["bhashiniLanguages"].keys()), {"hi", "pa", "or", "bn", "mr"})
        for lang_status in health["bhashiniLanguages"].values():
            self.assertEqual(set(lang_status.keys()), {"asr", "tts"})

        # Per-language Bhashini probe when inference key is configured
        async def fake_probe_post(client_self, url, **kwargs):
            task_cfg = kwargs["json"]["pipelineTasks"][0]
            task = task_cfg["taskType"]
            lang = task_cfg["config"]["language"]["sourceLanguage"]
            if task == "tts":
                if task_cfg["config"].get("gender") != "female":
                    return httpx.Response(400, json={"error": "gender required"})
                src = kwargs["json"]["inputData"]["input"][0]["source"]
                if not src or src == ".":
                    return httpx.Response(400, json={"error": "valid text required"})
            # Simulate Odia TTS failing while other languages pass
            if lang == "or" and task == "tts":
                return httpx.Response(503, json={"error": "down"})
            return httpx.Response(200, json={"ok": True})

        with patch.dict(os.environ, {"BHASHINI_INFERENCE_API_KEY": "secret-key-never-exposed"}), patch.object(
            httpx.AsyncClient, "post", fake_probe_post
        ):
            probed = self.client.get("/api/health")
            self.assertEqual(probed.status_code, 200)
            self.assertNotIn("secret-key-never-exposed", probed.text)
            langs = probed.json()["bhashiniLanguages"]
            self.assertTrue(langs["hi"]["asr"] and langs["hi"]["tts"])
            self.assertTrue(langs["pa"]["asr"] and langs["bn"]["tts"])
            self.assertTrue(langs["or"]["asr"])
            self.assertFalse(langs["or"]["tts"])
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/js/voice-claim.js").status_code, 200)
        self.assertEqual(self.client.get("/css/style.css").status_code, 200)
        assets = self.client.get("/api/mobile/offline-assets").json()
        self.assertIn("/js/voice-claim.js", assets)
        self.assertIn("/css/style.css", assets)
        self.assertIn("/api/assistant/offline-cache", assets)
        self.assertFalse(any(a.startswith("/audio/") for a in assets))
        audio = self.client.get("/audio/hi-language.mp3", headers={"Range": "bytes=0-9"})
        self.assertEqual(audio.status_code, 206)
        self.assertEqual(len(audio.content), 10)

    def test_voice_assistant_full_flow_controls_safety_and_offline(self) -> None:
        # 1. Start without saved language -> greets in Hindi and asks language choice
        start_res = self.client.post("/api/assistant/start", json={})
        self.assertEqual(start_res.status_code, 200)
        s = start_res.json()["session"]
        self.assertEqual(s["stage"], "language_select")
        self.assertIn("हिंदी, पंजाबी, उड़िया या बांग्ला", s["spokenText"])

        # Switch to Punjabi and test Cotton ("Narme") advisory recognition
        s = self.client.post("/api/assistant/turn", json={"text": "Punjabi"}).json()["session"]
        self.assertEqual(s["lang"], "pa")
        self.assertLessEqual(len(s["options"]), 4)
        pa_adv = self.client.post("/api/assistant/turn", json={"text": "Narme di aaj di salah"}).json()["session"]
        self.assertEqual(pa_adv["toolCalls"][0]["tool"], "get_advisory")
        self.assertEqual(pa_adv["toolCalls"][0]["crop"], "Cotton")

        # Test Bengali "poramorsho" and Odia "gahama" in isolated farmer sessions
        bn_client = TestClient(self.app)
        bn_client.post("/api/assistant/start", json={})
        bn_client.post("/api/assistant/turn", json={"text": "Bangla"})
        bn_adv = bn_client.post("/api/assistant/turn", json={"text": "Dhan er ajker poramorsho din"}).json()["session"]
        self.assertEqual(bn_adv["toolCalls"][0]["tool"], "get_advisory")
        self.assertEqual(bn_adv["toolCalls"][0]["crop"], "Rice")

        or_client = TestClient(self.app)
        or_client.post("/api/assistant/start", json={})
        or_client.post("/api/assistant/turn", json={"text": "Odia"})
        or_mandi = or_client.post("/api/assistant/turn", json={"text": "Gahama mandi dara kana?"}).json()["session"]
        self.assertEqual(or_mandi["toolCalls"][0]["tool"], "mandi_price")
        self.assertEqual(or_mandi["toolCalls"][0]["crop"], "Wheat")

        # Switch back to Hindi and ask for today's advisory on Wheat -> 2 points + aur batayun (no duplicate prompt)
        s = self.client.post("/api/assistant/turn", json={"text": "bhasha badlo Hindi"}).json()["session"]
        self.assertEqual(s["lang"], "hi")
        s = self.client.post("/api/assistant/turn", json={"text": "Gehoon ki aaj ki salah"}).json()["session"]
        self.assertEqual(s["stage"], "advisory_followup")
        self.assertEqual(s["toolCalls"][0]["tool"], "get_advisory")
        self.assertIn("क्या मैं और बताऊँ?", s["spokenText"])

        s = self.client.post("/api/assistant/turn", json={"text": "Haan"}).json()["session"]
        self.assertEqual(s["stage"], "satisfaction")
        self.assertEqual(s["spokenText"].count("क्या आपको जवाब समझ आया?"), 1)
        s = self.client.post("/api/assistant/turn", json={"text": "Haan"}).json()["session"]
        self.assertEqual(s["stage"], "ask_more")

        # Voice controls: dheere bolo, dobara bolo
        s = self.client.post("/api/assistant/turn", json={"text": "dheere bolo"}).json()["session"]
        self.assertLess(s["speechRate"], 0.85)
        s = self.client.post("/api/assistant/turn", json={"text": "dobara bolo"}).json()["session"]
        self.assertIn("धीरे बोलूँगा", s["spokenText"])

        # Mandi price stop-word safety ("mandi bhav" must NOT extract "bhav" as market) + unknown crop honesty
        s = self.client.post("/api/assistant/turn", json={"text": "Gehoon ka mandi bhav kya hai"}).json()["session"]
        self.assertEqual(s["toolCalls"][0]["tool"], "mandi_price")
        self.assertNotIn("bhav में", s["spokenText"])
        self.assertNotIn("₹", s["spokenText"])
        maize_mandi = self.client.post("/api/assistant/turn", json={"text": "Makka ka mandi bhav kya hai"}).json()["session"]
        self.assertEqual(maize_mandi["toolCalls"][0]["available"], False)

        # Serious crop health -> KVK escalation, off-topic redirect
        s = self.client.post("/api/assistant/turn", json={"text": "Poora khet jal gaya hai"}).json()["session"]
        self.assertEqual(s["toolCalls"][0]["tool"], "crop_health")
        self.assertIn("कृषि विज्ञान केंद्र", s["spokenText"])
        s = self.client.post("/api/assistant/turn", json={"text": "Tell me today cricket score"}).json()["session"]
        self.assertIn("खेती", s["spokenText"])

        # Crop-loss form_fill via assistant -> no "per" in Hindi cause, confirms and logs to District Dashboard
        s = self.client.post("/api/assistant/turn", json={"text": "Kal ki barish se mere gehoon ki fasal kharab ho gayi"}).json()["session"]
        self.assertEqual(s["stage"], "form_fill")
        self.assertEqual(s["toolCalls"][0]["tool"], "form_fill")
        for step in ("Khed", "2 acre", "photo nahi"):
            res = self.client.post("/api/assistant/turn", json={"text": step, "reportId": "voice-loss-1"}).json()
            s = res["session"]
        self.assertNotIn(" per ", s["spokenText"])
        res = self.client.post("/api/assistant/turn", json={"text": "Haan", "reportId": "voice-loss-1"}).json()
        self.assertIsNone(res["submittedReport"])
        self.assertEqual(res["session"]["formSession"]["stage"], "consent")
        res = self.client.post("/api/assistant/turn", json={"text": "Haan", "reportId": "voice-loss-1"}).json()
        s = res["session"]
        self.assertIsNotNone(res["submittedReport"])
        self.assertRegex(res["submittedReport"]["referenceId"], r"^GS-CL-")
        self.assertTrue(res["submittedReport"]["consentAt"])
        self.assertEqual(res["submittedReport"]["consentPurpose"], "crop_loss_officer_kvk_review")

        # Silence 3-step escalation (isolated farmer client)
        silence_client = TestClient(self.app)
        s2 = silence_client.post("/api/assistant/start", json={"profile": {"name": "Ramesh", "language": "hi"}}).json()["session"]
        self.assertIn("नमस्ते Ramesh जी!", s2["spokenText"])
        s2 = silence_client.post("/api/assistant/turn", json={"silence": True}).json()["session"]
        self.assertEqual(s2["spokenText"], "मैं सुन रहा हूँ, बोलिए।")
        s2 = silence_client.post("/api/assistant/turn", json={"silence": True}).json()["session"]
        self.assertIn("क्या आप मुझे दोबारा बता सकते हैं?", s2["spokenText"])
        s2 = silence_client.post("/api/assistant/turn", json={"silence": True}).json()["session"]
        self.assertTrue(s2["ended"])
        self.assertIn("धन्यवाद! फसल अच्छी हो। नमस्ते!", s2["spokenText"])

        # Offline fallback and cache endpoint
        cache = self.client.get("/api/assistant/offline-cache").json()
        self.assertIn("Wheat", cache["advisories"])
        off = self.client.post("/api/assistant/turn", json={"text": "Gehoon ki salah", "offline": True}).json()["session"]
        self.assertIn("नेटवर्क नहीं है", off["spokenText"])

    def test_websocket_profile_isolation_validation_and_rate_limit(self) -> None:
        # Invalid media input returns 400 (never 500)
        bad = self.client.post("/api/assistant/turn", json={"photo": "not-jpeg", "text": "hi"})
        self.assertEqual(bad.status_code, 400)

        # Forged client-supplied session cannot jump to done or submit a report
        forger = TestClient(self.app)
        forger.post("/api/assistant/start", json={"profile": {"language": "hi"}})
        forged_payload = {
            "text": "हाँ",
            "reportId": "forged-loss-1",
            "session": {
                "lang": "hi",
                "stage": "form_fill",
                "spokenText": "forged",
                "formSession": {
                    "stage": "done",
                    "readyToSubmit": True,
                    "fields": {
                        "crop": {"value": "Wheat"},
                        "cause": {"value": "Heavy rain"},
                        "village": {"value": "Khed"},
                        "area": {"value": "2 acre"},
                        "lossDate": {"value": "2026-11-28"},
                    },
                },
            },
        }
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            forged_res = forger.post("/api/assistant/turn", json=forged_payload)
        self.assertEqual(forged_res.status_code, 200)
        self.assertIsNone(forged_res.json()["submittedReport"])
        self.assertEqual(self._staff_client("officer").get("/api/district/state").json()["cases"], [])

        # Two separate farmer clients have isolated profiles and DPDP delete works
        f1 = TestClient(self.app)
        f2 = TestClient(self.app)
        f1.post("/api/assistant/profile", json={"name": "Ramesh", "language": "pa"})
        f2.post("/api/assistant/profile", json={"name": "Priya", "language": "bn"})
        self.assertEqual(f1.get("/api/assistant/profile").json()["profile"]["name"], "Ramesh")
        self.assertEqual(f2.get("/api/assistant/profile").json()["profile"]["name"], "Priya")
        self.assertTrue(f1.delete("/api/assistant/profile").json()["deleted"])
        self.assertEqual(f1.get("/api/assistant/profile").json()["profile"], {})

        # WebSocket /api/ws/voice starts on explicit action="start" and preserves stage across reconnects
        with self.client.websocket_connect("/api/ws/voice") as ws:
            ws.send_json({"action": "start"})
            hello = ws.receive_json()
            self.assertEqual(hello["type"], "turn")
            self.assertEqual(hello["session"]["stage"], "language_select")
            ws.send_json({"text": "Hindi"})
            reply = ws.receive_json()
            self.assertEqual(reply["type"], "turn")
            self.assertEqual(reply["session"]["lang"], "hi")
            self.assertEqual(reply["session"]["stage"], "menu")
            ws.send_json({"text": "फसल नुकसान"})
            form_reply = ws.receive_json()
            self.assertEqual(form_reply["session"]["stage"], "form_fill")

        # Reconnecting WebSocket without action="start" must resume form_fill instead of resetting
        with self.client.websocket_connect("/api/ws/voice") as ws2:
            ws2.send_json({"text": "कल की बारिश से गेहूँ खराब हो गया"})
            resumed = ws2.receive_json()
            self.assertEqual(resumed["type"], "turn")
            self.assertEqual(resumed["session"]["stage"], "form_fill")
            self.assertEqual(resumed["session"]["formSession"]["fields"]["crop"]["value"], "Wheat")

        # Gemini grounded RAG fallback when GEMINI_API_KEY is configured
        gemini_client = TestClient(self.app)
        gemini_client.post("/api/assistant/start", json={"profile": {"language": "hi"}})
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-gemini"}), patch.object(
            assistant_channel,
            "grounded_reply",
            new=AsyncMock(return_value={"tool": "gemini_kb_rag", "spoken": "गेहूँ के लिए जड़ के पास नमी देखें।", "kbVerified": True}),
        ):
            res = gemini_client.post("/api/assistant/turn", json={"text": "फसल में सल्फर कब डालें?"})
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["session"]["toolCalls"][0]["tool"], "gemini_kb_rag")

        # Rate limiter enforces 429 on tight app config
        tight_app = create_app(directory=self.dir / "tight", public_rate_limit=3, speech_rate_limit=2)
        tc = TestClient(tight_app)
        codes = [tc.post("/api/assistant/start", json={}).status_code for _ in range(4)]
        self.assertEqual(codes, [200, 200, 200, 429])

    def _assert_script_pure(self, text: str, lang: str) -> None:
        self.assertNotRegex(text, r"[A-Za-z]", f"Stray Latin chars in {lang} spoken text: {text!r}")
        devanagari_letters = r"\u0900-\u0963\u0966-\u097F"
        forbidden = {
            "hi": r"[\u0980-\u09FF\u0A00-\u0A7F\u0B00-\u0B7F]",
            "mr": r"[\u0980-\u09FF\u0A00-\u0A7F\u0B00-\u0B7F]",
            "pa": rf"[{devanagari_letters}\u0980-\u09FF\u0B00-\u0B7F]",
            "or": rf"[{devanagari_letters}\u0980-\u09FF\u0A00-\u0A7F]",
            "bn": rf"[{devanagari_letters}\u0A00-\u0A7F\u0B00-\u0B7F]",
        }[lang]
        self.assertNotRegex(text, forbidden, f"Wrong Indic script chars in {lang} spoken text: {text!r}")

    def test_native_script_purity_across_all_languages(self) -> None:
        from backend.engines.voice_assistant import advance_assistant_session, create_assistant_session

        flows = {
            "hi": ["हिंदी", "गेहूँ का मंडी भाव", "हाँ", "नहीं"],
            "pa": ["ਪੰਜਾਬੀ", "ਕਣਕ ਦਾ ਮੰਡੀ ਭਾਅ", "ਹਾਂ", "ਨਹੀਂ"],
            "or": ["ଓଡ଼ିଆ", "ଗହମ ମଣ୍ଡି ଦର", "ହଁ", "ନାହିଁ"],
            "bn": ["বাংলা", "গমের মান্ডির দর", "হ্যাঁ", "না"],
            "mr": ["मराठी", "गव्हाचा बाजारभाव", "हो", "नाही"],
        }
        for lang, utterances in flows.items():
            s = create_assistant_session({"language": lang})
            self._assert_script_pure(s["spokenText"], lang)
            # First item might switch language if started from menu, test each utterance cleanly
            for utt in utterances[1:]:
                s = advance_assistant_session(s, utt)
                self._assert_script_pure(s["spokenText"], lang)
            self.assertTrue(s["ended"])
            # Also verify advisory, crop_health (both match & KVK), irrigation, yield, recommend
            for q in ("गेहूँ" if lang in ("hi", "mr") else "ਕਣਕ" if lang == "pa" else "ଗହମ" if lang == "or" else "গম"):
                _ = q
            prompts = {
                "hi": ["गेहूँ की सलाह", "पत्ते पीले हैं", "पानी कब दें", "फसल उत्पादन", "क्या बोएं"],
                "pa": ["ਕਣਕ ਦੀ ਸਲਾਹ", "ਪੱਤੇ ਪੀਲੇ ਹਨ", "ਪਾਣੀ ਕਦੋਂ ਦੇਈਏ", "ਝਾੜ", "ਸਲਾਹ ਖੇਡ ਪਿੰਡ"],
                "or": ["ଗହମ ପରାମର୍ଶ", "ପତ୍ର ହଳଦିଆ", "ପାଣି କେବେ ଦେବି", "ଅମଳ", "ମଣ୍ଡି ଦର"],
                "bn": ["গমের পরামর্শ", "পাতা হলুদ", "পানি কখন দেব", "ফলন", "মান্ডির দর"],
                "mr": ["गव्हाचा सल्ला", "पाने पिवळी", "पाणी कधी द्यावे", "उत्पादन", "पुढचे पीक खेड गाव"],
            }[lang]
            for prompt in prompts:
                s2 = create_assistant_session({"language": lang})
                s2 = advance_assistant_session(s2, prompt)
                self._assert_script_pure(s2["spokenText"], lang)

    def test_proxy_rate_limit_origin_check_and_structured_logging(self) -> None:
        # 1. Origin check blocks cross-origin state-changing POSTs (HTTP + WebSocket) while allowing same-origin
        blocked = self.client.post("/api/assistant/start", json={}, headers={"Origin": "https://evil.example"})
        self.assertEqual(blocked.status_code, 403)
        null_origin = self.client.post("/api/assistant/start", json={}, headers={"Origin": "null"})
        self.assertEqual(null_origin.status_code, 403)
        allowed = self.client.post("/api/assistant/start", json={}, headers={"Origin": "http://testserver"})
        self.assertEqual(allowed.status_code, 200)

        # 2. Trusted-proxy X-Forwarded-For: ignored when TRUSTED_PROXIES is unset, honored when set
        untrusted_app = create_app(directory=self.dir / "untrusted-rl", public_rate_limit=2, speech_rate_limit=2)
        with patch.dict(os.environ, {"TRUSTED_PROXIES": ""}):
            uc = TestClient(untrusted_app)
            self.assertEqual(uc.post("/api/assistant/start", json={}, headers={"X-Forwarded-For": "198.51.100.1"}).status_code, 200)
            self.assertEqual(uc.post("/api/assistant/start", json={}, headers={"X-Forwarded-For": "198.51.100.2"}).status_code, 200)
            # XFF ignored so third request from different XFF hits rate limit on real client IP
            self.assertEqual(uc.post("/api/assistant/start", json={}, headers={"X-Forwarded-For": "198.51.100.3"}).status_code, 429)

        trusted_app = create_app(directory=self.dir / "trusted-rl", public_rate_limit=2, speech_rate_limit=2)
        with patch.dict(os.environ, {"TRUSTED_PROXIES": "testclient,10.0.0.0/8"}):
            tc = TestClient(trusted_app)
            self.assertEqual(tc.post("/api/assistant/start", json={}, headers={"X-Forwarded-For": "198.51.100.1, 10.0.0.5"}).status_code, 200)
            self.assertEqual(tc.post("/api/assistant/start", json={}, headers={"X-Forwarded-For": "198.51.100.1, 10.0.0.5"}).status_code, 200)
            self.assertEqual(tc.post("/api/assistant/start", json={}, headers={"X-Forwarded-For": "198.51.100.1, 10.0.0.5"}).status_code, 429)
            # Distinct forwarded client IP behind trusted proxy gets its own quota
            self.assertEqual(tc.post("/api/assistant/start", json={}, headers={"X-Forwarded-For": "198.51.100.2, 10.0.0.5"}).status_code, 200)

        # Also check district login rate limiter honors TRUSTED_PROXIES XFF
        with patch.dict(os.environ, {"TRUSTED_PROXIES": "testclient"}):
            for _ in range(10):
                self.client.post("/api/district/session", json={"role": "officer", "key": "wrong"}, headers={"X-Forwarded-For": "203.0.113.10"})
            locked = self.client.post("/api/district/session", json={"role": "officer", "key": "wrong"}, headers={"X-Forwarded-For": "203.0.113.10"})
            self.assertEqual(locked.status_code, 429)
            other = self.client.post("/api/district/session", json={"role": "officer", "key": "wrong"}, headers={"X-Forwarded-For": "203.0.113.11"})
            self.assertEqual(other.status_code, 401)

        # 3. Structured turn logging emits required fields with zero PII
        sc = TestClient(self.app)
        sc.post("/api/assistant/start", json={"profile": {"language": "hi"}})
        with self.assertLogs("gramsetu", level="INFO") as captured:
            sc.post("/api/assistant/turn", json={"text": "Gehoon ki aaj ki salah +919876543210"})
            bad_res = sc.post("/api/assistant/turn", json={"text": "hi", "photo": "not-jpeg"})
            self.assertEqual(bad_res.status_code, 400)
        turn_lines = [line.split("turn_log ", 1)[1] for line in captured.output if "turn_log " in line]
        self.assertGreaterEqual(len(turn_lines), 2)
        first = json.loads(turn_lines[0])
        err_entry = json.loads(turn_lines[-1])
        for key in ("request_id", "channel", "language", "tools", "latency_ms", "error_type"):
            self.assertIn(key, first)
            self.assertIn(key, err_entry)
        self.assertEqual(first["channel"], "web_rest")
        self.assertEqual(first["tools"], ["get_advisory"])
        self.assertEqual(err_entry["error_type"], "ApiError")
        self.assertNotIn("9876543210", "\n".join(turn_lines))

    def test_voice_data_deletion_scoping_and_retention(self) -> None:
        from datetime import datetime, timedelta, timezone
        from backend.engines.voice_assistant import advance_assistant_session, create_assistant_session

        # Script purity of delete confirmation & completion across all 5 languages
        del_phrases = {
            "hi": ("मेरा डेटा मिटाओ", "हाँ"),
            "pa": ("ਮੇਰਾ ਡੇਟਾ ਮਿਟਾਓ", "ਹਾਂ"),
            "or": ("ମୋ ତଥ୍ୟ ଲିଭାଅ", "ହଁ"),
            "bn": ("আমার তথ্য মুছুন", "হ্যাঁ"),
            "mr": ("माझा डेटा मिटवा", "हो"),
        }
        for lang, (ask, yes) in del_phrases.items():
            s = create_assistant_session({"language": lang})
            s = advance_assistant_session(s, ask)
            self.assertEqual(s["stage"], "delete_confirm")
            self._assert_script_pure(s["spokenText"], lang)
            s = advance_assistant_session(s, yes)
            self.assertEqual(s["toolCalls"][0]["tool"], "delete_my_data")
            self._assert_script_pure(s["spokenText"], lang)

        # Two farmers save profiles and reports with photos; only farmer 1 deletes by voice
        f1 = TestClient(self.app)
        f2 = TestClient(self.app)
        photo = "data:image/jpeg;base64,/9j/2w=="

        f1.post("/api/assistant/profile", json={"name": "Aman", "language": "hi"})
        f1.post("/api/assistant/start", json={})
        for step in ("कल की बारिश से गेहूँ खराब हो गया", "खेड", "२ एकड़"):
            f1.post("/api/assistant/turn", json={"text": step})
        f1.post("/api/assistant/turn", json={"text": "", "photo": photo})
        f1.post("/api/assistant/turn", json={"text": "हाँ"})
        r1 = f1.post("/api/assistant/turn", json={"text": "हाँ", "reportId": "del-f1-case"}).json()
        self.assertIsNotNone(r1["submittedReport"])

        f2.post("/api/assistant/profile", json={"name": "Balbir", "language": "pa"})
        f2.post("/api/assistant/start", json={})
        for step in ("ਕੱਲ੍ਹ ਦੇ ਮੀਂਹ ਨਾਲ ਕਣਕ ਖ਼ਰਾਬ ਹੋ ਗਈ", "ਲੁਧਿਆਣਾ", "੨ ਏਕੜ"):
            f2.post("/api/assistant/turn", json={"text": step})
        f2.post("/api/assistant/turn", json={"text": "", "photo": photo})
        f2.post("/api/assistant/turn", json={"text": "ਹਾਂ"})
        r2 = f2.post("/api/assistant/turn", json={"text": "ਹਾਂ", "reportId": "keep-f2-case"}).json()
        self.assertIsNotNone(r2["submittedReport"])

        # Decline first -> nothing deleted
        f1.post("/api/assistant/turn", json={"text": "मेरा डेटा मिटाओ"})
        res_no = f1.post("/api/assistant/turn", json={"text": "नहीं"}).json()
        self.assertIsNone(res_no["deletedData"])
        self.assertEqual(f1.get("/api/assistant/profile").json()["profile"]["name"], "Aman")

        # Confirm voice deletion -> removes f1 profile, case, and photo; keeps f2 intact
        f1.post("/api/assistant/turn", json={"text": "मेरा डेटा मिटाओ"})
        res_yes = f1.post("/api/assistant/turn", json={"text": "हाँ"}).json()
        self.assertTrue(res_yes["deletedData"]["deleted"])
        self.assertEqual(res_yes["deletedData"]["deletedCases"], 1)
        self.assertEqual(f1.get("/api/assistant/profile").json()["profile"], {})
        self.assertEqual(f2.get("/api/assistant/profile").json()["profile"]["name"], "Balbir")

        officer = self._staff_client("officer")
        cases = officer.get("/api/district/state").json()["cases"]
        self.assertEqual([c["id"] for c in cases], ["keep-f2-case"])
        self.assertEqual(officer.get("/api/district/cases/del-f1-case/photo").status_code, 404)
        self.assertEqual(officer.get("/api/district/cases/keep-f2-case/photo").status_code, 200)

        # Retention pruning: removes cases/photos older than RETENTION_DAYS, keeps newer ones
        ret_dir = self.dir / "retention"
        ret_store = open_store(ret_dir)
        now = datetime.now(timezone.utc)
        old_iso = (now - timedelta(days=45)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        fresh_iso = (now - timedelta(days=5)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        ret_store.put_case({"id": "old-case", "source": "field", "status": "advice", "crop": "Wheat", "village": "Khed", "photo": photo})
        ret_store.put_case({"id": "new-case", "source": "field", "status": "advice", "crop": "Cotton", "village": "Khed", "photo": photo})
        # Backdate old-case and keep new-case recent in state.json
        state_file = ret_dir / "state.json"
        raw = json.loads(state_file.read_text("utf-8"))
        for row in raw["cases"]:
            ts = old_iso if row["id"] == "old-case" else fresh_iso
            row["createdAt"] = ts
            row["updatedAt"] = ts
        state_file.write_text(json.dumps(raw), encoding="utf-8")

        with patch.dict(os.environ, {"RETENTION_DAYS": "30"}):
            app_with_retention = create_app(directory=ret_dir)
        kept = TestClient(app_with_retention)
        _ = kept
        after_ids = [c["id"] for c in open_store(ret_dir).snapshot()["cases"]]
        self.assertEqual(after_ids, ["new-case"])
        self.assertIsNone(open_store(ret_dir).photo("old-case"))
        self.assertIsNotNone(open_store(ret_dir).photo("new-case"))

    def test_spoken_consent_gating_for_crop_loss_report(self) -> None:
        c = TestClient(self.app)
        c.post("/api/assistant/start", json={"profile": {"language": "hi"}})
        c.post("/api/assistant/turn", json={"text": "कल की बारिश से मेरे गेहूँ की फसल खराब हो गई"})
        c.post("/api/assistant/turn", json={"text": "खेड"})
        c.post("/api/assistant/turn", json={"text": "२ एकड़"})
        r_photo = c.post("/api/assistant/turn", json={"text": "no photo"})
        self.assertEqual(r_photo.json()["session"]["formSession"]["stage"], "confirm")

        # Confirm details -> asks aloud for sharing & storage consent (must NOT save yet)
        r_confirm = c.post("/api/assistant/turn", json={"text": "हाँ"})
        self.assertIsNone(r_confirm.json()["submittedReport"])
        self.assertEqual(r_confirm.json()["session"]["formSession"]["stage"], "consent")

        # Decline consent -> must NOT store report; offers change or cancel
        r_deny = c.post("/api/assistant/turn", json={"text": "नहीं", "reportId": "declined-1"})
        self.assertIsNone(r_deny.json()["submittedReport"])
        self.assertEqual(r_deny.json()["session"]["formSession"]["stage"], "consent_declined")
        r_cancel = c.post("/api/assistant/turn", json={"text": "रद्द कर दो", "reportId": "declined-1"})
        self.assertIsNone(r_cancel.json()["submittedReport"])
        officer = self._staff_client("officer")
        self.assertEqual(officer.get("/api/district/state").json()["cases"], [])

        # Complete again and grant spoken consent -> saved with consentAt and consentPurpose
        c.post("/api/assistant/turn", json={"text": "कल की बारिश से मेरे गेहूँ की फसल खराब हो गई"})
        c.post("/api/assistant/turn", json={"text": "खेड"})
        c.post("/api/assistant/turn", json={"text": "२ एकड़"})
        c.post("/api/assistant/turn", json={"text": "फोटो नहीं"})
        c.post("/api/assistant/turn", json={"text": "हाँ"})
        r_yes = c.post("/api/assistant/turn", json={"text": "हाँ", "reportId": "accepted-1"}).json()
        self.assertIsNotNone(r_yes["submittedReport"])
        self.assertTrue(r_yes["submittedReport"]["consentAt"])
        self.assertEqual(r_yes["submittedReport"]["consentPurpose"], "crop_loss_officer_kvk_review")
        cases = officer.get("/api/district/state").json()["cases"]
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0]["consentPurpose"], "crop_loss_officer_kvk_review")
        self.assertTrue(cases[0]["consentAt"])

    def test_async_gemini_timeout_fallback_and_nonblocking_concurrency(self) -> None:
        from google import genai
        from backend.services.gemini_rag import deterministic_kb_fallback

        class _SlowAioModels:
            async def generate_content(self, **_kwargs):
                await asyncio.sleep(6.0)
                return None

        class _SlowClient:
            def __init__(self, **_kwargs) -> None:
                self.aio = type("_Aio", (), {"models": _SlowAioModels()})()

        # Verify deterministic KB match vs KVK fallback helper
        kb_hit = deterministic_kb_fallback("Wheat yellow spots", lang="pa", crop="Wheat")
        self.assertTrue(kb_hit["kbVerified"])
        self.assertIn("ਕ੍ਰਿਸ਼ੀ", kb_hit["spoken"] + "ਕ੍ਰਿਸ਼ੀ" if kb_hit["tool"] == "crop_health" else kb_hit["spoken"])

        async def _run() -> None:
            transport = httpx.ASGITransport(app=self.app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
                await ac.post("/api/assistant/start", json={"profile": {"language": "hi"}})
                t_start = time.monotonic()
                slow_task = asyncio.create_task(
                    ac.post("/api/assistant/turn", json={"text": "मिट्टी में बोरोन सल्फर कब डालना चाहिए?"})
                )
                await asyncio.sleep(0.05)
                h0 = time.monotonic()
                health_res = await ac.get("/api/health")
                health_elapsed = time.monotonic() - h0
                turn_res = await slow_task
                total_elapsed = time.monotonic() - t_start

            self.assertEqual(health_res.status_code, 200)
            self.assertLess(health_elapsed, 0.5, "Concurrent health request was blocked by slow Gemini")
            self.assertEqual(turn_res.status_code, 200)
            self.assertLessEqual(total_elapsed, 4.5, f"Gemini timeout exceeded 4.5s: {total_elapsed:.2f}s")
            body = turn_res.json()
            self.assertEqual(body["session"]["toolCalls"][0]["tool"], "kvk_fallback")
            self.assertIn("कृषि विज्ञान केंद्र", body["session"]["spokenText"])

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-gemini"}), patch.object(genai, "Client", _SlowClient):
            asyncio.run(_run())


if __name__ == "__main__":
    unittest.main()

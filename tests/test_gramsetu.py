from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from app import create_app
from gramsetu.channels import assistant as assistant_channel
from gramsetu.engines.loss_form import advance_loss_session, create_loss_session, extract_loss_slots
from gramsetu.store import open_store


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
            json.dumps({"posts": [], "cases": [{"id": "legacy", "source": "call", "status": "callback", "consent": True, "phone": legacy_phone, "village": "Khed", "symptoms": []}]}),
            encoding="utf-8",
        )
        self.assertEqual(open_store(legacy_dir).snapshot()["cases"][0]["phone"], legacy_phone)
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
        self.assertEqual(s["stage"], "done")
        self.assertTrue(s["readyToSubmit"])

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
        s = self.client.post("/api/assistant/turn", json={"session": s, "text": "Punjabi"}).json()["session"]
        self.assertEqual(s["lang"], "pa")
        self.assertLessEqual(len(s["options"]), 4)
        pa_adv = self.client.post("/api/assistant/turn", json={"session": s, "text": "Narme di aaj di salah"}).json()["session"]
        self.assertEqual(pa_adv["toolCalls"][0]["tool"], "get_advisory")
        self.assertEqual(pa_adv["toolCalls"][0]["crop"], "Cotton")

        # Test Bengali "poramorsho" and Odia "gahama"
        bn_s = self.client.post("/api/assistant/turn", json={"session": s, "text": "Bangla"}).json()["session"]
        bn_adv = self.client.post("/api/assistant/turn", json={"session": bn_s, "text": "Dhan er ajker poramorsho din"}).json()["session"]
        self.assertEqual(bn_adv["toolCalls"][0]["tool"], "get_advisory")
        self.assertEqual(bn_adv["toolCalls"][0]["crop"], "Rice")

        or_s = self.client.post("/api/assistant/turn", json={"session": s, "text": "Odia"}).json()["session"]
        or_mandi = self.client.post("/api/assistant/turn", json={"session": or_s, "text": "Gahama mandi dara kana?"}).json()["session"]
        self.assertEqual(or_mandi["toolCalls"][0]["tool"], "mandi_price")
        self.assertEqual(or_mandi["toolCalls"][0]["crop"], "Wheat")

        # Switch back to Hindi and ask for today's advisory on Wheat -> 2 points + aur batayun (no duplicate prompt)
        s = self.client.post("/api/assistant/turn", json={"session": s, "text": "bhasha badlo Hindi"}).json()["session"]
        self.assertEqual(s["lang"], "hi")
        s = self.client.post("/api/assistant/turn", json={"session": s, "text": "Gehoon ki aaj ki salah"}).json()["session"]
        self.assertEqual(s["stage"], "advisory_followup")
        self.assertEqual(s["toolCalls"][0]["tool"], "get_advisory")
        self.assertIn("क्या मैं और बताऊँ?", s["spokenText"])

        s = self.client.post("/api/assistant/turn", json={"session": s, "text": "Haan"}).json()["session"]
        self.assertEqual(s["stage"], "satisfaction")
        self.assertEqual(s["spokenText"].count("क्या आपको जवाब समझ आया?"), 1)
        s = self.client.post("/api/assistant/turn", json={"session": s, "text": "Haan"}).json()["session"]
        self.assertEqual(s["stage"], "ask_more")

        # Voice controls: dheere bolo, dobara bolo
        s = self.client.post("/api/assistant/turn", json={"session": s, "text": "dheere bolo"}).json()["session"]
        self.assertLess(s["speechRate"], 0.85)
        s = self.client.post("/api/assistant/turn", json={"session": s, "text": "dobara bolo"}).json()["session"]
        self.assertIn("धीरे बोलूँगा", s["spokenText"])

        # Mandi price stop-word safety ("mandi bhav" must NOT extract "bhav" as market) + unknown crop honesty
        s = self.client.post("/api/assistant/turn", json={"session": s, "text": "Gehoon ka mandi bhav kya hai"}).json()["session"]
        self.assertEqual(s["toolCalls"][0]["tool"], "mandi_price")
        self.assertNotIn("bhav में", s["spokenText"])
        self.assertNotIn("₹", s["spokenText"])
        maize_mandi = self.client.post("/api/assistant/turn", json={"session": s, "text": "Makka ka mandi bhav kya hai"}).json()["session"]
        self.assertEqual(maize_mandi["toolCalls"][0]["available"], False)

        # Serious crop health -> KVK escalation, off-topic redirect
        s = self.client.post("/api/assistant/turn", json={"session": s, "text": "Poora khet jal gaya hai"}).json()["session"]
        self.assertEqual(s["toolCalls"][0]["tool"], "crop_health")
        self.assertIn("कृषि विज्ञान केंद्र", s["spokenText"])
        s = self.client.post("/api/assistant/turn", json={"session": s, "text": "Tell me today cricket score"}).json()["session"]
        self.assertIn("खेती", s["spokenText"])

        # Crop-loss form_fill via assistant -> no "per" in Hindi cause, confirms and logs to District Dashboard
        s = self.client.post("/api/assistant/turn", json={"session": s, "text": "Kal ki barish se mere gehoon ki fasal kharab ho gayi"}).json()["session"]
        self.assertEqual(s["stage"], "form_fill")
        self.assertEqual(s["toolCalls"][0]["tool"], "form_fill")
        for step in ("Khed", "2 acre", "photo nahi"):
            res = self.client.post("/api/assistant/turn", json={"session": s, "text": step, "reportId": "voice-loss-1"}).json()
            s = res["session"]
        self.assertNotIn(" per ", s["spokenText"])
        res = self.client.post("/api/assistant/turn", json={"session": s, "text": "Haan", "reportId": "voice-loss-1"}).json()
        s = res["session"]
        self.assertIsNotNone(res["submittedReport"])
        self.assertRegex(res["submittedReport"]["referenceId"], r"^GS-CL-")

        # Silence 3-step escalation
        s2 = self.client.post("/api/assistant/start", json={"profile": {"name": "Ramesh", "language": "hi"}}).json()["session"]
        self.assertIn("नमस्ते Ramesh जी!", s2["spokenText"])
        s2 = self.client.post("/api/assistant/turn", json={"session": s2, "silence": True}).json()["session"]
        self.assertEqual(s2["spokenText"], "मैं सुन रहा हूँ, बोलिए।")
        s2 = self.client.post("/api/assistant/turn", json={"session": s2, "silence": True}).json()["session"]
        self.assertIn("क्या आप मुझे दोबारा बता सकते हैं?", s2["spokenText"])
        s2 = self.client.post("/api/assistant/turn", json={"session": s2, "silence": True}).json()["session"]
        self.assertTrue(s2["ended"])
        self.assertIn("धन्यवाद! फसल अच्छी हो। नमस्ते!", s2["spokenText"])

        # Offline fallback and cache endpoint
        cache = self.client.get("/api/assistant/offline-cache").json()
        self.assertIn("Wheat", cache["advisories"])
        off = self.client.post("/api/assistant/turn", json={"session": s, "text": "Gehoon ki salah", "offline": True}).json()["session"]
        self.assertIn("नेटवर्क नहीं है", off["spokenText"])

    def test_websocket_profile_isolation_validation_and_rate_limit(self) -> None:
        # Malformed session returns 400 (never 500)
        bad = self.client.post("/api/assistant/turn", json={"session": {"stage": "form_fill"}, "text": "hi"})
        self.assertEqual(bad.status_code, 400)

        # Two separate farmer clients have isolated profiles and DPDP delete works
        f1 = TestClient(self.app)
        f2 = TestClient(self.app)
        f1.post("/api/assistant/profile", json={"name": "Ramesh", "language": "pa"})
        f2.post("/api/assistant/profile", json={"name": "Priya", "language": "bn"})
        self.assertEqual(f1.get("/api/assistant/profile").json()["profile"]["name"], "Ramesh")
        self.assertEqual(f2.get("/api/assistant/profile").json()["profile"]["name"], "Priya")
        self.assertTrue(f1.delete("/api/assistant/profile").json()["deleted"])
        self.assertEqual(f1.get("/api/assistant/profile").json()["profile"], {})

        # WebSocket /api/ws/voice streams greeting and turns
        with self.client.websocket_connect("/api/ws/voice") as ws:
            hello = ws.receive_json()
            self.assertEqual(hello["type"], "turn")
            self.assertEqual(hello["session"]["stage"], "language_select")
            ws.send_json({"text": "Hindi"})
            reply = ws.receive_json()
            self.assertEqual(reply["type"], "turn")
            self.assertEqual(reply["session"]["lang"], "hi")

        # Gemini grounded RAG fallback when GEMINI_API_KEY is configured
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-gemini"}), patch.object(assistant_channel, "grounded_reply", return_value={"tool": "gemini_kb_rag", "spoken": "गेहूँ के लिए जड़ के पास नमी देखें।", "kbVerified": True}):
            res = self.client.post("/api/assistant/turn", json={"session": reply["session"], "text": "फसल में सल्फर कब डालें?"})
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["session"]["toolCalls"][0]["tool"], "gemini_kb_rag")

        # Rate limiter enforces 429 on tight app config
        tight_app = create_app(directory=self.dir / "tight", public_rate_limit=3, speech_rate_limit=2)
        tc = TestClient(tight_app)
        codes = [tc.post("/api/assistant/start", json={}).status_code for _ in range(4)]
        self.assertEqual(codes, [200, 200, 200, 429])


if __name__ == "__main__":
    unittest.main()

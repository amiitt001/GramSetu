from __future__ import annotations

import os
import re
import time
import uuid
from typing import Any
from urllib.parse import parse_qsl, urlparse

from fastapi import Request, Response

from ..engines.dialogue import advance_call, create_call
from ..store import Store, invalid
from .http import escape_xml, valid_signature

TTL_SECONDS = 60 * 60
CALL_SID_RE = re.compile(r"^CA[0-9a-f]{32}$", re.I)


def create_phone_webhook(store: Store, *, auth_token: str | None = None, base_url: str | None = None):
    sessions: dict[str, dict[str, Any]] = {}

    def config() -> tuple[str, str]:
        token = auth_token if auth_token is not None else (os.environ.get("TWILIO_AUTH_TOKEN") or "")
        url = base_url if base_url is not None else (os.environ.get("PUBLIC_BASE_URL") or "")
        origin = f"{urlparse(url).scheme}://{urlparse(url).netloc}" if url else ""
        return token, origin

    def say(text: str, lang: str) -> str:
        locale = "mr-IN" if lang == "mr" else "hi-IN"
        return f'<Say voice="Google.{locale}-Standard-A" language="{locale}">{escape_xml(text)}</Say>'

    def audio_or_say(text: str, audio_path: str | None, lang: str, origin: str) -> str:
        if not text:
            return ""
        if audio_path and audio_path.startswith("/audio/"):
            return f"<Play>{escape_xml(origin + audio_path)}</Play>"
        return say(text, lang)

    def xml_for(session: dict[str, Any], origin: str, pathname: str) -> str:
        state = session["state"]
        action = f"{pathname}?turn={session['turn']}"
        if session["needNumber"]:
            prompt = "तुमचा दहा अंकी मोबाइल क्रमांक कीपॅडवर दाबा." if state["lang"] == "mr" else "अपना दस अंकों का मोबाइल नंबर कीपैड पर दबाएँ।"
            return f'<Gather input="dtmf" numDigits="10" timeout="12" actionOnEmptyResult="true" action="{action}" method="POST">{say(prompt, state["lang"])}</Gather>'
        consent_prompt = ""
        if session["shareConsent"] is None and state["stage"] == "language":
            consent_prompt = (
                say("फसल का सवाल अधिकारी की समीक्षा के लिए सहेजने की अनुमति हो तो भाषा चुनें। बिना सहेजे सलाह सुनने के लिए शून्य दबाएँ।", "hi")
                + say("पीक प्रश्न जतन करण्यास संमती असल्यास भाषा निवडा. जतन न करता सल्ला ऐकण्यासाठी शून्य दाबा.", "mr")
            )
        spoken = consent_prompt + audio_or_say(state["prompt"], state.get("audioPath"), state["lang"], origin)
        if state["stage"] == "done":
            return spoken + "<Hangup/>"
        hint = audio_or_say(state.get("keypadHint", ""), state.get("hintAudioPath"), state["lang"], origin) + audio_or_say(
            state.get("extraHint", ""), state.get("extraHintAudioPath"), state["lang"], origin
        )
        timeout = 35 if state["stage"] == "insects" else 12
        locale = "mr-IN" if state["lang"] == "mr" else "hi-IN"
        return f'<Gather input="dtmf speech" language="{locale}" timeout="{timeout}" speechTimeout="3" numDigits="1" finishOnKey="" actionOnEmptyResult="true" action="{action}" method="POST">{spoken}{hint}</Gather>'

    def persist_call(session: dict[str, Any], state: dict[str, Any], phone: str) -> None:
        callback = state["stage"] == "done" and bool((state.get("callback") or {}).get("consent"))
        if not callback and (state["stage"] != "advice" or not session["shareConsent"]):
            return
        store.put_case({
            "id": session["id"],
            "source": "call",
            "shareConsent": bool(session["shareConsent"] or callback),
            "language": state["lang"],
            "status": "callback" if callback else "advice",
            "crop": state["facts"].get("crop", ""),
            "symptoms": state["facts"].get("symptoms", []),
            "duration": state["facts"].get("duration", ""),
            "insects": state["facts"].get("insects", ""),
            "question": state["facts"].get("description", ""),
            "advice": state.get("advice", ""),
            "phone": phone if callback else "",
            "village": state["callback"]["village"] if callback else "",
            "consent": callback,
        })

    async def handle_phone(request: Request) -> Response:
        token, origin = config()
        if not token or not origin:
            raise invalid("Phone provider has not been configured.", 503)
        ctype = (request.headers.get("content-type") or "").split(";")[0].strip()
        if ctype != "application/x-www-form-urlencoded":
            raise invalid("Expected form data.", 415)
        raw = (await request.body()).decode("utf-8")
        pairs = parse_qsl(raw, keep_blank_values=True)
        if not valid_signature(request, pairs, origin, token):
            raise invalid("Invalid provider signature.", 403)
        form = dict(pairs)
        sid = form.get("CallSid", "")
        if not CALL_SID_RE.match(sid):
            raise invalid("Invalid call identifier.")

        now = time.time()
        if request.url.path == "/api/voice/completed":
            if form.get("CallStatus") == "completed":
                sess = sessions.get(sid)
                if sess and sess["expires"] > now and sess["state"].get("advice"):
                    store.finish_call(sess["id"])
            return Response(status_code=204, headers={"Cache-Control": "no-store"})

        for k in [key for key, s in sessions.items() if s["expires"] < now]:
            del sessions[k]

        session = sessions.get(sid)
        if not session:
            session = {"id": str(uuid.uuid4()), "state": create_call(), "turn": 0, "needNumber": False, "shareConsent": None, "expires": now + TTL_SECONDS}
            sessions[sid] = session
        elif request.query_params.get("turn") == str(session["turn"]):
            caller = form.get("From", "")
            digit = form.get("Digits", "")
            conf_raw = form.get("Confidence")
            if session["state"]["stage"] == "language" and session["shareConsent"] is None and digit == "0":
                session["shareConsent"] = False
            elif session["needNumber"]:
                if re.match(r"^\d{10}$", digit):
                    persist_call(session, session["state"], "+91" + digit)
                    session["needNumber"] = False
            else:
                conf = 1.0 if (digit or not conf_raw) else float(conf_raw)
                nxt = advance_call(session["state"], digit or form.get("SpeechResult", ""), confidence=conf)
                if session["shareConsent"] is None and session["state"]["stage"] == "language" and nxt["stage"] == "problem":
                    session["shareConsent"] = True
                callback = nxt["stage"] == "done" and bool((nxt.get("callback") or {}).get("consent"))
                need_number = callback and not re.match(r"^\+?\d{7,15}$", caller)
                if not need_number:
                    persist_call(session, nxt, caller)
                session["needNumber"] = need_number
                session["state"] = nxt
            session["turn"] += 1

        session["expires"] = now + TTL_SECONDS
        body = f'<?xml version="1.0" encoding="UTF-8"?><Response>{xml_for(session, origin, request.url.path)}</Response>'
        return Response(content=body, media_type="text/xml; charset=utf-8", headers={"Cache-Control": "no-store"})

    return handle_phone


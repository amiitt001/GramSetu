from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
import time
import uuid
from typing import Any
from urllib.parse import parse_qsl, urlparse

import httpx
from fastapi import Request, Response

from ..engines.dialogue import DEMO_RECORDINGS, LINES, advance_call, create_call
from ..engines.field_advice import FIELD_RECORDINGS, field_advice
from ..services.speech import transcribe_note
from ..store import Store, invalid
from .http import escape_xml, valid_signature

TTL_SECONDS = 60 * 60
UUID_RE = re.compile(r"^[\w-]{16,100}$")
MSG_ID_RE = re.compile(r"^[\w-]{1,100}$")
WA_FROM_RE = re.compile(r"^whatsapp:\+\d{7,15}$")
WA_SID_RE = re.compile(r"^(?:SM|MM)[a-f\d]{32}$", re.I)
AC_SID_RE = re.compile(r"^AC[\da-f]{32}$", re.I)
ME_SID_RE = re.compile(r"^ME[\da-f]{32}$", re.I)
JPEG_HEADER = b"\xff\xd8\xff"


def _wa_step(state: dict[str, Any], text: str) -> dict[str, Any]:
    if not re.match(r"^\d$", text.strip()) and field_advice(text, state["lang"])["intent"] != "unknown":
        return advance_call({**state, "stage": "field", "choices": []}, text)
    nxt = advance_call(state, text)
    if nxt["stage"] == "duration" and nxt["facts"].get("crop") and not nxt["facts"].get("symptoms") and not re.search(r"कीड़|किड|insect|pest|bug|माशी|मक्खी", text, re.I):
        return {**nxt, "stage": "problem", "choices": [], "prompt": "इस फसल के बारे में आपका सवाल क्या है?" if state["lang"] == "hi" else "या पिकाबद्दल तुमचा प्रश्न काय आहे?"}
    if state["stage"] == "problem" and nxt["stage"] == "duration":
        m = re.search(r"(?:तीन|एक|दो|चार|दोन|\d+|three|two|one|teen)\s*(?:दिन|दिवस|हफ़्ते|आठवड|days?|weeks?|din)[A-Za-z\u0900-\u097F]*", text, re.I)
        if m:
            nxt = advance_call(nxt, m.group(0))
        if nxt["stage"] == "insects" and re.search(r"की[ड़ड]े|कीड़े|किडे|insects?|bugs?|whitefl|keed", text, re.I):
            nxt = advance_call(nxt, text)
    return nxt


async def _provider_attachment(form: dict[str, str], token: str, language: str) -> dict[str, str]:
    url = form.get("MediaUrl0", "")
    ctype = (form.get("MediaContentType0") or "").split(";")[0]
    sid = form.get("AccountSid", "")
    message_sid = form.get("MessageSid", "")
    media_id = url.rsplit("/", 1)[-1]
    expected_url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages/{message_sid}/Media/{media_id}"
    if not AC_SID_RE.match(sid) or not ME_SID_RE.match(media_id) or url != expected_url:
        raise invalid("Invalid media reference.")
    if ctype not in ("image/jpeg", "audio/ogg", "audio/wav", "audio/mpeg"):
        raise invalid("Unsupported attachment.")

    auth_header = "Basic " + base64.b64encode(f"{sid}:{token}".encode("utf-8")).decode("ascii")
    async with httpx.AsyncClient(timeout=6.0, follow_redirects=False) as client:
        res = await client.get(url, headers={"Authorization": auth_header})
        if res.status_code in (301, 302, 303, 307, 308):
            target = urlparse(res.headers.get("location") or "")
            if f"{target.scheme}://{target.netloc}" != "https://mms.twiliocdn.com" or target.username or target.password:
                raise invalid("Unknown media host.")
            res = await client.get(res.headers["location"])
    if res.status_code >= 400:
        raise invalid("Media unavailable.")
    if len(res.content) > 2 * 1024 * 1024:
        raise invalid("Media too large.")
    if ctype == "image/jpeg":
        if not res.content.startswith(JPEG_HEADER):
            raise invalid("Invalid photo.")
        return {"photo": "data:image/jpeg;base64," + base64.b64encode(res.content).decode("ascii")}
    return {"text": await transcribe_note(res.content, language, ctype)}


def create_whatsapp_handler(store: Store, *, auth_token: str | None = None, base_url: str | None = None):
    sessions: dict[str, dict[str, Any]] = {}
    replies: dict[str, dict[str, Any]] = {}
    welcome = "फसल और सवाल अधिकारी की समीक्षा के लिए सहेज सकते हैं? हिंदी में सहमति के लिए 1 दबाएँ। पीक व प्रश्न अधिकारी पाहू शकतील. मराठीत संमतीसाठी 2 दाबा. STOP = बंद."
    photo_reply = {
        "hi": "फोटो कृषि अधिकारी की समीक्षा के लिए सहेजी गई है। जाँच होने तक केवल फोटो देखकर दवा न छिड़कें।",
        "mr": "फोटो कृषी अधिकाऱ्यांच्या तपासणीसाठी जतन केला आहे. तपासणी होईपर्यंत केवळ फोटो पाहून फवारणी करू नका.",
    }

    def prune() -> None:
        now = time.time()
        for m in (sessions, replies):
            for k in [key for key, row in m.items() if row["until"] <= now]:
                del m[k]

    def turn(key: str, data: dict[str, Any]) -> dict[str, Any]:
        if data.get("consent") is not True:
            raise invalid("Permission to share the report is required.", 403)
        language = data.get("language", "hi")
        text = data.get("text", "")
        village = data.get("village", "")
        photo = data.get("photo", "")
        message_id = data.get("messageId")
        if language not in ("hi", "mr") or not isinstance(text, str) or len(text) > 1200 or (not text.strip() and not photo) or not isinstance(village, str) or len(village) > 160:
            raise invalid("Invalid field report.")
        if not isinstance(message_id, str) or not MSG_ID_RE.match(message_id):
            raise invalid("Invalid message ID.")

        receipt = f"{key}:{message_id}"
        if receipt in replies:
            return replies[receipt]["reply"]

        session = sessions.get(key)
        if not session or session["state"]["stage"] in ("advice", "done"):
            session = {"id": str(uuid.uuid4()), "state": advance_call(create_call(), "1" if language == "hi" else "2")}

        state = session["state"] if session["state"]["lang"] == language else advance_call(session["state"], "हिंदी" if language == "hi" else "मराठी")
        nxt = _wa_step(state, text) if text.strip() else state
        reply_text = nxt["advice"] if nxt["stage"] == "advice" else nxt["prompt"]
        if nxt["stage"] in ("recovery", "consent"):
            reply_text = LINES[language]["unclear"]
            nxt["stage"] = "done"
        if photo:
            reply_text = photo_reply[language]
            nxt["stage"] = "done"

        if nxt["stage"] in ("advice", "done"):
            store.put_case({
                "id": session["id"],
                "source": "helper",
                "status": "advice",
                "language": language,
                "village": village,
                "photo": photo,
                **nxt["facts"],
                "question": nxt["facts"].get("description") or text,
                "advice": reply_text,
                "shareConsent": True,
            })

        audio_path = DEMO_RECORDINGS[language].get(reply_text) or FIELD_RECORDINGS[language].get(reply_text)
        reply = {
            "text": reply_text,
            "language": language,
            "stage": nxt["stage"],
            "choices": [] if nxt["stage"] in ("advice", "done") else nxt["choices"],
            "audioPath": audio_path,
        }
        until = time.time() + TTL_SECONDS
        sessions[key] = {**session, "state": nxt, "until": until}
        replies[receipt] = {"reply": reply, "until": until}
        return reply

    def message(data: dict[str, Any]) -> dict[str, Any]:
        prune()
        conv_id = data.get("conversationId")
        if not isinstance(conv_id, str) or not UUID_RE.match(conv_id):
            raise invalid("Invalid conversation ID.")
        return turn("demo:" + conv_id, data)

    async def incoming(request: Request) -> Response:
        token = auth_token if auth_token is not None else (os.environ.get("TWILIO_AUTH_TOKEN") or "")
        url = base_url if base_url is not None else (os.environ.get("PUBLIC_BASE_URL") or "")
        origin = f"{urlparse(url).scheme}://{urlparse(url).netloc}" if url else ""
        if not token or not origin:
            raise invalid("Messaging provider is unconfigured.", 503)
        ctype = (request.headers.get("content-type") or "").split(";")[0].strip()
        if ctype != "application/x-www-form-urlencoded":
            raise invalid("Expected form data.", 415)
        raw = (await request.body()).decode("utf-8")
        pairs = parse_qsl(raw, keep_blank_values=True)
        if not valid_signature(request, pairs, origin, token):
            raise invalid("Invalid provider signature.", 403)
        form = dict(pairs)
        sender = form.get("From", "")
        message_id = form.get("MessageSid", "")
        if not WA_FROM_RE.match(sender) or not WA_SID_RE.match(message_id):
            raise invalid("Invalid WhatsApp event.")

        prune()
        key = "provider:" + hmac.new(token.encode("utf-8"), sender.encode("utf-8"), hashlib.sha256).hexdigest()
        receipt = f"webhook:{key}:{message_id}"
        xml = (replies.get(receipt) or {}).get("reply")
        if not xml:
            text = (form.get("Body") or "").strip()
            session = sessions.get(key)
            reply: dict[str, Any] | None = None
            if re.match(r"^stop$", text, re.I):
                sessions.pop(key, None)
                reply = {"text": "बंद। संवाद समाप्त।"}
            elif not session and text not in ("1", "2"):
                reply = {"text": welcome}
                sessions[key] = {"awaitingConsent": True, "until": time.time() + TTL_SECONDS}
            elif not session or session.get("awaitingConsent"):
                if session and text in ("1", "2"):
                    state = advance_call(create_call(), text)
                    sessions[key] = {"id": str(uuid.uuid4()), "state": state, "until": time.time() + TTL_SECONDS}
                    reply = {"text": state["prompt"], "audioPath": state.get("audioPath")}
                else:
                    sessions[key] = {"awaitingConsent": True, "until": time.time() + TTL_SECONDS}
                    reply = {"text": welcome}
            elif int(form.get("NumMedia") or "0") > 0:
                attachment = None
                try:
                    attachment = await _provider_attachment(form, token, session["state"]["lang"])
                except Exception:
                    reply = {
                        "text": "फ़ाइल पढ़ नहीं सके। छोटा JPEG फोटो भेजें या सवाल लिखें।"
                        if session["state"]["lang"] == "hi"
                        else "फाइल वाचता आली नाही. लहान JPEG फोटो पाठवा किंवा प्रश्न लिहा."
                    }
                if attachment and sessions.get(key) is session:
                    reply = turn(key, {"messageId": message_id, "text": "", **attachment, "language": session["state"]["lang"], "consent": True})
                elif not reply:
                    reply = {"text": LINES[session["state"]["lang"]]["retry"]}
            else:
                reply = turn(key, {"messageId": message_id, "text": text, "language": session["state"]["lang"], "consent": True})

            media_xml = f"<Message><Media>{escape_xml(origin + reply['audioPath'])}</Media></Message>" if reply.get("audioPath") else ""
            xml = f"<Response><Message><Body>{escape_xml(reply['text'])}</Body></Message>{media_xml}</Response>"
            replies[receipt] = {"reply": xml, "until": time.time() + TTL_SECONDS}

        return Response(content=xml, media_type="text/xml; charset=utf-8", headers={"Cache-Control": "no-store"})

    return message, incoming


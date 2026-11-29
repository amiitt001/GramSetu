from __future__ import annotations

import logging
import re
import time
from typing import Any

from ..engines.knowledge_base import offline_cache_payload
from ..engines.voice_assistant import COPY, SUPPORTED_LANGS, advance_assistant_session, create_assistant_session
from ..services.gemini_rag import grounded_reply
from ..store import Store, invalid
from .loss import submit_loss_report

logger = logging.getLogger("gramsetu.assistant")

REQUIRED_SESSION_KEYS = ("lang", "stage", "lastSpoken", "spokenText", "options", "profile", "pendingData", "completedSummary", "history")


def _validate_session(raw: Any, fallback_profile: dict[str, Any]) -> dict[str, Any]:
    if raw is None:
        return create_assistant_session(fallback_profile)
    if not isinstance(raw, dict):
        raise invalid("Invalid session payload.")
    for key in ("lang", "stage", "spokenText"):
        if not isinstance(raw.get(key), str):
            raise invalid("Invalid session payload.")
    if raw["lang"] not in SUPPORTED_LANGS:
        raise invalid("Invalid session language.")
    for list_key in ("options", "completedSummary", "history"):
        val = raw.get(list_key)
        if val is not None and not isinstance(val, list):
            raise invalid("Invalid session payload.")
    for dict_key in ("profile", "pendingData"):
        val = raw.get(dict_key)
        if val is not None and not isinstance(val, dict):
            raise invalid("Invalid session payload.")
    return {
        **create_assistant_session(raw.get("profile") or fallback_profile),
        **raw,
        "profile": dict(raw.get("profile") or fallback_profile),
        "pendingData": dict(raw.get("pendingData") or {}),
        "completedSummary": list(raw.get("completedSummary") or []),
        "history": list(raw.get("history") or [])[-8:],
        "options": list(raw.get("options") or [])[:4],
    }


class AssistantService:
    """Manages per-farmer sessions, Gemini grounded fallback, and persistent profiles."""

    def __init__(self, store: Store, max_sessions: int = 5000, ttl_seconds: int = 4 * 3600) -> None:
        self.store = store
        self.max_sessions = max_sessions
        self.ttl = ttl_seconds
        self._sessions: dict[str, dict[str, Any]] = {}

    def _prune(self) -> None:
        now = time.time()
        expired = [k for k, v in self._sessions.items() if v["until"] <= now]
        for k in expired:
            del self._sessions[k]
        while len(self._sessions) >= self.max_sessions:
            oldest = next(iter(self._sessions))
            self._sessions.pop(oldest, None)

    def start(self, farmer_id: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
        self._prune()
        payload = data or {}
        saved = self.store.get_profile(farmer_id)
        req_profile = payload.get("profile") if isinstance(payload.get("profile"), dict) else {}
        merged = {**saved, **{k: v for k, v in req_profile.items() if v}}
        session = create_assistant_session(merged)
        self._sessions[farmer_id] = {"session": session, "until": time.time() + self.ttl}
        return {"session": session}

    def turn(self, farmer_id: str, data: dict[str, Any]) -> dict[str, Any]:
        self._prune()
        t0 = time.perf_counter()
        saved_profile = self.store.get_profile(farmer_id)

        if "session" in data and data["session"] is not None:
            base_session = _validate_session(data["session"], saved_profile)
        elif farmer_id in self._sessions:
            base_session = self._sessions[farmer_id]["session"]
        else:
            base_session = create_assistant_session(saved_profile)

        text = "" if data.get("text") is None else str(data.get("text"))
        if len(text) > 1200:
            raise invalid("Spoken input is too long.")
        photo = data.get("photo") if isinstance(data.get("photo"), str) else ""
        if photo and not re.match(r"^data:image/jpeg;base64,/9j/[A-Za-z0-9+/]+=*$", photo):
            raise invalid("Attach a JPEG crop photo.")

        silence = data.get("silence") is True
        offline = data.get("offline") is True
        next_session = advance_assistant_session(base_session, text, silence=silence, photo=photo, offline=offline)

        # If deterministic engine couldn't classify an open-ended farming question, try Gemini grounded strictly in KB.
        if (
            not silence
            and not offline
            and text.strip()
            and next_session.get("spokenText", "").startswith(COPY[next_session["lang"]]["unclear"][:15])
        ):
            rag = grounded_reply(
                text,
                lang=next_session["lang"],
                crop=next_session.get("pendingData", {}).get("crop", ""),
                location=next_session.get("profile", {}).get("village", ""),
            )
            if rag:
                copy = COPY[next_session["lang"]]
                spoken = f"{rag['spoken']} {copy['satisfaction_ask']}"
                next_session = {
                    **next_session,
                    "stage": "satisfaction",
                    "lastSpoken": spoken,
                    "spokenText": spoken,
                    "options": [],
                    "toolCalls": [rag],
                }

        submitted_report = None
        fs = next_session.get("formSession")
        if (
            fs
            and fs.get("stage") == "done"
            and fs.get("readyToSubmit") is True
            and data.get("shareConsent", True) is True
            and not next_session.get("reportSubmittedId")
        ):
            submitted_report = submit_loss_report(
                self.store,
                {
                    "id": data.get("reportId"),
                    "language": next_session.get("lang") or "hi",
                    "shareConsent": True,
                    "fields": fs.get("fields", {}),
                    "photo": (fs.get("fields") or {}).get("photo", {}).get("dataUrl", ""),
                },
            )
            next_session["reportSubmittedId"] = submitted_report["referenceId"]

        if next_session.get("profile", {}).get("language") in SUPPORTED_LANGS:
            if next_session["profile"].get("language") != saved_profile.get("language"):
                self.store.put_profile({**saved_profile, **next_session["profile"]}, farmer_id=farmer_id)

        self._sessions[farmer_id] = {"session": next_session, "until": time.time() + self.ttl}
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        logger.info("assistant_turn lang=%s stage=%s latency_ms=%s", next_session.get("lang"), next_session.get("stage"), latency_ms)
        return {"session": next_session, "submittedReport": submitted_report, "latencyMs": latency_ms}


def assistant_offline_cache() -> dict[str, Any]:
    return offline_cache_payload()

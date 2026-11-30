from __future__ import annotations

import logging
import re
import secrets
import time
from typing import Any

from ..engines.knowledge_base import offline_cache_payload
from ..engines.voice_assistant import COPY, SUPPORTED_LANGS, advance_assistant_session, create_assistant_session
from ..security import log_structured_turn
from ..services.gemini_rag import grounded_reply
from ..store import Store, invalid
from .loss import submit_loss_report

logger = logging.getLogger("gramsetu.assistant")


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
        req_profile = payload.get("profile")
        if not isinstance(req_profile, dict):
            req_profile = {}
        merged = {**saved, **{k: v for k, v in req_profile.items() if v}}
        session = create_assistant_session(merged)
        self._sessions[farmer_id] = {"session": session, "until": time.time() + self.ttl}
        return {"session": session}

    async def turn(
        self,
        farmer_id: str,
        data: dict[str, Any],
        *,
        request_id: str = "",
        channel: str = "assistant",
    ) -> dict[str, Any]:
        self._prune()
        t0 = time.perf_counter()
        req_id = request_id or secrets.token_hex(6)
        saved_profile = self.store.get_profile(farmer_id)

        try:
            # Server-side session is authoritative; never accept client-supplied stage or form state.
            if farmer_id in self._sessions:
                base_session = self._sessions[farmer_id]["session"]
            else:
                base_session = create_assistant_session(saved_profile)

            text = "" if data.get("text") is None else str(data.get("text"))
            if len(text) > 1200:
                raise invalid("Spoken input is too long.")
            photo = data.get("photo")
            if not isinstance(photo, str):
                photo = ""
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
                and next_session.get("spokenText", "") == COPY[next_session["lang"]]["unclear"]
            ):
                rag = await grounded_reply(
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
            deleted_data = None
            delete_confirmed = any(t.get("tool") == "delete_my_data" and t.get("confirmed") for t in next_session.get("toolCalls", []))
            if delete_confirmed:
                deleted_data = self.store.delete_farmer_data(farmer_id)
                next_session["formSession"] = None
                next_session["reportSubmittedId"] = ""

            fs = next_session.get("formSession")
            if (
                fs
                and fs.get("stage") == "done"
                and fs.get("readyToSubmit") is True
                and fs.get("shareConsent") is True
                and not next_session.get("reportSubmittedId")
            ):
                submitted_report = submit_loss_report(
                    self.store,
                    {
                        "id": data.get("reportId"),
                        "farmerId": farmer_id,
                        "language": next_session.get("lang") or "hi",
                        "shareConsent": True,
                        "consentAt": fs.get("consentAt") or "",
                        "consentPurpose": fs.get("consentPurpose") or "crop_loss_officer_kvk_review",
                        "fields": fs.get("fields", {}),
                        "photo": (fs.get("fields") or {}).get("photo", {}).get("dataUrl", ""),
                    },
                )
                next_session["reportSubmittedId"] = submitted_report["referenceId"]

            if not delete_confirmed and next_session.get("profile", {}).get("language") in SUPPORTED_LANGS:
                if next_session["profile"].get("language") != saved_profile.get("language"):
                    self.store.put_profile({**saved_profile, **next_session["profile"]}, farmer_id=farmer_id)

            self._sessions[farmer_id] = {"session": next_session, "until": time.time() + self.ttl}
            latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            tools = [str(t.get("tool")) for t in next_session.get("toolCalls", []) if t.get("tool")]
            log_structured_turn(
                request_id=req_id,
                channel=channel,
                language=str(next_session.get("lang") or "hi"),
                tools=tools,
                latency_ms=latency_ms,
                error_type="",
            )
            return {
                "requestId": req_id,
                "session": next_session,
                "submittedReport": submitted_report,
                "deletedData": deleted_data,
                "latencyMs": latency_ms,
            }
        except Exception as exc:
            latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            log_structured_turn(
                request_id=req_id,
                channel=channel,
                language=str((self._sessions.get(farmer_id, {}).get("session") or saved_profile).get("language") or "hi"),
                tools=[],
                latency_ms=latency_ms,
                error_type=type(exc).__name__,
            )
            raise


def assistant_offline_cache() -> dict[str, Any]:
    return offline_cache_payload()

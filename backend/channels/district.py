from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
import secrets
import time
import unicodedata
from datetime import datetime
from typing import Any

from fastapi import Request, Response
from fastapi.responses import JSONResponse

from ..services.speech import handle_voice
from ..security import client_ip_for_request
from ..store import Store, invalid
from .http import read_json_input

SESSION_SECONDS = 8 * 60 * 60


def village_risks(cases: list[dict[str, Any]], now_ms: float | None = None) -> list[dict[str, Any]]:
    now = time.time() * 1000 if now_ms is None else now_ms
    cutoff = now - 7 * 86_400_000
    villages: dict[str, dict[str, Any]] = {}
    for record in cases:
        village = record.get("village") or ""
        created = record.get("createdAt") or ""
        if not village or not created:
            continue
        try:
            ts_ms = datetime.fromisoformat(created.replace("Z", "+00:00")).timestamp() * 1000
        except ValueError:
            continue
        if ts_ms < cutoff:
            continue
        key = unicodedata.normalize("NFC", village.strip()).lower()
        row = villages.setdefault(
            key,
            {"village": village, "reports": 0, "leafReports": 0, "byChannel": {"call": 0, "helper": 0, "field": 0}},
        )
        row["reports"] += 1
        src = record.get("source")
        if src in row["byChannel"]:
            row["byChannel"][src] += 1
        symptoms = record.get("symptoms") or []
        if any(s in ("Yellowing leaves", "Curling leaves") for s in symptoms) or record.get("insects") in ("Small white insects", "Other insects"):
            row["leafReports"] += 1
    result = [{**row, "review": row["leafReports"] >= 3} for row in villages.values()]
    result.sort(key=lambda r: (-r["leafReports"], r["village"]))
    return result


def create_district_handler(store: Store, *, officer_key: str | None = None, kvk_key: str | None = None):
    resolved_officer = officer_key if officer_key is not None else os.environ.get("DISTRICT_OFFICER_KEY")
    resolved_kvk = kvk_key if kvk_key is not None else os.environ.get("DISTRICT_KVK_KEY")
    if not resolved_officer:
        resolved_officer = secrets.token_urlsafe(18)
        print("Local district officer sign-in key (valid until restart):", resolved_officer)

    roles = {
        "officer": hashlib.sha256(resolved_officer.encode("utf-8")).digest(),
        "kvk": hashlib.sha256(resolved_kvk.encode("utf-8")).digest() if resolved_kvk else None,
    }
    sessions: dict[str, dict[str, Any]] = {}
    attempts: dict[str, dict[str, Any]] = {}
    cookie_name = "gramsetu_staff"

    def set_staff_cookie(response: Response, value: str, max_age: int) -> None:
        response.set_cookie(
            key=cookie_name,
            value=value,
            path="/api/district",
            httponly=True,
            samesite="strict",
            max_age=max_age,
            secure=(os.environ.get("PUBLIC_BASE_URL") or "").startswith("https://"),
        )

    async def handle(request: Request, subpath: str) -> Response:
        now = time.time()
        for store_map in (sessions, attempts):
            for k in [key for key, item in store_map.items() if item["until"] <= now]:
                del store_map[k]

        token = request.cookies.get(cookie_name)
        role = sessions.get(token, {}).get("role") if token else None

        if subpath == "session" and request.method == "POST":
            ip = client_ip_for_request(request)
            if attempts.get(ip, {}).get("count", 0) >= 10:
                raise invalid("Too many attempts. Try again in a minute.", 429)
            data = await read_json_input(request)
            req_role = data.get("role")
            expected = roles.get(req_role) if req_role in roles else None
            supplied_key = data.get("key")
            if not expected or not isinstance(supplied_key, str) or not hmac.compare_digest(expected, hashlib.sha256(supplied_key.encode("utf-8")).digest()):
                attempt = attempts.setdefault(ip, {"count": 0, "until": now + 60})
                attempt["count"] += 1
                raise invalid("Sign-in failed.", 401)
            attempts.pop(ip, None)
            if token:
                sessions.pop(token, None)
            new_id = secrets.token_urlsafe(32)
            sessions[new_id] = {"role": req_role, "until": now + SESSION_SECONDS}
            res = JSONResponse({"role": req_role}, status_code=200)
            set_staff_cookie(res, new_id, SESSION_SECONDS)
            return res

        if not role:
            raise invalid("Staff sign-in required.", 401)
        if subpath == "session" and request.method == "GET":
            return JSONResponse({"role": role}, status_code=200)
        if subpath == "session" and request.method == "DELETE":
            if token:
                sessions.pop(token, None)
            res = JSONResponse({"ok": True}, status_code=200)
            set_staff_cookie(res, "", 0)
            return res
        if subpath == "state" and request.method == "GET":
            snap = store.snapshot()
            return JSONResponse({**snap, "risks": village_risks(snap["cases"])}, status_code=200)

        photo_match = re.match(r"^cases/([\w-]+)/photo$", subpath)
        if photo_match and request.method == "GET":
            data_url = store.photo(photo_match.group(1))
            if not data_url:
                raise invalid("Photo not found.", 404)
            img_bytes = base64.b64decode(data_url.split(",", 1)[1])
            return Response(content=img_bytes, media_type="image/jpeg", headers={"Cache-Control": "no-store"})

        if subpath == "posts" and request.method == "POST":
            data = await read_json_input(request)
            status = data.get("status")
            delivery = data.get("delivery")
            village = data.get("village")
            post_type = data.get("type")
            if status == "approved" and role != "officer":
                raise invalid("Officer approval required.", 403)
            if delivery and (not isinstance(village, str) or delivery not in ("sms", "whatsapp", "voice") or not village.strip() or post_type != "advisory"):
                raise invalid("Choose a village and broadcast channel for the advisory.")
            post = store.put_post({
                "id": data.get("id"),
                "text": data.get("text"),
                "type": post_type,
                "status": status,
                "village": village,
                "approvedBy": role,
                "delivery": delivery,
            })
            return JSONResponse({"post": post}, status_code=200)

        case_match = re.match(r"^cases/([\w-]+)$", subpath)
        if case_match and request.method == "PATCH":
            data = await read_json_input(request)
            if data.get("status") != "resolved":
                raise invalid("Expected resolved status.")
            return JSONResponse({"case": store.resolve_case(case_match.group(1))}, status_code=200)

        if subpath in ("status", "wispr", "asr", "tts", "translate"):
            return await handle_voice(request, subpath)

        raise invalid("Unknown district route.", 404)

    return handle


from __future__ import annotations

import base64
import hashlib
import hmac
import json
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from fastapi import Request

from ..store import invalid


def escape_xml(value: Any) -> str:
    return xml_escape(str(value if value is not None else ""), {'"': "&quot;", "'": "&apos;"})


async def read_json_input(request: Request, limit: int = 32 * 1024) -> dict[str, Any]:
    body = await request.body()
    if len(body) > limit:
        raise invalid("Request is too large.", 413)
    try:
        parsed = json.loads(body.decode("utf-8"))
    except Exception as exc:
        raise invalid("Expected JSON input.") from exc
    if not isinstance(parsed, dict):
        raise invalid("Expected a JSON object.")
    return parsed


def valid_signature(request: Request, form_pairs: list[tuple[str, str]], origin: str, auth_token: str) -> bool:
    req_url = request.url.path + (f"?{request.url.query}" if request.url.query else "")
    grouped: dict[str, set[str]] = {}
    for k, v in form_pairs:
        grouped.setdefault(k, set()).add(v)
    signed = origin + req_url
    for k in sorted(grouped):
        for v in sorted(grouped[k]):
            signed += k + v
    expected = base64.b64encode(hmac.new(auth_token.encode("utf-8"), signed.encode("utf-8"), hashlib.sha1).digest()).decode("ascii")
    supplied = request.headers.get("x-twilio-signature") or ""
    return hmac.compare_digest(expected, supplied)


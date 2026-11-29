from __future__ import annotations

import re
import uuid
from typing import Any

from ..engines.loss_form import advance_loss_session, build_loss_receipts, create_loss_session
from ..store import Store, invalid

MSG_ID_RE = re.compile(r"^[\w-]{1,100}$")


def _clean_loss_session(raw: Any, language: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        return create_loss_session(language)
    lang = raw.get("lang") if raw.get("lang") in ("hi", "mr") else language
    fields: dict[str, Any] = {}
    raw_fields = raw.get("fields")
    if isinstance(raw_fields, dict):
        for key in ("crop", "cause", "village", "area", "lossDate", "photo"):
            entry = raw_fields.get(key)
            if isinstance(entry, dict) and isinstance(entry.get("value"), str):
                cleaned: dict[str, Any] = {"value": entry["value"][:160]}
                if isinstance(entry.get("hi"), str):
                    cleaned["hi"] = entry["hi"][:160]
                if isinstance(entry.get("mr"), str):
                    cleaned["mr"] = entry["mr"][:160]
                if key == "photo" and isinstance(entry.get("dataUrl"), str):
                    cleaned["dataUrl"] = entry["dataUrl"]
                fields[key] = cleaned
    retries = raw.get("retries")
    retries_int = max(0, min(20, int(retries))) if isinstance(retries, (int, float)) and not isinstance(retries, bool) else 0
    return {
        **create_loss_session(lang),
        "stage": raw.get("stage") if raw.get("stage") in ("collecting", "confirm", "done") else "collecting",
        "askingField": raw.get("askingField")[:32] if isinstance(raw.get("askingField"), str) else "opening",
        "fields": fields,
        "retries": retries_int,
        "summary": raw.get("summary")[:1200] if isinstance(raw.get("summary"), str) else "",
        "readyToSubmit": raw.get("readyToSubmit") is True,
    }


def loss_turn(data: dict[str, Any]) -> dict[str, Any]:
    req_lang = data.get("language")
    if req_lang is not None and req_lang not in ("hi", "mr"):
        raise invalid("Choose Hindi or Marathi.")
    language = "mr" if req_lang == "mr" else "hi"
    text = "" if data.get("text") is None else str(data.get("text"))
    if len(text) > 1200:
        raise invalid("Spoken text is too long.")
    photo = data.get("photo") if isinstance(data.get("photo"), str) else ""
    if photo and not re.match(r"^data:image/jpeg;base64,/9j/[A-Za-z0-9+/]+=*$", photo):
        raise invalid("Attach a JPEG crop photo.")
    base = _clean_loss_session(data.get("session"), language)
    if not data.get("session") and not text.strip() and not photo:
        return {"session": base}
    return {"session": advance_loss_session(base, text, lang=language, photo_data=photo)}


def _slot_display(entry: Any, lang: str, fallback: Any = "") -> str:
    if not entry:
        return str(fallback or "").strip()
    if isinstance(entry, str):
        return entry.strip()
    if isinstance(entry, dict):
        return str(entry.get(lang) or entry.get("value") or fallback or "").strip()
    return str(fallback or "").strip()


def submit_loss_report(store: Store, data: dict[str, Any]) -> dict[str, Any]:
    if data.get("shareConsent") is not True:
        raise invalid("Permission to share this report with district staff is required.", 403)
    req_lang = data.get("language")
    if req_lang is not None and req_lang not in ("hi", "mr"):
        raise invalid("Choose Hindi or Marathi.")
    language = "mr" if req_lang == "mr" else "hi"

    raw_fields = data.get("fields") if isinstance(data.get("fields"), dict) else {}
    crop = _slot_display(raw_fields.get("crop"), "value", data.get("crop"))
    cause = _slot_display(raw_fields.get("cause"), language, data.get("cause"))
    village = _slot_display(raw_fields.get("village"), "value", data.get("village"))
    area = _slot_display(raw_fields.get("area"), language, data.get("area"))
    loss_date = _slot_display(raw_fields.get("lossDate"), language, data.get("lossDate"))
    if not (crop and cause and village and area and loss_date):
        raise invalid("Crop, cause, village, affected area, and date of damage are required.")

    raw_id = data.get("id")
    case_id = raw_id if isinstance(raw_id, str) and MSG_ID_RE.match(raw_id) else str(uuid.uuid4())
    ref_slug = re.sub(r"[^a-zA-Z0-9]", "", case_id)[:8].upper().ljust(6, "0")
    reference_id = f"GS-CL-{ref_slug}"

    def norm_slot(slot: Any, fallback_val: str) -> dict[str, str]:
        if isinstance(slot, dict) and slot.get("value"):
            return slot
        return {"value": fallback_val, "hi": fallback_val, "mr": fallback_val}

    normalized_fields = {
        "crop": norm_slot(raw_fields.get("crop"), crop),
        "cause": norm_slot(raw_fields.get("cause"), cause),
        "village": norm_slot(raw_fields.get("village"), village),
        "area": norm_slot(raw_fields.get("area"), area),
        "lossDate": norm_slot(raw_fields.get("lossDate"), loss_date),
    }
    receipts = build_loss_receipts(normalized_fields, reference_id, language)
    photo = ""
    if isinstance(data.get("photo"), str) and data["photo"]:
        photo = data["photo"]
    elif isinstance(raw_fields.get("photo"), dict) and isinstance(raw_fields["photo"].get("dataUrl"), str):
        photo = raw_fields["photo"]["dataUrl"]

    row = store.put_case({
        "id": case_id,
        "source": "field",
        "status": "advice",
        "shareConsent": True,
        "consent": False,
        "language": language,
        "village": village,
        "crop": crop,
        "symptoms": ["Crop-loss report", cause],
        "question": receipts["summary"],
        "advice": receipts["smsCopy"],
        "photo": photo,
        "lossReport": {
            "referenceId": reference_id,
            "cause": cause,
            "area": area,
            "lossDate": loss_date,
            "readyToSubmit": True,
        },
        "smsSummary": {
            "status": "simulated",
            "text": receipts["smsCopy"],
            "whatsappText": receipts["whatsappCopy"],
        },
    })
    return {
        "case": {
            "id": row["id"],
            "status": row["status"],
            "lossReport": row["lossReport"],
            "advice": row["advice"],
        },
        "referenceId": reference_id,
        **receipts,
    }


from __future__ import annotations

import re
import uuid
from typing import Any

from ..engines.loss_form import advance_loss_session, build_loss_receipts, create_loss_session
from ..store import Store, invalid

MSG_ID_RE = re.compile(r"^[\w-]{1,100}$")


SUPPORTED_LOSS_LANGS = ("hi", "pa", "or", "bn", "mr")


def _session_text(value: Any, limit: int, default: str = "") -> str:
    return value[:limit] if isinstance(value, str) else default


def _clean_loss_session(raw: Any, language: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        return create_loss_session(language)
    lang = raw.get("lang")
    if not isinstance(lang, str) or lang not in SUPPORTED_LOSS_LANGS:
        lang = language
    fields: dict[str, Any] = {}
    raw_fields = raw.get("fields")
    if isinstance(raw_fields, dict):
        for key in ("crop", "cause", "village", "area", "lossDate", "photo"):
            entry = raw_fields.get(key)
            if isinstance(entry, dict) and isinstance(entry.get("value"), str):
                cleaned: dict[str, Any] = {"value": entry["value"][:160]}
                for lk in SUPPORTED_LOSS_LANGS:
                    if isinstance(entry.get(lk), str):
                        cleaned[lk] = entry[lk][:160]
                if key == "photo" and isinstance(entry.get("dataUrl"), str):
                    cleaned["dataUrl"] = entry["dataUrl"]
                fields[key] = cleaned
    retries = raw.get("retries")
    retries_int = max(0, min(20, int(retries))) if isinstance(retries, (int, float)) and not isinstance(retries, bool) else 0
    return {
        **create_loss_session(lang),
        "stage": raw.get("stage") if raw.get("stage") in ("collecting", "confirm", "consent", "consent_declined", "done", "cancelled") else "collecting",
        "askingField": _session_text(raw.get("askingField"), 32, "opening"),
        "fields": fields,
        "retries": retries_int,
        "summary": _session_text(raw.get("summary"), 1200),
        "readyToSubmit": raw.get("readyToSubmit") is True,
        "shareConsent": raw.get("shareConsent") is True,
        "consentAt": _session_text(raw.get("consentAt"), 64),
        "consentPurpose": _session_text(raw.get("consentPurpose"), 120),
    }


def loss_turn(data: dict[str, Any]) -> dict[str, Any]:
    req_lang = data.get("language")
    if req_lang is not None and req_lang not in SUPPORTED_LOSS_LANGS:
        raise invalid("Choose Hindi, Punjabi, Odia, Bengali, or Marathi.")
    language = req_lang if req_lang in SUPPORTED_LOSS_LANGS else "hi"
    text = "" if data.get("text") is None else str(data.get("text"))
    if len(text) > 1200:
        raise invalid("Spoken text is too long.")
    photo = data.get("photo")
    if not isinstance(photo, str):
        photo = ""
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
    if req_lang is not None and req_lang not in SUPPORTED_LOSS_LANGS:
        raise invalid("Choose Hindi, Punjabi, Odia, Bengali, or Marathi.")
    language = req_lang if req_lang in SUPPORTED_LOSS_LANGS else "hi"

    raw_fields = data.get("fields")
    if not isinstance(raw_fields, dict):
        raw_fields = {}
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

    consent_purpose = str(data.get("consentPurpose") or "crop_loss_officer_kvk_review")[:120]
    consent_at = str(data.get("consentAt") or "")[:64]
    row = store.put_case({
        "id": case_id,
        "source": "field",
        "status": "advice",
        "shareConsent": True,
        "consent": False,
        "consentAt": consent_at,
        "consentPurpose": consent_purpose,
        "farmerId": str(data.get("farmerId") or "")[:64],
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
            "consentPurpose": consent_purpose,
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
            "consentAt": row["consentAt"],
            "consentPurpose": row["consentPurpose"],
        },
        "referenceId": reference_id,
        "consentAt": row["consentAt"],
        "consentPurpose": row["consentPurpose"],
        **receipts,
    }


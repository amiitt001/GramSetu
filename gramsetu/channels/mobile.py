from __future__ import annotations

from typing import Any

from ..engines.dialogue import LINES, advance_call, create_call, identify_symptoms
from ..engines.field_advice import field_advice
from ..store import Store, invalid


def mobile_answer(data: dict[str, Any]) -> dict[str, Any]:
    question = data.get("question")
    language = data.get("language", "hi")
    crop = data.get("crop", "")
    scenario = data.get("scenario", "baseline")
    if not isinstance(question, str) or not question.strip() or len(question) > 1200:
        raise invalid("Enter a short crop question.")
    if language not in ("hi", "mr") or scenario not in ("baseline", "dry", "rain") or not isinstance(crop, str) or len(crop) > 160:
        raise invalid("Invalid field context.")

    context = {"crop": crop, "soilMoisture": {"dry": "dry", "rain": "wet"}.get(scenario), "forecast": scenario}
    result = field_advice(question, language, context)
    symptoms = identify_symptoms(question)
    if result["intent"] == "unknown":
        observation = advance_call({**create_call(), "stage": "insects", "lang": language, "facts": {"crop": crop, "symptoms": symptoms}}, question)
        possible_whitefly = crop == "Cotton" and observation["facts"].get("insects") == "Small white insects"
        result["intent"] = "leaf-inspection" if possible_whitefly else "expert-review"
        result["text"] = LINES[language]["white"] if possible_whitefly else LINES[language]["unclear"]
        result["audioPath"] = f"/audio/{language}-{'white' if possible_whitefly else 'unclear'}.mp3"
    return {**result, "symptoms": symptoms}


def mobile_report(store: Store, data: dict[str, Any]) -> dict[str, Any]:
    if data.get("shareConsent") is not True:
        raise invalid("Permission to share with district staff is required.", 403)
    if data.get("type") not in ("question", "harvest", "civic"):
        raise invalid("Choose a report type.")
    answer = mobile_answer(data) if data.get("type") == "question" else None
    row = store.put_case({
        **data,
        "source": "field",
        "status": "advice",
        "consent": False,
        "advice": answer["text"] if answer else data.get("advice"),
        "symptoms": answer["symptoms"] if answer else data.get("symptoms"),
    })
    return {"case": {"id": row["id"], "status": row["status"], "harvest": row["harvest"], "advice": row["advice"], "symptoms": row["symptoms"]}}


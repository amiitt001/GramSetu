from __future__ import annotations

import json
import logging
import os
from typing import Any

from ..engines.knowledge_base import APPROVED_ADVISORIES, APPROVED_DISEASES, MANDI_PRICES, sanitize_for_tts

logger = logging.getLogger("gramsetu.gemini")

LANG_NAMES = {
    "hi": "Hindi (Devanagari script)",
    "pa": "Punjabi (Gurmukhi script)",
    "or": "Odia (Odia script)",
    "bn": "Bengali (Bengali script)",
    "mr": "Marathi (Devanagari script)",
}


def gemini_configured() -> bool:
    return bool((os.environ.get("GEMINI_API_KEY") or "").strip())


def grounded_reply(query: str, lang: str = "hi", crop: str = "", location: str = "") -> dict[str, Any] | None:
    """Query Gemini grounded strictly in the approved KB when GEMINI_API_KEY is present."""
    api_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key or not query.strip():
        return None
    try:
        from google import genai
    except ImportError:
        return None

    kb_context = {
        "advisories": APPROVED_ADVISORIES.get(crop) if crop in APPROVED_ADVISORIES else APPROVED_ADVISORIES,
        "diseases": [
            {"id": d["id"], "crops": d["crops"], "name": d["name"].get(lang, d["name"]["hi"]), "what_to_do": d["what_to_do"].get(lang, d["what_to_do"]["hi"]), "when_to_do": d["when_to_do"].get(lang, d["when_to_do"]["hi"])}
            for d in APPROVED_DISEASES
        ],
        "mandi_prices": {k: {"market": v["market"], "price": v["words"].get(lang, v["words"]["hi"])} for k, v in MANDI_PRICES.items()},
    }

    system_prompt = (
        "You are GramSetu, a warm voice assistant for Indian farmers. "
        f"Reply ONLY in {LANG_NAMES.get(lang, 'Hindi (Devanagari script)')}. "
        "Keep it to 2-3 short spoken sentences for text-to-speech. "
        "No markdown, no bullet points, no emojis, no symbols, no digits (write numbers in words). "
        "ONLY use pesticide, fungicide, or fertiliser doses present in the APPROVED_KB JSON below. "
        "If the question is outside the approved KB or serious, advise contacting Krishi Vigyan Kendra (KVK). "
        "If the topic is outside farming, government schemes, or mandi prices, politely redirect back to farming.\n"
        f"APPROVED_KB: {json.dumps(kb_context, ensure_ascii=False)}"
    )
    user_prompt = f"Farmer crop: {crop or 'unknown'}, village/location: {location or 'unknown'}. Question: {query}"

    try:
        client = genai.Client(api_key=api_key)
        model = os.environ.get("GEMINI_MODEL") or "gemini-2.5-flash"
        resp = client.models.generate_content(
            model=model,
            contents=f"{system_prompt}\n\n{user_prompt}",
        )
        text = sanitize_for_tts(getattr(resp, "text", "") or "")
        if not text:
            return None
        return {"tool": "gemini_kb_rag", "spoken": text, "kbVerified": True}
    except Exception as exc:
        logger.warning("Gemini grounded reply fallback triggered: %s", type(exc).__name__)
        return None


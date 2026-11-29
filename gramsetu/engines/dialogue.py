from __future__ import annotations

import re
from typing import Any

from .field_advice import FIELD_PROMPTS, FIELD_RECORDINGS, FIELD_TOPICS, field_advice

LINES: dict[str, dict[str, str]] = {
    "hi": {
        "language": "नमस्ते। हिंदी के लिए 1 दबाएँ। मराठीसाठी 2 दाबा.",
        "problem": "कौन सी फसल है, और आपको क्या दिख रहा है?",
        "confirm": "आपने कपास कहा था?",
        "crop": "अपनी फसल का नाम एक बार फिर बताइए।",
        "duration": "कब से ऐसा दिख रहा है?",
        "insects": "पत्ता पलटकर देखिए। नीचे कोई कीड़ा दिख रहा है?",
        "white": "सफेद मक्खी हो सकती है। पास के कुछ और पौधों के पत्ते पलटकर देखिए। सिर्फ पीलापन देखकर दवा मत छिड़किए।",
        "unclear": "कारण अभी साफ़ नहीं है। सिर्फ इन लक्षणों के आधार पर दवा मत छिड़किए। चाहें तो कृषि अधिकारी आपको वापस फ़ोन कर सकते हैं।",
        "menu": "सलाह फिर से सुनने के लिए 1 दबाएँ। अधिकारी से बात करने के लिए 2 दबाएँ।",
        "consent": "क्या अधिकारी के फ़ोन के लिए आपका नंबर और गाँव सहेज सकते हैं? हाँ के लिए 1, नहीं के लिए 2 दबाएँ।",
        "village": "आपके गाँव का नाम क्या है?",
        "saved": "धन्यवाद। अधिकारी के फ़ोन का आपका अनुरोध दर्ज हो गया है।",
        "declined": "ठीक है। आपका नंबर और गाँव नहीं सहेजे गए। धन्यवाद।",
        "recovery": "आपकी बात साफ़ नहीं सुनाई दी। फिर कोशिश करने के लिए 1 या अधिकारी के फ़ोन के लिए 2 दबाएँ।",
        "repeat": "साफ़ सुनाई नहीं दिया।",
        "languageHint": "हिंदी या मराठी भी कह सकते हैं।",
        "problemHint": "इस नमूने में कपास के पत्ते पीले और मुड़े हों तो 1 दबाएँ। भाषा बदलने के लिए कभी भी तारा दबाएँ।",
        "confirmHint": "हाँ के लिए 1, नहीं के लिए 2 दबाएँ।",
        "cropHint": "कपास के लिए 1 या सोयाबीन के लिए 2 दबाएँ।",
        "durationHint": "तीन दिन के लिए 1, एक हफ़्ते के लिए 2 दबाएँ।",
        "insectsHint": "आराम से देखिए। छोटे सफेद कीड़ों के लिए 1, कीड़े न दिखें तो 2, पता न हो तो 3 दबाएँ।",
        "villageHint": "इस नमूने में सोनगाँव के लिए 1 या खेड़ के लिए 2 दबाएँ।",
        "cotton": "मेरे कपास के पत्ते पीले पड़ रहे हैं और मुड़ रहे हैं।",
        "soy": "सोयाबीन",
        "cottonName": "कपास",
        "three": "तीन दिन से।",
        "week": "एक हफ़्ते से।",
        "yes": "हाँ",
        "no": "नहीं",
        "whiteReply": "छोटे सफेद कीड़े हैं।",
        "unknown": "पता नहीं।",
        "replay": "सलाह फिर से सुनाएँ",
        "officer": "अधिकारी से बात करनी है",
        "retry": "फिर कोशिश करें",
    },
    "mr": {
        "language": "नमस्ते। हिंदी के लिए 1 दबाएँ। मराठीसाठी 2 दाबा.",
        "problem": "कोणते पीक आहे आणि तुम्हाला काय दिसत आहे?",
        "confirm": "तुम्ही कापूस म्हणालात का?",
        "crop": "तुमच्या पिकाचे नाव पुन्हा एकदा सांगा.",
        "duration": "हे किती दिवसांपासून दिसत आहे?",
        "insects": "पान उलटून पाहा. खालच्या बाजूला काही किडे दिसतात का?",
        "white": "पांढरी माशी असू शकते. जवळच्या आणखी काही झाडांची पाने उलटून पाहा. फक्त पानांचा पिवळेपणा पाहून औषध फवारू नका.",
        "unclear": "कारण अजून स्पष्ट नाही. फक्त या लक्षणांवरून औषध फवारू नका. तुम्हाला हवे असल्यास कृषी अधिकारी तुम्हाला फोन करू शकतात.",
        "menu": "सल्ला पुन्हा ऐकण्यासाठी 1 दाबा. अधिकाऱ्यांशी बोलण्यासाठी 2 दाबा.",
        "consent": "अधिकाऱ्यांनी फोन करण्यासाठी तुमचा नंबर आणि गावाचे नाव नोंदवू का? हो साठी 1, नाही साठी 2 दाबा.",
        "village": "तुमच्या गावाचे नाव काय आहे?",
        "saved": "धन्यवाद. अधिकाऱ्यांच्या फोनसाठी तुमची विनंती नोंदवली आहे.",
        "declined": "ठीक आहे. तुमचा नंबर आणि गावाचे नाव नोंदवलेले नाही. धन्यवाद.",
        "recovery": "तुमचे बोलणे स्पष्ट ऐकू आले नाही. पुन्हा प्रयत्न करण्यासाठी 1 किंवा अधिकाऱ्यांच्या फोनसाठी 2 दाबा.",
        "repeat": "स्पष्ट ऐकू आले नाही.",
        "languageHint": "हिंदी किंवा मराठी असेही सांगू शकता.",
        "problemHint": "या नमुन्यात कपाशीची पाने पिवळी आणि वाकडी असतील तर 1 दाबा. भाषा बदलण्यासाठी कधीही तारका दाबा.",
        "confirmHint": "हो साठी 1, नाही साठी 2 दाबा.",
        "cropHint": "कापसासाठी 1 किंवा सोयाबीनसाठी 2 दाबा.",
        "durationHint": "तीन दिवसांसाठी 1, एका आठवड्यासाठी 2 दाबा.",
        "insectsHint": "सावकाश पाहा. छोटे पांढरे किडे असतील तर 1, दिसत नसतील तर 2, माहीत नसेल तर 3 दाबा.",
        "villageHint": "या नमुन्यात सोनगावसाठी 1 किंवा खेडसाठी 2 दाबा.",
        "cotton": "माझ्या कपाशीची पाने पिवळी पडत आहेत आणि वाकडी होत आहेत.",
        "soy": "सोयाबीन",
        "cottonName": "कापूस",
        "three": "तीन दिवसांपासून.",
        "week": "एका आठवड्यापासून.",
        "yes": "हो",
        "no": "नाही",
        "whiteReply": "छोटे पांढरे किडे आहेत.",
        "unknown": "माहीत नाही.",
        "replay": "सल्ला पुन्हा ऐकवा",
        "officer": "अधिकाऱ्यांशी बोलायचे आहे",
        "retry": "पुन्हा प्रयत्न करा",
    },
}

REPLY_OPTIONS: dict[str, list[tuple[str, str]]] = {
    "language": [("हिंदी", "Hindi"), ("मराठी", "Marathi")],
    "problem": [("cotton", "Cotton with yellow, curling leaves")],
    "crop": [("cottonName", "Cotton"), ("soy", "Soybean")],
    "confirm": [("yes", "Yes, cotton"), ("no", "Correct the crop")],
    "duration": [("three", "Three days"), ("week", "One week")],
    "insects": [("whiteReply", "Small white insects"), ("no", "No insects"), ("unknown", "Unsure")],
    "advice": [("replay", "Replay advice"), ("officer", "Request callback")],
    "consent": [("yes", "Allow callback"), ("no", "Decline")],
    "village": [("सोनगाव", "Songaon"), ("खेड", "Khed")],
    "recovery": [("retry", "Try again"), ("officer", "Request callback")],
}

DEMO_RECORDINGS: dict[str, dict[str, str]] = {}
for _lang, _t in LINES.items():
    _records = {**_t, "whiteMenu": _t["white"] + " " + _t["menu"], "unclearMenu": _t["unclear"] + " " + _t["menu"]}
    for _id in ("language", "problem", "confirm", "crop", "duration", "insects", "whiteMenu", "unclearMenu", "consent", "village"):
        _records["repeat-" + _id] = _t["repeat"] + " " + _records[_id]
    DEMO_RECORDINGS[_lang] = {phrase: f"/audio/{_lang}-{rid}.mp3" for rid, phrase in _records.items()}


def _audio_file(lang: str, key: str) -> str:
    return f"/audio/{lang}-{key}.mp3"


def _audio_key(s: dict[str, Any]) -> str:
    if s["stage"] == "advice":
        return "whiteMenu" if (s["facts"].get("insects") == "Small white insects" and s["facts"].get("crop") == "Cotton") else "unclearMenu"
    if s["stage"] == "done":
        return "saved" if s.get("callback") else "declined"
    return s["stage"]


def render_call(s: dict[str, Any]) -> dict[str, Any]:
    t = LINES[s["lang"]]
    field = FIELD_PROMPTS[s["lang"]]
    recordings = FIELD_RECORDINGS[s["lang"]]
    if s["stage"] == "field":
        prompt = field["retry"] if s["retries"] else field["followup"]
        labels = ["Irrigation", "Weather", "Yield example", "Crop choice"]
        return {
            **s,
            "prompt": prompt,
            "audioPath": recordings[prompt],
            "keypadHint": field["help"],
            "hintAudioPath": recordings[field["help"]],
            "extraHint": "",
            "choices": [
                {"key": str(i + 1), "text": field["questions"][topic], "label": labels[i]}
                for i, topic in enumerate(FIELD_TOPICS)
            ],
        }
    extra_hint = field["moreHint"] if s["stage"] == "advice" else ""
    more_choice = {"key": "3", "text": field["askMore"], "label": "Ask a field question"}
    key = _audio_key(s)
    advice_key = "white" if key == "whiteMenu" else "unclear"
    field_answer = field_advice(s["fieldQuestion"], s["lang"], {"crop": s["facts"].get("crop")}) if (s["stage"] == "advice" and s.get("fieldQuestion")) else None
    advice = (field_answer["text"] if field_answer else t[advice_key]) if s["stage"] == "advice" else s["advice"]
    base = f"{advice} {t['menu']}" if s["stage"] == "advice" else t[key]
    hint_key = s["stage"] + "Hint"
    repeat = s["retries"] > 0 and s["stage"] != "recovery"
    choices = [
        {"key": str(i + 1), "text": t.get(cid, cid), "label": label}
        for i, (cid, label) in enumerate(REPLY_OPTIONS.get(s["stage"], []))
    ]
    if s["stage"] == "advice":
        choices.append(more_choice)
    return {
        **s,
        "advice": advice,
        "prompt": field_answer["text"] if field_answer else ((t["repeat"] + " " if repeat else "") + base),
        "extraHint": extra_hint,
        "extraHintAudioPath": recordings.get(extra_hint),
        "choices": choices,
        "keypadHint": t["menu"] if field_answer else t.get(hint_key, ""),
        "hintAudioPath": _audio_file(s["lang"], "menu") if field_answer else (_audio_file(s["lang"], hint_key) if hint_key in t else None),
        "audioPath": field_answer["audioPath"] if field_answer else _audio_file(s["lang"], ("repeat-" if repeat else "") + key),
    }


def create_call() -> dict[str, Any]:
    return render_call({
        "stage": "language",
        "lang": "hi",
        "retries": 0,
        "facts": {"crop": "", "symptoms": [], "duration": "", "insects": ""},
        "callback": None,
        "consent": False,
        "advice": "",
    })


def _clean(t: Any) -> str:
    return re.sub(r"[।.!?]+$", "", str(t or "").strip().lower()).strip()


COTTON_RE = re.compile(r"cotton|kap[au]+s|कपा[सश]|काप[ूुसश]|कपाशी|रूई|नरमा", re.I)
SOY_RE = re.compile(r"soy(?:bean|abean)?|सोया?ब[ीि]न", re.I)
OTHER_CROPS = [
    (re.compile(r"गेहूँ|गेहूं|गहू|wheat", re.I), "Wheat"),
    (re.compile(r"भात|धान|rice|paddy", re.I), "Rice"),
    (re.compile(r"मकई|मक्का|मका|maize|corn", re.I), "Maize"),
    (re.compile(r"टमाटर|टोमॅटो|tomato", re.I), "Tomato"),
]
NEGATIVE_RE = re.compile(r"^(?:नहीं|नही|नाही|no|nah[iy]?|nahi|नको)(?:$|[\s,.।])", re.I)
AFFIRMATIVE_RE = re.compile(r"^(?:हाँ|हां|हा|होय?|जी|yes|haan|han|ho)(?:$|[\s,.।])", re.I)
OFFICER_RE = re.compile(r"अधिकार|अधिकाऱ|callback|call back|officer|phone me|फ़ोन चाहिए|फोन हवा", re.I)


def _infer_crop(t: str) -> str:
    if COTTON_RE.search(t):
        return "Cotton"
    if SOY_RE.search(t):
        return "Soybean"
    for pat, name in OTHER_CROPS:
        if pat.search(t):
            return name
    return ""


def identify_symptoms(t: str) -> list[str]:
    items: list[str] = []
    if re.search(r"yellow|peel|pil[aei]|पी[लळ]|पील|पिवळ", t, re.I):
        items.append("Yellowing leaves")
    if re.search(r"curl|murh?|mu[ड़ड]|mud|मु[डड़]|मुर[डड़]|वाकड|गुंडाळ|वळ|ऐंठ", t, re.I):
        items.append("Curling leaves")
    return items


def _language_of(t: str) -> str:
    if re.match(r"^(?:please |speak |switch to |change to )?(?:मराठी(?:त)?|marathi)(?:$|\s+(?:में|मधे|मध्ये|please|भाषा|बोल|कर))", t, re.I):
        return "mr"
    if re.match(r"^(?:please |speak |switch to |change to )?(?:हिंदी|हिन्दी|हिंदीत|hindi)(?:$|\s+(?:में|मधे|मध्ये|please|भाषा|बोल|कर))", t, re.I):
        return "hi"
    return ""


def _fail(s: dict[str, Any]) -> dict[str, Any]:
    if s["stage"] == "recovery":
        return render_call(s)
    if s["retries"] >= 1:
        return render_call({**s, "stage": "recovery", "retryStage": s["stage"], "retries": 0})
    return render_call({**s, "retries": s["retries"] + 1})


def _apply_input(previous: dict[str, Any], raw_input: str, *, noisy: bool, confidence: float) -> dict[str, Any]:
    if previous["stage"] == "done":
        return previous
    s = {**previous, "facts": {**previous["facts"], "symptoms": list(previous["facts"].get("symptoms", []))}}
    t = _clean(raw_input)
    key = t if re.match(r"^[0-9*#]$", t) else ""
    pick = next((c for c in s["choices"] if c["key"] == key), None)
    answer = _clean(pick["text"]) if pick else t

    def goto(stage: str) -> dict[str, Any]:
        return render_call({**s, "stage": stage, "retries": 0})

    if not key and (noisy or not t):
        return _fail(s)
    if key == "*" and s["stage"] != "language":
        s["resumeStage"] = s["stage"]
        return goto("language")
    language = _language_of(t) or (("hi" if key == "1" else ("mr" if key == "2" else "")) if s["stage"] == "language" else "")
    if language:
        s["lang"] = language
        nxt = (s.get("resumeStage") or "problem") if s["stage"] == "language" else s["stage"]
        s["resumeStage"] = None
        return goto(nxt)
    if key and not pick:
        return _fail(s)

    uncertain = not key and (0 < confidence < 0.55)
    if uncertain and s["stage"] != "problem":
        return _fail(s)
    if s["stage"] == "advice" and (key == "3" or answer == _clean(FIELD_PROMPTS[s["lang"]]["askMore"])):
        return goto("field")

    direct_question = not key and s["stage"] in ("advice", "problem") and bool(
        re.search(r"[?？]|कब|कितन|कौन|क्या|कैसे|कधी|किती|काय|कोण|कसे|when|how|what|should|kitn|kab|kya|weather|yield|irrigation", t, re.I)
    )
    if not uncertain and (s["stage"] == "field" or direct_question):
        query = FIELD_TOPICS[int(key) - 1] if (s["stage"] == "field" and pick) else t
        result = field_advice(query, s["lang"], {"crop": s["facts"].get("crop")})
        if result["intent"] != "unknown":
            s["facts"]["crop"] = _infer_crop(t) or s["facts"].get("crop", "")
            s["fieldQuestion"] = query
            s["facts"]["description"] = pick["text"] if pick else str(raw_input)[:350]
            return goto("advice")
        if s["stage"] == "field":
            return _fail(s)

    stage = s["stage"]
    if stage == "problem":
        crop = _infer_crop(answer)
        symptoms = identify_symptoms(answer)
        if not crop and not symptoms:
            return _fail(s)
        s["facts"]["crop"] = crop
        s["facts"]["symptoms"] = symptoms
        s["facts"]["description"] = pick["text"] if pick else str(raw_input).strip()[:350]
        if not crop or (uncertain and crop == "Cotton"):
            return goto("confirm")
        if uncertain:
            return goto("crop")
        return goto("duration")
    if stage == "confirm":
        if key == "1" or AFFIRMATIVE_RE.search(answer):
            s["facts"]["crop"] = "Cotton"
            return goto("duration")
        inferred = _infer_crop(answer)
        if inferred:
            s["facts"]["crop"] = inferred
            return goto("duration")
        if key == "2" or NEGATIVE_RE.search(answer):
            return goto("crop")
        return _fail(s)
    if stage == "crop":
        if not re.search(r"[A-Za-z\u0900-\u097F]", answer):
            return _fail(s)
        s["facts"]["crop"] = _infer_crop(answer) or str(raw_input).strip()[:65]
        return goto("duration")
    if stage == "duration":
        if not re.search(r"दिन|दिवस|तास|आठवड|हफ़?्त|हप्ता|महि|मह[ीि]न|काल|कल|परवा|आज|morning|yesterday|today|days?|weeks?|month|din|teen|तीन|pata nahi|पता नहीं|माहीत नाही|hour|सुबह|सकाळ", answer, re.I):
            return _fail(s)
        s["facts"]["duration"] = pick["text"] if pick else str(raw_input).strip()[:100]
        return goto("insects")
    if stage == "insects":
        if re.search(r"पता न|मालूम न|माही?त न|माहित न|pata na|unsure|don't know|not sure|cannot tell", answer, re.I):
            s["facts"]["insects"] = "Unsure"
        elif NEGATIVE_RE.search(answer) or re.search(r"नहीं|नही|नाही|नसत|नसले|no (?:white|insects|bugs)|नज़र नहीं|नजर नही|cannot see|can.t see|not see", answer, re.I):
            s["facts"]["insects"] = "None seen"
        elif re.search(r"white|सफे[दध]|सफ़ेद|सफेद|पांढर|saf[ea]d", answer, re.I) and re.search(r"की[डड़]|कि[डड़]|किड|मक्ख|माशी|insects?|bug|flies|fly|keed|kide|kira|कीट", answer, re.I):
            s["facts"]["insects"] = "Small white insects"
        elif re.search(r"की[डड़]|किड|insect|bug|हो|हाँ|yes", answer, re.I):
            s["facts"]["insects"] = "Other insects"
        else:
            return _fail(s)
        return goto("advice")
    if stage == "advice":
        if key == "1" or re.search(r"पुन|फिर|दोबारा|replay|repeat", answer, re.I):
            return goto("advice")
        if key == "2" or OFFICER_RE.search(answer):
            return goto("consent")
        return _fail(s)
    if stage == "recovery":
        if key == "1" or re.search(r"पुन|फिर|retry|try again", answer, re.I):
            return goto(s.get("retryStage") or "problem")
        if key == "2" or OFFICER_RE.search(answer):
            return goto("consent")
        return _fail(s)
    if stage == "consent":
        if key == "2" or NEGATIVE_RE.search(answer) or re.search(r"नहीं|नही|नाही|नको|मत सहेज|मत रख|मत कर|do not|don't|no thanks", answer, re.I):
            s["consent"] = False
            return goto("done")
        if key == "1" or re.search(r"^(?:हाँ|हां|हा|होय?|yes|haan|han|ho|जी हाँ|जी हां|जी हा)(?:$|[\s,.।])", answer, re.I):
            s["consent"] = True
            return goto("village")
        return _fail(s)
    if stage == "village":
        if not s.get("consent") or not re.search(r"[A-Za-z\u0900-\u097F]", answer):
            return _fail(s)
        village = pick["label"] if pick else str(raw_input).strip()[:100]
        s["callback"] = {"village": village, "consent": True}
        return goto("done")
    return _fail(s)


def advance_call(previous: dict[str, Any], raw_input: str, *, noisy: bool = False, confidence: float = 1.0, normalized: str = "") -> dict[str, Any]:
    native = _apply_input(previous, raw_input, noisy=noisy, confidence=confidence)
    if normalized and not noisy and native["retries"] > previous["retries"] and previous["stage"] != "village":
        translated = _apply_input(previous, normalized, noisy=noisy, confidence=confidence)
        if translated["stage"] != previous["stage"] and translated["stage"] != "recovery":
            return translated
    return native


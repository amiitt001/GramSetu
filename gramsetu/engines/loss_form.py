from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

LOSS_FORM_SCHEMA: dict[str, Any] = {
    "id": "crop-loss-v1",
    "title": {
        "hi": "फसल नुकसान रिपोर्ट",
        "pa": "ਫ਼ਸਲ ਨੁਕਸਾਨ ਰਿਪੋਰਟ",
        "or": "ଫସଲ କ୍ଷତି ରିପୋର୍ଟ",
        "bn": "ফসলের ক্ষতির রিপোর্ট",
        "mr": "पीक नुकसान अहवाल",
        "en": "Crop-loss report",
    },
    "fields": [
        {
            "key": "crop",
            "required": True,
            "label": {"hi": "फसल", "pa": "ਫ਼ਸਲ", "or": "ଫସଲ", "bn": "ফসল", "mr": "पीक", "en": "Crop"},
            "prompt": {
                "hi": "किस फसल को नुकसान हुआ है? जैसे गेहूँ, कपास, सोयाबीन या धान।",
                "pa": "ਕਿਹੜੀ ਫ਼ਸਲ ਨੂੰ ਨੁਕਸਾਨ ਹੋਇਆ ਹੈ? ਜਿਵੇਂ ਕਣਕ, ਨਰਮਾ, ਸੋਇਆਬੀਨ ਜਾਂ ਝੋਨਾ।",
                "or": "କେଉଁ ଫସଲର କ୍ଷତି ହୋଇଛି? ଯେମିତି ଗହମ, କପା, ସୋୟାବିନ୍ କିମ୍ବା ଧାନ।",
                "bn": "কোন ফসলের ক্ষতি হয়েছে? যেমন গম, তুলা, সয়াবিন বা ধান।",
                "mr": "कोणत्या पिकाचे नुकसान झाले आहे? जसे की गहू, कापूस, सोयाबीन किंवा भात.",
            },
        },
        {
            "key": "cause",
            "required": True,
            "label": {"hi": "नुकसान का कारण", "pa": "ਨੁਕਸਾਨ ਦਾ ਕਾਰਨ", "or": "କ୍ଷତିର କାରଣ", "bn": "ক্ষতির কারণ", "mr": "नुकसानीचे कारण", "en": "Cause of damage"},
            "prompt": {
                "hi": "नुकसान किस वजह से हुआ? जैसे अधिक बारिश, ओलावृष्टि, सूखा या कीड़े।",
                "pa": "ਨੁਕਸਾਨ ਕਿਸ ਕਰਕੇ ਹੋਇਆ? ਜਿਵੇਂ ਜ਼ਿਆਦਾ ਮੀਂਹ, ਗੜ੍ਹੇਮਾਰੀ, ਸੋਕਾ ਜਾਂ ਕੀੜੇ।",
                "or": "କ୍ଷତି କିପରି ହେଲା? ଯେମିତି ଅଧିକ ବର୍ଷା, କୁଆପଥର, ମରୁଡ଼ି କିମ୍ବା ପୋକ।",
                "bn": "ক্ষতি কী কারণে হয়েছে? যেমন বেশি বৃষ্টি, শিলাবৃষ্টি, খরা বা পোকা।",
                "mr": "नुकसान कशामुळे झाले? जसे की जास्त पाऊस, गारपीट, दुष्काळ किंवा कीड.",
            },
        },
        {
            "key": "village",
            "required": True,
            "label": {"hi": "गाँव", "pa": "ਪਿੰਡ", "or": "ଗାଁ", "bn": "গ্রাম", "mr": "गाव", "en": "Village"},
            "prompt": {
                "hi": "आपके गाँव का नाम क्या है?",
                "pa": "ਤੁਹਾਡੇ ਪਿੰਡ ਦਾ ਨਾਮ ਕੀ ਹੈ?",
                "or": "ଆପଣଙ୍କ ଗାଁର ନାମ କଣ?",
                "bn": "আপনার গ্রামের নাম কী?",
                "mr": "तुमच्या गावाचे नाव काय आहे?",
            },
        },
        {
            "key": "area",
            "required": True,
            "label": {"hi": "प्रभावित रकबा", "pa": "ਪ੍ਰਭਾਵਿਤ ਰਕਬਾ", "or": "କ୍ଷତିଗ୍ରସ୍ତ ଅଞ୍ଚଳ", "bn": "ক্ষতিগ্রস্ত জমি", "mr": "बाधित क्षेत्र", "en": "Affected area"},
            "prompt": {
                "hi": "कितने एकड़ या हेक्टेयर में नुकसान हुआ है?",
                "pa": "ਕਿੰਨੇ ਏਕੜ ਜਾਂ ਹੈਕਟੇਅਰ ਵਿੱਚ ਨੁਕਸਾਨ ਹੋਇਆ ਹੈ?",
                "or": "କେତେ ଏକର କିମ୍ବା ହେକ୍ଟରରେ କ୍ଷତି ହୋଇଛି?",
                "bn": "কত একর বা হেক্টর জমিতে ক্ষতি হয়েছে?",
                "mr": "किती एकर किंवा हेक्टर क्षेत्राचे नुकसान झाले आहे?",
            },
        },
        {
            "key": "lossDate",
            "required": True,
            "label": {"hi": "नुकसान की तारीख", "pa": "ਨੁਕਸਾਨ ਦੀ ਤਾਰੀਖ", "or": "କ୍ଷତିର ତାରିଖ", "bn": "ক্ষতির তারিখ", "mr": "नुकसानीची तारीख", "en": "Date of damage"},
            "prompt": {
                "hi": "यह नुकसान कब हुआ? जैसे कल, आज या तारीख बोलें।",
                "pa": "ਇਹ ਨੁਕਸਾਨ ਕਦੋਂ ਹੋਇਆ? ਜਿਵੇਂ ਕੱਲ੍ਹ, ਅੱਜ ਜਾਂ ਤਾਰੀਖ ਦੱਸੋ।",
                "or": "ଏହି କ୍ଷତି କେବେ ହେଲା? ଯେମିତି କାଲି, ଆଜି କିମ୍ବା ତାରିଖ କୁହନ୍ତୁ।",
                "bn": "এই ক্ষতি কবে হয়েছে? যেমন গতকাল, আজ বা তারিখ বলুন।",
                "mr": "हे नुकसान कधी झाले? जसे की काल, आज किंवा तारीख सांगा.",
            },
        },
        {
            "key": "photo",
            "required": False,
            "label": {"hi": "खेत की फोटो (वैकल्पिक)", "pa": "ਖੇਤ ਦੀ ਫੋਟੋ (ਵਿਕਲਪਿਕ)", "or": "କ୍ଷେତର ଫଟୋ (ଇଚ୍ଛାଧୀନ)", "bn": "জমির ছবি (ঐচ্ছিক)", "mr": "शेताचा फोटो (ऐच्छिक)", "en": "Field photo (optional)"},
            "prompt": {
                "hi": 'क्या आपके पास खेत की फोटो है? फोटो जोड़ें, या आगे बढ़ने के लिए "नहीं" बोलें।',
                "pa": 'ਕੀ ਤੁਹਾਡੇ ਕੋਲ ਖੇਤ ਦੀ ਫੋਟੋ ਹੈ? ਫੋਟੋ ਜੋੜੋ, ਜਾਂ ਅੱਗੇ ਵਧਣ ਲਈ "ਨਹੀਂ" ਬੋਲੋ।',
                "or": 'ଆପଣଙ୍କ ପାଖରେ କ୍ଷେତର ଫଟୋ ଅଛି କି? ଫଟୋ ଯୋଡ଼ନ୍ତୁ, କିମ୍ବା ଆଗକୁ ଯିବା ପାଇଁ "ନାହିଁ" କୁହନ୍ତୁ।',
                "bn": 'আপনার কাছে কি জমির ছবি আছে? ছবি যোগ করুন, বা এগিয়ে যেতে "না" বলুন।',
                "mr": 'तुमच्याकडे शेताचा फोटो आहे का? फोटो जोडा, किंवा पुढे जाण्यासाठी "नाही" म्हणा.',
            },
        },
    ],
}

LOSS_COPY: dict[str, dict[str, Any]] = {
    "hi": {
        "opening": "नमस्ते। बताइए आपकी किस फसल को और कैसे नुकसान हुआ है?",
        "openingHint": 'जैसे बोलें: "कल की बारिश से मेरे गेहूँ की फसल खराब हो गई।"',
        "retry": "बात साफ़ समझ नहीं आई। कृपया एक बार फिर आराम से बोलें।",
        "confirmAsk": "क्या यह पूरी जानकारी सही है? हाँ बोलें, या जो बदलना हो वह बोलें।",
        "saved": "धन्यवाद। आपकी फसल नुकसान रिपोर्ट तैयार हो गई है और कृषि अधिकारी के लिए दर्ज कर ली गई है।",
        "correctionAck": "बदलाव दर्ज कर लिया है। ",
        "summaryPrefix": "कृपया सुनकर पुष्टि करें। ",
        "smsHeader": "ग्रामसेतु फसल नुकसान पावती",
        "whatsappHeader": "🌾 *ग्रामसेतु फसल नुकसान रिपोर्ट (समीक्षा हेतु तैयार)*",
    },
    "pa": {
        "opening": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ। ਦੱਸੋ ਤੁਹਾਡੀ ਕਿਹੜੀ ਫ਼ਸਲ ਨੂੰ ਅਤੇ ਕਿਵੇਂ ਨੁਕਸਾਨ ਹੋਇਆ ਹੈ?",
        "openingHint": 'ਜਿਵੇਂ ਬੋਲੋ: "ਕੱਲ੍ਹ ਦੇ ਮੀਂਹ ਨਾਲ ਮੇਰੀ ਕਣਕ ਦੀ ਫ਼ਸਲ ਖ਼ਰਾਬ ਹੋ ਗਈ।"',
        "retry": "ਗੱਲ ਸਾਫ਼ ਸਮਝ ਨਹੀਂ ਆਈ। ਕਿਰਪਾ ਕਰਕੇ ਦੁਬਾਰਾ ਹੌਲੀ ਬੋਲੋ।",
        "confirmAsk": "ਕੀ ਇਹ ਸਾਰੀ ਜਾਣਕਾਰੀ ਸਹੀ ਹੈ? ਹਾਂ ਬੋਲੋ, ਜਾਂ ਜੋ ਬਦਲਣਾ ਹੈ ਉਹ ਦੱਸੋ।",
        "saved": "ਧੰਨਵਾਦ। ਤੁਹਾਡੀ ਫ਼ਸਲ ਨੁਕਸਾਨ ਰਿਪੋਰਟ ਤਿਆਰ ਹੋ ਗਈ ਹੈ ਅਤੇ ਖੇਤੀਬਾੜੀ ਅਧਿਕਾਰੀ ਲਈ ਦਰਜ ਕਰ ਲਈ ਗਈ ਹੈ।",
        "correctionAck": "ਬਦਲਾਅ ਦਰਜ ਕਰ ਲਿਆ ਹੈ। ",
        "summaryPrefix": "ਕਿਰਪਾ ਕਰਕੇ ਸੁਣ ਕੇ ਪੁਸ਼ਟੀ ਕਰੋ। ",
        "smsHeader": "ਗ੍ਰਾਮਸੇਤੂ ਫ਼ਸਲ ਨੁਕਸਾਨ ਰਸੀਦ",
        "whatsappHeader": "🌾 *ਗ੍ਰਾਮਸੇਤੂ ਫ਼ਸਲ ਨੁਕਸਾਨ ਰਿਪੋਰਟ*",
    },
    "or": {
        "opening": "ନମସ୍କାର। ଆପଣଙ୍କ କେଉଁ ଫସଲର ଏବଂ କିପରି କ୍ଷତି ହୋଇଛି କୁହନ୍ତୁ?",
        "openingHint": 'ଯେମିତି କୁହନ୍ତୁ: "କାଲିର ବର୍ଷାରେ ମୋ ଗହମ ଫସଲ ନଷ୍ଟ ହୋଇଗଲା।"',
        "retry": "କଥା ସ୍ପଷ୍ଟ ଶୁଣାଗଲା ନାହିଁ। ଦୟାକରି ପୁଣି ଥରେ ଧୀରେ କୁହନ୍ତୁ।",
        "confirmAsk": "ଏହି ସମସ୍ତ ତଥ୍ୟ ଠିକ୍ ଅଛି କି? ହଁ କୁହନ୍ତୁ, କିମ୍ବା ଯାହା ବଦଳାଇବାର ଅଛି କୁହନ୍ତୁ।",
        "saved": "ଧନ୍ୟବାଦ। ଆପଣଙ୍କ ଫସଲ କ୍ଷତି ରିପୋର୍ଟ ପ୍ରସ୍ତୁତ ହୋଇଛି ଏବଂ କୃଷି ଅଧିକାରୀଙ୍କ ପାଇଁ ପଞ୍ଜୀକୃତ ହୋଇଛି।",
        "correctionAck": "ପରିବର୍ତ୍ତନ ପଞ୍ଜୀକୃତ ହୋଇଛି। ",
        "summaryPrefix": "ଦୟାକରି ଶୁଣି ନିଶ୍ଚିତ କରନ୍ତୁ। ",
        "smsHeader": "ଗ୍ରାମସେତୁ ଫସଲ କ୍ଷତି ରସିଦ",
        "whatsappHeader": "🌾 *ଗ୍ରାମସେତୁ ଫସଲ କ୍ଷତି ରିପୋର୍ଟ*",
    },
    "bn": {
        "opening": "নমস্কার। আপনার কোন ফসলের এবং কীভাবে ক্ষতি হয়েছে বলুন?",
        "openingHint": 'যেমন বলুন: "গতকালের বৃষ্টিতে আমার গমের ফসল নষ্ট হয়ে গেছে।"',
        "retry": "কথা স্পষ্ট বোঝা যায়নি। দয়া করে আবার ধীরে বলুন।",
        "confirmAsk": "এই সব তথ্য কি ঠিক আছে? হ্যাঁ বলুন, বা যা পরিবর্তন করতে চান তা বলুন।",
        "saved": "ধন্যবাদ। আপনার ফসলের ক্ষতির রিপোর্ট তৈরি হয়েছে এবং কৃষি কর্মকর্তার কাছে জমা হয়েছে।",
        "correctionAck": "পরিবর্তন লেখা হয়েছে। ",
        "summaryPrefix": "দয়া করে শুনে নিশ্চিত করুন। ",
        "smsHeader": "গ্রামসেতু ফসল ক্ষতির রসিদ",
        "whatsappHeader": "🌾 *গ্রামসেতু ফসলের ক্ষতির রিপোর্ট*",
    },
    "mr": {
        "opening": "नमस्कार. तुमच्या कोणत्या पिकाचे आणि कशामुळे नुकसान झाले आहे ते सांगा?",
        "openingHint": 'उदाहरणार्थ बोला: "कालच्या पावसामुळे माझ्या गव्हाचे पीक खराब झाले."',
        "retry": "बोलणे स्पष्ट समजले नाही. कृपया पुन्हा एकदा सावकाश सांगा.",
        "confirmAsk": "ही सर्व माहिती बरोबर आहे का? हो म्हणा, किंवा जे बदलायचे आहे ते बोला.",
        "saved": "धन्यवाद. तुमचा पीक नुकसान अहवाल तयार झाला असून कृषी अधिकाऱ्यांकडे नोंदवला आहे.",
        "correctionAck": "बदल नोंदवला आहे. ",
        "summaryPrefix": "कृपया ऐकून खात्री करा. ",
        "smsHeader": "ग्रामसेतू पीक नुकसान पावती",
        "whatsappHeader": "🌾 *ग्रामसेतू पीक नुकसान अहवाल (तपासणीसाठी तयार)*",
    },
}

CROPS = [
    ("Wheat", {"hi": "गेहूँ", "pa": "ਕਣਕ", "or": "ଗହମ", "bn": "গম", "mr": "गहू"}, re.compile(r"\bwheat\b|\bgeh(?:u+|oo)n?\b|\bkanak\b|\bgahama\b|\bgahu\b|\bgom\b|गेह[ूँू]|गहू|गव्हा|ਕਣਕ|ଗହମ|গম", re.I)),
    ("Cotton", {"hi": "कपास", "pa": "ਨਰਮਾ", "or": "କପା", "bn": "তুলা", "mr": "कापूस"}, re.compile(r"\bcotton\b|\bkap[au]+s\b|\bnarm[ae]\b|कपास|कापूस|कपाशी|कापसा|ਨਰਮਾ|ਕਪਾਹ|କପା|তুলা", re.I)),
    ("Soybean", {"hi": "सोयाबीन", "pa": "ਸੋਇਆਬੀਨ", "or": "ସୋୟାବିନ୍", "bn": "সয়াবিন", "mr": "सोयाबीन"}, re.compile(r"\bsoy(?:bean|abean)?\b|सोयाब[ीि]न|ਸੋਇਆਬੀਨ|ସୋୟାବିନ୍|সয়াবিন|soya", re.I)),
    ("Rice", {"hi": "धान", "pa": "ਝੋਨਾ", "or": "ଧାନ", "bn": "ধান", "mr": "भात"}, re.compile(r"\b(?:rice|paddy|dhaan|dhan|jhona|bhat)\b|धान|भात|चावल|तांदूळ|ਝੋਨਾ|ଧାନ|ধান", re.I)),
    ("Maize", {"hi": "मक्का", "pa": "ਮੱਕੀ", "or": "ମକା", "bn": "ভুট্টা", "mr": "मका"}, re.compile(r"\b(?:maize|corn|makka|maka)\b|मक्क[ाी]|मका|मकई|ਮੱਕੀ|ମକା|ভুট্টা", re.I)),
    ("Onion", {"hi": "प्याज", "pa": "ਪਿਆਜ਼", "or": "ପିଆଜ", "bn": "পেঁয়াজ", "mr": "कांदा"}, re.compile(r"\b(?:onion|pyaz|kanda)\b|प्याज|कांद[ाे]|ਪਿਆਜ਼|ପିଆଜ|পেঁয়াজ", re.I)),
    ("Sugarcane", {"hi": "गन्ना", "pa": "ਗੰਨਾ", "or": "ଆଖୁ", "bn": "আখ", "mr": "ऊस"}, re.compile(r"\b(?:sugarcane|ganna|oos)\b|गन्न[ाे]|ऊस|उसा|ਗੰਨਾ|ଆଖୁ|আখ", re.I)),
    ("Tur", {"hi": "अरहर (तूर)", "pa": "ਤੂਰ", "or": "ହରଡ଼", "bn": "অড়হর", "mr": "तूर"}, re.compile(r"\b(?:tur|toor|arhar|pigeon\s*pea)\b|अरहर|तूर|तुरी", re.I)),
    ("Gram", {"hi": "चना", "pa": "ਛੋਲੇ", "or": "ଚଣା", "bn": "ছোলা", "mr": "हरभरा"}, re.compile(r"\b(?:gram|chickpea|chana|harbhara)\b|चना|चने|हरभरा|ਛੋਲੇ|ଚଣା|ছোলা", re.I)),
]

CAUSES = [
    ("Heavy rain", {"hi": "अधिक बारिश या जलभराव", "pa": "ਜ਼ਿਆਦਾ ਮੀਂਹ ਜਾਂ ਪਾਣੀ ਭਰਨਾ", "or": "ଅଧିକ ବର୍ଷା କିମ୍ବା ଜଳବନ୍ଦୀ", "bn": "অতিরিক্ত বৃষ্টি বা জলাবদ্ধতা", "mr": "जास्त पाऊस किंवा पाणी साचणे"}, re.compile(r"\b(?:rain|rainfall|flood|waterlog|heavy rain|barish|baarish|paus|paavs|meenh|brishti|barsa)\b|बारिश|बरसात|पानी भर|बाढ़|पाऊस|पावसा|अतिवृष्टी|पाणी साच|ਮੀਂਹ|ବର୍ଷା|বৃষ্টি", re.I)),
    ("Hailstorm", {"hi": "ओलावृष्टि", "pa": "ਗੜ੍ਹੇਮਾਰੀ", "or": "କୁଆପଥର", "bn": "শিলাবৃষ্টি", "mr": "गारपीट"}, re.compile(r"\bhail(?:storm)?\b|ओल[ाे]|ओलावृष्टि|गारपीट|गारा|ola|garpit|ਗੜ੍ਹੇ|କୁଆପଥର|শিলা", re.I)),
    ("Drought", {"hi": "सूखा या पानी की कमी", "pa": "ਸੋਕਾ", "or": "ମରୁଡ଼ି", "bn": "খরা", "mr": "दुष्काळ किंवा पाण्याची कमतरता"}, re.compile(r"\bdrought\b|dry\s*spell|सूखा|सुखा|दुष्काळ|पाणी नाही|sukha|dushkal|ਸੋਕਾ|ମରୁଡ଼ି|খরা", re.I)),
    ("Pest / disease", {"hi": "कीट या रोग", "pa": "ਕੀੜੇ ਜਾਂ ਬਿਮਾਰੀ", "or": "ପୋକ କିମ୍ବା ରୋଗ", "bn": "পোকা বা রোগ", "mr": "कीड किंवा रोग"}, re.compile(r"\b(?:pest|insect|disease|blight|worm|locust|whitefly|keed|rog|ali)\b|कीड़|कीट|रोग|बीमारी|सफेद मक्खी|कीड|पांढरी माशी|अळी|ਕੀੜੇ|ପୋକ|পোকা", re.I)),
    ("Frost / cold", {"hi": "पाला या ठंड", "pa": "ਕੋਰਾ ਜਾਂ ਠੰਢ", "or": "ଶୀତ କିମ୍ବା କୁହୁଡ଼ି", "bn": "তুষারপাত বা ঠান্ডা", "mr": "दव किंवा थंडी"}, re.compile(r"\bfrost\b|cold\s*wave|पाला|शीत|थंड|दव|pala|thand|ਕੋਰਾ|ଶୀତ|ঠান্ডা", re.I)),
    ("Strong wind", {"hi": "तेज़ आँधी या हवा", "pa": "ਤੇਜ਼ ਹਨੇਰੀ", "or": "ପ୍ରବଳ ପବନ", "bn": "ঝড়ো হাওয়া", "mr": "वादळी वारा"}, re.compile(r"\b(?:wind|storm|cyclone|aandhi|wadal|vara)\b|आँधी|आंधी|तूफान|तेज़ हवा|वादळ|वारा|ਹਨੇਰੀ|ପବନ|ঝড়", re.I)),
]

KNOWN_VILLAGES = [
    ("Songaon", "सोनगाँव", "सोनगाव", re.compile(r"songaon|सोनगा[ँं]?व|सोनगाव", re.I)),
    ("Khed", "खेड", "खेड", re.compile(r"\bkhed\b|खेड|खेड़", re.I)),
    ("Pimpalgaon", "पिंपलगाँव", "पिंपळगाव", re.compile(r"pimpalgaon|पिंप[लळ]गा[ँं]?व|पिंपळगाव", re.I)),
    ("Baramati", "बारामती", "बारामती", re.compile(r"baramati|बारामती", re.I)),
    ("Rahuri", "राहुरी", "राहुरी", re.compile(r"rahuri|राहुरी", re.I)),
]

NUMBER_WORDS = {
    "एक": "1", "ek": "1", "one": "1",
    "दो": "2", "दोन": "2", "do": "2", "don": "2", "two": "2",
    "तीन": "3", "teen": "3", "tin": "3", "three": "3",
    "चार": "4", "char": "4", "chaar": "4", "four": "4",
    "पाँच": "5", "पांच": "5", "पाच": "5", "panch": "5", "paach": "5", "five": "5",
    "छह": "6", "सहा": "6", "chhah": "6", "saha": "6", "six": "6",
    "सात": "7", "saat": "7", "seven": "7",
    "आठ": "8", "aath": "8", "eight": "8",
    "नौ": "9", "नऊ": "9", "nau": "9", "nine": "9",
    "दस": "10", "दहा": "10", "das": "10", "daha": "10", "ten": "10",
    "आधा": "0.5", "अर्धा": "0.5", "aadha": "0.5", "ardha": "0.5", "half": "0.5",
    "डेढ़": "1.5", "दीड": "1.5", "dedh": "1.5", "deed": "1.5",
    "ढाई": "2.5", "अडीच": "2.5", "dhai": "2.5", "adich": "2.5",
}

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

AFFIRMATIVE_RE = re.compile(
    r"^(?:हाँ|हां|हा|होय?|जी(?:\s*हाँ)?|सब\s*(?:सही|ठीक)(?:\s*है)?|सगळ[ंे]\s*बरोबर(?:\s*आहे)?|सही(?:\s*है)?|ठीक(?:\s*है)?|बरोबर(?:\s*आहे)?|ਹਾਂ|ਸਹੀ|ਹੋ|ହଁ|ଠିକ|হ্যাঁ|ঠিক|yes|yeah|yep|correct|confirm|submit|send|ok|okay|haan|han|ho|hoy|barobar|sahi|sab\s*sahi)(?:$|[\s,.।!])",
    re.I,
)
NEGATIVE_RE = re.compile(
    r"^(?:नहीं|नही|नाही|नको|मत|छोड़ो|आगे\s*बढ़[ोंो]|पुढे\s*जा|ਨਹੀਂ|ਨਾ|ନାହିଁ|ନା|না|skip|no|nope|none|nahi|nako|na|photo nahi|फोटो नहीं|फोटो नाही)(?:$|[\s,.।!])",
    re.I,
)

NUM_WORD_PATTERN = "|".join(re.escape(k) for k in NUMBER_WORDS)
AREA_RE = re.compile(
    rf"(\d+(?:\.\d+)?|{NUM_WORD_PATTERN})\s*(acres?|acre|hectares?|hectare|bigha|guntha|एक[डड़]|एकर|हेक्टेयर|हेक्टर|बीघा|गुंठा|ਏਕੜ|ଏକର|একর|ekad|ekar|hektar|bigha|guntha)",
    re.I,
)
AREA_ONLY_RE = re.compile(
    r"^(\d+(?:\.\d+)?|एक|दो|तीन|चार|पाँच|पांच|दोन|ek|do|don|teen)\s*(?:कर\s*दो|करा|है|आहे)?$",
    re.I,
)


def _format_date_iso(offset_days: int = 0, now: datetime | None = None) -> str:
    dt = (now or datetime.now(IST)).astimezone(IST) + timedelta(days=offset_days)
    return dt.strftime("%Y-%m-%d")


def _format_date_display(iso: str) -> str:
    try:
        dt = datetime.strptime(iso, "%Y-%m-%d")
        return dt.strftime("%d %b %Y")
    except ValueError:
        return iso


def _extract_area(text: str) -> dict[str, str] | None:
    normalized = text.translate(DEVANAGARI_DIGITS)
    m = AREA_RE.search(normalized)
    if not m:
        return None
    raw_num = m.group(1).lower()
    num = NUMBER_WORDS.get(raw_num, raw_num)
    unit_raw = m.group(2).lower()
    unit = {"hi": "एकड़", "pa": "ਏਕੜ", "or": "ଏକର", "bn": "একর", "mr": "एकर", "en": "acre"}
    if re.search(r"hect|हेक्ट", unit_raw):
        unit = {"hi": "हेक्टेयर", "pa": "ਹੈਕਟੇਅਰ", "or": "ହେକ୍ଟର", "bn": "হেক্টর", "mr": "हेक्टर", "en": "hectare"}
    elif re.search(r"bigha|बीघा", unit_raw):
        unit = {"hi": "बीघा", "pa": "ਬਿੱਘੇ", "or": "ବିଘା", "bn": "বিঘা", "mr": "बीघा", "en": "bigha"}
    elif re.search(r"guntha|गुंठा", unit_raw):
        unit = {"hi": "गुंठा", "pa": "ਗੁੰਠਾ", "or": "ଗୁଣ୍ଠ", "bn": "গুণ্ঠা", "mr": "गुंठा", "en": "guntha"}
    return {"value": f"{num} {unit['en']}", **{k: f"{num} {v}" for k, v in unit.items() if k != "en"}}


def _extract_loss_date(text: str, now: datetime | None = None) -> dict[str, str] | None:
    normalized = text.translate(DEVANAGARI_DIGITS)
    if re.search(r"\b(?:yesterday|kal|kaal)\b|कल(?:\s|$|की|के|को)|काल(?:च्या|पासून|\s|$)", normalized, re.I):
        iso = _format_date_iso(-1, now)
        disp = _format_date_display(iso)
        return {"value": iso, "hi": f"कल ({disp})", "mr": f"काल ({disp})"}
    if re.search(r"\b(?:today|aaj)\b|आज(?:\s|$|की|के|को|पासून)", normalized, re.I):
        iso = _format_date_iso(0, now)
        disp = _format_date_display(iso)
        return {"value": iso, "hi": f"आज ({disp})", "mr": f"आज ({disp})"}
    if re.search(r"\b(?:day before yesterday|parso)\b|परसों|परवा", normalized, re.I):
        iso = _format_date_iso(-2, now)
        disp = _format_date_display(iso)
        return {"value": iso, "hi": f"परसों ({disp})", "mr": f"परवा ({disp})"}
    ago = re.search(r"(\d+|दो|तीन|चार|पाँच|पांच|दोन)\s*(?:days?\s*ago|दिन\s*पहले|दिवसांपूर्वी|din\s*pehle)", normalized, re.I)
    if ago:
        raw_n = NUMBER_WORDS.get(ago.group(1).lower(), ago.group(1))
        try:
            n = int(float(raw_n))
        except ValueError:
            n = -1
        if 0 <= n <= 60:
            iso = _format_date_iso(-n, now)
            disp = _format_date_display(iso)
            return {"value": iso, "hi": f"{n} दिन पहले ({disp})", "mr": f"{n} दिवसांपूर्वी ({disp})"}
    explicit = re.search(r"\b(\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*)\b", normalized, re.I)
    if explicit:
        label = explicit.group(1)
        return {"value": label, "hi": label, "mr": label}
    return None


def _extract_village(text: str, current_stage: str = "") -> dict[str, str] | None:
    for canonical, hi, mr, pattern in KNOWN_VILLAGES:
        if pattern.search(text):
            return {"value": canonical, "hi": hi, "mr": mr}

    place_token = r"[A-Za-z\u0900-\u097F]"
    after_label = re.search(
        rf"(?:गा[ँं]व|गाव|village|gram)\s+(?:का\s+नाम\s+|चे\s+नाव\s+|is\s+|to\s+)?({place_token}{{2,35}})",
        text,
        re.I,
    )
    if after_label and not re.match(r"^(?:कर|करा|है|आहे|नाम|नाव|का|चा)$", after_label.group(1), re.I):
        name = after_label.group(1).strip()
        return {"value": name, "hi": name, "mr": name}

    before_label = re.search(rf"({place_token}{{2,35}})\s+(?:गा[ँं]व|गावा?त|village)", text, re.I)
    if before_label and not re.match(r"^(?:मेरे|माझ्या|हमारे|आमच्या|किस|कोणत्या|your|my|the)$", before_label.group(1), re.I):
        name = before_label.group(1).strip()
        return {"value": name, "hi": name, "mr": name}

    if current_stage == "village":
        cleaned = re.sub(r"^(?:मेरा\s+गा[ँं]व|माझे\s+गाव|my\s+village\s+is)\s+", "", text, flags=re.I)
        cleaned = re.sub(r"\s+(?:है|आहे|कर\s*दो|करा)$", "", cleaned, flags=re.I).strip()
        if re.match(rf"^{place_token}[A-Za-z\u0900-\u097F\s-]{{1,40}}$", cleaned) and len(cleaned.split()) <= 3:
            return {"value": cleaned, "hi": cleaned, "mr": cleaned}
    return None


def extract_loss_slots(text: str, lang: str = "hi", current_field: str = "", now: datetime | None = None) -> dict[str, dict[str, str]]:
    raw = str(text or "").strip()
    slots: dict[str, dict[str, str]] = {}
    if not raw:
        return slots

    for cid, labels, pattern in CROPS:
        if pattern.search(raw):
            slots["crop"] = {"value": cid, **labels}
            break

    for cid, labels, pattern in CAUSES:
        if pattern.search(raw):
            slots["cause"] = {"value": cid, **labels}
            break

    village = _extract_village(raw, current_field)
    if village:
        slots["village"] = village

    area = _extract_area(raw)
    if area:
        slots["area"] = area
    elif current_field == "area":
        m = AREA_ONLY_RE.match(raw.translate(DEVANAGARI_DIGITS))
        if m:
            n = NUMBER_WORDS.get(m.group(1).lower(), m.group(1))
            slots["area"] = {"value": f"{n} acre", "hi": f"{n} एकड़", "mr": f"{n} एकर"}

    loss_date = _extract_loss_date(raw, now)
    if loss_date:
        slots["lossDate"] = loss_date

    return slots


def _field_value_label(fields: dict[str, Any], key: str, lang: str) -> str:
    entry = fields.get(key)
    if not entry:
        return ""
    if key == "photo":
        if entry.get("value") == "attached":
            return {"hi": "संलग्न है", "pa": "ਨੱਥੀ ਹੈ", "or": "ସଂଲଗ୍ନ ଅଛି", "bn": "সংযুক্ত আছে", "mr": "जोडलेला आहे"}.get(lang, "संलग्न है")
        if entry.get("value") == "skipped":
            return {"hi": "संलग्न नहीं", "pa": "ਨੱਥੀ ਨਹੀਂ", "or": "ସଂଲଗ୍ନ ନାହିଁ", "bn": "সংযুক্ত নেই", "mr": "जोडलेला नाही"}.get(lang, "संलग्न नहीं")
    return str(entry.get(lang) or entry.get("hi") or entry.get("value") or "")


def build_loss_summary(fields: dict[str, Any], lang: str = "hi") -> str:
    lang = lang if lang in LOSS_COPY else "hi"
    parts = [
        f"{f['label'].get(lang, f['label']['hi'])}: {_field_value_label(fields, f['key'], lang)}"
        for f in LOSS_FORM_SCHEMA["fields"]
        if fields.get(f["key"]) and not (f["key"] == "photo" and fields["photo"].get("value") == "skipped")
    ]
    return "। ".join(parts) + "।"


def next_missing_field(fields: dict[str, Any]) -> dict[str, Any] | None:
    for f in LOSS_FORM_SCHEMA["fields"]:
        if f["required"] and not fields.get(f["key"]):
            return f
    if not fields.get("photo"):
        return next((f for f in LOSS_FORM_SCHEMA["fields"] if f["key"] == "photo"), None)
    return None


def create_loss_session(lang: str = "hi") -> dict[str, Any]:
    lang = lang if lang in LOSS_COPY else "hi"
    copy = LOSS_COPY[lang]
    return {
        "formId": LOSS_FORM_SCHEMA["id"],
        "lang": lang,
        "stage": "collecting",
        "askingField": "opening",
        "fields": {},
        "retries": 0,
        "lastUpdatedFields": [],
        "prompt": copy["opening"],
        "hint": copy["openingHint"],
        "summary": "",
        "readyToSubmit": False,
    }


def _wants_correction_field(text: str) -> str:
    if re.search(r"गा[ँं]व|गाव|village", text, re.I):
        return "village"
    if re.search(r"फसल|पीक|crop", text, re.I):
        return "crop"
    if re.search(r"कारण|वजह|cause|reason", text, re.I):
        return "cause"
    if re.search(r"एक[डड़]|एकर|रकबा|क्षेत्र|area|acre|hect", text, re.I):
        return "area"
    if re.search(r"तारीख|कब|date|when", text, re.I):
        return "lossDate"
    return ""


def advance_loss_session(
    previous: dict[str, Any],
    spoken_input: str,
    *,
    lang: str | None = None,
    photo_data: str = "",
    now: datetime | None = None,
) -> dict[str, Any]:
    req_lang = lang or previous.get("lang")
    active_lang = req_lang if req_lang in LOSS_COPY else "hi"
    copy = LOSS_COPY[active_lang]
    s: dict[str, Any] = {
        **previous,
        "lang": active_lang,
        "fields": dict(previous.get("fields") or {}),
        "lastUpdatedFields": [],
    }
    if s.get("stage") == "done":
        return s

    text = str(spoken_input or "").strip()
    if photo_data:
        s["fields"]["photo"] = {"value": "attached", "dataUrl": photo_data}
        s["lastUpdatedFields"].append("photo")

    if s.get("stage") == "confirm":
        if AFFIRMATIVE_RE.match(text) and not extract_loss_slots(text, active_lang, "", now):
            summary = build_loss_summary(s["fields"], active_lang)
            return {
                **s,
                "stage": "done",
                "askingField": "",
                "retries": 0,
                "summary": summary,
                "readyToSubmit": True,
                "prompt": copy["saved"],
                "hint": "",
            }
        target = _wants_correction_field(text)
        extracted = extract_loss_slots(text, active_lang, target, now)
        if extracted:
            s["fields"].update(extracted)
            s["lastUpdatedFields"] = list(dict.fromkeys([*s["lastUpdatedFields"], *extracted.keys()]))
            summary = build_loss_summary(s["fields"], active_lang)
            return {
                **s,
                "stage": "confirm",
                "askingField": "confirm",
                "retries": 0,
                "summary": summary,
                "prompt": copy["correctionAck"] + copy["summaryPrefix"] + summary + " " + copy["confirmAsk"],
                "hint": "",
            }
        if target:
            defn = next(f for f in LOSS_FORM_SCHEMA["fields"] if f["key"] == target)
            return {
                **s,
                "stage": "collecting",
                "askingField": target,
                "retries": 0,
                "prompt": defn["prompt"][active_lang],
                "hint": "",
            }
        if NEGATIVE_RE.match(text):
            ask_which = (
                "कोणती माहिती बदलायची आहे? जसे गाव, क्षेत्र, पीक किंवा तारीख सांगा."
                if active_lang == "mr"
                else "कौन सी जानकारी बदलनी है? जैसे गाँव, रकबा, फसल या तारीख बताइए।"
            )
            return {**s, "retries": 0, "prompt": ask_which, "hint": ""}
        return {**s, "retries": s.get("retries", 0) + 1, "prompt": copy["retry"] + " " + copy["confirmAsk"]}

    handled_photo = False
    if s.get("askingField") == "photo" and not photo_data:
        if NEGATIVE_RE.match(text) or re.search(r"आगे|पुढे|next|skip|without", text, re.I):
            s["fields"]["photo"] = {"value": "skipped"}
            s["lastUpdatedFields"].append("photo")
            handled_photo = True
        elif AFFIRMATIVE_RE.match(text) or re.search(r"फोटो\s*(?:है|आहे|जोड़)", text, re.I):
            return {
                **s,
                "retries": 0,
                "prompt": (
                    'कृपया खालील "शेताचा फोटो जोडा" बटण दाबून फोटो निवडा, किंवा पुढे जाण्यासाठी "नाही" म्हणा.'
                    if active_lang == "mr"
                    else 'कृपया नीचे "खेत की फोटो जोड़ें" दबाकर फोटो चुनें, या आगे बढ़ने के लिए "नहीं" बोलें।'
                ),
                "hint": "",
            }

    if not handled_photo:
        if text:
            extracted = extract_loss_slots(text, active_lang, s.get("askingField", ""), now)
            if extracted:
                s["fields"].update(extracted)
                s["lastUpdatedFields"] = list(dict.fromkeys([*s["lastUpdatedFields"], *extracted.keys()]))
            elif not photo_data:
                cur = next((f["prompt"][active_lang] for f in LOSS_FORM_SCHEMA["fields"] if f["key"] == s.get("askingField")), copy["opening"])
                return {**s, "retries": s.get("retries", 0) + 1, "prompt": copy["retry"] + " " + cur}
        elif not photo_data:
            return {**s, "retries": s.get("retries", 0) + 1, "prompt": copy["retry"]}

    missing = next_missing_field(s["fields"])
    if not missing:
        summary = build_loss_summary(s["fields"], active_lang)
        return {
            **s,
            "stage": "confirm",
            "askingField": "confirm",
            "retries": 0,
            "summary": summary,
            "prompt": copy["summaryPrefix"] + summary + " " + copy["confirmAsk"],
            "hint": "",
        }
    return {
        **s,
        "stage": "collecting",
        "askingField": missing["key"],
        "retries": 0,
        "prompt": missing["prompt"][active_lang],
        "hint": "",
    }


def build_loss_receipts(fields: dict[str, Any], reference_id: str, lang: str = "hi") -> dict[str, str]:
    lang = lang if lang in LOSS_COPY else "hi"
    copy = LOSS_COPY[lang]
    summary = build_loss_summary(fields, lang)
    sms_tail = {
        "hi": "यह रिपोर्ट अधिकारी की समीक्षा के लिए दर्ज की गई है।",
        "pa": "ਇਹ ਰਿਪੋਰਟ ਅਧਿਕਾਰੀ ਦੀ ਸਮੀਖਿਆ ਲਈ ਦਰਜ ਕੀਤੀ ਗਈ ਹੈ।",
        "or": "ଏହି ରିପୋର୍ଟ ଅଧିକାରୀଙ୍କ ସମୀକ୍ଷା ପାଇଁ ପଞ୍ଜୀକୃତ ହୋଇଛି।",
        "bn": "এই রিপোর্ট কর্মকর্তার পর্যালোচনার জন্য জমা হয়েছে।",
        "mr": "हा अहवाल अधिकाऱ्यांच्या तपासणीसाठी नोंदवला आहे.",
    }[lang]
    wa_tail = {
        "hi": "स्थिति: समीक्षा के लिए तैयार (सरकारी पोर्टल पर लाइव सबमिशन नहीं)।",
        "pa": "ਸਥਿਤੀ: ਸਮੀਖਿਆ ਲਈ ਤਿਆਰ (ਸਰਕਾਰੀ ਪੋਰਟਲ ਤੇ ਲਾਈਵ ਸਬਮਿਸ਼ਨ ਨਹੀਂ)।",
        "or": "ସ୍ଥିତି: ସମୀକ୍ଷା ପାଇଁ ପ୍ରସ୍ତୁତ।",
        "bn": "অবস্থা: পর্যালোচনার জন্য প্রস্তুত।",
        "mr": "स्थिती: तपासणीसाठी तयार (अधिकृत पोर्टलवर थेट नोंदणी नाही).",
    }[lang]
    sms_copy = f"{copy['smsHeader']} ({reference_id}): {summary} {sms_tail}"
    whatsapp_copy = f"{copy['whatsappHeader']}\nID: {reference_id}\n{summary}\n{wa_tail}"
    return {"summary": summary, "smsCopy": sms_copy, "whatsappCopy": whatsapp_copy}

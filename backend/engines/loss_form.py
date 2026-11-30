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
        "askWhichChange": "कौन सी जानकारी बदलनी है? जैसे गाँव, रकबा, फसल या तारीख बताइए।",
        "photoTapHint": 'कृपया नीचे "खेत की फोटो जोड़ें" दबाकर फोटो चुनें, या आगे बढ़ने के लिए "नहीं" बोलें।',
        "consentAsk": "क्या मैं आपकी यह रिपोर्ट कृषि अधिकारी और कृषि विज्ञान केंद्र को भेज दूँ और आपका डेटा सहेज लूँ? हाँ या नहीं बोलें।",
        "consentDeclined": "ठीक है, मैंने आपकी रिपोर्ट दर्ज नहीं की है। क्या आप कोई जानकारी बदलना चाहते हैं या इसे रद्द कर दें?",
        "consentCancel": "ठीक है, फसल नुकसान रिपोर्ट रद्द कर दी गई है और कोई डेटा नहीं सहेजा गया।",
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
        "askWhichChange": "ਕਿਹੜੀ ਜਾਣਕਾਰੀ ਬਦਲਣੀ ਹੈ? ਜਿਵੇਂ ਪਿੰਡ, ਰਕਬਾ, ਫ਼ਸਲ ਜਾਂ ਤਾਰੀਖ ਦੱਸੋ।",
        "photoTapHint": 'ਕਿਰਪਾ ਕਰਕੇ ਹੇਠਾਂ "ਖੇਤ ਦੀ ਫੋਟੋ ਜੋੜੋ" ਦਬਾ ਕੇ ਫੋਟੋ ਚੁਣੋ, ਜਾਂ ਅੱਗੇ ਵਧਣ ਲਈ "ਨਹੀਂ" ਬੋਲੋ।',
        "consentAsk": "ਕੀ ਮੈਂ ਤੁਹਾਡੀ ਇਹ ਰਿਪੋਰਟ ਖੇਤੀਬਾੜੀ ਅਧਿਕਾਰੀ ਅਤੇ ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਨੂੰ ਭੇਜ ਦੇਵਾਂ ਅਤੇ ਤੁਹਾਡਾ ਡੇਟਾ ਸੇਵ ਕਰ ਲਵਾਂ? ਹਾਂ ਜਾਂ ਨਹੀਂ ਬੋਲੋ।",
        "consentDeclined": "ਠੀਕ ਹੈ, ਮੈਂ ਤੁਹਾਡੀ ਰਿਪੋਰਟ ਦਰਜ ਨਹੀਂ ਕੀਤੀ ਹੈ। ਕੀ ਤੁਸੀਂ ਕੋਈ ਜਾਣਕਾਰੀ ਬਦਲਣੀ ਚਾਹੁੰਦੇ ਹੋ ਜਾਂ ਇਸਨੂੰ ਰੱਦ ਕਰ ਦੇਈਏ?",
        "consentCancel": "ਠੀਕ ਹੈ, ਫ਼ਸਲ ਨੁਕਸਾਨ ਰਿਪੋਰਟ ਰੱਦ ਕਰ ਦਿੱਤੀ ਗਈ ਹੈ ਅਤੇ ਕੋਈ ਡੇਟਾ ਸੇਵ ਨਹੀਂ ਕੀਤਾ ਗਿਆ।",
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
        "askWhichChange": "କେଉଁ ତଥ୍ୟ ବଦଳାଇବାର ଅଛି? ଯେମିତି ଗାଁ, ଅଞ୍ଚଳ, ଫସଲ କିମ୍ବା ତାରିଖ କୁହନ୍ତୁ।",
        "photoTapHint": 'ଦୟାକରି ତଳେ "କ୍ଷେତର ଫଟୋ ଯୋଡ଼ନ୍ତୁ" ଦବାଇ ଫଟୋ ବାଛନ୍ତୁ, କିମ୍ବା ଆଗକୁ ଯିବା ପାଇଁ "ନାହିଁ" କୁହନ୍ତୁ।',
        "consentAsk": "ମୁଁ ଆପଣଙ୍କ ଏହି ରିପୋର୍ଟ କୃଷି ଅଧିକାରୀ ଏବଂ କୃଷି ବିଜ୍ଞାନ କେନ୍ଦ୍ରକୁ ପଠାଇବି କି ଏବଂ ଆପଣଙ୍କ ତଥ୍ୟ ସଞ୍ଚୟ କରିବି କି? ହଁ କିମ୍ବା ନାହିଁ କୁହନ୍ତୁ।",
        "consentDeclined": "ଠିକ୍ ଅଛି, ମୁଁ ଆପଣଙ୍କ ରିପୋର୍ଟ ପଞ୍ଜୀକୃତ କରିନାହିଁ। ଆପଣ କୌଣସି ତଥ୍ୟ ବଦଳାଇବାକୁ ଚାହୁଁଛନ୍ତି କିମ୍ବା ଏହାକୁ ବାତିଲ କରିବି?",
        "consentCancel": "ଠିକ୍ ଅଛି, ଫସଲ କ୍ଷତି ରିପୋର୍ଟ ବାତିଲ କରାଯାଇଛି ଏବଂ କୌଣସି ତଥ୍ୟ ସଞ୍ଚୟ ହୋଇନାହିଁ।",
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
        "askWhichChange": "কোন তথ্যটি পরিবর্তন করতে চান? যেমন গ্রাম, জমি, ফসল বা তারিখ বলুন।",
        "photoTapHint": 'অনুগ্রহ করে নিচে "জমির ছবি যোগ করুন" চেপে ছবি দিন, অথবা এগিয়ে যেতে "না" বলুন।',
        "consentAsk": "আমি কি আপনার এই রিপোর্ট কৃষি কর্মকর্তা এবং কৃষি বিজ্ঞান কেন্দ্রে পাঠাব এবং আপনার তথ্য সংরক্ষণ করব? হ্যাঁ বা না বলুন।",
        "consentDeclined": "ঠিক আছে, আমি আপনার রিপোর্ট জমা করিনি। আপনি কি কোনো তথ্য পরিবর্তন করতে চান নাকি এটি বাতিল করব?",
        "consentCancel": "ঠিক আছে, ফসলের ক্ষতির রিপোর্ট বাতিল করা হয়েছে এবং কোনো তথ্য সংরক্ষণ করা হয়নি।",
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
        "askWhichChange": "कोणती माहिती बदलायची आहे? जसे गाव, क्षेत्र, पीक किंवा तारीख सांगा.",
        "photoTapHint": 'कृपया खालील "शेताचा फोटो जोडा" बटण दाबून फोटो निवडा, किंवा पुढे जाण्यासाठी "नाही" म्हणा.',
        "consentAsk": "मी तुमचा हा अहवाल कृषी अधिकारी आणि कृषी विज्ञान केंद्राकडे पाठवू का आणि तुमचा डेटा जतन करू का? हो किंवा नाही बोला.",
        "consentDeclined": "ठीक आहे, मी तुमचा अहवाल नोंदवला नाही. तुम्हाला काही माहिती बदलायची आहे का की हा अहवाल रद्द करू?",
        "consentCancel": "ठीक आहे, पीक नुकसान अहवाल रद्द केला आहे आणि कोणताही डेटा जतन केलेला नाही.",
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
    ("Songaon", {"hi": "सोनगाँव", "pa": "ਸੋਨਗਾਂਵ", "or": "ସୋନଗାଁ", "bn": "সোনগাঁও", "mr": "सोनगाव"}, re.compile(r"songaon|सोनगा[ँं]?व|सोनगाव|ਸੋਨਗਾਂਵ|ସୋନଗାଁ|সোনগাঁও", re.I)),
    ("Khed", {"hi": "खेड", "pa": "ਖੇੜ", "or": "ଖେଡ଼", "bn": "খেড়", "mr": "खेड"}, re.compile(r"\bkhed\b|खेड|खेड़|ਖੇੜ|ଖେଡ଼|খেড়", re.I)),
    ("Pimpalgaon", {"hi": "पिंपलगाँव", "pa": "ਪਿੰਪਲਗਾਂਵ", "or": "ପିମ୍ପଲଗାଁ", "bn": "পিম্পলগাঁও", "mr": "पिंपळगाव"}, re.compile(r"pimpalgaon|पिंप[लळ]गा[ँं]?व|पिंपळगाव|ਪਿੰਪਲਗਾਂਵ|ପିମ୍ପଲଗାଁ|পিম্পলগাঁও", re.I)),
    ("Baramati", {"hi": "बारामती", "pa": "ਬਾਰਾਮਤੀ", "or": "ବାରାମତୀ", "bn": "বারামতী", "mr": "बारामती"}, re.compile(r"baramati|बारामती|ਬਾਰਾਮਤੀ|ବାରାମତୀ|বারামতী", re.I)),
    ("Rahuri", {"hi": "राहुरी", "pa": "ਰਾਹੁਰੀ", "or": "ରାହୁରୀ", "bn": "রাহুরী", "mr": "राहुरी"}, re.compile(r"rahuri|राहुरी|ਰਾਹੁਰੀ|ରାହୁରୀ|রাহুরী", re.I)),
]

NUMBER_WORDS = {
    "एक": "1", "ਇੱਕ": "1", "ਇਕ": "1", "ଏକ": "1", "এক": "1", "ek": "1", "ik": "1", "one": "1",
    "दो": "2", "दोन": "2", "ਦੋ": "2", "ଦୁଇ": "2", "দুই": "2", "দুটি": "2", "do": "2", "don": "2", "dui": "2", "two": "2",
    "तीन": "3", "ਤਿੰਨ": "3", "ତିନି": "3", "তিন": "3", "তিনটি": "3", "teen": "3", "tin": "3", "tini": "3", "three": "3",
    "चार": "4", "ਚਾਰ": "4", "ଚାରି": "4", "চার": "4", "char": "4", "chaar": "4", "chari": "4", "four": "4",
    "पाँच": "5", "पांच": "5", "पाच": "5", "ਪੰਜ": "5", "ପାଞ୍ଚ": "5", "পাঁচ": "5", "panch": "5", "paach": "5", "panj": "5", "five": "5",
    "छह": "6", "सहा": "6", "ਛੇ": "6", "ଛଅ": "6", "ছয়": "6", "chhah": "6", "saha": "6", "chhe": "6", "six": "6",
    "सात": "7", "ਸੱਤ": "7", "ସାତ": "7", "সাত": "7", "saat": "7", "sat": "7", "seven": "7",
    "आठ": "8", "ਅੱਠ": "8", "ଆଠ": "8", "আট": "8", "aath": "8", "ath": "8", "eight": "8",
    "नौ": "9", "नऊ": "9", "ਨੌਂ": "9", "ନଅ": "9", "নয়": "9", "nau": "9", "nine": "9",
    "दस": "10", "दहा": "10", "ਦਸ": "10", "ଦଶ": "10", "দশ": "10", "das": "10", "daha": "10", "ten": "10",
    "आधा": "0.5", "अर्धा": "0.5", "ਅੱਧਾ": "0.5", "ଅଧା": "0.5", "আধা": "0.5", "অর্ধেক": "0.5", "aadha": "0.5", "ardha": "0.5", "half": "0.5",
    "डेढ़": "1.5", "दीड": "1.5", "ਡੇਢ": "1.5", "ଦେଢ଼": "1.5", "দেড়": "1.5", "dedh": "1.5", "deed": "1.5",
    "ढाई": "2.5", "अडीच": "2.5", "ਢਾਈ": "2.5", "ଅଢ଼େଇ": "2.5", "আড়াই": "2.5", "dhai": "2.5", "adich": "2.5",
}

NATIVE_DIGITS = str.maketrans("०१२३४५६७८९੦੧੨੩੪੫੬੭੮੯୦୧୨୩୪୫୬୭୮୯০১২৩৪৫৬৭৮৯", "0123456789" * 4)
DEVANAGARI_DIGITS = NATIVE_DIGITS

AFFIRMATIVE_RE = re.compile(
    r"^(?:हाँ|हां|हा|होय?|जी(?:\s*हाँ)?|सब\s*(?:सही|ठीक)(?:\s*है)?|सगळ[ंे]\s*बरोबर(?:\s*आहे)?|सही(?:\s*है)?|ठीक(?:\s*है)?|बरोबर(?:\s*आहे)?|ਹਾਂ|ਸਭ\s*ਸਹੀ(?:\s*ਹੈ)?|ਸਹੀ(?:\s*ਹੈ)?|ਠੀਕ(?:\s*ਹੈ)?|ਹੋ|ହଁ|ସବୁ\s*ଠିକ୍(?:\s*ଅଛି)?|ଠିକ୍(?:\s*ଅଛି)?|ଠିକ|হ্যাঁ|সব\s*ঠিক(?:\s*আছে)?|ঠিক(?:\s*আছে)?|ঠিক|yes|yeah|yep|correct|confirm|submit|send|ok|okay|haan|han|ho|hoy|barobar|sahi|sab\s*sahi)(?:$|[\s,.।!])",
    re.I,
)
NEGATIVE_RE = re.compile(
    r"^(?:नहीं|नही|नाही|नको|मत|छोड़ो|आगे\s*बढ़[ोंो]|पुढे\s*जा|ਨਹੀਂ|ਨਾ|ਛੱਡੋ|ਅੱਗੇ\s*ਵਧੋ|ਫੋਟੋ\s*ਨਹੀਂ(?:\s*ਹੈ)?|ନାହିଁ|ନା|ଛାଡ଼ନ୍ତୁ|ଆଗକୁ\s*ଯାଆନ୍ତୁ|ଫଟୋ\s*ନାହିଁ|না|ছবি\s*নেই|ছবি\s*না|এগিয়ে\s*যান|skip|no(?:\s*photo)?|nope|none|nahi|nako|na|photo nahi|फोटो नहीं(?:\s*है)?|फोटो नाही)(?:$|[\s,.।!])",
    re.I,
)

NUM_WORD_PATTERN = "|".join(re.escape(k) for k in NUMBER_WORDS)
AREA_RE = re.compile(
    rf"(\d+(?:\.\d+)?|{NUM_WORD_PATTERN})\s*(acres?|acre|hectares?|hectare|bigha|guntha|एक[डड़]|एकर|हेक्टेयर|हेक्टर|बीघा|गुंठा|ਏਕੜ|ਹੈਕਟੇਅਰ|ਬਿੱਘੇ|ਗੁੰਠਾ|ଏକର|ହେକ୍ଟର|ବିଘା|ଗୁଣ୍ଠ|একর|হেক্টর|বিঘা|গুণ্ঠা|ekad|ekar|hektar|bigha|guntha)",
    re.I,
)
AREA_ONLY_RE = re.compile(
    rf"^(\d+(?:\.\d+)?|{NUM_WORD_PATTERN})\s*(?:कर\s*दो|करा|है|आहे|ਕਰ\s*ਦਿਓ|ਕਰੋ|ਹੈ|କରି\s*ଦିଅନ୍ତୁ|କରନ୍ତୁ|ଅଛି|করে\s*দিন|করুন|আছে)?$",
    re.I,
)


def _format_date_iso(offset_days: int = 0, now: datetime | None = None) -> str:
    dt = (now or datetime.now(IST)).astimezone(IST) + timedelta(days=offset_days)
    return dt.strftime("%Y-%m-%d")


_MONTH_NAMES: dict[str, tuple[str, ...]] = {
    "hi": ("जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्तूबर", "नवंबर", "दिसंबर"),
    "pa": ("ਜਨਵਰੀ", "ਫ਼ਰਵਰੀ", "ਮਾਰਚ", "ਅਪ੍ਰੈਲ", "ਮਈ", "ਜੂਨ", "ਜੁਲਾਈ", "ਅਗਸਤ", "ਸਤੰਬਰ", "ਅਕਤੂਬਰ", "ਨਵੰਬਰ", "ਦਸੰਬਰ"),
    "or": ("ଜାନୁଆରୀ", "ଫେବୃଆରୀ", "ମାର୍ଚ୍ଚ", "ଅପ୍ରେଲ", "ମଇ", "ଜୁନ", "ଜୁଲାଇ", "ଅଗଷ୍ଟ", "ସେପ୍ଟେମ୍ବର", "ଅକ୍ଟୋବର", "ନଭେମ୍ବର", "ଡିସେମ୍ବର"),
    "bn": ("জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর"),
    "mr": ("जानेवारी", "फेब्रुवारी", "मार्च", "एप्रिल", "मे", "जून", "जुलै", "ऑगस्ट", "सप्टेंबर", "ऑक्टोबर", "नोव्हेंबर", "डिसेंबर"),
}


def _format_date_display(iso: str, lang: str = "hi") -> str:
    try:
        dt = datetime.strptime(iso, "%Y-%m-%d")
        months = _MONTH_NAMES.get(lang, _MONTH_NAMES["hi"])
        return f"{dt.day} {months[dt.month - 1]} {dt.year}"
    except ValueError:
        return iso


def _extract_area(text: str) -> dict[str, str] | None:
    normalized = text.translate(NATIVE_DIGITS)
    m = AREA_RE.search(normalized)
    if not m:
        return None
    raw_num = m.group(1).lower()
    num = NUMBER_WORDS.get(raw_num, raw_num)
    unit_raw = m.group(2).lower()
    unit = {"hi": "एकड़", "pa": "ਏਕੜ", "or": "ଏକର", "bn": "একর", "mr": "एकर", "en": "acre"}
    if re.search(r"hect|हेक्ट|ਹੈਕਟ|ହେକ୍ଟ|হেক্ট", unit_raw):
        unit = {"hi": "हेक्टेयर", "pa": "ਹੈਕਟੇਅਰ", "or": "ହେକ୍ଟର", "bn": "হেক্টর", "mr": "हेक्टर", "en": "hectare"}
    elif re.search(r"bigha|बीघा|ਬਿੱਘ|ବିଘା|বিঘা", unit_raw):
        unit = {"hi": "बीघा", "pa": "ਬਿੱਘੇ", "or": "ବିଘା", "bn": "বিঘা", "mr": "बीघा", "en": "bigha"}
    elif re.search(r"guntha|गुंठा|ਗੁੰਠਾ|ଗୁଣ୍ଠ|গুণ্ঠা", unit_raw):
        unit = {"hi": "गुंठा", "pa": "ਗੁੰਠਾ", "or": "ଗୁଣ୍ଠ", "bn": "গুণ্ঠা", "mr": "गुंठा", "en": "guntha"}
    return {"value": f"{num} {unit['en']}", **{k: f"{num} {v}" for k, v in unit.items() if k != "en"}}


def _extract_loss_date(text: str, now: datetime | None = None) -> dict[str, str] | None:
    normalized = text.translate(NATIVE_DIGITS)
    if re.search(
        r"\b(?:yesterday|kal|kaal)\b|कल(?:\s|$|की|के|को)|काल(?:च्या|पासून|\s|$)|ਕੱਲ੍ਹ?(?:(?:\s|$)|ਦੇ|ਦੀ|ਨੂੰ|ਤੋਂ)|(?:ଗତ)?କାଲି(?:ର|ଠାରୁ|\s|$)|(?:গত)?কাল(?:ের|কে|থেকে|\s|$)",
        normalized,
        re.I,
    ):
        iso = _format_date_iso(-1, now)
        return {
            "value": iso,
            "hi": f"कल ({_format_date_display(iso, 'hi')})",
            "pa": f"ਕੱਲ੍ਹ ({_format_date_display(iso, 'pa')})",
            "or": f"କାଲି ({_format_date_display(iso, 'or')})",
            "bn": f"গতকাল ({_format_date_display(iso, 'bn')})",
            "mr": f"काल ({_format_date_display(iso, 'mr')})",
        }
    if re.search(
        r"\b(?:today|aaj)\b|आज(?:\s|$|की|के|को|पासून)|ਅੱਜ(?:\s|$|ਦੇ|ਦੀ|ਤੋਂ)|ଆଜି(?:\s|$|ର|ଠାରୁ)|আজ(?:কে|কের|\s|$)",
        normalized,
        re.I,
    ):
        iso = _format_date_iso(0, now)
        return {
            "value": iso,
            "hi": f"आज ({_format_date_display(iso, 'hi')})",
            "pa": f"ਅੱਜ ({_format_date_display(iso, 'pa')})",
            "or": f"ଆଜି ({_format_date_display(iso, 'or')})",
            "bn": f"আজ ({_format_date_display(iso, 'bn')})",
            "mr": f"आज ({_format_date_display(iso, 'mr')})",
        }
    if re.search(
        r"\b(?:day before yesterday|parso)\b|परसों|परवा|ਪਰਸੋਂ|ପହରଦିନ|ପରଦିନ|(?:গত)?পরশু",
        normalized,
        re.I,
    ):
        iso = _format_date_iso(-2, now)
        return {
            "value": iso,
            "hi": f"परसों ({_format_date_display(iso, 'hi')})",
            "pa": f"ਪਰਸੋਂ ({_format_date_display(iso, 'pa')})",
            "or": f"ପରଦିନ ({_format_date_display(iso, 'or')})",
            "bn": f"পরশু ({_format_date_display(iso, 'bn')})",
            "mr": f"परवा ({_format_date_display(iso, 'mr')})",
        }
    ago = re.search(
        rf"(\d+|{NUM_WORD_PATTERN})\s*(?:days?\s*ago|दिन\s*पहले|दिवसांपूर्वी|din\s*pehle|ਦਿਨ\s*ਪਹਿਲਾਂ|ଦିନ\s*ତଳେ|ଦିନ\s*ଆଗରୁ|দিন\s*আগে)",
        normalized,
        re.I,
    )
    if ago:
        raw_n = NUMBER_WORDS.get(ago.group(1).lower(), ago.group(1))
        try:
            n = int(float(raw_n))
        except ValueError:
            n = -1
        if 0 <= n <= 60:
            iso = _format_date_iso(-n, now)
            return {
                "value": iso,
                "hi": f"{n} दिन पहले ({_format_date_display(iso, 'hi')})",
                "pa": f"{n} ਦਿਨ ਪਹਿਲਾਂ ({_format_date_display(iso, 'pa')})",
                "or": f"{n} ଦିନ ତଳେ ({_format_date_display(iso, 'or')})",
                "bn": f"{n} দিন আগে ({_format_date_display(iso, 'bn')})",
                "mr": f"{n} दिवसांपूर्वी ({_format_date_display(iso, 'mr')})",
            }
    explicit = re.search(r"\b(\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*)\b", normalized, re.I)
    if explicit:
        label = explicit.group(1)
        return {"value": label, "hi": label, "pa": label, "or": label, "bn": label, "mr": label}
    return None


def _extract_village(text: str, current_stage: str = "") -> dict[str, str] | None:
    for canonical, labels, pattern in KNOWN_VILLAGES:
        if pattern.search(text):
            return {"value": canonical, **labels}

    place_token = r"[A-Za-z\u0900-\u097F\u0A00-\u0A7F\u0B00-\u0B7F\u0980-\u09FF]"
    place_seq = r"[A-Za-z\u0900-\u097F\u0A00-\u0A7F\u0B00-\u0B7F\u0980-\u09FF\s-]"
    after_label = re.search(
        rf"(?:गा[ँं]व|गाव|ਪਿੰਡ|ଗାଁ|ଗ୍ରାମ|গ্রাম|village|gram)\s+(?:का\s+नाम\s+|चे\s+नाव\s+|ਦਾ\s+ਨਾਮ\s+|ର\s+ନାମ\s+|এর\s+নাম\s+|is\s+|to\s+)?({place_token}{{2,35}})",
        text,
        re.I,
    )
    if after_label and not re.match(r"^(?:कर|करा|है|आहे|नाम|नाव|का|चा|ਕਰ|ਕਰੋ|ਹੈ|ਨਾਮ|ਦਾ|କର|କରନ୍ତୁ|ଅଛି|ନାମ|ର|কর|করুন|আছে|নাম|এর)$", after_label.group(1), re.I):
        name = after_label.group(1).strip()
        return {"value": name, "hi": name, "pa": name, "or": name, "bn": name, "mr": name}

    before_label = re.search(rf"({place_token}{{2,35}})\s+(?:गा[ँं]व|गावा?त|ਪਿੰਡ|ଗାଁ(?:ରେ)?|গ্রাম(?:ে)?|village)", text, re.I)
    if before_label and not re.match(r"^(?:मेरे|माझ्या|हमारे|आमच्या|किस|कोणत्या|ਮੇਰੇ|ਸਾਡੇ|ਕਿਹੜੇ|ମୋ|ଆମ|କେଉଁ|আমার|আমাদের|কোন|your|my|the)$", before_label.group(1), re.I):
        name = before_label.group(1).strip()
        return {"value": name, "hi": name, "pa": name, "or": name, "bn": name, "mr": name}

    if current_stage == "village":
        cleaned = re.sub(
            r"^(?:मेरा\s+गा[ँं]व|माझे\s+गाव|ਮੇਰਾ\s+ਪਿੰਡ|ਮੋ\s+ଗାଁ|ଆମ\s+ଗାଁ|ମୋର\s+ଗାଁ|আমার\s+গ্রাম|my\s+village\s+is)\s+",
            "",
            text,
            flags=re.I,
        )
        cleaned = re.sub(
            r"\s+(?:है|आहे|कर\s*दो|करा|ਹੈ|ਕਰ\s*ਦਿਓ|ਕਰੋ|ଅଟେ|ଅଛି|କରି\s*ଦିଅନ୍ତୁ|ଆছে|আছে|করে\s*দিন|করুন)$",
            "",
            cleaned,
            flags=re.I,
        ).strip()
        if re.match(rf"^{place_token}{place_seq}{{1,40}}$", cleaned) and len(cleaned.split()) <= 3:
            return {"value": cleaned, "hi": cleaned, "pa": cleaned, "or": cleaned, "bn": cleaned, "mr": cleaned}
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
        m = AREA_ONLY_RE.match(raw.translate(NATIVE_DIGITS))
        if m:
            n = NUMBER_WORDS.get(m.group(1).lower(), m.group(1))
            slots["area"] = {
                "value": f"{n} acre",
                "hi": f"{n} एकड़",
                "pa": f"{n} ਏਕੜ",
                "or": f"{n} ଏକର",
                "bn": f"{n} একর",
                "mr": f"{n} एकर",
            }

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
    if re.search(r"गा[ँं]व|गाव|ਪਿੰਡ|ଗାଁ|ଗ୍ରାମ|গ্রাম|village", text, re.I):
        return "village"
    if re.search(r"फसल|पीक|ਫ਼ਸਲ|ଫସଲ|ফসল|crop", text, re.I):
        return "crop"
    if re.search(r"कारण|वजह|ਕਾਰਨ|କାରଣ|কারণ|cause|reason", text, re.I):
        return "cause"
    if re.search(r"एक[डड़]|एकर|रकबा|क्षेत्र|ਏਕੜ|ਰਕਬਾ|ଏକର|ଅଞ୍ଚଳ|একর|জমি|area|acre|hect", text, re.I):
        return "area"
    if re.search(r"तारीख|कब|ਤਾਰੀਖ|ਕਦੋਂ|ତାରିଖ|କେବେ|তারিখ|কবে|date|when", text, re.I):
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
    if s.get("stage") in ("done", "cancelled"):
        return s

    text = str(spoken_input or "").strip()
    if photo_data:
        s["fields"]["photo"] = {"value": "attached", "dataUrl": photo_data}
        s["lastUpdatedFields"].append("photo")

    if s.get("stage") == "consent_declined":
        if re.search(r"रद्द|ਰੱਦ|ਕੈਂਸਲ|ବାତିଲ|বাতিল|cancel", text, re.I) or NEGATIVE_RE.match(text):
            return {
                **s,
                "stage": "cancelled",
                "askingField": "",
                "retries": 0,
                "readyToSubmit": False,
                "shareConsent": False,
                "prompt": copy["consentCancel"],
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
        if re.search(r"बदल|बदला|ਬਦਲ|ବଦଳ|পরিবর্তন|change", text, re.I) or AFFIRMATIVE_RE.match(text):
            return {
                **s,
                "stage": "confirm",
                "askingField": "confirm",
                "retries": 0,
                "prompt": copy["askWhichChange"],
                "hint": "",
            }
        return {**s, "retries": s.get("retries", 0) + 1, "prompt": copy["retry"] + " " + copy["consentDeclined"]}

    if s.get("stage") == "consent":
        if AFFIRMATIVE_RE.match(text) and not extract_loss_slots(text, active_lang, "", now):
            summary = build_loss_summary(s["fields"], active_lang)
            consent_at = (now or datetime.now(IST)).astimezone(IST).isoformat()
            return {
                **s,
                "stage": "done",
                "askingField": "",
                "retries": 0,
                "summary": summary,
                "readyToSubmit": True,
                "shareConsent": True,
                "consentAt": consent_at,
                "consentPurpose": "crop_loss_officer_kvk_review",
                "prompt": copy["saved"],
                "hint": "",
            }
        if NEGATIVE_RE.match(text) or re.search(r"रद्द|ਰੱਦ|ਕੈਂਸਲ|ବାତିଲ|বাতিল|cancel", text, re.I):
            return {
                **s,
                "stage": "consent_declined",
                "askingField": "consent_declined",
                "retries": 0,
                "readyToSubmit": False,
                "shareConsent": False,
                "prompt": copy["consentDeclined"],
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
        return {**s, "retries": s.get("retries", 0) + 1, "prompt": copy["retry"] + " " + copy["consentAsk"]}

    if s.get("stage") == "confirm":
        if AFFIRMATIVE_RE.match(text) and not extract_loss_slots(text, active_lang, "", now):
            summary = build_loss_summary(s["fields"], active_lang)
            return {
                **s,
                "stage": "consent",
                "askingField": "consent",
                "retries": 0,
                "summary": summary,
                "readyToSubmit": False,
                "shareConsent": False,
                "prompt": copy["consentAsk"],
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
            return {**s, "retries": 0, "prompt": copy["askWhichChange"], "hint": ""}
        return {**s, "retries": s.get("retries", 0) + 1, "prompt": copy["retry"] + " " + copy["confirmAsk"]}

    handled_photo = False
    if s.get("askingField") == "photo" and not photo_data:
        if NEGATIVE_RE.match(text) or re.search(r"आगे|पुढे|ਅੱਗੇ|ਛੱਡੋ|ଆଗକୁ|ଛାଡ଼|এগিয়ে|বাদ|next|skip|without", text, re.I):
            s["fields"]["photo"] = {"value": "skipped"}
            s["lastUpdatedFields"].append("photo")
            handled_photo = True
        elif AFFIRMATIVE_RE.match(text) or re.search(r"फोटो\s*(?:है|आहे|जोड़)|ਫੋਟੋ\s*(?:ਹੈ|ਜੋੜ)|ଫଟୋ\s*(?:ଅଛି|ଯୋଡ଼)|ছবি\s*(?:আছে|যোগ)", text, re.I):
            return {
                **s,
                "retries": 0,
                "prompt": copy["photoTapHint"],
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

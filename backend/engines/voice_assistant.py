from __future__ import annotations

import re
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from .knowledge_base import (
    crop_display,
    crop_health,
    crop_recommendation,
    get_advisory,
    irrigation_advisor,
    mandi_price,
    offline_cache_payload,
    sanitize_for_tts,
    yield_forecast,
)
from .loss_form import advance_loss_session, create_loss_session

IST = ZoneInfo("Asia/Kolkata")
SUPPORTED_LANGS = ("hi", "pa", "or", "bn", "mr")

COPY: dict[str, dict[str, Any]] = {
    "hi": {
        "greeting_named": "नमस्ते {name} जी! {tod} मैं ग्रामसेतु हूँ, आपका खेती का साथी।",
        "greeting_anon": "नमस्ते! {tod} मैं ग्रामसेतु हूँ, आपका खेती का साथी।",
        "ask_language": "आप किस भाषा में बात करना चाहेंगे? हिंदी, पंजाबी, उड़िया या बांग्ला?",
        "options_intro": "बताइए मैं आपकी क्या मदद करूँ? एक, आज की सलाह। दो, फसल की बीमारी। तीन, फसल का नुकसान बताना। चार, मंडी भाव।",
        "more_ask": "क्या मैं और किसी चीज़ में मदद करूँ? एक, आज की सलाह। दो, फसल की बीमारी। तीन, फसल का नुकसान बताना। चार, मंडी भाव।",
        "more_detail_ask": "क्या मैं और बताऊँ?",
        "satisfaction_ask": "क्या आपको जवाब समझ आया? क्या मैं दोबारा बताऊँ?",
        "simpler_help": "कोई बात नहीं, मैं आसान शब्दों में समझाता हूँ। या आप चाहें तो हम दूसरे विकल्प पर बात कर सकते हैं।",
        "ask_crop": "यह कौन सी फसल के लिए है? जैसे गेहूँ, कपास, सोयाबीन या धान।",
        "ask_location": "आपके गाँव या मंडी का नाम क्या है?",
        "ask_problem": "आपकी फसल में क्या दिख रहा है? पत्ते पीले हैं, कीड़े हैं, या आप फोटो भेजना चाहेंगे?",
        "silence_1": "मैं सुन रहा हूँ, बोलिए।",
        "silence_2": "क्या आप मुझे दोबारा बता सकते हैं? एक, आज की सलाह। दो, फसल की बीमारी। तीन, फसल का नुकसान बताना। चार, मंडी भाव।",
        "unclear": "माफ़ कीजिए, मैं समझ नहीं पाया। कृपया दोबारा बोलिए। एक, आज की सलाह। दो, फसल की बीमारी। तीन, फसल का नुकसान बताना। चार, मंडी भाव।",
        "off_topic": "माफ़ कीजिए, मैं सिर्फ खेती, फसल, सरकारी योजना और मंडी भाव में मदद कर सकता हूँ। बताइए खेती के बारे में क्या जानना है?",
        "stopped": "ठीक है, मैं रुक गया हूँ। जब बात करनी हो तो बोलिए।",
        "slower": "ठीक है, अब मैं धीरे बोलूँगा।",
        "lang_switched": "ठीक है, अब हम हिंदी में बात करेंगे।",
        "goodbye": "आप कभी भी कॉल कर सकते हैं या ऐप खोल सकते हैं। धन्यवाद! फसल अच्छी हो। नमस्ते!",
        "delete_confirm_ask": "क्या आप वाकई अपना प्रोफ़ाइल, रिपोर्ट और फोटो हमेशा के लिए हटाना चाहते हैं? हाँ या नहीं बोलें।",
        "delete_done": "आपका प्रोफ़ाइल, रिपोर्ट और फोटो हटा दिए गए हैं।",
        "delete_cancelled": "ठीक है, आपका कोई भी डेटा नहीं हटाया गया है।",
        "tod": {"morning": "सुप्रभात।", "afternoon": "शुभ दोपहर।", "evening": "शुभ संध्या।"},
    },
    "pa": {
        "greeting_named": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ {name} ਜੀ! {tod} ਮੈਂ ਗ੍ਰਾਮਸੇਤੂ ਹਾਂ, ਤੁਹਾਡਾ ਖੇਤੀ ਦਾ ਸਾਥੀ।",
        "greeting_anon": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ! {tod} ਮੈਂ ਗ੍ਰਾਮਸੇਤੂ ਹਾਂ, ਤੁਹਾਡਾ ਖੇਤੀ ਦਾ ਸਾਥੀ।",
        "ask_language": "ਤੁਸੀਂ ਕਿਸ ਭਾਸ਼ਾ ਵਿੱਚ ਗੱਲ ਕਰਨੀ ਚਾਹੋਗੇ? ਹਿੰਦੀ, ਪੰਜਾਬੀ, ਉੜੀਆ ਜਾਂ ਬੰਗਲਾ?",
        "options_intro": "ਦੱਸੋ ਮੈਂ ਤੁਹਾਡੀ ਕੀ ਮਦਦ ਕਰਾਂ? ਇੱਕ, ਅੱਜ ਦੀ ਸਲਾਹ। ਦੋ, ਫ਼ਸਲ ਦੀ ਬਿਮਾਰੀ। ਤਿੰਨ, ਫ਼ਸਲ ਦਾ ਨੁਕਸਾਨ ਦੱਸਣਾ। ਚਾਰ, ਮੰਡੀ ਭਾਅ।",
        "more_ask": "ਕੀ ਮੈਂ ਹੋਰ ਕਿਸੇ ਚੀਜ਼ ਵਿੱਚ ਮਦਦ ਕਰਾਂ? ਇੱਕ, ਅੱਜ ਦੀ ਸਲਾਹ। ਦੋ, ਫ਼ਸਲ ਦੀ ਬਿਮਾਰੀ। ਤਿੰਨ, ਫ਼ਸਲ ਦਾ ਨੁਕਸਾਨ ਦੱਸਣਾ। ਚਾਰ, ਮੰਡੀ ਭਾਅ।",
        "more_detail_ask": "ਕੀ ਮੈਂ ਹੋਰ ਦੱਸਾਂ?",
        "satisfaction_ask": "ਕੀ ਤੁਹਾਨੂੰ ਜਵਾਬ ਸਮਝ ਆਇਆ? ਕੀ ਮੈਂ ਦੁਬਾਰਾ ਦੱਸਾਂ?",
        "simpler_help": "ਕੋਈ ਗੱਲ ਨਹੀਂ, ਮੈਂ ਸੌਖੇ ਸ਼ਬਦਾਂ ਵਿੱਚ ਸਮਝਾਉਂਦਾ ਹਾਂ।",
        "ask_crop": "ਇਹ ਕਿਹੜੀ ਫ਼ਸਲ ਲਈ ਹੈ? ਜਿਵੇਂ ਕਣਕ, ਨਰਮਾ, ਸੋਇਆਬੀਨ ਜਾਂ ਝੋਨਾ।",
        "ask_location": "ਤੁਹਾਡੇ ਪਿੰਡ ਜਾਂ ਮੰਡੀ ਦਾ ਨਾਮ ਕੀ ਹੈ?",
        "ask_problem": "ਤੁਹਾਡੀ ਫ਼ਸਲ ਤੇ ਕੀ ਦਿਸ ਰਿਹਾ ਹੈ? ਤੁਸੀਂ ਫੋਟੋ ਵੀ ਭੇਜ ਸਕਦੇ ਹੋ।",
        "silence_1": "ਮੈਂ ਸੁਣ ਰਿਹਾ ਹਾਂ, ਬੋਲੋ।",
        "silence_2": "ਕੀ ਤੁਸੀਂ ਮੈਨੂੰ ਦੁਬਾਰਾ ਦੱਸ ਸਕਦੇ ਹੋ? ਇੱਕ, ਅੱਜ ਦੀ ਸਲਾਹ। ਦੋ, ਫ਼ਸਲ ਦੀ ਬਿਮਾਰੀ। ਤਿੰਨ, ਫ਼ਸਲ ਦਾ ਨੁਕਸਾਨ ਦੱਸਣਾ। ਚਾਰ, ਮੰਡੀ ਭਾਅ।",
        "unclear": "ਮਾਫ਼ ਕਰਨਾ, ਮੈਂ ਸਮਝ ਨਹੀਂ ਪਾਇਆ। ਕਿਰਪਾ ਕਰਕੇ ਦੁਬਾਰਾ ਬੋਲੋ। ਇੱਕ, ਅੱਜ ਦੀ ਸਲਾਹ। ਦੋ, ਫ਼ਸਲ ਦੀ ਬਿਮਾਰੀ। ਤਿੰਨ, ਫ਼ਸਲ ਦਾ ਨੁਕਸਾਨ ਦੱਸਣਾ। ਚਾਰ, ਮੰਡੀ ਭਾਅ।",
        "off_topic": "ਮਾਫ਼ ਕਰਨਾ, ਮੈਂ ਸਿਰਫ਼ ਖੇਤੀ, ਯੋਜਨਾਵਾਂ ਅਤੇ ਮੰਡੀ ਭਾਅ ਵਿੱਚ ਮਦਦ ਕਰ ਸਕਦਾ ਹਾਂ।",
        "stopped": "ਠੀਕ ਹੈ, ਮੈਂ ਰੁਕ ਗਿਆ ਹਾਂ। ਜਦੋਂ ਗੱਲ ਕਰਨੀ ਹੋਵੇ ਬੋਲੋ।",
        "slower": "ਠੀਕ ਹੈ, ਹੁਣ ਮੈਂ ਹੌਲੀ ਬੋਲਾਂਗਾ।",
        "lang_switched": "ਠੀਕ ਹੈ, ਹੁਣ ਅਸੀਂ ਪੰਜਾਬੀ ਵਿੱਚ ਗੱਲ ਕਰਾਂਗੇ।",
        "goodbye": "ਤੁਸੀਂ ਕਦੇ ਵੀ ਕਾਲ ਕਰ ਸਕਦੇ ਹੋ। ਧੰਨਵਾਦ! ਫ਼ਸਲ ਵਧੀਆ ਹੋਵੇ। ਸਤ ਸ੍ਰੀ ਅਕਾਲ!",
        "delete_confirm_ask": "ਕੀ ਤੁਸੀਂ ਸੱਚਮੁੱਚ ਆਪਣਾ ਪ੍ਰੋਫਾਈਲ, ਰਿਪੋਰਟਾਂ ਅਤੇ ਫੋਟੋਆਂ ਹਮੇਸ਼ਾ ਲਈ ਮਿਟਾਉਣਾ ਚਾਹੁੰਦੇ ਹੋ? ਹਾਂ ਜਾਂ ਨਹੀਂ ਬੋਲੋ।",
        "delete_done": "ਤੁਹਾਡਾ ਪ੍ਰੋਫਾਈਲ, ਰਿਪੋਰਟਾਂ ਅਤੇ ਫੋਟੋਆਂ ਮਿਟਾ ਦਿੱਤੀਆਂ ਗਈਆਂ ਹਨ।",
        "delete_cancelled": "ਠੀਕ ਹੈ, ਤੁਹਾਡਾ ਕੋਈ ਵੀ ਡੇਟਾ ਨਹੀਂ ਮਿਟਾਇਆ ਗਿਆ ਹੈ।",
        "tod": {"morning": "ਸ਼ੁਭ ਸਵੇਰ।", "afternoon": "ਸ਼ੁਭ ਦੁਪਹਿਰ।", "evening": "ਸ਼ੁਭ ਸ਼ਾਮ।"},
    },
    "or": {
        "greeting_named": "ନମସ୍କାର {name} ଜି! {tod} ମୁଁ ଗ୍ରାମସେତୁ, ଆପଣଙ୍କ ଚାଷ ସାଥୀ।",
        "greeting_anon": "ନମସ୍କାର! {tod} ମୁଁ ଗ୍ରାମସେତୁ, ଆପଣଙ୍କ ଚାଷ ସାଥୀ।",
        "ask_language": "ଆପଣ କେଉଁ ଭାଷାରେ କଥା ହେବାକୁ ଚାହିଁବେ? ହିନ୍ଦୀ, ପଞ୍ଜାବୀ, ଓଡ଼ିଆ ନା ବଙ୍ଗଳା?",
        "options_intro": "କୁହନ୍ତୁ ମୁଁ କଣ ସାହାଯ୍ୟ କରିବି? ଏକ, ଆଜିର ପରାମର୍ଶ। ଦୁଇ, ଫସଲ ରୋଗ। ତିନି, ଫସଲ କ୍ଷତି ରିପୋର୍ଟ। ଚାରି, ମଣ୍ଡି ଦର।",
        "more_ask": "ମୁଁ ଆଉ କିଛି ସାହାଯ୍ୟ କରିବି କି? ଏକ, ଆଜିର ପରାମର୍ଶ। ଦୁଇ, ଫସଲ ରୋଗ। ତିନି, ଫସଲ କ୍ଷତି ରିପୋର୍ଟ। ଚାରି, ମଣ୍ଡି ଦର।",
        "more_detail_ask": "ଆଉ କିଛି କହିବି କି?",
        "satisfaction_ask": "ଆପଣ ଉତ୍ତର ବୁଝିପାରିଲେ କି? ମୁଁ ପୁଣି ଥରେ କହିବି କି?",
        "simpler_help": "କିଛି ଅସୁବିଧା ନାହିଁ, ମୁଁ ସହଜରେ ବୁଝାଉଛି।",
        "ask_crop": "ଏହା କେଉଁ ଫସଲ ପାଇଁ? ଯେମିତି ଗହମ, କପା କି ଧାନ।",
        "ask_location": "ଆପଣଙ୍କ ଗାଁ କି ମଣ୍ଡିର ନାମ କଣ?",
        "ask_problem": "ଆପଣଙ୍କ ଫସଲରେ କଣ ଦେଖାଯାଉଛି? ଫଟୋ ମଧ୍ୟ ପଠାଇ ପାରିବେ।",
        "silence_1": "ମୁଁ ଶୁଣୁଛି, କୁହନ୍ତୁ।",
        "silence_2": "ଦୟାକରି ପୁଣି ଥରେ କୁହନ୍ତୁ। ଏକ, ଆଜିର ପରାମର୍ଶ। ଦୁଇ, ଫସଲ ରୋଗ। ତିନି, ଫସଲ କ୍ଷତି ରିପୋର୍ଟ। ଚାରି, ମଣ୍ଡି ଦର।",
        "unclear": "କ୍ଷମା କରିବେ, ମୁଁ ବୁଝିପାରିଲି ନାହିଁ। ଦୟାକରି ପୁଣି କୁହନ୍ତୁ।",
        "off_topic": "କ୍ଷମା କରିବେ, ମୁଁ କେବଳ ଚାଷ, ଯୋଜନା ଓ ମଣ୍ଡି ଦର ବିଷୟରେ କହିପାରିବି।",
        "stopped": "ଠିକ୍ ଅଛି, ମୁଁ ରହିଗଲି। ଦରକାର ହେଲେ କୁହନ୍ତୁ।",
        "slower": "ଠିକ୍ ଅଛି, ଏବେ ମୁଁ ଧୀରେ କହିବି।",
        "lang_switched": "ଠିକ୍ ଅଛି, ଏବେ ଆମେ ଓଡ଼ିଆରେ କଥା ହେବା।",
        "goodbye": "ଆପଣ ଯେକୌଣସି ସମୟରେ କଲ୍ କରିପାରିବେ। ଧନ୍ୟବାଦ! ନମସ୍କାର!",
        "delete_confirm_ask": "ଆପଣ ନିଶ୍ଚିତ ଭାବରେ ଆପଣଙ୍କ ପ୍ରୋଫାଇଲ୍, ରିପୋର୍ଟ ଏବଂ ଫଟୋ ସବୁଦିନ ପାଇଁ ଲିଭାଇବାକୁ ଚାହୁଁଛନ୍ତି କି? ହଁ କିମ୍ବା ନାହିଁ କୁହନ୍ତୁ।",
        "delete_done": "ଆପଣଙ୍କ ପ୍ରୋଫାଇଲ୍, ରିପୋର୍ଟ ଏବଂ ଫଟୋ ଲିଭାଇ ଦିଆଯାଇଛି।",
        "delete_cancelled": "ଠିକ୍ ଅଛି, ଆପଣଙ୍କ କୌଣସି ତଥ୍ୟ ଲିଭାଯାଇନାହିଁ।",
        "tod": {"morning": "ସୁପ୍ରଭାତ।", "afternoon": "ଶୁଭ ମଧ୍ୟାହ୍ନ।", "evening": "ଶୁଭ ସନ୍ଧ୍ୟା।"},
    },
    "bn": {
        "greeting_named": "নমস্কার {name} জি! {tod} আমি গ্রামসেতু, আপনার চাষের সাথী।",
        "greeting_anon": "নমস্কার! {tod} আমি গ্রামসেতু, আপনার চাষের সাথী।",
        "ask_language": "আপনি কোন ভাষায় কথা বলতে চান? হিন্দি, পাঞ্জাবি, ওড়িয়া না বাংলা?",
        "options_intro": "বলুন আমি কী সাহায্য করতে পারি? এক, আজকের পরামর্শ। দুই, ফসলের রোগ। তিন, ফসলের ক্ষতির খবর। চার, মান্ডির দর।",
        "more_ask": "আমি কি আর কোনো বিষয়ে সাহায্য করবো? এক, আজকের পরামর্শ। দুই, ফসলের রোগ। তিন, ফসলের ক্ষতির খবর। চার, মান্ডির দর।",
        "more_detail_ask": "আমি কি আরও বলবো?",
        "satisfaction_ask": "আপনি কি উত্তর বুঝতে পেরেছেন? আমি কি আবার বলবো?",
        "simpler_help": "কোনো চিন্তা নেই, আমি সহজ ভাষায় বুঝিয়ে বলছি।",
        "ask_crop": "এটা কোন ফসলের জন্য? যেমন গম, তুলা বা ধান।",
        "ask_location": "আপনার গ্রাম বা মান্ডির নাম কী?",
        "ask_problem": "আপনার ফসলে কী দেখা যাচ্ছে? চাইলে ছবিও পাঠাতে পারেন।",
        "silence_1": "আমি শুনছি, বলুন।",
        "silence_2": "আপনি কি আমাকে আবার বলতে পারেন? এক, আজকের পরামর্শ। দুই, ফসলের রোগ। তিন, ফসলের ক্ষতির খবর। চার, মান্ডির দর।",
        "unclear": "মাফ করবেন, আমি বুঝতে পারিনি। দয়া করে আবার বলুন।",
        "off_topic": "মাফ করবেন, আমি শুধু চাষাবাদ, সরকারি প্রকল্প আর মান্ডির দর নিয়ে সাহায্য করতে পারি।",
        "stopped": "ঠিক আছে, আমি থেমে গেছি। কথা বলতে চাইলে বলুন।",
        "slower": "ঠিক আছে, এখন আমি ধীরে বলবো।",
        "lang_switched": "ঠিক আছে, এখন আমরা বাংলায় কথা বলবো।",
        "goodbye": "আপনি যেকোনো সময় কল করতে বা অ্যাপ খুলতে পারেন। ধন্যবাদ! ফসল ভালো হোক। নমস্কার!",
        "delete_confirm_ask": "আপনি কি সত্যিই আপনার প্রোফাইল, রিপোর্ট এবং ছবি চিরতরে মুছে ফেলতে চান? হ্যাঁ বা না বলুন।",
        "delete_done": "আপনার প্রোফাইল, রিপোর্ট এবং ছবি মুছে ফেলা হয়েছে।",
        "delete_cancelled": "ঠিক আছে, আপনার কোনো তথ্য মুছে ফেলা হয়নি।",
        "tod": {"morning": "সুপ্রভাত।", "afternoon": "শুভ দুপুর।", "evening": "শুভ সন্ধ্যা।"},
    },
    "mr": {
        "greeting_named": "नमस्कार {name} जी! {tod} मी ग्रामसेतू, तुमचा शेतीचा साथी.",
        "greeting_anon": "नमस्कार! {tod} मी ग्रामसेतू, तुमचा शेतीचा साथी.",
        "ask_language": "तुम्हाला कोणत्या भाषेत बोलायचे आहे? हिंदी, पंजाबी, ओडिया, बंगाली की मराठी?",
        "options_intro": "सांगा मी काय मदत करू? एक, आजचा सल्ला. दोन, पिकाचा रोग. तीन, पीक नुकसान नोंदवणे. चार, बाजारभाव.",
        "more_ask": "मी अजून कशात मदत करू? एक, आजचा सल्ला. दोन, पिकाचा रोग. तीन, पीक नुकसान नोंदवणे. चार, बाजारभाव.",
        "more_detail_ask": "मी अजून सांगू का?",
        "satisfaction_ask": "तुम्हाला उत्तर समजले का? मी पुन्हा सांगू का?",
        "simpler_help": "काही हरकत नाही, मी सोप्या शब्दांत सांगतो.",
        "ask_crop": "हे कोणत्या पिकासाठी आहे? जसे गहू, कापूस, सोयाबीन किंवा भात.",
        "ask_location": "तुमच्या गावाचे किंवा बाजाराचे नाव काय आहे?",
        "ask_problem": "तुमच्या पिकावर काय दिसत आहे? तुम्ही फोटोही पाठवू शकता.",
        "silence_1": "मी ऐकतो आहे, बोला.",
        "silence_2": "कृपया पुन्हा सांगाल का? एक, आजचा सल्ला. दोन, पिकाचा रोग. तीन, पीक नुकसान नोंदवणे. चार, बाजारभाव.",
        "unclear": "क्षमा करा, मला समजले नाही. कृपया पुन्हा बोला.",
        "off_topic": "क्षमा करा, मी फक्त शेती, योजना आणि बाजारभाव याबद्दल मदत करू शकतो.",
        "stopped": "ठीक आहे, मी थांबलो आहे. बोलायचे असल्यास बोला.",
        "slower": "ठीक आहे, आता मी हळू बोलेन.",
        "lang_switched": "ठीक आहे, आता आपण मराठीत बोलूया.",
        "goodbye": "तुम्ही कधीही कॉल करू शकता. धन्यवाद! पीक चांगले येवो. नमस्कार!",
        "delete_confirm_ask": "तुम्हाला तुमचे प्रोफाइल, अहवाल आणि फोटो कायमचे मिटवायचे आहेत का? हो किंवा नाही बोला.",
        "delete_done": "तुमचे प्रोफाइल, अहवाल आणि फोटो हटवले आहेत.",
        "delete_cancelled": "ठीक आहे, तुमचा कोणताही डेटा हटवलेला नाही.",
        "tod": {"morning": "सुप्रभात.", "afternoon": "शुभ दुपार.", "evening": "शुभ संध्याकाळ."},
    },
}

DEFAULT_OPTIONS: dict[str, list[dict[str, str]]] = {
    "hi": [
        {"num": "1", "label": "एक, आज की सलाह", "utterance": "एक, आज की सलाह"},
        {"num": "2", "label": "दो, फसल की बीमारी", "utterance": "दो, फसल की बीमारी"},
        {"num": "3", "label": "तीन, फसल का नुकसान बताना", "utterance": "तीन, फसल का नुकसान बताना"},
        {"num": "4", "label": "चार, मंडी भाव", "utterance": "चार, मंडी भाव"},
    ],
    "pa": [
        {"num": "1", "label": "ਇੱਕ, ਅੱਜ ਦੀ ਸਲਾਹ", "utterance": "ਇੱਕ, ਅੱਜ ਦੀ ਸਲਾਹ"},
        {"num": "2", "label": "ਦੋ, ਫ਼ਸਲ ਦੀ ਬਿਮਾਰੀ", "utterance": "ਦੋ, ਫ਼ਸਲ ਦੀ ਬਿਮਾਰੀ"},
        {"num": "3", "label": "ਤਿੰਨ, ਫ਼ਸਲ ਦਾ ਨੁਕਸਾਨ ਦੱਸਣਾ", "utterance": "ਤਿੰਨ, ਫ਼ਸਲ ਦਾ ਨੁਕਸਾਨ ਦੱਸਣਾ"},
        {"num": "4", "label": "ਚਾਰ, ਮੰਡੀ ਭਾਅ", "utterance": "ਚਾਰ, ਮੰਡੀ ਭਾਅ"},
    ],
    "or": [
        {"num": "1", "label": "ଏକ, ଆଜିର ପରାମର୍ଶ", "utterance": "ଏକ, ଆଜିର ପରାମର୍ଶ"},
        {"num": "2", "label": "ଦୁଇ, ଫସଲ ରୋଗ", "utterance": "ଦୁଇ, ଫସଲ ରୋଗ"},
        {"num": "3", "label": "ତିନି, ଫସଲ କ୍ଷତି ରିପୋର୍ଟ", "utterance": "ତିନି, ଫସଲ କ୍ଷତି ରିପୋର୍ଟ"},
        {"num": "4", "label": "ଚାରି, ମଣ୍ଡି ଦର", "utterance": "ଚାରି, ମଣ୍ଡି ଦର"},
    ],
    "bn": [
        {"num": "1", "label": "এক, আজকের পরামর্শ", "utterance": "এক, আজকের পরামর্শ"},
        {"num": "2", "label": "দুই, ফসলের রোগ", "utterance": "দুই, ফসলের রোগ"},
        {"num": "3", "label": "তিন, ফসলের ক্ষতির খবর", "utterance": "তিন, ফসলের ক্ষতির খবর"},
        {"num": "4", "label": "চার, মান্ডির দর", "utterance": "চার, মান্ডির দর"},
    ],
    "mr": [
        {"num": "1", "label": "एक, आजचा सल्ला", "utterance": "एक, आजचा सल्ला"},
        {"num": "2", "label": "दोन, पिकाचा रोग", "utterance": "दोन, पिकाचा रोग"},
        {"num": "3", "label": "तीन, पीक नुकसान नोंदवणे", "utterance": "तीन, पीक नुकसान नोंदवणे"},
        {"num": "4", "label": "चार, बाजारभाव", "utterance": "चार, बाजारभाव"},
    ],
}

CROP_PATTERNS = [
    ("Wheat", re.compile(r"\bwheat\b|\bgeh(?:u+|oo)n?\b|\bkanak\b|\bgahama\b|\bgahu\b|\bgom\b|गेह[ूँू]|गहू|गव्हा|ਕਣਕ|ଗହମ|গম", re.I)),
    ("Cotton", re.compile(r"\bcotton\b|\bkap[au]+s\b|\bnarm[ae]\b|कपास|कापूस|कपाशी|कापसा|ਨਰਮ[ਾੇ]|ਕਪਾਹ|କପା|তুলা", re.I)),
    ("Soybean", re.compile(r"\bsoy(?:bean|abean)?\b|सोयाब[ीि]न|ਸੋਇਆਬੀਨ|ସୋୟାବିନ୍|সয়াবিন", re.I)),
    ("Rice", re.compile(r"\b(?:rice|paddy|dhaan|dhan|jhona|bhat)\b|धान|भात|ਝੋਨ[ਾੇ]|ଧାନ|ধান", re.I)),
    ("Maize", re.compile(r"\b(?:maize|corn|makka|maka)\b|मक्क[ाी]|मका|ਮੱਕੀ|ମକା|ভুট্টা", re.I)),
    ("Onion", re.compile(r"\b(?:onion|pyaz|kanda)\b|प्याज|कांद[ाे]|ਪਿਆਜ਼|ପିଆଜ|পেঁয়াজ", re.I)),
]

YES_RE = re.compile(r"^(?:हाँ|हां|हा|होय?|जी|सब\s*सही|सही|ठीक|बरोबर|ਹਾਂ|ਹੋ|ହଁ|হ্যাঁ|haan|han|ho|hoy|yes|yeah|yep|ok|okay|sahi|samajh\s*aaya|batao|bataiye|aur\s*batao|ha\s*ji)(?:$|[\s,.!।])", re.I)
NO_RE = re.compile(r"^(?:नहीं|नही|नाही|नको|ना|ਨਹੀਂ|ਨਾ|ନାହିଁ|না|nahi|na|nako|no|nope|done|bas|khatam|ho\s*gaya|nahi\s*chahiye|band\s*karo)(?:$|[\s,.!।])", re.I)
OFF_TOPIC_RE = re.compile(r"\b(?:cricket|movie|film|song|music|politics|election|prime\s*minister|bitcoin|stock\s*market|joke|football|ipl)\b", re.I)
DELETE_DATA_RE = re.compile(
    r"(?:मेरा\s*(?:डेटा|डाटा|रिकॉर्ड|प्रोफाइल|खाता)\s*(?:मिटा|हटा|साफ|डिलीट)|मेरी\s*जानकारी\s*(?:मिटा|हटा)|"
    r"ਮੇਰਾ\s*(?:ਡੇਟਾ|ਡਾਟਾ|ਰਿਕਾਰਡ|ਪ੍ਰੋਫਾਈਲ)\s*(?:ਮਿਟਾ|ਹਟਾ|ਸਾਫ਼)|"
    r"ମୋ\s*(?:ତଥ୍ୟ|ଡାଟା|ରେକର୍ଡ|ପ୍ରୋଫାଇଲ୍)\s*(?:ଲିଭା|ହଟା)|"
    r"আমার\s*(?:তথ্য|ডেটা|ডাটা|প্রোফাইল)\s*(?:মুছ|হটা)|"
    r"माझा\s*(?:डेटा|डाटा|माहिती|प्रोफाइल)\s*(?:मिटव|हटव|काढ)|"
    r"\b(?:delete\s+my\s+data|erase\s+my\s+data|mera\s+data\s+mitao|remove\s+my\s+data)\b)",
    re.I,
)
LOCATION_STOPWORDS = re.compile(r"^(?:bhav|bhaa|price|rate|dara|dor|kya|mein|ka|ki|ke|da|di|er|ra|भाव|दर|दोर|क्या|में|का)$", re.I)


def _time_of_day(now: datetime | None = None) -> str:
    hour = (now or datetime.now(IST)).astimezone(IST).hour
    if hour < 12:
        return "morning"
    if hour < 17:
        return "afternoon"
    return "evening"


def _detect_language_switch(text: str) -> str:
    t = text.strip().lower()
    if re.search(r"\b(?:punjabi|panjabi)\b|पंजाबी|ਪੰਜਾਬੀ", t, re.I):
        return "pa"
    if re.search(r"\b(?:odia|oriya)\b|उड़िया|ओड़िया|ଓଡ଼ିଆ", t, re.I):
        return "or"
    if re.search(r"\b(?:bangla|bengali)\b|बांग्ला|बंगाली|বাংলা", t, re.I):
        return "bn"
    if re.search(r"\bmarathi\b|मराठी", t, re.I):
        return "mr"
    if re.search(r"\bhindi\b|हिंदी|हिन्दी|हਿੰਦੀ", t, re.I):
        return "hi"
    return ""


def _extract_crop(text: str) -> str:
    for cid, pat in CROP_PATTERNS:
        if pat.search(text):
            return cid
    return ""


def _extract_location(text: str) -> str:
    for known in ("Khed", "Songaon", "Pimpalgaon", "Baramati", "Rahuri", "Ludhiana", "Cuttack", "Bardhaman"):
        if re.search(rf"\b{known}\b", text, re.I):
            return known
    m = re.search(r"(?:गा[ँं]व|गाव|pind|gram|mandi|village|मंडी|पिंड)\s+([A-Za-z\u0900-\u097F\u0A00-\u0A7F\u0B00-\u0B7F\u0980-\u09FF]{2,30})", text, re.I)
    if m and not LOCATION_STOPWORDS.match(m.group(1).strip()):
        return m.group(1).strip()
    m_before = re.search(r"([A-Za-z\u0900-\u097F]{2,30})\s+(?:गा[ँं]व|गाव|मंडी|mandi|village)", text, re.I)
    if m_before and not LOCATION_STOPWORDS.match(m_before.group(1).strip()) and not _extract_crop(m_before.group(1)):
        return m_before.group(1).strip()
    return ""


def _classify_intent(text: str) -> str:
    t = text.strip().lower()
    if re.match(r"^(?:1|ek|eka|ik|एक|ਇੱਕ|ଏକ|এক)(\b|,|$)", t) or re.search(r"salah|advisory|poramorsho|paramarsh|सलाह|सल्ला|परामर्श|ਸਲਾਹ|ପରାମର୍ଶ|পরামর্শ", t, re.I):
        return "advisory"
    if re.match(r"^(?:2|do|don|dui|दो|दोन|ਦੋ|ଦୁଇ|দুই)(\b|,|$)", t) or re.search(r"bimari|disease|pest|rog|keed|कीड़|कीड|बीमारी|रोग|peela|daag|patte|leaf|patti|jal\s*gaya|sookh|ਬਿਮਾਰੀ|ରୋଗ|রোগ", t, re.I):
        return "crop_health"
    if re.match(r"^(?:3|teen|tin|tini|tinn|तीन|ਤਿੰਨ|ତିନି|তিন)(\b|,|$)", t) or re.search(r"nuksan|damage|kharab|barbad|claim|form|khyati|khoti|नुकसान|खराब|ख़राब|बर्बाद|नष्ट|नुकसानी|पीक\s*नुकसान|ਨੁਕਸਾਨ|ਖ਼ਰਾਬ|ਖਰਾਬ|ਬਰਬਾਦ|ਨਸ਼ਟ|କ୍ଷତି|ନଷ୍ଟ|ଖରାପ|ক্ষতি|নষ্ট|খারাপ", t, re.I):
        return "crop_loss"
    if re.match(r"^(?:4|chaar|char|chari|चार|ਚਾਰ|ଚାରି|চার)(\b|,|$)", t) or re.search(r"mandi|bhav|bhaa|price|rate|dor|dara|भाव|मंडी|बाजार|ਮੰਡੀ|ਭਾਅ|ମଣ୍ଡି|ଦର|মান্ডি|দর", t, re.I):
        return "mandi"
    if re.search(r"paani|pani|sinchai|irrigat|water|पानी|पाणी|सिंच|ਪਾਣੀ|ପାଣି|পানি", t, re.I):
        return "irrigation"
    if re.search(r"yield|paidawar|kitn[ai]\s*(?:fasal|hoga|padega|jhaad)|उत्पादन|पैदावार|ਝਾੜ|ଅମଳ|ফলন", t, re.I):
        return "yield"
    if re.search(r"kya\s*(?:uga|bo[uy]|laga)|recommend|what.*grow|कौन.*फसल|अगली\s*फसल|पुढचे\s*पीक", t, re.I):
        return "recommend"
    return ""


def create_assistant_session(profile: dict[str, Any] | None = None, *, now: datetime | None = None) -> dict[str, Any]:
    prof = dict(profile or {})
    saved_lang = prof.get("language") if prof.get("language") in SUPPORTED_LANGS else ""
    lang = saved_lang or "hi"
    copy = COPY[lang]
    tod = copy["tod"][_time_of_day(now)]
    name = str(prof.get("name") or "").strip()
    greet = copy["greeting_named"].format(name=name, tod=tod) if name else copy["greeting_anon"].format(tod=tod)

    if not saved_lang:
        spoken = sanitize_for_tts(f"{greet} {copy['ask_language']}")
        stage = "language_select"
        options = [
            {"num": "1", "label": "हिंदी", "utterance": "Hindi"},
            {"num": "2", "label": "ਪੰਜਾਬੀ", "utterance": "Punjabi"},
            {"num": "3", "label": "ଓଡ଼ିଆ", "utterance": "Odia"},
            {"num": "4", "label": "বাংলা", "utterance": "Bangla"},
        ]
    else:
        spoken = sanitize_for_tts(f"{greet} {copy['options_intro']}")
        stage = "menu"
        options = DEFAULT_OPTIONS[lang]

    return {
        "lang": lang,
        "profile": {
            "name": name,
            "language": saved_lang,
            "village": str(prof.get("village") or "").strip(),
            "crops": list(prof.get("crops") or []),
        },
        "stage": stage,
        "pendingIntent": "",
        "pendingSlot": "",
        "pendingData": {},
        "lastSpoken": spoken,
        "lastTool": None,
        "toolCalls": [],
        "formSession": None,
        "reportSubmittedId": "",
        "completedSummary": [],
        "history": [],
        "silenceCount": 0,
        "speechRate": 0.95,
        "ended": False,
        "options": options,
        "spokenText": spoken,
    }


def _push_history(session: dict[str, Any]) -> list[dict[str, Any]]:
    snapshot = {
        "stage": session["stage"],
        "lang": session["lang"],
        "pendingIntent": session["pendingIntent"],
        "pendingSlot": session["pendingSlot"],
        "pendingData": dict(session["pendingData"]),
        "lastSpoken": session["lastSpoken"],
        "options": list(session["options"]),
    }
    return [*session.get("history", [])[-6:], snapshot]


def _reply(session: dict[str, Any], spoken: str, *, stage: str | None = None, options: list[dict[str, str]] | None = None, tool_calls: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    lang = session["lang"]
    clean = sanitize_for_tts(spoken, lang=lang)
    return {
        **session,
        "stage": stage if stage is not None else session["stage"],
        "lastSpoken": clean,
        "spokenText": clean,
        "options": options if options is not None else DEFAULT_OPTIONS[lang],
        "toolCalls": tool_calls or [],
    }


def _completed_label(kind: str, lang: str, crop: str = "") -> str:
    c = crop_display(crop, lang) if crop else ""
    labels = {
        "advisory": {
            "hi": f"{c} की सलाह",
            "pa": f"{c} ਦੀ ਸਲਾਹ",
            "or": f"{c} ପରାମର୍ଶ",
            "bn": f"{c} এর পরামর্শ",
            "mr": f"{c} चा सल्ला",
        },
        "irrigation": {
            "hi": f"{c} की सिंचाई",
            "pa": f"{c} ਦੀ ਸਿੰਚਾਈ",
            "or": f"{c} ଜଳସେଚਨ",
            "bn": f"{c} এর সেচ",
            "mr": f"{c} ची सिंचन",
        },
        "yield": {
            "hi": f"{c} की पैदावार",
            "pa": f"{c} ਦਾ ਝਾੜ",
            "or": f"{c} ଅମଳ",
            "bn": f"{c} এর ফলন",
            "mr": f"{c} चे उत्पादन",
        },
        "recommend": {
            "hi": "फसल सुझाव",
            "pa": "ਫ਼ਸਲ ਸੁਝਾਅ",
            "or": "ଫସଲ ସୁପାରିଶ",
            "bn": "ফসল পরামর্শ",
            "mr": "पीक शिफारस",
        },
        "mandi": {
            "hi": f"{c} का मंडी भाव",
            "pa": f"{c} ਦਾ ਮੰਡੀ ਭਾਅ",
            "or": f"{c} ମଣ୍ଡି ଦର",
            "bn": f"{c} এর মান্ডির দর",
            "mr": f"{c} चा बाजारभाव",
        },
        "crop_health": {
            "hi": "फसल की बीमारी की जाँच",
            "pa": "ਫ਼ਸਲ ਦੀ ਬਿਮਾਰੀ ਦੀ ਜਾਂਚ",
            "or": "ଫସଲ ରୋଗ ଯାଞ୍ଚ",
            "bn": "ফসলের রোগ পরীক্ষা",
            "mr": "पिकाच्या रोगाची तपासणी",
        },
        "crop_loss": {
            "hi": "फसल नुकसान रिपोर्ट",
            "pa": "ਫ਼ਸਲ ਨੁਕਸਾਨ ਰਿਪੋਰਟ",
            "or": "ଫସଲ କ୍ଷତି ରିପୋର୍ଟ",
            "bn": "ফসলের ক্ষতির রিপোর্ট",
            "mr": "पीक नुकसान अहवाल",
        },
    }
    return labels.get(kind, {}).get(lang) or labels.get(kind, {}).get("hi") or ""


def _ending_summary(items: list[str], lang: str) -> str:
    if not items:
        return ""
    joined = ", ".join(items)
    templates = {
        "hi": f"आज हमने {joined} पर बात की। ",
        "pa": f"ਅੱਜ ਅਸੀਂ {joined} ਬਾਰੇ ਗੱਲ ਕੀਤੀ। ",
        "or": f"ଆଜି ଆମେ {joined} ବିଷୟରେ କଥା ହେଲୁ। ",
        "bn": f"আজ আমরা {joined} নিয়ে কথা বললাম। ",
        "mr": f"आज आपण {joined} यावर बोललो. ",
    }
    return templates.get(lang, templates["hi"])


def _execute_intent(session: dict[str, Any], intent: str, text: str, photo: str = "") -> dict[str, Any]:
    lang = session["lang"]
    copy = COPY[lang]
    crop = _extract_crop(text) or session["pendingData"].get("crop") or (session["profile"].get("crops") or [""])[0]
    location = _extract_location(text) or session["pendingData"].get("location") or session["profile"].get("village") or ""

    if intent == "advisory":
        if not crop:
            return _reply({**session, "pendingIntent": "advisory", "pendingSlot": "crop"}, copy["ask_crop"], stage="slot_fill", options=[])
        res = get_advisory(crop, location, lang)
        session["completedSummary"].append(_completed_label("advisory", lang, crop))
        initial_points = sanitize_for_tts(" ".join(res["points"][:2]), lang=lang)
        return _reply(
            {**session, "lastTool": res, "pendingIntent": "advisory"},
            f"{initial_points} {copy['more_detail_ask']}",
            stage="advisory_followup",
            options=[],
            tool_calls=[res],
        )

    if intent == "irrigation":
        if not crop:
            return _reply({**session, "pendingIntent": "irrigation", "pendingSlot": "crop"}, copy["ask_crop"], stage="slot_fill", options=[])
        res = irrigation_advisor(crop, location, lang=lang)
        session["completedSummary"].append(_completed_label("irrigation", lang, crop))
        return _reply({**session, "lastTool": res}, f"{res['spoken']} {copy['satisfaction_ask']}", stage="satisfaction", options=[], tool_calls=[res])

    if intent == "yield":
        if not crop:
            return _reply({**session, "pendingIntent": "yield", "pendingSlot": "crop"}, copy["ask_crop"], stage="slot_fill", options=[])
        res = yield_forecast(crop, location, lang=lang)
        session["completedSummary"].append(_completed_label("yield", lang, crop))
        return _reply({**session, "lastTool": res}, f"{res['spoken']} {copy['satisfaction_ask']}", stage="satisfaction", options=[], tool_calls=[res])

    if intent == "recommend":
        if not location:
            return _reply({**session, "pendingIntent": "recommend", "pendingSlot": "location"}, copy["ask_location"], stage="slot_fill", options=[])
        res = crop_recommendation(location, lang=lang)
        session["completedSummary"].append(_completed_label("recommend", lang))
        return _reply({**session, "lastTool": res}, f"{res['spoken']} {copy['satisfaction_ask']}", stage="satisfaction", options=[], tool_calls=[res])

    if intent == "mandi":
        if not crop:
            return _reply({**session, "pendingIntent": "mandi", "pendingSlot": "crop"}, copy["ask_crop"], stage="slot_fill", options=[])
        res = mandi_price(crop, location, lang=lang)
        session["completedSummary"].append(_completed_label("mandi", lang, crop))
        return _reply({**session, "lastTool": res}, f"{res['spoken']} {copy['satisfaction_ask']}", stage="satisfaction", options=[], tool_calls=[res])

    if intent == "crop_health":
        if not text or (re.match(r"^(?:2|do|don|dui|दो|दोन|ਦੋ|ଦୁଇ|দুই)$", text.strip(), re.I) and not photo):
            return _reply({**session, "pendingIntent": "crop_health", "pendingSlot": "symptoms"}, copy["ask_problem"], stage="slot_fill", options=[])
        res = crop_health(crop, text, photo, lang=lang)
        session["completedSummary"].append(_completed_label("crop_health", lang))
        return _reply({**session, "lastTool": res}, f"{res['spoken']} {copy['satisfaction_ask']}", stage="satisfaction", options=[], tool_calls=[res])

    if intent == "crop_loss":
        fs = create_loss_session(lang)
        tool_calls: list[dict[str, Any]] = []
        if re.search(r"barish|rain|gehu|wheat|cotton|kapas|narm|khed|songaon|acre|kal|aaj|कल|काल|बारिश|पाऊस|खराब|नष्ट|ਮੀਂਹ|ਖ਼ਰਾਬ|ਕੱਲ੍ਹ|ਅੱਜ|ବର୍ଷା|ଖରାପ|ନଷ୍ଟ|କାଲି|বৃষ্টি|খারাপ|নষ্ট|গতকাল", text, re.I):
            fs = advance_loss_session(fs, text, lang=lang, photo_data=photo)
            tool_calls = [
                {"tool": "form_fill", "field": f, "value": fs["fields"][f]["value"]}
                for f in fs.get("lastUpdatedFields", [])
                if f in fs.get("fields", {})
            ]
        return _reply({**session, "formSession": fs, "pendingIntent": "crop_loss", "reportSubmittedId": ""}, fs["prompt"], stage="form_fill", options=[], tool_calls=tool_calls)

    return _reply(session, copy["unclear"], stage="menu")


def advance_assistant_session(
    previous: dict[str, Any],
    spoken_input: str = "",
    *,
    silence: bool = False,
    photo: str = "",
    offline: bool = False,
) -> dict[str, Any]:
    s: dict[str, Any] = {
        **previous,
        "profile": dict(previous.get("profile") or {}),
        "pendingData": dict(previous.get("pendingData") or {}),
        "completedSummary": list(previous.get("completedSummary") or []),
        "history": list(previous.get("history") or []),
        "toolCalls": [],
    }
    lang = s.get("lang")
    if not isinstance(lang, str) or lang not in SUPPORTED_LANGS:
        lang = "hi"
        s["lang"] = lang
    copy = COPY[lang]

    if s.get("ended"):
        return s

    if silence or (not str(spoken_input or "").strip() and not photo):
        count = s.get("silenceCount", 0) + 1
        s["silenceCount"] = count
        if count == 1:
            return _reply(s, copy["silence_1"], stage=s["stage"], options=s.get("options"))
        if count == 2:
            return _reply(s, copy["silence_2"], stage="menu", options=DEFAULT_OPTIONS[lang])
        return _reply({**s, "ended": True}, copy["goodbye"], stage="ended", options=[])

    s["silenceCount"] = 0
    text = str(spoken_input or "").strip()

    if re.search(r"\b(?:dobara\s*bolo|repeat|phir\s*se\s*bolo)\b|दोबारा\s*बोलो|पुन्हा\s*सांगा|ਦੁਬਾਰਾ|ପୁଣି|আবার", text, re.I):
        return _reply(s, s.get("lastSpoken") or copy["options_intro"], stage=s["stage"], options=s.get("options"))

    if re.search(r"\b(?:dheere\s*bolo|slower|slow\s*down|halu\s*bola)\b|धीरे\s*बोलो|हळू\s*बोला|ਹੌਲੀ|ଧୀରେ|ধীরে", text, re.I):
        s["speechRate"] = 0.72
        return _reply(s, f"{copy['slower']} {s.get('lastSpoken') or ''}".strip(), stage=s["stage"], options=s.get("options"))

    if re.search(r"\b(?:ruko|stop|chup|thamba)\b|रुको|थांबा|ਰੁਕੋ|ରହ|থামো", text, re.I):
        return _reply(s, copy["stopped"], stage="paused", options=DEFAULT_OPTIONS[lang])

    if re.search(r"\b(?:madad|help)\b|मदद|ਮਦਦ|ସାହାଯ୍ୟ|সাহায্য", text, re.I):
        return _reply(s, copy["options_intro"], stage="menu", options=DEFAULT_OPTIONS[lang])

    if re.search(r"\b(?:peeche\s*jao|go\s*back|back)\b|पीछे\s*जाओ|मागे\s*जा|ਪਿੱਛੇ|ପଛକୁ|পিছনে", text, re.I):
        if s["history"]:
            prev_snap = s["history"].pop()
            restored = {**s, **prev_snap, "formSession": None}
            return _reply(restored, restored["lastSpoken"], stage=restored["stage"], options=restored["options"])
        return _reply({**s, "formSession": None}, copy["options_intro"], stage="menu", options=DEFAULT_OPTIONS[lang])

    switched = _detect_language_switch(text)
    if re.search(r"\bbhasha\s*badlo\b|\bchange\s*language\b|भाषा\s*बदलो|भाषा\s*बदला|ਭਾਸ਼ਾ\s*ਬਦਲੋ|ଭାଷା\s*ବଦଳ|ভাষা\s*বদল", text, re.I) and not switched:
        s["history"] = _push_history(s)
        return _reply(
            {**s, "pendingSlot": "language"},
            copy["ask_language"],
            stage="language_select",
            options=[
                {"num": "1", "label": "हिंदी", "utterance": "Hindi"},
                {"num": "2", "label": "ਪੰਜਾਬੀ", "utterance": "Punjabi"},
                {"num": "3", "label": "ଓଡ଼ିଆ", "utterance": "Odia"},
                {"num": "4", "label": "বাংলা", "utterance": "Bangla"},
            ],
        )

    if switched and (s["stage"] == "language_select" or len(text.split()) <= 2 or re.search(r"bhasha|language|mein\s*baat|speak\s*in|vich|madhye|बोल|मराठी|हिंदी|पंजाबी|ਭਾਸ਼ਾ", text, re.I)):
        s["lang"] = switched
        s["profile"]["language"] = switched
        new_copy = COPY[switched]
        if s["stage"] == "slot_fill" and s.get("pendingSlot"):
            slot_prompt = {
                "crop": new_copy["ask_crop"],
                "location": new_copy["ask_location"],
                "symptoms": new_copy["ask_problem"],
            }.get(s["pendingSlot"], new_copy["options_intro"])
            return _reply(s, f"{new_copy['lang_switched']} {slot_prompt}", stage="slot_fill", options=[])
        return _reply(s, f"{new_copy['lang_switched']} {new_copy['options_intro']}", stage="menu", options=DEFAULT_OPTIONS[switched])

    if offline:
        cache = offline_cache_payload()
        crop = _extract_crop(text) or "Wheat"
        points = cache["advisories"].get(crop, cache["advisories"]["Wheat"]).get(lang, cache["advisories"]["Wheat"]["hi"])
        note = cache["fallbackNote"].get(lang, cache["fallbackNote"]["hi"])
        return _reply(s, f"{note} {' '.join(points[:2])} {copy['satisfaction_ask']}", stage="satisfaction", options=[])

    if OFF_TOPIC_RE.search(text):
        return _reply(s, copy["off_topic"], stage="menu")

    s["history"] = _push_history(s)

    if s["stage"] == "language_select":
        by_num = {"1": "hi", "2": "pa", "3": "or", "4": "bn"}
        picked = by_num.get(text.strip()) or switched
        if picked:
            s["lang"] = picked
            s["profile"]["language"] = picked
            nc = COPY[picked]
            return _reply(s, f"{nc['lang_switched']} {nc['options_intro']}", stage="menu", options=DEFAULT_OPTIONS[picked])
        direct_intent = _classify_intent(text)
        if direct_intent:
            s["lang"] = "hi"
            s["profile"]["language"] = "hi"
            return _execute_intent(s, direct_intent, text, photo)
        if YES_RE.match(text):
            s["lang"] = "hi"
            s["profile"]["language"] = "hi"
            return _reply(s, f"{COPY['hi']['lang_switched']} {COPY['hi']['options_intro']}", stage="menu", options=DEFAULT_OPTIONS["hi"])
        return _reply(s, copy["ask_language"], stage="language_select")

    if s.get("stage") == "delete_confirm":
        if YES_RE.match(text):
            cleared_profile = {"name": "", "language": "", "village": "", "crops": []}
            return _reply(
                {**s, "formSession": None, "reportSubmittedId": "", "profile": cleared_profile},
                f"{copy['delete_done']} {copy['more_ask']}",
                stage="ask_more",
                options=DEFAULT_OPTIONS[lang],
                tool_calls=[{"tool": "delete_my_data", "confirmed": True}],
            )
        if NO_RE.match(text):
            return _reply(s, f"{copy['delete_cancelled']} {copy['more_ask']}", stage="ask_more", options=DEFAULT_OPTIONS[lang])
        return _reply(s, copy["delete_confirm_ask"], stage="delete_confirm", options=[])

    if DELETE_DATA_RE.search(text):
        return _reply(s, copy["delete_confirm_ask"], stage="delete_confirm", options=[])

    if s["stage"] == "form_fill" and s.get("formSession"):
        next_fs = advance_loss_session(s["formSession"], text, lang=lang, photo_data=photo)
        s["formSession"] = next_fs
        tool_calls = [
            {"tool": "form_fill", "field": f, "value": next_fs["fields"][f]["value"]}
            for f in next_fs.get("lastUpdatedFields", [])
            if f in next_fs.get("fields", {})
        ]
        if next_fs["stage"] == "done" and next_fs.get("readyToSubmit"):
            s["completedSummary"].append(_completed_label("crop_loss", lang))
            return _reply(
                s,
                f"{next_fs['prompt']} {copy['satisfaction_ask']}",
                stage="satisfaction",
                options=[],
                tool_calls=tool_calls,
            )
        if next_fs["stage"] == "cancelled":
            s["formSession"] = None
            return _reply(
                s,
                f"{next_fs['prompt']} {copy['more_ask']}",
                stage="ask_more",
                options=DEFAULT_OPTIONS[lang],
                tool_calls=tool_calls,
            )
        return _reply(s, next_fs["prompt"], stage="form_fill", options=[], tool_calls=tool_calls)

    if s["stage"] == "slot_fill" and s.get("pendingIntent"):
        intent = s["pendingIntent"]
        if s["pendingSlot"] == "crop":
            found_crop = _extract_crop(text)
            if not found_crop:
                return _reply(s, copy["ask_crop"], stage="slot_fill", options=[])
            s["pendingData"]["crop"] = found_crop
        elif s["pendingSlot"] == "location":
            found_loc = _extract_location(text) or (text if len(text.split()) <= 3 else "")
            if not found_loc:
                return _reply(s, copy["ask_location"], stage="slot_fill", options=[])
            s["pendingData"]["location"] = found_loc
        s["pendingSlot"] = ""
        return _execute_intent(s, intent, text, photo)

    if s["stage"] == "advisory_followup":
        if YES_RE.match(text):
            last_tool = s.get("lastTool") or {}
            extra_text = " ".join(last_tool.get("points", [])[2:]).strip()
            msg = f"{extra_text} {copy['satisfaction_ask']}".strip() if extra_text else copy["satisfaction_ask"]
            return _reply(s, msg, stage="satisfaction", options=[])
        if NO_RE.match(text):
            return _reply(s, copy["more_ask"], stage="ask_more")

    if s["stage"] == "satisfaction":
        if re.search(r"dobara|nahi\s*samajh|samajh\s*nahi|फिर\s*से|नहीं\s*समझ|ਦੁਬਾਰਾ|ପୁଣି|আবার", text, re.I):
            return _reply(s, f"{copy['simpler_help']} {s.get('lastSpoken', '')}", stage="satisfaction", options=[])
        if YES_RE.match(text):
            return _reply(s, copy["more_ask"], stage="ask_more")
        if NO_RE.match(text):
            return _reply(s, copy["simpler_help"], stage="ask_more")

    if s["stage"] in ("ask_more", "menu", "paused") and NO_RE.match(text):
        done_note = _ending_summary(s["completedSummary"], lang)
        return _reply({**s, "ended": True}, f"{done_note}{copy['goodbye']}", stage="ended", options=[])

    intent = _classify_intent(text)
    if intent:
        s["pendingData"] = {}
        return _execute_intent(s, intent, text, photo)

    if photo:
        return _execute_intent(s, "crop_health", text or "leaf problem", photo)

    return _reply(s, copy["unclear"], stage="menu")

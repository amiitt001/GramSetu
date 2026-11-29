// Data-driven crop-loss form schema and conversational voice slot-filling engine.
// Shared between the browser voice UI and Node backend routes.

export const LOSS_FORM_SCHEMA = {
  id: 'crop-loss-v1',
  title: {
    hi: 'फसल नुकसान रिपोर्ट',
    mr: 'पीक नुकसान अहवाल',
    en: 'Crop-loss report'
  },
  fields: [
    {
      key: 'crop',
      required: true,
      label: { hi: 'फसल', mr: 'पीक', en: 'Crop' },
      prompt: {
        hi: 'किस फसल को नुकसान हुआ है? जैसे गेहूँ, कपास, सोयाबीन या धान।',
        mr: 'कोणत्या पिकाचे नुकसान झाले आहे? जसे की गहू, कापूस, सोयाबीन किंवा भात.'
      }
    },
    {
      key: 'cause',
      required: true,
      label: { hi: 'नुकसान का कारण', mr: 'नुकसानीचे कारण', en: 'Cause of damage' },
      prompt: {
        hi: 'नुकसान किस वजह से हुआ? जैसे अधिक बारिश, ओलावृष्टि, सूखा या कीड़े।',
        mr: 'नुकसान कशामुळे झाले? जसे की जास्त पाऊस, गारपीट, दुष्काळ किंवा कीड.'
      }
    },
    {
      key: 'village',
      required: true,
      label: { hi: 'गाँव', mr: 'गाव', en: 'Village' },
      prompt: {
        hi: 'आपके गाँव का नाम क्या है?',
        mr: 'तुमच्या गावाचे नाव काय आहे?'
      }
    },
    {
      key: 'area',
      required: true,
      label: { hi: 'प्रभावित रकबा', mr: 'बाधित क्षेत्र', en: 'Affected area' },
      prompt: {
        hi: 'कितने एकड़ या हेक्टेयर में नुकसान हुआ है?',
        mr: 'किती एकर किंवा हेक्टर क्षेत्राचे नुकसान झाले आहे?'
      }
    },
    {
      key: 'lossDate',
      required: true,
      label: { hi: 'नुकसान की तारीख', mr: 'नुकसानीची तारीख', en: 'Date of damage' },
      prompt: {
        hi: 'यह नुकसान कब हुआ? जैसे कल, आज या तारीख बोलें।',
        mr: 'हे नुकसान कधी झाले? जसे की काल, आज किंवा तारीख सांगा.'
      }
    },
    {
      key: 'photo',
      required: false,
      label: { hi: 'खेत की फोटो (वैकल्पिक)', mr: 'शेताचा फोटो (ऐच्छिक)', en: 'Field photo (optional)' },
      prompt: {
        hi: 'क्या आपके पास खेत की फोटो है? फोटो जोड़ें, या आगे बढ़ने के लिए "नहीं" बोलें।',
        mr: 'तुमच्याकडे शेताचा फोटो आहे का? फोटो जोडा, किंवा पुढे जाण्यासाठी "नाही" म्हणा.'
      }
    }
  ]
};

export const LOSS_COPY = {
  hi: {
    opening: 'नमस्ते। बताइए आपकी किस फसल को और कैसे नुकसान हुआ है?',
    openingHint: 'जैसे बोलें: "कल की बारिश से मेरे गेहूँ की फसल खराब हो गई।"',
    retry: 'बात साफ़ समझ नहीं आई। कृपया एक बार फिर आराम से बोलें।',
    confirmAsk: 'क्या यह पूरी जानकारी सही है? हाँ बोलें, या जो बदलना हो वह बोलें।',
    saved: 'धन्यवाद। आपकी फसल नुकसान रिपोर्ट तैयार हो गई है और कृषि अधिकारी के लिए दर्ज कर ली गई है।',
    skipPhoto: 'ठीक है, बिना फोटो के आगे बढ़ते हैं।',
    correctionAck: 'बदलाव दर्ज कर लिया है। ',
    summaryPrefix: 'कृपया सुनकर पुष्टि करें। ',
    smsHeader: 'ग्रामसेतु फसल नुकसान पावती',
    whatsappHeader: '🌾 *ग्रामसेतु फसल नुकसान रिपोर्ट (समीक्षा हेतु तैयार)*',
    samples: {
      opening: 'कल की बारिश से मेरे गेहूँ की फसल खराब हो गई।',
      crop: 'गेहूँ',
      cause: 'अधिक बारिश से पानी भर गया',
      village: 'खेड',
      area: '2 एकड़',
      lossDate: 'कल',
      photo: 'फोटो नहीं है',
      confirm: 'हाँ, जानकारी सही है',
      correct: 'गाँव सोनगाँव कर दो'
    }
  },
  mr: {
    opening: 'नमस्कार. तुमच्या कोणत्या पिकाचे आणि कशामुळे नुकसान झाले आहे ते सांगा?',
    openingHint: 'उदाहरणार्थ बोला: "कालच्या पावसामुळे माझ्या गव्हाचे पीक खराब झाले."',
    retry: 'बोलणे स्पष्ट समजले नाही. कृपया पुन्हा एकदा सावकाश सांगा.',
    confirmAsk: 'ही सर्व माहिती बरोबर आहे का? हो म्हणा, किंवा जे बदलायचे आहे ते बोला.',
    saved: 'धन्यवाद. तुमचा पीक नुकसान अहवाल तयार झाला असून कृषी अधिकाऱ्यांकडे नोंदवला आहे.',
    skipPhoto: 'ठीक आहे, फोटोशिवाय पुढे जाऊया.',
    correctionAck: 'बदल नोंदवला आहे. ',
    summaryPrefix: 'कृपया ऐकून खात्री करा. ',
    smsHeader: 'ग्रामसेतू पीक नुकसान पावती',
    whatsappHeader: '🌾 *ग्रामसेतू पीक नुकसान अहवाल (तपासणीसाठी तयार)*',
    samples: {
      opening: 'कालच्या पावसामुळे माझ्या गव्हाचे पीक खराब झाले.',
      crop: 'गहू',
      cause: 'जास्त पावसामुळे पाणी साचले',
      village: 'खेड',
      area: '२ एकर',
      lossDate: 'काल',
      photo: 'फोटो नाही',
      confirm: 'हो, माहिती बरोबर आहे',
      correct: 'गाव सोनगाव करा'
    }
  }
};

const CROPS = [
  { id: 'Wheat', hi: 'गेहूँ', mr: 'गहू', re: /\bwheat\b|गेह[ूँू]|गहू|गव्हा|gehu|gehoon|gahu|gavh/iu },
  { id: 'Cotton', hi: 'कपास', mr: 'कापूस', re: /\bcotton\b|कपास|कापूस|कपाशी|कापसा|kapas|kapus|kapashi/iu },
  { id: 'Soybean', hi: 'सोयाबीन', mr: 'सोयाबीन', re: /\bsoy(?:bean|abean)?\b|सोयाब[ीि]न|soya/iu },
  { id: 'Rice', hi: 'धान', mr: 'भात', re: /\b(?:rice|paddy)\b|धान|भात|चावल|तांदूळ|dhan|bhat/iu },
  { id: 'Maize', hi: 'मक्का', mr: 'मका', re: /\b(?:maize|corn)\b|मक्क[ाी]|मका|मकई|makka|maka/iu },
  { id: 'Onion', hi: 'प्याज', mr: 'कांदा', re: /\bonion\b|प्याज|कांद[ाे]|pyaz|kanda/iu },
  { id: 'Sugarcane', hi: 'गन्ना', mr: 'ऊस', re: /\bsugarcane\b|गन्न[ाे]|ऊस|उसा|ganna|oos/iu },
  { id: 'Tur', hi: 'अरहर (तूर)', mr: 'तूर', re: /\b(?:tur|toor|pigeon\s*pea)\b|अरहर|तूर|तुरी|toor|arhar/iu },
  { id: 'Gram', hi: 'चना', mr: 'हरभरा', re: /\b(?:gram|chickpea)\b|चना|चने|हरभरा|chana|harbhara/iu }
];

const CAUSES = [
  { id: 'Heavy rain', hi: 'अधिक बारिश / जलभराव', mr: 'जास्त पाऊस / पाणी साचणे', re: /\b(?:rain|rainfall|flood|waterlog|heavy rain)\b|बारिश|बरसात|पानी भर|बाढ़|पाऊस|पावसा|अतिवृष्टी|पाणी साच|barish|baarish|paus|paavs|atirushti/iu },
  { id: 'Hailstorm', hi: 'ओलावृष्टि', mr: 'गारपीट', re: /\bhail(?:storm)?\b|ओल[ाे]|ओलावृष्टि|गारपीट|गारा|ola|olavrishti|garpit/iu },
  { id: 'Drought', hi: 'सूखा / पानी की कमी', mr: 'दुष्काळ / पाण्याची कमतरता', re: /\bdrought\b|dry\s*spell|सूखा|सुखा|दुष्काळ|पाणी नाही|sukha|dushkal/iu },
  { id: 'Pest / disease', hi: 'कीट या रोग', mr: 'कीड किंवा रोग', re: /\b(?:pest|insect|disease|blight|worm|locust|whitefly)\b|कीड़|कीट|रोग|बीमारी|सफेद मक्खी|कीड|पांढरी माशी|अळी|keed|rog|ali/iu },
  { id: 'Frost / cold', hi: 'पाला / ठंड', mr: 'दव / थंडी', re: /\bfrost\b|cold\s*wave|पाला|शीत|थंड|दव|pala|thand/iu },
  { id: 'Strong wind', hi: 'तेज़ आँधी / हवा', mr: 'वादळी वारा', re: /\b(?:wind|storm|cyclone)\b|आँधी|आंधी|तूफान|तेज़ हवा|वादळ|वारा|aandhi|wadal|vara/iu }
];

const KNOWN_VILLAGES = [
  { canonical: 'Songaon', hi: 'सोनगाँव', mr: 'सोनगाव', re: /songaon|सोनगा[ँं]?व|सोनगाव/iu },
  { canonical: 'Khed', hi: 'खेड', mr: 'खेड', re: /\bkhed\b|खेड|खेड़/iu },
  { canonical: 'Pimpalgaon', hi: 'पिंपलगाँव', mr: 'पिंपळगाव', re: /pimpalgaon|पिंप[लळ]गा[ँं]?व|पिंपळगाव/iu },
  { canonical: 'Baramati', hi: 'बारामती', mr: 'बारामती', re: /baramati|बारामती/iu },
  { canonical: 'Rahuri', hi: 'राहुरी', mr: 'राहुरी', re: /rahuri|राहुरी/iu }
];

const NUMBER_WORDS = {
  एक: '1', ek: '1', one: '1',
  दो: '2', दोन: '2', do: '2', don: '2', two: '2',
  तीन: '3', teen: '3', tin: '3', three: '3',
  चार: '4', char: '4', chaar: '4', four: '4',
  पाँच: '5', पांच: '5', पाच: '5', panch: '5', paach: '5', five: '5',
  छह: '6', सहा: '6', chhah: '6', saha: '6', six: '6',
  सात: '7', saat: '7', seven: '7',
  आठ: '8', aath: '8', eight: '8',
  नौ: '9', नऊ: '9', nau: '9', nine: '9',
  दस: '10', दहा: '10', das: '10', daha: '10', ten: '10',
  आधा: '0.5', अर्धा: '0.5', aadha: '0.5', ardha: '0.5', half: '0.5',
  डेढ़: '1.5', दीड: '1.5', dedh: '1.5', deed: '1.5',
  ढाई: '2.5', अडीच: '2.5', dhai: '2.5', adich: '2.5'
};

const DEVANAGARI_DIGITS = { '०': '0', '१': '1', '२': '2', '३': '3', '४': '4', '५': '5', '६': '6', '७': '7', '८': '8', '९': '9' };
const normalizeDigits = s => String(s ?? '').replace(/[०-९]/g, d => DEVANAGARI_DIGITS[d] || d);

const AFFIRMATIVE_RE = /^(?:हाँ|हां|हा|होय?|जी(?:\s*हाँ)?|सब\s*(?:सही|ठीक)(?:\s*है)?|सगळ[ंे]\s*बरोबर(?:\s*आहे)?|सही(?:\s*है)?|ठीक(?:\s*है)?|बरोबर(?:\s*आहे)?|भेज\s*दो|जमा\s*करो|पाठवा|नक्की|yes|yeah|yep|correct|confirm|submit|send|ok|okay|haan|han|ho|hoy|barobar|sahi|sab\s*sahi)(?:$|[\s,.।!])/iu;
const NEGATIVE_RE = /^(?:नहीं|नही|नाही|नको|मत|छोड़ो|आगे\s*बढ़[ोंो]|पुढे\s*जा|skip|no|nope|none|nahi|nako|na|photo nahi|फोटो नहीं|फोटो नाही)(?:$|[\s,.।!])/iu;

function formatDateISO(offsetDays = 0, now = new Date()) {
  const d = new Date(now);
  d.setDate(d.getDate() + offsetDays);
  return d.toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' });
}

function formatDateDisplay(iso, lang = 'hi') {
  const date = new Date(iso + 'T12:00:00+05:30');
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleDateString(lang === 'mr' ? 'mr-IN' : 'hi-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric'
  });
}

function extractArea(text, lang = 'hi') {
  const normalized = normalizeDigits(text);
  const unitRe = '(acres?|acre|hectares?|hectare|bigha|guntha|एक[डड़]|एकर|हेक्टेयर|हेक्टर|बीघा|गुंठा|ekad|ekar|hektar|bigha|guntha)';
  const numWordPattern = Object.keys(NUMBER_WORDS).join('|');
  const m = normalized.match(new RegExp(`(\\d+(?:\\.\\d+)?|${numWordPattern})\\s*${unitRe}`, 'iu'));
  if (!m) return null;
  const rawNum = m[1].toLowerCase();
  const num = NUMBER_WORDS[rawNum] || rawNum;
  const unitRaw = m[2].toLowerCase();
  let unit = { hi: 'एकड़', mr: 'एकर', en: 'acre' };
  if (/hect|हेक्ट/.test(unitRaw)) unit = { hi: 'हेक्टेयर', mr: 'हेक्टर', en: 'hectare' };
  else if (/bigha|बीघा/.test(unitRaw)) unit = { hi: 'बीघा', mr: 'बीघा', en: 'bigha' };
  else if (/guntha|गुंठा/.test(unitRaw)) unit = { hi: 'गुंठा', mr: 'गुंठा', en: 'guntha' };
  return {
    value: `${num} ${unit.en}`,
    hi: `${num} ${unit.hi}`,
    mr: `${num} ${unit.mr}`
  };
}

function extractLossDate(text, lang = 'hi', now = new Date()) {
  const normalized = normalizeDigits(text);
  if (/\b(?:yesterday|kal|kaal)\b|कल(?:\s|$|की|के|को)|काल(?:च्या|पासून|\s|$)/iu.test(normalized)) {
    const iso = formatDateISO(-1, now);
    return {
      iso,
      hi: `कल (${formatDateDisplay(iso, 'hi')})`,
      mr: `काल (${formatDateDisplay(iso, 'mr')})`,
      en: `Yesterday (${iso})`
    };
  }
  if (/\b(?:today|aaj)\b|आज(?:\s|$|की|के|को|पासून)/iu.test(normalized)) {
    const iso = formatDateISO(0, now);
    return {
      iso,
      hi: `आज (${formatDateDisplay(iso, 'hi')})`,
      mr: `आज (${formatDateDisplay(iso, 'mr')})`,
      en: `Today (${iso})`
    };
  }
  if (/\b(?:day before yesterday|parso)\b|परसों|परवा/iu.test(normalized)) {
    const iso = formatDateISO(-2, now);
    return {
      iso,
      hi: `परसों (${formatDateDisplay(iso, 'hi')})`,
      mr: `परवा (${formatDateDisplay(iso, 'mr')})`,
      en: `${iso}`
    };
  }
  const ago = normalized.match(/(\d+|दो|तीन|चार|पाँच|पांच|दोन)\s*(?:days?\s*ago|दिन\s*पहले|दिवसांपूर्वी|din\s*pehle)/iu);
  if (ago) {
    const n = Number(NUMBER_WORDS[ago[1].toLowerCase()] || ago[1]);
    if (Number.isFinite(n) && n >= 0 && n <= 60) {
      const iso = formatDateISO(-n, now);
      return {
        iso,
        hi: `${n} दिन पहले (${formatDateDisplay(iso, 'hi')})`,
        mr: `${n} दिवसांपूर्वी (${formatDateDisplay(iso, 'mr')})`,
        en: `${iso}`
      };
    }
  }
  const explicit = normalized.match(/\b(\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*)\b/iu);
  if (explicit) {
    const label = explicit[1];
    return { iso: label, hi: label, mr: label, en: label };
  }
  return null;
}

function extractVillage(text, currentStage = '') {
  const known = KNOWN_VILLAGES.find(v => v.re.test(text));
  if (known) return known;
  // Pattern: "गाँव X", "गाव X", "village X", "X गाँव में", "X गावात"
  const afterLabel = text.match(/(?:गा[ँं]व|गाव|village|gram)\s+(?:का\s+नाम\s+|चे\s+नाव\s+|is\s+|to\s+)?([\p{L}\p{M}]{2,35})/iu);
  if (afterLabel && !/^(?:कर|करा|है|आहे|नाम|नाव|का|चा)$/iu.test(afterLabel[1])) {
    const name = afterLabel[1].trim();
    return { canonical: name, hi: name, mr: name };
  }
  const beforeLabel = text.match(/([\p{L}\p{M}]{2,35})\s+(?:गा[ँं]व|गावा?त|village)/iu);
  if (beforeLabel && !/^(?:मेरे|माझ्या|हमारे|आमच्या|किस|कोणत्या|your|my|the)$/iu.test(beforeLabel[1])) {
    const name = beforeLabel[1].trim();
    return { canonical: name, hi: name, mr: name };
  }
  // When directly answering the village prompt, accept a short 1-3 word place name.
  if (currentStage === 'village') {
    const cleaned = text.replace(/^(?:मेरा\s+गा[ँं]व|माझे\s+गाव|my\s+village\s+is)\s+/iu, '')
      .replace(/\s+(?:है|आहे|कर\s*दो|करा)$/iu, '').trim();
    if (/^[\p{L}\p{M}][\p{L}\p{M}\s-]{1,40}$/u.test(cleaned) && cleaned.split(/\s+/).length <= 3) {
      return { canonical: cleaned, hi: cleaned, mr: cleaned };
    }
  }
  return null;
}

export function extractLossSlots(text, lang = 'hi', currentField = '', now = new Date()) {
  const raw = String(text ?? '').trim();
  const slots = {};
  if (!raw) return slots;

  const crop = CROPS.find(c => c.re.test(raw));
  if (crop) slots.crop = { value: crop.id, hi: crop.hi, mr: crop.mr };

  const cause = CAUSES.find(c => c.re.test(raw));
  if (cause) slots.cause = { value: cause.id, hi: cause.hi, mr: cause.mr };

  const village = extractVillage(raw, currentField);
  if (village) slots.village = { value: village.canonical, hi: village.hi, mr: village.mr };

  const area = extractArea(raw, lang);
  if (area) slots.area = area;
  else if (currentField === 'area') {
    const numOnly = normalizeDigits(raw).match(/^(\d+(?:\.\d+)?|एक|दो|तीन|चार|पाँच|पांच|दोन|ek|do|don|teen)\s*(?:कर\s*दो|करा|है|आहे)?$/iu);
    if (numOnly) {
      const n = NUMBER_WORDS[numOnly[1].toLowerCase()] || numOnly[1];
      slots.area = { value: `${n} acre`, hi: `${n} एकड़`, mr: `${n} एकर` };
    }
  }

  const lossDate = extractLossDate(raw, lang, now);
  if (lossDate) slots.lossDate = { value: lossDate.iso, hi: lossDate.hi, mr: lossDate.mr };

  return slots;
}

function fieldValueLabel(fields, key, lang) {
  const entry = fields[key];
  if (!entry) return '';
  if (key === 'photo') {
    if (entry.value === 'attached') return lang === 'mr' ? 'जोडलेला आहे' : 'संलग्न है';
    if (entry.value === 'skipped') return lang === 'mr' ? 'जोडलेला नाही' : 'संलग्न नहीं';
  }
  return entry[lang] || entry.value || '';
}

export function buildLossSummary(fields, lang = 'hi') {
  lang = lang === 'mr' ? 'mr' : 'hi';
  const parts = LOSS_FORM_SCHEMA.fields
    .filter(f => fields[f.key] && !(f.key === 'photo' && fields.photo.value === 'skipped'))
    .map(f => `${f.label[lang]}: ${fieldValueLabel(fields, f.key, lang)}`);
  return parts.join('। ') + '।';
}

export function nextMissingField(fields) {
  return LOSS_FORM_SCHEMA.fields.find(f => f.required && !fields[f.key]) ||
    (!fields.photo ? LOSS_FORM_SCHEMA.fields.find(f => f.key === 'photo') : null);
}

export function createLossSession(lang = 'hi') {
  lang = lang === 'mr' ? 'mr' : 'hi';
  const copy = LOSS_COPY[lang];
  return {
    formId: LOSS_FORM_SCHEMA.id,
    lang,
    stage: 'collecting',
    askingField: 'opening',
    fields: {},
    retries: 0,
    lastUpdatedFields: [],
    prompt: copy.opening,
    hint: copy.openingHint,
    summary: '',
    readyToSubmit: false
  };
}

function wantsCorrectionField(text) {
  if (/गा[ँं]व|गाव|village/iu.test(text)) return 'village';
  if (/फसल|पीक|crop/iu.test(text)) return 'crop';
  if (/कारण|वजह|cause|reason/iu.test(text)) return 'cause';
  if (/एक[डड़]|एकर|रकबा|क्षेत्र|area|acre|hect/iu.test(text)) return 'area';
  if (/तारीख|कब|date|when/iu.test(text)) return 'lossDate';
  return '';
}

export function advanceLossSession(previous, input, { lang, photoData = '', now = new Date() } = {}) {
  const activeLang = (lang || previous.lang) === 'mr' ? 'mr' : 'hi';
  const copy = LOSS_COPY[activeLang];
  const s = {
    ...previous,
    lang: activeLang,
    fields: { ...previous.fields },
    lastUpdatedFields: []
  };

  if (s.stage === 'done') return s;

  const text = String(input ?? '').trim();

  // Handle photo attachment directly on any active step
  if (photoData) {
    s.fields.photo = { value: 'attached', dataUrl: photoData };
    s.lastUpdatedFields.push('photo');
  }

  if (s.stage === 'confirm') {
    if (AFFIRMATIVE_RE.test(text) && !Object.keys(extractLossSlots(text, activeLang, '', now)).length) {
      const summary = buildLossSummary(s.fields, activeLang);
      return {
        ...s,
        stage: 'done',
        askingField: '',
        retries: 0,
        summary,
        readyToSubmit: true,
        prompt: copy.saved,
        hint: ''
      };
    }
    const targetField = wantsCorrectionField(text);
    const extracted = extractLossSlots(text, activeLang, targetField, now);
    const keys = Object.keys(extracted);
    if (keys.length) {
      Object.assign(s.fields, extracted);
      s.lastUpdatedFields = [...new Set([...s.lastUpdatedFields, ...keys])];
      const summary = buildLossSummary(s.fields, activeLang);
      return {
        ...s,
        stage: 'confirm',
        askingField: 'confirm',
        retries: 0,
        summary,
        prompt: copy.correctionAck + copy.summaryPrefix + summary + ' ' + copy.confirmAsk,
        hint: ''
      };
    }
    if (targetField) {
      const def = LOSS_FORM_SCHEMA.fields.find(f => f.key === targetField);
      return {
        ...s,
        stage: 'collecting',
        askingField: targetField,
        retries: 0,
        prompt: def.prompt[activeLang],
        hint: ''
      };
    }
    if (NEGATIVE_RE.test(text)) {
      const askWhich = activeLang === 'mr'
        ? 'कोणती माहिती बदलायची आहे? जसे गाव, क्षेत्र, पीक किंवा तारीख सांगा.'
        : 'कौन सी जानकारी बदलनी है? जैसे गाँव, रकबा, फसल या तारीख बताइए।';
      return { ...s, retries: 0, prompt: askWhich, hint: '' };
    }
    return {
      ...s,
      retries: s.retries + 1,
      prompt: copy.retry + ' ' + copy.confirmAsk
    };
  }

  // Collecting stage
  let handledPhotoIntent = false;
  if (s.askingField === 'photo' && !photoData) {
    if (NEGATIVE_RE.test(text) || /आगे|पुढे|next|skip|without/iu.test(text)) {
      s.fields.photo = { value: 'skipped' };
      s.lastUpdatedFields.push('photo');
      handledPhotoIntent = true;
    } else if (AFFIRMATIVE_RE.test(text) || /फोटो\s*(?:है|आहे|जोड़)/iu.test(text)) {
      return {
        ...s,
        retries: 0,
        prompt: activeLang === 'mr'
          ? 'कृपया खालील "शेताचा फोटो जोडा" बटण दाबून फोटो निवडा, किंवा पुढे जाण्यासाठी "नाही" म्हणा.'
          : 'कृपया नीचे "खेत की फोटो जोड़ें" दबाकर फोटो चुनें, या आगे बढ़ने के लिए "नहीं" बोलें।',
        hint: ''
      };
    }
  }
  if (!handledPhotoIntent) {
    if (text) {
      const extracted = extractLossSlots(text, activeLang, s.askingField, now);
      const keys = Object.keys(extracted);
      if (keys.length) {
        Object.assign(s.fields, extracted);
        s.lastUpdatedFields = [...new Set([...s.lastUpdatedFields, ...keys])];
      } else if (!photoData) {
        return {
          ...s,
          retries: s.retries + 1,
          prompt: copy.retry + ' ' + (LOSS_FORM_SCHEMA.fields.find(f => f.key === s.askingField)?.prompt[activeLang] || copy.opening)
        };
      }
    } else if (!photoData) {
      return {
        ...s,
        retries: s.retries + 1,
        prompt: copy.retry
      };
    }
  }

  const missing = nextMissingField(s.fields);
  if (!missing) {
    const summary = buildLossSummary(s.fields, activeLang);
    return {
      ...s,
      stage: 'confirm',
      askingField: 'confirm',
      retries: 0,
      summary,
      prompt: copy.summaryPrefix + summary + ' ' + copy.confirmAsk,
      hint: ''
    };
  }

  return {
    ...s,
    stage: 'collecting',
    askingField: missing.key,
    retries: 0,
    prompt: missing.prompt[activeLang],
    hint: ''
  };
}

export function buildLossReceipts(fields, referenceId, lang = 'hi') {
  lang = lang === 'mr' ? 'mr' : 'hi';
  const copy = LOSS_COPY[lang];
  const summary = buildLossSummary(fields, lang);
  const smsCopy = `${copy.smsHeader} (${referenceId}): ${summary} ` +
    (lang === 'mr'
      ? 'हा अहवाल अधिकाऱ्यांच्या तपासणीसाठी नोंदवला आहे.'
      : 'यह रिपोर्ट अधिकारी की समीक्षा के लिए दर्ज की गई है।');
  const whatsappCopy = `${copy.whatsappHeader}\nID: ${referenceId}\n${summary}\n` +
    (lang === 'mr'
      ? 'स्थिती: तपासणीसाठी तयार (अधिकृत पोर्टलवर थेट नोंदणी नाही).'
      : 'स्थिति: समीक्षा के लिए तैयार (सरकारी पोर्टल पर लाइव सबमिशन नहीं)।');
  return { summary, smsCopy, whatsappCopy };
}

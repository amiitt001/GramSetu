import { LOSS_FORM_SCHEMA } from './loss-form.js';
import { get, put } from './field-storage.js';
import { cropPhoto } from './photo.js';
import { api, makeId } from './store.js';
import { $, esc, icon, message, waveform } from './ui.js';
import { getVoiceStatus, listen, speak, stopVoice } from './voice.js';

const VOICE_CONTROLS_BY_LANG = {
  hi: [
    { label: 'दोबारा बोलो', text: 'दोबारा बोलो' },
    { label: 'धीरे बोलो', text: 'धीरे बोलो' },
    { label: 'पीछे जाओ', text: 'पीछे जाओ' },
    { label: 'रुको', text: 'रुको' },
    { label: 'भाषा बदलो', text: 'भाषा बदलो' },
    { label: 'मदद', text: 'मदद' },
  ],
  pa: [
    { label: 'ਦੁਬਾਰਾ ਬੋਲੋ', text: 'ਦੁਬਾਰਾ ਬੋਲੋ' },
    { label: 'ਹੌਲੀ ਬੋਲੋ', text: 'ਹੌਲੀ ਬੋਲੋ' },
    { label: 'ਪਿੱਛੇ ਜਾਓ', text: 'ਪਿੱਛੇ ਜਾਓ' },
    { label: 'ਰੁਕੋ', text: 'ਰੁਕੋ' },
    { label: 'ਭਾਸ਼ਾ ਬਦਲੋ', text: 'ਭਾਸ਼ਾ ਬਦਲੋ' },
    { label: 'ਮਦਦ', text: 'ਮਦਦ' },
  ],
  or: [
    { label: 'ପୁଣି କୁହନ୍ତୁ', text: 'ପୁଣି କୁହନ୍ତୁ' },
    { label: 'ଧୀରେ କୁହନ୍ତୁ', text: 'ଧୀରେ କୁହନ୍ତୁ' },
    { label: 'ପଛକୁ ଯାଆନ୍ତୁ', text: 'ପଛକୁ ଯାଆନ୍ତୁ' },
    { label: 'ରହନ୍ତୁ', text: 'ରହ' },
    { label: 'ଭାଷା ବଦଳାନ୍ତୁ', text: 'ଭାଷା ବଦଳାନ୍ତୁ' },
    { label: 'ସାହାଯ୍ୟ', text: 'ସାହାଯ୍ୟ' },
  ],
  bn: [
    { label: 'আবার বলুন', text: 'আবার বলুন' },
    { label: 'ধীরে বলুন', text: 'ধীরে বলুন' },
    { label: 'পিছনে যান', text: 'পিছনে যান' },
    { label: 'থামুন', text: 'থামো' },
    { label: 'ভাষা বদলান', text: 'ভাষা বদলান' },
    { label: 'সাহায্য', text: 'সাহায্য' },
  ],
  mr: [
    { label: 'पुन्हा सांगा', text: 'पुन्हा सांगा' },
    { label: 'हळू बोला', text: 'हळू बोला' },
    { label: 'मागे जा', text: 'मागे जा' },
    { label: 'थांबा', text: 'थांबा' },
    { label: 'भाषा बदला', text: 'भाषा बदला' },
    { label: 'मदत', text: 'मदत' },
  ],
};

const SPOKEN_ERRORS = {
  hi: {
    micDenied: 'माइक की अनुमति नहीं मिली। कृपया ब्राउज़र में माइक चालू करें।',
    micUnavailable: 'इस डिवाइस पर माइक उपलब्ध नहीं है। आप नीचे दिए गए विकल्प चुन सकते हैं।',
    networkError: 'नेटवर्क से संपर्क नहीं हो पा रहा है। कृपया इंटरनेट जाँचकर फिर से बोलें।',
    serverTimeout: 'जवाब आने में समय लग रहा है। कृपया एक बार फिर से बोलें।',
    photoError: 'फोटो नहीं जुड़ पाई। कृपया दोबारा कोशिश करें या फोटो नहीं बोलकर आगे बढ़ें।',
  },
  pa: {
    micDenied: 'ਮਾਈਕ ਦੀ ਇਜਾਜ਼ਤ ਨਹੀਂ ਮਿਲੀ। ਕਿਰਪਾ ਕਰਕੇ ਬ੍ਰਾਊਜ਼ਰ ਵਿੱਚ ਮਾਈਕ ਚਾਲੂ ਕਰੋ।',
    micUnavailable: 'ਇਸ ਡਿਵਾਈਸ ਤੇ ਮਾਈਕ ਉਪਲਬਧ ਨਹੀਂ ਹੈ। ਤੁਸੀਂ ਹੇਠਾਂ ਦਿੱਤੇ ਵਿਕਲਪ ਚੁਣ ਸਕਦੇ ਹੋ।',
    networkError: 'ਨੈੱਟਵਰਕ ਨਾਲ ਸੰਪਰਕ ਨਹੀਂ ਹੋ ਰਿਹਾ। ਕਿਰਪਾ ਕਰਕੇ ਇੰਟਰਨੈੱਟ ਜਾਂਚ ਕੇ ਦੁਬਾਰਾ ਬੋਲੋ।',
    serverTimeout: 'ਜਵਾਬ ਆਉਣ ਵਿੱਚ ਦੇਰ ਹੋ ਰਹੀ ਹੈ। ਕਿਰਪਾ ਕਰਕੇ ਦੁਬਾਰਾ ਬੋਲੋ।',
    photoError: 'ਫੋਟੋ ਨਹੀਂ ਜੁੜ ਸਕੀ। ਕਿਰਪਾ ਕਰਕੇ ਦੁਬਾਰਾ ਕੋਸ਼ਿਸ਼ ਕਰੋ ਜਾਂ ਨਹੀਂ ਬੋਲ ਕੇ ਅੱਗੇ ਵਧੋ।',
  },
  or: {
    micDenied: 'ମାଇକ୍ ଅନୁମତି ମିଳିଲା ନାହିଁ। ଦୟାକରି ବ୍ରାଉଜରରେ ମାଇକ୍ ଚାଲୁ କରନ୍ତୁ।',
    micUnavailable: 'ଏହି ଡିଭାଇସରେ ମାଇକ୍ ଉପଲବ୍ଧ ନାହିଁ।',
    networkError: 'ନେଟୱାର୍କ ସଂଯୋଗ ହୋଇପାରୁନାହିଁ। ଦୟାକରି ପୁଣି ଚେଷ୍ଟା କରନ୍ତୁ।',
    serverTimeout: 'ଉତ୍ତର ଆସିବାରେ ବିଳମ୍ବ ହେଉଛି। ଦୟାକରି ପୁଣି କୁହନ୍ତୁ।',
    photoError: 'ଫଟୋ ଯୋଡ଼ି ହେଲା ନାହିଁ। ଦୟାକରି ପୁଣି ଚେଷ୍ଟା କରନ୍ତୁ କିମ୍ବା ନାହିଁ କୁହନ୍ତୁ।',
  },
  bn: {
    micDenied: 'মাইকের অনুমতি পাওয়া যায়নি। দয়া করে ব্রাউজারে মাইক চালু করুন।',
    micUnavailable: 'এই ডিভাইসে মাইক পাওয়া যাচ্ছে না।',
    networkError: 'নেটওয়ার্ক সংযোগ হচ্ছে না। অনুগ্রহ করে ইন্টারনেট দেখে আবার বলুন।',
    serverTimeout: 'উত্তর আসতে দেরি হচ্ছে। অনুগ্রহ করে আবার বলুন।',
    photoError: 'ছবি যোগ করা যায়নি। অনুগ্রহ করে আবার চেষ্টা করুন বা না বলুন।',
  },
  mr: {
    micDenied: 'माइकची परवानगी मिळाली नाही. कृपया ब्राउझरमध्ये माइक सुरू करा.',
    micUnavailable: 'या डिव्हाइसवर माइक उपलब्ध नाही.',
    networkError: 'नेटवर्कशी संपर्क होत नाही. कृपया इंटरनेट तपासून पुन्हा बोला.',
    serverTimeout: 'उत्तर येण्यास वेळ लागत आहे. कृपया पुन्हा बोला.',
    photoError: 'फोटो जोडला गेला नाही. कृपया पुन्हा प्रयत्न करा किंवा नाही म्हणा.',
  },
};

const UI_COPY = {
  hi: {
    listening: 'सुन रहा हूँ…', processing: 'समझ रहा हूँ…', speaking: 'ग्रामसेतु बोल रहा है…',
    ended: 'बात पूरी हुई', ready: 'बोलने के लिए तैयार', tapStart: 'शुरू करने के लिए दबाएँ',
    micUnlock: 'बोलकर बात शुरू करने के लिए माइक दबाएँ', micListening: 'सुन रहा हूँ… बोलिए',
    micProcessing: 'आवाज़ समझ रहा हूँ…', micEnded: 'नई बात शुरू करने के लिए माइक दबाएँ', micReady: 'माइक दबाएँ या बोलें',
    unlockBtn: 'बोलकर शुरू करें', replay: 'दोबारा सुनें', silence: 'चुप्पी जांचें', newChat: 'नई बात',
    addPhoto: 'खेत की फोटो भेजें', fallbackSummary: 'माइक नहीं चल रहा? बोलने का अभ्यास लिखें',
    textPlaceholder: 'किसान ने क्या बोला…', textSend: 'बोलें', autoListen: 'ऑटो सुनें', speakToggle: 'आवाज़',
    sampleTitle: 'यह बोलकर आज़माएँ (या चुनने के लिए दबाएँ)', ctrlTitle: 'आवाज़ नियंत्रण आदेश',
    listeningField: 'सुन रहा हूँ…', pendingField: 'बाकी', photoAttached: 'फोटो संलग्न', noPhoto: 'फोटो नहीं',
    receiptTitle: 'फसल नुकसान पावती', openDash: 'जिला डैशबोर्ड खोलें',
    requiredFilled: 'ज़रूरी जानकारी आवाज़ से भरी गई', capNote: 'सभी खुराक केवल स्वीकृत ज्ञान आधार से दी जाती हैं',
  },
  pa: {
    listening: 'ਸੁਣ ਰਿਹਾ ਹਾਂ…', processing: 'ਸਮਝ ਰਿਹਾ ਹਾਂ…', speaking: 'ਗ੍ਰਾਮਸੇਤੂ ਬੋਲ ਰਿਹਾ ਹੈ…',
    ended: 'ਗੱਲ ਪੂਰੀ ਹੋਈ', ready: 'ਬੋਲਣ ਲਈ ਤਿਆਰ', tapStart: 'ਸ਼ੁਰੂ ਕਰਨ ਲਈ ਦਬਾਓ',
    micUnlock: 'ਬੋਲ ਕੇ ਸ਼ੁਰੂ ਕਰਨ ਲਈ ਮਾਈਕ ਦਬਾਓ', micListening: 'ਸੁਣ ਰਿਹਾ ਹਾਂ… ਬੋਲੋ',
    micProcessing: 'ਆਵਾਜ਼ ਸਮਝ ਰਿਹਾ ਹਾਂ…', micEnded: 'ਨਵੀਂ ਗੱਲ ਸ਼ੁਰੂ ਕਰਨ ਲਈ ਮਾਈਕ ਦਬਾਓ', micReady: 'ਮਾਈਕ ਦਬਾਓ ਜਾਂ ਬੋਲੋ',
    unlockBtn: 'ਬੋਲ ਕੇ ਸ਼ੁਰੂ ਕਰੋ', replay: 'ਦੁਬਾਰਾ ਸੁਣੋ', silence: 'ਚੁੱਪ ਜਾਂਚੋ', newChat: 'ਨਵੀਂ ਗੱਲ',
    addPhoto: 'ਖੇਤ ਦੀ ਫੋਟੋ ਭੇਜੋ', fallbackSummary: 'ਮਾਈਕ ਉਪਲਬਧ ਨਹੀਂ? ਲਿਖ ਕੇ ਭੇਜੋ',
    textPlaceholder: 'ਕਿਸਾਨ ਨੇ ਕੀ ਬੋਲਿਆ…', textSend: 'ਬੋਲੋ', autoListen: 'ਆਟੋ ਸੁਣੋ', speakToggle: 'ਆਵਾਜ਼',
    sampleTitle: 'ਇਹ ਬੋਲ ਕੇ ਦੇਖੋ (ਜਾਂ ਦਬਾਓ)', ctrlTitle: 'ਆਵਾਜ਼ ਕੰਟਰੋਲ ਕਮਾਂਡਾਂ',
    listeningField: 'ਸੁਣ ਰਿਹਾ ਹਾਂ…', pendingField: 'ਬਾਕੀ', photoAttached: 'ਫੋਟੋ ਨੱਥੀ', noPhoto: 'ਫੋਟੋ ਨਹੀਂ',
    receiptTitle: 'ਫ਼ਸਲ ਨੁਕਸਾਨ ਰਸੀਦ', openDash: 'ਜ਼ਿਲ੍ਹਾ ਡੈਸ਼ਬੋਰਡ ਖੋਲ੍ਹੋ',
    requiredFilled: 'ਜ਼ਰੂਰੀ ਜਾਣਕਾਰੀ ਆਵਾਜ਼ ਨਾਲ ਭਰੀ ਗਈ', capNote: 'ਸਾਰੀਆਂ ਖੁਰਾਕਾਂ ਮਨਜ਼ੂਰਸ਼ੁਦਾ ਗਿਆਨ ਆਧਾਰ ਤੋਂ ਹਨ',
  },
  or: {
    listening: 'ଶୁଣୁଛି…', processing: 'ବୁଝୁଛି…', speaking: 'ଗ୍ରାମସେତୁ କହୁଛି…',
    ended: 'କଥା ଶେଷ ହେଲା', ready: 'କହିବା ପାଇଁ ପ୍ରସ୍ତୁତ', tapStart: 'ଆରମ୍ଭ କରିବାକୁ ଦବାନ୍ତୁ',
    micUnlock: 'କହିବା ଆରମ୍ଭ କରିବାକୁ ମାଇକ୍ ଦବାନ୍ତୁ', micListening: 'ଶୁଣୁଛି… କୁହନ୍ତୁ',
    micProcessing: 'କଥା ବୁଝୁଛି…', micEnded: 'ନୂଆ କଥା ଆରମ୍ଭ କରିବାକୁ ମାଇକ୍ ଦବାନ୍ତୁ', micReady: 'ମାଇକ୍ ଦବାନ୍ତୁ କିମ୍ବା କୁହନ୍ତୁ',
    unlockBtn: 'କହି ଆରମ୍ଭ କରନ୍ତୁ', replay: 'ପୁଣି ଶୁଣନ୍ତୁ', silence: 'ନିରବତା ପରୀକ୍ଷା', newChat: 'ନୂଆ କଥା',
    addPhoto: 'କ୍ଷେତର ଫଟୋ ପଠାନ୍ତୁ', fallbackSummary: 'ମਾਈକ୍ ନାହିଁ? ଲେଖି ପଠାନ୍ତୁ',
    textPlaceholder: 'ଚାଷୀ କଣ କହିଲେ…', textSend: 'କୁହନ୍ତୁ', autoListen: 'ସ୍ୱୟଂ ଶୁଣନ୍ତୁ', speakToggle: 'ସ୍ୱର',
    sampleTitle: 'ଏହା କହି ଚେଷ୍ଟା କରନ୍ତୁ (କିମ୍ବା ଦବାନ୍ତୁ)', ctrlTitle: 'ଭଏସ୍ ନିୟନ୍ତ୍ରଣ ଆଦେଶ',
    listeningField: 'ଶୁଣୁଛି…', pendingField: 'ବାକି', photoAttached: 'ଫଟୋ ସଂଲଗ୍ନ', noPhoto: 'ଫଟୋ ନାହିଁ',
    receiptTitle: 'ଫସଲ କ୍ଷତି ରସିଦ', openDash: 'ଜିଲ୍ଲା ଡ୍ୟାଶବୋର୍ଡ ଖୋଲନ୍ତୁ',
    requiredFilled: 'ଆବଶ୍ୟକ ତଥ୍ୟ ସ୍ୱରରେ ପୂରଣ ହୋଇଛି', capNote: 'ସମସ୍ତ ପରାମର୍ଶ ଅନୁମୋଦିତ ତଥ୍ୟରୁ ଦିଆଯାଏ',
  },
  bn: {
    listening: 'শুনছি…', processing: 'বুঝছি…', speaking: 'গ্রামসেতু বলছে…',
    ended: 'কথা শেষ হয়েছে', ready: 'বলার জন্য প্রস্তুত', tapStart: 'শুরু করতে চাপুন',
    micUnlock: 'কথা শুরু করতে মাইক চাপুন', micListening: 'শুনছি… বলুন',
    micProcessing: 'কথা বুঝছি…', micEnded: 'নতুন কথা শুরু করতে মাইক চাপুন', micReady: 'মাইক চাপুন বা বলুন',
    unlockBtn: 'বলে শুরু করুন', replay: 'আবার শুনুন', silence: 'নীরবতা পরীক্ষা', newChat: 'নতুন কথা',
    addPhoto: 'জমির ছবি পাঠান', fallbackSummary: 'মাইক নেই? লিখে পাঠান',
    textPlaceholder: 'কৃষক যা বলেছেন…', textSend: 'বলুন', autoListen: 'স্বয়ংক্রিয় শোনা', speakToggle: 'কণ্ঠ',
    sampleTitle: 'এগুলো বলে দেখুন (বা চাপুন)', ctrlTitle: 'ভয়েস নিয়ন্ত্রণ কমান্ড',
    listeningField: 'শুনছি…', pendingField: 'বাকি', photoAttached: 'ছবি যুক্ত', noPhoto: 'ছবি নেই',
    receiptTitle: 'ফসলের ক্ষতির রসিদ', openDash: 'জেলা ড্যাশবোর্ড খুলুন',
    requiredFilled: 'প্রয়োজনীয় তথ্য কণ্ঠে পূরণ হয়েছে', capNote: 'সব পরামর্শ অনুমোদিত তথ্যভাণ্ডার থেকে দেওয়া হয়',
  },
  mr: {
    listening: 'ऐकतो आहे…', processing: 'समजून घेत आहे…', speaking: 'ग्रामसेतू बोलत आहे…',
    ended: 'बोलणे पूर्ण झाले', ready: 'बोलण्यासाठी तयार', tapStart: 'सुरू करण्यासाठी दाबा',
    micUnlock: 'बोलून सुरू करण्यासाठी माइक दाबा', micListening: 'ऐकतो आहे… बोला',
    micProcessing: 'आवाज समजतो आहे…', micEnded: 'नवीन संवाद सुरू करण्यासाठी माइक दाबा', micReady: 'माइक दाबा किंवा बोला',
    unlockBtn: 'बोलून सुरू करा', replay: 'पुन्हा ऐका', silence: 'शांतता तपासा', newChat: 'नवीन संवाद',
    addPhoto: 'शेताचा फोटो पाठवा', fallbackSummary: 'माइक नाही? टाइप करून पाठवा',
    textPlaceholder: 'शेतकऱ्याने काय सांगितले…', textSend: 'बोला', autoListen: 'आपोआप ऐका', speakToggle: 'आवाज',
    sampleTitle: 'हे बोलून पहा (किंवा निवडा)', ctrlTitle: 'आवाज नियंत्रण आदेश',
    listeningField: 'ऐकतो आहे…', pendingField: 'बाकी', photoAttached: 'फोटो जोडलेला', noPhoto: 'फोटो नाही',
    receiptTitle: 'पीक नुकसान पावती', openDash: 'जिल्हा डॅशबोर्ड उघडा',
    requiredFilled: 'आवश्यक माहिती आवाजातून भरली', capNote: 'सर्व मात्रा मान्यताप्राप्त ज्ञान आधारातून दिल्या जातात',
  },
};

const getUiCopy = () => UI_COPY[session?.lang || 'hi'] || UI_COPY.hi;
const getSpokenErrors = () => SPOKEN_ERRORS[session?.lang || 'hi'] || SPOKEN_ERRORS.hi;

let session = null;
let reportId = makeId();
let log = [];
let autoSpeak = true;
let handsFree = true;
let unlocked = false;
let voiceState = 'idle';
let voiceProvider = 'Browser voice';
let stopCapture = null;
let epoch = 0;
let busy = false;
let submittedReport = null;
let photoBusy = false;
let transcriptOpen = false;
let draftInput = '';
let socket = null;
let socketWaiter = null;

let mount = null;
let assistantApi = 'assistant';
let mobile = false;
let starting = null;
const shown = () => Boolean(mount?.isConnected && mount.querySelector('#claim-panel'));

function closeSocket() {
  if (socketWaiter) {
    socketWaiter.reject(new Error('closed'));
    socketWaiter = null;
  }
  if (socket) {
    try { socket.close(); } catch {}
    socket = null;
  }
}

function ensureSocket() {
  if (socket && socket.readyState === WebSocket.OPEN) return Promise.resolve(socket);
  if (typeof WebSocket === 'undefined' || !navigator.onLine) return Promise.reject(new Error('offline'));
  return new Promise((resolve, reject) => {
    const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const ws = new WebSocket(`${proto}//${location.host}/api/ws/voice`);
    const timer = setTimeout(() => { try { ws.close(); } catch {} reject(new Error('ws-timeout')); }, 2500);
    ws.onopen = () => {
      clearTimeout(timer);
      socket = ws;
      ws.onmessage = ev => {
        try {
          const payload = JSON.parse(ev.data);
          if (socketWaiter) {
            const w = socketWaiter;
            socketWaiter = null;
            if (payload.type === 'error') w.reject(new Error(payload.error));
            else w.resolve(payload);
          }
        } catch {}
      };
      ws.onclose = () => {
        if (socket === ws) socket = null;
        if (socketWaiter) {
          socketWaiter.reject(new Error('ws-closed'));
          socketWaiter = null;
        }
      };
      resolve(ws);
    };
    ws.onerror = () => {
      clearTimeout(timer);
      reject(new Error('ws-error'));
    };
  });
}

function stopAll() {
  epoch++;
  stopCapture = null;
  stopVoice();
  voiceState = 'idle';
}

export function leaveVoiceClaim() {
  mount = null;
  stopAll();
  closeSocket();
}

async function speakPrompt(text, rate = 0.95, { autoListenAfter = false } = {}) {
  if (!autoSpeak || !text || !shown()) return;
  const version = epoch;
  let spoke = false;
  let warnedNoVoice = false;
  await speak(text, session?.lang || 'hi', state => {
    if (version !== epoch || !shown()) return;
    if (state === 'speaking') spoke = true;
    if ((state === 'no-device-voice' || state === 'unavailable') && !warnedNoVoice) {
      warnedNoVoice = true;
      message(getSpokenErrors().micUnavailable.replace(/माइक|ਮਾਈਕ|ମାଇକ୍|মাইকের|माइकची/, 'आवाज़'));
    }
    voiceState = state === 'unavailable' || state === 'no-device-voice' ? 'idle' : state;
    paintVoiceBar();
  }, rate).catch(() => {});
  if (version === epoch && shown()) {
    voiceState = 'idle';
    paintVoiceBar();
    if (autoListenAfter && unlocked && handsFree && spoke && !session?.ended && session?.stage !== 'paused' && !busy) {
      void startListening();
    }
  }
}

function paintVoiceBar() {
  const box = $('#claim-voice-stage');
  if (!box || !session) return;
  const ui = getUiCopy();
  box.classList.toggle('is-listening', voiceState === 'listening');
  box.classList.toggle('is-speaking', voiceState === 'speaking');
  box.classList.toggle('is-processing', voiceState === 'processing');

  const statusEl = $('#claim-line-state');
  if (statusEl) {
    statusEl.textContent = ({
      listening: ui.listening,
      processing: ui.processing,
      speaking: ui.speaking,
    })[voiceState] || (session.ended ? ui.ended : unlocked ? ui.ready : ui.tapStart);
  }
  const micBtn = $('#claim-mic');
  if (micBtn) {
    micBtn.disabled = voiceState === 'processing' || busy;
    const micLabel = $('#claim-mic-label');
    if (micLabel) {
      micLabel.textContent = !unlocked
        ? ui.micUnlock
        : voiceState === 'listening'
          ? ui.micListening
          : voiceState === 'processing'
            ? ui.micProcessing
            : session.ended
              ? ui.micEnded
              : ui.micReady;
    }
  }
}

async function warmOfflineCache() {
  try {
    const cache = await api(assistantApi + '/offline-cache');
    await put('settings', { id: 'assistant-cache', cache, updatedAt: new Date().toISOString() });
  } catch {
    // Keep existing cached advisories if offline.
  }
}

function detectOfflineCrop(text) {
  const t = String(text || '').toLowerCase();
  if (/cotton|kapas|narm|कपास|कापूस|ਨਰਮ|କପା|তুলা/i.test(t)) return 'Cotton';
  if (/soy|सोया|ਸੋਇਆ|ସୋୟା|সয়া/i.test(t)) return 'Soybean';
  if (/rice|paddy|dhan|dhaan|jhona|धान|भात|ਝੋਨ|ଧାନ|ধান/i.test(t)) return 'Rice';
  return 'Wheat';
}

async function startConversation({ speakNow = false } = {}) {
  stopAll();
  const version = epoch;
  reportId = makeId();
  submittedReport = null;
  draftInput = '';
  try {
    const res = await api(assistantApi + '/start', 'POST', {});
    session = res.session;
    warmOfflineCache();
  } catch {
    const cached = await get('settings', 'assistant-cache').catch(() => null);
    const fallback = cached?.cache?.fallbackNote?.hi ||
      'अभी नेटवर्क नहीं है, इसलिए मैं पहले से सहेजी हुई सलाह सुना रहा हूँ। नेटवर्क आते ही ताज़ा सलाह साझा करूँगा।';
    session = {
      lang: 'hi',
      stage: 'menu',
      spokenText: `${fallback} बताइए मैं आपकी क्या मदद करूँ? एक, आज की सलाह।`,
      speechRate: 0.95,
      ended: false,
      options: [{ num: '1', label: 'एक, आज की सलाह', utterance: 'एक, आज की सलाह' }],
      toolCalls: [],
      formSession: null,
    };
  }
  log = [{ who: 'GramSetu', text: session.spokenText, lang: session.lang }];
  draw();
  if (version === epoch && (speakNow || unlocked)) {
    await speakPrompt(session.spokenText, session.speechRate || 0.95, { autoListenAfter: true });
  }
}

async function sendTurnRequest(payload) {
  const path = assistantApi;
  if (!mobile && navigator.onLine) {
    try {
      const ws = await ensureSocket();
      return await new Promise((resolve, reject) => {
        const timer = setTimeout(() => {
          if (socketWaiter) {
            socketWaiter = null;
            reject(new Error('timeout'));
          }
        }, 6500);
        socketWaiter = {
          resolve(v) { clearTimeout(timer); resolve(v); },
          reject(e) { clearTimeout(timer); reject(e); },
        };
        ws.send(JSON.stringify(payload));
      });
    } catch {
      // Fallback to HTTP REST when WebSocket isn't active or timed out.
    }
  }
  const ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
  const httpTimer = ctrl ? setTimeout(() => ctrl.abort(), 7000) : null;
  try {
    const response = await fetch('/api/' + path + '/turn', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      cache: 'no-store',
      signal: ctrl?.signal,
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw Object.assign(new Error(result.error || 'Server error'), { status: response.status });
    return result;
  } catch (err) {
    if (err?.name === 'AbortError') throw Object.assign(new Error('timeout'), { isTimeout: true });
    throw err;
  } finally {
    if (httpTimer) clearTimeout(httpTimer);
  }
}

async function handleTurn({ text = '', silence = false, photo = '' } = {}) {
  if (busy || !shown()) return;
  unlocked = true;
  if (session?.ended && !silence) {
    await startConversation({ speakNow: true });
    if (!text && !photo) return;
  }
  if (!session) await startConversation();

  stopAll();
  const version = epoch;
  busy = true;
  if (text.trim()) log.push({ who: 'Farmer', text: text.trim(), lang: session.lang });
  else if (photo) log.push({ who: 'Farmer', text: '[खेत की फोटो भेजी]', lang: session.lang });
  else if (silence) log.push({ who: 'System', text: '[Silence detected]', lang: session.lang });
  draw();

  try {
    const res = await sendTurnRequest({
      text,
      silence,
      photo,
      reportId,
      offline: !navigator.onLine,
    });
    session = res.session;
    if (res.submittedReport) {
      submittedReport = res.submittedReport;
      const savedId = reportId;
      reportId = makeId();
      await put('inbox', {
        id: savedId,
        crop: session.formSession?.fields?.crop?.value || 'Crop-loss report',
        lang: session.lang === 'mr' ? 'mr' : 'hi',
        advice: submittedReport.smsCopy,
        time: new Date().toISOString(),
      }).catch(() => {});
    }
  } catch (err) {
    const activeLang = session?.lang || 'hi';
    const copyErr = SPOKEN_ERRORS[activeLang] || SPOKEN_ERRORS.hi;
    if (!navigator.onLine) {
      const cached = await get('settings', 'assistant-cache').catch(() => null);
      const crop = detectOfflineCrop(text);
      const points = cached?.cache?.advisories?.[crop]?.[activeLang] ||
        cached?.cache?.advisories?.Wheat?.[activeLang] ||
        ['गेहूँ में जड़ के पास मिट्टी हाथ से जाँचिए।', 'हर हफ़्ते कुछ पौधों के पत्ते पलटकर जाँच कीजिए।'];
      const note = cached?.cache?.fallbackNote?.[activeLang] || cached?.cache?.fallbackNote?.hi || copyErr.networkError;
      const offlineMsg = `${note} ${points.slice(0, 2).join(' ')}`;
      session = {
        ...session,
        spokenText: offlineMsg,
        lastSpoken: offlineMsg,
        toolCalls: [{ tool: 'offline_cache', kbVerified: true }],
      };
    } else {
      const spokenErr = err?.isTimeout || /timeout/i.test(err?.message || '') ? copyErr.serverTimeout : copyErr.networkError;
      message(spokenErr);
      session = {
        ...session,
        spokenText: spokenErr,
        lastSpoken: spokenErr,
      };
    }
  } finally {
    busy = false;
  }

  log.push({ who: 'GramSetu', text: session.spokenText, lang: session.lang });
  draftInput = '';
  draw();
  if (version === epoch && session.stage !== 'paused') {
    await speakPrompt(session.spokenText, session.speechRate || 0.95, { autoListenAfter: !session.ended });
  }
}

async function startListening() {
  if (busy || stopCapture || !shown()) return;
  if (!session || session.ended) {
    await startConversation({ speakNow: true });
    return;
  }
  const version = epoch;
  const status = await getVoiceStatus().catch(() => ({ wispr: false, bhashini: false }));
  if (version !== epoch || !shown()) return;

  stopCapture = listen(session.lang || 'hi', {
    onState(state) {
      if (version !== epoch) return;
      voiceState = state;
      paintVoiceBar();
    },
    onResult(transcript) {
      if (version !== epoch) return;
      stopCapture = null;
      voiceState = 'idle';
      handleTurn({ text: transcript });
    },
    onError(err) {
      if (version !== epoch) return;
      stopCapture = null;
      voiceState = 'idle';
      paintVoiceBar();
      if (/no speech|no-speech|no sound|didn.t hear|could not hear/i.test(err)) {
        handleTurn({ silence: true });
      } else {
        const l = session?.lang || 'hi';
        const copyErr = SPOKEN_ERRORS[l] || SPOKEN_ERRORS.hi;
        const spokenErr = /denied|not-allowed/i.test(err) ? copyErr.micDenied : copyErr.micUnavailable;
        message(spokenErr);
        void speakPrompt(spokenErr, session?.speechRate || 0.95, { autoListenAfter: false });
      }
    },
  }, status.wispr && (!mobile || status.assistant) ? 'claim' : null);
}

async function toggleMic() {
  if (busy) return;
  const firstTap = !unlocked;
  unlocked = true;
  if (stopCapture) {
    stopCapture();
    stopCapture = null;
    return;
  }
  // Barge-in: tapping mic stops active TTS immediately.
  stopAll();
  if (firstTap && session && autoSpeak && !mobile) {
    draw();
    await speakPrompt(session.spokenText, session.speechRate || 0.95, { autoListenAfter: true });
    return;
  }
  await startListening();
}

function liveFormPanel() {
  const fs = session?.formSession;
  if (!fs && !submittedReport) return '';
  const langKey = session?.lang || 'hi';
  const fields = fs?.fields || {};
  const requiredFields = LOSS_FORM_SCHEMA.fields.filter(f => f.required);
  const filledRequired = requiredFields.filter(f => Boolean(fields[f.key])).length;

  const ui = getUiCopy();
  const rows = LOSS_FORM_SCHEMA.fields.map(field => {
    const val = fields[field.key];
    const display = field.key === 'photo' && val
      ? (val.value === 'attached' ? ui.photoAttached : ui.noPhoto)
      : (val?.[langKey] || val?.hi || val?.value || '');
    const isAsking = fs?.stage === 'collecting' && fs?.askingField === field.key;
    const isUpdated = (fs?.lastUpdatedFields || []).includes(field.key);
    return `<div class="claim-field ${val ? 'is-filled' : ''} ${isAsking ? 'is-asking' : ''} ${isUpdated ? 'is-updated' : ''}">
      <div class="claim-field-head">
        <span class="claim-field-label">${esc(field.label[langKey] || field.label.hi)}</span>
        <span class="claim-field-state">${val ? icon('check', 14) : isAsking ? icon('mic', 14) : ''}</span>
      </div>
      <div class="claim-field-value">
        ${display ? `<strong>${esc(display)}</strong>` : `<span class="claim-placeholder">${isAsking ? esc(ui.listeningField) : esc(ui.pendingField)}</span>`}
      </div>
      ${field.key === 'photo' && val?.dataUrl ? `<img class="field-photo" src="${esc(val.dataUrl)}" alt="${esc(ui.photoAttached)}">` : ''}
    </div>`;
  }).join('');

  const completion = submittedReport ? `
    <div class="claim-receipt">
      <h3>${esc(ui.receiptTitle)} · ${esc(submittedReport.referenceId)}</h3>
      <p>${esc(submittedReport.smsCopy)}</p>
      <div class="composer-actions">
        <a href="#officer" class="primary">${icon('desk', 15)} ${esc(ui.openDash)}</a>
      </div>
    </div>
  ` : '';

  return `
    <section class="card claim-form-card" aria-label="Live voice form">
      <div class="card-heading">
        <span class="heading-icon">${icon('note')}</span>
        <div>
          <h2>${esc(LOSS_FORM_SCHEMA.title[langKey] || LOSS_FORM_SCHEMA.title.hi)}</h2>
          <small>${filledRequired} / ${requiredFields.length} · ${esc(ui.requiredFilled)}</small>
        </div>
        <span class="subtle-chip">${submittedReport ? '✓' : esc(fs?.stage || '')}</span>
      </div>
      <div class="claim-progress"><div class="claim-progress-bar" style="width:${Math.round((filledRequired / requiredFields.length) * 100)}%"></div></div>
      <div class="claim-fields">${rows}</div>
      ${completion}
    </section>
  `;
}

function draw() {
  if (!mount?.isConnected || !session) return;
  const opts = (session.options || []).slice(0, 4);
  const tools = (session.toolCalls || []).map(t => t.tool).filter(Boolean);
  const inForm = session.stage === 'form_fill';
  const fs = session.formSession;

  const ui = getUiCopy();
  const controls = VOICE_CONTROLS_BY_LANG[session.lang] || VOICE_CONTROLS_BY_LANG.hi;

  const quickSpeakSamples = inForm
    ? (fs?.stage === 'consent'
        ? [
            { label: ui.speakToggle === 'આવાਜ਼' ? 'હા' : session.lang === 'pa' ? 'ਹਾਂ, ਭੇਜ ਦਿਓ' : session.lang === 'or' ? 'ହଁ, ପଠାନ୍ତୁ' : session.lang === 'bn' ? 'হ্যাঁ, পাঠান' : session.lang === 'mr' ? 'हो, पाठवा' : 'हाँ, भेज दीजिए', text: 'हाँ' },
            { label: session.lang === 'pa' ? 'ਨਹੀਂ' : session.lang === 'or' ? 'ନାହିଁ' : session.lang === 'bn' ? 'না' : session.lang === 'mr' ? 'नाही' : 'नहीं', text: 'नहीं' },
          ]
        : fs?.stage === 'consent_declined'
          ? [
              { label: session.lang === 'pa' ? 'ਰੱਦ ਕਰੋ' : session.lang === 'or' ? 'ବାତିଲ କରନ୍ତୁ' : session.lang === 'bn' ? 'বাতিল করুন' : session.lang === 'mr' ? 'रद्द करा' : 'रद्द करें', text: 'रद्द कर दो' },
            ]
        : fs?.stage === 'confirm'
        ? [
            { label: session.lang === 'pa' ? 'ਹਾਂ, ਸਭ ਸਹੀ ਹੈ' : session.lang === 'or' ? 'ହଁ, ସବୁ ଠିକ୍ ଅଛି' : session.lang === 'bn' ? 'হ্যাঁ, সব ঠিক আছে' : session.lang === 'mr' ? 'हो, बरोबर आहे' : 'हाँ, यह सही है', text: 'हाँ' },
          ]
        : fs?.askingField === 'photo'
          ? [{ label: ui.noPhoto, text: ui.noPhoto }]
          : [])
    : opts.map(o => ({ label: o.label, text: o.utterance }));

  mount.innerHTML = `
    <div id="claim-panel" class="workspace-grid claim-grid">
      <section class="card claim-stage" id="claim-voice-stage">
        <div class="card-heading">
          <span class="heading-icon">${icon('mic')}</span>
          <div>
            <h2 tabindex="-1">${mobile ? 'Voice Saathi' : 'ग्रामसेतु आवाज़ साथी · Voice Saathi'}</h2>
            <small>Language: ${esc(session.lang.toUpperCase())} · Rate: ${session.speechRate < 0.85 ? 'Slow' : 'Normal'}${tools.length ? ` · Tool: ${esc(tools.join(', '))}` : ''}</small>
          </div>
          <span class="audio-chip" id="claim-provider">${icon('audio', 14)}${esc(voiceProvider)}</span>
        </div>

        <div class="claim-toolbar">
          <div class="lang-pills" role="group" aria-label="Quick language switch">
            ${[['hi', 'हिंदी'], ['pa', 'ਪੰਜਾਬੀ'], ['or', 'ଓଡ଼ିଆ'], ['bn', 'বাংলা'], ['mr', 'मराठी']].map(([code, name]) =>
              `<button type="button" class="lang-pill" data-switch-lang="${code}" aria-pressed="${session.lang === code}">${name}</button>`
            ).join('')}
          </div>
          <div class="claim-toggles">
            <label class="noise claim-speak-toggle">
              <span>${esc(ui.autoListen)}</span>
              <input type="checkbox" id="claim-handsfree" ${handsFree ? 'checked' : ''}>
              <span class="switch"></span>
            </label>
            <label class="noise claim-speak-toggle">
              <span>${esc(ui.speakToggle)}</span>
              <input type="checkbox" id="claim-autospeak" ${autoSpeak ? 'checked' : ''}>
              <span class="switch"></span>
            </label>
          </div>
        </div>

        <div class="sim-screen connected claim-lcd">
          <div class="lcd-top">
            <span><i></i><span id="claim-line-state"></span></span>
            <span>${icon('signal', 14)}<b>${esc(session.stage)}</b></span>
          </div>
          ${waveform()}
          <div class="screen-text">
            <p id="claim-prompt-text" lang="${esc(session.lang)}">${esc(session.spokenText)}</p>
          </div>
        </div>

        <div class="claim-mic-wrap">
          ${!unlocked && !mobile ? `
            <button type="button" id="claim-unlock" class="primary claim-unlock-btn">
              ${icon('mic', 22)} ${esc(ui.unlockBtn)}
            </button>
          ` : ''}
          <button type="button" id="claim-mic" aria-labelledby="claim-mic-label" class="claim-mic-btn" ${busy ? 'disabled' : ''}>
            <span class="claim-mic-pulse" aria-hidden="true"></span>
            ${icon('mic', 28)}
          </button>
          <strong id="claim-mic-label"></strong>
          <div class="claim-mic-actions">
            <button type="button" class="inline-button" id="claim-replay">${icon('volume', 15)} ${esc(ui.replay)}</button>
            <button type="button" class="inline-button" id="claim-silence">${icon('clock', 15)} ${esc(ui.silence)}</button>
            <button type="button" class="inline-button" id="claim-reset">${icon('repeat', 15)} ${esc(ui.newChat)}</button>
          </div>
        </div>

        ${quickSpeakSamples.length ? `
          <div class="responses">
            <div class="controls-label">${esc(ui.sampleTitle)}</div>
            <div class="choices">
              ${quickSpeakSamples.map((s, idx) => `<button type="button" class="reply claim-sample" data-sample="${idx}" lang="${esc(session.lang)}">${icon('mic', 13)} “${esc(s.label)}”</button>`).join('')}
            </div>
          </div>
        ` : ''}

        <div class="responses">
          <div class="controls-label">${esc(ui.ctrlTitle)}</div>
          <div class="choices">
            ${controls.map((c, idx) => `<button type="button" class="reply claim-ctrl" data-ctrl="${idx}">${esc(c.label)}</button>`).join('')}
          </div>
        </div>

        <div class="claim-photo-bar">
          <label class="claim-photo-btn">
            ${icon('clip', 16)} ${esc(ui.addPhoto)}
            <input type="file" id="claim-photo-input" accept="image/jpeg,image/png,image/webp" ${photoBusy ? 'disabled' : ''}>
          </label>
        </div>

        <details class="claim-fallback">
          <summary>${esc(ui.fallbackSummary)}</summary>
          <form id="claim-text-form" class="claim-text-form">
            <input id="claim-text-input" type="text" maxlength="1200" value="${esc(draftInput)}" placeholder="${esc(ui.textPlaceholder)}">
            <button type="submit" class="primary" ${busy ? 'disabled' : ''}>${icon('send', 15)} ${esc(ui.textSend)}</button>
          </form>
        </details>
      </section>

      <div class="rail">
        ${liveFormPanel()}

        ${mobile ? '' : `<section class="card workspace-card">
          <div class="card-heading">
            <span class="heading-icon">${icon('sprout')}</span>
            <div>
              <h2>Voice capabilities</h2>
              <small>${esc(ui.capNote)}</small>
            </div>
          </div>
          <p class="hint"><em>"गेहूँ की आज की सलाह"</em>, <em>"कपास के पत्ते पीले और सफेद मक्खी है"</em>, <em>"कल की बारिश से मेरे गेहूँ की फसल खराब हो गई"</em></p>
        </section>`}

        <details class="transcript card" ${transcriptOpen ? 'open' : ''}>
          <summary>${icon('chat', 17)} Voice transcript (${log.length})</summary>
          <div>${log.map(m => `<p><strong>${esc(m.who)}</strong> <span lang="${esc(m.lang)}">${esc(m.text)}</span></p>`).join('')}</div>
        </details>
      </div>
    </div>
  `;

  paintVoiceBar();

  $('#claim-unlock')?.addEventListener('click', toggleMic);
  document.querySelectorAll('[data-switch-lang]').forEach(btn => {
    btn.onclick = () => {
      unlocked = true;
      const target = btn.dataset.switchLang;
      const names = { hi: 'Hindi', pa: 'Punjabi', or: 'Odia', bn: 'Bangla', mr: 'Marathi' };
      handleTurn({ text: `bhasha badlo ${names[target]}` });
    };
  });
  $('#claim-handsfree').onchange = e => {
    handsFree = e.target.checked;
  };
  $('#claim-autospeak').onchange = e => {
    autoSpeak = e.target.checked;
    if (!autoSpeak) stopVoice();
  };
  $('#claim-mic').onclick = toggleMic;
  $('#claim-replay').onclick = () => {
    unlocked = true;
    void speakPrompt(session.spokenText, session.speechRate || 0.95, { autoListenAfter: false });
  };
  $('#claim-silence').onclick = () => handleTurn({ silence: true });
  $('#claim-reset').onclick = () => {
    unlocked = true;
    void startConversation({ speakNow: true });
  };

  document.querySelectorAll('.claim-sample').forEach(btn => {
    btn.onclick = () => {
      const sample = quickSpeakSamples[Number(btn.dataset.sample)];
      if (sample) handleTurn({ text: sample.text });
    };
  });
  document.querySelectorAll('.claim-ctrl').forEach(btn => {
    btn.onclick = () => {
      const ctrl = controls[Number(btn.dataset.ctrl)];
      if (ctrl) handleTurn({ text: ctrl.text });
    };
  });

  $('#claim-photo-input')?.addEventListener('change', async e => {
    const file = e.target.files?.[0];
    if (!file) return;
    const version = epoch;
    photoBusy = true;
    draw();
    try {
      const dataUrl = await cropPhoto(file);
      photoBusy = false;
      if (version === epoch && shown()) await handleTurn({ photo: dataUrl });
      else draw();
    } catch {
      photoBusy = false;
      if (version !== epoch || !shown()) { draw(); return; }
      const errMsg = getSpokenErrors().photoError;
      message(errMsg);
      void speakPrompt(errMsg, session?.speechRate || 0.95, { autoListenAfter: false });
      draw();
    }
  });

  $('#claim-text-input')?.addEventListener('input', e => {
    draftInput = e.target.value;
  });
  $('#claim-text-form')?.addEventListener('submit', e => {
    e.preventDefault();
    const val = $('#claim-text-input').value.trim();
    if (val) handleTurn({ text: val });
  });
  $('.transcript')?.addEventListener('toggle', e => {
    transcriptOpen = e.target.open;
  });
}

export async function renderVoiceClaim(target = $('#content')) {
  mount = target;
  mobile = target.id === 'field-assistant';
  assistantApi = 'assistant';
  if (!session) target.innerHTML = '<p class="hint" role="status">Opening Voice Saathi…</p>';
  const statusPromise = getVoiceStatus().catch(() => ({}));
  if (mobile) {
    const status = await statusPromise;
    if (mount !== target) return;
    if (status.assistant) assistantApi = 'mobile/assistant';
  }
  statusPromise.then(status => {
    if (mount !== target) return;
    voiceProvider = status.wispr && (!mobile || status.assistant) ? 'Wispr Flow' : status.bhashini ? 'Bhashini' : 'Browser voice';
    const badge = target.querySelector('#claim-provider');
    if (badge) badge.innerHTML = icon('audio', 14) + esc(voiceProvider);
  });
  if (!session) {
    starting ??= startConversation().finally(() => { starting = null; });
    await starting;
  } else {
    draw();
    if (!mobile && unlocked && !busy) void speakPrompt(session.spokenText, session.speechRate || 0.95);
  }
}

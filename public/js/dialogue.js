import {fieldAdvice, fieldTopics, fieldPrompts, fieldRecordings} from './field-advice.js';
// The same transition function drives the browser simulator and the phone webhook.
export const lines = {
  hi: {
    language: 'नमस्ते। हिंदी के लिए 1 दबाएँ। मराठीसाठी 2 दाबा.',
    problem: 'कौन सी फसल है, और आपको क्या दिख रहा है?',
    confirm: 'आपने कपास कहा था?',
    crop: 'अपनी फसल का नाम एक बार फिर बताइए।',
    duration: 'कब से ऐसा दिख रहा है?',
    insects: 'पत्ता पलटकर देखिए। नीचे कोई कीड़ा दिख रहा है?',
    white: 'सफेद मक्खी हो सकती है। पास के कुछ और पौधों के पत्ते पलटकर देखिए। सिर्फ पीलापन देखकर दवा मत छिड़किए।',
    unclear: 'कारण अभी साफ़ नहीं है। सिर्फ इन लक्षणों के आधार पर दवा मत छिड़किए। चाहें तो कृषि अधिकारी आपको वापस फ़ोन कर सकते हैं।',
    menu: 'सलाह फिर से सुनने के लिए 1 दबाएँ। अधिकारी से बात करने के लिए 2 दबाएँ।',
    consent: 'क्या अधिकारी के फ़ोन के लिए आपका नंबर और गाँव सहेज सकते हैं? हाँ के लिए 1, नहीं के लिए 2 दबाएँ।',
    village: 'आपके गाँव का नाम क्या है?',
    saved: 'धन्यवाद। अधिकारी के फ़ोन का आपका अनुरोध दर्ज हो गया है।',
    declined: 'ठीक है। आपका नंबर और गाँव नहीं सहेजे गए। धन्यवाद।',
    recovery: 'आपकी बात साफ़ नहीं सुनाई दी। फिर कोशिश करने के लिए 1 या अधिकारी के फ़ोन के लिए 2 दबाएँ।',
    repeat: 'साफ़ सुनाई नहीं दिया।',
    languageHint: 'हिंदी या मराठी भी कह सकते हैं।',
    problemHint: 'इस नमूने में कपास के पत्ते पीले और मुड़े हों तो 1 दबाएँ। भाषा बदलने के लिए कभी भी तारा दबाएँ।',
    confirmHint: 'हाँ के लिए 1, नहीं के लिए 2 दबाएँ।',
    cropHint: 'कपास के लिए 1 या सोयाबीन के लिए 2 दबाएँ।',
    durationHint: 'तीन दिन के लिए 1, एक हफ़्ते के लिए 2 दबाएँ।',
    insectsHint: 'आराम से देखिए। छोटे सफेद कीड़ों के लिए 1, कीड़े न दिखें तो 2, पता न हो तो 3 दबाएँ।',
    villageHint: 'इस नमूने में सोनगाँव के लिए 1 या खेड़ के लिए 2 दबाएँ।',
    cotton: 'मेरे कपास के पत्ते पीले पड़ रहे हैं और मुड़ रहे हैं।',
    soy: 'सोयाबीन', cottonName:'कपास', three: 'तीन दिन से।', week:'एक हफ़्ते से।', yes:'हाँ', no:'नहीं',
    whiteReply: 'छोटे सफेद कीड़े हैं।', unknown: 'पता नहीं।', replay:'सलाह फिर से सुनाएँ', officer:'अधिकारी से बात करनी है', retry:'फिर कोशिश करें',
  },
  mr: {
    language:'नमस्ते। हिंदी के लिए 1 दबाएँ। मराठीसाठी 2 दाबा.',
    problem:'कोणते पीक आहे आणि तुम्हाला काय दिसत आहे?',
    confirm:'तुम्ही कापूस म्हणालात का?',
    crop:'तुमच्या पिकाचे नाव पुन्हा एकदा सांगा.',
    duration:'हे किती दिवसांपासून दिसत आहे?',
    insects:'पान उलटून पाहा. खालच्या बाजूला काही किडे दिसतात का?',
    white:'पांढरी माशी असू शकते. जवळच्या आणखी काही झाडांची पाने उलटून पाहा. फक्त पानांचा पिवळेपणा पाहून औषध फवारू नका.',
    unclear:'कारण अजून स्पष्ट नाही. फक्त या लक्षणांवरून औषध फवारू नका. तुम्हाला हवे असल्यास कृषी अधिकारी तुम्हाला फोन करू शकतात.',
    menu:'सल्ला पुन्हा ऐकण्यासाठी 1 दाबा. अधिकाऱ्यांशी बोलण्यासाठी 2 दाबा.',
    consent:'अधिकाऱ्यांनी फोन करण्यासाठी तुमचा नंबर आणि गावाचे नाव नोंदवू का? हो साठी 1, नाही साठी 2 दाबा.',
    village:'तुमच्या गावाचे नाव काय आहे?',
    saved:'धन्यवाद. अधिकाऱ्यांच्या फोनसाठी तुमची विनंती नोंदवली आहे.',
    declined:'ठीक आहे. तुमचा नंबर आणि गावाचे नाव नोंदवलेले नाही. धन्यवाद.',
    recovery:'तुमचे बोलणे स्पष्ट ऐकू आले नाही. पुन्हा प्रयत्न करण्यासाठी 1 किंवा अधिकाऱ्यांच्या फोनसाठी 2 दाबा.',
    repeat:'स्पष्ट ऐकू आले नाही.',
    languageHint:'हिंदी किंवा मराठी असेही सांगू शकता.',
    problemHint:'या नमुन्यात कपाशीची पाने पिवळी आणि वाकडी असतील तर 1 दाबा. भाषा बदलण्यासाठी कधीही तारका दाबा.',
    confirmHint:'हो साठी 1, नाही साठी 2 दाबा.',
    cropHint:'कापसासाठी 1 किंवा सोयाबीनसाठी 2 दाबा.',
    durationHint:'तीन दिवसांसाठी 1, एका आठवड्यासाठी 2 दाबा.',
    insectsHint:'सावकाश पाहा. छोटे पांढरे किडे असतील तर 1, दिसत नसतील तर 2, माहीत नसेल तर 3 दाबा.',
    villageHint:'या नमुन्यात सोनगावसाठी 1 किंवा खेडसाठी 2 दाबा.',
    cotton:'माझ्या कपाशीची पाने पिवळी पडत आहेत आणि वाकडी होत आहेत.',
    soy:'सोयाबीन', cottonName:'कापूस', three:'तीन दिवसांपासून.', week:'एका आठवड्यापासून.', yes:'हो', no:'नाही',
    whiteReply:'छोटे पांढरे किडे आहेत.', unknown:'माहीत नाही.', replay:'सल्ला पुन्हा ऐकवा', officer:'अधिकाऱ्यांशी बोलायचे आहे', retry:'पुन्हा प्रयत्न करा',
  }
};

const replyOptions = {
  language: [['हिंदी','Hindi'],['मराठी','Marathi']],
  problem: [['cotton','Cotton with yellow, curling leaves']],
  crop: [['cottonName','Cotton'],['soy','Soybean']],
  confirm: [['yes','Yes, cotton'],['no','Correct the crop']],
  duration: [['three','Three days'],['week','One week']],
  insects: [['whiteReply','Small white insects'],['no','No insects'],['unknown','Unsure']],
  advice: [['replay','Replay advice'],['officer','Request callback']],
  consent: [['yes','Allow callback'],['no','Decline']],
  village: [['सोनगाव','Songaon'],['खेड','Khed']],
  recovery: [['retry','Try again'],['officer','Request callback']],
};
function audioFile(lang,key) { return '/audio/'+lang+'-'+key+'.mp3'; }
function audioKey(s) {
  if(s.stage==='advice') return s.facts.insects==='Small white insects' && s.facts.crop==='Cotton' ? 'whiteMenu':'unclearMenu';
  if(s.stage==='done') return s.callback?'saved':'declined';
  return s.stage;
}
export function renderCall(s) {
  const t=lines[s.lang];
  const field=fieldPrompts[s.lang], recordings=fieldRecordings[s.lang];
  if(s.stage==='field'){
    const prompt=s.retries?field.retry:field.followup;
    return {...s,prompt,audioPath:recordings[prompt],keypadHint:field.help,hintAudioPath:recordings[field.help],extraHint:'',
      choices:fieldTopics.map((topic,i)=>({key:String(i+1),text:field.questions[topic],label:['Irrigation','Weather','Yield example','Crop choice'][i]}))};
  }
  const extraHint=s.stage==='advice'?field.moreHint:'';
  const moreChoice={key:'3',text:field.askMore,label:'Ask a field question'};
  const key=audioKey(s);
  const adviceKey=key==='whiteMenu'?'white':'unclear';
  const fieldAnswer=s.stage==='advice'&&s.fieldQuestion?fieldAdvice(s.fieldQuestion,s.lang,{crop:s.facts.crop}):null;
  const advice=s.stage==='advice'?(fieldAnswer?.text||t[adviceKey]):s.advice;
  const base=s.stage==='advice'?advice+' '+t.menu:t[key];
  const hint=s.stage+'Hint';
  const repeat=s.retries>0 && s.stage!=='recovery';
  return {...s,advice,prompt:fieldAnswer?advice:(repeat?t.repeat+' ':'')+base,extraHint,extraHintAudioPath:recordings[extraHint],
    choices:(replyOptions[s.stage]||[]).map(([id,label],i)=>({key:String(i+1),text:t[id]||id,label})).concat(s.stage==='advice'?[moreChoice]:[]),
    keypadHint:fieldAnswer?t.menu:t[hint]||'',hintAudioPath:fieldAnswer?audioFile(s.lang,'menu'):t[hint]?audioFile(s.lang,hint):null,
    audioPath:fieldAnswer?.audioPath||audioFile(s.lang,(repeat?'repeat-':'')+key)};
}
export function createCall() {
  return renderCall({stage:'language',lang:'hi',retries:0,facts:{crop:'',symptoms:[],duration:'',insects:''},callback:null,consent:false,advice:''});
}
const clean=t=>String(t??'').trim().toLowerCase().replace(/[।.!?]+$/u,'').trim();
const cotton=/cotton|kap[au]+s|कपा[सश]|काप[ूुसश]|कपाशी|रूई|नरमा/iu;
const soy=/soy(?:bean|abean)?|सोया?ब[ीि]न/iu;
const otherCrops=[[/गेहूँ|गेहूं|गहू|wheat/iu,'Wheat'],[/भात|धान|rice|paddy/iu,'Rice'],[/मकई|मक्का|मका|maize|corn/iu,'Maize'],[/टमाटर|टोमॅटो|tomato/iu,'Tomato']];
const negative=/^(?:नहीं|नही|नाही|no|nah[iy]?|nahi|नको)(?:$|[\s,.।])/iu;
const affirmative=/^(?:हाँ|हां|हा|होय?|जी|yes|haan|han|ho)(?:$|[\s,.।])/iu;
const officer=/अधिकार|अधिकाऱ|callback|call back|officer|phone me|फ़ोन चाहिए|फोन हवा/iu;
function inferCrop(t) {
  if(cotton.test(t)) return 'Cotton';
  if(soy.test(t)) return 'Soybean';
  return otherCrops.find(([pattern])=>pattern.test(t))?.[1]||'';
}
export function identifySymptoms(t) {
  const list=[];
  if(/yellow|peel|pil[aei]|पी[लळ]|पील|पिवळ/iu.test(t)) list.push('Yellowing leaves');
  if(/curl|murh?|mu[ड़ड]|mud|मु[डड़]|मुर[डड़]|वाकड|गुंडाळ|वळ|ऐंठ/iu.test(t)) list.push('Curling leaves');
  return list;
}
const languageOf=t=> {
  if(/^(?:please |speak |switch to |change to )?(?:मराठी(?:त)?|marathi)(?:$|\s+(?:में|मधे|मध्ये|please|भाषा|बोल|कर))/iu.test(t)) return 'mr';
  if(/^(?:please |speak |switch to |change to )?(?:हिंदी|हिन्दी|हिंदीत|hindi)(?:$|\s+(?:में|मधे|मध्ये|please|भाषा|बोल|कर))/iu.test(t)) return 'hi';
  return '';
};

function fail(s) {
  if(s.stage==='recovery') return renderCall(s);
  if(s.retries>=1) return renderCall({...s,stage:'recovery',retryStage:s.stage,retries:0});
  return renderCall({...s,retries:s.retries+1});
}
export function advanceCall(previous,input,{noisy=false,confidence=1,normalized=''}={}) {
  const native=applyInput(previous,input,{noisy,confidence});
  if(normalized && !noisy && native.retries>previous.retries && previous.stage!=='village') {
    const translated=applyInput(previous,normalized,{noisy,confidence});
    if(translated.stage!==previous.stage && translated.stage!=='recovery') return translated;
  }
  return native;
}
function applyInput(previous,input,{noisy,confidence}) {
  if(previous.stage==='done') return previous;
  const s={...previous,facts:{...previous.facts,symptoms:[...previous.facts.symptoms]}};
  const t=clean(input);
  const key=/^[0-9*#]$/.test(t)?t:'';
  const pick=s.choices.find(choice=>choice.key===key);
  const answer=pick?clean(pick.text):t;
  const goto=(stage)=>renderCall({...s,stage,retries:0});
  if(!key && (noisy || !t)) return fail(s);
  if(key==='*' && s.stage!=='language') {
    s.resumeStage=s.stage;
    return goto('language');
  }
  const language=languageOf(t)||(s.stage==='language'?(key==='1'?'hi':key==='2'?'mr':''):'');
  if(language) {
    s.lang=language;
    const next=s.stage==='language'?(s.resumeStage||'problem'):s.stage;
    s.resumeStage=null;
    return goto(next);
  }
  if(key && !pick) return fail(s);
  const uncertain=!key && Number.isFinite(confidence) && confidence>0 && confidence<0.55;
  if(uncertain && s.stage!=='problem') return fail(s);
  if(s.stage==='advice' && (key==='3' || answer===clean(fieldPrompts[s.lang].askMore))) return goto('field');
  const directQuestion=!key && ['advice','problem'].includes(s.stage) && /[?？]|कब|कितन|कौन|क्या|कैसे|कधी|किती|काय|कोण|कसे|when|how|what|should|kitn|kab|kya|weather|yield|irrigation/iu.test(t);
  if(!uncertain && (s.stage==='field'||directQuestion)){
    const query=s.stage==='field'&&pick ? fieldTopics[Number(key)-1] : t;
    const result=fieldAdvice(query,s.lang,{crop:s.facts.crop});
    if(result.intent!=='unknown'){
      s.facts.crop=inferCrop(t)||s.facts.crop;
      s.fieldQuestion=query;s.facts.description=pick?pick.text:String(input).slice(0,350);
      return goto('advice');
    }
    if(s.stage==='field')return fail(s);
  }
  switch(s.stage) {
    case 'problem': {
      const crop=inferCrop(answer), symptoms=identifySymptoms(answer);
      if(!crop && !symptoms.length) return fail(s);
      s.facts.crop=crop;
      s.facts.symptoms=symptoms.length?symptoms:[];
      s.facts.description=pick?pick.text:String(input).trim().slice(0,350);
      if(!crop || (uncertain && crop==='Cotton')) return goto('confirm');
      if(uncertain) return goto('crop');
      return goto('duration');
    }
    case 'confirm':
      if(key==='1'||affirmative.test(answer)) {s.facts.crop='Cotton';return goto('duration');}
      if(inferCrop(answer)) {s.facts.crop=inferCrop(answer);return goto('duration');}
      if(key==='2'||negative.test(answer)) return goto('crop');
      return fail(s);
    case 'crop':
      if(!/[\p{L}]/u.test(answer)) return fail(s);
      s.facts.crop=inferCrop(answer)||String(input).trim().slice(0,65);
      return goto('duration');
    case 'duration':
      if(!/दिन|दिवस|तास|आठवड|हफ़?्त|हप्ता|महि|मह[ीि]न|काल|कल|परवा|आज|morning|yesterday|today|days?|weeks?|month|din|teen|तीन|pata nahi|पता नहीं|माहीत नाही|hour|सुबह|सकाळ/iu.test(answer)) return fail(s);
      s.facts.duration=pick?pick.text:String(input).trim().slice(0,100);
      return goto('insects');
    case 'insects':
      if(/पता न|मालूम न|माही?त न|माहित न|pata na|unsure|don't know|not sure|cannot tell/iu.test(answer)) s.facts.insects='Unsure';
      else if(negative.test(answer)||/नहीं|नही|नाही|नसत|नसले|no (?:white|insects|bugs)|नज़र नहीं|नजर नही|cannot see|can.t see|not see/iu.test(answer)) s.facts.insects='None seen';
      else if(/white|सफे[दध]|सफ़ेद|सफेद|पांढर|saf[ea]d/iu.test(answer) && /की[डड़]|कि[डड़]|किड|मक्ख|माशी|insects?|bug|flies|fly|keed|kide|kira|कीट/iu.test(answer)) s.facts.insects='Small white insects';
      else if(/की[डड़]|किड|insect|bug|हो|हाँ|yes/iu.test(answer)) s.facts.insects='Other insects';
      else return fail(s);
      return goto('advice');
    case 'advice':
      if(key==='1'||/पुन|फिर|दोबारा|replay|repeat/iu.test(answer)) return goto('advice');
      if(key==='2'||officer.test(answer)) return goto('consent');
      return fail(s);
    case 'recovery':
      if(key==='1'||/पुन|फिर|retry|try again/iu.test(answer)) return goto(s.retryStage||'problem');
      if(key==='2'||officer.test(answer)) return goto('consent');
      return fail(s);
    case 'consent':
      if(key==='2'||negative.test(answer)||/नहीं|नही|नाही|नको|मत सहेज|मत रख|मत कर|do not|don't|no thanks/iu.test(answer)) {
        s.consent=false;return goto('done');
      }
      if(key==='1'||/^(?:हाँ|हां|हा|होय?|yes|haan|han|ho|जी हाँ|जी हां|जी हा)(?:$|[\s,.।])/iu.test(answer)) {s.consent=true;return goto('village');}
      return fail(s);
    case 'village': {
      if(!s.consent || !/[\p{L}]/u.test(answer)) return fail(s);
      const village=pick?pick.label:String(input).trim().slice(0,100);
      s.callback={village,consent:true};
      return goto('done');
    }
    default:return fail(s);
  }
}

// Deterministic paths also let reviewers use recorded audio without a speech engine.
export const demoRecordings = {};
for(const [lang,t] of Object.entries(lines)) {
  const records={...t,whiteMenu:t.white+' '+t.menu,unclearMenu:t.unclear+' '+t.menu};
  for(const [id,phrase] of Object.entries({...records})) {
    if(['language','problem','confirm','crop','duration','insects','whiteMenu','unclearMenu','consent','village'].includes(id)) records['repeat-'+id]=t.repeat+' '+phrase;
  }
  demoRecordings[lang]=Object.fromEntries(Object.entries(records).map(([id,phrase])=>[phrase,audioFile(lang,id)]));
}

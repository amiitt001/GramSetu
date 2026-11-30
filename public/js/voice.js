import {fieldRecordings} from './field-advice.js';
import {demoRecordings} from './dialogue.js';

let sequence=0;
let cancelActive=null;
let channel = 'voice';
let statusPromise;
export function setSpeechChannel(value) {
  if (value !== channel) {channel=value; statusPromise=null;}
}
const browserRecognizer=()=>window.SpeechRecognition||window.webkitSpeechRecognition;
export async function getVoiceStatus() {
  if(!statusPromise) {
    statusPromise=Promise.all([
      fetch('/api/'+channel+'/status',{signal:AbortSignal.timeout(2200)}).then(r=>r.ok?r.json():{}).catch(()=>({})),
      fetch('/api/health',{signal:AbortSignal.timeout(2200)}).then(r=>r.ok?r.json():{}).catch(()=>({})),
    ]).then(([st,health])=>({...st, bhashiniLanguages: health.bhashiniLanguages || {}}));
  }
  const {bhashini=false,wispr=false,bhashiniLanguages={},assistant=false}=await statusPromise;
  return {bhashini,wispr,bhashiniLanguages,assistant,microphone:Boolean(browserRecognizer()||(bhashini&&navigator.mediaDevices?.getUserMedia)),
    mode:bhashini?'Bhashini':'Demo audio'};
}
export function stopVoice() {
  ++sequence;
  const cancel=cancelActive;
  cancelActive=null;
  cancel?.();
}
async function api(task,data,signal) {
  const result=await fetch('/api/'+channel+'/'+task,{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify(data),signal});
  if(!result.ok) {
    const failure=await result.json().catch(()=>({}));
    throw new Error(failure.error || 'Voice service unavailable');
  }
  return result.json();
}
function playUrl(url,onState,token) {
  return new Promise((resolve,reject)=>{
    const audio=new Audio(url);
    const finish=(error=false)=>{
      audio.onended=audio.onerror=null;
      if(token===sequence) cancelActive=null;
      audio.pause();
      if(error) reject(new Error('Audio could not play'));else resolve();
    };
    audio.onended=()=>finish();
    audio.onerror=()=>finish(true);
    cancelActive=()=>finish();
    onState('speaking');
    audio.play().catch(()=>finish(true));
  });
}
const NO_DEVICE_VOICE_NOTICE = {
  hi: 'इस भाषा की आवाज़ इस फ़ोन में उपलब्ध नहीं है। कृपया स्क्रीन पर लिखा उत्तर पढ़ें।',
  pa: 'ਇਸ ਭਾਸ਼ਾ ਦੀ ਆਵਾਜ਼ ਇਸ ਡਿਵਾਈਸ ਤੇ ਉਪਲਬਧ ਨਹੀਂ ਹੈ। ਕਿਰਪਾ ਕਰਕੇ ਸਕ੍ਰੀਨ ਤੇ ਪੜ੍ਹੋ।',
  or: 'ଏହି ଭାଷାର ସ୍ୱର ଏହି ଡିଭାଇସରେ ଉପଲବ୍ଧ ନାହିଁ। ଦୟାକରି ସ୍କ୍ରିନରେ ପଢ଼ନ୍ତୁ।',
  bn: 'এই ভাষার কণ্ঠ এই ডিভাইসে পাওয়া যাচ্ছে না। অনুগ্রহ করে স্ক্রিনে পড়ুন।',
  mr: 'या भाषेचा आवाज या डिव्हाइसवर उपलब्ध नाही. कृपया स्क्रीनवर वाचा.',
};

function sayLocally(text,lang,onState,token,rate=0.9) {
  const synth=window.speechSynthesis;
  const voices=synth?.getVoices()||[];
  const voice=voices.find(v=>v.lang?.toLowerCase().split(/[-_]/)[0]===lang);
  if(!voice) {
    onState('no-device-voice');
    const fallback=voices.find(v=>['hi','en'].includes(v.lang?.toLowerCase().split(/[-_]/)[0]));
    if(!fallback) throw new Error('No matching device voice');
    const noticeText=fallback.lang?.toLowerCase().startsWith('hi')
      ? NO_DEVICE_VOICE_NOTICE.hi
      : 'Device voice is unavailable for this language. Please read the reply on screen.';
    return new Promise((resolve)=>{
      const notice=new SpeechSynthesisUtterance(noticeText);
      notice.voice=fallback;
      notice.lang=fallback.lang;
      notice.rate=rate;
      notice.onend=()=>resolve();
      notice.onerror=()=>resolve();
      cancelActive=()=>{notice.onend=notice.onerror=null;synth.cancel();resolve();};
      if(sequence!==token) return resolve();
      synth.speak(notice);
    });
  }
  return new Promise((resolve,reject)=>{
    const message=new SpeechSynthesisUtterance(text);
    message.voice=voice;
    message.lang=(lang==='pa'||lang==='or'||lang==='bn'||lang==='mr'?lang:'hi')+'-IN';
    message.rate=rate;
    message.onend=()=>resolve();
    message.onerror=()=>reject(new Error('Speech unavailable'));
    cancelActive=()=>{message.onend=message.onerror=null;synth.cancel();resolve();};
    if(sequence!==token) return resolve();
    onState('speaking');
    synth.speak(message);
  });
}
export async function speak(text,lang='hi',onState=()=>{},rate=0.9) {
  stopVoice();
  const token=sequence;
  const emit=state=>{if(sequence===token) onState(state);};
  let failed=false;
  try {
    const {bhashini,bhashiniLanguages={}}=await getVoiceStatus();
    if(token!==sequence) return;
    const langTtsSupported=bhashiniLanguages[lang]?.tts;
    if(bhashini && langTtsSupported !== false) {
      const controller=new AbortController();
      cancelActive=()=>controller.abort();
      try {
        const {audio}=await api('tts',{text,lang},controller.signal);
        if(token!==sequence) return;
        if(audio) {
          const format=audio.startsWith('UklG')?'wav':audio.startsWith('T2dn')?'ogg':'mpeg';
          await playUrl('data:audio/'+format+';base64,'+audio,emit,token);
          return;
        }
      } catch {if(token!==sequence) return;}
    }
    const recording=demoRecordings[lang]?.[text] || fieldRecordings[lang]?.[text];
    if(recording) {
      try {await playUrl(recording,emit,token);return;} catch {if(token!==sequence) return;}
    }
    await sayLocally(text,lang,emit,token,rate);
  } catch {failed=true;emit('unavailable');}
  finally {if(token===sequence) {cancelActive=null;if(!failed) emit('idle');}}
}

// Convert the captured mono samples to the PCM format advertised in our ASR request.
function encodeWav(chunks,rate) {
  const length=chunks.reduce((count,c)=>count+c.length,0);
  const input=new Float32Array(length);
  let offset=0;
  for(const chunk of chunks) {input.set(chunk,offset);offset+=chunk.length;}
  const ratio=rate/16000, count=Math.floor(length/ratio);
  const bytes=new Uint8Array(44+count*2);
  const view=new DataView(bytes.buffer);
  const ascii=(at,str)=>bytes.set(new TextEncoder().encode(str),at);
  ascii(0,'RIFF');view.setUint32(4,bytes.length-8,true);ascii(8,'WAVE');ascii(12,'fmt ');
  view.setUint32(16,16,true);view.setUint16(20,1,true);view.setUint16(22,1,true);
  view.setUint32(24,16000,true);view.setUint32(28,32000,true);view.setUint16(32,2,true);view.setUint16(34,16,true);
  ascii(36,'data');view.setUint32(40,count*2,true);
  for(let i=0;i<count;i++) {
    const begin=Math.floor(i*ratio),end=Math.min(length,Math.max(begin+1,Math.floor((i+1)*ratio)));
    let sum=0;
    for(let j=begin;j<end;j++) sum+=input[j];
    const sample=Math.max(-1,Math.min(1,sum/(end-begin)));
    view.setInt16(44+i*2,sample*(sample<0?32768:32767),true);
  }
  let str='';
  for(let start=0;start<bytes.length;start+=8192) str+=String.fromCharCode(...bytes.subarray(start,start+8192));
  return btoa(str);
}
export function listen(lang='hi',{onResult,onError,onState=()=>{}},wisprWorkspace=null) {
  stopVoice();
  const token=sequence;
  let finishInput=null, canceled=false, cleanup=()=>{};
  const allowed=()=>sequence===token&&!canceled;
  const emit=state=>{if(allowed()) onState(state);};
  const error=msg=>{if(allowed()) {onState('idle');onError(msg);}};
  const begin=async()=>{
    const {bhashini,bhashiniLanguages={}}=await getVoiceStatus();
    if(!allowed()) return;
    const langAsrSupported=bhashiniLanguages[lang]?.asr !== false;
    if(wisprWorkspace && !navigator.mediaDevices?.getUserMedia) {
      error('Wispr Flow needs microphone access on localhost or HTTPS.');return;
    }
    if((wisprWorkspace || (bhashini && langAsrSupported)) && navigator.mediaDevices?.getUserMedia) {
      const stream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true}});
      if(!allowed()) {stream.getTracks().forEach(track=>track.stop());return;}
      const Context=window.AudioContext||window.webkitAudioContext;
      const ctx=new Context();
      const source=ctx.createMediaStreamSource(stream);
      const recorder=ctx.createScriptProcessor(4096,1,1);
      const controller=new AbortController();
      const timer=setTimeout(()=>finishInput?.(),29000);
      const chunks=[];
      let started=false,silence=0,ended=false;
      const close=()=>{
        clearTimeout(timer);recorder.onaudioprocess=null;source.disconnect();recorder.disconnect();
        stream.getTracks().forEach(track=>track.stop());
        if(ctx.state!=='closed') ctx.close().catch(()=>{});
      };
      cleanup=()=>{if(!ended) close();ended=true;controller.abort();};
      finishInput=async()=>{
        if(ended||!allowed()) return;
        ended=true;close();emit('processing');
        try {
          if(!chunks.length) throw new Error();
          const payload={lang,audio:encodeWav(chunks,ctx.sampleRate)};
          if(wisprWorkspace) payload.workspace=wisprWorkspace;
          const {text,normalized}=await api(wisprWorkspace?'wispr':'asr',payload,controller.signal);
          if(allowed()) {emit('idle');onResult(text,1,normalized);}
        } catch (cause) {
          error(wisprWorkspace ? cause.message || 'Wispr Flow could not transcribe the recording.' : 'Speech could not be heard. Try the microphone again or use a sample reply.');
        }
      };
      recorder.onaudioprocess=e=>{
        const data=new Float32Array(e.inputBuffer.getChannelData(0));
        chunks.push(data);
        let energy=0;
        for(const sample of data) energy+=sample*sample;
        if(Math.sqrt(energy/data.length)>0.016) {started=true;silence=0;}
        else silence+=data.length/ctx.sampleRate;
        if(started&&silence>1.6) void finishInput();
        else if(!started&&silence>5.5) {cleanup();error('No speech was heard.');}
      };
      source.connect(recorder);recorder.connect(ctx.destination);
      await ctx.resume();emit('listening');return;
    }
    const Recognition=browserRecognizer();
    if(!Recognition) {error('Microphone transcription is unavailable here. Choose a sample reply or use the keypad.');return;}
    const rec=new Recognition();
    rec.lang=lang+'-IN';rec.continuous=false;rec.interimResults=false;
    let answered=false;
    cleanup=()=>{rec.onresult=rec.onend=rec.onerror=null;try {rec.abort();} catch {}};
    finishInput=()=>{try {rec.stop();} catch {}};
    rec.onstart=()=>emit('listening');
    rec.onresult=e=>{
      const best=e.results[e.resultIndex]?.[0];
      if(best?.transcript && allowed()) {
        answered=true;emit('idle');onResult(best.transcript,best.confidence);
      }
    };
    rec.onerror=e=>{
      answered=true;
      if(e.error==='no-speech'||e.error==='nomatch') error('No speech was heard. Try again or choose a sample reply.');
      else if(e.error==='not-allowed') error('Microphone access was denied. Choose a sample reply or allow microphone access.');
      else error('Microphone transcription is unavailable. Try again or use a sample reply.');
    };
    rec.onnomatch=()=>{answered=true;error('No speech could be understood. Try again or choose a sample reply.');};
    rec.onend=()=>{if(!answered) error('No speech was heard. Try again or choose a sample reply.');};
    rec.start();
  };
  cancelActive=()=>{canceled=true;cleanup();};
  begin().catch(()=>{cleanup();error('The microphone could not start. Check microphone access or choose a sample reply.');});
  return ()=>{if(finishInput) void finishInput();else if(allowed()) {emit('idle');stopVoice();}};
}

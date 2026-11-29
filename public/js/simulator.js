import {put} from './field-storage.js';
import {createCall,advanceCall} from './dialogue.js';
import {speak,listen,stopVoice,getVoiceStatus} from './voice.js';
import {icon,esc,$,waveform,message} from './ui.js';
import {api,makeId} from './store.js';
let call=null,callId='',start=0,elapsed=0,log=[],noisy=false,noisePending=false,muted=false,mode='idle',epoch=0,stopListening=null,audioMode='Demo audio',saved=false,saveFailed=false,transcriptOpen=false;
let completedMessage=null,shareCall=false;
let committedAdvice='',saveQueue=Promise.resolve();
const steps=[
  ['Choose a language','Continue in Hindi or Marathi.'],
  ['Describe the problem','Tell us the crop and what you see.'],
  ['Answer follow-ups','One short question at a time.'],
  ['Hear the advice','Replay guidance or request a callback.']
];
const groups={language:0,problem:1,confirm:1,crop:1,duration:2,insects:2,field:3,advice:3,consent:3,village:3,done:4};
const stages={language:'Choose a language',problem:'Describe your crop',confirm:'Confirm the crop',crop:'Correct the crop',duration:'When did it start?',insects:'Check the leaf',field:'Ask a field question',advice:'Crop advice',consent:'Callback permission',village:'Your village',done:'Call complete',recovery:'Keypad assistance'};
const numKeys=['1','2','3','4','5','6','7','8','9','*','0','#'];
const letters=['','ABC','DEF','GHI','JKL','MNO','PQRS','TUV','WXYZ','','+',''];
const shown=()=>Boolean($('#sim-panel'));
function time(){let t=call?.stage==='done'?elapsed:start?Math.floor((Date.now()-start)/1000):0;return String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0');}
setInterval(()=>{if($('#clock'))$('#clock').textContent=time();},500);
function stop(){epoch++;stopListening=null;stopVoice();mode='idle';}
export function leaveSimulator(){stop();}
function setMode(value){mode=value;if(!shown())return;$('#line-state').textContent=lineState();$('#sim-screen')?.classList.toggle('active-wave',value==='speaking'||value==='listening');const btn=$('#talk');if(btn){btn.innerHTML=icon(value==='listening'?'stop':'mic',17)+(value==='listening'?'Finish answer':value==='processing'?'Processing…':'Speak answer');btn.disabled=value==='processing';}}
function lineState(){return !call?'Line idle':({speaking:'Agent speaking',listening:'Listening',processing:'Processing'})[mode]||(call.stage==='done'?'Call ended':'Line connected');}
function say(){
  if(!call||muted||!shown()||(call.callback&&!saved))return;
  const version=epoch;
  const {prompt,lang,keypadHint,extraHint}=call;
  async function playTurn() {
    for(const text of [prompt,keypadHint,extraHint].filter(Boolean)){
      if(version!==epoch||muted||!shown())return;
      await speak(text,lang,state=>{
        if(version!==epoch)return;
        setMode(state);
        if(state==='unavailable')message('Audio unavailable. Read the prompt or choose a reply.');
      });
    }
  }
  playTurn().catch(()=>{if(version===epoch)setMode('idle');});
}
function recordCase(){
  if(!call || !(call.stage==='advice'||call.callback))return;
  const cb=call.callback; const f=call.facts;
  if(call.stage==='advice'){committedAdvice=call.advice||call.prompt;}
  if(!cb && !shareCall)return;
  const id=callId, row={id,crop:f.crop||'Unconfirmed',symptoms:f.symptoms||[],insects:f.insects||'',duration:f.duration||'',language:call.lang,source:'call',shareConsent:Boolean(cb||shareCall),question:f.description||'',status:cb?'callback':'advice',advice:committedAdvice};
  if(cb)Object.assign(row,{consent:true,phone:'DEMO-LINE-01',village:cb.village});
  saveFailed=false;
  saveQueue=saveQueue.catch(()=>{}).then(()=>api('voice/cases','POST',row)).then(()=>{if(id===callId && cb){saved=true;if(shown()){draw();say();}}}).catch(e=>{if(id===callId){saveFailed=true;if(shown())draw();message(e.message);}});
}
function begin(){
  stop();completedMessage=null;call=createCall();callId=makeId();log=[{who:'GramSetu',text:call.prompt}];start=Date.now();elapsed=0;noisePending=noisy;committedAdvice='';saved=false;saveFailed=false;transcriptOpen=false;draw();say();
}
function retainSummary() {
  if(!call?.advice)return;
  const entry={id:callId,crop:call.facts.crop||'Field question',lang:call.lang,advice:call.advice,time:new Date().toISOString()};
  completedMessage=entry;
  put('inbox',entry).catch(()=>message('The call summary could not be saved to this device.'));
}
function end(){retainSummary();stop();call=null;start=0;log=[];saved=false;saveFailed=false;draw();}
function answer(input,options={}){
  if(!call||call.stage==='done')return;
  stop();
  const old=call;
  const choice=old.choices?.find(c=>c.key===input);
  const disrupt=noisePending && !['language','done','recovery','consent','village','advice'].includes(old.stage);
  if(disrupt)noisePending=false;
  log.push({who:'Farmer',text:disrupt?'[Field noise]':choice?.text||input||'[Unclear audio]'});
  call=advanceCall(call,disrupt?'':input,{...options,noisy:disrupt||options.noisy});
  log.push({who:'GramSetu',text:call.prompt});
  if(call.stage==='done'){elapsed=Math.floor((Date.now()-start)/1000);retainSummary();}
  draw();if((call.stage==='advice'&&(old.stage!=='advice'||old.advice!==call.advice))||call.callback)recordCase();say();
}
function microphone(){
  if(stopListening){stopListening();stopListening=null;return;}
  stop();const version=epoch;
  stopListening=listen(call.lang,{onResult:(value,confidence,normalized)=>{if(version===epoch)answer(value,{confidence,normalized});},onError:error=>{
    if(version!==epoch)return;stopListening=null;
    if(/no speech|no-speech|no.match|no sound|could not hear|could not be heard|didn.t hear/i.test(error)){answer('',{noisy:true});return;}
    setMode('idle');message(error+' Use the keypad or choose a demo reply.');
  },onState:s=>{if(version===epoch)setMode(s);}});
}
let soundContext;
function dtmf(key){
  if(muted)return;
  try{soundContext ||= new AudioContext();soundContext.resume().catch(()=>{});const index=numKeys.indexOf(key), t=soundContext.currentTime;
    [ [697,770,852,941][Math.floor(index/3)], [1209,1336,1477][index%3] ].forEach(hz=>{const o=soundContext.createOscillator(),g=soundContext.createGain();o.frequency.value=hz;g.gain.setValueAtTime(.035,t);g.gain.exponentialRampToValueAtTime(.001,t+.1);o.connect(g).connect(soundContext.destination);o.start(t);o.stop(t+.1);});}catch{}
}
function press(k){dtmf(k);if(!call||call.stage==='done'){message('Start a demo call to use the keypad.');return;}answer(k);}
document.addEventListener('keydown',e=>{if(!shown()||!call||e.repeat||e.ctrlKey||e.altKey||e.metaKey||/INPUT|TEXTAREA|SELECT/.test(e.target.tagName))return;if(numKeys.includes(e.key)){e.preventDefault();press(e.key);}});
function scenario(){return '<aside class="scenario"><div class="scenario-heading"><span class="small-icon">'+icon('cotton',20)+'</span><h3>Sample field report</h3><span class="scenario-type">Cotton</span></div><blockquote lang="hi">“मेरे कपास के पत्ते पीले पड़ रहे हैं और मुड़ रहे हैं।”</blockquote><p>“My cotton leaves are turning yellow and curling.”</p></aside>';}
function guide(){
  const at=call?groups[call.stage]??groups[call.retryStage]??1:-1;
  return '<div class="guide card"><div class="card-heading"><span class="heading-icon">'+icon('route')+'</span><h2>Call journey</h2></div><ol class="steps">'+steps.map(([title,sub],i)=>'<li class="'+(i<at?'complete':i===at?'current':'')+'"><span class="step-num">'+(i<at?icon('check',16):String(i+1).padStart(2,'0'))+'</span><div><h3>'+title+'</h3><p>'+sub+'</p></div></li>').join('')+'</ol></div>';
}
function params(){if(!call || !call.facts?.crop)return '';
  const f=call.facts, tags=[f.crop,...(f.symptoms||[]),f.duration,f.insects].filter(Boolean);
  return '<section class="fact-box"><h3>'+icon('leaf',16)+' Heard so far</h3><div class="fact-tags">'+tags.map(x=>'<span>'+esc(x)+'</span>').join('')+'</div></section>';
}
function draw(){
  const live=call && call.stage!=='done';
  const choices=live?call.choices||[]:[];
  const screen='<div id="sim-screen" class="sim-screen '+(call?'connected':'')+'"><div class="lcd-top"><span><i></i><span id="line-state">'+lineState()+'</span></span><span>'+icon('signal',15)+'<b id="clock">'+time()+'</b></span></div>'+waveform()+'<div class="screen-text"><h3>'+esc(call?stages[call.stage]||'Call in progress':'Ready to call')+'</h3><p '+(call?'lang="'+(call.lang==='mr'?'mr':'hi')+'"':'')+'>'+esc(call?call.prompt:'Start a call to hear the GramSetu greeting.')+'</p></div></div>';
  const primary=live?'<button id="talk" class="primary">'+icon('mic',17)+'Speak answer</button><button class="outline hang" id="end">'+icon('hang',17)+'End call</button>':'<button id="start" class="primary">'+icon('phone',17)+(call?'Start another call':'Start demo call')+'</button>';
  const sharing=live?'':'<label class="consent-line"><input type="checkbox" id="share-call" '+(shareCall?'checked':'')+'> Share this demo crop report with district staff.</label>';
  const noise='<label class="noise">'+icon('wind',17)+'<span>Try a noisy call</span><input id="noisy" type="checkbox" '+(noisy?'checked':'')+'><span class="switch"></span></label>';
  const unclearExample=call?.stage==='problem'?'<button class="reply" id="unclear-crop">'+icon('audio',14)+'Try an unclear crop name</button>':'';
  const responses=choices.length?'<div class="responses"><div class="controls-label">Demo replies</div><div class="choices">'+choices.map(c=>'<button class="reply" data-reply="'+esc(c.key)+'"><kbd>'+esc(c.key)+'</kbd>'+esc(c.label||c.text)+'</button>').join('')+unclearExample+'</div></div>':'';
  const after=call?.stage==='done'&&call.callback?'<div class="confirmation">'+(saved?icon('check',16)+' Simulated callback queued. <a href="#officer">Open officer desk</a>':saveFailed?'Could not save callback. <button id="retry-save">Retry save</button>':'Saving callback request…')+'</div>':saveFailed?'<div class="confirmation">Unable to save case. <button id="retry-save">Retry save</button></div>':'';
  $('#content').innerHTML='<div class="workspace-grid"><section class="card simulator" id="sim-panel"><div class="card-heading"><span class="heading-icon">'+icon('phone')+'</span><h2>Call simulator</h2><span class="audio-chip">'+icon('volume',14)+esc(audioMode)+'</span></div>'+screen+'<div class="call-actions">'+primary+noise+'</div>'+sharing+after+responses+'<div class="keypad-head"><h3>'+icon('dots',17)+'Phone keypad</h3><span>DTMF tones</span></div><div class="keypad">'+numKeys.map((k,i)=>'<button aria-label="Key '+k+'" data-key="'+k+'"><b>'+k+'</b><small>'+letters[i]+'</small></button>').join('')+'</div><div class="sim-foot"><span>'+icon('headphones',15)+' Audio plays through this device</span><button id="mute" aria-pressed="'+muted+'">'+icon(muted?'mute':'volume',15)+(muted?'Unmute':'Mute')+'</button></div></section><div class="rail">'+guide()+params()+scenario()+(log.length?'<details class="transcript card" '+(transcriptOpen?'open':'')+'><summary>'+icon('note',17)+'Call transcript</summary><div>'+log.map(m=>'<p><strong>'+esc(m.who)+'</strong> '+esc(m.text)+'</p>').join('')+'</div></details>':'')+'</div></div>';
  if(completedMessage && !live){
    const summary=document.createElement('div');summary.className='confirmation';
    summary.innerHTML='<strong>Post-call messages</strong><p>Simulated SMS and WhatsApp audio saved on this device.</p><p lang="'+esc(completedMessage.lang)+'">'+esc(completedMessage.advice)+'</p><button class="inline-button">'+icon('play',14)+'Replay clip</button> · <a href="#field">Field app inbox</a>';
    summary.querySelector('button').onclick=()=>speak(completedMessage.advice,completedMessage.lang);
    summary.querySelector('a').onclick=()=>sessionStorage.setItem('gramsetu-open-inbox','yes');
    $('.call-actions').after(summary);
  }
  $('#start')?.addEventListener('click',begin);$('#end')?.addEventListener('click',end);$('#talk')?.addEventListener('click',microphone);
  $('#unclear-crop')?.addEventListener('click',()=>answer(call.lang==='hi'?'कपास के leaves curl हो रहे हैं।':'कापूस, पाने वाकडी होत आहेत.',{confidence:.4}));
  $('#retry-save')?.addEventListener('click',recordCase);
  $('#share-call')?.addEventListener('change',e=>{shareCall=e.target.checked;});
  $('#noisy').onchange=e=>{noisy=e.target.checked;noisePending=noisy;};
  $('#mute').onclick=()=>{muted=!muted;stop();draw();if(!muted)say();};
  document.querySelectorAll('[data-key]').forEach(b=>b.onclick=()=>press(b.dataset.key));
  document.querySelectorAll('[data-reply]').forEach(b=>b.onclick=()=>answer(b.dataset.reply));
  $('.transcript')?.addEventListener('toggle',e=>{transcriptOpen=e.target.open;});
}
export function renderSimulator(){draw();getVoiceStatus().then(s=>{audioMode=s.mode;if(shown())$('.audio-chip').innerHTML=icon('volume',14)+esc(audioMode);}).catch(()=>{});}

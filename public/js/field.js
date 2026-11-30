import {icon, esc, $, message} from './ui.js';
import {listen, speak, stopVoice} from './voice.js';
import {renderVoiceClaim, leaveVoiceClaim} from './voice-claim.js';
import {lines} from './dialogue.js';
import {cropCalendars,fieldPrompts} from './field-advice.js';
import {villageReadings} from './village-readings.js';
import {api, makeId} from './store.js';
import {put, get, list, setPaused, syncReports} from './field-storage.js';
import {cropPhoto} from './photo.js';

const examples=Object.fromEntries(Object.entries(fieldPrompts).map(([lang,p])=>[lang,{
  water:p.questions.irrigation,weather:p.questions.weather,yield:p.questions.yield,next:p.questions['crop-choice'],pest:lines[lang].cotton
}]));
const topics = {water:'Irrigation', weather:'Weather', yield:'Yield', next:'Crop choice', pest:'Leaf symptoms'};
const villages = () => villageReadings.map(item=>item.village);
const options = values => values.map(value=>'<option>'+esc(value)+'</option>').join('');
let questionVersion = 0;
let currentAnswer, recording, photo = '', photoBusy = false, photoVersion = 0;
let clockTimer;
let generation = 0, view = 'reports', saving = false, updateError = '';
const active = () => Boolean($('#field-app'));
const stamp = t => new Date(t).toLocaleString('en-IN',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'});
export function leaveField() {
  clearInterval(clockTimer);
  generation++;
  photoVersion++;
  recording=null;
  stopVoice();
}
function selectData() {
  return {
    lang:$('#field-lang').value, village:$('#field-village').value,
    crop:$('#field-crop').value, scenario:$('#field-scenario').value,
    type:$('#field-type').value
  };
}
function invalidateAnswer() {
  questionVersion++;
  currentAnswer=null;
  if ($('#field-answer')) $('#field-answer').replaceChildren();
}
function paintCalendar(){
  const {crop,lang}=selectData();
  $('#home-crop').textContent=crop;
  $('#home-village').textContent=$('#field-village').value;
  $('#crop-calendar').innerHTML='<summary>'+esc(crop)+' · Crop stage checklist</summary><ol lang="'+lang+'">'+
    cropCalendars[lang].map(([stage,note])=>'<li><strong>'+stage+'</strong> '+note+'</li>').join('')+'</ol>';
}
let dailyRequest=0;
async function refreshDaily(){
  const id=++dailyRequest, page=generation;
  const {crop,lang,village,scenario}=selectData();
  const slot=$('#daily-guidance');
  const cacheId=JSON.stringify(['daily',crop,lang,village,scenario]);
  const show=item=>{
    if(id!==dailyRequest || page!==generation || !slot.isConnected)return;
    slot.textContent=item ? stamp(item.time)+' · '+item.text : 'Reconnect to download guidance for this field.';
    slot.lang=item?lang:'en';
  };
  try{
    const cached=await get('settings',cacheId);
    show(cached);
    const today=new Date().toLocaleDateString('en-CA',{timeZone:'Asia/Kolkata'});
    if(!navigator.onLine || cached?.day===today)return;
    const {text}=await api('mobile/advisories','POST',{question:lang==='hi'?'पानी कब दें?':'पाणी कधी द्यावे?',language:lang,crop,scenario});
    const row={id:cacheId,day:today,time:new Date().toISOString(),text};
    await put('settings',row);show(row);
  }catch{/* Cached daily guidance remains readable when the service is unreachable. */}
}
function conditions() {
  const {village,scenario} = selectData();
  const readings=villageReadings.find(row=>row.village===village)?.scenarios[scenario];
  const latest=readings?.at(-1);
  $('#field-conditions').textContent=latest ? 'Sample readings · '+latest.moisture+'% soil moisture · '+latest.rain+' mm rainfall · '+latest.temperature+' °C' : '';
  invalidateAnswer();refreshDaily();
}
async function answerQuery() {
  const {lang,crop,scenario}=selectData();
  const question=$('#field-question').value.trim();
  if (!question) {$('#field-question').focus(); return null;}
  const token=++questionVersion, page=generation;
  if (!navigator.onLine) {message('Save and share the question to queue it for a reply when connected.');return null;}
  let result;
  try {result=await api('mobile/advisories','POST',{question,language:lang,crop,scenario});}
  catch(error){if(active() && page===generation)message(error.message);return null;}
  if(token!==questionVersion || page!==generation || !active())return null;
  const {text,symptoms}=result;
  currentAnswer={question,text,symptoms,lang};
  const planner=result.intent==='yield'?`<div class="yield-plan"><h3>Illustrative harvest calculation</h3>
    <div class="helper-options"><label>Field area (acres)<input id="yield-area" type="number" min=".01" max="100000" step=".01" placeholder="e.g. 2"></label>
    <label>Previous yield (quintals/acre)<input id="yield-rate" type="number" min=".01" max="1000" step=".01" placeholder="e.g. 4"></label></div><output id="yield-output">Enter your area and previous yield to compare.</output></div>`:'';

  $('#field-answer').innerHTML='<div class="field-result"><h3>'+icon('leaf',17)+' Field guidance</h3><p lang="'+lang+'">'+esc(text)+'</p><button type="button" class="outline" id="field-replay">'+icon('volume',15)+'Replay answer</button>'+planner+'</div>';
  if(planner){
    const calculate=()=>{
      const area=$('#yield-area'),rate=$('#yield-rate');
      $('#yield-output').textContent=area.value&&rate.value&&area.validity.valid&&rate.validity.valid?
        'At the previous yield: '+(Number(area.value)*Number(rate.value)).toLocaleString('en-IN',{maximumFractionDigits:2})+' quintals. This is a planning example.':
        'Enter a positive area and previous yield to compare.';
    };
    $('#yield-area').oninput=calculate;$('#yield-rate').oninput=calculate;
  }
  $('#field-replay').onclick=()=>speak(text,lang);
  speak(text,lang);
  return currentAnswer;
}
function setupType() {
  const mode=$('#field-type').value;
  for (const [id,show] of Object.entries({'scenario-fields':mode==='question','field-examples':mode==='question','harvest-amount':mode==='harvest','field-ask':mode==='question'})) {
    $( '#'+id ).hidden=!show;
  }
  $('#question-label').textContent=mode==='question'?'Your crop question':mode==='civic'?'What did you observe?':'Harvest notes';
  $('#field-question').placeholder=mode==='question'?'Speak or write your question…':mode==='civic'?'Describe the water or well condition for local review…':'Optional information about this harvest…';
  invalidateAnswer();
}
async function saveRecord() {
  if (saving||photoBusy) return;
  const {lang,crop,village,type,scenario}=selectData();
  const note=$('#field-question').value.trim();
  let question=note, advice='', symptoms=[], recordCrop=crop;
  if (type==='question') {
    if (!question) {$('#field-question').focus();return;}
    advice=currentAnswer?.text || ''; symptoms=currentAnswer?.symptoms || [];
  } else if (type==='civic') {
    if (!note) {$('#field-question').focus();return;}
    recordCrop='Water observation'; symptoms=['Village water report'];
    advice=lang==='hi'?'स्थानीय जाँच के लिए दर्ज किया गया।':'स्थानिक तपासणीसाठी नोंद केली.';
  } else {
    if (!$('#weight').reportValidity() || !$('#weight').value) return;
    const weight=Number($('#weight').value);
    question=(crop+' harvest · '+weight+' kg'+(note?' · '+note:'')).slice(0,1200);
    symptoms=['Harvest record'];
    advice=lang==='hi'?'कटाई का वजन दर्ज किया गया।':'काढणीचे वजन नोंदवले.';
  }
  saving=true;
  const button=$('#field-save');button.disabled=true;
  const id=makeId(), time=new Date().toISOString(), page=generation;
  const record={id,source:'field',status:'advice',village,crop:recordCrop,language:lang,symptoms,question,advice,photo};
  if(type==='harvest') record.harvestKg=Number($('#weight').value);
  try {
    await put('reports',{id,time,record,type,scenario,synced:false});
    if (active() && page === generation) {
      $('#field-question').value='';$('#field-photo').value='';photo='';$('#photo-preview').replaceChildren();
      invalidateAnswer();
      view='reports';$('#journal-tab').value=view;showScreen('activity');
      await paintJournal();
    }
    if ((await get('settings','pause-sync'))?.paused || !navigator.onLine) message('Saved on this device. Queued for the officer desk.');
    else {
      try {await syncReports();message('Saved and shared with the officer desk.');}
      catch {message('Saved on this device. Sync again when the connection returns.');}
    }
  } catch {message('Device storage could not save this report. Keep the form open and try again.');}
  finally {saving=false;button.disabled=false;}
}
function mic() {
  if(recording){recording();return;}
  const button=$('#field-mic'), input=$('#field-question');
  const reset=()=>{recording=null;button.textContent='Speak';button.disabled=false;};
  recording=listen($('#field-lang').value,{
    onState(state){button.disabled=state==='processing';button.textContent=state==='listening'?'Finish answer':state==='processing'?'Transcribing…':'Speak';},
    onResult(text){reset();input.value=text;invalidateAnswer();input.focus();},
    onError(error){reset();message(navigator.onLine?error:'Offline: choose a sample question or type your observation.');}
  });
}
async function paintJournal() {
  if(!active())return;
  const token=generation, tab=view;
  const [rows,paused]=await Promise.all([list('reports'),get('settings','pause-sync')]);
  const pending=rows.filter(r=>!r.synced).length;
  if (token!==generation||!active()||tab!==view) return;
  $('#pause-sync').checked=Boolean(paused?.paused);
  $('#sync-count').textContent=(paused?.paused?'Sync paused':navigator.onLine?'Connected':'Offline')+' · '+pending+' queued';
  $('#phone-network').textContent=navigator.onLine?'Connected':'Offline';
  $('#phone-network').classList.toggle('is-offline',!navigator.onLine);
  const body=$('#journal');
  if(tab==='reports') {
    body.innerHTML=rows.sort((a,b)=>b.time.localeCompare(a.time)).map(({time,record,synced,type,receipt})=>
      '<details class="journal-entry"><summary><strong>'+esc(record.crop)+'</strong> · '+esc(record.village)+' <span>'+esc(synced?'Shared':'Queued')+'</span></summary><small>'+esc(stamp(time))+' · '+esc(type==='civic'?'Water observation':type==='harvest'?'Harvest record':'Field question')+'</small><p>'+esc(record.question)+'</p><p>'+esc(record.advice)+'</p>'+(receipt?'<small>Local harvest receipt · SHA-256</small><code class="receipt">'+esc(receipt)+'</code>':'')+(record.photo?'<img class="field-photo" src="'+esc(record.photo)+'" alt="Attached field observation">':'')+(record.advice?'<button class="inline-button" data-play="'+esc(record.id)+'">'+icon('volume',14)+' Replay</button>':'<small>Awaiting a connection for guidance.</small>')+'</details>'
    ).join('')||'<p class="hint">Saved questions, photos and observations will appear here, including while offline.</p>';
    body.querySelectorAll('[data-play]').forEach(b=>b.onclick=()=>{const r=rows.find(item=>item.id===b.dataset.play).record;speak(r.advice,r.language);});
  } else if (tab==='inbox') {
    const messages=await list('inbox');
    if(token!==generation||tab!==view)return;
    body.innerHTML=messages.sort((a,b)=>b.time.localeCompare(a.time)).map(m=>
      '<article class="journal-entry"><h3>'+esc(m.crop)+' · '+esc(m.lang==='mr'?'Marathi':'Hindi')+'</h3><small>'+esc(stamp(m.time))+' · Simulated SMS</small><p>'+esc(m.advice)+'</p><button class="outline" data-clip="'+esc(m.id)+'">'+icon('play',14)+'Play WhatsApp demo clip</button></article>'
    ).join('')||'<p class="hint">Finish a simulator call after hearing advice to receive its local SMS and audio preview.</p>';
    body.querySelectorAll('[data-clip]').forEach(b=>b.onclick=()=>{const m=messages.find(item=>item.id===b.dataset.clip);speak(m.advice,m.lang);});
  } else {
    const cached=await get('settings','advisories');
    if(token!==generation||tab!==view)return;
    const village=$('#field-village').value;
    const posts=(cached?.posts||[]).filter(p=>!p.village||p.village.toLowerCase()===village.toLowerCase());
    body.innerHTML=(updateError?'<p class="hint">'+esc(updateError)+'</p>':'')+(posts.map(p=>'<article class="journal-entry"><h3>'+esc(p.village||'Whole block')+'</h3><small>'+esc(stamp(p.updatedAt))+'</small><p>'+esc(p.text)+'</p></article>').join('')||'<p class="hint">No approved updates saved for this village.</p>');
  }
}
async function refreshUpdates(){
  if(!navigator.onLine || (await get('settings','pause-sync'))?.paused){updateError='Showing saved updates.';return;}
  try {const {posts}=await api('mobile/updates');await put('settings',{id:'advisories',posts});updateError='';}
  catch {updateError='Connection unavailable. Showing saved updates.';}
}
async function refreshField(){
  if(!active())return;
  try {await refreshUpdates();await paintJournal();}
  catch {message('The field journal needs browser storage. Allow storage and reload.');}
}
window.addEventListener('gramsetu-sync',()=>{if(active())paintJournal().catch(()=>{});});
window.addEventListener('offline',refreshField);
window.addEventListener('online',()=>{if(active())refreshDaily();refreshField();});
function showScreen(name,focus=false) {
  const assistant = $('#field-assistant');
  const previous = $('[data-app-screen]:not([hidden])')?.dataset.appScreen;
  if (previous === 'assistant' && name !== previous) {
    leaveVoiceClaim();
    assistant.replaceChildren();
  }
  if (name === 'assistant' && previous !== name) {
    questionVersion++;
    stopVoice();
    recording = null;
    $('#field-mic').disabled = false;
    $('#field-mic').textContent = 'Speak';
    void renderVoiceClaim(assistant);
  }
  for (const screen of document.querySelectorAll('[data-app-screen]')) screen.hidden=screen.dataset.appScreen!==name;
  for (const button of document.querySelectorAll('.phone-nav [data-screen]')) {
    if(button.dataset.screen===name)button.setAttribute('aria-current','page');
    else button.removeAttribute('aria-current');
  }
  $('.phone-scroll').scrollTop=0;
  if(focus)$(`[data-app-screen="${name}"] h2`)?.focus({preventScroll:true});
}
export function renderField() {
  clearInterval(clockTimer);
  generation++;view=sessionStorage.getItem('gramsetu-open-inbox')==='yes'?'inbox':'reports';sessionStorage.removeItem('gramsetu-open-inbox');photo='';photoBusy=false;currentAnswer=null;
  $('#content').innerHTML=`<section id="field-app" class="device-studio" aria-label="Mobile app simulator">
    <aside class="sim-controls">
      <div class="sim-symbol">${icon('mobile',24)}</div><h2>Device controls</h2>
      <fieldset class="size-picker"><legend>Display size</legend><div>
        <label><input type="radio" name="display-size" value="compact" checked>Compact</label>
        <label><input type="radio" name="display-size" value="large">Large</label></div></fieldset>
      <h3>Sync status</h3><p id="sync-count" class="sync-count" role="status"></p>
      <label class="sim-pause"><input type="checkbox" id="pause-sync"> Pause report sync</label>
      <button class="outline" id="field-sync">${icon('repeat',15)} Sync now</button>
      <p id="offline-ready" class="hint">Preparing offline access…</p>
    </aside>
    <div class="device-stage"><div class="handset" data-size="compact" aria-label="Simulated phone"><div class="phone-glass">
      <div class="phone-status"><time id="phone-time"></time><i class="phone-camera" aria-hidden="true"></i><span>${icon('signal',13)} <span id="phone-network"></span></span></div>
      <div class="phone-scroll">
        <section class="phone-page phone-home" data-app-screen="home">
          <div class="app-wordmark"><img src="/assets/mark.svg" alt="" width="26" height="26">GramSetu</div>
          <div class="farm-cover"><div><span>${icon('pin',14)} <b id="home-village"></b></span><h2 tabindex="-1">My field</h2><span id="home-crop"></span></div></div>
          <article class="daily-card"><h3>${icon('leaf',17)} Daily field guidance</h3><p id="daily-guidance" aria-live="polite">Loading saved guidance…</p></article>
          <button class="primary app-cta" data-screen="assistant">${icon('mic',18)} Talk to Voice Saathi ${icon('next',17)}</button>
          <button class="outline app-cta field-notebook-link" data-screen="notebook">${icon('note',18)} Ask a crop question ${icon('next',17)}</button>
          <details class="field-settings"><summary>${icon('settings',17)} Field settings ${icon('down',15)}</summary>
          <div class="helper-options"><label>Language<select id="field-lang"><option value="hi">Hindi · हिंदी</option><option value="mr">Marathi · मराठी</option></select></label>
          <label>Village<select id="field-village">${options(villages())}</select></label></div>
          <label id="crop-fields">Crop<select id="field-crop">${options(['Cotton','Wheat','Soybean','Rice','Maize'])}</select></label></details>
          <details id="crop-calendar" class="journal-entry"></details>
        </section>
        <section class="phone-page" data-app-screen="notebook" hidden><h2 tabindex="-1">Field notebook</h2>
          <label>Record type<select id="field-type"><option value="question">Crop question</option><option value="civic">Water observation</option><option value="harvest">Harvest record</option></select></label>
          <div id="scenario-fields"><label>Sample field conditions<select id="field-scenario"><option value="baseline">Typical day</option><option value="rain">After rainfall</option><option value="dry">Dry spell</option></select></label><small id="field-conditions"></small></div>
          <label id="harvest-amount" hidden>Harvest weight (kg)<input id="weight" type="number" min="0.01" max="1000000" step=".01" required></label>
          <label for="field-question" id="question-label">Your crop question</label><textarea id="field-question" rows="3" maxlength="1100"></textarea>
          <div id="field-examples" class="choices">${Object.entries(topics).map(([key,label])=>'<button class="reply" data-example="'+key+'">'+label+'</button>').join('')}</div>
          <label class="photo-label">Field photo (optional)<input type="file" id="field-photo" accept="image/jpeg,image/png,image/webp"></label><div id="photo-preview"></div>
          <div class="composer-actions"><button class="outline" id="field-mic">${icon('mic',16)} Speak</button><button class="primary" id="field-ask">${icon('audio',16)} Hear guidance</button></div>
          <div id="field-answer" aria-live="polite"></div><div class="field-share"><button class="outline" id="field-save">${icon('send',16)} Save & share with officer</button></div>
        </section>
        <section class="phone-page" data-app-screen="assistant" id="field-assistant" aria-label="Voice Saathi" hidden></section>
        <section class="phone-page" data-app-screen="activity" hidden><h2 tabindex="-1">Saved activity</h2>
          <label>Show<select id="journal-tab"><option value="reports">My reports</option><option value="inbox">Post-call messages</option><option value="updates">Village advisories</option></select></label><div id="journal"></div>
        </section>
      </div>
      <nav class="phone-nav" aria-label="Field app screens">
        <button data-screen="home">${icon('home',20)}Home</button><button data-screen="assistant">${icon('mic',20)}Voice Saathi</button><button data-screen="notebook">${icon('note',20)}Notebook</button><button data-screen="activity">${icon('book',20)}Activity</button>
      </nav><div class="phone-chin" aria-hidden="true"><i></i></div>
    </div></div></div></section>`;
  showScreen(view==='inbox'?'activity':'home');
  document.querySelectorAll('[data-screen]').forEach(button=>button.onclick=()=>showScreen(button.dataset.screen,true));
  document.querySelectorAll('[name="display-size"]').forEach(radio=>radio.onchange=()=>{$('.handset').dataset.size=radio.value;});
  const clock=$('#phone-time');
  const tick=()=>{clock.textContent=new Intl.DateTimeFormat('en-IN',{hour:'numeric',minute:'2-digit',hour12:false}).format(new Date());};
  tick();clockTimer=setInterval(tick,30000);
  $('#journal-tab').value=view;setupType();conditions();paintCalendar();
  const ready=$('#offline-ready');
  if ('serviceWorker' in navigator) navigator.serviceWorker.ready.then(()=>{ready.textContent='Offline ready. Read saved advice or queue a question for your next connection.';});
  else ready.textContent='Offline reopening requires a browser with service worker support on localhost or HTTPS.';
  $('#field-lang').onchange=()=>{paintCalendar();refreshDaily();stopVoice();recording=null;$('#field-mic').textContent='Speak';invalidateAnswer();};
  $('#field-type').onchange=()=>{setupType();$('#field-question').value='';};
  $('#field-crop').onchange=()=>{paintCalendar();refreshDaily();invalidateAnswer();};$('#field-scenario').onchange=conditions;
  $('#field-village').onchange=()=>{paintCalendar();conditions();paintJournal().catch(()=>{});};
  $('#field-question').oninput=invalidateAnswer;
  $('#field-ask').onclick=answerQuery;$('#field-mic').onclick=mic;$('#field-save').onclick=saveRecord;
  document.querySelectorAll('[data-example]').forEach(b=>b.onclick=()=>{invalidateAnswer();const lang=$('#field-lang').value;const key=b.dataset.example;$('#field-question').value=key==='water'?(lang==='hi'?'पानी कब दें?':'पाणी कधी द्यावे?'):examples[lang][key];});
  $('#field-photo').onchange=async e=>{
    const token=++photoVersion;photoBusy=true;$('#field-save').disabled=true;
    try {
      const image=await cropPhoto(e.target.files[0]);
      if(token!==photoVersion)return;
      photo=image;$('#photo-preview').innerHTML=image?'<img class="field-photo" src="'+esc(image)+'" alt="Photo for officer review"><p class="hint">Attached for officer review.</p>':'';
    } catch(err){if(token===photoVersion){photo='';e.target.value='';$('#photo-preview').replaceChildren();message(err.message);}}
    finally {if(token===photoVersion){photoBusy=false;$('#field-save').disabled=false;}}
  };
  $('#pause-sync').onchange=async e=>{try{await setPaused(e.target.checked);if(!e.target.checked)await syncReports();await refreshField();}catch(err){message(err.message);}};
  $('#field-sync').onclick=async()=>{try{if(!navigator.onLine){message('Waiting for a network connection.');return;}await setPaused(false);await syncReports();await refreshField();message('Field reports are up to date.');}catch(err){message(err.message);}};
  $('#journal-tab').onchange=e=>{view=e.target.value;refreshField();};
  refreshField();
  syncReports().catch(()=>{});
}

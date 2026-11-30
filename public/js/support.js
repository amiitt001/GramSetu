import {mountVillageReadings} from './village-readings.js';
import {cropPhoto} from './photo.js';
import {icon,esc,$,message,fieldHints,virtualPhone} from './ui.js';
import {api,makeId} from './store.js';
import {listen,speak,stopVoice,getVoiceStatus} from './voice.js';
const greetingTime=new Date();
const chatTime=value=>new Intl.DateTimeFormat('en-IN',{hour:'numeric',minute:'2-digit'}).format(value);
const langName=l=>l==='mr'?'Marathi':'Hindi';
const languageOptions=l=>'<option value="hi" '+(l==='hi'?'selected':'')+'>Hindi · हिंदी</option><option value="mr" '+(l==='mr'?'selected':'')+'>Marathi · मराठी</option>';
const today=time=>new Intl.DateTimeFormat('en-IN',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}).format(new Date(time));
const samples={hi:'मेरे कपास के पत्ते तीन दिन से पीले पड़ रहे हैं और मुड़ रहे हैं। पत्तों के नीचे छोटे सफेद कीड़े हैं।',mr:'माझ्या कपाशीची पाने तीन दिवसांपासून पिवळी पडत आहेत आणि वाकडी होत आहेत. पानाखाली छोटे पांढरे किडे आहेत.'};
let helperPhoto='', helperPhotoBusy=false, helperPhotoToken=0;
let helperLang='hi',helperState={stage:'problem',choices:[]},chat=[],draft='',village='',helperId=makeId(),helperPosting=false,pendingHelper=null,helperConsent=false;
let staffRole='',risks=[],entries=[],cases=[],loadError='',loading=true,filters={status:'',village:'',crop:'',symptom:''};
let editor={id:null,type:'note',text:'',village:'',lang:'hi'},review=false,postBusy=false;
let capture=null,playing=null,visit=0,refreshTimer=0;
function cancelDictation() {
  if (!capture) return;
  stopVoice();
  capture.reset();
  capture = null;
}
export function leaveSupport() {
  visit++;
  clearInterval(refreshTimer);
  cancelDictation();
  playing = null;
}
async function bindDictation(input, button, getLanguage, workspace) {
  button.disabled = true;
  const {wispr, bhashini} = await getVoiceStatus();
  if (!button.isConnected) return;
  const idleLabel = wispr ? 'Dictate with Flow' : bhashini ? 'Dictate with Bhashini' : 'Browser mic';
  const hint = document.querySelector('.flow-help span');
  if (hint) hint.textContent = wispr
    ? 'Record up to 29 seconds. Finish dictation to send the audio to Wispr Flow, then edit the transcript.'
    : 'Flow API key required for in-app Flow dictation. You can use the mic here or dictate into the field with your installed Flow shortcut.';
  function reset() {
    button.innerHTML = icon('mic', 18) + (workspace==='helper'?'':idleLabel);
    button.setAttribute('aria-label',idleLabel);button.title=idleLabel;
    button.disabled = false;
  }
  reset();
  button.onclick = () => {
    if (capture) {
      capture.finish();
      return;
    }
    stopVoice();
    playing = null;
    button.innerHTML = icon('mic', 18) + (workspace==='helper'?'':'Opening microphone…');
    button.disabled = true;
    const finish = listen(getLanguage(), {
      onState(state) {
        if (state === 'idle') return reset();
        button.disabled = state === 'processing';
        button.setAttribute('aria-label',state==='listening'?'Finish dictation':state==='processing'?'Transcribing':'Opening microphone');
        if(workspace==='helper'){button.innerHTML=icon(state==='listening'?'stop':'mic',18);return;}
        button.innerHTML = state === 'listening'
          ? icon('stop', 15) + 'Finish dictation'
          : icon('audio', 15) + 'Transcribing…';
      },
      onError(error) {
        capture = null;
        reset();
        message(error);
      },
      onResult(text) {
        capture = null;
        reset();
        if (!input.isConnected) return;
        const value = [input.value.trimEnd(), text].filter(Boolean).join(' ');
        input.value = value;
        input.dispatchEvent(new Event('input'));
        input.focus();
      }
    }, wispr ? workspace : null);
    capture = {finish, reset};
  };
}
const head=(i,t,right='')=>'<div class="card-heading"><span class="heading-icon">'+icon(i)+'</span><h2>'+t+'</h2>'+right+'</div>';
async function refresh(token,draw){
  try{const helper=Boolean($('#helper-panel'));const state=await api(helper?'whatsapp/updates':'district/state');if(token!==visit)return;if(!helper){cases=state.cases;risks=state.risks;}entries=state.posts;loadError='';}catch(e){if(token!==visit)return;if(e.status===401 && $('#officer-panel')){renderOfficer();return;}loadError=e.message;}
  loading=false;draw();
}
function entriesReadout(shared){
  const list=shared?entries.filter(e=>e.status==='approved'):entries;
  if(loading&&!list.length)return '<p class="hint">Loading entries…</p>';
  if(loadError)return '<p class="hint">'+esc(loadError)+'</p><button class="inline-button refresh-data">Try again</button>';
  if(!list.length)return '<p class="hint">'+(shared?'Approved field notes and block advisories will appear here.':'Saved drafts and approved entries will appear here.')+'</p>';
  return list.map(e=>'<article class="entry"><div class="entry-meta"><strong>'+esc(e.type==='note'?'Field note':'Block advisory')+'</strong><span class="tag">'+(e.status==='approved'?'Approved':'Draft')+'</span></div><p>'+esc(e.text)+'</p><small>'+esc(e.village||'Whole block')+' · '+esc(today(e.updatedAt))+(e.delivery?' · '+esc(e.delivery.toUpperCase())+(e.status==='approved'?' broadcast simulated':' broadcast planned'):'')+'</small>'+(!shared&&e.status==='draft'?'<button class="inline-button edit-entry" data-id="'+esc(e.id)+'">Edit draft</button>':'')+'</article>').join('');
}
function bindPlay(){
  document.querySelectorAll('.play-msg').forEach(b=>b.onclick=async()=>{
    cancelDictation();
    if(playing===b){stopVoice();playing=null;b.innerHTML=icon('play',15)+' Play audio';return;}
    if(playing)playing.innerHTML=icon('play',15)+' Play audio';
    playing=b;const m=chat[Number(b.dataset.index)];await speak(m.text,m.lang,s=>{
      if(playing!==b)return;
      if(s==='unavailable')message('Unable to play audio on this device.');
      b.innerHTML=icon(s==='speaking'?'stop':'play',15)+(s==='speaking'?' Stop audio':' Play audio');
    });
    if(playing===b)playing=null;
  });
}
function chatBubbles(){
  const greeting=helperLang==='hi'?'नमस्ते। कौन सी फसल है, और आपको क्या दिख रहा है?':'नमस्कार. कोणते पीक आहे आणि तुम्हाला काय दिसत आहे?';
  const bubble=(m,i)=>`<div class="bubble ${m.who}" aria-label="${m.who==='agent'?'GramSetu':'You'}">
    ${m.photo?`<img class="sent-photo" src="${esc(m.photo)}" alt="Your attached field photo">`:''}
    <p lang="${esc(m.lang)}">${esc(m.text)}</p>
    ${m.who==='agent' && i>=0?`<button class="play-msg" data-index="${i}">${icon('play',15)} Play audio</button>`:''}
    <small class="wa-time">${esc(chatTime(m.at))}${m.who==='farmer'?icon('check',12):''}</small></div>`;
  const rows=[{who:'agent',text:greeting,lang:helperLang,at:greetingTime},...chat];
  return rows.map((m,index)=>{
    const day=new Date(m.at);
    const label=day.toDateString()===new Date().toDateString()?'Today':day.toLocaleDateString('en-IN',{month:'short',day:'numeric'});
    const divider=!index || new Date(rows[index-1].at).toDateString()!==day.toDateString()?`<small class="wa-day">${esc(label)}</small>`:'';
    return divider+bubble(m,index-1);
  }).join('');
}
function paintChat(){
  $('#chat-log').innerHTML=chatBubbles();
  $('#wa-preview').textContent=chat.at(-1)?.text || (helperLang==='hi'?'कौन सी फसल है?':'कोणते पीक आहे?');
  $('#wa-preview-time').textContent=chatTime(chat.at(-1)?.at || greetingTime);$('#chat-log').scrollTop=$('#chat-log').scrollHeight;bindPlay();
}
async function sendHelper(){
  const text=draft.trim();
  if ((!text&&!helperPhoto)||!helperConsent||helperPosting||helperPhotoBusy)return;
  helperPosting=true;cancelDictation();stopVoice();playing=null;updateHelperTools();
  const input={conversationId:helperId,text,language:helperLang,village:village.trim(),photo:helperPhoto,consent:helperConsent};
  if(!pendingHelper || JSON.stringify(input)!==pendingHelper.content)pendingHelper={id:makeId(),content:JSON.stringify(input)};
  try{
    const reply=await api('whatsapp/messages','POST',{...input,messageId:pendingHelper.id});
    helperState=reply;
    const at=Date.now();
    chat.push({who:'farmer',lang:input.language,text,photo:input.photo,at},{who:'agent',lang:reply.language,text:reply.text,at});
    draft='';helperPhoto='';pendingHelper=null;
    if($('#helper-panel')){$('#chat-draft').value='';$('#helper-preview').replaceChildren();$('#helper-photo').value='';paintChat();}
  }catch(e){message(e.message);}finally{helperPosting=false;updateHelperTools();}
}
function updateHelperTools(){
  if(!$('#helper-panel'))return;
  $('#wa-send-status').textContent=helperPosting?'Sending…':'';
  $('#send-chat').disabled=(!draft.trim()&&!helperPhoto)||!helperConsent||helperPosting||helperPhotoBusy;
  for(const id of ['chat-draft','helper-photo','helper-lang','helper-village','sample-chat','chat-consent'])$('#'+id).disabled=helperPosting;
  const opts=helperState.stage==='problem'?[]:helperState.choices||[];
  $('#quick-chat').innerHTML=opts.map(c=>'<button class="reply" data-choice="'+esc(c.key)+'">'+esc(c.text)+'</button>').join('');
  document.querySelectorAll('[data-choice]').forEach(b=>b.onclick=()=>{draft=opts.find(c=>c.key===b.dataset.choice).text;$('#chat-draft').value=draft;updateHelperTools();$('#chat-draft').focus();});
}
export function renderHelper(){
  leaveSupport();const token=visit;loading=true;
  const avatar='<span class="wa-avatar"><img src="/assets/mark.svg" width="31" height="31" alt=""></span>';
  const phone=`<section class="wa-shell" id="helper-panel" aria-label="WhatsApp simulator">
    <aside class="wa-inbox" hidden>
      <div class="wa-brand">${icon('whatsapp',28)} WhatsApp</div>
      <h2>Chats</h2>
      <nav class="wa-threads" aria-label="Conversations">
        <button data-thread="helpline" aria-pressed="true">${avatar}<span><strong>GramSetu</strong><small id="wa-preview"></small></span><time id="wa-preview-time"></time></button>
        <button data-thread="updates" aria-pressed="false"><span class="wa-avatar updates">${icon('bell',22)}</span><span><strong>Block updates</strong><small>District advisories</small></span></button>
      </nav>
    </aside>
    <div class="wa-room">
      <header class="wa-contact"><button id="wa-back" aria-label="Back to chats" title="Back to chats">${icon('next',18)}</button><span id="wa-contact-icon">${avatar}</span><div><h2 id="wa-contact-name">GramSetu</h2><small id="wa-contact-sub">Crop helpline</small></div>
        <details id="wa-settings" class="wa-settings"><summary aria-label="Chat settings" title="Chat settings">${icon('settings',21)}</summary><div>
          <h3>Chat settings</h3><label>Reply language<select id="helper-lang">${languageOptions(helperLang)}</select></label>
          <label>Village (optional)<input id="helper-village" maxlength="100" placeholder="Village name" value="${esc(village)}"></label>
          ${fieldHints()}</div></details>
      </header>
      <div id="wa-chat" class="wa-chat">
        <div class="wa-backdrop"><div class="wa-pattern" aria-hidden="true">${Array.from({length:32},(_,i)=>icon(['sprout','chat','cotton','leaf','mic','pin','wind','whatsapp'][i%8],28)).join('')}</div>
          <div id="chat-log" role="log" aria-label="Messages"></div></div>
        <div class="wa-composer"><div class="wa-tools"><button id="sample-chat" class="wa-chip">${icon('sprout',14)} Use sample report</button><span id="wa-send-status" role="status"></span><div id="quick-chat" class="choices"></div></div>
          <div id="helper-preview"></div>
          <div class="wa-compose-row"><label class="wa-attach" title="Attach a field photo">${icon('clip',21)}<input id="helper-photo" aria-label="Attach a field photo" type="file" accept="image/jpeg,image/png,image/webp"></label>
            <textarea id="chat-draft" rows="1" aria-label="Message" maxlength="1200" placeholder="Type a message…">${esc(draft)}</textarea>
            <button id="helper-mic" class="wa-action" aria-label="Dictate message" title="Dictate message">${icon('mic',20)}</button>
            <button id="send-chat" class="wa-send" aria-label="Send message" title="Send message">${icon('send',18)}</button></div>
          <label class="wa-consent"><input type="checkbox" id="chat-consent"> Share my report and photo with district staff.</label>
        </div>
      </div>
      <section id="wa-updates" class="wa-feed" aria-label="Block updates" hidden><div id="shared-updates"></div></section>
    </div></section>`;
  $('#content').innerHTML=virtualPhone('WhatsApp',phone);
  $('#wa-back').onclick=()=>{
    cancelDictation();stopVoice();playing=null;
    $('#wa-settings').open=false;
    $('.wa-room').hidden=true;
    $('.wa-inbox').hidden=false;
    $('.wa-threads [aria-pressed="true"]').focus();
  };
  function openThread(thread){
    $('.wa-room').hidden=false;
    $('.wa-inbox').hidden=true;
    $('#wa-back').focus({preventScroll:true});
    const updates=thread==='updates';
    $('#wa-settings').open=false;$('#wa-settings').hidden=updates;
    $('#wa-chat').hidden=updates;$('#wa-updates').hidden=!updates;
    $('#wa-contact-name').textContent=updates?'Block updates':'GramSetu';
    $('#wa-contact-sub').textContent=updates?'District advisories':'Crop helpline';
    $('#wa-contact-icon').innerHTML=updates?'<span class="wa-avatar updates">'+icon('bell',22)+'</span>':avatar;
    document.querySelectorAll('[data-thread]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.thread===thread)));
    if(!updates)paintChat();
  }
  document.querySelectorAll('[data-thread]').forEach(b=>b.onclick=()=>openThread(b.dataset.thread));
  $('#wa-settings').addEventListener('keydown',e=>{if(e.key==='Escape'){$('#wa-settings').open=false;$('#wa-settings summary').focus();}});
  $('#chat-draft').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();sendHelper();}};
  $('#chat-consent').checked=helperConsent;$('#chat-consent').onchange=e=>{helperConsent=e.target.checked;updateHelperTools();};
  paintChat();updateHelperTools();
  $('#chat-draft').oninput=e=>{draft=e.target.value;updateHelperTools();};
  $('#helper-village').oninput=e=>{village=e.target.value;};
  $('#helper-lang').onchange=e=>{helperLang=e.target.value;helperState={stage:'problem',choices:[]};helperId=makeId();paintChat();updateHelperTools();};
  $('#sample-chat').onclick=()=>{helperState={stage:'problem',choices:[]};helperId=makeId();draft=samples[helperLang];$('#chat-draft').value=draft;updateHelperTools();$('#chat-draft').focus();};
  bindDictation($('#chat-draft'),$('#helper-mic'),()=>helperLang,'helper');
  const preview=()=>{$('#helper-preview').innerHTML=helperPhoto?'<button id="wa-remove" class="wa-chip">Remove photo</button><img class="field-photo" src="'+esc(helperPhoto)+'" alt="Attached field photo">':'';$('#wa-remove')?.addEventListener('click',()=>{helperPhoto='';$('#helper-photo').value='';preview();updateHelperTools();});};preview();
  $('#helper-photo').onchange=async e=>{
    const change=++helperPhotoToken;helperPhotoBusy=true;updateHelperTools();
    try{const image=await cropPhoto(e.target.files[0]);if(change===helperPhotoToken)helperPhoto=image;}
    catch(err){if(change===helperPhotoToken){helperPhoto='';e.target.value='';message(err.message);}}
    finally{if(change===helperPhotoToken){helperPhotoBusy=false;if($('#helper-preview'))preview();updateHelperTools();}}
  };
  $('#send-chat').onclick=sendHelper;
  const paint=()=>{if(!$('#shared-updates'))return;$('#shared-updates').innerHTML=entriesReadout(true);$('.refresh-data')?.addEventListener('click',()=>refresh(token,paint));};
  paint();refresh(token,paint);refreshTimer=setInterval(()=>refresh(token,paint),10000);
}
const statusLabel=s=>({callback:'Callback requested',advice:'Advice given',resolved:'Resolved'})[s]||s;
function picker(name,label,values){
  const opts=[...new Set(values.filter(Boolean))].sort();const val=filters[name];
  return '<label>'+label+'<select data-filter="'+name+'"><option value="">All '+label.toLowerCase()+'</option>'+opts.map(x=>'<option value="'+esc(x)+'" '+(x===val?'selected':'')+'>'+esc(name==='status'?statusLabel(x):x)+'</option>').join('')+'</select></label>';
}
function paintRegister(){
  if(!$('#register'))return;
  const rows=cases.filter(c=>(!filters.status||c.status===filters.status)&&(!filters.village||c.village===filters.village)&&(!filters.crop||c.crop===filters.crop)&&(!filters.symptom||c.symptoms.includes(filters.symptom)));
  const list=rows.map(c=>'<details class="case"><summary><span class="case-icon">'+icon(c.lossReport?'note':c.source==='field'?'sprout':c.source==='call'?'phone':'chat',17)+'</span><div><strong>'+esc(c.crop||'Unconfirmed crop')+(c.lossReport?' · '+esc(c.lossReport.referenceId):'')+'</strong><span>'+esc(c.village||'Village not recorded')+' · '+esc(langName(c.language))+'</span></div><span class="case-status '+esc(c.status)+'">'+esc(c.lossReport?'Crop-loss report':c.source==='field'?'Field report':statusLabel(c.status))+'</span>'+icon('down',15)+'</summary><div class="case-detail">'+(c.lossReport?'<p><b>Reference</b> '+esc(c.lossReport.referenceId)+' ('+(c.lossReport.readyToSubmit?'Ready for review':'Draft')+')</p><p><b>Damage cause</b> '+esc(c.lossReport.cause)+'</p><p><b>Affected area</b> '+esc(c.lossReport.area)+'</p><p><b>Date of damage</b> '+esc(c.lossReport.lossDate)+'</p>':'')+(c.harvest?'<p><b>Harvest weight</b> '+esc(c.harvest.weightKg)+' kg</p><small>Local harvest receipt · SHA-256</small><code class="receipt">'+esc(c.harvest.receipt)+'</code>':'')+(c.question?'<p><b>Report</b> '+esc(c.question)+'</p>':'')+(c.hasPhoto?'<img class="field-photo" loading="lazy" alt="Submitted field photo" src="/api/district/cases/'+encodeURIComponent(c.id)+'/photo">':'')+'<p><b>Symptoms</b> '+esc(c.symptoms.join(', ')||'Unconfirmed')+'</p>'+(c.duration?'<p><b>Duration</b> '+esc(c.duration)+'</p>':'')+(c.insects?'<p><b>Leaf inspection</b> '+esc(c.insects)+'</p>':'')+(c.advice?'<p><b>Advice</b> '+esc(c.advice)+'</p>':'')+(c.smsSummary?'<p><b>Post-call SMS preview</b> '+esc(c.smsSummary.text)+'</p>':'')+(c.phone?'<p><b>Callback line</b> '+esc(c.phone)+' (consent recorded)</p>':'')+'<small>'+esc(today(c.updatedAt))+'</small>'+(c.status==='callback'?'<button class="outline resolve" data-id="'+esc(c.id)+'">'+icon('check',15)+'Complete simulated callback</button>':'')+'</div></details>').join('');
  const openIds=new Set([...document.querySelectorAll('.case[open]')].map(el=>el.querySelector('.resolve')?.dataset.id||el.querySelector('summary').innerText));
  $('#register').innerHTML='<div class="filters">'+picker('village','Villages',cases.map(c=>c.village))+picker('crop','Crops',cases.map(c=>c.crop))+picker('symptom','Symptoms',cases.flatMap(c=>c.symptoms))+picker('status','Statuses',['callback','advice','resolved'])+'</div>'+(loadError?'<div class="empty">'+esc(loadError)+' <button class="inline-button refresh-data">Refresh cases</button></div>':loading&&!cases.length?'<div class="empty">Loading cases…</div>':list||'<div class="empty">'+icon('sprout',30)+'<h3>'+(cases.length?'No matching cases':'No cases yet')+'</h3><p>'+(cases.length?'Change a filter to see more cases.':'Complete a helpline call or send a helper report to add a case.')+'</p>'+(cases.length?'<button class="inline-button" id="clear-filters">Clear filters</button>':'<a href="#simulator">Open call simulator</a>')+'</div>');
  $('#case-count').textContent=rows.length+' '+(rows.length===1?'case':'cases');
  document.querySelectorAll('.case').forEach(el=>{if(openIds.has(el.querySelector('.resolve')?.dataset.id||el.querySelector('summary').innerText))el.open=true;});
  document.querySelectorAll('[data-filter]').forEach(el=>el.onchange=()=>{filters[el.dataset.filter]=el.value;paintRegister();});
  $('#clear-filters')?.addEventListener('click',()=>{filters={status:'',village:'',crop:'',symptom:''};paintRegister();});
  document.querySelectorAll('.resolve').forEach(b=>b.onclick=async()=>{b.disabled=true;try{await api('district/cases/'+encodeURIComponent(b.dataset.id),'PATCH',{status:'resolved'});await refresh(visit,paintOfficerData);message('Simulated callback completed.');}catch(e){message(e.message);b.disabled=false;}});
}
function paintEditor(){
  cancelDictation();
  const root=$('#editor');if(!root)return;
  if(review){
    root.innerHTML='<div class="preview-note"><span class="case-status">Ready for review</span><h3>'+esc(editor.type==='note'?'Field note':'Block advisory')+'</h3><small>'+esc(editor.village||'Whole block')+(editor.delivery?' · Simulated '+esc(editor.delivery.toUpperCase())+' broadcast':'')+'</small><p>'+esc(editor.text)+'</p></div><div class="composer-actions"><button id="edit-post" class="outline">Back to edit</button><button id="approve" class="primary">'+icon('check',16)+'Approve & share</button></div>';
    $('#edit-post').onclick=()=>{review=false;paintEditor();};$('#approve').onclick=()=>savePost('approved');return;
  }
  root.innerHTML='<div class="helper-options"><label>Entry type<select id="post-type"><option value="note">Field note</option><option value="advisory">Block advisory</option></select></label><label>Dictation language<select id="post-lang">'+languageOptions(editor.lang)+'</select></label></div><label>Village or block<input maxlength="120" id="post-village" placeholder="Whole block" value="'+esc(editor.village)+'"></label><label>Publication channel<select id="post-delivery"><option value="">Block updates</option><option value="sms">SMS broadcast · simulated</option><option value="whatsapp">WhatsApp broadcast · simulated</option><option value="voice">Voice broadcast · simulated</option></select></label><label for="post-text">Message</label><textarea maxlength="4000" rows="4" id="post-text" placeholder="Dictate or write your field observations…">'+esc(editor.text)+'</textarea>'+fieldHints()+'<div class="composer-actions"><button id="officer-mic" class="outline">'+icon('mic',15)+'Browser mic</button><button id="save-post" class="inline-button">Save draft</button><button id="review-post" class="primary">Review</button></div>';
  $('#post-type').value=editor.type;$('#post-type').onchange=e=>{editor.type=e.target.value;};
  $('#post-village').oninput=e=>{editor.village=e.target.value;};$('#post-lang').onchange=e=>{editor.lang=e.target.value;};
  $('#post-delivery').value=editor.delivery||'';$('#post-delivery').onchange=e=>{editor.delivery=e.target.value;};
  if(staffRole!=='officer')$('#review-post').hidden=true;
  const act=()=>{$('#save-post').disabled=$('#review-post').disabled=!editor.text.trim()||postBusy;};
  $('#post-text').oninput=e=>{editor.text=e.target.value;act();};act();
  bindDictation($('#post-text'),$('#officer-mic'),()=>editor.lang,'officer');
  $('#save-post').onclick=()=>savePost('draft');$('#review-post').onclick=()=>{cancelDictation();stopVoice();review=true;paintEditor();};
}
async function savePost(status){
  if(postBusy)return;cancelDictation();postBusy=true;editor.id ||= makeId();
  const panel=$('#editor');if(panel)panel.inert=true;
  try{await api('district/posts','POST',{...editor,status});editor={id:null,type:'note',text:'',village:'',lang:editor.lang};review=false;message(status==='approved'?'Approved and shared in Block updates.':'Draft saved to officer entries.');await refresh(visit,paintOfficerData);}
  catch(e){message(e.message);}finally{postBusy=false;if(panel)panel.inert=false;paintEditor();}
}
function paintOfficerData(){
  if(!$('#officer-panel'))return;
  const heatCell=n=>'<td class="signal-count signal-'+(n>=3?'high':n?'some':'none')+'">'+n+'</td>';
  $('#risk-list').innerHTML=risks.length?'<div class="risk-grid"><table><caption>Village report heatmap · last 7 days</caption><thead><tr><th>Village</th><th>Call</th><th>Chat</th><th>App</th><th>Leaf reports</th></tr></thead><tbody>'+
    risks.map((r,i)=>'<tr><th scope="row">'+esc(r.village)+'</th>'+['call','helper','field'].map(k=>heatCell(r.byChannel[k])).join('')+
      '<td>'+r.leafReports+(r.review?' <button class="inline-button" data-risk="'+i+'">Review cluster</button>':'')+'</td></tr>').join('')+
    '</tbody></table></div>':'<p class="hint">Village reports from the last seven days will appear here.</p>';
  document.querySelectorAll('[data-risk]').forEach(b=>b.onclick=()=>{
    if(editor.text.trim()){message('Save the current draft first.');return;}
    editor={type:'advisory',village:risks[Number(b.dataset.risk)].village,lang:'hi',delivery:'sms',text:'पिछले सात दिनों में पत्तों पर लक्षण की कई रिपोर्ट मिली हैं। कृपया पास के पौधों की जाँच करें और कृषि अधिकारी को सूचित करें।'};
    review=false;paintEditor();$('#post-text').focus();
  });
  paintRegister();$('#entries').innerHTML=entriesReadout(false);
  document.querySelectorAll('.edit-entry').forEach(b=>b.onclick=()=>{const p=entries.find(e=>e.id===b.dataset.id);if(editor.text.trim()&&editor.id!==p.id){message('Save the current draft before opening another.');return;}editor={...p,lang:editor.lang};review=false;paintEditor();$('#post-text').focus();});
  document.querySelectorAll('.refresh-data').forEach(b=>b.onclick=()=>refresh(visit,paintOfficerData));
}
export async function renderOfficer(){
  leaveSupport();const token=visit;loading=true;
  cases=[];entries=[];risks=[];staffRole='';
  $('#content').innerHTML='<p class="hint">Checking staff access…</p>';
  try{
    const session=await api('district/session');
    if(token!==visit)return;
    staffRole=session.role;
  }catch(error){
    if(token!==visit)return;
    if(error.status!==401){$('#content').innerHTML='<p class="hint">'+esc(error.message)+'</p><button id="retry-staff" class="outline">Retry</button>';$('#retry-staff').onclick=renderOfficer;return;}
    $('#content').innerHTML='<form class="workspace-card card staff-login" id="staff-login">'+head('desk','District staff sign-in')+
      '<label>Role<select name="role"><option value="officer">Agriculture officer</option><option value="kvk">KVK staff</option></select></label>'+
      '<label>Access key<input name="key" type="password" autocomplete="current-password" required></label>'+
      '<p class="hint">For the local demo, use the officer key from the server terminal.</p><p id="login-error" role="alert"></p><button class="primary">Sign in</button></form>';
    $('#staff-login').onsubmit=async e=>{e.preventDefault();const form=e.currentTarget;
      try{await api('district/session','POST',Object.fromEntries(new FormData(form)));if(token===visit)renderOfficer();}
      catch(err){if(token===visit)$('#login-error').textContent=err.message;}
    };return;
  }
  $('#content').innerHTML='<div id="officer-panel" class="workspace-grid"><div class="rail"><section class="workspace-card card">'+head('phonesmall','Case register','<span id="case-count" class="subtle-chip">Cases</span>')+'<div id="register"></div></section><section class="workspace-card card"><h2>Village risk this week</h2><p class="hint">Three leaf-symptom reports in seven days flag a village for field review.</p><div id="risk-list"></div></section><section id="village-readings"></section><section class="workspace-card card">'+head('book','Officer entries')+'<div id="entries"></div></section></div><section class="support-card card">'+head('note','Officer notebook','<button id="sign-out" class="inline-button">Sign out</button>')+'<div id="editor"></div></section></div>';
  $('#sign-out').onclick=async()=>{try{await api('district/session','DELETE');editor={type:'note',text:'',village:'',lang:'hi'};review=false;renderOfficer();}catch(e){message(e.message);}};
  mountVillageReadings($('#village-readings'), {onDraft:({village,text})=>{
    if(editor.text.trim()){message('Save your current draft before starting a village advisory.');return;}
    editor={id:null,type:'advisory',text,village,lang:'hi'};review=false;paintEditor();$('#post-text').focus();
  }});
  paintOfficerData();paintEditor();refresh(token,paintOfficerData);refreshTimer=setInterval(()=>refresh(token,paintOfficerData),10000);
}

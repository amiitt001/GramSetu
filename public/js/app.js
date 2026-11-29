import {icon, $, esc} from './ui.js';
import {renderVoiceClaim, leaveVoiceClaim} from './voice-claim.js';
import {renderSimulator, leaveSimulator} from './simulator.js';
import {renderHelper, renderOfficer, leaveSupport} from './support.js';
import {renderField, leaveField} from './field.js';
import {syncReports} from './field-storage.js';
import {stopVoice,setSpeechChannel} from './voice.js';
const tabs = {
  claim:{name:'Voice assistant',icon:'mic',title:'GramSetu Voice Saathi',local:'ग्रामसेतु आवाज़ सहायक',sub:'Talk naturally in Hindi, Punjabi, Odia, Bangla or Marathi. Advisories, crop health, mandi prices and crop-loss forms by voice.',tags:[['mic','Voice-first assistant'],['lang','5 Indian languages'],['check','Approved KB & officer log']]},
  simulator:{name:'Call simulator',icon:'phone',title:'Farmer helpline',local:'किसान हेल्पलाइन',sub:'Speak about your crop. Hear what to do next.',tags:[['lang','Hindi & Marathi'],['phonesmall','Basic phone friendly']]},
  helper:{name:'WhatsApp chatbot',icon:'chat',title:'WhatsApp simulator',local:'ग्राम सहायता',sub:'Message the GramSetu helpline in Hindi or Marathi.',tags:[['chat','WhatsApp-style demo'],['audio','Flow dictation']]},
  field:{name:'Mobile app',icon:'sprout',title:'Mobile app simulator',local:'खेत की डायरी',sub:'Try the farmer field app on a simulated phone.',tags:[['phonesmall','Offline notebook'],['volume','Spoken guidance']]},
  officer:{name:'District dashboard',icon:'desk',title:'District officer desk',local:'अधिकारी कक्ष',sub:'Follow up on farmer calls and share guidance from the field.',tags:[['pin','Village cases'],['note','Field advisories']]}
};
let current;
function route() {
  const hash=location.hash.slice(1);
  const key=Object.hasOwn(tabs,hash)?hash:'claim', tab=tabs[key];
  if(current && key!==current){leaveVoiceClaim();leaveSimulator();leaveSupport();leaveField();stopVoice();}
  current=key;
  $('#workspace').dataset.channel=key;
  setSpeechChannel({claim:'loss',simulator:'voice',helper:'whatsapp',field:'mobile',officer:'district'}[key]);
  document.title=tab.title+' | GramSetu';
  $('#nav').innerHTML=Object.entries(tabs).map(([id,t])=>'<a href="#'+id+'" '+(id===key?'aria-current="page"':'')+'>'+icon(t.icon,17)+esc(t.name)+'</a>').join('');
  $('#page-title').textContent=tab.title;$('#hero-sub').textContent=tab.sub;$('#hero-local').textContent=tab.local;
  $('#hero-tags').innerHTML=tab.tags.map(([i,t])=>'<span>'+icon(i,15)+esc(t)+'</span>').join('');
  if(key==='claim')renderVoiceClaim();else if(key==='simulator')renderSimulator();else if(key==='helper')renderHelper();else if(key==='field')renderField();else renderOfficer();
}
window.addEventListener('hashchange',route);
route();

if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(()=>{const label=$('#offline-ready');if(label)label.textContent='Offline setup failed. Reconnect and reload to retry.';});
syncReports().catch(()=>{});

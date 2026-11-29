import { LOSS_FORM_SCHEMA } from './loss-form.js';
import { get, put } from './field-storage.js';
import { cropPhoto } from './photo.js';
import { api, makeId } from './store.js';
import { $, esc, icon, message, waveform } from './ui.js';
import { getVoiceStatus, listen, speak, stopVoice } from './voice.js';

const VOICE_CONTROLS = [
  { label: 'दोबारा बोलो', text: 'dobara bolo' },
  { label: 'धीरे बोलो', text: 'dheere bolo' },
  { label: 'पीछे जाओ', text: 'peeche jao' },
  { label: 'रुको', text: 'ruko' },
  { label: 'भाषा बदलो', text: 'bhasha badlo' },
  { label: 'मदद', text: 'madad' },
];

const SPOKEN_ERRORS = {
  hi: {
    micDenied: 'माइक की अनुमति नहीं मिली। कृपया ब्राउज़र में माइक चालू करें।',
    micUnavailable: 'इस डिवाइस पर माइक उपलब्ध नहीं है। आप नीचे दिए गए विकल्प चुन सकते हैं।',
  },
  pa: {
    micDenied: 'ਮਾਈਕ ਦੀ ਇਜਾਜ਼ਤ ਨਹੀਂ ਮਿਲੀ। ਕਿਰਪਾ ਕਰਕੇ ਬ੍ਰਾਊਜ਼ਰ ਵਿੱਚ ਮਾਈਕ ਚਾਲੂ ਕਰੋ।',
    micUnavailable: 'ਇਸ ਡਿਵਾਈਸ ਤੇ ਮਾਈਕ ਉਪਲਬਧ ਨਹੀਂ ਹੈ। ਤੁਸੀਂ ਹੇਠਾਂ ਦਿੱਤੇ ਵਿਕਲਪ ਚੁਣ ਸਕਦੇ ਹੋ।',
  },
  or: {
    micDenied: 'ମାଇକ୍ ଅନୁମତି ମିଳିଲା ନାହିଁ। ଦୟାକରି ବ୍ରାଉଜରରେ ମାଇକ୍ ଚାଲୁ କରନ୍ତୁ।',
    micUnavailable: 'ଏହି ଡିଭାଇସରେ ମାଇକ୍ ଉପଲବ୍ଧ ନାହିଁ।',
  },
  bn: {
    micDenied: 'মাইকের অনুমতি পাওয়া যায়নি। দয়া করে ব্রাউজারে মাইক চালু করুন।',
    micUnavailable: 'এই ডিভাইসে মাইক পাওয়া যাচ্ছে না।',
  },
  mr: {
    micDenied: 'माइकची परवानगी मिळाली नाही. कृपया ब्राउझरमध्ये माइक सुरू करा.',
    micUnavailable: 'या डिव्हाइसवर माइक उपलब्ध नाही.',
  },
};

let session = null;
let reportId = makeId();
let log = [];
let autoSpeak = true;
let handsFree = true;
let unlocked = false;
let shareConsent = true;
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

const shown = () => Boolean($('#claim-panel'));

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
  stopAll();
  closeSocket();
}

async function speakPrompt(text, rate = 0.95, { autoListenAfter = false } = {}) {
  if (!autoSpeak || !text || !shown()) return;
  const version = epoch;
  let spoke = false;
  await speak(text, session?.lang || 'hi', state => {
    if (version !== epoch || !shown()) return;
    if (state === 'speaking') spoke = true;
    voiceState = state === 'unavailable' ? 'idle' : state;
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
  box.classList.toggle('is-listening', voiceState === 'listening');
  box.classList.toggle('is-speaking', voiceState === 'speaking');
  box.classList.toggle('is-processing', voiceState === 'processing');

  const statusEl = $('#claim-line-state');
  if (statusEl) {
    statusEl.textContent = ({
      listening: 'सुन रहा हूँ… / Listening',
      processing: 'समझ रहा हूँ… / Thinking',
      speaking: 'ग्रामसेतु बोल रहा है…',
    })[voiceState] || (session.ended ? 'बात पूरी हुई' : unlocked ? 'बोलने के लिए तैयार' : 'शुरू करने के लिए दबाएँ');
  }
  const micBtn = $('#claim-mic');
  if (micBtn) {
    micBtn.disabled = voiceState === 'processing' || busy;
    const micLabel = $('#claim-mic-label');
    if (micLabel) {
      micLabel.textContent = !unlocked
        ? 'बोलकर बात शुरू करने के लिए माइक दबाएँ'
        : voiceState === 'listening'
          ? 'सुन रहा हूँ… बोलिए'
          : voiceState === 'processing'
            ? 'आवाज़ समझ रहा हूँ…'
            : session.ended
              ? 'नई बात शुरू करने के लिए माइक दबाएँ'
              : 'माइक दबाएँ या बोलें';
    }
  }
}

async function warmOfflineCache() {
  try {
    const cache = await api('assistant/offline-cache');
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
  reportId = makeId();
  submittedReport = null;
  draftInput = '';
  try {
    const res = await api('assistant/start', 'POST', {});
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
  if (speakNow || unlocked) {
    await speakPrompt(session.spokenText, session.speechRate || 0.95, { autoListenAfter: true });
  }
}

async function sendTurnRequest(payload) {
  if (navigator.onLine) {
    try {
      const ws = await ensureSocket();
      return await new Promise((resolve, reject) => {
        socketWaiter = { resolve, reject };
        ws.send(JSON.stringify(payload));
      });
    } catch {
      // Fallback to HTTP REST when WebSocket isn't active.
    }
  }
  return api('assistant/turn', 'POST', payload);
}

async function handleTurn({ text = '', silence = false, photo = '' } = {}) {
  if (busy) return;
  unlocked = true;
  if (session?.ended && !silence) {
    await startConversation({ speakNow: true });
    if (!text && !photo) return;
  }
  if (!session) await startConversation();

  stopAll();
  busy = true;
  if (text.trim()) log.push({ who: 'Farmer', text: text.trim(), lang: session.lang });
  else if (photo) log.push({ who: 'Farmer', text: '[खेत की फोटो भेजी]', lang: session.lang });
  else if (silence) log.push({ who: 'System', text: '[Silence detected]', lang: session.lang });
  draw();

  try {
    const res = await sendTurnRequest({
      session,
      text,
      silence,
      photo,
      reportId,
      shareConsent,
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
  } catch {
    const cached = await get('settings', 'assistant-cache').catch(() => null);
    const activeLang = session?.lang || 'hi';
    const crop = detectOfflineCrop(text);
    const points = cached?.cache?.advisories?.[crop]?.[activeLang] ||
      cached?.cache?.advisories?.Wheat?.[activeLang] ||
      ['गेहूँ में जड़ के पास मिट्टी हाथ से जाँचिए।', 'हर हफ़्ते कुछ पौधों के पत्ते पलटकर जाँच कीजिए।'];
    const note = cached?.cache?.fallbackNote?.[activeLang] || cached?.cache?.fallbackNote?.hi ||
      'अभी नेटवर्क नहीं है, मैं पहले से सहेजी हुई सलाह सुना रहा हूँ।';
    const offlineMsg = `${note} ${points.slice(0, 2).join(' ')}`;
    session = {
      ...session,
      spokenText: offlineMsg,
      lastSpoken: offlineMsg,
      toolCalls: [{ tool: 'offline_cache', kbVerified: true }],
    };
  } finally {
    busy = false;
  }

  log.push({ who: 'GramSetu', text: session.spokenText, lang: session.lang });
  draftInput = '';
  draw();
  if (session.stage !== 'paused') {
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
  }, status.wispr ? 'claim' : null);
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
  if (firstTap && session) {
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

  const rows = LOSS_FORM_SCHEMA.fields.map(field => {
    const val = fields[field.key];
    const display = field.key === 'photo' && val
      ? (val.value === 'attached' ? 'Photo attached' : 'No photo')
      : (val?.[langKey] || val?.hi || val?.value || '');
    const isAsking = fs?.stage === 'collecting' && fs?.askingField === field.key;
    const isUpdated = (fs?.lastUpdatedFields || []).includes(field.key);
    return `<div class="claim-field ${val ? 'is-filled' : ''} ${isAsking ? 'is-asking' : ''} ${isUpdated ? 'is-updated' : ''}">
      <div class="claim-field-head">
        <span class="claim-field-label">${esc(field.label[langKey] || field.label.hi)}</span>
        <small>${esc(field.label.en)}</small>
        <span class="claim-field-state">${val ? icon('check', 14) : isAsking ? icon('mic', 14) : ''}</span>
      </div>
      <div class="claim-field-value">
        ${display ? `<strong>${esc(display)}</strong>` : `<span class="claim-placeholder">${isAsking ? 'सुन रहा हूँ…' : 'बाकी'}</span>`}
      </div>
      ${field.key === 'photo' && val?.dataUrl ? `<img class="field-photo" src="${esc(val.dataUrl)}" alt="Attached crop photo">` : ''}
    </div>`;
  }).join('');

  const completion = submittedReport ? `
    <div class="claim-receipt">
      <h3>Submitted crop-loss receipt · ${esc(submittedReport.referenceId)}</h3>
      <p>${esc(submittedReport.smsCopy)}</p>
      <div class="composer-actions">
        <a href="#officer" class="primary">${icon('desk', 15)} Open District Dashboard</a>
      </div>
    </div>
  ` : '';

  return `
    <section class="card claim-form-card" aria-label="Live voice form">
      <div class="card-heading">
        <span class="heading-icon">${icon('note')}</span>
        <div>
          <h2>${esc(LOSS_FORM_SCHEMA.title[langKey] || LOSS_FORM_SCHEMA.title.hi)}</h2>
          <small>${filledRequired} of ${requiredFields.length} required fields filled by voice</small>
        </div>
        <span class="subtle-chip">${submittedReport ? 'Logged' : fs?.stage === 'confirm' ? 'Read-back' : 'Live fill'}</span>
      </div>
      <div class="claim-progress"><div class="claim-progress-bar" style="width:${Math.round((filledRequired / requiredFields.length) * 100)}%"></div></div>
      <div class="claim-fields">${rows}</div>
      ${completion}
    </section>
  `;
}

function draw() {
  if (!$('#content') || !session) return;
  const opts = (session.options || []).slice(0, 4);
  const tools = (session.toolCalls || []).map(t => t.tool).filter(Boolean);
  const inForm = session.stage === 'form_fill';
  const fs = session.formSession;

  const quickSpeakSamples = inForm
    ? (fs?.stage === 'confirm'
        ? [
            { label: 'हाँ, यह सही है', text: 'Haan' },
            { label: 'गाँव सोनगाँव कर दो', text: 'Gaanv Songaon kar do' },
          ]
        : fs?.askingField === 'photo'
          ? [{ label: 'फोटो नहीं है', text: 'Photo nahi' }]
          : fs?.askingField === 'village'
            ? [{ label: 'खेड', text: 'Khed' }, { label: 'सोनगाँव', text: 'Songaon' }]
            : fs?.askingField === 'area'
              ? [{ label: '2 एकड़', text: '2 acre' }]
              : [{ label: 'कल की बारिश से मेरे गेहूँ की फसल खराब हो गई', text: 'Kal ki barish se mere gehoon ki fasal kharab ho gayi' }])
    : opts.map(o => ({ label: o.label, text: o.utterance }));

  $('#content').innerHTML = `
    <div id="claim-panel" class="workspace-grid claim-grid">
      <section class="card claim-stage" id="claim-voice-stage">
        <div class="card-heading">
          <span class="heading-icon">${icon('mic')}</span>
          <div>
            <h2>ग्रामसेतु आवाज़ साथी · Voice Saathi</h2>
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
              <span>Auto-listen</span>
              <input type="checkbox" id="claim-handsfree" ${handsFree ? 'checked' : ''}>
              <span class="switch"></span>
            </label>
            <label class="noise claim-speak-toggle">
              <span>Speak</span>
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
          ${!unlocked ? `
            <button type="button" id="claim-unlock" class="primary claim-unlock-btn">
              ${icon('mic', 22)} बोलकर शुरू करें · Tap once to start talking
            </button>
          ` : ''}
          <button type="button" id="claim-mic" class="claim-mic-btn" ${busy ? 'disabled' : ''}>
            <span class="claim-mic-pulse" aria-hidden="true"></span>
            ${icon('mic', 28)}
          </button>
          <strong id="claim-mic-label"></strong>
          <div class="claim-mic-actions">
            <button type="button" class="inline-button" id="claim-replay">${icon('volume', 15)} दोबारा सुनें</button>
            <button type="button" class="inline-button" id="claim-silence">${icon('clock', 15)} Test silence</button>
            <button type="button" class="inline-button" id="claim-reset">${icon('repeat', 15)} नई बात</button>
          </div>
        </div>

        ${quickSpeakSamples.length ? `
          <div class="responses">
            <div class="controls-label">Speak one of these (or tap to simulate voice)</div>
            <div class="choices">
              ${quickSpeakSamples.map((s, idx) => `<button type="button" class="reply claim-sample" data-sample="${idx}" lang="${esc(session.lang)}">${icon('mic', 13)} “${esc(s.label)}”</button>`).join('')}
            </div>
          </div>
        ` : ''}

        <div class="responses">
          <div class="controls-label">Voice control commands</div>
          <div class="choices">
            ${VOICE_CONTROLS.map((c, idx) => `<button type="button" class="reply claim-ctrl" data-ctrl="${idx}">${esc(c.label)}</button>`).join('')}
          </div>
        </div>

        <div class="claim-photo-bar">
          <label class="claim-photo-btn">
            ${icon('clip', 16)} खेत की फोटो भेजें / Send crop photo
            <input type="file" id="claim-photo-input" accept="image/jpeg,image/png,image/webp" ${photoBusy ? 'disabled' : ''}>
          </label>
        </div>

        <details class="claim-fallback">
          <summary>Microphone unavailable? Simulate spoken reply</summary>
          <form id="claim-text-form" class="claim-text-form">
            <input id="claim-text-input" type="text" maxlength="1200" value="${esc(draftInput)}" placeholder="Type what the farmer spoke…">
            <button type="submit" class="primary" ${busy ? 'disabled' : ''}>${icon('send', 15)} Speak</button>
          </form>
        </details>

        <label class="consent-line claim-consent">
          <input type="checkbox" id="claim-consent" ${shareConsent ? 'checked' : ''}>
          <span>Allow GramSetu to save my crop-loss report for District Officer / KVK review after spoken confirmation.</span>
        </label>
      </section>

      <div class="rail">
        ${liveFormPanel()}

        <section class="card workspace-card">
          <div class="card-heading">
            <span class="heading-icon">${icon('sprout')}</span>
            <div>
              <h2>Voice capabilities &amp; tools</h2>
              <small>All doses come from the approved knowledge base</small>
            </div>
          </div>
          <p class="hint">Try saying: <em>"गेहूँ की आज की सलाह"</em>, <em>"कपास के पत्ते पीले और सफेद मक्खी है"</em>, <em>"कल की बारिश से मेरे गेहूँ की फसल खराब हो गई"</em>, or <em>"गेहूँ का मंडी भाव क्या है?"</em></p>
        </section>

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
  $('#claim-consent').onchange = e => {
    shareConsent = e.target.checked;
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
      const ctrl = VOICE_CONTROLS[Number(btn.dataset.ctrl)];
      if (ctrl) handleTurn({ text: ctrl.text });
    };
  });

  $('#claim-photo-input')?.addEventListener('change', async e => {
    const file = e.target.files?.[0];
    if (!file) return;
    photoBusy = true;
    draw();
    try {
      const dataUrl = await cropPhoto(file);
      photoBusy = false;
      await handleTurn({ photo: dataUrl });
    } catch (err) {
      photoBusy = false;
      message(err.message);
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

export function renderVoiceClaim() {
  getVoiceStatus().then(s => {
    voiceProvider = s.wispr ? 'Wispr Flow' : s.bhashini ? 'Bhashini' : 'Browser voice';
    if ($('#claim-provider')) {
      $('#claim-provider').innerHTML = icon('audio', 14) + esc(voiceProvider);
    }
  }).catch(() => {});

  if (!session) startConversation({ speakNow: false });
  else {
    draw();
    if (unlocked) void speakPrompt(session.spokenText, session.speechRate || 0.95, { autoListenAfter: false });
  }
}

const paths = {
  whatsapp:'<path d="M20.8 11.6a9 9 0 0 1-13.3 7.9L3 20.8l1.3-4.4a9 9 0 1 1 16.5-4.8Z"/><path d="M8.2 7c-.8.5-1.1 1.3-.6 2.7 1 2.8 3.3 5 6 5.7 1.1.3 2.1-.1 2.6-1l-2.4-1.5-.9.8a7.6 7.6 0 0 1-3.1-2.9l.8-.9-1.3-2.8Z"/>',
  clip:'<path d="m9 15 6.8-6.8a2 2 0 0 0-2.8-2.8L5.8 12.6a4 4 0 0 0 5.6 5.6l7.4-7.4"/>',
  settings:'<path d="M3 7h8m5 0h5M3 17h3m5 0h10"/><circle cx="13.5" cy="7" r="2.5"/><circle cx="8.5" cy="17" r="2.5"/>',
  home:'<path d="m3 10 9-7 9 7v10h-6v-6H9v6H3Z"/>',
  mobile:'<rect x="5.5" y="2" width="13" height="20" rx="3"/><path d="M10 5h4m-3 14h2"/>',
  bell:'<path d="M5 16c2-2 2-4 2-7a5 5 0 1 1 10 0c0 3 0 5 2 7l1 1H4Zm5 4a2 2 0 0 0 4 0"/>',
  phone:'<path d="m6 3 3 1 1 4-2 2a14 14 0 0 0 6 6l2-2 4 1 1 3c.4 2-1.4 3.5-3.2 3.1C9.2 19.4 4.6 14.8 2.9 6.2 2.6 4.4 4 2.6 6 3Z"/>',
  hang:'<path d="M3 16v-4c5-5.3 13-5.3 18 0v4l-5-1-.8-3a11 11 0 0 0-6.4 0L8 15Z"/>',
  chat:'<path d="M21 11a9 9 0 0 1-13 8l-5 2 1.5-5A9 9 0 1 1 21 11Z"/><path d="M8 9h8m-8 4h5"/>',
  desk:'<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M8 21h8m-4-4v4m-5-8 3-3 2 2 4-4"/>',
  lang:'<path d="M2 5h12M8 3v2m3 1c-1.5 5-4.7 8.5-8 10m2-8c1.3 3 3.5 5 6 6m2 7 4-11 4 11m-6.5-4h5"/>',
  dots:'<g fill="currentColor" stroke="none"><circle cx="6" cy="5" r="1.6"/><circle cx="12" cy="5" r="1.6"/><circle cx="18" cy="5" r="1.6"/><circle cx="6" cy="11.5" r="1.6"/><circle cx="12" cy="11.5" r="1.6"/><circle cx="18" cy="11.5" r="1.6"/><circle cx="6" cy="18" r="1.6"/><circle cx="12" cy="18" r="1.6"/><circle cx="18" cy="18" r="1.6"/></g>',
  volume:'<path d="M4 9h4l5-4v14l-5-4H4Zm12-1c2 2 2 6 0 8m3-11c4 4 4 10 0 14"/>',
  mute:'<path d="M4 9h4l5-4v14l-5-4H4Zm13 0 5 6m0-6-5 6"/>',
  audio:'<path d="M3 10v4m4-8v12m5-15v18m5-15v12m4-8v4"/>',
  route:'<circle cx="5" cy="6" r="2"/><circle cx="19" cy="18" r="2"/><path d="M8 6h7a3 3 0 0 1 0 6H9a3 3 0 0 0 0 6h7"/>',
  leaf:'<path d="M4 17C1 8 10 4 21 3c1 11-5 17-14 15m-4 3c2-5 7-9 12-12"/>',
  sprout:'<path d="M12 21v-8c0-5 4-8 10-8-.2 6-4 10-10 10M12 17C5 17 2 13 2 8c6 0 10 3 10 9Z"/>',
  pin:'<path d="M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 1 1 14 0Z"/><circle cx="12" cy="10" r="2.3"/>',
  mic:'<rect x="9" y="2" width="6" height="13" rx="3"/><path d="M5 11a7 7 0 0 0 14 0m-7 7v4m-4 0h8"/>',
  wind:'<path d="M3 8h12a3 3 0 1 0-3-3M2 12h17a3 3 0 1 1-2 5m-13-1h5a2.5 2.5 0 1 1-2 4"/>',
  signal:'<path d="M4 20v-3m5 3v-7m5 7V9m5 11V4" stroke-width="3"/>',
  check:'<path d="m5 12 4 4L19 6"/>', down:'<path d="m6 9 6 6 6-6"/>', next:'<path d="m9 5 7 7-7 7"/>',
  play:'<path d="m7 4 13 8-13 8Z"/>', stop:'<rect x="5" y="5" width="14" height="14" rx="1"/>',
  note:'<path d="M14 3H5v18h14V8Zm0 0v5h5M8 12h8m-8 4h6"/>',
  book:'<path d="M12 6c-3-2-6-2-10-1v14c4-1 7-1 10 1 3-2 6-2 10-1V5c-4-1-7-1-10 1Zm0 0v14"/>',
  send:'<path d="m2 11 19-8-7 18-3-8Z"/><path d="m11 13 10-10"/>',
  repeat:'<path d="M3 9a9 9 0 1 1 0 7m0-13v6h6"/>',
  info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-10v1"/>',clock:'<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
  phonesmall:'<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M9 5h6v6H9zm0 10h1m4 0h1m-6 3h1m4 0h1"/>',
  headphones:'<path d="M3 15v-3a9 9 0 0 1 18 0v3"/><rect x="3" y="12" width="4" height="8" rx="2"/><rect x="17" y="12" width="4" height="8" rx="2"/>',
  cotton:'<path d="M6 14C1 13 2 6 7 7c0-6 9-7 10-1 6-1 8 6 2 9M4 13c2 5 5 6 8 7-1-4-3-6-8-7Zm16 0c-1 4-4 6-8 7 1-4 4-6 8-7Zm-8 7v3"/>'
};
export const icon = (name, size=20) => '<svg aria-hidden="true" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">'+(paths[name]||'')+'</svg>';
export const esc = value => String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const $ = (s,root=document) => root.querySelector(s);
export function virtualPhone(app, screen) {
  return `<section class="device-stage channel-stage" aria-label="${esc(app)} virtual phone">
    <div class="handset channel-handset"><div class="phone-glass">
      <div class="phone-status"><strong>${esc(app)}</strong><i class="phone-camera" aria-hidden="true"></i>
        <span aria-hidden="true">${icon('signal',13)}<i class="device-battery"></i></span></div>
      ${screen}
      <div class="phone-chin" aria-hidden="true"><i></i></div>
    </div></div></section>`;
}

export function message(text) {
  const toast=$('#notice');toast.textContent=text;toast.classList.add('visible');
  clearTimeout(message.timer);message.timer=setTimeout(()=>toast.classList.remove('visible'),4500);
}
export function fieldHints() {
  return '<div class="flow-help">'+icon('audio',16)+'<span>Checking dictation availability…</span></div>';
}
export function waveform() {
  const heights = [3,4,3,5,7,5,4,7,10,18,10,6,10,22,42,58,32,17,11,13,24,39,54,33,22,14,11,17,28,40,24,15,10,7,10,18,11,6,4,5,3,4,3];
  return '<div class="wave" aria-hidden="true">'+heights.map((h,i)=>'<i style="--h:'+h+'px;--n:'+i+'"></i>').join('')+'</div>';
}

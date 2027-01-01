// "Put it on your home screen": opens the browser's own install window where there is one, and shows the two taps where there isn't.
const ua = navigator.userAgent, ios = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1), droid = /Android/.test(ua), phone = ios || droid;
const firefox = /Firefox/.test(ua), safari = !ios && /Safari/.test(ua) && !/Chrome|Chromium|Edg/.test(ua), root = document.documentElement;
const own = () => navigator.standalone || ['standalone', 'fullscreen', 'minimal-ui'].some(m => matchMedia(`(display-mode: ${m})`).matches);
let ready = null; if (own()) root.classList.add('installed');
addEventListener('beforeinstallprompt', e => { e.preventDefault(); ready = e; });
addEventListener('appinstalled', () => { ready = null; root.classList.add('installed'); shut(); });

const svg = d => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
const SHARE = svg('M12 15V3M8 7l4-4 4 4M7 10H5v11h14V10h-2'), PLUS = svg('M4 4h16v16H4zM12 8v8M8 12h8'), DOTS = svg('M12 5h.01M12 12h.01M12 19h.01'), HOME = svg('M12 3v11M8 10l4 4 4-4M4 17v4h16v-4');
export const installButton = () => `<button class="install paper" data-install>${HOME}<span>${phone ? 'Put it on your home screen' : 'Put it on your desktop'}</span></button>`;

function steps() {
  if (ios) return [[SHARE, 'Tap <b>Share</b> in your browser. In newer Safari it hides behind the three dots.'], [PLUS, 'Scroll down and tap <b>Add to Home Screen</b>.']];
  if (droid) return [[DOTS, 'Open your browser\'s <b>menu</b>.'], [PLUS, `Tap <b>${firefox ? 'Add app to Home screen' : 'Add to Home screen'}</b> or <b>Install</b>.`]];
  if (safari) return [[SHARE, 'Open the <b>File</b> menu at the top.'], [PLUS, 'Choose <b>Add to Dock</b>.']];
  if (firefox) return [[HOME, 'Firefox can\'t do this everywhere. Open this page in <b>Chrome</b> or <b>Edge</b>.'], [PLUS, 'Press this button again there.']];
  return [[HOME, 'Click the <b>install</b> icon at the right end of the address bar.'], [DOTS, 'Not there? Open the browser menu and look for <b>Install</b>.']];
}
let sheet = null;
function shut() { const s = sheet; sheet = null; if (s) { s.classList.remove('on'); setTimeout(() => s.remove(), 250); } }
function show() {
  shut(); sheet = document.createElement('div'); sheet.className = 'sheet'; sheet.setAttribute('role', 'dialog'); sheet.setAttribute('aria-label', 'How to install');
  sheet.innerHTML = `<div class="card paper"><img src="app/icon-192.png" alt="" width="76" height="76"><h2>${phone ? 'On your home screen' : 'On your desktop'}</h2><ol>${steps().map(([i, t]) => `<li>${i}<span>${t}</span></li>`).join('')}</ol><p>Then it opens like an app, full screen, and works offline.</p><button class="enamel sea"><span>Got it</span></button></div>`;
  sheet.addEventListener('click', e => { if (e.target === sheet || e.target.closest('button')) shut(); }); document.body.append(sheet); void sheet.offsetWidth; sheet.classList.add('on'); sheet.querySelector('button').focus({ preventScroll: true });
}
addEventListener('keydown', e => { if (e.key === 'Escape') shut(); });
addEventListener('click', async e => {
  if (!e.target.closest?.('[data-install]')) return; if (!ready) return show();
  const r = ready; ready = null; r.prompt(); const { outcome } = await r.userChoice.catch(() => ({})); if (outcome === 'accepted') root.classList.add('installed');
});

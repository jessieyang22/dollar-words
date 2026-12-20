// All game rules run on the server. This file only keeps the player's
// progress in localStorage, sends it with each request, and plays effects.
const load = (k, d) => { try { return JSON.parse(localStorage.getItem('dw_' + k)) ?? d } catch { return d } };
const save = (k, v) => localStorage.setItem('dw_' + k, JSON.stringify(v));
const today = () => new Date().toLocaleDateString('en-CA'); // YYYY-MM-DD, local time
if (!load('pid')) save('pid', crypto.randomUUID());

document.addEventListener('htmx:configRequest', e => {
  if (e.detail.verb !== 'post') return;
  e.detail.parameters.state = JSON.stringify({
    today: today(), found: load('found', []), solved: load('daily_' + today(), []),
    streak: load('streak', { n: 0, last: -1 }), pid: load('pid'), nick: load('nick', ''),
  });
});

document.addEventListener('dw-save', e => {
  for (const [k, v] of Object.entries(e.detail)) if (k !== 'elt') save(k, v);
  htmx.trigger(document.body, 'dw-refresh');
});

function toast(text) {
  const t = document.getElementById('toast');
  t.textContent = text; t.classList.add('show');
  clearTimeout(t._t); t._t = setTimeout(() => t.classList.remove('show'), 1800);
}
document.addEventListener('dw-toast', e => toast(e.detail.value));

document.addEventListener('dw-confetti', () => {
  const box = document.getElementById('confetti');
  for (let i = 0; i < 28; i++) {
    const s = document.createElement('i');
    s.textContent = ['$', '💵', '✨', '$'][i % 4];
    s.style.left = Math.random() * 100 + 'vw';
    s.style.animationDelay = Math.random() * 0.4 + 's';
    box.appendChild(s); setTimeout(() => s.remove(), 2000);
  }
});

document.addEventListener('dw-copy', async e => {
  try { await navigator.clipboard.writeText(e.detail.value); toast('Copied to clipboard') }
  catch { prompt('Copy this:', e.detail.value) }
});

htmx.onLoad(el => { const n = el.querySelector && el.querySelector('#nick'); if (n && !n.value) n.value = load('nick', '') });

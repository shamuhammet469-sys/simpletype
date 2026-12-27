// typemaster game logic shared by the node server (server.js) and the cloudflare worker (worker.js)
const WORDS = require('./words');
// code mode: each snippet becomes tokens (typed like words) plus where its lines start
const SNIPPETS = require('./code').map(src => {
  const words = [], breaks = [];
  for (const line of src.split('\n')) {
    if (!line.trim()) continue;
    const indent = Math.floor(line.match(/^ */)[0].length / 4);
    line.trim().split(/\s+/).forEach((w, k) => { words.push(w); breaks.push(k === 0 ? { n: indent } : null); });
  }
  return { words, breaks };
});

const COLORS = ['#e2b714', '#7ec8e3', '#ff7eb6', '#8bd450', '#c792ea', '#ff9e64', '#4fd6be', '#f7768e'];
const COUNTDOWN_MS = 3000;

function randomCode() {
  const A = 'ABCDEFGHJKLMNPQRSTUVWXYZ';
  let c = '';
  for (let i = 0; i < 4; i++) c += A[Math.floor(Math.random() * A.length)];
  return c;
}

function genWords(n, punctuation) {
  const out = [];
  let prev = '';
  let capNext = true;
  for (let i = 0; i < n; i++) {
    let w;
    do { w = WORDS[Math.floor(Math.random() * WORDS.length)]; } while (w === prev);
    prev = w;
    if (punctuation) {
      if (capNext) { w = w[0].toUpperCase() + w.slice(1); capNext = false; }
      const r = Math.random();
      if (i === n - 1) w += '.';
      else if (r < 0.08) { w += '.'; capNext = true; }
      else if (r < 0.16) w += ',';
      else if (r < 0.18) { w += '?'; capNext = true; }
    }
    out.push(w);
  }
  return out;
}

// whole snippets, picked at random, until we're near n tokens
function genCode(n) {
  const pool = SNIPPETS.slice().sort(() => Math.random() - 0.5);
  const fits = s => s.words.length <= n * 1.3;
  const first = pool.find(fits) || pool.reduce((a, b) => (b.words.length < a.words.length ? b : a));
  const words = [...first.words], breaks = [...first.breaks];
  for (const s of pool) {
    if (words.length >= n * 0.75) break;
    if (s === first || words.length + s.words.length > n * 1.3) continue;
    breaks.push({ n: s.breaks[0].n, gap: true }, ...s.breaks.slice(1));
    words.push(...s.words);
  }
  return { words, breaks };
}

// typing "rating" = the player's average wpm, reported by their browser
const cleanRating = r => { const x = Math.round(+r); return Number.isFinite(x) && x > 0 ? Math.min(x, 400) : 0; };

module.exports = { COLORS, COUNTDOWN_MS, randomCode, genWords, genCode, cleanRating };

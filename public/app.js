// typemaster client
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

let ws = null, myId = null, myName = '', wantRoom = null, room = null;
let words = [], breaks = null, typed = [], wi = 0, wordEls = [];
let raceActive = false, finished = false, spectating = false;
let startLocal = 0, keys = 0, correctKeys = 0, totalChars = 1;
let countdownTimer = null, statTimer = null, lastSentKey = '';
const ghosts = {}; // playerId -> {w, c}
let showGhosts = localStorage.getItem('tc_ghosts') !== '0'; // personal setting, saved in this browser

// ---------- ranks (codeforces style, but the "rating" is your wpm) ----------
const RANKS = [
  [140, 'legendary grandmaster', 'lgm'],
  [125, 'international grandmaster', 'gm'],
  [110, 'grandmaster', 'gm'],
  [100, 'international master', 'master'],
  [90, 'master', 'master'],
  [75, 'candidate master', 'cm'],
  [60, 'expert', 'expert'],
  [45, 'specialist', 'specialist'],
  [30, 'pupil', 'pupil'],
  [0, 'newbie', 'newbie'],
];
const rankOf = wpm => RANKS.find(r => (wpm || 0) >= r[0]);
// a name in its rank colour; legendary grandmasters get the special first letter
function rankName(name, wpm) {
  const [, title, cls] = rankOf(wpm);
  const n = String(name);
  const inner = cls === 'lgm' ? `<span class="first">${esc(n[0])}</span>${esc(n.slice(1))}` : esc(n);
  return `<span class="rk-${cls}" title="${title}${wpm ? ' · ' + wpm + ' wpm avg' : ''}">${inner}</span>`;
}
const rankTitle = wpm => { const [, title, cls] = rankOf(wpm); return `<span class="rk-${cls}">${title}</span>`; };

// your last 10 finished races, kept in this browser
function myRaces() { try { return JSON.parse(localStorage.getItem('tm_races')) || []; } catch (e) { return []; } }
function myRating() { const r = myRaces(); return r.length ? Math.round(r.reduce((a, b) => a + b, 0) / r.length) : 0; }
function showMyRank() {
  const r = myRating();
  $('myRank').innerHTML = r ? `your rank: ${rankTitle(r)} · ${r} wpm avg` : 'finish a race to get your rank';
}
showMyRank();

// ---------- home ----------
const params = new URLSearchParams(location.search);
$('nameInput').value = localStorage.getItem('tc_name') || '';
$('roomInput').value = params.get('room') || '';
($('nameInput').value ? $('roomInput') : $('nameInput')).focus();

$('joinBtn').onclick = enter;
['nameInput', 'roomInput'].forEach(id => $(id).addEventListener('keydown', e => { if (e.key === 'Enter') enter(); }));

function enter() {
  myName = $('nameInput').value.trim();
  if (!myName) { $('homeErr').textContent = 'type a name first'; $('nameInput').focus(); return; }
  localStorage.setItem('tc_name', myName);
  wantRoom = $('roomInput').value.trim().toUpperCase();
  connect();
}

// ---------- connection ----------
function connect() {
  ws = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws?room=' + encodeURIComponent(wantRoom || ''));
  ws.onopen = () => {
    $('disconnected').classList.add('hidden');
    send({ t: 'join', room: wantRoom, name: myName, rating: myRating() });
  };
  ws.onmessage = e => handle(JSON.parse(e.data));
  ws.onclose = () => {
    if (!myId) { $('homeErr').textContent = 'could not reach the server'; return; }
    $('disconnected').classList.remove('hidden');
    stopRace();
    setTimeout(connect, 1500);
  };
}
function send(m) { if (ws && ws.readyState === 1) ws.send(JSON.stringify(m)); }

function handle(m) {
  if (m.t === 'joined') {
    myId = m.you;
    wantRoom = m.code; // reconnects rejoin the same room
    history.replaceState(null, '', '?room=' + m.code);
    $('home').classList.add('hidden');
    $('room').classList.remove('hidden');
    $('roomInfo').classList.remove('hidden');
    $('copyLink').textContent = m.code;
  } else if (m.t === 'room') {
    room = m;
    renderRoom();
  } else if (m.t === 'race') {
    beginRace(m);
  } else if (m.t === 'progress') {
    ghosts[m.id] = { w: m.w, c: m.c };
    if (room) {
      const p = room.players.find(x => x.id === m.id);
      if (p) { p.pct = m.pct; p.wpm = m.wpm; }
      renderPlayers();
    }
    renderGhosts();
  }
}

// ---------- room UI ----------
const isHost = () => room && room.hostId === myId;

function renderRoom() {
  renderPlayers();
  renderSettings();
  const s = room.state;
  const host = isHost();
  $('startBtn').classList.toggle('hidden', !(host && (s === 'lobby' || s === 'results')));
  $('startBtn').textContent = s === 'results' ? 'next race' : 'start race';
  $('endBtn').classList.toggle('hidden', !(host && (s === 'racing' || s === 'countdown')));
  $('hint').textContent =
    (s === 'lobby' || s === 'results') ? (host ? 'share the room code, then press tab or start' : 'waiting for the host to start…') : '';

  if (s === 'results') {
    stopRace();
    $('typing').classList.add('hidden');
    renderResults();
  } else {
    $('results').classList.add('hidden');
    $('typing').classList.remove('hidden');
    if (s === 'lobby' && !words.length) {
      $('typing').classList.add('waiting');
      overlay(host ? 'press <kbd>tab</kbd> to start' : 'waiting for host…');
    }
  }
}

function renderSettings() {
  const st = room.settings;
  document.querySelectorAll('#wordsGroup button').forEach(b => b.classList.toggle('active', +b.dataset.words === st.words));
  document.querySelector('#punctGroup button').classList.toggle('active', st.punctuation);
  const code = st.mode === 'code';
  document.querySelectorAll('#modeGroup button').forEach(b => b.classList.toggle('active', b.dataset.mode === (code ? 'code' : 'words')));
  $('punctGroup').classList.toggle('hidden', code); // c++ already has all the punctuation you want
  $('punctSep').classList.toggle('hidden', code);
  $('wordsLabel').textContent = code ? 'length' : 'words';
  const locked = !isHost() || room.state === 'racing' || room.state === 'countdown';
  $('settings').classList.toggle('locked', locked);
}
document.querySelectorAll('#modeGroup button').forEach(b => b.onclick = () => { send({ t: 'settings', mode: b.dataset.mode }); b.blur(); });
document.querySelectorAll('#wordsGroup button').forEach(b => b.onclick = () => { send({ t: 'settings', words: +b.dataset.words }); b.blur(); });
const ghostBtn = $('ghostBtn');
ghostBtn.classList.toggle('active', showGhosts);
ghostBtn.onclick = () => {
  showGhosts = !showGhosts;
  localStorage.setItem('tc_ghosts', showGhosts ? '1' : '0');
  ghostBtn.classList.toggle('active', showGhosts);
  ghostBtn.blur();
  renderGhosts();
};
document.querySelector('#punctGroup button').onclick = e => { send({ t: 'settings', punctuation: !room.settings.punctuation }); e.target.blur(); };

function renderPlayers() {
  if (!room) return;
  const racing = room.state !== 'lobby';
  $('players').innerHTML = room.players.map(p => {
    const pct = racing && p.inRace ? (p.pct || 0) * 100 : 0;
    let right = '';
    if (p.finished) right = `<span class="place">#${p.place}</span><b>${p.wpm}</b> wpm`;
    else if (racing && p.inRace) right = `<b>${p.wpm || 0}</b> wpm`;
    else if (racing) right = 'watching';
    return `<div class="player ${racing && !p.inRace ? 'spectator' : ''}">
      <div class="pname">${rankName(p.name, p.rating)}${p.id === room.hostId ? '<span class="host">host</span>' : ''}${p.id === myId ? '<span class="you">you</span>' : ''}</div>
      <div class="track"><div class="fill" style="width:${pct}%;background:${p.color}"></div></div>
      <div class="pwpm">${right}</div>
    </div>`;
  }).join('');
}

function renderResults() {
  const ps = [...room.players].filter(p => p.inRace).sort((a, b) => {
    if (a.finished && b.finished) return a.place - b.place;
    if (a.finished !== b.finished) return a.finished ? -1 : 1;
    return (b.pct || 0) - (a.pct || 0);
  });
  $('results').innerHTML = `<h2>results</h2><table>
    <tr><th>#</th><th>name</th><th>perf</th><th>wpm</th><th>raw</th><th>acc</th><th>time</th></tr>
    ${ps.map(p => `<tr class="${p.id === myId ? 'me' : ''}">
      <td class="big">${p.finished ? p.place : '-'}</td>
      <td>${rankName(p.name, p.rating)}</td>
      <td class="perf">${p.finished ? rankTitle(p.wpm) : '-'}</td>
      <td class="big">${p.finished ? p.wpm : 'dnf'}</td>
      <td>${p.finished ? p.raw : '-'}</td>
      <td>${p.finished ? p.acc + '%' : '-'}</td>
      <td>${p.finished ? p.time + 's' : '-'}</td></tr>`).join('')}
  </table>`;
  $('results').classList.remove('hidden');
}

$('startBtn').onclick = e => { send({ t: 'start' }); e.target.blur(); };
$('endBtn').onclick = e => { send({ t: 'end' }); e.target.blur(); };

$('copyLink').onclick = () => {
  const link = location.origin + location.pathname + '?room=' + room.code;
  const done = () => { $('copied').classList.remove('hidden'); setTimeout(() => $('copied').classList.add('hidden'), 1500); };
  if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(link).then(done);
  else { // plain http on a LAN ip has no clipboard api
    const ta = document.createElement('textarea'); ta.value = link; document.body.appendChild(ta);
    ta.select(); document.execCommand('copy'); ta.remove(); done();
  }
};

function overlay(html, cls) {
  $('overlay').className = 'overlay' + (cls ? ' ' + cls : '');
  $('overlay').innerHTML = html || '';
}

// ---------- race ----------
function beginRace(m) {
  stopRace();
  words = m.words;
  breaks = m.breaks || null; // set in c++ mode: where each code line starts and its indent
  typed = words.map(() => '');
  wi = 0; keys = 0; correctKeys = 0; finished = false;
  totalChars = words.join(' ').length;
  spectating = !!m.spectate;
  for (const k in ghosts) delete ghosts[k];
  const offset = m.serverNow - Date.now();
  startLocal = m.startAt - offset;
  renderAllWords();
  $('liveWpm').textContent = ''; $('liveProg').textContent = '';

  if (spectating) {
    $('typing').classList.add('waiting');
    overlay('race in progress — you\'ll join the next one');
    return;
  }
  $('typing').classList.add('waiting');
  const tick = () => {
    const left = startLocal - Date.now();
    if (left > 0) { overlay(Math.ceil(left / 1000), 'count'); return; }
    clearInterval(countdownTimer); countdownTimer = null;
    overlay('');
    $('typing').classList.remove('waiting');
    raceActive = true;
    statTimer = setInterval(updateStats, 150);
    updateCaret();
  };
  tick();
  countdownTimer = setInterval(tick, 50);
}

function stopRace() {
  raceActive = false;
  clearInterval(countdownTimer); countdownTimer = null;
  clearInterval(statTimer); statTimer = null;
}

function renderAllWords() {
  const el = $('words');
  el.innerHTML = '';
  el.style.transform = '';
  $('typing').classList.toggle('codemode', !!breaks);
  wordEls = words.map((_, i) => {
    const b = breaks && breaks[i];
    if (b && i > 0) { const nl = document.createElement('div'); nl.className = 'nl' + (b.gap ? ' gap' : ''); el.appendChild(nl); }
    const d = document.createElement('div'); d.className = 'word';
    if (b && b.n) d.style.marginLeft = (b.n * 2.4) + 'em'; // indentation is shown, you don't type it
    el.appendChild(d);
    return d;
  });
  words.forEach((_, i) => renderWord(i));
  const caret = document.createElement('div');
  caret.id = 'caret'; caret.className = 'caret blink';
  el.appendChild(caret);
  updateCaret();
}

function renderWord(i) {
  if (i < 0 || i >= words.length) return;
  const w = words[i], t = typed[i];
  let h = '';
  for (let j = 0; j < w.length; j++) {
    let cls = 'letter';
    if (j < t.length) cls += t[j] === w[j] ? ' correct' : ' incorrect';
    h += `<span class="${cls}">${esc(w[j])}</span>`;
  }
  for (let j = w.length; j < t.length; j++) h += `<span class="letter incorrect extra">${esc(t[j])}</span>`;
  wordEls[i].innerHTML = h;
  // finished words that aren't exactly right get the red underline
  wordEls[i].classList.toggle('error', i < wi && t !== w);
}

// pixel position of "before letter c of word i", inside #words
function caretPos(i, c) {
  const wEl = wordEls[i];
  if (!wEl || !wEl.children.length) return null;
  const ls = wEl.children;
  const l = ls[Math.min(c, ls.length - 1)];
  const x = wEl.offsetLeft + l.offsetLeft + (c >= ls.length ? l.offsetWidth : 0);
  return { x, y: wEl.offsetTop };
}

function updateCaret() {
  const caret = $('caret');
  if (!caret || !wordEls.length) return;
  caret.classList.toggle('hidden', finished || spectating);
  const p = caretPos(wi, typed[wi].length);
  if (!p) return;
  const lineH = wordEls[0].offsetHeight;
  caret.style.left = p.x + 'px';
  caret.style.top = p.y + (lineH - caret.offsetHeight) / 2 + 'px';
  // keep the active line as the 2nd visible line (monkeytype-style scrolling)
  const shift = Math.max(0, wordEls[wi].offsetTop - lineH);
  $('words').style.transform = `translateY(-${shift}px)`;
}

function renderGhosts() {
  const el = $('words');
  if (!showGhosts) { el.querySelectorAll('.ghost-caret').forEach(g => g.remove()); return; }
  if (!room || !wordEls.length) return;
  const lineH = wordEls[0].offsetHeight;
  for (const p of room.players) {
    if (p.id === myId) continue;
    let g = document.getElementById('ghost-' + p.id);
    const pos = ghosts[p.id];
    if (!pos || p.finished || !p.inRace || pos.w >= words.length) { if (g) g.remove(); continue; }
    if (!g) {
      g = document.createElement('div');
      g.id = 'ghost-' + p.id; g.className = 'caret ghost-caret';
      el.appendChild(g);
    }
    g.style.background = p.color; g.style.color = p.color; g.dataset.name = p.name;
    const xy = caretPos(pos.w, Math.min(pos.c, words[pos.w].length));
    if (!xy) continue;
    g.style.left = xy.x + 'px';
    g.style.top = xy.y + (lineH - g.offsetHeight) / 2 + 'px';
  }
}

// ---------- typing ----------
document.addEventListener('keydown', e => {
  if (!myId) return; // still on the home screen
  if (e.key === 'Tab') {
    e.preventDefault();
    if (isHost() && (room.state === 'lobby' || room.state === 'results')) send({ t: 'start' });
    return;
  }
  if (!raceActive || finished) return;
  // AltGr (ctrl+alt on many European keyboards) is how people type { } [ ] \ — let it through
  const altGr = e.getModifierState && e.getModifierState('AltGraph');
  if (e.metaKey || (!altGr && (e.altKey || (e.ctrlKey && e.key !== 'Backspace')))) return;

  if (e.key === 'Backspace') { e.preventDefault(); backspace(e.ctrlKey); }
  else if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); space(); }
  else if (e.key.length === 1) { e.preventDefault(); typeChar(e.key); }
  else return;

  const caret = $('caret');
  if (caret) caret.classList.remove('blink');
  updateCaret();
});

function typeChar(ch) {
  const w = words[wi], t = typed[wi];
  if (t.length >= w.length + 12) return; // cap extra letters
  keys++;
  if (ch === w[t.length]) correctKeys++;
  typed[wi] = t + ch;
  renderWord(wi);
  if (wi === words.length - 1 && typed[wi] === w) finish();
}

function space() {
  if (typed[wi].length === 0) return; // like monkeytype: space at word start does nothing
  keys++;
  if (typed[wi] === words[wi]) correctKeys++;
  if (wi === words.length - 1) { finish(); return; }
  wi++;
  renderWord(wi - 1); // marks it red-underlined if wrong — but you keep going
}

function backspace(wholeWord) {
  if (typed[wi].length > 0) {
    typed[wi] = wholeWord ? '' : typed[wi].slice(0, -1);
    renderWord(wi);
  } else if (wi > 0 && typed[wi - 1] !== words[wi - 1]) {
    // you can only go back into a previous word if it has a mistake
    wi--;
    if (wholeWord) typed[wi] = '';
    renderWord(wi);
  }
}

function correctChars() {
  let c = 0;
  for (let i = 0; i < wi; i++) if (typed[i] === words[i]) c += words[i].length + 1;
  if (words[wi] && words[wi].startsWith(typed[wi])) c += typed[wi].length;
  return c;
}

function updateStats() {
  if (!raceActive || finished) return;
  const mins = Math.max((Date.now() - startLocal) / 60000, 1 / 600);
  const cc = correctChars();
  const wpm = Math.round(cc / 5 / mins);
  const pct = Math.min(1, cc / totalChars);
  $('liveWpm').textContent = wpm;
  $('liveProg').textContent = `${wi}/${words.length}`;
  const key = `${wi}:${typed[wi].length}:${wpm}`;
  if (key !== lastSentKey) {
    lastSentKey = key;
    send({ t: 'progress', w: wi, c: typed[wi].length, pct, wpm });
  }
}

function finish() {
  finished = true;
  raceActive = false;
  clearInterval(statTimer); statTimer = null;
  const secs = (Date.now() - startLocal) / 1000;
  const mins = secs / 60;
  const last = words.length - 1;
  let good = 0, all = 0;
  for (let i = 0; i <= last; i++) {
    all += typed[i].length + (i < last ? 1 : 0);
    if (typed[i] === words[i]) good += words[i].length + (i < last ? 1 : 0);
  }
  const wpm = good / 5 / mins;
  const raw = all / 5 / mins;
  const acc = keys ? (correctKeys / keys) * 100 : 0;
  send({ t: 'progress', w: wi, c: typed[wi].length, pct: 1, wpm: Math.round(wpm) });
  const races = myRaces().concat(Math.round(wpm)).slice(-10);
  localStorage.setItem('tm_races', JSON.stringify(races));
  showMyRank();
  send({ t: 'finish', wpm, raw, acc, time: secs, rating: myRating() });
  $('liveWpm').textContent = Math.round(wpm) + ' wpm';
  $('liveProg').textContent = Math.round(acc) + '% acc';
  updateCaret();
  overlay('');
}

window.addEventListener('resize', () => { updateCaret(); renderGhosts(); });

// typemaster — multiplayer monkeytype-style typing races
// run: npm install && npm start   →  http://localhost:3000
const http = require('http');
const fs = require('fs');
const path = require('path');
const { WebSocketServer } = require('ws');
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

const PORT = process.env.PORT || 3000;
const PUBLIC = path.join(__dirname, 'public');
const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.svg': 'image/svg+xml',
};
const COLORS = ['#e2b714', '#7ec8e3', '#ff7eb6', '#8bd450', '#c792ea', '#ff9e64', '#4fd6be', '#f7768e'];
const COUNTDOWN_MS = 3000;

// ---------- static files ----------
const server = http.createServer((req, res) => {
  let url = decodeURIComponent(req.url.split('?')[0]);
  if (url === '/') url = '/index.html';
  const file = path.normalize(path.join(PUBLIC, url));
  if (!file.startsWith(PUBLIC)) { res.writeHead(403); return res.end(); }
  fs.readFile(file, (err, data) => {
    if (err) { res.writeHead(404); return res.end('not found'); }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(file)] || 'application/octet-stream' });
    res.end(data);
  });
});

// ---------- rooms ----------
const rooms = new Map();
let nextId = 1;

function makeCode() {
  const A = 'ABCDEFGHJKLMNPQRSTUVWXYZ';
  let c;
  do { c = ''; for (let i = 0; i < 4; i++) c += A[Math.floor(Math.random() * A.length)]; } while (rooms.has(c));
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

function send(ws, msg) { if (ws.readyState === 1) ws.send(JSON.stringify(msg)); }
function broadcast(room, msg) { for (const p of room.players.values()) send(p.ws, msg); }

function roomState(room) {
  return {
    t: 'room',
    code: room.code,
    hostId: room.hostId,
    state: room.state,
    settings: room.settings,
    players: [...room.players.values()].map(p => ({
      id: p.id, name: p.name, color: p.color, rating: p.rating, inRace: p.inRace,
      finished: p.finished, place: p.place, wpm: p.wpm, raw: p.raw, acc: p.acc, time: p.time, pct: p.pct,
    })),
  };
}
function pushRoom(room) { broadcast(room, roomState(room)); }

function maybeEndRace(room) {
  if (room.state !== 'racing' && room.state !== 'countdown') return;
  const racers = [...room.players.values()].filter(p => p.inRace);
  if (racers.length === 0 || racers.every(p => p.finished)) endRace(room);
}
// places go by wpm (higher wins); ties broken by accuracy, then by who finished first
function rankByWpm(room) {
  const done = [...room.players.values()].filter(p => p.inRace && p.finished);
  done.sort((a, b) => (b.wpm - a.wpm) || (b.acc - a.acc) || (a.time - b.time));
  done.forEach((p, i) => { p.place = i + 1; });
}
function endRace(room) {
  clearTimeout(room.timer);
  room.state = 'results';
  pushRoom(room);
}

function startRace(room) {
  if (room.settings.mode === 'code') Object.assign(room, genCode(room.settings.words));
  else { room.words = genWords(room.settings.words, room.settings.punctuation); room.breaks = null; }
  room.state = 'countdown';
  room.finishedCount = 0;
  room.startAt = Date.now() + COUNTDOWN_MS;
  for (const p of room.players.values()) {
    Object.assign(p, { inRace: true, finished: false, place: 0, wpm: 0, raw: 0, acc: 0, time: 0, pct: 0 });
  }
  broadcast(room, { t: 'race', words: room.words, breaks: room.breaks, startAt: room.startAt, serverNow: Date.now() });
  pushRoom(room);
  clearTimeout(room.timer);
  room.timer = setTimeout(() => { if (room.state === 'countdown') { room.state = 'racing'; pushRoom(room); } }, COUNTDOWN_MS);
}

const wss = new WebSocketServer({ server });

wss.on('connection', ws => {
  let me = null;
  let room = null;

  ws.on('message', raw => {
    let m;
    try { m = JSON.parse(raw); } catch (e) { return; }

    if (m.t === 'join') {
      if (room) return;
      const name = String(m.name || 'anon').trim().slice(0, 16) || 'anon';
      let code = String(m.room || '').toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 8);
      if (!code) code = makeCode();
      room = rooms.get(code);
      if (!room) {
        room = { code, hostId: null, state: 'lobby', settings: { words: 25, punctuation: false, mode: 'words' }, players: new Map(), words: [], breaks: null, timer: null };
        rooms.set(code, room);
      }
      const used = new Set([...room.players.values()].map(p => p.color));
      const color = COLORS.find(c => !used.has(c)) || COLORS[nextId % COLORS.length];
      me = { id: String(nextId++), name, color, rating: cleanRating(m.rating), ws, inRace: false, finished: false, place: 0, wpm: 0, raw: 0, acc: 0, time: 0, pct: 0 };
      room.players.set(me.id, me);
      if (!room.hostId) room.hostId = me.id;
      send(ws, { t: 'joined', you: me.id, code: room.code });
      // late joiner during a race just watches
      if (room.state === 'countdown' || room.state === 'racing') {
        send(ws, { t: 'race', words: room.words, breaks: room.breaks, startAt: room.startAt, serverNow: Date.now(), spectate: true });
      }
      pushRoom(room);
      return;
    }

    if (!room || !me) return;
    const isHost = room.hostId === me.id;

    switch (m.t) {
      case 'settings':
        if (!isHost || room.state === 'racing' || room.state === 'countdown') return;
        if ([10, 25, 50, 100].includes(m.words)) room.settings.words = m.words;
        if (typeof m.punctuation === 'boolean') room.settings.punctuation = m.punctuation;
        if (m.mode === 'words' || m.mode === 'code') room.settings.mode = m.mode;
        pushRoom(room);
        break;

      case 'start':
        if (!isHost || room.state === 'racing' || room.state === 'countdown') return;
        startRace(room);
        break;

      case 'end':
        if (!isHost) return;
        endRace(room);
        break;

      case 'progress':
        if (!me.inRace || me.finished || room.state !== 'racing') return;
        me.pct = Math.max(0, Math.min(1, +m.pct || 0));
        me.wpm = Math.round(+m.wpm || 0);
        broadcast(room, { t: 'progress', id: me.id, w: m.w | 0, c: m.c | 0, pct: me.pct, wpm: me.wpm });
        break;

      case 'finish':
        if (!me.inRace || me.finished || room.state !== 'racing') return;
        me.finished = true;
        me.pct = 1;
        me.wpm = Math.round(+m.wpm || 0);
        me.raw = Math.round(+m.raw || 0);
        me.acc = Math.round(+m.acc || 0);
        me.time = +(+m.time || 0).toFixed(2);
        if ('rating' in m) me.rating = cleanRating(m.rating);
        rankByWpm(room);
        pushRoom(room);
        maybeEndRace(room);
        break;
    }
  });

  ws.on('close', () => {
    if (!room || !me) return;
    room.players.delete(me.id);
    if (room.players.size === 0) { clearTimeout(room.timer); rooms.delete(room.code); return; }
    if (room.hostId === me.id) room.hostId = room.players.keys().next().value;
    pushRoom(room);
    maybeEndRace(room);
  });
});

server.listen(PORT, () => {
  const os = require('os');
  const port = String(PORT) === '80' ? '' : ':' + PORT;
  console.log(`typemaster running → http://localhost${port}`);
  console.log(`friends on your wifi → http://${os.hostname()}.local${port}   (easy name)`);
  for (const list of Object.values(os.networkInterfaces())) for (const n of list) {
    if (n.family === 'IPv4' && !n.internal) console.log(`                    or → http://${n.address}${port}`);
  }
});

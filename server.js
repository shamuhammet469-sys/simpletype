// typeclub — multiplayer monkeytype-style typing races
// run: npm install && npm start   →  http://localhost:3000
const http = require('http');
const fs = require('fs');
const path = require('path');
const { WebSocketServer } = require('ws');
const WORDS = require('./words');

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
      id: p.id, name: p.name, color: p.color, inRace: p.inRace,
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
  room.words = genWords(room.settings.words, room.settings.punctuation);
  room.state = 'countdown';
  room.finishedCount = 0;
  room.startAt = Date.now() + COUNTDOWN_MS;
  for (const p of room.players.values()) {
    Object.assign(p, { inRace: true, finished: false, place: 0, wpm: 0, raw: 0, acc: 0, time: 0, pct: 0 });
  }
  broadcast(room, { t: 'race', words: room.words, startAt: room.startAt, serverNow: Date.now() });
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
        room = { code, hostId: null, state: 'lobby', settings: { words: 25, punctuation: false }, players: new Map(), words: [], timer: null };
        rooms.set(code, room);
      }
      const used = new Set([...room.players.values()].map(p => p.color));
      const color = COLORS.find(c => !used.has(c)) || COLORS[nextId % COLORS.length];
      me = { id: String(nextId++), name, color, ws, inRace: false, finished: false, place: 0, wpm: 0, raw: 0, acc: 0, time: 0, pct: 0 };
      room.players.set(me.id, me);
      if (!room.hostId) room.hostId = me.id;
      send(ws, { t: 'joined', you: me.id, code: room.code });
      // late joiner during a race just watches
      if (room.state === 'countdown' || room.state === 'racing') {
        send(ws, { t: 'race', words: room.words, startAt: room.startAt, serverNow: Date.now(), spectate: true });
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

const SITE_NAME = process.env.SITE_NAME || 'typeclub'; // → http://typeclub.local

server.listen(PORT, () => {
  const os = require('os');
  const port = String(PORT) === '80' ? '' : ':' + PORT;
  const ips = [];
  for (const list of Object.values(os.networkInterfaces())) for (const n of list) {
    if (n.family === 'IPv4' && !n.internal) ips.push(n.address);
  }
  console.log(`typeclub running → http://localhost${port}`);
  if (ips[0]) publishName(ips[0], port);
  for (const ip of ips) console.log(`friends can also use → http://${ip}${port}`);
});

// Announce SITE_NAME.local on the network (computer keeps its own name).
function publishName(ip, port) {
  const { spawn } = require('child_process');
  const child = spawn('avahi-publish', ['-a', '-R', `${SITE_NAME}.local`, ip], { stdio: ['ignore', 'ignore', 'pipe'] });
  let errText = '';
  child.stderr.on('data', d => { errText += d; });
  child.on('error', () => {
    console.log(`(to get http://${SITE_NAME}.local run once: sudo apt install avahi-utils)`);
  });
  child.on('exit', code => {
    if (code && errText) console.log(`could not announce ${SITE_NAME}.local: ${errText.trim()}`);
  });
  setTimeout(() => {
    if (child.exitCode === null && !child.killed) console.log(`friends on your wifi → http://${SITE_NAME}.local${port}   (easy name)`);
  }, 800);
  const stop = () => { try { child.kill(); } catch (e) {} process.exit(); };
  process.on('SIGINT', stop);
  process.on('SIGTERM', stop);
}

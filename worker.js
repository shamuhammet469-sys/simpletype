// typemaster on Cloudflare Workers.
// The files in public/ are served by Cloudflare directly. This worker only handles /ws:
// every room code gets its own Durable Object ("Room"), which holds that room's players and race.
// Same game rules as server.js (the node version you can still run locally with npm start).
import { DurableObject } from 'cloudflare:workers';
import game from './game.js';

const { COLORS, COUNTDOWN_MS, randomCode, genWords, genCode, cleanRating } = game;
const cleanCode = s => String(s || '').toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 8);

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname !== '/ws') return new Response('not found', { status: 404 });
    if (request.headers.get('Upgrade') !== 'websocket') return new Response('expected a websocket', { status: 426 });

    const asked = cleanCode(url.searchParams.get('room'));
    // a typed or invited code: go to that room (it's created if it doesn't exist yet)
    // no code: make a new random one, retrying if that code is already in use
    for (let tries = 0; tries < 8; tries++) {
      const code = asked || randomCode();
      const u = new URL(url);
      u.searchParams.set('room', code);
      if (!asked) u.searchParams.set('fresh', '1');
      const res = await env.ROOMS.get(env.ROOMS.idFromName(code)).fetch(new Request(u, request));
      if (res.status !== 409) return res;
    }
    return new Response('could not make a room, try again', { status: 503 });
  },
};

export class Room extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    // the room can be put to sleep between messages (cheaper); its state lives in storage,
    // and each player's data lives on their websocket ("attachment"), so nothing is lost
    this.meta = null;
    ctx.blockConcurrencyWhile(async () => { this.meta = (await ctx.storage.get('meta')) || null; });
  }

  async fetch(request) {
    const url = new URL(request.url);
    if (url.searchParams.get('fresh') && this.joined().length) return new Response('code in use', { status: 409 });
    if (!this.meta) {
      this.meta = {
        code: cleanCode(url.searchParams.get('room')), hostId: null, state: 'lobby',
        settings: { words: 25, punctuation: false, mode: 'words' },
        words: [], breaks: null, startAt: 0, nextId: 1,
      };
      await this.saveMeta();
    }
    const [client, server] = Object.values(new WebSocketPair());
    this.ctx.acceptWebSocket(server);
    return new Response(null, { status: 101, webSocket: client });
  }

  // ---------- helpers ----------
  joined() { // [{ ws, p }] for everyone who has sent 'join'
    const out = [];
    for (const ws of this.ctx.getWebSockets()) {
      const p = ws.deserializeAttachment();
      if (p && ws.readyState === 1) out.push({ ws, p });
    }
    return out;
  }
  save(ws, p) { ws.serializeAttachment(p); }
  async saveMeta() { await this.ctx.storage.put('meta', this.meta); }
  send(ws, msg) { try { if (ws.readyState === 1) ws.send(JSON.stringify(msg)); } catch (e) { /* already gone */ } }
  broadcast(msg) { const s = JSON.stringify(msg); for (const { ws } of this.joined()) { try { ws.send(s); } catch (e) {} } }

  roomState() {
    const m = this.meta;
    return {
      t: 'room', code: m.code, hostId: m.hostId, state: m.state, settings: m.settings,
      players: this.joined().map(({ p }) => ({
        id: p.id, name: p.name, color: p.color, rating: p.rating, inRace: p.inRace,
        finished: p.finished, place: p.place, wpm: p.wpm, raw: p.raw, acc: p.acc, time: p.time, pct: p.pct,
      })),
    };
  }
  pushRoom() { this.broadcast(this.roomState()); }

  // no timers: the countdown turns into 'racing' the first time we look after it ran out
  tick() {
    const m = this.meta;
    if (m && m.state === 'countdown' && Date.now() >= m.startAt) { m.state = 'racing'; return true; }
    return false;
  }

  startRace() {
    const m = this.meta;
    if (m.settings.mode === 'code') Object.assign(m, genCode(m.settings.words));
    else { m.words = genWords(m.settings.words, m.settings.punctuation); m.breaks = null; }
    m.state = 'countdown';
    m.startAt = Date.now() + COUNTDOWN_MS;
    for (const { ws, p } of this.joined()) {
      Object.assign(p, { inRace: true, finished: false, place: 0, wpm: 0, raw: 0, acc: 0, time: 0, pct: 0 });
      this.save(ws, p);
    }
    this.broadcast({ t: 'race', words: m.words, breaks: m.breaks, startAt: m.startAt, serverNow: Date.now() });
    this.pushRoom();
  }

  endRace() { this.meta.state = 'results'; this.pushRoom(); }

  maybeEndRace() {
    const m = this.meta;
    if (m.state !== 'racing' && m.state !== 'countdown') return;
    const racers = this.joined().filter(({ p }) => p.inRace);
    if (racers.length === 0 || racers.every(({ p }) => p.finished)) this.endRace();
  }

  // places go by wpm (higher wins); ties broken by accuracy, then by who finished first
  rankByWpm() {
    const done = this.joined().filter(({ p }) => p.inRace && p.finished);
    done.sort((a, b) => (b.p.wpm - a.p.wpm) || (b.p.acc - a.p.acc) || (a.p.time - b.p.time));
    done.forEach(({ ws, p }, i) => { p.place = i + 1; this.save(ws, p); });
  }

  // ---------- messages ----------
  async webSocketMessage(ws, raw) {
    let m;
    try { m = JSON.parse(raw); } catch (e) { return; }
    if (!this.meta) return;
    const room = this.meta;
    let dirty = this.tick();
    let me = ws.deserializeAttachment();

    if (m.t === 'join') {
      if (me) return;
      const name = String(m.name || 'anon').trim().slice(0, 16) || 'anon';
      const others = this.joined();
      const used = new Set(others.map(({ p }) => p.color));
      const color = COLORS.find(c => !used.has(c)) || COLORS[room.nextId % COLORS.length];
      me = { id: String(room.nextId++), name, color, rating: cleanRating(m.rating), inRace: false, finished: false, place: 0, wpm: 0, raw: 0, acc: 0, time: 0, pct: 0 };
      this.save(ws, me);
      if (!room.hostId || !others.some(({ p }) => p.id === room.hostId)) room.hostId = me.id;
      this.send(ws, { t: 'joined', you: me.id, code: room.code });
      // late joiner during a race just watches
      if (room.state === 'countdown' || room.state === 'racing') {
        this.send(ws, { t: 'race', words: room.words, breaks: room.breaks, startAt: room.startAt, serverNow: Date.now(), spectate: true });
      }
      this.pushRoom();
      await this.saveMeta();
      return;
    }

    if (!me) return;
    const isHost = room.hostId === me.id;

    switch (m.t) {
      case 'settings':
        if (!isHost || room.state === 'racing' || room.state === 'countdown') break;
        if ([10, 25, 50, 100].includes(m.words)) room.settings.words = m.words;
        if (typeof m.punctuation === 'boolean') room.settings.punctuation = m.punctuation;
        if (m.mode === 'words' || m.mode === 'code') room.settings.mode = m.mode;
        this.pushRoom();
        dirty = true;
        break;

      case 'start':
        if (!isHost || room.state === 'racing' || room.state === 'countdown') break;
        this.startRace();
        dirty = true;
        break;

      case 'end':
        if (!isHost) break;
        this.endRace();
        dirty = true;
        break;

      case 'progress':
        if (!me.inRace || me.finished || room.state !== 'racing') break;
        me.pct = Math.max(0, Math.min(1, +m.pct || 0));
        me.wpm = Math.round(+m.wpm || 0);
        this.save(ws, me);
        this.broadcast({ t: 'progress', id: me.id, w: m.w | 0, c: m.c | 0, pct: me.pct, wpm: me.wpm });
        break;

      case 'finish':
        if (!me.inRace || me.finished || room.state !== 'racing') break;
        me.finished = true;
        me.pct = 1;
        me.wpm = Math.round(+m.wpm || 0);
        me.raw = Math.round(+m.raw || 0);
        me.acc = Math.round(+m.acc || 0);
        me.time = +(+m.time || 0).toFixed(2);
        if ('rating' in m) me.rating = cleanRating(m.rating);
        this.save(ws, me);
        this.rankByWpm();
        this.pushRoom();
        this.maybeEndRace();
        dirty = true;
        break;
    }
    if (dirty) await this.saveMeta();
  }

  async webSocketClose(ws) { await this.leave(ws); }
  async webSocketError(ws) { await this.leave(ws); }

  async leave(ws) {
    const me = ws.deserializeAttachment();
    try { ws.close(); } catch (e) {}
    if (!me || !this.meta) return;
    ws.serializeAttachment(null);
    const rest = this.joined().filter(x => x.ws !== ws);
    if (rest.length === 0) { // room is empty: forget it
      this.meta = null;
      await this.ctx.storage.deleteAll();
      return;
    }
    this.tick();
    if (this.meta.hostId === me.id) this.meta.hostId = rest[0].p.id;
    this.pushRoom();
    this.maybeEndRace();
    await this.saveMeta();
  }
}

// Music bed + SFX synced to timeline.json -> bed.wav (voice is mixed on top with ducking by ffmpeg)
const fs = require('fs');
const path = require('path');
const TL = JSON.parse(fs.readFileSync(path.join(__dirname, 'timeline.json'), 'utf8'));
const L = Object.fromEntries(TL.lines.map((l, i) => [l.id, { ...l, end: i + 1 < TL.lines.length ? TL.lines[i + 1].t0 : TL.duration }]));
const SR = 44100, DUR = TL.duration, N = Math.ceil(SR * DUR);
const B = new Float32Array(N);
let seed = 3; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647) * 2 - 1;
const add = (i, v) => { if (i >= 0 && i < N) B[i] += v; };
const at = t => Math.round(t * SR);
function tone(t0, dur, f0, f1, vol, type = 'sine', attack = .005, decay = 2) {
  let ph = 0; const n = at(dur);
  for (let i = 0; i < n; i++) { const u = i / n, f = f0 * Math.pow(f1 / f0, u); ph += 2 * Math.PI * f / SR;
    const w = type === 'sine' ? Math.sin(ph) : type === 'tri' ? Math.asin(Math.sin(ph)) * .64 : type === 'square' ? Math.sign(Math.sin(ph)) * .4 : ((ph / Math.PI) % 2) - 1;
    add(at(t0) + i, w * Math.min(1, i / (attack * SR)) * Math.pow(1 - u, decay) * vol); }
}
function hiss(t0, dur, vol, { rise = false, lp = .5 } = {}) { const n = at(dur); let y = 0;
  for (let i = 0; i < n; i++) { const u = i / n; y += (rnd() - y) * (rise ? .03 + .5 * u : lp); add(at(t0) + i, y * vol * (rise ? u * u : Math.pow(1 - u, 3))); } }
function piano(t0, f, vol = .12, dur = 2.2) { tone(t0, dur, f, f, vol, 'sine', .003, 3); tone(t0, dur * .7, f * 2, f * 2, vol * .3, 'sine', .003, 4); tone(t0, dur * .4, f * 3, f * 3, vol * .1, 'sine', .002, 5); }

// where the final cut back to the hook happens (same word-timing rule as the page)
const endWords = L.end.text.split(/\s+/); const wts = endWords.map(w => w.replace(/[^A-Za-z0-9']/g, '').length + 2);
const tot = wts.reduce((a, b) => a + b, 0); let acc = L.end.t0, AND_T = L.end.t0;
endWords.forEach((w, i) => { if (/^And$/i.test(w)) AND_T = acc; acc += (L.end.t1 - L.end.t0) * wts[i] / tot; });

const REVEAL = L.dad.t0;
const night = t => t < REVEAL || t >= AND_T;
// night ambience: dark pad + crickets
for (let i = 0; i < N; i++) { const t = i / SR; if (!night(t)) continue;
  const lfo = .5 + .5 * Math.sin(t * .5);
  let v = .07 * Math.sin(2 * Math.PI * 73.4 * t) + .05 * Math.sin(2 * Math.PI * 110 * t + lfo) + .03 * lfo * Math.sin(2 * Math.PI * 164.8 * t) + .02 * Math.sin(2 * Math.PI * 233.1 * t) * (1 - lfo);
  const edge = Math.min(1, Math.abs(t - REVEAL) / .05, Math.abs(t - AND_T) / .05); B[i] += v * edge; }
for (let t = 0; t < DUR; t += .9) if (night(t) && night(t + .3)) for (let k = 0; k < 3; k++) tone(t + k * .05 + Math.abs(rnd()) * .2, .03, 4200, 4200, .02);
// creepy music-box notes during the mystery
const box = [659.3, 622.3, 587.3, 554.4, 523.3, 493.9];
for (let b = 0; b * 3.2 < L.dad.t0 - 1; b++) box.forEach((f, k) => { const t = b * 3.2 + k * .5; if (t < L.dad.t0 - .3) tone(t, .7, f, f, .035, 'sine', .002, 3); });
// heartbeat
const heart = (a, b, bpm) => { for (let t = a; t < b; t += 60 / bpm) { tone(t, .14, 62, 40, .45); tone(t + .17, .14, 55, 38, .3); } };
heart(L.watch.t0, L.ran.end, 88); heart(L.hide.t0, L.name.end, 110);
// SFX
const joinT = L.join.t0 + .9;
[joinT].forEach(t => { tone(t, .15, 988, 988, .16, 'tri'); tone(t + .12, .25, 1319, 1319, .14, 'tri'); }); // join ping
tone(joinT + .6, .9, 220, 110, .2, 'saw', .01, 1.5); hiss(joinT + .6, .8, .2);                              // sting
tone(0.0, .25, 988, 988, .14, 'tri'); tone(.12, .3, 1319, 1319, .12, 'tri');                              // join ping at the very start (hook)
tone(AND_T + .02, .25, 988, 988, .14, 'tri');                                                              // and again at the loop point
for (let t = L.ran.t0 + .9; t < L.follow.t0 + (L.follow.end - L.follow.t0) * .6; t += .2) { tone(t, .06, 150, 60, .2); hiss(t, .05, .08); } // running
hiss(L.follow.t0 + (L.follow.end - L.follow.t0) * .6, 1.5, .25, { rise: true });                           // reveal whoosh
tone(L.follow.t0 + (L.follow.end - L.follow.t0) * .6 + 1.2, 1.5, 55, 50, .35, 'saw', .02, 1);
for (let i = 0; i < 40; i++) { const t = L.build.t0 + (L.build.end - L.build.t0) * .92 * i / 40; tone(t, .07, 500 + (i % 5) * 80, 300, .09, 'tri'); } // block pops
for (let i = 0; i < 30; i++) tone(L.open.t0 + (L.open.end - L.open.t0) * .25 + i * .025, .06, 180 + Math.sin(i) * 60, 160, .1, 'saw'); // door creak
for (let i = 0; i < 14; i++) { tone(L.name.t0 + i * .11, .05, 1500 + (i * 397) % 900, 900, .05, 'square'); }   // name scramble
tone(L.name.end - .2, .5, 60, 40, .4); hiss(L.name.end - .2, .3, .2);                                       // hit before the reveal
// warm reveal: piano chords + sunrise swell, stops at the loop cut
const chords = [[261.6, 329.6, 392], [196, 246.9, 293.7], [220, 261.6, 329.6], [174.6, 220, 261.6]];
for (let b = 0; REVEAL + .1 + b * 1.6 < AND_T - .2; b++) { const t = REVEAL + .1 + b * 1.6; chords[b % 4].forEach((f, k) => piano(t + k * .04, f, .09)); piano(t + .8, chords[b % 4][2] * 2, .05, 1.2); }
for (let i = at(REVEAL); i < at(AND_T); i++) { const t = i / SR, k = Math.min(1, (t - REVEAL) / 3) * Math.min(1, (AND_T - t) / .08);
  B[i] += k * (.05 * Math.sin(2 * Math.PI * 130.8 * t) + .035 * Math.sin(2 * Math.PI * 196 * t) + .025 * Math.sin(2 * Math.PI * 261.6 * t)); }

let peak = 0; for (const v of B) peak = Math.max(peak, Math.abs(v));
const g = .8 / peak, buf = Buffer.alloc(44 + N * 4);
buf.write('RIFF', 0); buf.writeUInt32LE(36 + N * 4, 4); buf.write('WAVEfmt ', 8); buf.writeUInt32LE(16, 16);
buf.writeUInt16LE(1, 20); buf.writeUInt16LE(2, 22); buf.writeUInt32LE(SR, 24); buf.writeUInt32LE(SR * 4, 28);
buf.writeUInt16LE(4, 32); buf.writeUInt16LE(16, 34); buf.write('data', 36); buf.writeUInt32LE(N * 4, 40);
for (let i = 0; i < N; i++) { const s = Math.max(-1, Math.min(1, B[i] * g)) * 32767 | 0; buf.writeInt16LE(s, 44 + i * 4); buf.writeInt16LE(s, 46 + i * 4); }
fs.writeFileSync(path.join(__dirname, 'bed.wav'), buf);
console.log('bed.wav written, AND_T =', AND_T.toFixed(2));

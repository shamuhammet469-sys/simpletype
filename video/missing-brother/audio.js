// Mystery soundtrack + SFX for story.html -> audio.wav (51 s)
const fs = require('fs');
const path = require('path');
const SR = 44100, DUR = 51, N = SR * DUR;
const L = new Float32Array(N);
let seed = 7; const noise = () => ((seed = (seed * 16807) % 2147483647) / 2147483647) * 2 - 1;
const add = (i, v) => { if (i >= 0 && i < N) L[i] += v; };
const at = t => Math.round(t * SR);
function tone(t0, dur, f0, f1, vol, type = 'sine', attack = .005, decay = 2) {
  let ph = 0; const n = at(dur);
  for (let i = 0; i < n; i++) {
    const u = i / n, f = f0 * Math.pow(f1 / f0, u); ph += 2 * Math.PI * f / SR;
    const w = type === 'sine' ? Math.sin(ph) : type === 'square' ? Math.sign(Math.sin(ph)) * .5 : ((ph / Math.PI) % 2) - 1;
    add(at(t0) + i, w * Math.min(1, i / (attack * SR)) * Math.pow(1 - u, decay) * vol);
  }
}
function hiss(t0, dur, vol, { rise = false, lp = .5 } = {}) {
  const n = at(dur); let y = 0;
  for (let i = 0; i < n; i++) { const u = i / n; y += (noise() - y) * (rise ? .03 + .5 * u : lp);
    add(at(t0) + i, y * vol * (rise ? u * u : Math.pow(1 - u, 3))); }
}
const PARTY = 39.5;
// ---- dark drone pad (0 -> party) ----
for (let i = 0; i < at(PARTY); i++) {
  const t = i / SR, lfo = .5 + .5 * Math.sin(t * .6);
  const fade = Math.min(1, t / .3) * Math.min(1, (PARTY - t) / .05);
  L[i] += fade * (.10 * Math.sin(2 * Math.PI * 55 * t) + .06 * Math.sin(2 * Math.PI * 82.4 * t + lfo)
        + .04 * lfo * Math.sin(2 * Math.PI * 116.5 * t) + .025 * Math.sin(2 * Math.PI * 220.3 * t) * (1 - lfo));
}
// music box motif (creepy, minor) every 4 s until the door
const motif = [659.3, 587.3, 523.3, 493.9, 523.3, 440];
for (let b = 0; b < 8; b++) motif.forEach((f, k) => tone(b * 4 + k * .35, .6, f, f, .05, 'sine', .002, 3));
// heartbeat during tension
const heart = (a, b, bpm) => { for (let t = a; t < b; t += 60 / bpm) { tone(t, .15, 60, 40, .5); tone(t + .18, .15, 55, 38, .35); } };
heart(20.3, 24.2, 90); heart(28.0, 32.4, 100); heart(36.0, 39.3, 130);
// SFX
hiss(0, .8, .25, { rise: false, lp: .05 });                         // wind hit on open
tone(4.2, .25, 1320, 1320, .18); tone(4.32, .3, 1760, 1760, .14);    // message ping
for (let t = 7.1; t < 8.3; t += .14) tone(t, .06, 140, 60, .25);      // running steps
tone(8.3, .8, 300, 1800, .2, 'saw'); hiss(8.3, .8, .35, { rise: true }); // teleport
for (let i = 0; i < 6; i++) { hiss(8.9 + i * .37, .12, .3, { lp: .9 }); tone(8.9 + i * .37, .1, 90 + i * 40, 60, .2, 'square'); } // glitch
tone(14.6, .12, 880, 880, .12, 'square');                            // player list blip
for (let t = 17.5; t < 18.3; t += .4) tone(t, .08, 160, 70, .25);     // walk
[21.2, 21.75, 22.25].forEach(t => { tone(t, .12, 110, 50, .5); hiss(t, .1, .2); }); // footsteps behind
tone(22.35, .5, 800, 120, .35, 'saw'); hiss(22.35, .6, .6);          // sting
tone(24.5, 1.6, 45, 30, .6, 'saw', .2, 1); hiss(24.5, 1.6, .4, { lp: .04 }); // rumble (house rises)
for (let i = 0; i < 18; i++) tone(24.4 + i * .1, .08, 900 + i * 30, 900 + i * 30, .04); // footprints shimmer
[29.2, 29.6, 30.0, 30.4].forEach(t => tone(t, .12, 1200, 1200, .15, 'square')); // keypad
tone(31.3, .15, 1568, 1568, .16); tone(31.45, .3, 2093, 2093, .16);  // access granted
for (let i = 0; i < 40; i++) tone(32.6 + i * .02, .05, 200 + Math.sin(i) * 60, 180, .12, 'saw'); // creak
for (let t = 33.7; t < 35.6; t += .45) tone(t, .09, 130, 60, .22);    // steps inside
hiss(36.0, 3.2, .18, { rise: true });                                 // breathing riser
[36.6, 37.5, 38.4].forEach(t => hiss(t, .6, .22, { lp: .08 }));        // breaths
// ---- party ----
hiss(PARTY, .6, .6); tone(PARTY, .6, 400, 900, .35, 'saw');           // party popper
[523.3, 659.3, 784, 1046.5].forEach((f, i) => tone(PARTY + i * .06, 1.0, f, f, .12));
const bpm = 128, beat = 60 / bpm;
const chords = [[261.6, 329.6, 392], [220, 261.6, 329.6], [174.6, 220, 261.6], [196, 246.9, 293.7]];
for (let b = 0; PARTY + .4 + b * beat < DUR; b++) {
  const t = PARTY + .4 + b * beat, ch = chords[Math.floor(b / 4) % 4];
  tone(t, .25, 150, 45, .5); if (b % 2) hiss(t, .15, .2);
  hiss(t + beat / 2, .05, .1);
  ch.forEach(f => tone(t, beat * .9, f, f, .045, 'square', .005, 1.5));
  tone(t, beat * .9, ch[0] / 2, ch[0] / 2, .15, 'saw', .01, 1);
  if (b % 2 === 0) tone(t + beat * .5, .2, ch[(b / 2) % 3] * 2, ch[(b / 2) % 3] * 2, .06);
}
// fade the party to a quiet tail under "and that's exactly why..." so the loop cut lands on the drone
for (let i = at(48.9); i < N; i++) L[i] *= Math.max(.25, 1 - (i - at(48.9)) / (SR * .8));

let peak = 0; for (const v of L) peak = Math.max(peak, Math.abs(v));
const g = .9 / peak, buf = Buffer.alloc(44 + N * 4);
buf.write('RIFF', 0); buf.writeUInt32LE(36 + N * 4, 4); buf.write('WAVEfmt ', 8); buf.writeUInt32LE(16, 16);
buf.writeUInt16LE(1, 20); buf.writeUInt16LE(2, 22); buf.writeUInt32LE(SR, 24); buf.writeUInt32LE(SR * 4, 28);
buf.writeUInt16LE(4, 32); buf.writeUInt16LE(16, 34); buf.write('data', 36); buf.writeUInt32LE(N * 4, 40);
for (let i = 0; i < N; i++) { const s = Math.max(-1, Math.min(1, L[i] * g)) * 32767 | 0; buf.writeInt16LE(s, 44 + i * 4); buf.writeInt16LE(s, 46 + i * 4); }
fs.writeFileSync(path.join(__dirname, 'audio.wav'), buf);
console.log('audio.wav written');

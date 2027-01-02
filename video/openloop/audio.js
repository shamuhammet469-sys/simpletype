// Generates a seamlessly looping soundtrack + SFX synced to events.json -> audio.wav
const fs = require('fs');
const path = require('path');
const E = JSON.parse(fs.readFileSync(path.join(__dirname, 'events.json'), 'utf8'));
const SR = 44100, DUR = 24, N = SR * DUR;
const L = new Float32Array(N);
let seed = 1; const noise = () => ((seed = (seed * 16807) % 2147483647) / 2147483647) * 2 - 1;
// write with wraparound so tails at the end continue at the start (seamless loop)
const add = (i, v) => { L[((i % N) + N) % N] += v; };
const at = t => Math.round(t * SR);

function tone(t0, dur, f0, f1, vol, type = 'sine', attack = .005) {
  let ph = 0; const n = at(dur);
  for (let i = 0; i < n; i++) {
    const u = i / n, f = f0 * Math.pow(f1 / f0, u); ph += 2 * Math.PI * f / SR;
    let w = type === 'sine' ? Math.sin(ph) : type === 'square' ? Math.sign(Math.sin(ph)) * .5 : ((ph / Math.PI) % 2) - 1;
    const env = Math.min(1, i / (attack * SR)) * Math.pow(1 - u, 2);
    add(at(t0) + i, w * env * vol);
  }
}
function hiss(t0, dur, vol, rise = false) {
  const n = at(dur); let lp = 0;
  for (let i = 0; i < n; i++) { const u = i / n; lp += (noise() - lp) * (rise ? .05 + .6 * u : .5);
    add(at(t0) + i, lp * vol * (rise ? u * u : Math.pow(1 - u, 3))); }
}

// --- music: 120 bpm, 48 beats ---
const BEAT = .5;
const bass = [55, 55, 65.4, 49];           // A1 A1 C2 G1, one per bar
const lead = [440, 523.3, 659.3, 587.3, 523.3, 440, 392, 440];
for (let b = 0; b < 48; b++) {
  const t = b * BEAT, bar = Math.floor(b / 4);
  tone(t, .28, 150, 45, .55);                              // kick
  hiss(t + .25, .06, .12);                                 // offbeat hat
  if (b % 2 === 1) hiss(t, .16, .22);                      // clap-ish
  tone(t, .45, bass[bar % 4], bass[bar % 4], .18, 'saw', .01);
  if (b % 2 === 0) tone(t, .22, lead[(b / 2) % 8], lead[(b / 2) % 8], .06, 'square', .005);
}
// duck the music during the suspense build so the chest moment pops
for (let i = at(E.CHEST_T); i < at(E.FLASH_T); i++) L[i] *= .45;

// --- sfx ---
E.jumps.forEach(t => tone(t, .18, 300, 900, .22));                      // boing
E.lands.forEach(t => tone(t, .09, 180, 60, .25));                        // thud
tone(E.SLIP_T, .7, 900, 200, .25, 'square');                             // slip
hiss(E.SLIP_T, .4, .35);
tone(E.CLIMB_T + .6, .25, 500, 1000, .18);                               // relief
for (let i = 0; i < 10; i++) tone(E.CHEST_T + i * .25, .12, 700 + i * 60, 700 + i * 60, .07 + i * .01, 'square'); // tension ticks
hiss(E.CHEST_T, E.OPEN_T - E.CHEST_T, .25, true);                        // riser
[523.3, 659.3, 784, 1046.5, 1318.5].forEach((f, i) => tone(E.OPEN_T + i * .08, 1.2, f, f, .12)); // sparkle
tone(E.SUCK_T, 1.0, 200, 1200, .22, 'saw'); hiss(E.SUCK_T, 1.0, .45, true); // portal whoosh
tone(E.FLASH_T, .6, 1500, 100, .3); hiss(E.FLASH_T, .5, .4);             // teleport
tone(E.LANDED_T, .2, 120, 40, .5);                                       // land back at spawn

// normalize + write 16-bit stereo WAV
let peak = 0; for (const v of L) peak = Math.max(peak, Math.abs(v));
const g = .9 / peak;
const buf = Buffer.alloc(44 + N * 4);
buf.write('RIFF', 0); buf.writeUInt32LE(36 + N * 4, 4); buf.write('WAVEfmt ', 8);
buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(2, 22); buf.writeUInt32LE(SR, 24);
buf.writeUInt32LE(SR * 4, 28); buf.writeUInt16LE(4, 32); buf.writeUInt16LE(16, 34); buf.write('data', 36); buf.writeUInt32LE(N * 4, 40);
for (let i = 0; i < N; i++) { const s = Math.max(-1, Math.min(1, L[i] * g)) * 32767 | 0; buf.writeInt16LE(s, 44 + i * 4); buf.writeInt16LE(s, 46 + i * 4); }
fs.writeFileSync(path.join(__dirname, 'audio.wav'), buf);
console.log('audio.wav written');

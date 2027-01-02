"""Original light music bed + sound effects, synthesized with numpy (no samples).
Day: bouncy pizzicato in C major. Night/tension (l21-l26): slow minor music box + low pad.
Ending (l27+): gentle lullaby. Writes audio/bed.wav and audio/sfx.wav (same length as narration).
usage: python music.py
"""
import json, os, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
W = json.load(open(os.path.join(HERE, 'words.json')))
DUR = W['duration'] + 1.0
L = {l['id']: l['t0'] for l in W['lines']}
def wf(lid, word, nth=0):
    ws = [w for w in W['words'] if w['line'] == lid and w['word'].strip('.,?!').lower() == word.lower()]
    return ws[min(nth, len(ws) - 1)]['start']
N = int(DUR * SR)
bed = np.zeros(N); sfx = np.zeros(N)
rng = np.random.default_rng(3)

def midi(n): return 440.0 * 2 ** ((n - 69) / 12)
def pluck(freq, dur=.5, amp=.2, bright=3.0):
    t = np.arange(int(dur * SR)) / SR
    env = np.exp(-t * (6 / dur)) * np.minimum(1, t / .004)
    s = sum((1 / h ** 1.6) * np.sin(2 * np.pi * freq * h * t) * np.exp(-t * bright * h) for h in range(1, 6))
    return amp * env * s
def musicbox(freq, dur=1.2, amp=.15):
    t = np.arange(int(dur * SR)) / SR
    env = np.exp(-t * 3.2) * np.minimum(1, t / .002)
    return amp * env * (np.sin(2 * np.pi * freq * t) + .35 * np.sin(2 * np.pi * freq * 4.01 * t) * np.exp(-t * 6))
def pad(freqs, dur, amp=.05):
    t = np.arange(int(dur * SR)) / SR
    env = np.minimum(1, t / .8) * np.minimum(1, (dur - t) / .8)
    return amp * env * sum(np.sin(2 * np.pi * f * t + np.sin(2 * np.pi * .3 * t)) for f in freqs) / len(freqs)
def add(buf, start, sig, gain=1.0):
    i = int(start * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(sig)); buf[i:j] += gain * sig[:j - i]

# ---- "strange" theme (style of the user's example): near-pure sine lead that slides and wobbles between
# notes, slightly detuned, irregular short notes, soft pizzicato bass, a high bell now and then.
night_start, calm_start = L['l21'], L['l27']
def glide_tone(f0, f1, dur, amp, vib=5.5, depth=.012, detune=1.006):
    n = int(dur * SR); x = np.arange(n) / SR
    k = np.clip(x / min(.09, dur * .5), 0, 1); f = f0 + (f1 - f0) * (k * k * (3 - 2 * k))   # slide into the note
    f = f * (1 + depth * np.sin(2 * np.pi * vib * x) * np.clip(x / .15, 0, 1))             # late vibrato
    ph = 2 * np.pi * np.cumsum(f) / SR
    sig = np.sin(ph) + .35 * np.sin(ph * detune) + .06 * np.sin(2 * ph)
    env = np.clip(x / .012, 0, 1) * np.clip((dur - x) / .06, 0, 1)
    return amp * sig * env
def bell(freq, amp=.05):
    x = np.arange(int(1.6 * SR)) / SR
    return amp * (np.sin(2 * np.pi * freq * x) + .4 * np.sin(2 * np.pi * freq * 2.76 * x)) * np.exp(-x * 3.2)
# phrases: (semitone offset from root, length in 16ths); odd steps + chromatic slips = "strange"
PHR = [[(0,2),(3,1),(2,1),(7,3),(6,1),(0,2),(-1,2),(0,4)],
       [(0,1),(0,1),(8,2),(7,2),(3,1),(4,1),(3,2),(-2,6)],
       [(12,2),(11,1),(7,1),(8,2),(3,2),(2,1),(3,1),(-5,2),(0,4)],
       [(5,2),(6,2),(5,1),(1,1),(0,2),(3,3),(2,1),(0,4)]]
BASS = [0, 0, -4, -2]
def strange(t0, t1, root, bpm, amp, bells=True, sparse=1):
    s16 = 60 / bpm / 4; t = t0; p = 0; prev = midi(root)
    while t < t1 - .3:
        ph = PHR[p % 4]
        bar = t
        for beat in range(4):                                                  # bass on beats
            bt = bar + beat * 4 * s16
            if bt < t1 - .2: add(bed, bt, pluck(midi(root - 24 + BASS[p % 4] + (7 if beat == 2 else 0)), .5, amp * 1.2, 1.6))
        for k, (semi, ln) in enumerate(ph):
            if rng.random() < .12 * sparse: t += ln * s16; continue            # random gaps: irregular rhythm
            f = midi(root + semi) * (1 + rng.normal(0, .004))                 # slightly out of tune
            if t < t1 - .2: add(bed, t, glide_tone(prev, f, ln * s16 * .92, amp))
            prev = f; t += ln * s16
        t = max(t, bar + 16 * s16)
        if bells and p % 2 == 1: add(bed, bar + 14 * s16, bell(midi(root + 24 + (3 if p % 4 == 1 else 6)), amp * .7))
        p += 1
strange(0.0, night_start - .1, 69, 62, .085)                                  # day: A, ~60 bpm like the example
strange(night_start, calm_start - .1, 64, 52, .07, bells=True, sparse=2)      # night: lower, slower, emptier
# ---- section 3: lullaby (l27 -> end)
beat3 = 60 / 84
prog3 = [[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]]           # C G Am F
lull = [76, 74, 72, 74, 76, 76, 76, 74, 74, 74, 76, 79, 79, 76, 74, 72]
t = calm_start; b = 0
while t < DUR - 1.5:
    ch = prog3[(b // 4) % 4]
    if b % 4 == 0: add(bed, t, pad([midi(n) for n in ch], beat3 * 4 + .4, .045))
    add(bed, t, musicbox(midi(lull[b % 16]), 1.3, .07))
    if b % 2 == 0: add(bed, t, pluck(midi(ch[0] - 12), .8, .12, 1.5))
    t += beat3; b += 1
# fades between sections
def fade(buf, a, b_, down=True):
    i, j = int(a * SR), int(b_ * SR); r = np.linspace(1, 0, j - i) if down else np.linspace(0, 1, j - i)
    buf[i:j] *= r
fade(bed, night_start - .6, night_start - .05)
bed[int((DUR - 1.2) * SR):] *= np.linspace(1, 0, N - int((DUR - 1.2) * SR))

# ---- sound effects
def click(): x = np.arange(int(.05 * SR)) / SR; return .5 * np.sin(2 * np.pi * 1800 * x) * np.exp(-x * 120) + rng.normal(0, .12, len(x)) * np.exp(-x * 200)
def thud(): x = np.arange(int(.5 * SR)) / SR; return .8 * np.sin(2 * np.pi * (70 - 30 * x) * x) * np.exp(-x * 9)
def whoosh(d=1.2):
    n = int(d * SR); x = np.arange(n) / SR; noise = rng.normal(0, 1, n)
    k = np.convolve(noise, np.ones(40) / 40, 'same'); env = np.sin(np.pi * x / d) ** 2
    return .35 * k * env
def rumble(d=3.0):
    n = int(d * SR); x = np.arange(n) / SR; noise = np.convolve(rng.normal(0, 1, n), np.ones(400) / 400, 'same')
    return 2.5 * noise * np.minimum(1, x / .8) * np.minimum(1, (d - x) / 1.0) + .25 * np.sin(2 * np.pi * 38 * x) * np.minimum(1, x / .8) * np.minimum(1, (d - x))
def sparkle():
    out = np.zeros(int(.8 * SR))
    for i, n in enumerate((84, 88, 91, 96)): s = musicbox(midi(n), .6, .12); out[int(i * .07 * SR):int(i * .07 * SR) + len(s)] += s[:len(out) - int(i * .07 * SR)]
    return out
def snore(d=2.5):
    n = int(d * SR); x = np.arange(n) / SR
    return .25 * np.convolve(rng.normal(0, 1, n), np.ones(80) / 80, 'same') * (np.sin(np.pi * x / d) ** 2) * (1 + np.sin(2 * np.pi * 30 * x))
add(sfx, wf('l08', 'off'), click())
add(sfx, wf('l10', 'fell') + .35, thud())
add(sfx, L['l12'] + .55 * (L['l13'] - L['l12']), thud(), .6)
add(sfx, wf('l16', 'out'), click(), .8)
add(sfx, L['l18'], whoosh(1.8))
add(sfx, wf('l19', 'Shiniest'), sparkle())
add(sfx, wf('l21', 'Mine') - .2, click())
add(sfx, wf('l22', 'hill'), rumble(3.2), .9)
for i in range(6): add(sfx, L['l28'] + i * .4, click(), .5)
add(sfx, wf('l29', 'snoring') - .3, snore(2.4))
add(sfx, wf('l31', "It's"), click())

for name, buf in (('bed.wav', bed), ('sfx.wav', sfx)):
    buf = buf / max(1e-6, np.abs(buf).max()) * .8
    sf.write(os.path.join(HERE, name), buf.astype(np.float32), SR)
print('wrote bed.wav, sfx.wav', round(DUR, 2), 's')

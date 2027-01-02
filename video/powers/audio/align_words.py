"""Word timings for narration.wav: phoneme-weighted inside each line, snapped to quiet points.
usage: python align_words.py <kokoro_model_dir>  -> words.json"""
import json, os, re, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
here = os.path.dirname(os.path.abspath(__file__))
md = sys.argv[1]
k = Kokoro(os.path.join(md, "kokoro-v1.0.onnx"), os.path.join(md, "voices-v1.0.bin"))
tl = json.load(open(os.path.join(here, "timeline.json")))
audio, sr = sf.read(os.path.join(here, "narration.wav"))
env = np.convolve(np.abs(audio), np.ones(240) / 240, mode="same")   # 10 ms envelope
def quietest(t, win=.07):
    a, b = int((t - win) * sr), int((t + win) * sr)
    a, b = max(a, 0), min(b, len(env) - 1)
    return (a + int(np.argmin(env[a:b]))) / sr if b > a else t
out = []
for ln in tl["lines"]:
    words = ln["text"].split()
    w = []
    for x in words:
        clean = re.sub(r"[^A-Za-z0-9']", "", x)
        ph = k.tokenizer.phonemize(clean, "en-us") if clean else ""
        w.append(max(1, len(ph)) + (3 if re.search(r"[.,?!]$", x) else 0))
    tot = sum(w); t = ln["t0"]; d = ln["t1"] - ln["t0"]; bounds = [t]
    for x in w:
        t += d * x / tot; bounds.append(t)
    for i in range(1, len(bounds) - 1):
        bounds[i] = quietest(bounds[i])
    for i, x in enumerate(words):
        out.append({"line": ln["id"], "word": x, "start": round(bounds[i], 3), "end": round(bounds[i + 1], 3)})
json.dump({"duration": tl["duration"], "words": out, "lines": tl["lines"]}, open(os.path.join(here, "words.json"), "w"), indent=0)
print(len(out), "words; duration", tl["duration"])

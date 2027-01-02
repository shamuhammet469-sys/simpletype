# usage: python tts.py <model_dir> ; writes voice/*.wav, voice.wav and timeline.json
import json, sys, os, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
md = sys.argv[1]; here = os.path.dirname(os.path.abspath(__file__))
voice = sys.argv[2] if len(sys.argv) > 2 else "am_michael"
k = Kokoro(os.path.join(md, "kokoro-v1.0.onnx"), os.path.join(md, "voices-v1.0.bin"))
lines = json.load(open(os.path.join(here, "..", "script", "script.json")))
sr = 24000; t = 0.1; out = [np.zeros(int(sr * t), dtype=np.float32)]; tl = []
for ln in lines:
    a, sr = k.create(ln["text"], voice=voice, speed=1.14, lang="en-us")
    a = a.astype(np.float32)
    # trim silence
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 240): idx[-1] + 480]
    d = len(a) / sr
    tl.append({"id": ln["id"], "text": ln["text"], "t0": round(t, 3), "t1": round(t + d, 3)})
    out += [a, np.zeros(int(sr * ln["pause"]), dtype=np.float32)]
    t += d + ln["pause"]
out.append(np.zeros(int(sr * 0.05), dtype=np.float32))
full = np.concatenate(out)
sf.write(os.path.join(here, "narration.wav"), full, sr)
json.dump({"duration": round(len(full) / sr, 3), "lines": tl}, open(os.path.join(here, "timeline.json"), "w"), indent=1)
print("duration", len(full) / sr)

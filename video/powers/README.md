# Powers series — Blender pipeline (following the "viral Roblox shorts" tutorial)

## Folder layout (tutorial step 4)
- `research/` — reference transcripts, the beat table, look-dev stills
- `script/`   — script, shot breakdown, tagged voice script, titles
- `audio/`    — narration, word timings, music
- `blender/`  — every build/animation step as a script (rebuildable)
- `output/`   — renders and the final MP4

## Project rules
1. Every step is a script in `blender/` — nothing done by hand, so anything can be rebuilt.
2. Keep a log of what was done (`LOG.md`).
3. Only original or free-licensed assets; credit every model. No Roblox catalog items or Roblox rig files: characters use our own R6-style rig (`blender/rig.py`).
4. Stop and ask when something is blocked.

## The story formula (tutorial step 1)
"In this world, [rule about powers]" → 3 quick examples → "there's only one rule" → "but here's the weird part" →
me: the kid with the worst power + a bully with the best one → a disaster → every strong kid fails → the useless power saves everyone.
Copy the structure, never the story. ~410 words ≈ 2 min. Title: 3–6 words + one emoji. Make it a series in the same world.

## Tools set up in this environment
| Need | What we use | Status |
|---|---|---|
| Blender | `bpy` 5.3 (Python module), EEVEE on a software GPU | works: ~9 s/frame at 720x1280, 6 samples + depth of field; rendered at 12 fps and doubled to 24 |
| Roblox-style characters | `blender/rig.py` (own R6 rig) + `blender/faces.py` (16-face atlas, switch on any word) | works |
| Voice | Kokoro neural TTS (local). ElevenLabs v3 optional: needs your API key | works |
| Word timings | phoneme-weighted word times snapped to silences (Whisper models aren't downloadable here) | ready |
| Captions | 1-3 words at a time, Montserrat Black, white + black outline, one key word orange (`export.py`) | works |
| Music/SFX | generated locally | ready |
| Poly Haven / Sketchfab models | not reachable from this environment yet (hosts not allowed) | environment built from scripted models for now |

## Episode 1: "In this town, nobody has turned off a light in 80 years"
Look: matches the style references in `research/style_refs/` (kept out of git): daylight, textured grass,
brick and siding houses, blue sky with clouds, close shots with depth of field, big captions.

### Rebuild it
```bash
PY=<bpy venv>/bin/python            # Blender 5.3 as a Python module
TTS=<kokoro venv>/bin/python
cd video/powers
$TTS audio/tts.py <kokoro model dir> am_michael       # script/script.json -> audio/narration.wav + timeline.json
$TTS audio/align_words.py <kokoro model dir>           # -> audio/words.json (every word's start/end)
$TTS audio/music.py                                    # -> audio/bed.wav + audio/sfx.wav
$PY blender/faces.py blender/face_atlas.png
QA=1 $PY blender/episode.py /tmp/qa 0 1 5.5,28.5,65    # low-res QA stills at those times
PY=$PY blender/run_render.sh /tmp/frames 3             # all frames (12 fps), restarts crashed workers
python3 export.py /tmp/frames output/episode1.mp4      # captions + mix -> 1080x1920 24 fps, -14 LUFS
```
Every shot lives in `state(t)` in `blender/episode.py`, one block per script line; cuts are `wf(line, word)`, so
they land on words. To make episode 2: write a new `script/script.json`, rerun the audio steps, and replace the
shot blocks (the town, characters and lighting are reusable: same world, same series).

### Title ideas (3-6 words + one emoji)
- This Town Never Turns Off Lights 💡
- I Turned Off The Light 😨
- Never Turn Off The Lights Here 😱
- The Town That Can't Sleep 🌙

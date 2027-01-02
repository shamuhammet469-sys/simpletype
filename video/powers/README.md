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
| Blender | `bpy` 5.3 (Python module), EEVEE on a software GPU | works: ~4 s/frame at 720x1280, 4 samples (upscaled to 1080x1920) |
| Roblox-style characters | `blender/rig.py` (own R6 rig) + `blender/faces.py` (16-face atlas, switch on any word) | works |
| Voice | Kokoro neural TTS (local). ElevenLabs v3 optional: needs your API key | works |
| Word timings | phoneme-weighted word times snapped to silences (Whisper models aren't downloadable here) | ready |
| Captions | one word at a time, white with black outline, on the voice | ready |
| Music/SFX | generated locally | ready |
| Poly Haven / Sketchfab models | not reachable from this environment yet (hosts not allowed) | environment built from scripted models for now |

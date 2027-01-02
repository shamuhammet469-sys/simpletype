# Log
- Set up folders, Blender 5.3 (bpy) with EEVEE software rendering, own R6-style rig + face atlas, look-dev still research/lookdev_v1.png.

- Daylight restyle after user feedback (reference screenshots): look.py (sky/clouds, procedural grass, asphalt, brick,
  siding, lamps, hair meshes, top hat, sash, mustache), depth of field, camera-following fill light.
- episode.py rewritten: 31 lines -> ~50 shots cut on words; day/night per line; giant moved beside the town hall.
- QA in 4 rounds of stills (cameras inside houses, characters facing away, crops fixed).
- Blender sometimes dies after ~12-15 renders in one process: run_render.sh restarts workers, skipping finished frames.
- export.py: captions in the reference style, music ducked under the voice, loudnorm -14 LUFS.

# Open-loop obby short (24 s, 1080x1920, loops seamlessly)

Blocky-character obby video built with three.js, rendered frame-by-frame in headless Chromium.

**Open-loop structure:** it opens on a question ("What's inside this chest?") with a red ring around a distant chest, and the answer is held back until the end. The chest opens into a portal that teleports the player back to spawn. The final frame matches the first frame, so the video loops back into the hook with no visible cut. A progress bar and stage counter push viewers to keep watching.

Rebuild:
```
npm install
node render.js 30 ./frames      # renders 720 PNG frames + events.json
node audio.js                   # synth music + SFX synced to events, loops cleanly
ffmpeg -framerate 30 -i frames/f%05d.png -i audio.wav -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a aac -shortest openloop_obby.mp4
```
Open `scene.html` through any static server to preview it live.

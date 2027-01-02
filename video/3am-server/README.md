# "Someone joins my private server every night at 3 AM" — open-loop story short

49 s, 1080x1920, AI narrator voice (Kokoro neural TTS, voice `am_michael`), three.js with bloom, film grain and PBR lighting.

## Open-loop structure
1. **Hook (0 s):** a nameless player standing under the moon, "[Server] ??? joined the game", and the line *"Someone joins my private server every night at 3 AM."* Main question: who is it?
2. New questions keep stacking before any is answered: nobody else has the link → it has no name → it just stands there watching → it runs → a giant tower that wasn't there yesterday → a sign: *"Tomorrow I'll tell you who I am."*
3. Tension: hiding behind the door at 2:59, the door opens, the username scrambles...
4. **Payoff at 39 s:** "SuperDad_79", his dad. He works night shifts and was secretly learning the game so he could play with him.
5. **Loop:** the last line, *"And that's exactly why..."*, cuts back to the exact opening shot, so it runs straight into *"someone joins my private server every night at 3 AM."*

## Rebuild
```
npm install
python tts.py <kokoro_model_dir> am_michael   # voice.wav + timeline.json (models: github.com/thewh1teagle/kokoro-onnx releases)
node render.js 30 ./frames
node audio.js                                  # bed.wav (music + SFX, synced to the voice)
ffmpeg -i voice.wav -i bed.wav -filter_complex "[0:a]aresample=44100,aformat=channel_layouts=stereo,volume=1.6,asplit=2[v][sc];[1:a]volume=0.55[bed];[bed][sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=300[duck];[duck][v]amix=inputs=2:normalize=0,alimiter=limit=0.95" mix.wav
ffmpeg -framerate 30 -i frames/f%05d.png -i mix.wav -af loudnorm=I=-14:TP=-1 -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest 3am_server.mp4
```
Change the story by editing `script.json` and re-running the steps: the timeline follows the voice automatically.

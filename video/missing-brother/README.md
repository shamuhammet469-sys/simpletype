# "My little brother has been missing for 2 days" — open-loop story short

51 s, 1080x1920, blocky-avatar mystery story with word-by-word captions.

## How the open loop is built
| Time | Beat | Loop opened / closed |
|---|---|---|
| 0–3 s | Cold open on his hat lying in the void (a flash-forward) + "My little brother has been missing for 2 days." | **Main loop opens:** where is he? |
| 3–6 s | Message card: "don't come looking for me." | Why would he say that? |
| 9–17 s | A map that was DELETED 3 years ago, but his name is still online | How is that possible? |
| 17–24 s | Finds his hat → footsteps → a silhouette for half a second → "nobody was there" | Who was that? (it was him) |
| 24–32 s | Footprints, a door that wasn't there, a keypad: the code is MY birthday | Why my birthday? |
| 32–39 s | Pitch black, breathing... | Danger? |
| 39.5 s | Lights on: SURPRISE! A birthday party. The clock hits 12:00 AM | **Every loop closes** |
| 45–51 s | "The message. The deleted map. The footprints. All him." → "And that's exactly why..." | Flows straight back into the first line for a rewatch |

Other retention tricks: a new visual or question every 2–4 s, a clock creeping to midnight (the birthday), heartbeats under the tension beats, and a hard cut on the last line.

## Voiceover
`voiceover.srt` has every line with timestamps. Import it into CapCut (or paste the lines into its text-to-speech) to add a narrator voice. That boosts retention even more.

## Rebuild
```
npm install
node render.js 30 ./frames
node audio.js
ffmpeg -framerate 30 -i frames/f%05d.png -i audio.wav -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a aac -shortest brother_missing_2_days.mp4
```

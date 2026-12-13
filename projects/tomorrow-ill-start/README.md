# Tomorrow I'll Start — B10 Slice of Life (9:16)

20 s · 1080×1920 · 60 fps · no narration · English captions (max 2 lines) · piano BGM + Foley + ambience.

**Output:** `output/tomorrow-ill-start_9x16.mp4` · captions `output/captions.en.srt` · contact sheet `review/contact-sheet.jpg`

## Rebuild
```
cd source
python3 make_audio.py                       # writes audio/{music,effects,ambience,mix}.wav + cue-manifest.json
python3 render.py ../output/picture.mp4     # ~2.5 min, validates every pose first
ffmpeg -i ../output/picture.mp4 -i ../audio/mix.wav -c:v copy -c:a aac -b:a 192k -shortest ../output/tomorrow-ill-start_9x16.mp4
```
Needs Python 3, Pillow, NumPy, SciPy, FFmpeg. `common/` and the Poppins font (SIL OFL) come from the approved B10 seed-V3 source.
WAV stems are not committed; `make_audio.py` regenerates them deterministically.

## Cue timeline (source of truth: `source/story.py`)
| Time | Action | Camera | Caption | Sound |
|---|---|---|---|---|
| 0.0–0.9 | Seated young man looks at guitar, leans, stands | close on guitar → pull back | — | room tone, clock |
| 0.9–1.9 | 4-step walk to the guitar | wide | — | footsteps, rustle |
| 1.9–2.25 | reaches, hand stops ~7 px short | wide | — | — |
| 2.25–3.0 | phone buzzes in pocket; hand drops, phone comes up | wide | "Tomorrow." | buzz |
| 3.0–5.05 | DAY 2: reach → buzz → walks back, lies down scrolling | static wide | "Tomorrow." | flip, buzz, steps, bed creaks, piano in |
| 5.05–6.6 | DAY 3–5: stands, 2 steps, reach → TV clicks on → backs off, sits watching | static wide | "Tomorrow…" | flips, TV click + chatter, creak |
| 6.6–8.0 | DAY 6–17: reaches from bed → yawns → asleep, room dims | static wide | "Tomorrow……" | rapid flips, rustle, creak |
| 8.0–13.0 | scrolls while ageing (hair → silver, sinks, head forward); window night/day/rain/snow/sun/night; plant grows, blooms, wilts; clock spins; dust + cobweb on guitar; year card 2026→2035→2050 | slow push-in | (year card only) | accelerating ticks, rain, wind, minor piano |
| 13.0–14.75 | screen dies; sits up, takes cane, rises bent | ease back to wide | — | screen-off click, creaks, cane grab |
| 14.75–16.35 | 4 heavy cane-supported steps | wide | — | cane taps, heavy steps, piano thins |
| 15.85–17.0 | stops, still, lowers head | over-the-shoulder | "Tomorrow / never came." | near silence |
| 17.0–17.6 | inhales, blows; dust flies; sunrise begins | OTS | — | breath, dust scatter, warm pad |
| 17.6–18.3 | lets cane rest on stool, lifts guitar, sits slowly | ease to medium | — | cane knock, wood, stool creak |
| 18.28–18.85 | hand on strings, plucks high E at 18.53 | hand close-up | — | guitar pluck, hopeful chord |
| 18.85–20.0 | plays in golden light, head lifts; new sprout on the sill | wide | "Start / today." | soft strums, birds, fade out |

Loop: ends on the wide room with the guitar, cutting back to the opening close-up of the guitar.

## Publishing copy
- Post caption: `Your tomorrow is running out. ⏳ #motivation #procrastination #stickman`
- Pinned comment: `What's the thing you keep saying 'tomorrow' to?`

## Audio
All original procedural synthesis (piano, pad, Karplus-Strong guitar, filtered-noise Foley); no external recordings or samples, so no attribution is required. This does not guarantee platform Content-ID clearance. Mix: −17.3 LUFS integrated, −1.5 dBTP (measured on the encoded AAC). `voice_over=false`.

## Review status (honest)
- Technical: encoded 1080×1920, 60/1, 20.000 s, H.264 + AAC 48 kHz. All 1200 poses pass the reach check (no clamped hands/feet).
- Checked by the agent: stills/contact boards across the whole film.
- **not_checked:** normal-speed full-film playback review, final encoded listening, B10 six-gate review record. User acceptance: pending.

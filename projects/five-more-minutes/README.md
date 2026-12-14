# Five More Minutes — B10 Slice of Life (9:16)

20 s · 1080×1920 · 60 fps · no narration · English captions (max 2 lines) · piano score + Foley + ambience.

**Output:** `output/five-more-minutes_9x16.mp4` · captions `output/captions.en.srt` · contact sheet (every 0.25 s, from the encoded MP4) `review/contact-sheet.jpg` · 60 fps action strips `review/motion-strips/`

## Story
The alarm rings at 7:00; he slaps snooze. Again, again. Outside the window his train comes and goes. At 8:52 he jolts up and
runs to the window just as the next train pulls away. Next day he doesn't even try. Then every snooze becomes a jump in time:
the clock shows years (2027 → 2061), his hair goes grey, the poster slips crooked, the skyline grows. The clock dies. An old man
shuffles to the window and reaches after the last train. *Ring* — it's 7:00 again and he's young: up on the first ring, stretching
in the sunrise as the train pulls in on time.

## Rebuild
```
cd source
python3 make_audio.py                       # writes audio/{music,effects,ambience,mix}.wav + cue-manifest.json + measurements.json
python3 render.py ../output/picture.mp4     # ~2.5 min, validates every pose first (strict reach check)
ffmpeg -i ../output/picture.mp4 -i ../audio/mix.wav -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart ../output/five-more-minutes_9x16.mp4
```
Needs Python 3, Pillow, NumPy, SciPy, FFmpeg. `common/`, `rig.py` and the Poppins font (SIL OFL) come from `projects/tomorrow-ill-start/source/`
(`rig.Walk` now closes the last two steps into a standing stance). WAV stems are not committed; `make_audio.py` regenerates them deterministically.

## Cue timeline (source of truth: `source/story.py`, `source/world.py`)
| Time | Action | Camera | Caption | Sound |
|---|---|---|---|---|
| 0.00–0.55 | Clock rings 7:00 (shakes, hammer); arm winds up and slaps snooze at 0.38 | close on clock + sleeping head | "Five more / minutes." (0.46–1.45) | bell ring, slap, lullaby motif |
| 0.55–3.60 | Snoozes at 1.85 (7:05), 2.62 (7:10), 3.30 (7:15), lazier each time; the 7:05 train arrives, waits with doors, leaves | pull back → wide | "Five more…" (1.90), "…five more." (2.66) | rings, slaps, train rumble + rail clacks |
| 3.62–4.36 | Clock jumps to 8:52 (red blink), daylight; he looks, jolts up, throws the blanket, sits, stands | wide | — | blanket rustle, bed creaks, minor stab |
| 4.36–5.99 | 3 quick steps to the window; reaches after the late train as it pulls away; slumps | push in to reaction | — | footsteps, train departs, sigh |
| 6.00–8.00 | DAY 2 (cut): three snoozes, 9:14, props up, sees the train leave, flops back down | wide | "Five more minutes." (6.28) | rings, slaps, same tune slower/flatter |
| 8.00–12.62 | YEARS: each snooze flips the clock to a year (2027…2061), window jumps day/night/rain/snow, a train streaks by, hair greys, poster tilts and fades, skyline grows; reaches turn into faster taps | slow push to clock + bed | (clock years) | accelerating rings + slaps + whooshes, falling A-minor notes, rain/wind flashes |
| 12.40–13.62 | Last weak ring dies before his hand lands; display flickers out | held | — | dying ring, power-down, near silence |
| 13.62–16.05 | Old man pushes the blanket away, sits up slowly, hands on knees, rises, 3 shuffling steps | ease back to wide | — | creaks, slow steps, last train departing |
| 15.90–17.05 | At the window he reaches after the last train's tail light; head lowers | over the shoulder | "Five more minutes / cost me years." (15.95–17.05) | train fades, old sigh, soft minor pad |
| 17.05–17.92 | Flash cut: 7:00, young; he hits the alarm at 17.28, throws the blanket, sits, stands at once | close on clock → wide | — | bell ring, slap, rustle, creaks |
| 17.92–18.44 | 3 brisk steps to the window; sunrise | wide | — | footsteps, warm pad swell, birds |
| 18.68–20.00 | Arms open, big stretch into the sun (18.92), waves at the train that arrives on time and stops (19.70) | gentle push | "First ring. / Get up." (18.70–20.0) | inhale, bright major chord + motif, platform chime |

Loop: ends on the sunny room with the alarm clock in frame, cutting back to the opening close-up of the ringing clock.

## Publishing copy
- Title: `Five More Minutes… ⏰ #shorts`
- Description: `Five more minutes… every single morning. ⏰` / blank / `What do you always say "five more minutes" to? Tell me in the comments 👇` / blank / `#stickman #shorts #motivation #procrastination #morningroutine #wakeup`
- Pinned comment: `What do you always say "five more minutes" to?`

## Audio
All original procedural synthesis (piano, pad, twin-bell alarm, filtered-noise Foley, train rumble/clacks driven by the drawn train
positions); no external recordings or samples, so no attribution is required. This does not guarantee platform Content-ID clearance.
Mix: −17.1 LUFS integrated, −3.1 dBTP (measured on the encoded AAC); a transparent peak limiter on the shared gain keeps the stems
summing to the mix. `voice_over=false`. 107 cues in `audio/cue-manifest.json`, all generated from the same constants that drive the picture
(ring/slap times, walk contacts, train positions, window weather states).

## Review status (honest)
Quality gate run on 2026-12-14 by the scheduled agent:
- **Motion:** all 1200 poses pass the strict reach check (0 violations, nothing clamped). Numeric check: 0 planted-foot slides outside walks
  (an earlier sit-to-stand slide and a walk-end foot pop were found and fixed). Walks have alternating feet with toe-off/heel-strike roll;
  the snooze palm lands on the snooze bar (contact point = drawn bar); hands rest on knees when the old man rises. Fast slap wind-ups
  move up to ~55 px/frame at 1080p by design (a slap), not jitter.
- **Frames:** 80-frame contact sheet (every 0.25 s) rendered and inspected twice (pre- and post-fix), plus full-size stills of every caption,
  cut and contact moment. Fixed: clock cropped in the montage framing, knees poking through the blanket, hands-on-glass pose that read as
  a facepalm, stretch/wave arm crossing the face, twist camera leaving the actor off-frame.
- **Captions:** max 2 lines, Poppins Bold; measured glyph bounds (incl. 6 % pop overshoot) all inside x 90–990, y 260–1500; every caption
  ≥ 0.68 s; two-line captions ≥ 0.99 s.
- **Sound:** cues are generated from the same timeline (same-frame sync by construction); per-stem RMS checked per 0.5 s; no clipping;
  −17.1 LUFS / −3.1 dBTP on the final AAC.
- **Technical:** ffprobe: h264 1080×1920, 60/1, 20.000 s, AAC 48 kHz stereo, 15 MB.
- **Watched:** encoded MP4 scrubbed at 60 fps (every 2nd frame) around every action: slap, jolt, run, reach, montage taps, old rise, old walk,
  twist, end walk, stretch/wave (`review/motion-strips/`).
- **not_checked:** real-time playback with ears (the agent cannot listen; the audio was verified by measurement and cue alignment only),
  phone-screen viewing, user acceptance.

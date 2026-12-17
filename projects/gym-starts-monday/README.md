# Gym Starts Monday — B10 Slice of Life (9:16)

20 s · 1080×1920 · 60 fps · no narration · English captions (max 2 lines) · lazy lo-fi Rhodes → heartbeat pulse → warm piano + Foley + ambience.

**Output:** `output/gym-starts-monday_9x16.mp4` · captions `output/captions.en.srt` · contact sheet (every 0.25 s, from the encoded MP4)
`review/contact-sheet.jpg` · 60 fps action strips `review/motion-strips/` · full-size stills `review/stills/` · numeric checks `review/checks.txt`

## Story
Sunday night on the couch, chips in his lap, he points at the brand-new coral running shoes (price tag still on) waiting on the
floor: "Gym starts Monday." Monday (the tear-off calendar rips to MON): he leans forward, looks at them ... flops back and waves
them off: "Next Monday." Then the Mondays rip off the calendar faster (FEB → DEC; the tree outside goes bare → green → orange →
snow): every Monday a bite or a wave, the belly grows, wrappers pile up, the shoes go grey with dust and a cobweb. Next January he
tries to get up: hands on his thighs, rocks once, twice ... falls back into the couch, out of breath; the chips bag slips out of
his hand and spills on the floor. He looks at the dusty shoes. He scoots to the edge, slides his feet in (the dust bursts off),
bends over his belly and ties the laces (white bows), pushes himself up, walks to the front door and opens it into the winter
sunrise: "Monday / is today."

## Rebuild
```
cd source
python3 make_audio.py                       # audio/{music,effects,ambience,mix}.wav + cue-manifest.json + measurements.json
python3 render.py ../output/picture.mp4     # ~3.5 min, validates every pose first (strict reach check)
ffmpeg -i ../output/picture.mp4 -i ../audio/mix.wav -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart ../output/gym-starts-monday_9x16.mp4
python3 checks.py                           # reach / planted feet / walks / contacts / per-frame jumps / caption safe area
python3 sheet.py OUT.jpg 0 20 .25 10 180 [encoded.mp4]   # contact sheet
python3 strips.py MP4 OUTDIR name:t0:t1 ...                # 60 fps action strips from the encoded MP4
```
Needs Python 3, Pillow, NumPy, SciPy, FFmpeg. `common/` and the Poppins font (SIL OFL) are copied from
`projects/tomorrow-ill-start/source/`; `rig.py` and the review tools (`sheet.py`, `strips.py`, `stills.py`, `render.py`) from
`projects/call-them-later/source/`. New for this story: `story.py` (timeline, poses, bites/waves, rocks, shoe slip, lace tying,
rise, two walks, door contact, chips bag), `world.py` (living room, tear-off calendar, seasons window, couch, door + sunrise,
shoes with dust/cobweb/bows, wrappers), `scene.py` (cameras, belly, draw order, captions), `make_audio.py` (score + Foley).
WAV stems are not committed; `make_audio.py` regenerates them.

## Cue timeline (source of truth: `source/story.py`)
| Time | Action | Camera | Caption | Sound |
|---|---|---|---|---|
| 0.00–1.25 | SUN JAN 3: points at the new shoes (0.18), nods | close on him + shoes, eases wider | "Gym starts / Monday." (0.30–2.30) | arm whoosh, lazy Rhodes loop, clock ticks |
| 1.26–2.86 | two bites from the bag in his lap (crunch at 1.64, 2.42) | medium | — | bag crinkle, crunch |
| 3.00–5.20 | MON JAN 4 (page rips): leans forward to the shoes (3.42), flops back (4.16), waves them off (4.40) | slow push | "Next Monday." (4.30–5.18) | rip, couch creak, cushion thump + puff, sigh, swish |
| 5.20–9.75 | six Mondays FEB → DEC, ~0.75 s each: wave / bite alternating; belly, wrappers, dust, cobweb grow; seasons in the window | same, small push per cut | "Next Monday…" (6.80–7.46) | rip + whoosh per cut, one Rhodes note per cut, each lower |
| 9.75–11.36 | MON JAN 3 2028: hands to thighs (10.05), rock (10.40), harder rock (10.98), falls back (11.36); bag slips, spills (11.74) | push in | — | strained breaths, couch springs, big cushion thump, low piano note, bag + chips on the floor |
| 11.4–12.2 | panting; looks at the dusty shoes (11.90) | pan down to the shoes | — | panting, low note |
| 12.16–13.14 | scoots to the edge; slides each foot into a shoe (dust bursts at 12.96 / 13.14) | — | — | rustle, shoe slides, dust puffs, heartbeat pulse starts |
| 13.14–14.70 | bends over his belly; both hands at the laces, tying (13.64–14.36); bows (14.30); sits up | — | — | effort, lace pulls, bow |
| 14.84–15.56 | pushes himself up off the couch (hands on knees) | eases wider | — | effort, creak, knee pop, breath |
| 15.72–17.10 | walks to the door: 3 alternating steps, heel/toe roll | follows, wider | — | sneaker steps (first one squeaks), pulse rising |
| 17.26–17.96 | hand on the handle, opens the door (17.36–17.92): sunrise floods in | wide | "Monday / is today." (17.55–20.0) | latch, hinge creak, warm C-major chord + rising theme, birds, wind opens up |
| 18.20–19.20 | 2 steps into the doorway; stands in the light | slow push | — | steps, pad |

Loop: last frame (him standing in the open doorway, the couch empty behind him) answers the first frame (him on that couch pointing at the shoes).

## Publishing copy
- Title: `Gym Starts Monday… 🏋️ #shorts`
- Description: `Gym starts Monday. Every Monday. 🏋️` / blank / `What are you saving for "next Monday"? Tell me in the comments 👇` / blank / `#stickman #shorts #motivation #fitness #procrastination #startToday`
- Tags: stickman, gym starts monday, next monday, procrastination, fitness motivation, workout, couch potato, start today, life lesson, animated short, motivation
- Pinned comment: `What are you saving for "next Monday"?`
- TikTok caption: `Gym starts Monday… every Monday. 🏋️ What are you saving for next Monday? 👇 #stickman #fyp #gym #motivation`

## Audio
All original procedural synthesis (Rhodes-style electric piano, piano, pad, filtered-noise Foley: crunch, bag, cushion, couch
springs, breaths, shoe slides, laces, sneakers, latch, hinge, paper rip, synthetic bird chirps); no external recordings or samples,
so no attribution is required. This does not guarantee platform Content-ID clearance. `voice_over=false`. The 80 cues in
`audio/cue-manifest.json` are generated from the same constants that drive the picture.

## Review status (honest)
Quality gate run on 2026-12-17 by the scheduled agent:
- **Motion:** all 1200 frames pass the strict reach check (0 violations, nothing clamped). `checks.py` (output in `review/checks.txt`):
  0 foot slides outside the shoe-slip and walk windows; both walks alternate feet with toe-off/heel-strike roll, never both feet
  airborne, closing into a stance. Contacts: hand in the bag before every bite (gap 0–1.1) and at the mouth on every crunch (0.00);
  hands planted on the thighs through both rocks; feet exactly in the shoes after the slip (0.00); hands at the laces while tying
  (within the 3.2 tying loop); hand on the door handle through the whole swing (0.00). The chips bag no longer teleports: it slips out
  of his hand on the flop and lands on the floor (fixed during review). Largest per-frame joint moves are the head during the
  deliberate flop back into the couch (21.7 world px at 11.18 s) and the rocks; everything else is under ~20.
- **Frames:** 80-frame contact sheet from the encoded MP4, two earlier render-code sheets, and 23 full-size stills from the MP4 at
  the hook, every bite/wave beat, cuts, rocks, flop, look, slip, tying, rise, walk, handle, door open and the last frame. Fixed during
  review: actor too large and cropped on the right (cameras widened/re-centred); caption lines overlapping; knees bent too deep when
  standing (standing hip raised); head touching the left edge while tying (re-framed); bag teleport (now falls); blank calendar page at
  each cut (the old day is now printed on the flying page).
- **Captions:** max 2 lines, Poppins Bold, upper third over the wall; measured solid-ink bounds over every frame (incl. pop
  overshoot) x 152–894, y 272–506 (safe area x 90–990, y 260–1500, 0 frames outside); shortest caption 0.66 s ("Next Monday…").
  The upper captions partly overlap the small window/photo on the wall; text stays readable (dark shadow + outline).
- **Sound:** cues generated from the same constants as the picture (same-frame sync by construction); per-stem RMS checked every
  0.5 s. First encode failed the true-peak limit (+0.5 dBTP: the AAC encoder overshot on the paper-rip crackle at the 8.20 cut);
  fixed by softening the rip and lowering the limiter ceiling. Final AAC measured: **−17.4 LUFS integrated, −2.0 dBTP**.
- **Technical:** ffprobe: h264 1080×1920, 60/1, 20.000 s, AAC 48 kHz stereo, 12.7 MB.
- **Watched:** encoded MP4 scrubbed at 60 fps (every 2nd frame) around every action: hook point, bite, lean + flop, wave, montage
  cut, rocks + flop + bag, slip, tie, rise, walk, door, walk 2 (`review/motion-strips/`).
- **not_checked:** real-time playback with ears (the agent cannot listen; audio verified by measurement and cue alignment only),
  viewing on a real phone, user acceptance. Faceless style: the head is a plain disc, so "looking at" is carried by head tilt only.
  While tying, his arms overlap his shins in silhouette (the action reads from the bent pose + bows + sound, less from the hands).

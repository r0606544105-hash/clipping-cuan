# Saving It for Someday — B10 Slice of Life (9:16)

20 s · 1080×1920 · 60 fps · no narration · English captions (max 2 lines) · music-box waltz → winding-down notes → low piano →
warm swell → ukulele dance groove, plus Foley and ambience.

**Output:** `output/saving-it-for-later_9x16.mp4` · captions `output/captions.en.srt` · contact sheet (every 0.25 s, from the
encoded MP4) `review/contact-sheet.jpg` · 60 fps action strips `review/motion-strips/` · full-size stills `review/stills/` ·
numeric checks `review/checks.txt`

## Story
A young man holds a bright orange flowered shirt up in front of him and admires it ... shakes his head ("Too nice / for today.")
and folds it into a cardboard box labelled SOMEDAY on his dresser, shuts the lid and pats it. The YEAR card on the wall flips
(2029, 2035, 2044, 2056) and each time something else goes into the box: a plane ticket, a love letter, a camera, a bottle of
champagne. The window cycles through the seasons, his hair greys, his back bends, the room turns grey and the lid no longer shuts
("Someday…"). 2068: the old man pushes the lid open (dust), digs out the shirt: it is faded and full of holes, a moth flies out of
it, and the plane ticket slips out and lands on the floor, stamped EXPIRED. He looks at it and sags with a long sigh. Then the sun
breaks through the window. He looks up, straightens, pulls the old shirt on over his head, tugs the collar (dust shakes out, the
colour comes back in the sunlight) and dances: finger snaps, hip sway, ta-da arms. "Someday / is not a day."

## Rebuild
```
cd source
python3 make_audio.py                       # audio/{music,effects,ambience,mix}.wav + cue-manifest.json + measurements.json
python3 render.py ../output/picture.mp4     # ~2.5 min, validates every pose first (strict reach check)
ffmpeg -i ../output/picture.mp4 -i ../audio/mix.wav -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart ../output/saving-it-for-later_9x16.mp4
python3 checks.py                           # reach / planted feet / box + lid contacts / per-frame jumps / caption safe area
python3 sheet.py OUT.jpg 0 20 .25 10 180 [encoded.mp4]   # contact sheet
python3 strips.py MP4 OUTDIR name:t0:t1 ...                # 60 fps action strips from the encoded MP4
```
Needs Python 3, Pillow, NumPy, SciPy, FFmpeg. `common/` and the Poppins font (SIL OFL) are copied from
`projects/tomorrow-ill-start/source/`; `rig.py` and the review tools (`sheet.py`, `strips.py`, `stills.py`, `render.py`) from
`projects/gym-starts-monday/source/`. New for this story: `story.py` (timeline, ageing, item montage, lid physics + hand contact,
rummage, ticket fall, moth, sun, shirt swing-on, dance), `world.py` (bedroom, seasons window + sun, YEAR card, dresser, SOMEDAY
box + lid + contents, shirt held/worn with colour fade, ticket/letter/camera/bottle, moth, dust, snap sparks), `scene.py`
(cameras, ageing hair, worn-shirt layering, draw order, captions), `make_audio.py` (score incl. Karplus-Strong ukulele + Foley).
WAV stems are not committed; `make_audio.py` regenerates them.

## Cue timeline (source of truth: `source/story.py`)
| Time | Action | Camera | Caption | Sound |
|---|---|---|---|---|
| 0.00–0.78 | YEAR 2026, autumn: holds the orange shirt up at eye level, lifts it, admires it | close, eases wider | "Too nice / for today." (0.25–2.60) | fabric, music-box waltz in F, clock |
| 0.78–1.10 | head shake: not today | — | | soft breath |
| 1.20–1.84 | folds it down into the SOMEDAY box (hands inside the box) | | | fabric, settle thump |
| 2.10–2.40 | hand on the lid, pushes it shut (hand follows the lid) | | | lid shut |
| 2.62, 2.92 | two pats on the lid | | | pats |
| 3.20–8.20 | 4 years × 1.25 s (2029 ticket, 2035 letter, 2044 camera, 2056 bottle): page flies off the YEAR card, holds the item up, shakes head, puts it in, pushes the lid down (each time it stays more open), pats; hair greys, back bends, room greys, seasons change | small push per cut | "Someday…" (4.80–5.66) | page rip + whoosh per cut, item sound (paper/camera/glass), lid, pat; one music-box note per cut, each lower; clock ticks faster |
| 8.20–8.80 | YEAR 2068, winter: old man, stooped, white hair; the lid is propped open by the pile | slow push | | out-of-tune music box, low pad, slow clock, wind |
| 8.80–9.30 | hand on the lid, pushes it open; it falls back against the wall, dust puff | | | cardboard creak, thump, puff |
| 9.44–9.96 | both hands rummage in the box | | | rummage, bottle knock |
| 9.96–10.42 | pulls out the shirt and holds it up: faded, holes | | | fabric |
| 10.36–11.8 | a moth flies out of the shirt | | | wing flutter |
| 10.50–10.94 | the plane ticket slips out and lands on the floor: EXPIRED; he looks down at it | tilts down to the ticket | | paper flutter, tap, low piano note |
| 11.62–12.12 | shoulders sink, the shirt droops: long sigh | | | sigh, low note |
| 12.24–12.90 | the clouds part, sunlight floods the room; he looks up | eases up/wider | | warm swell, rising music-box notes, birds, wind drops |
| 12.80–13.94 | straightens up, lifts the shirt over his head, pulls it on | | | breath in, fabric swing, whoosh |
| 13.98–14.40 | tugs the collar, dust shakes out; the colour comes back (13.8–15.4) | | | collar snap, puff |
| 14.62–16.27 | dance: 4 beats, finger point up/down, hip sway, head bob, far hand on hip (feet planted) | wider | | finger snaps on every beat, floorboard, ukulele strum groove |
| 16.86–17.32 | ta-da: both arms up | slow push | "Someday / is not a day." (16.75–20.0) | big F chord, happy exhale |
| 17.32–20.0 | proud gentle sway in the sun | | | ukulele groove, fades at the end |

Loop: the last frame (old man in the orange shirt, arms up, in front of the box) answers the first (young man holding the same
shirt up in front of the same box).

## Publishing copy
- Title: `Saving It for Someday… 📦 #shorts`
- Description: `Too nice for today. Every day. 📦` / blank / `What are you saving for "someday"? Tell me in the comments 👇` / blank / `#stickman #shorts #motivation #someday #liveinthemoment #lifelesson`
- Tags: stickman, saving it for someday, someday, live in the moment, life is short, procrastination, motivation, life lesson, animated short, growing old, wear the nice shirt
- Pinned comment: `What are you saving for "someday"?`
- TikTok caption: `Too nice for today… every day. 📦 What are you saving for someday? 👇 #stickman #fyp #someday #motivation`

## Audio
All original procedural synthesis (music box, piano, pad, Karplus-Strong plucked-string ukulele, filtered-noise Foley: fabric,
cardboard, pats, paper, camera rattle, glass, rummage, moth wings, snaps, synthetic bird chirps); no external recordings or samples,
so no attribution is required. This does not guarantee platform Content-ID clearance. `voice_over=false`. The 64 cues in
`audio/cue-manifest.json` are generated from the same constants that drive the picture. Every cue gets a 1.5 ms onset ramp.

## Review status (honest)
Quality gate run on 2026-12-18 by the scheduled agent:
- **Motion:** all 1200 frames pass the strict reach check (0 violations, nothing clamped). `checks.py` (output in `review/checks.txt`):
  no walking in this story (documented: he stays at the dresser); both feet never move (0 foot moves in 1200 frames, also through
  the dance: only the hip sways). Contacts: near hand inside the box (below the rim, between the walls) at all 5 releases; hand on
  the lid (gap 0.00) during every lid close (79 frames) and the final push-open; pats land on the lid (gap ≤ 0.08). Largest per-frame
  joint moves 21.7–27 world px (fast dance/ta-da elbows, hand leaving the lid); fixed during review: a 68 px hand jump (lid reach in
  0.04 s), a 67 px elbow flip in the shirt swing and 46–55 px jumps at the dance start (re-timed montage, waypoints, gentler poses).
- **Frames:** 80-frame contact sheet from the encoded MP4, two code-rendered sheets and 36 full-size stills from the MP4 at the hook,
  every release/lid/pat, every cut, lid open, dig, pull, ticket fall/landing, sag, sun, swing-on, tug, every beat, ta-da, last frame.
  Fixed during review: knees bending backward (knee branch), far arm sticking out sideways while holding the shirt (re-posed the hold
  to eye level), ceiling band too big (lowered), head close to the caption area (cameras lowered), ticket too small (scaled up),
  moth crossing his face (re-routed), YEAR card hidden by the head at the end (moved), thin invisible lid (thicker, outlined).
- **Captions:** max 2 lines, Poppins Bold, upper third over the wall; measured solid-ink bounds over every frame (incl. pop overshoot)
  x 173–871, y 263–505 (safe area x 90–990, y 260–1500, 0 frames outside); minimum gap caption → head top 26 px; shortest caption
  0.86 s ("Someday…").
- **Sound:** cues generated from the same constants as the picture (same-frame sync by construction). First encode failed true peak
  (+6.4 dBTP from instant-onset snaps at 14.62 s); fixed with onset ramps. Final AAC measured: **−17.2 LUFS integrated, −3.4 dBTP**.
- **Technical:** ffprobe: h264 1080×1920, 60/1, 20.000 s, AAC 48 kHz stereo, 12.6 MB.
- **Watched:** encoded MP4 scrubbed at 60 fps (every 2nd frame) around every action: hook, insert, lid + pats, montage ticket,
  montage bottle, lid open, dig + pull, moth + ticket, sag + sun, swing-on, tug + dance, dance, ta-da, end (`review/motion-strips/`).
- **not_checked:** real-time playback with ears (the agent cannot listen; audio verified by measurement and cue alignment only),
  viewing on a real phone, user acceptance. Faceless style: "looking" is carried by head tilt only. At the very end the last digit
  of the YEAR card is partly behind his raised head. The moth is small (a detail, not a story beat).

# One a Day (idea slug: first-step) — B10 Slice of Life (9:16)

20 s · 1080×1920 · 60 fps · no narration · English captions (max 2 lines) · hesitant A-minor piano → tense pad on the first
push-up → bright chime on the first tally mark → a training groove that grows at every day cut (kick, clap, hats, bass,
plucks) → triumphant hit on "100" → rising plucks while he lifts the jug → warm C chord when it seats → easy ukulele
groove, plus Foley and ambience.

**Output:** `output/first-step_9x16.mp4` · captions `output/captions.en.srt` · contact sheet (every 0.25 s, from the encoded MP4)
`review/contact-sheet.jpg` · 60 fps action strips `review/motion-strips/` · full-size stills from the MP4 `review/stills/` ·
numeric checks `review/checks.txt`

## Story
DAY 1. A full 19-litre water jug waits in front of the empty dispenser. He grabs it by the neck and heaves: it barely leaves
the floor, slips back down with a thump, and he straightens up holding his lower back ("Too heavy."). He backs off four
short steps, drops into a plank and does ONE shaky push-up, kneels and chalks ONE tally mark on the huge, empty chalkboard
wall (camera pushes in on the glowing mark: "Just one."). The days flip (30, 90, 180, 270): noon, sunset, night lamp, rain;
the rep counter climbs (10-12, 23-25, 38-41, 54-57), his hips stop sagging, the reps get faster and his arms a little
thicker, and the tally marks climb the wall row by row. DAY 365: the board is full. Three crisp reps — 98, 99, 100 — he
springs up, looks up at the full wall, walks to the jug, lifts it in one smooth move, tips it neck-down onto the dispenser
(glug glug), dusts off his hands and flexes. "Small steps, / big years."

Loop: the last frame (standing tall next to the dispenser with the jug seated, in front of the chalk wall) answers the first
(same room, bent over the jug on the floor in front of the empty dispenser).

## Rebuild
```
cd source
python3 make_audio.py                       # audio/{music,effects,ambience,mix}.wav + cue-manifest.json + measurements.json
python3 render.py ../output/picture.mp4     # ~2.5 min, validates every pose first (strict reach check)
ffmpeg -i ../output/picture.mp4 -i ../audio/mix.wav -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart ../output/first-step_9x16.mp4
python3 checks.py                           # reach / planted feet / steps / floor, jug, chalk contacts / jumps / caption safe area
python3 sheet.py OUT.jpg 0 20 .25 10 180 [encoded.mp4]   # contact sheet
python3 strips.py MP4 OUTDIR name:t0:t1 ...                # 60 fps action strips from the encoded MP4
```
Needs Python 3, Pillow, NumPy, SciPy, FFmpeg. `common/` and the Poppins font (SIL OFL) are copied from
`projects/tomorrow-ill-start/source/`; `rig.py` and the review tools (`render.py`, `sheet.py`, `strips.py`, `stills.py`) from
`projects/comparison/source/`. New for this story: `story.py` (timeline; plank/push-up model pivoting on planted toes with
planted hands; squat-thrust jump back / jump in with the shoulders held over the hands; four backward steps landing toe
first; kneel with tucked toes; chalk pickup + mark; rep schedule and counter; jug model with grips in the jug frame, lift,
tip arc and seat; dust-off claps; biceps flex), `world.py` (room per time of day, window views, DAY card, chalkboard with
tally grid 8×10, chalk, mat, dispenser, translucent jug with water level, ribs, cap and glug bubbles, dust puffs, sweat),
`scene.py` (cameras, arm thickness growing with fitness, draw order, rep counter, captions), `make_audio.py` (score + Foley).
WAV stems are not committed; `make_audio.py` regenerates them.

## Cue timeline (source of truth: `source/story.py`)
| Time | Action | Camera | Caption | Sound |
|---|---|---|---|---|
| 0.00–0.84 | DAY 1: bent over the jug, hands on its neck; heave 0.12–0.62 lifts it ~14 units, shaking; it slips back down (thump 0.84) | close on him + jug | "Too heavy." (0.20–1.26) | plastic creak, strained breath, slosh, thump + slosh, sparse A-minor piano, low note on the thump, morning birds |
| 0.86–1.50 | lets go, straightens, hand on his lower back | eases wider | | defeated exhale, "ow" breath |
| 1.50–2.18 | four short backward steps (toe lands first, heel lowers) | widens to the mat + board | | 4 steps |
| 2.20–2.76 | squats, hands to the mat (2.48), feet hop back into the plank (2.76) | | | mat slap, feet land |
| 2.84–3.50 | ONE shaky push-up (down 2.84–3.08, slow shaking push up to 3.50); counter "1" | | | tense pad, strain, big exhale, counter blip, resolving piano |
| 3.56–3.96 | drops to his knees, kneels upright (toes stay planted) | | | knees on the mat |
| 3.96–4.42 | picks the chalk off the tray (4.12), draws tally mark 1 (4.24–4.42); the mark glows | pushes in on the mark (4.3–4.8) | "Just one." (3.96–4.78) | chalk click, chalk scratch, bright chime |
| 4.80 / 6.10 / 7.40 / 8.70 | cuts: DAY 30 (noon) / 90 (sunset) / 180 (night lamp) / 270 (rain); old DAY page flies off; tallies 30/90/180/270; 2–3 reps per day (10→12, 23→25, 38→41, 54→57), faster and straighter | slow push per day | | whoosh + page rip per cut, riser, training groove gaining layers each day, rep exhales + counter blips; street / evening birds / crickets / rain |
| 10.00–11.22 | DAY 365 (sunrise), board full: 98, 99, 100 | | | full groove; "100" triumphant chord + chime |
| 11.34–12.10 | jumps feet in (11.60), stands up | pulls back to reveal the full wall | | push off, feet land, deep breath |
| 12.10–12.52 | looks up at the full board, small nod | | | soft held chord |
| 12.70–13.62 | three steps to the jug (heel strikes 13.01 / 13.31 / 13.62) | moves to the jug | | footsteps |
| 13.66–14.74 | squats, hugs the jug (14.06), lifts it smoothly to chest height | | | plastic creak, slosh, easy breath, rising pad + climbing plucks |
| 14.74–15.40 | tips it over, neck down into the dispenser collar (seat 15.40) | | | slosh, collar creak, clunk, big warm C chord |
| 15.50–19.60 | glug glug: bubbles rise in the jug, dispenser level window fills | eases to the end framing | | glugs (fast then slower) |
| 15.48–16.40 | lets go, dusts off his hands (two claps) | | | 2 claps |
| 16.50–18.16 | biceps flex (other fist on the hip), holds, relaxes; stands tall | | "Small steps, / big years." (16.30–20.0) | cloth swish, content exhale, ukulele groove in C, sunrise birds |

## Publishing copy
- Title: `One Push-Up a Day… 💪 #shorts`
- Description: `One push-up. One tally mark. Every day. 💪` / blank / `What's your "one a day"? Tell me in the comments 👇` / blank / `#stickman #shorts #motivation #smallsteps #discipline #fitness`
- Tags: stickman, one a day, small steps, push ups, discipline, consistency, habits, fitness motivation, self improvement, life lesson, animated short
- Pinned comment: `What's your "one a day"?`
- TikTok caption: `One push-up a day… for a year. 💪 What's your "one a day"? 👇 #stickman #fyp #smallsteps #motivation`

## Audio
All original procedural synthesis (Karplus-Strong plucks/ukulele, piano, pad, chimes, synthetic kick/clap/hats/bass,
filtered-noise Foley: chalk scratch, plastic creak, slosh, jug thump, glugs, claps, mat slaps, footsteps, cloth, breaths;
synthetic birds, crickets, rain, street noise); no external recordings or samples, so no attribution is required. This does
not guarantee platform Content-ID clearance. `voice_over=false`. The 89 cues in `audio/cue-manifest.json` are generated from
the same constants that drive the picture.

## Review status (honest)
Quality gate run on 2026-12-20 by the scheduled agent:
- **Motion:** all 1200 frames pass the strict reach check (0 violations, nothing clamped). `checks.py` (`review/checks.txt`):
  feet never move outside the four declared windows (backward steps, jump back, jump in, walk); 0 frames with both feet off
  the floor while stepping/walking; backward steps land toe first and lower the heel, the walk uses heel strike and toe-off
  with continuous root travel. Plank: both hands on their planted floor points (gap 0.00, 456 frames), hand bottoms exactly
  on the floor; toes planted (ankles fixed) through every rep. Jug: hands on the jug grips from the grab to the seat (gap 0.00,
  131 frames; the jug drives the hands); jug neck tip lands exactly on the dispenser collar (500, 692). Chalk tip on the drawn
  line while drawing (gap 0.00). Largest per-frame joint moves: knees ≤ 37 world px during the 0.28 s squat-thrust kick
  (intentionally fast), everything else ≤ 29. Fixed during review: knees bending backwards in the squats, legs folding into
  a degenerate shape in the jump-in (re-authored with the hips piking over the planted hands), elbow flips at the jug release
  and at the flex, a head pop at the start of the walk, the jug passing in front of his face while tipping, hands not
  reaching the floor during the squat.
- **Frames:** 80-frame contact sheet from the encoded MP4, many code-rendered sheets during authoring, and 34 full-size stills
  from the MP4 (hook, heave, thump, back hold, steps, hands down, plank, rep 1, kneel, chalk, mark, every cut, reps, 100,
  jump-in, look, each heel strike, grab, lift, tip, seat, claps, flex, last frame). Fixed during review: Day-1 tally mark too
  small and hidden at the board edge (board moved right, 8×10 grid, mark glows, camera pushes in on it), rep counter over
  dense tallies (moved above the board on a dark backing), caption touching his head as he straightens (caption moved up and
  shortened), jug lift too subtle (14 units), standing posture too crouched (taller hips).
- **Captions:** max 2 lines, Poppins Bold, upper third; measured solid-ink bounds over every frame (incl. pop overshoot)
  x 167–895, y 272–507 (safe area x 90–990, y 260–1500, 0 frames outside); min gap caption → head top 20 px; shortest
  caption 0.82 s ("Just one.", 2 words).
- **Sound:** cues generated from the same constants as the picture (same-frame sync by construction). Final AAC measured:
  **−17.1 LUFS integrated, −3.9 dBTP**.
- **Technical:** ffprobe: h264 1080×1920, 60/1, 20.000 s, AAC 48 kHz stereo, 16.3 MB.
- **Watched:** encoded MP4 scrubbed at 60 fps (every 2nd frame) around every action: hook + drop, back steps + jump, rep 1 +
  kneel, chalk mark, a montage cut, final reps, jump-in + rise, walk, lift, tip + seat, dust + flex, end
  (`review/motion-strips/`).
- **not_checked:** real-time playback with ears (the agent cannot listen; audio verified by measurement and cue alignment only),
  viewing on a real phone, user acceptance. Faceless style: "looking up at the board" is carried by head tilt only. The
  straighten-up after the drop (≈0.3 s) is quick by design (a wince) but slightly abrupt. Hands on the jug hug its far side,
  so the near arm crosses in front of the jug. The arms thicken only slightly over the year.

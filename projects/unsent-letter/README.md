# Say It (idea slug: unsent-letter) — B10 Slice of Life (9:16)

20 s · 1080×1920 · 60 fps · no narration · English captions (max 2 lines) · warm-but-sad D-minor piano while he writes →
a held, unresolved chord when he hesitates → low D + falling line when the lid shuts → an 8th-note piano ostinato that
fills out every DAY cut → the music stops dead when the friend's light goes out (low hit, cold cluster) → heartbeat pulse
while he walks and knocks → warm F-major swell when the door opens, a music-box motif on the hand-over, the warm theme
through the hug. Plus Foley and ambience per season.

**Output:** `output/unsent-letter_9x16.mp4` · captions `output/captions.en.srt` · contact sheet (every 0.25 s, from the
encoded MP4) `review/contact-sheet.jpg` · 60 fps action strips `review/motion-strips/` · full-size stills from the MP4
`review/stills/` · numeric checks `review/checks.txt`

## Story
DAY 1, night. Close on his desk: he writes SORRY in big letters, puts the pen down, folds the sheet and lifts the letter
toward the window. Across the street his friend's window is lit (the friend even waves). He hesitates, lowers it,
opens a wooden box on the desk, drops the letter in and shuts the lid ("I'll send it / tomorrow."), then slumps. A
framed photo of the two friends stands on the desk. The DAY card flips (30 rain, 90 snow, 180 blossom, 270 fireflies):
every night another letter (SORRY. / I'M SORRY / MISS YOU / PLEASE); the box overflows into a leaning tower, letters
pile up on the floor; moving boxes appear in the friend's window, then a FOR SALE sign. DAY 365 (autumn leaves): the
sign says SOLD, the friend carries the last box past the window and the light goes OUT. He looks up ("Too late?"), jumps
up: the chair crashes over and the tower of letters avalanches. Cut: he walks to the friend's door with the newest
letter, knocks three times, the porch light comes on, the door opens, he hands over the letter and they hug (two pats on
the back). "Say it / before it's too late."

Loop: the last frame (two friends in the warm light of the open door at night) answers the first (him alone in the
warm lamp light at night, writing the letter he never sends).

## Rebuild
```
cd source
python3 make_audio.py                       # audio/{music,effects,ambience,mix}.wav + cue-manifest.json + measurements.json
python3 render.py ../output/picture.mp4     # ~5 min, validates every pose first (strict reach check)
ffmpeg -i ../output/picture.mp4 -i ../audio/mix.wav -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart ../output/unsent-letter_9x16.mp4
python3 checks.py                           # reach / planted feet / steps / pen, lid, knock, hand-over, hug contacts / jumps / caption safe area + head clearance
python3 sheet.py OUT.jpg 0 20 .25 10 180 [encoded.mp4]   # contact sheet
python3 strips.py MP4 OUTDIR name:t0:t1 ...                # 60 fps action strips from the encoded MP4
```
Needs Python 3, Pillow, NumPy, SciPy, FFmpeg. `common/`, `rig.py`, the Poppins font (SIL OFL) and the review tools are
copied from `projects/first-step/source/` (originally `projects/tomorrow-ill-start/source/`). New for this story:
`story.py` (timeline; seated writing with the pen tip following the word, fold, offer, lid/box contacts, montage
place/toss, pile growth, avalanche physics, chair fall, stand + turn + exit step, door walk, knocks, hand-over, the
friend (second actor), hug with pats), `world.py` (night room, desk with perspective top, sheet with the word written
progressively, letter box with hinged lid, letter tower, floor heap, desk lamp, photo frame, window with the friend's
house and lit window, seasons (rain, snow, blossom, fireflies, leaves), FOR SALE/SOLD sign, DAY card; exterior: house
facade, door with opening leaf and light spill, porch lamp, boxes, SOLD sign, knock marks), `scene.py` (cameras, draw
order, two actors with a dark contour for the hug, captions), `make_audio.py` (score + Foley).
WAV stems are not committed; `make_audio.py` regenerates them.

## Cue timeline (source of truth: `source/story.py`)
| Time | Action | Camera | Caption | Sound |
|---|---|---|---|---|
| 0.00–1.26 | DAY 1: writes S-O-R-R-Y (pen tip on the sheet, 197 frames) | close on hand + sheet | | pen scratch per letter, D-minor piano, crickets |
| 1.26–1.42 | puts the pen down | | | pen click |
| 1.46–1.82 | folds the sheet | widens | | paper fold + crease |
| 1.82–2.86 | picks up the letter, lifts it toward the window, hesitates (friend waves across the street) | window + friend's lit window | "I'll send it" (2.00) | hopeful inhale, unresolved held chord |
| 2.86–3.46 | lowers it; far hand opens the box lid (3.04–3.26); drops the letter in (release 3.46) | pushes in on the box | | lid hinge creak, letter flick |
| 3.50–3.72 | shuts the lid (clack 3.72) | | "tomorrow." (3.56–4.50) | clack, low D + falling minor line |
| 3.76–4.60 | slumps, head down | eases back | | sigh |
| 4.60 / 5.90 / 7.20 / 8.50 | cuts: DAY 30 rain / 90 snow / 180 blossom / 270 fireflies; old page flies off; writes, folds, letter onto the pile (m0/m1) or tossed onto the tower (m2/m3), glances at the window | slow push per day | | whoosh + page rip per cut, ostinato fuller each day, pen/fold/flick, rain / wind / crickets |
| 8.50– | moving boxes in the friend's window (from 180), FOR SALE sign (270), SOLD (365) | | | |
| 9.80–10.52 | DAY 365: writes SORRY, folds, holds the letter; the friend carries a box past the window | | | |
| 10.84 | the friend's light goes OUT | pushes in on the window | | light click, music stops dead, low hit + cold cluster |
| 10.90–11.06 | his head snaps up | | "Too late?" (10.88–11.50) | sharp inhale |
| 11.36–11.66 | jumps up: chair scrapes back, tips over (lands 11.80); thigh bumps the desk (11.46): the tower avalanches (11.50–12.30) | pulls back wide | | scrape, desk knock, chair crash, letter avalanche, riser |
| 11.92–12.40 | turns (arms hang straight at the flip) and steps toward the room door | | | footsteps |
| 12.40–13.40 | exterior: walks in from the right, 4 steps (heel strikes 12.65/12.90/13.15/13.40) | static, door + sign | | pavement steps, heartbeat pulse, wind + leaves, traffic hum |
| 13.76 / 13.94 / 14.12 | three knocks (knuckles on the door, knock marks) | | | 3 wood knocks |
| 14.46 / 14.62–15.06 | porch light on; door opens, warm light spills out, the friend stands in the doorway | | | click, latch, creak, warm F-major swell |
| 15.10–15.60 | holds out the letter; the friend takes it (contact 15.60) and looks down at it | | | paper flick, music-box motif |
| 16.14–16.80 | the friend steps out (2 steps), they hug | slow push in | | 2 footsteps, cloth, relieved exhale, warm theme |
| 17.70 / 18.10 / 18.50 | the friend pats his back; gentle sway; leaves fall | | "Say it / before it's too late." (16.86–20.0) | 3 pats, warm piano + pad, fade |

## Publishing copy
- Title: `I'll Send It Tomorrow… ✉️ #shorts`
- Description: `Every night, one more letter. Never sent. ✉️` / blank / `Who do you owe a "sorry" to? Tell me in the comments 👇` / blank / `#stickman #shorts #friendship #sorry #regret #lifelesson`
- Tags: stickman, say it, sorry, apology, friendship, unsent letter, regret, too late, life lesson, animated short, emotional
- Pinned comment: `Who do you owe a "sorry" to?`
- TikTok caption: `I'll send it… tomorrow. ✉️ Who do you owe a "sorry" to? 👇 #stickman #fyp #friendship #sorry`

## Audio
All original procedural synthesis (piano, pad, music box, synthetic bass/heartbeat/low hit/riser; filtered-noise Foley:
pen scratch, paper fold/flick/rip, lid creak and clack, chair scrape and crash, avalanche, footsteps, knocks, door
latch/creak, light clicks, cloth, pats, breaths; synthetic crickets, rain, wind, leaves, traffic hum); no external
recordings or samples, so no attribution is required. This does not guarantee platform Content-ID clearance.
`voice_over=false`. The 103 cues in `audio/cue-manifest.json` are generated from the same constants that drive the picture.

## Review status (honest)
Quality gate run on 2026-12-21 by the scheduled agent:
- **Motion:** all 1200 frames pass the strict reach check for both actors (0 violations, nothing clamped).
  `checks.py` (`review/checks.txt`): his feet never move outside the two declared windows (exit step, walk to the door),
  the friend's only during his 2-step window; 0 frames with both feet off the floor while walking (heel strike / toe-off
  with continuous root travel). Pen: the hand follows the written word exactly (gap 0.00, 197 frames). Lid: the far hand
  is on the lid front edge from opening to closing (gap 0.00). The letter is released inside the box mouth. Knocks:
  knuckles exactly on the door at each knock time. Hand-over: both hands on the letter (4.5 units apart = both ends of
  the 26-unit envelope). Hug: his hands on the friend's back, the friend's hands on his back. Largest per-frame joint
  moves ≤ 28 world px (startled stand-up and the quick montage letter placement). Fixed during review: knees bending the
  wrong way while seated, the forearm covering the written word (elbow raised, sheet moved right), reach failures at the
  box and while folding, nested pose specs at the stand-up, steps too long in the door walk, knock-kneed standing pose,
  leaning-back hug (torsos and hands re-authored), elbow/knee pops at the facing flip (arms straight and hips over the feet
  at the flip), lid reach too fast.
- **Frames:** 80-frame contact sheet from the encoded MP4, several code-rendered sheets during authoring and 40 full-size
  stills from the MP4 (hook, word finished, fold, offer, drop, shut, slump, every cut, toss, light out, look up,
  stand-up, avalanche, turn, walk, every knock, porch, door open, hand-over, step out, hug, pats, last frame). Fixed during
  review: the word hidden under the forearm and drawn under the folding half, his head hiding the box at the drop (head
  lifted), his head cropped at the frame edge when the light goes out (camera widened twice), "Too late?" over his head as
  he stands (moved up, shortened), the friend's snowy roof floating in the sky (house colours lifted), a hanging basket
  cluttering the hand-over (moved), empty pavement in the door scene (camera tightened), the hug reading as one blob
  (dark contour on the front actor, heads tilted apart, pats added).
- **Captions:** max 2 lines, Poppins Bold, upper third; measured solid-ink bounds over every frame (incl. pop overshoot)
  x 121–961, y 263–516 (safe area x 90–990, y 260–1500, 0 frames outside); min gap caption → head top 46 px (any head under
  the text); shortest caption 0.62 s ("Too late?", 2 words).
- **Story:** readable without sound and captions: the written SORRY, the letter lifted toward the lit window and put
  away, the growing tower, the DAY card, the moving boxes / SOLD sign, the light going out, the avalanche, the knock and
  the hug carry it.
- **Sound:** cues generated from the same constants as the picture (same-frame sync by construction). Final AAC measured:
  **−17.5 LUFS integrated, −3.2 dBTP**.
- **Technical:** ffprobe: h264 1080×1920, 60/1, 20.000 s, AAC 48 kHz stereo, 14.8 MB.
- **Watched:** encoded MP4 scrubbed at 60 fps (every 2nd frame) around every action: hook + writing, fold + offer, box
  drop + shut, a montage cut, a toss, light out, stand-up + avalanche, walk + knocks, door + hand-over, hug, end
  (`review/motion-strips/`).
- **not_checked:** real-time playback with ears (the agent cannot listen; audio verified by measurement and cue alignment
  only), viewing on a real phone, user acceptance. Known limits: the friend in the window across the street is a small
  silhouette (his wave on DAY 1 is subtle); the FOR SALE text on DAY 270 is small (the SOLD sign on DAY 365 and in the
  door scene is large); faceless style: "looking up" is carried by head tilt only; in the hug the two heads overlap (a
  dark contour separates them); the facing flip during the turn is a one-frame mirror (arms and legs nearly straight so
  it barely changes the silhouette).

# One Page (idea slug: reading-pile) — B10 Slice of Life (9:16)

20 s · 1080×1920 · 60 fps · no narration · English captions (max 2 lines) · original procedural score, Foley and ambience.

**Output:** `output/reading-pile_9x16.mp4` · `output/captions.en.srt` · contact sheet (0.25 s, from the MP4) `review/contact-sheet.jpg` ·
60 fps action strips `review/motion-strips/` · stills from the MP4 `review/stills/` · numeric checks `review/checks.txt`

## Story
Sunny morning: he admires a new red book, opens the cover a crack, snaps it shut and drops it on the pile ("I'll read it / this
weekend."), then pats it. A counter shows BOOKS 10 · PAGES READ 0. Rain, snow, blossom, sunset: every season another book, and the wall
of books climbs over the window. On a stool he shoves the last one under the ceiling and it shuts out the light. In the dark he
drops into the armchair ("So many books. / Zero stories."). Light leaks around the red book; he tugs it out, the wall wobbles but
holds, and a sunbeam falls through the gap onto his lap. He blows off the dust and reads: PAGES READ 1. "One page / is a start."

Loop: the last frame (red book open in his hands) answers the first (the same book, closed, in his hands).

## Cue timeline (source of truth: `source/story.py`)
| Time | Action | Camera | Text | Sound |
|---|---|---|---|---|
| 0.00–1.32 | admires the book, cover opens (0.55) and snaps shut (1.32) | close | "I'll read it" (0.42) | flick, sparkle, page, snap; ukulele + music box |
| 1.40–2.10 | carries it over, lands on the pile (2.10) | widens | "this weekend." (2.10–3.22) | swish, thud, puff |
| 2.46 / 2.70, 3.22 / 3.46 | pats the cover, dusts off his hands, nods | | counter 9→10 (3.67) | pats, claps, tick |
| 4.40 / 5.70 / 7.00 / 8.30 | rain / snow / blossom / sunset; book lands 5.02 / 6.32 / 7.74 / 8.90 | wider each time | BOOKS 35 / 47 / 57 / 68 | whoosh, thud, wobble, stool; ostinato up a step per season |
| 9.22 / 9.50 | two shoves; the light goes out | jolt | | thuds, low hit; the music stops |
| 10.32–10.74 | flops into the armchair | pushes in | "So many books." (10.95) "Zero stories." (11.57–12.80) | cushion, sigh, sparse piano |
| 12.20–13.08 | light leaks, he looks up, leans in, grips | | | music-box question, gasp |
| 13.16 / 13.42 / 13.62–13.98 | tug, tug, pull; the beam falls (13.72); the wall wobbles, he freezes | pulls back | | drags, creaks, crumbs, warm swell |
| 15.02–15.34 | blows off the dust | | | breath |
| 15.50–15.86 | opens the book | slow push | | page, opening tune returns slowly |
| 16.28–16.62 | turns page one | | PAGES READ 0→1 | page, chime |
| 17.10–20.0 | reads, taps his foot, turns another page (18.55) | slow push | "One page / is a start." | piano + pad, toe taps, page |

## Rebuild
```
cd source                                             # Python 3, Pillow, NumPy, SciPy, FFmpeg
python3 make_audio.py                                 # ../audio stems, mix, cue manifest, measurements (~10 s)
python3 render.py /tmp/parts ../output/picture.mp4    # ~2.7 min on 4 cores; add scene names (c1 m0 m1 m2 m3 dark) to redraw only those
ffmpeg -i ../output/picture.mp4 -i ../audio/mix.wav -c:v copy -c:a aac -b:a 192k -ar 48000 -t 20 -movflags +faststart ../output/reading-pile_9x16.mp4
python3 checks.py                                     # numeric gate
```
`common/`, `rig.py` and the review tools come from the shared base; `synth.py` is the channel's instrument/Foley toolkit taken out of
the earlier `make_audio.py`. New here: `story.py`, `world.py`, `scene.py` (light map: daylight only where books leave the window free,
sunbeam, 2x drawing for clean edges), a parallel `render.py`, `make_audio.py`, `checks.py`. WAV stems are not committed.

## Publishing copy
- Title: `I'll Read It This Weekend… 📚 #shorts`
- Pinned comment: `Which book have you been "about to read" the longest?`
- TikTok: `68 books. 0 pages read. 📚 Which book have you been "about to read" the longest? 👇 #stickman #fyp #booktok #reading`

## Audio
All original synthesis, no samples, no attribution needed (this does not guarantee Content-ID clearance). `voice_over=false`.

## Review status (honest), 2026-12-22, by the scheduled agent
- **Motion:** 0 reach violations in 1200 frames, nothing clamped. Feet move only in the tiptoe (toes planted, drift ≤ 0.2) and the
  seated toe tap (heel planted). There is no walking in this story. Hands stay on every held book (centre at most 5 units off its edge
  while the palms push, hand radius 7). Largest per-frame joint move about 27 world px (fast arm drops after a placement).
  Fixed in review: elbows flipping as hands passed the shoulder, a one-frame hand jump at 3.75, a folded far arm in the snow
  scene, the book shifting sideways as it opened.
- **Frames:** looked at the whole 80-frame sheet of the final MP4. 30 full-size stills were viewed on the encode before the last
  repairs; after them the changed poses were viewed again as test frames, plus the last frame from the final MP4.
  Fixed: see-through dusty cover, glow spilling outside the window, head near the frame edge, counter over the book.
- **Captions:** ink x 112–968, y 265–489 on every frame (0 outside the safe area); at least 49 px above his head. The counter card is
  inside the safe area and at least 14 px above head, hands and book.
- **Sound:** cues come from the same constants as the picture. Final AAC: **−17.2 LUFS, −3.1 dBTP**.
- **Technical:** h264 1080×1920, 60/1, 1200 frames, 20.000 s, AAC 48 kHz, 17.2 MB; no frozen or black stretches detected.
- **Watched:** 60 fps strips (every 2nd frame). From the final MP4: snow, stool, sit, pull, blow. The hook, placing, rain, tiptoe,
  look-up, opening and end strips were viewed on earlier encodes; the later opening repair was checked as single frames.
- **not_checked:** listening by ear, real-time playback, a real phone, user acceptance, the skill's own B10 review template and
  completeness validator. Known limits: a pulled book leaves the wall standing (cartoon physics); books in the counter are the visible
  wall only; the arm covers part of the page while turning it.

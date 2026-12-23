# Only Now (idea slug: perfect-moment) — B10 Slice of Life (9:16)

20 s · 1080×1920 · 60 fps · no narration · English captions (max 2 lines) · original procedural score, Foley and ambience.

**Output:** `output/perfect-moment_9x16.mp4` · `output/captions.en.srt` · contact sheet (0.25 s, from the MP4) `review/contact-sheet.jpg` ·
60 fps action strips `review/motion-strips/` · stills from the MP4 `review/stills/` · numeric checks `review/checks.txt`

## Story
A little house cut open at its front door: hallway left, garden right. One foot is already over the doorstep, kite in hand ("Let's go!"),
when a tiny cloud lets go of a single drop. He shuts the door ("Not perfect. / I'll wait.") and the sun comes straight back. Snow, heat
and wind each hit him in the open door (Day 94, 187, 263). The perfect day comes (rainbow, blossom, butterflies) and he sleeps through
it (Day 300). Day 365: cobwebs, a dusty kite, rain, and a duckling having the time of its life in the puddle. He opens, flinches, almost
shuts the door again, looks at the kite and walks out. The rain washes the kite's colours back, he throws it up, stomps in the puddle,
and the sun breaks through. "No perfect moment / only now."

Loop: the last frame (outside, kite flying) answers the first (stuck on the doorstep, kite in hand).

## Cue timeline (source of truth: `source/story.py`)
| Time | Action | Camera | Text | Sound |
|---|---|---|---|---|
| 0.00–0.62 | foot over the doorstep, kite up; cloud slides in | close | "Let's go!" (0.10) | skipping ukulele |
| 0.93 / 1.12 | the drop falls / plinks on his palm | | | plink, gasp |
| 1.36–2.10 | foot back, grabs the handle, slams the door (2.10) | | "Not perfect." (1.42) "I'll wait." (2.24) | swing, slam |
| 2.35–3.70 | sun returns, he nods, taps his toe | | | taps, birds |
| 3.70–5.10 | snow: opens, faceful of snow, shivers, slam 4.73 | slow push | "Too cold. / Day 94" | wind, teeth, slam |
| 5.10–6.50 | heat: opens, wilts, slam 6.13, wipes his brow | slow push | "Too hot. / Day 187" | sagging tune, sigh, slam |
| 6.50–7.90 | wind: kite streams behind him, leaf on the forehead, slam 7.53 | drifts left | "Too windy. / Day 263" | gust, flaps, slam |
| 7.90–9.30 | perfect day; asleep on the stool | | "Perfect! / Day 300" | lullaby, snore |
| 9.30–11.15 | cobweb, spider, dusty kite; duckling hops outside | push in | "Day 365. / Still waiting." | sparse piano, rain, splashes |
| 10.95 / 11.45 | quacks; he looks up (11.15–11.40) | | | quacks |
| 11.72–12.82 | stands (web snaps 11.95), opens the door | widens | | creak, tear, latch |
| 12.80–13.60 | rain in the face, flinch, door half shut | | | spray, gasp, creak |
| 13.72–14.50 | big duck splash + quack; looks at the kite; flings the door open | push in | | quack, creak, thump |
| 14.50–15.62 | four steps out: 14.78, 15.06, 15.34, 15.62 (last three in the puddle) | follows | | step, splashes |
| 15.98–16.26 | arms wide, head back, laughs | widens | | breaths |
| 16.42–17.40 | throws the kite, it climbs | widens | "No perfect moment" (17.10) | whoosh, reel, ukulele + beat |
| 17.0–18.4 | sun and rainbow | | "only now." (17.65) | shimmer, birds |
| 18.06 / 18.82 / 19.58 | stomps in the puddle, duckling hops along | slow push | | splashes |

## Rebuild
```
cd source                                             # Python 3, Pillow, NumPy, SciPy, FFmpeg
python3 render.py /tmp/parts ../output/picture.mp4    # ~2.5 min on 4 cores; add scene names (c1 snow heat wind perfect rain) to redraw only those
python3 make_audio.py                                 # ../audio stems, mix, cue manifest, measurements (~8 s)
sh build.sh                                           # mux + contact sheet
python3 checks.py                                     # numeric gate
```
`common/`, `rig.py`, `synth.py`, `render.py` and the review tools come from the shared base (rig: nested pose blends added; synth: door,
quack, splash, plink, snore, flap, reel added). New here: `story.py`, `world.py`, `scene.py`, `make_audio.py`, `checks.py`.
WAV stems are not committed.

## Publishing copy
- Title: `Waiting for the Perfect Moment… 🌧️ #shorts`
- Pinned comment: `What are you waiting for the "perfect moment" to do?`
- TikTok: `Too cold. Too hot. Too windy… 🪁 What are you waiting for the "perfect moment" to do? 👇 #stickman #fyp #motivation`

## Audio
All original synthesis, no samples, no attribution needed (this does not guarantee Content-ID clearance). `voice_over=false`.

## Review status (honest), 2026-12-23, by the scheduled agent
- **Motion:** 0 reach violations in 1200 frames, nothing clamped. Standing feet never move outside the doorstep hover, toe taps, walk and
  stomps; the walk never moves both feet at once; no sole goes below the floor. The hand is exactly on the handle whenever the door
  moves (168 frames) and always on the kite until he throws it. With the door shut nothing but the handle hand reaches it.
  Fixed in review: head through the closed door, kite hidden behind the body in the wind, a one-frame front/behind pop of the kite, head
  and elbows near the frame edge, kite tail across his face.
- **Frames:** looked at the whole 80-frame sheet and at 35 stills (in tiled overview, not each at full size) of the full encode. After that
  only the wind scene was re-rendered; its whole action strip was viewed again from the final MP4.
- **Captions:** ink x 119–960, y 260–511 on every frame (0 outside the safe area); at least 38 px above his head, 51 px from the kite.
  The hot/windy captions were recoloured because they were hard to read over the red roof.
- **Sound:** cues come from the same constants as the picture. Final AAC: **−17.2 LUFS, −3.9 dBTP**.
- **Technical:** h264 1080×1920, 60/1, 1200 frames, 20.000 s, AAC 48 kHz, 24.9 MB; no frozen or black stretches detected.
- **Watched:** 60 fps strips (every 2nd frame). On the final picture: hook, wind, stomps. Drop/slam, snow, heat, rise, door, walk and
  kite launch were viewed on the previous full encode; after it only caption colours/spacing, sky smoothness and cloud tint changed there.
- **not_checked:** listening by ear, real-time playback, a real phone, user acceptance, the skill's own B10 review template and
  completeness validator. Known limits: the duckling briefly overlaps his raised foot during stomps; "Day N" captions are up about 1 s.

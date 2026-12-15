# One More Video — B10 Slice of Life (9:16)

20 s · 1080×1920 · 60 fps · no narration · English captions (max 2 lines) · lo-fi Rhodes/piano score + Foley + ambience.

**Output:** `output/one-more-video_9x16.mp4` · captions `output/captions.en.srt` · contact sheet (every 0.25 s, from the encoded MP4)
`review/contact-sheet.jpg` · 60 fps action strips `review/motion-strips/`

## Story
3 a.m. He lies in bed holding the phone over his face; every thumb flick is a new video (the light on his face changes colour).
His arms tire and the phone drops on his face. He lifts it again. 7:00 alarm. At the office he nods off, snaps awake, and his
head lands on the desk. Night again: scrolling. Then the nights and the office days cut faster and faster while the calendar
tears itself away (JAN 2027 → JUN 2028), the mugs pile into a tower and his hair goes wild. The phone hits his face once more.
He sits up, stares at the autoplay ... and at the thin silver line of moonlight under the blinds. He gets up, walks to the
dresser, puts the phone in the drawer and shuts it (the room goes dark). He pulls the blind cord: a sky full of stars, a shooting
star, and the first sunrise he has watched in a year.

## Rebuild
```
cd source
python3 make_audio.py                       # writes audio/{music,effects,ambience,mix}.wav + cue-manifest.json + measurements.json
python3 render.py ../output/picture.mp4     # ~5 min, validates every pose first (strict reach check)
ffmpeg -i ../output/picture.mp4 -i ../audio/mix.wav -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart ../output/one-more-video_9x16.mp4
python3 checks.py                           # reach / planted-foot / prop-contact / per-frame jump checks
python3 sheet.py OUT.jpg 0 20 .25 10 180 [encoded.mp4]   # contact sheet (from the render code or from the encoded MP4)
```
Needs Python 3, Pillow, NumPy, SciPy, FFmpeg. `common/` and the Poppins font (SIL OFL) are copied from
`projects/tomorrow-ill-start/source/`; `rig.py` is the version from `projects/five-more-minutes/source/` (walk closes into a stance).
New for this story: `story.py` (timeline, poses, phone/drawer/blind contacts, calendar), `world.py` (bedroom + office sets,
phone light, drawer, blinds, sky), `scene.py` (cameras, cuts, light, captions), `make_audio.py` (score + Foley).
WAV stems are not committed; `make_audio.py` regenerates them deterministically.

## Cue timeline (source of truth: `source/story.py`)
| Time | Action | Camera | Caption | Sound |
|---|---|---|---|---|
| 0.00–1.36 | Lying in bed, phone above his face; thumb flicks at 0.20/0.55/0.90 change the video (light colour); clock 2:58 | tight close-up on head + phone | "One more / video." (0.22–1.38) | swipes, tinny video audio, lo-fi Rhodes loop |
| 1.36–1.60 | Arms sag; the phone slips and lands on his face (1.55); arms flop | close-up, small shake | — | bonk |
| 1.60–2.14 | Flinch; both hands take the phone off his face and lift it again | close-up | "One more…" (2.00–2.74) | — |
| 2.20–4.00 | Scrolls on (2.40, 2.75, 3.10, 3.42); clock 3:12 → 5:58; blue morning stripes; the phone alarm blinks at 7:00 | pull back to the bed | "…one more." (2.86–3.58) | swipes, phone alarm |
| 4.00–6.20 | Office (JAN 13): nods off, snaps awake (4.97), sinks and his head lands on the desk (5.74); mug rattles | office medium, slow push, shake on the thud | — | office HVAC, keyboards, chair creak, desk thud, mug clink |
| 6.20–7.00 | Night again, scrolling; calendar page flies off | bed | — | swipes, paper rip |
| 7.00–12.00 | 17 cuts, faster and faster (0.62 s → 0.2 s), alternating office days (head down / nodding) and nights (scrolling); 3 calendar pages fly off per cut (JAN 2027 → JUN 2028), mugs stack into a tower, hair gets wilder, phone closer to his face | alternating, slow push per cut | (calendar) | rips + whooshes per cut, one rising Rhodes note per cut, pad |
| 12.00–12.54 | The phone slips again and hits his face harder (12.38) | close, bigger shake + flash | — | harder bonk, music stops |
| 12.54–13.46 | Pushes the blanket away, sits up rubbing his face, picks up the phone, stares at the autoplay; looks up at the silver line under the blinds (13.30) | close → pans with his look | — | blanket, creak, two low piano notes |
| 13.46–14.30 | Swings to the bed edge, sits, stands, phone in hand | twist wide (bed + dresser + window) | — | creaks |
| 14.32–14.98 | 3 steps to the dresser | wide | — | footsteps on the contacts |
| 15.05–15.94 | Opens the drawer (hand on knob), drops the phone in (lands 15.66), pushes it shut: the room goes dark | push in on the drawer | — | drawer slide, phone thunk, drawer shut, video audio cut |
| 15.94–16.42 | A beat in the dark, a breath; reaches for the blind cord | drawer framing | — | long breath, near silence |
| 16.42–16.86 | Pulls the cord: the blinds rise, moonlight floods in, stars | ease to the window | — | cord zip, slat rattle, crickets + wind, warm pad |
| 17.10–20.00 | Hands on the sill, head up; shooting star (17.72); the sky warms, the sun rises over the city | slow push to a close two-shot (him + window) | "One more video, / or one more sunrise?" (17.92–20.0) | shimmer, F-major piano theme, exhale, first birds |

Loop: the last frame (his head lit gold by the window) rhymes with the first (his head lit blue by the phone), and cuts back to it.

## Publishing copy
- Title: `One More Video… 📱 #shorts`
- Description: `One more video… every single night. 📱` / blank / `What keeps you scrolling at 3 a.m.? Tell me in the comments 👇` / blank / `#stickman #shorts #doomscrolling #screentime #sleep #motivation`
- Tags: stickman, one more video, doomscrolling, screen time, phone addiction, sleep, 3am, scrolling, motivation, life lesson, animated short
- Pinned comment: `What keeps you scrolling at 3 a.m.?`
- TikTok caption: `One more video… every night. 📱 What keeps you scrolling at 3 a.m.? 👇 #stickman #fyp #doomscrolling #screentime`

## Audio
All original procedural synthesis (Rhodes-style electric piano, piano, pad, filtered-noise Foley: swipes, bonks, paper rips,
drawer, blinds, crickets, birds); no external recordings or samples, so no attribution is required. This does not guarantee
platform Content-ID clearance. `voice_over=false`. Cues in `audio/cue-manifest.json` are generated from the same constants that drive the
picture (swipe times, bonk times, walk contacts, drawer/blind times, cut times). Loudness: see review below.

## Review status (honest)
Quality gate run on 2026-12-15 by the scheduled agent:
- **Motion:** all 1200 poses pass the strict reach check (0 violations, nothing clamped). `checks.py`: 0 planted-foot slides
  outside the walk; the far hand sits exactly on the drawer knob for the whole open/close (gap 0.00) and the near hand on the blind
  cord while pulling (0.00); the phone stays between both hands while held (0.00). Walk: 3 alternating steps with toe-off/heel-strike
  roll, closing into a stance. Fast moves were found and slowed (hands snapping to the phone at 1.72 s and on the bonks: 60 → 28 world px
  per frame; office head snap 45 → under 28). Largest remaining per-frame move: the arms flopping as the phone slips (28 world px).
- **Frames:** 80-frame contact sheet from the encoded MP4 (`review/contact-sheet.jpg`) plus three earlier render-code sheets, and full-size
  stills of every caption, cut and contact (bonks, regrab, alarm, nod snap, desk thud, sit-up, drawer grab/open/drop/close, cord, blinds, sunrise).
  Fixed during review: actor too small in the bed shots (zoom raised to 1.85–2.3), calendar under the hook caption and over his head,
  feet poking out of the blanket, oversized torn pages covering the actor, phone held in the hidden far hand during the drawer beat
  (swapped to the near hand), drawer box reading as a black square, phone screen facing away from him while sitting, end caption too wide,
  clock cropped, calendar cropped in the night montage, sun hidden behind the skyline, moon still bright at sunrise.
- **Captions:** max 2 lines, Poppins Bold; measured solid-ink bounds over every frame (incl. pop overshoot) inside x 106–946, y 270–546
  (safe area x 90–990, y 260–1500); shortest caption 0.72 s, two-line captions 1.16 s and 2.08 s.
- **Sound:** 140 cues generated from the same constants as the picture (same-frame sync by construction); per-stem RMS checked per 0.5 s;
  no clipping (sample peak 0.64). Final AAC measured: −17.1 LUFS integrated, −3.7 dBTP.
- **Technical:** ffprobe: h264 1080×1920, 60/1, 20.000 s, AAC 48 kHz stereo, 18.4 MB.
- **Watched:** encoded MP4 scrubbed at 60 fps (every 2nd frame) around every action: bonk 1, regrab, nod + desk thud, montage cuts, bonk 2,
  sit-up, rise + walk, drawer, blinds, shooting star/dawn (`review/motion-strips/`).
- **not_checked:** real-time playback with ears (the agent cannot listen; audio verified by measurement and cue alignment only),
  phone-screen viewing, user acceptance. The far (back) arm opening the drawer is partly hidden behind the body; the drawer motion
  and the phone drop are what carry the beat.

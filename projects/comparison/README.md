# Stop Watching (idea slug: comparison) — B10 Slice of Life (9:16)

20 s · 1080×1920 · 60 fps · no narration · English captions (max 2 lines) · glossy plucked "feed" loop → thin detuned echo
in the dark → low piano when the screen dies → silence + wall clock → warm swell when the blind snaps up → plucked
watering arpeggio + leaf chimes → easy ukulele groove, plus Foley and ambience.

**Output:** `output/comparison_9x16.mp4` · captions `output/captions.en.srt` · contact sheet (every 0.25 s, from the encoded MP4)
`review/contact-sheet.jpg` · 60 fps action strips `review/motion-strips/` · full-size stills from the MP4 `review/stills/` ·
numeric checks `review/checks.txt`

## Story
A young man stands in his sunny living room scrolling his phone; other people's perfect lives pop out of the screen as glowing
feed cards (beach, party, new car, trophy) — "Their lives / look so good." The sun glares on his screen, so he pulls the roller
blind half down. The DAY card flips (38, 94, 167, 243): through the gap under the blind a sunset, a rainbow ("Meanwhile…"),
a starry night and rain go by unseen; the plant next to him loses a leaf each time, droops and browns; he hunches deeper over the
glowing screen while the room goes dark. DAY 365: blind fully down, one leaf left. It trembles, falls, drifts and lands right on
his phone screen: the glow goes out. He flinches, looks at it, puts the phone in his pocket (the leaf slides to the floor), looks at
his dying plant, tugs the blind ring: the blind snaps up, sunlight floods in, he shades his eyes, stands tall. He waters the plant;
it straightens, turns green, grows its leaves back and blooms. He touches a leaf; a bird lands on the ledge outside.
"Stop watching, / start living."

Loop: the last frame (standing tall in the sunny room next to the green plant in front of the window) answers the first (same
room, same plant, same window, him bent over the phone).

## Rebuild
```
cd source
python3 make_audio.py                       # audio/{music,effects,ambience,mix}.wav + cue-manifest.json + measurements.json
python3 render.py ../output/picture.mp4     # ~3 min, validates every pose first (strict reach check)
ffmpeg -i ../output/picture.mp4 -i ../audio/mix.wav -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart ../output/comparison_9x16.mp4
python3 checks.py                           # reach / planted feet / ring, can, phone, leaf contacts / per-frame jumps / caption safe area
python3 sheet.py OUT.jpg 0 20 .25 10 180 [encoded.mp4]   # contact sheet
python3 strips.py MP4 OUTDIR name:t0:t1 ...                # 60 fps action strips from the encoded MP4
```
Needs Python 3, Pillow, NumPy, SciPy, FFmpeg. `common/`, `rig.py`, the Poppins font (SIL OFL) and the review tools are reused from
`projects/saving-it-for-later/source/` (originally `projects/tomorrow-ill-start/source/`). New for this story: `story.py` (timeline,
feed cards, blind + pull ring physics with hand contact, plant model: stems, leaf droop/fall/regrowth, bloom; last-leaf flight onto
the phone, watering can carried from its handle, bird), `world.py` (living room, window views per day: sunny, sunset, rainbow,
stars, rain, grey/sunrise; roller blind, DAY card, cabinet, pot, plant, can + water stream, phone, 12 kinds of feed cards),
`scene.py` (cameras, draw order, captions), `make_audio.py` (score + Foley). WAV stems are not committed; `make_audio.py`
regenerates them.

## Cue timeline (source of truth: `source/story.py`)
| Time | Action | Camera | Caption | Sound |
|---|---|---|---|---|
| 0.00–1.60 | DAY 1, sunny: scrolls; thumb flicks at 0.10 / 0.70 / 1.30 each pop a feed card (beach, party, car) | close on phone + cards, eases wider | "Their lives / look so good." (0.25–2.70) | swipe + pop per card, bright plucked loop, birds |
| 1.62–2.00 | sun glares on his screen, he turns his head away | | | shimmer, breath |
| 1.86–2.62 | far hand to the blind ring, pulls it: blind half down (hand on the ring, gap 0) | | | ring click, cord zip, roller |
| 2.86 | back to the phone, trophy card | | | swipe + pop |
| 3.20–8.20 | 4 days × 1.25 s (38 sunset, 94 rainbow, 167 stars, 243 rain): DAY page flies off, a leaf falls off the plant, 2 flicks + cards, he hunches deeper, small sigh; room darkens, plant droops/browns | small push per cut | "Meanwhile…" (4.62–5.66) | cut whoosh, page rip, leaf fall + land, sigh, loop detunes/thins, descending piano per cut, evening breeze / drips / crickets / rain |
| 8.20–9.50 | DAY 365, dark, blind down, lit by the phone only; 2 flicks; last leaf trembles (8.60) | slow push in | | detuned echo loop, low pad, wall clock |
| 9.50–10.50 | the last leaf falls and lands on the phone screen | push to the phone | | leaf flutter, 3 falling music-box notes, tap |
| 10.50–10.96 | screen glow dies, cards fade; flinch, looks at the leaf | | | low piano, glow-off blip, startled breath |
| 11.00–11.56 | phone into his pocket; the leaf slides to the floor | | | cloth, leaf lands |
| 11.48–12.40 | looks at the plant; far hand to the ring, tugs it down (hand on the ring, gap 0) | | | ring click, cord zip |
| 12.40–13.10 | lets go: blind snaps up, sunlight floods in, room turns warm | widens | | roller ratchet, whoosh, thump, warm swell + F chord, birds |
| 12.56–13.50 | shades his eyes, then stands tall and looks out | | | deep breath |
| 13.42–14.56 | hand on the watering can's handle, lifts it over the pot, tilts it | push toward the plant | | tin clink, slosh, plucked arpeggio |
| 14.52–16.06 | water pours into the pot; 14.80–16.40 plant straightens, greens, leaves regrow; 15.90–16.50 flower blooms | | | water stream, rustle, one chime per leaf, bloom pop, F chord |
| 16.04–16.66 | untilts, sets the can back down, lets go | | | tin on wood |
| 17.06–17.46 | touches a leaf (it bounces) | eases back to the opening framing | "Stop watching, / start living." (16.85–20.0) | leaf rustle, ukulele groove |
| 17.70–20.0 | a bird lands on the ledge outside; he stands tall, gentle sway | | | wings, birds, content exhale, groove fades |

## Publishing copy
- Title: `Stop Watching Their Lives… 📱 #shorts`
- Description: `Their lives look so good… and yours is right next to you. 🌱` / blank / `What would you do today if you put your phone down? Tell me in the comments 👇` / blank / `#stickman #shorts #motivation #comparison #screentime #lifelesson`
- Tags: stickman, comparison, stop comparing, social media, screen time, phone addiction, start living, motivation, life lesson, animated short, self improvement
- Pinned comment: `What would you do today if you put your phone down?`
- TikTok caption: `Their lives look so good… 📱 What would you do today if you put your phone down? 👇 #stickman #fyp #comparison #motivation`

## Audio
All original procedural synthesis (Karplus-Strong plucks/ukulele, piano, pad, music box, filtered-noise Foley: swipes, card
pops, cord, roller ratchet, leaves, cloth, tin, water stream with bubbles, wings; synthetic birds, crickets, rain, drips); no
external recordings or samples, so no attribution is required. This does not guarantee platform Content-ID clearance.
`voice_over=false`. The 86 cues in `audio/cue-manifest.json` are generated from the same constants that drive the picture.

## Review status (honest)
Quality gate run on 2026-12-19 by the scheduled agent:
- **Motion:** all 1200 frames pass the strict reach check (0 violations, nothing clamped). `checks.py` (`review/checks.txt`):
  no walking in this story (documented: he stays at the cabinet); both feet never move (0 foot moves in 1200 frames). Contacts:
  far hand on the blind's pull ring while pulling (gap 0.00, 36 frames, both pulls); near hand on the can's handle from grab to
  release (gap 0.00, 169 frames; the can is driven by the hand); the last leaf lands exactly on the phone (gap 0.00); the touch
  hand is 2.4 units from the leaf blade. Largest per-frame joint moves ≤ 23.7 world px. Fixed during review: a 55 px far-elbow
  flip when the shading hand came down (re-routed through a forward waypoint) and a 27 px hand jump on the first ring reach
  (slower reach).
- **Frames:** 80-frame contact sheet from the encoded MP4, two code-rendered sheets and 32 full-size stills from the MP4 (hook,
  every card pop/cut, glare, ring pulls, montage, leaf on phone, pocket, tug, snap, shade, can grab/lift/pour, growth, bloom,
  set-down, touch, last frame). Fixed during review: invisible pull cord (moved off the window frame, outlined), left plant stem
  crossing the phone, DAY card and feed cards cut at the left frame edge, plant too small, last leaf too small to cover the
  screen, water stream too thin, captions wider than the safe area.
- **Captions:** max 2 lines, Poppins Bold, upper third over the wall; measured solid-ink bounds over every frame (incl. pop
  overshoot) x 136–947, y 266–506 (safe area x 90–990, y 260–1500, 0 frames outside); min gap caption → head top 34 px;
  shortest caption 1.04 s ("Meanwhile…").
- **Sound:** cues generated from the same constants as the picture (same-frame sync by construction). Final AAC measured:
  **−17.2 LUFS integrated, −2.8 dBTP**.
- **Technical:** ffprobe: h264 1080×1920, 60/1, 20.000 s, AAC 48 kHz stereo, 13.5 MB.
- **Watched:** encoded MP4 scrubbed at 60 fps (every 2nd frame) around every action: hook, glare + cord, montage cut, leaf fall,
  pocket, tug + snap, shade + look out, can lift, pour + growth, set-down + touch, end (`review/motion-strips/`).
- **not_checked:** real-time playback with ears (the agent cannot listen; audio verified by measurement and cue alignment only),
  viewing on a real phone, user acceptance. Faceless style: "looking" is carried by head tilt only. While the leaf lands, the
  phone is close to his head, so the leaf passes in front of the head for ~0.3 s. The bird is small (a detail, not a story beat).

# Call Them Later — B10 Slice of Life (9:16)

20 s · 1080×1920 · 60 fps · no narration · English captions (max 2 lines) · lo-fi Rhodes → warm piano score + Foley + ambience.

**Output:** `output/call-them-later_9x16.mp4` · captions `output/captions.en.srt` · contact sheet (every 0.25 s, from the encoded MP4)
`review/contact-sheet.jpg` · 60 fps action strips `review/motion-strips/` · full-size key stills `review/stills/`

## Story
Split screen. Top: Mom in her warm kitchen. Bottom: him at his desk, laptop open. Mom calls; his phone buzzes on its
stand: **MOM**. He glances and taps red. Upstairs the line goes dead: she lowers the phone and looks at it ("Busy"), then
puts it back. Next month he declines without even looking; then he lets it ring out. The months cut faster (his wall
calendar tears MAR 2027 → FEB 2029, the season changes in her window, his mugs and papers pile up), and she gets older:
silver hair, a rounder back, a cane by the table. Her calls get rarer; then she only holds the phone in her lap, thumb over
the button, and puts it down. Then nothing. His phone stays dark. Her kitchen is dark, the chair empty in the moonlight.
He looks at the silent phone, closes the laptop, picks the phone up and calls **her**. Her phone lights up on the empty
table: **SON**. It rings... the hall light comes on and she walks in with her cane, slowly, picks it up and answers. The line
between the two panels glows gold, the sun rises in her window, both rooms warm up.

## Rebuild
```
cd source
python3 make_audio.py                       # audio/{music,effects,ambience,mix}.wav + cue-manifest.json + measurements.json
python3 render.py ../output/picture.mp4     # ~3.5 min, validates every pose first (strict reach check)
ffmpeg -i ../output/picture.mp4 -i ../audio/mix.wav -c:v copy -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart ../output/call-them-later_9x16.mp4
python3 checks.py                           # reach / planted feet / walk / prop contacts / per-frame jumps / caption safe area
python3 sheet.py OUT.jpg 0 20 .25 10 180 [encoded.mp4]   # contact sheet
python3 strips.py MP4 OUTDIR name:t0:t1 ...                # 60 fps action strips from the encoded MP4
```
Needs Python 3, Pillow, NumPy, SciPy, FFmpeg. `common/` and the Poppins font (SIL OFL) are copied from
`projects/tomorrow-ill-start/source/`; `rig.py` is the shared rig (walk closes into a stance) with one addition: `H()`
head-relative hand targets (phone at the ear). New for this story: `story.py` (timeline, two actors, calls, phones, cane walk),
`world.py` (kitchen + desk sets, readable phone screens, laptop lid, seasons), `scene.py` (split-screen cameras, divider
"line", captions), `make_audio.py` (score + Foley). WAV stems are not committed; `make_audio.py` regenerates them.

## Cue timeline (source of truth: `source/story.py`)
| Time | Action | Camera | Caption | Sound |
|---|---|---|---|---|
| 0.00–0.98 | Mom on the phone (top). His phone buzzes on its stand: MOM; he glances (0.50), reaches, taps red (0.98) | bottom close on phone + hands, pulls back after the tap | "Later, Mom." (0.30–1.70) | vibration pulses, typing, lo-fi Rhodes |
| 0.98–2.60 | Screen "Declined"; Mom hears it, lowers the phone, looks ("Busy"), puts it on its stand (2.40) | seated two-panel framing | — | end tone, busy beeps in her earpiece, phone on stand |
| 2.60–4.60 | APR (day video meeting): she dials (taps), listens; he taps red without looking (3.55); she puts it down (4.54) | same, slow push | "Later." (3.28–4.25) | dial taps, meeting voices, buzz, end tone, busy beeps |
| 4.60–6.60 | JUN, late night: it rings; he glances (4.92) and looks away; rings out (5.90, "Missed"); phone to her lap | same | "Later…" (5.10–5.95) | buzz, typing, rustle |
| 6.60–8.55 | SEP / DEC / APR 2028: three fast cuts; declined, missed, missed; she ages, cane appears by the table | synchronised cuts in both panels | (calendar) | page rip + whoosh per cut, one rising Rhodes note per cut |
| 8.55–10.60 | AUG / NOV / FEB 2029: she holds the phone in her lap (thumb hovers), puts it down, looks at the snow; his phone stays dark | cuts | — | notes thin out |
| 10.60–12.00 | Dark kitchen, empty chair in moonlight, dark phone. He stops typing and stares at the silent phone (11.15) | slow pushes | — | silence: wind, clock ticks every second, laptop fan |
| 12.00–12.42 | He closes the laptop (hand on the lid all the way down) | bottom eases wider | — | lid shuts, fan stops |
| 12.70–13.92 | Takes the phone off the stand, holds it up: MOM; taps green (13.40: "calling…"), phone to his ear | — | — | rustle, dial tap |
| 14.10 / 15.10 / 16.10 | Her phone rings on the empty table (SON, jitters); the divider pulses blue with each ring | top pulls back at 14.3 | — | ringtone + buzz (her side), ringback in his ear |
| 14.42–16.30 | Hall light comes on; she walks in with her cane: 5 slow alternating steps, cane planted between steps | wide kitchen | — | switch, slippers on each contact, cane taps |
| 16.30–17.14 | Leans over the table, takes the phone (16.56), answers (16.66), lifts it to her ear | eases to medium | — | click, answer tap, warm swell |
| 16.80–20.00 | He lifts his head and sits back; she straightens, little nods; divider glows gold; sunrise in her window; both rooms warm | slow pushes | "Call them / while they can answer." (17.35–20.0) | warm F-major piano theme, relieved breath, chair creak |

Loop: the last frame (both on the phone, the line glowing) rhymes with the first (her on the phone, his phone buzzing).

## Publishing copy
- Title: `Call Them Later… 📞 #shorts`
- Description: `"Later, Mom." Until one day, the phone stops ringing. 📞` / blank / `Who should you call today? Tell me in the comments 👇` / blank / `#stickman #shorts #family #mom #callyourmom #motivation`
- Tags: stickman, call your mom, family, mom, parents, later, busy life, life lesson, motivation, animated short, emotional
- Pinned comment: `Who should you call today?`
- TikTok caption: `"Later, Mom." Until the phone stops ringing. 📞 Who should you call today? 👇 #stickman #fyp #family #callyourmom`

## Audio
All original procedural synthesis (Rhodes-style electric piano, piano, pad, filtered-noise Foley: phone vibration, end
tones, busy beeps, typing, ringtone, ringback, footsteps, cane taps, clock); no external recordings or samples, so no
attribution is required. This does not guarantee platform Content-ID clearance. `voice_over=false`. The 83 cues in
`audio/cue-manifest.json` are generated from the same constants that drive the picture (call windows, taps, typing
windows, cuts, lid, rings, walk contacts, cane plants, answer).

## Review status (honest)
Quality gate run on 2026-12-16 by the scheduled agent:
- **Motion:** all 1200 frames of both actors pass the strict reach check (0 violations, nothing clamped). `checks.py`:
  0 foot slides outside the walk (seated feet fixed, her feet fixed before/after the walk); walk: 5 alternating steps with
  toe-off/heel-strike roll, never both feet airborne, closing into a stance; cane handle stays in her far hand (gap 0.00) and the
  tip is planted between steps. Contacts: decline taps land on the red button (gap 0.00 at 0.98/3.55/6.95), hand on the
  lid while closing (0.00), hand on the phone at pickup (0.00) and at her grab (0.00), and when she sets it on the stand (0.00).
  Her post-walk reach and phone lift were slowed after the first pass (15.6 → under 12 world px/frame). Largest remaining per-frame
  move: his quick tap at 6.87 s (12.9 world px).
- **Frames:** 80-frame contact sheet from the encoded MP4 (`review/contact-sheet.jpg`) plus three earlier render-code sheets, and
  full-size stills from the MP4 at every tap, the lid, pickup, dial, first ring, hall light, walk, grab and answer, and the end caption
  (`review/stills/`). Fixed during review: his arm hid the MOM phone (phone now stands at the near desk edge, hand drawn over it only
  while touching); empty phone stand read as an odd object; a skirt shape that read as shorts (removed); the empty chair was off-frame
  and the night kitchen nearly black (reframed, moonlight on the chair); she ended up standing inside the table (table moved); calendar
  cropped at the left edge; heads under the Shorts top bar (top camera lowered); table photo read as a wall socket (redrawn).
- **Captions:** max 2 lines, Poppins Bold, on the divider between the panels; measured solid-ink bounds over every frame (incl. pop
  overshoot) x 104–952, y 855–1074 (safe area x 90–990, y 260–1500); shortest caption 0.85 s (one short word), two-line caption 2.65 s.
- **Sound:** cues generated from the same constants as the picture (same-frame sync by construction); per-stem RMS checked every 0.5 s
  (intended near-silence 11–14 s holds only wind, fan and clock). Final AAC measured: −17.0 LUFS integrated, −3.8 dBTP.
- **Technical:** ffprobe: h264 1080×1920, 60/1, 20.000 s, AAC 48 kHz stereo, 13.8 MB.
- **Watched:** encoded MP4 scrubbed at 60 fps (every 2nd frame) around every action: tap 1, tap 2, ring-out, montage cuts, lid,
  pickup + dial, walk, grab + answer (`review/motion-strips/`).
- **not_checked:** real-time playback with ears (the agent cannot listen; audio verified by measurement and cue alignment only),
  viewing on a real phone, user acceptance. While at the ear the phone covers most of the face (readable as "on the phone", but it
  hides the head tilt a little). During 14–16.6 s his panel is mostly still on purpose (waiting); the motion is in her panel.

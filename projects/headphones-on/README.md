# They Won't Wait (idea slug: headphones-on) — B10 Slice of Life (9:16)

20 s · 1080×1920 · 60 fps · no narration · English captions (max 2 lines) · original procedural score, Foley and ambience.

**Output:** `output/headphones-on_9x16.mp4` · `output/captions.en.srt` · contact sheet (0.25 s, from the MP4) `review/contact-sheet.jpg` ·
60 fps action strips `review/motion-strips/` · stills from the MP4 `review/stills/` · numeric checks `review/checks.txt`

## Story
A park bench under a tree. He sits there with big headphones on, nodding to his music. A puppy bounces against his leg with a squeaky
ball: "Play with me?" One finger, eyes on the phone: "After this song." The tree goes through its seasons and the dog grows up and goes
grey, but the answer stays the same: he brushes the ball away with his foot (Year 2, a bird has moved in on his head), turns the volume up
while the dog stands on his lap (Year 5, leaves on his head), does not see it lie down (Year 9, snow on his head). Year 12: ivy has grown
up his leg and the battery dies. Headphones off, silence, and he finds the old dog next to the ball, eyes shut. He kneels and strokes its
head: nothing. He squeezes the ball: an ear pricks up. Again: the head comes up, the tail thumps. He throws it, the sun breaks through and
the old dog leaps like a puppy and brings it back. "They won't / wait forever."

Loop: the last frame (dog on his leg with the ball) answers the first (puppy on his leg with the ball).

Sound idea: until 9.78 s everything outside the song is muffled, as he hears it. When the battery dies the song stops dead and the
real world becomes clear.

## Cue timeline (source of truth: `source/story.py`)
| Time | Action | Camera | Text | Sound |
|---|---|---|---|---|
| 0.00–0.78 | puppy bounces against his leg, ball in mouth | close | "Play with me?" (0.10) | headphone song (120 bpm), pats, pants |
| 1.02 / 1.30 / 1.52 | drops the ball; barks twice | | | squeak, 2 barks (muffled) |
| 1.62–2.70 | "one moment" finger; puppy sits (2.20), tilts its head (2.84), nudges the ball (3.24) | slow pull | "After this song." (1.66) | cloth, whine, sniff |
| 3.80–5.40 | rolls the ball to his foot, barks 4.42 / 4.62, foot brushes it away 4.80 | slow push | "Later. / Year 2" | steps, barks, squeak |
| 5.40–7.00 | paws on his lap 5.66, shakes him, volume up 6.26, drops down 6.58–6.84 | slow push | "One more song. / Year 5" | song gets louder, whine |
| 7.00–8.70 | drops the ball 7.42, lies down 7.72–8.22 | slow push | "Not now. / Year 9" | hoarse squeak, sigh, wind |
| 8.70–9.78 | same bench, ivy; battery low 9.30, dead 9.78 | wide | "Year 12." (8.78) | beep, power-down, silence |
| 10.22–11.18 | taps the cup twice, slides the headphones to his neck | still | | taps, creak |
| 11.42–12.78 | sees the dog; petals fall, ivy snaps (12.22), kneels | push in | "Hey, buddy..." (11.66) | piano, rip, knee |
| 13.02 / 13.34 / 13.60 | strokes its head; nothing happens | close | | cloth, one low piano note |
| 14.00–14.92 | picks up the ball; squeak 14.34 → ear up; squeak 14.74 → head up | close | | 2 squeaks, music box |
| 15.02–15.66 | tail thumps ×3, both get up, light turns gold | widens | | thumps, whine, plucks |
| 16.22–17.34 | throws; dog turns and gallops; bounce 16.70; leap and catch 17.10; lands | widens, follows | "They won't" (17.00) | whoosh, ukulele, gallop, squeak |
| 17.42–18.46 | trots back, paws on his leg | closes in | "wait forever." (17.70) | trot, pat |
| 18.46–20.00 | he strokes its head, happy hops 18.90 / 19.30 / 19.70, hearts | slow push | | panting, birds |

## Rebuild
```
cd source                                             # Python 3, Pillow, NumPy, SciPy, FFmpeg
python3 render.py /tmp/parts ../output/picture.mp4    # ~4 min on 4 cores; add scenes (y2) or one-second parts (last_08) to redraw only those
python3 make_audio.py                                 # ../audio stems, mix, cue manifest, measurements
sh build.sh && python3 srt.py                         # mux + contact sheet, subtitles
python3 checks.py                                     # numeric gate
```
`common/`, `rig.py`, `render.py` and the review tools come from the shared base; `synth.py` gained bark, squeaky ball, whine, sniff, paws,
muffling, battery beep and power-down. New here: `story.py` (including a reusable dog rig with trot, sit, lie and leap), `world.py`,
`scene.py`, `make_audio.py`, `checks.py`. WAV stems are not committed.

## Publishing copy
- Title: `After This Song… 🎧🐶 #shorts`
- Pinned comment: `Who has been waiting for you to look up?`
- TikTok: `"After this song…" 12 years later. 🎧🐶 Who has been waiting for you to look up? 👇 #stickman #fyp #dog #doglover`

## Audio
All original synthesis, no samples, no attribution needed (this does not guarantee Content-ID clearance). `voice_over=false`.

## Review status (honest), 2026-12-25, by the scheduled agent
- **Motion:** 0 reach violations in 1200 frames, nothing clamped. His feet never move outside the kneel, the stand-up and the brushing foot.
  Dog paws are planted during trot and gallop; while it lies down and gets up a grounded paw slips up to 2.5 units per frame for 8 + 3
  frames. Hands stay on the dog's head while he strokes it (within 6.3 units). Fixed in review: far hand poking out at hip height, elbow
  snaps, ball hidden behind the dog, head cropped in the wide shot, petals sitting on his blank face, a cloud stuck behind his head.
- **Frames:** looked at the whole 80-frame sheet of the final MP4 and at 18 stills (tiled overview; three enlarged).
- **Captions:** ink x 98–983, y 274–522 on every frame (0 outside the safe area); at least 24 px above his head.
- **Sound:** cues come from the same constants as the picture. Final AAC: **−17.0 LUFS, −3.9 dBTP**.
- **Technical:** h264 1080×1920, 60/1, 1200 frames, 20.000 s, AAC 48 kHz, 20 MB; no black frames; two near-still holds of about 0.1 s
  (11.1 and 14.2 s, both in the silent part).
- **Watched:** 60 fps strips (every 2nd frame) of hook, finger, Year 5, battery, kneel, squeeze and return from the encoded film; the throw
  after its last fix as every 6th frame. Year 2 and Year 9 strips were studied on the first encode; afterwards only the caption size
  and a cloud changed there, plus the dog's paw lift when it lies down.
- **not_checked:** listening by ear (above all the synthesised barks, squeaks and whines), real-time playback, a real phone, user
  acceptance, the skill's own B10 review template and completeness validator. Known limits: the dog's turn is a fast flat flip (about
  0.15 s); its rump is cut by the frame edge while it lies down; the ground and the lying dog sit low, partly behind the Shorts UI.

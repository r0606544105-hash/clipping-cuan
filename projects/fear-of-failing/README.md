# Fail Loudly (idea slug: fear-of-failing) — B10 Slice of Life (9:16)

20 s · 1080×1920 · 60 fps · no narration · English captions (max 2 lines) · original procedural score (with a wordless synthesised
singer), Foley and ambience.

**Output:** `output/fear-of-failing_9x16.mp4` · `output/captions.en.srt` · contact sheet (0.25 s, from the MP4) `review/contact-sheet.jpg` ·
60 fps action strips `review/motion-strips/` · stills from the MP4 `review/stills/` · numeric checks `review/checks.txt`

## Story
A little theatre seen from the wings: red curtain left, one microphone in a spotlight, a full house behind it. He strides out, song sheet
in hand ("My turn!"). One man in a bowler hat coughs, everybody looks, and he scurries back behind the curtain ("What if I fail? / Next
time."). Every night he gets less far while the seats empty: the mic squeals (Night 12), the notes fall off his page (Night 31), only one
foot comes out and the last man leaves (Night 58). Night 100: nobody left. So he sings. His voice cracks, the broken note clunks on the
floor, he hides behind the sheet. Then one pair of hands claps: the kid with the pompom hat, who was in the same seat every night (the
pompom is visible in the "empty" hall all along). He throws the sheet away, grabs the stand and sings out loud; the lights come on, the
exit door opens and people drop back into their seats. "Fail loudly, / not silently."

Loop: the last frame (lit stage, singing at the mic) answers the first (stepping out towards the same mic).

## Cue timeline (source of truth: `source/story.py`)
| Time | Action | Camera | Text | Sound |
|---|---|---|---|---|
| 0.00–0.95 | walks out from behind the curtain | mid | "My turn!" (0.10) | fanfare, steps, applause |
| 1.30 / 1.52 | cough, cough; everybody looks; he flinches, trembles | push in | "What if I fail?" (1.52) | coughs, gasp, rustle |
| 2.35–3.00 | scurries backwards, peeks round the curtain | back | "Next time." (2.80) | steps, curtain swish |
| 3.70–5.20 | touches the mic (4.00): squeal; audience covers its ears; retreat | drifts left | "They'll laugh. / Night 12" | squeal, thump, swish |
| 5.20–6.70 | the notes slide off the page (5.44); "?"; retreat | still | "I'll forget. / Night 31" | falling notes, ticks |
| 6.70–8.20 | one foot out, spotlight finds it, foot back (7.42); last man leaves | still | "Not ready yet. / Night 58" | toe taps, seat, swish |
| 8.20–9.62 | dark hall; exit door falls shut (8.85); peeks | wide | "Night 100." (8.42) "Nobody left." (9.04) | slam, piano |
| 9.62–11.12 | four slow steps to the mic | follows | | steps |
| 11.38 / 11.62 / 11.84 | hand on the stand (web tears); tap, tap | | | thumps |
| 12.20–13.14 | three small notes; the third cracks (12.98) | push in | | wordless voice |
| 13.32 | the broken note clunks on the stage; hides behind the sheet | | | clunk, silence |
| 13.78–15.30 | kid pops up, claps at 14.10, 14.40, 14.70, 15.00, 15.30 | tilts to the kid | | claps, one tone each |
| 14.88–15.24 | throws the sheet over his shoulder (lands 16.70) | widens | | whoosh, paper |
| 15.72 / 15.90 | second hand on the stand; sings; footlights on | snaps wide | | song, 150 bpm |
| 16.70–18.70 | exit door opens, twelve listeners drop in on the beat | slow push | "Fail loudly," (16.60) "not silently." (17.30) | seats, claps |

## Rebuild
```
cd source                                             # Python 3, Pillow, NumPy, SciPy, FFmpeg
python3 render.py /tmp/parts ../output/picture.mp4    # ~6 min on 4 cores; add scenes (n2) or one-second parts (last_08) to redraw only those
python3 make_audio.py                                 # ../audio stems, mix, cue manifest, measurements
sh build.sh && python3 srt.py                         # mux + contact sheet, subtitles
python3 checks.py                                     # numeric gate
```
`common/`, `rig.py`, `render.py` and the review tools come from the shared base; `synth.py` gained voice, cough, squeal, hand clap,
applause, curtain, mic thump and clunk. New here: `story.py`, `world.py`, `scene.py`, `make_audio.py`, `checks.py`, `par.py`, `sheetof.py`,
`srt.py`. WAV stems are not committed.

## Publishing copy
- Title: `What If I Fail? 🎤 #shorts`
- Pinned comment: `What would you try if you weren't afraid to fail?`
- TikTok: `100 nights too scared to sing. 🎤 What would you try if you weren't afraid to fail? 👇 #stickman #fyp #motivation`

## Audio
All original synthesis, no samples, no attribution needed (this does not guarantee Content-ID clearance). `voice_over=false`; the singer is
wordless and synthesised.

## Review status (honest), 2026-12-24, by the scheduled agent
- **Motion:** 0 reach violations in 1200 frames, nothing clamped. Standing feet never move outside walks, the foot test and the beat
  taps; no walk frame moves both feet at once; no sole goes below the floor. Hand exactly on the curtain edge while he hides (257 frames)
  and exactly on the stand while he holds it. Head never overlaps the mic. Fixed in review: elbow flips when the hand passed the shoulder,
  head over the mic during the slow walk, an arm that seemed to grow out of his head in the last pose, blown-out kid's coat.
- **Frames:** looked at the whole 80-frame sheet of the final MP4 and at 21 stills (tiled overview; three at full size).
- **Captions:** ink x 105–983, y 262–599 on every frame (0 outside the safe area); at least 18 px above his head.
- **Sound:** cues come from the same constants as the picture. Final AAC: **−17.1 LUFS, −3.3 dBTP**. The synthesised voice was only checked
  numerically (right pitches, clearly present in the mix).
- **Technical:** h264 1080×1920, 60/1, 1200 frames, 20.000 s, AAC 48 kHz, 23 MB; no frozen or black stretches detected.
- **Watched:** 60 fps strips (every 2nd frame) of the hook, retreat, squeal, falling notes, foot test, slow walk, mic taps, crack, claps,
  toss, song and ending; the toss, song and ending again after the last fix.
- **not_checked:** listening by ear (above all the wordless voice and the soft mic squeal), real-time playback, a real phone, user
  acceptance, the skill's own B10 review template and completeness validator. Known limits: the thrown sheet hangs beside his head for
  about half a second before it flutters down; "Night N" captions are up about 1 s; floor and footlights sit behind the Shorts UI.

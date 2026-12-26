# Everyone at 6 AM vs Me 🌅 (VERSUS comeback series, STILLRISE)

Original 9:16 stickman short: 38 s + 2 s STILLRISE logo sting (40 s file), 1080×1920, 60 fps, no narration,
no music (effects and ambience only; the owner can add a platform sound). One cinematic world: a sleeping city
before dawn, a cut-away house where the two roommates sleep, a long hill road with a bus stop under a streetlight
and the hilltop "SUNRISE POINT". Edited to the approved v2 standard (`projects/my-friends-vs-me`) with the
`editing-animasi-sinematik` rules. Shot list: `SHOTS` in `source/story.py` (24 shots, all moving).

| Time | Chapter | Beat |
|---|---|---|
| 0–1.8 s | (cold open) | CU legs shaking in the rain 10 m from the top, red "99%", "Come on" … the foot slips → cream flash |
| 1.8–7.6 | THEY LAUGHED. | Yellow "4:30 AM", alarm; house wide "I'm running to the top" → whip to the hill (blue "SUNRISE POINT 12 km") → roommates sit up "At 4 AM? HAHA!" "You'll be back in 10 minutes" → CU "Watch me" |
| 7.6–12.6 | THE RUN. | Side tracking "Step by step" → roommates laughing at their phones "He's still running? lol" → extreme wide crane over the hill |
| 12.6–18.6 | 99%... | Rain, dutch low angle "Almost there" → CU legs, red 99% → two 6-frame flash shots (foot slips, face) → tumble "NO!!" → white impact flash → 1.6 s total silence push-in |
| 18.6–23.6 | ROCK BOTTOM. | Desaturated; his phone lights "lol come home" / "told you. HAHA" → extreme wide at the bus stop in the rain "Maybe they're right" … "No" |
| 23.6–28.9 | ONE MORE TRY. | Low-angle get-up "One more try" → run → dawn crane → CU legs at the top again, red 99% "Please" |
| 28.9–38 | I WOKE UP. | White flash, colour returns: sunrise at the top, yellow "6:00 AM", phone photo, arms up "I made it" → his photo lands in the roommates' chat, they sit up "Wait" "He did it?!" → pull-out → fade → "What would YOU wake up for?" |

Gauge on the left: EVERYONE 0% (they never leave bed) vs ME %.

Checks: 0 rig violations over every frame (STRICT reach); h264 1080×1920 60/1, 2401 frames, 40.02 s with sting, AAC;
−18.4 LUFS / −2.3 dBFS peak (no music, by design); total silence 17.05–18.70 s; `cek_editing.py` run (it detects
only 12 of the 24 cuts because the dark rainy shots are similar); contact sheets reviewed (`review/board1-3.jpg`,
`review/final_sheet.jpg`) and a 20 fps run-cycle strip (`review/run_60fps.jpg`). Fix after the first render: the
side-tracking shots were reframed so the captions no longer cover the legs. Not done: real-time playback with sound.

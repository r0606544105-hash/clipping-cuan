# Motivation vs Ego vs Obsession vs Discipline ⚔️ (VERSUS series, STILLRISE)

Original 9:16 stickman short: 38 s + 2 s STILLRISE logo sting (40 s file), 1080×1920, 60 fps, no narration, no music
(effects + ambience only). One cinematic world: 1,000 stone steps up a cliff to a gate, lanterns, night → storm →
sunrise. Four climbers in their colours: MOTIVATION gold, EGO violet, OBSESSION red, DISCIPLINE cyan (hero).
Camera built for tension: whip-tilt and whip pan with directional motion blur, a crash zoom on Obsession at 99%,
rolling dutch angles that swing during the CUs, storm shake, two 6-frame flash shots, 1.6 s of total silence,
pull-out ending. 28 shots, all moving (`SHOTS` in `source/story.py`).

Revision 2 (more realistic world, `source/realism.py`): stone block courses, worn tread lips, moss, chips, puddles
with rain ripples, lantern light pools and wet reflections, rising embers, drifting clouds and fog banks, pine ridge,
three-depth rain with splashes on the steps, lens drops on storm close-ups, contact shadows, actors shaded by the
mood (cool night, grey storm, warm sunrise, lantern rim light, wet edge sheen), a hanging-lantern gate with a paper
rope. Ego's phone now shows a live counter (1.2K → 0) with floating comments. Running arms pump naturally, Discipline
turns back and actually takes Obsession's hand, and Obsession's gauge reaches 99% exactly when the label does.

| Time | Chapter | Beat |
|---|---|---|
| 0–1.8 s | (cold open) | CU Obsession one step from the top in the rain, red 99%, "Almost there!!" … his legs buckle |
| 1.8–7.6 | THE START. | Yellow "2 HOURS EARLIER"; Motivation hype-jumps "LET'S GOOO!" → whip-tilt to the gate (blue "1,000 STEPS") → Ego filming himself, mocks "You? Too slow lol" → whip pan as Motivation and Obsession bolt "I'll never stop" → CU Discipline "One step at a time" |
| 7.6–12.6 | THE CLIMB. | Fast tracking on the sprinters "Fastest wins!" → Ego climbing on camera "Look at me!" → extreme wide crane, four dots on the gauge |
| 12.6–17.6 | THE STORM. | Rain: Motivation sits "Not today..." → Ego's live: blue "LIVE · 0 VIEWERS", phone dies, "Nobody's watching?" → Discipline passes them in the rain "Keep going" |
| 17.6–23.6 | 99%... | Crash zoom on Obsession at the top, red 99% "Almost there!!" → "I can't..." → flash shots → tumbles to the landing "NO!!" → silence → Discipline arrives |
| 23.6–28.9 | ONE MORE STEP. | Discipline offers a hand "Get up" → climbs on → dawn crane → CU at 99% "One more step" |
| 28.9–38 | DISCIPLINE WINS. | White flash, sunrise at the gate (yellow "SUNRISE"), arms up "Every single day" → Motivation looks up "Wait..." → Obsession "Discipline won?!" → pull-out → "Which one are YOU?" |

Checks (revision 2 re-render, 17 min): 0 rig violations over every frame; h264 1080×1920 60/1, 2401 frames, 40.02 s with sting, AAC; −18.2 LUFS /
−2.5 dBFS peak (no music, by design); total silence 21.05–22.70 s; `cek_editing.py` run (dark rainy shots hide many
cuts from its detector); contact sheets (`review/board1-2.jpg`, `review/final_sheet.jpg`) and a 15 fps strip of the
crash zoom (`review/crashzoom_strip.jpg`) reviewed. Not done: real-time playback with sound.

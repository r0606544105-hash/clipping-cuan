# Motivation vs Discipline vs Obsession: 365 Days (VERSUS 365 series, episode 1)

B10 Slice of Life, 9:16, 1080×1920, 60 fps, 31.5 s, no narration, English captions.

This is the base and quality bar for the daily **VERSUS 365** series on The Quiet Stickman.

- **Look:** three stacked lanes, each with one white stickman whose glow and headband are in the lane colour:
  - MOTIVATION: gold;
  - DISCIPLINE: cyan;
  - OBSESSION: red.
- **Counters:** each lane has a push-up counter on the left.
- **Day jumps:** black title cards take the story from DAY 1 → 30 → 120 → 240 → 365.
- **Type:** Anton for DAY, labels and counters; Poppins Bold for captions.
- **Original arc:** obsession burns out, discipline finishes.

## Story

| Time | Day | Motivation | Discipline | Obsession |
|---|---|---|---|---|
| 0–8 | 1 | 12 eager reps, then flops: “Too hard.” | calm tempo, “10 a day.” | frantic: “Again. Again.” |
| 8.9–12.9 | 30 | kneels on his phone: “I'll start Monday.” | 600 → “Same as yesterday.” | 3,000 → “No rest days.” |
| 13.8–18.1 | 120 | “New me!”, 3 reps, flops: “…never mind.” | 2,400 → | 12,000 → shaking, sweat, “More. MORE.” (rain) |
| 19.0–23.7 | 240 | phone: “Tomorrow.” | 4,800 → “Still here.” | frantic set, stuck mid-rep, arms buckle at 21.84 s: “Burned out.” (lane goes grey) |
| 24.6–31.5 | 365 | “Motivation starts it.” | 7,300 → “Discipline finishes it.” | kneeling, holding his arm: “Obsession burns out.” |

The ending header reads “Show up anyway.” and the camera pushes slowly in on the Discipline lane.

## Sound (no voice)

- **Music:** tension pad and a heartbeat pulse that speeds up each day (72 → 108 bpm), then stops dead at the burnout.
- **After the burnout:** an ear ring, then near silence.
- **Day 365:** warm piano (Am–F–C–G–C) with a final shimmer.
- **Foley:**
  - a counter tick per rep, pitched per lane;
  - rep thuds and breaths;
  - lane switch-on clicks;
  - card whooshes and hits;
  - phone pings, rain on day 120, collapse drops.
- **Cue list:** `audio/cue-manifest.json`.

## Files

- `output/versus-365_9x16.mp4`: full mix (the one uploaded to YouTube).
- `output/versus-365_9x16_nomusic.mp4`: effects and ambience only, −18.2 LUFS, for adding a TikTok or Shorts sound when posting manually.

## Publishing copy

- **Title:** Motivation vs Discipline vs Obsession: 365 Days 💪 #shorts
- **Pinned comment:** Which one are you on day 1… and on day 365?
- **TikTok:** Motivation vs Discipline vs Obsession 💪 Who lasts 365 days? 👇 #stickman #fyp #discipline #motivation

## Checks (2026-12-25)

**Technical:** h264 1080×1920 60/1, 1890 frames, 31.50 s, AAC 48 kHz 256 kbps, 10 MB.

**Loudness:** −16.5 LUFS integrated, true peak −1.9 dBTP.

**Motion:**
- The reach check runs on every pose of all three actors in every frame (STRICT): 0 violations.
- Feet and hands stay planted in plank and kneel poses.

**Frames:**
- Contact sheet every 0.25 s (`review/final_sheet_*.jpg`) plus transition boards (`review/board*.jpg`).
- Problems found and fixed:
  - kneeling poses not drawn (an RGBA overwrite bug);
  - kneeling heads touching the lane top;
  - title cards fading back to the previous day;
  - the final push-in crop going out of bounds.

**Captions:** max 2 lines, left column x 18–190 of 540 and the header, all above y 1500 of 1920.

**Not checked:**
- The audio was not listened to in real time; only levels and cue timing were checked.
- The 60 fps motion was judged from contact sheets, not from live playback.

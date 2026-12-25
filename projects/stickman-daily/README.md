# The Quiet Stickman — daily production rules

Read by the scheduled daily run. Channel: **The Quiet Stickman**.
**Since 2026-12-26 nothing is uploaded automatically**: the owner removed the YouTube connection from Windsor.ai
(to use Windsor for another channel). Claude never uploads or posts anywhere for this channel. Each run makes
tomorrow's video and sends the finished MP4 to the owner in the Claude conversation; the owner downloads it, adds
a sound of their choice and posts it to YouTube Shorts / TikTok himself.

## Daily flow (fires 15:10 WIB = 08:10 UTC, into the owner's Claude conversation)

### Make tomorrow's video (take your time; quality over speed)
**Format since 2026-12-26: the "VERSUS 365" series** (owner's choice). Three glowing stickmen, three stacked lanes,
one rep/score counter per lane, days jumping on black title cards (DAY 1 → 30 → 120 → 240 → 365), ending one line
per lane. The base and quality bar is `projects/versus-365/` (Motivation vs Discipline vs Obsession, push-ups).
2. Pick the first idea in the **"Versus 365 series"** section of `ideas.md` whose slug is not in `log.md` or `queue.json`.
   (The older single-actor ideas in the first section are no longer used unless the owner asks.)
3. Produce it with the `motion-kece-by-alb` skill, style **B10 Slice of Life** (read the skill's B10 workflow first):
   9:16, 1080x1920, 60 fps, 25–35 s, no narration, short English captions (max 2 lines, Anton for DAY/labels/counters,
   Poppins Bold for captions), procedural Foley/ambience and NO music (the owner adds his own sound). Copy `projects/versus-365/source/` to
   `projects/<slug>/source/` and re-author story.py (the three roles, their activity, rep schedules, counters,
   collapses/turning points, captions, cues) and adapt scene.py/make_audio.py (lane names, colours, props, effects,
   effects). Each idea needs its own activity, props and acting, and its own ending lesson; never copy another
   channel's video, title or lines. Keep the lane layout: text only in the left column (x 18–190 of 540) and the
   header, actors in the lanes, nothing important below y 1620 or in the right-hand button rail.
   Structure: hook in the first second (lanes switch on + a question) → DAY 1 contrast → day jumps where the roles
   split apart → a visible turning point (someone quits / burns out / breaks through) → DAY 365 result → one line per
   lane, then a 1-line closing header.
   **Make it as gripping as possible (owner's request):** something surprising happens in the first second (a lane
   switches on with a fail, a crash, a counter race); the counters race against each other so the viewer keeps
   watching to see who wins; at least one big visible turning point (a collapse, a topple, a breakthrough) with a
   hit sound; each episode has its own activity, props, lane accents and effects so no two look alike; the ending
   lines are short and punchy and the last frame invites a comment; keep it 26–32 s with no dead seconds.
   **Title style:** relatable "everyone vs me" / role comparisons where the hero is the different one (see the style
   note in ideas.md). The hero lane is always the bottom lane and always cyan.
   **Title:** use the exact title from ideas.md for the episode (they are planned ahead and all different);
   otherwise every episode gets its own title built from its three roles, e.g.
   `Spender vs Saver vs Investor: 365 Days 💰 #shorts` (≤ 60 chars). Never reuse a title (check `log.md` and
   `queue.json`); vary the hook word ("365 Days", "1 Year Later", "Who Wins?", "Day 1 vs Day 365") and the emoji.
   **One version only, without music:** the owner adds his own sound. `make_audio.py` builds the effects and ambience
   (counter ticks, breaths, card hits, collapses, rain…) and the deliverable is `output/<slug>_9x16.mp4` with the
   no-music mix (`audio/mix_nomusic.wav`, about −18 LUFS). Do not encode a full-mix version.
4. Run the **quality gate** (below), fix everything it finds, and re-run it on the repaired range. Then write
   `projects/<slug>/README.md` (cue table, publishing copy, honest review status), commit and push the project with
   the final MP4, and add a queue entry with `"status": "ready"` plus title/description/tags/pinned_comment, then
   deliver it (steps 5–6).
   If after a real repair effort it still fails, add it as `"status": "needs_review"` with the reasons, and report it.

### Quality gate (all must pass before a video is marked ready)
- **Motion:** every pose passes the reach check (0 violations, no clamping); feet stay planted when standing
  (no sliding), walks have alternating feet and heel/toe roll, hands actually touch what they hold (phone, prop,
  door), nothing passes through the body or furniture; every second something meaningful moves (actor, prop,
  light, weather or camera), but nothing jitters.
- **Frames:** render a contact sheet every 0.25 s (80 frames) and LOOK at all of it, plus full-size stills at each
  caption, each cut and each contact moment. Fix: cropped heads/hands, props drawn in the wrong layer, the actor
  off-screen, empty or dead compositions, caption over the head/face area or over the key action.
- **Captions:** max 2 lines, inside the 9:16 safe area (keep text between y=260 and y=1500 of 1920
  and 90 px from the sides: the Shorts/TikTok UI covers the bottom and right), on screen long enough to read
  (>= 0.6 s per short line), timed to the action they name.
- **Story:** understandable with the sound off and without the captions; the twist is visible in the action.
- **Sound:** every visible action that makes noise has its cue on the same frame (from the cue manifest); no music
  in the deliverable; no clipping. Loudness of the final AAC: -17 to -19 LUFS integrated, true peak <= -1.0 dBTP.
- **Technical:** ffprobe shows h264 1080x1920, 60/1, 25–35 s, AAC 48 kHz; MP4 under 100 MB.
- **Watch it:** play/scrub the encoded MP4 at normal speed via extracted frames at 60 fps around every action, not
  just stills; record in the project README what was and was not checked.

### Delivery (replaces publishing)
5. Mark the queue entry `"status": "delivered"` (with the commit SHA) and commit + push.
6. Send the MP4 to the owner with SendUserFile (display "attach" so it downloads), and give in Indonesian:
   - title (≤ 60 chars, never used before), YouTube description, 8–12 tags, comment to pin, TikTok caption
     (hook + question + 3–5 hashtags incl. #stickman #fyp, ≤ 150 chars);
   - **3 sound recommendations** that fit the episode's mood (mood, tempo, 2–3 search keywords for the TikTok sound
     picker and YouTube "Add sound"/Audio Library). Do not invent song titles or claim something is trending without
     a live source; describe genre/mood/keywords instead;
   - the suggested posting time (19:00 WIB) and what was checked / not checked.
   Also give the download link `https://github.com/r0606544105-hash/clipping-cuan/raw/<commit-sha>/<path-to-mp4>`.
7. Never call any upload or posting tool for this channel.

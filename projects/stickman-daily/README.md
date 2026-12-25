# The Quiet Stickman — daily production rules

Read by the scheduled daily session. Channel: **The Quiet Stickman** (Windsor.ai YouTube account id **197651**).
**Never** upload to account 190818 (that is the owner's other account / CuanToon; it is posted manually).

## Daily flow (fires 15:10 WIB = 08:10 UTC, right after the Windsor.ai daily quota resets)
Quality comes first: every run uploads a video that was finished and reviewed the day before, then spends the
rest of the run making **tomorrow's** video carefully. A video that fails the quality gate is never uploaded.

### Part A — publish today's video
1. Take the first `queue.json` entry with `"status": "ready"` and upload it (steps 5–7 below). Upload nothing that is
   not `ready`. If no entry is ready, skip Part A, say so in the report, and go on to Part B.

### Part B — make tomorrow's video (take your time; quality over speed)
**Format since 2026-12-26: the "VERSUS 365" series** (owner's choice). Three glowing stickmen, three stacked lanes,
one rep/score counter per lane, days jumping on black title cards (DAY 1 → 30 → 120 → 240 → 365), ending one line
per lane. The base and quality bar is `projects/versus-365/` (Motivation vs Discipline vs Obsession, push-ups).
2. Pick the first idea in the **"Versus 365 series"** section of `ideas.md` whose slug is not in `log.md` or `queue.json`.
   (The older single-actor ideas in the first section are no longer used unless the owner asks.)
3. Produce it with the `motion-kece-by-alb` skill, style **B10 Slice of Life** (read the skill's B10 workflow first):
   9:16, 1080x1920, 60 fps, 25–35 s, no narration, short English captions (max 2 lines, Anton for DAY/labels/counters,
   Poppins Bold for captions), original procedural music/Foley/ambience. Copy `projects/versus-365/source/` to
   `projects/<slug>/source/` and re-author story.py (the three roles, their activity, rep schedules, counters,
   collapses/turning points, captions, cues) and adapt scene.py/make_audio.py (lane names, colours, props, effects,
   music mood). Each idea needs its own activity, props and acting, and its own ending lesson; never copy another
   channel's video, title or lines. Keep the lane layout: text only in the left column (x 18–190 of 540) and the
   header, actors in the lanes, nothing important below y 1620 or in the right-hand button rail.
   Structure: hook in the first second (lanes switch on + a question) → DAY 1 contrast → day jumps where the roles
   split apart → a visible turning point (someone quits / burns out / breaks through) → DAY 365 result → one line per
   lane, then a 1-line closing header.
   **Title:** every episode gets its own title built from its three roles, e.g.
   `Spender vs Saver vs Investor: 365 Days 💰 #shorts` (≤ 60 chars). Never reuse a title (check `log.md` and
   `queue.json`); vary the hook word ("365 Days", "1 Year Later", "Who Wins?", "Day 1 vs Day 365") and the emoji.
   **Two audio versions:** `make_audio.py` also writes `audio/mix_nomusic.wav` (effects + ambience only). Encode both
   `output/<slug>_9x16.mp4` (full mix, the one uploaded) and `output/<slug>_9x16_nomusic.mp4` (for the owner to add a
   TikTok/Shorts sound when posting manually). Commit both.
4. Run the **quality gate** (below), fix everything it finds, and re-run it on the repaired range. Then write
   `projects/<slug>/README.md` (cue table, publishing copy, honest review status), commit and push the project with
   the final MP4, and add a queue entry with `"status": "ready"` plus title/description/tags/pinned_comment.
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
- **Sound:** every visible action that makes noise has its cue on the same frame (from the cue manifest); music
  mood follows the story; no clipping. Loudness of the final AAC: -16 to -18 LUFS integrated, true peak <= -1.0 dBTP.
- **Technical:** ffprobe shows h264 1080x1920, 60/1, 25–35 s, AAC 48 kHz; MP4 under 100 MB.
- **Watch it:** play/scrub the encoded MP4 at normal speed via extracted frames at 60 fps around every action, not
  just stills; record in the project README what was and was not checked.

### Publishing (used by Part A)
5. Upload with Windsor.ai `execute_action` → connector `youtube`, action `upload_video`, account `197651`:
   - `video_url`: `https://raw.githubusercontent.com/r0606544105-hash/clipping-cuan/<commit-sha>/<path-to-mp4>`
   - `title`: `<hook title> <emoji> #shorts` (≤ 60 chars)
   - `description`: 1-line hook, blank line, comment question + 👇, blank line, hashtags incl. #stickman #shorts
   - `tags`: 8–12 relevant tags · `category_id`: "1" · `made_for_kids`: false
   - `privacy_status`: "private" and `publish_at`: today **12:00:00Z (19:00 WIB)**. If it is already past 11:30Z,
     upload as `public` instead.
6. Append a line to `log.md` (date, slug, title, YouTube URL, pinned-comment text) and set queue entry to `posted`.
   Commit + push. Report the link and the comment to pin.
   TikTok is posted MANUALLY by the owner (TikTok refuses video URLs on raw.githubusercontent.com: "The video URL must
   be on a domain or URL prefix verified for Windsor's TikTok app", tested 2026-12-14). So the report must also give,
   for the video uploaded today: the direct MP4 download link
   `https://github.com/r0606544105-hash/clipping-cuan/raw/<commit-sha>/<path-to-mp4>` and a ready-to-paste TikTok
   caption (hook line + comment question + 3-5 hashtags incl. #stickman #fyp, max 150 chars), suggesting the owner posts
   it at 19:00 WIB together with YouTube.
6b. **Owner heads-up and sound picks (every run, in the report):** the owner wants to know before each video goes
   public and to choose a matching sound. So the report must say, at the top:
   - the video uploaded today, that it is PRIVATE until 19:00 WIB, and that the owner can stop or change it before
     then by setting it to Private in YouTube Studio or by telling Claude;
   - **3 sound recommendations** that fit the episode's mood (e.g. tense build → dark cinematic / phonk; warm ending →
     emotional piano / uplifting), each with mood, tempo and 2–3 search keywords for the TikTok sound picker and
     YouTube's "Add sound"/Audio Library. Do not invent song titles or claim something is trending unless you checked
     a live source in this run; describe genre/mood/keywords instead;
   - both MP4 download links (full mix and `_nomusic` for use with a platform sound);
   - the same info (title, short summary, 3 sound picks) for TOMORROW's video made in Part B, so the owner can
     prepare a day ahead.
   Claude cannot attach YouTube/TikTok library sounds itself: the upload API only accepts a finished video file.
7. If the upload fails (e.g. quota used), keep the entry `ready`, record `last_attempt` with the error, and report why.

# STILLRISE (formerly The Quiet Stickman) — daily production rules

Read by the scheduled run. Channel: **STILLRISE** (brand kit in `projects/brand/stillrise/`).

**Uploading (owner's rule, 2026-12-26): never upload on the same day as Kota Ngawur.** The Windsor.ai team allows
**1 YouTube upload per day** (the count resets at midnight Pacific = 15:00 WIB, so an upload "day" runs from 15:00 WIB
to 15:00 WIB next day). The owner's other channel *Kota Ngawur* (Windsor account 190818, managed by another Claude
session) uploads around 15:12 WIB on days that its own schedule picks. STILLRISE takes only days that Kota Ngawur
leaves free. The scheduled run fires every day at 15:47 WIB and, before any upload, checks:
1. `get_action_history` (connector youtube): if ANY upload_video (succeeded or failed) was run since 15:00 WIB today
   (= 08:00Z), skip today.
2. `list_triggers`: if any enabled scheduled task whose name or prompt is about uploading Kota Ngawur to YouTube is due
   between now and 15:00 WIB tomorrow, skip today.
3. Only if both are clear, upload (one video at most). Otherwise leave it pending for the next free day and say why.
Never edit, pause or delete Kota Ngawur's scheduled tasks.
- Upload only to the STILLRISE channel. Check `get_connectors` first: use the YouTube account whose name is the
  STILLRISE / former Quiet Stickman channel (previously id 197651). **Never upload to 190818 or any other account.**
  If STILLRISE is not connected, upload nothing, deliver the MP4 in chat and say it needs reconnecting.
- One upload per run at most: the oldest queue entry with `"upload": "pending"`, as `privacy_status` "private" with
  `publish_at` 19:00 WIB (12:00Z) the same day, `made_for_kids` false, category 1, video_url
  `https://raw.githubusercontent.com/r0606544105-hash/clipping-cuan/<commit-sha>/<path-to-mp4>`. If the daily limit
  is already used, do not retry: leave it pending and report.
- Record video_id, youtube_url, publish_at and the SHA in the queue entry and set `"upload": "done"`.
- The video goes up without music (effects + ambience only); the owner can add a sound in YouTube Studio / TikTok.
- TikTok is not connected; the owner posts there himself.

## Daily flow (fires 15:10 WIB = 08:10 UTC, into the owner's Claude conversation)

### Make tomorrow's video (take your time; quality over speed)
**Format since 2026-12-27: the VERSUS "comeback" series** (owner's choice). Three glowing stickmen in three stacked
lanes; the hero (bottom lane, cyan) is laughed at, hit by obstacle after obstacle, nearly wins, crashes, and comes
back to win. NO day counters, NO "DAY 1/30/365", NO "X DAYS LATER" cards.
**Approved editing standard (owner, 2026-12-25): `my-friends-vs-me` v2.** Apply the `editing-animasi-sinematik`
skill on every episode: cold open on the tensest moment, then a yellow time label; ~20-25 moving shots (hard cuts every
1-2.5 s, change size and angle on every cut, close-ups of hands and faces, dutch angles, whip-tilt with motion blur,
cranes, final pull-out); karaoke captions 1-3 words (yellow active word, 65% height) instead of speech bubbles;
one capsule label at a time (yellow time / blue info / red danger); a THEM vs ME gauge; warm colour at the start,
desaturated after the failure, full colour back on the cut to the comeback; 1.5-1.6 s of total silence after the
impact; fade to dark with one small closing question. Write the `SHOTS` list before rendering.

**Channel brand (owner, 2026-12-25): STILLRISE** (`projects/brand/stillrise/`). Every finished episode ends with the
2 s logo sting: run `projects/brand/append_sting.sh episode.mp4 out.mp4` as the last step (episode 32–38 s + 2 s sting).

**Since 2026-12-28 (owner's request): no more static lanes.** Every episode is ONE cinematic world built for its title
(mountain, stadium, stage, city rooftop, race track, gym, school…) with a moving camera (whip pans, follow shots,
falls, push-ins, a big final pull-back), full-body action (climbing, running, jumping, falling, getting up), weather
and light that change with the story (night → storm → sunrise), speech bubbles above heads, chat/phone cards and a
small HUD (THEM % vs ME %). The base and quality bar is `projects/my-friends-vs-me/` (mountain climb). Never repeat
the previous episode's world or main action.
2. Pick the first idea in the **"Versus 365 series"** section of `ideas.md` whose slug is not in `log.md` or `queue.json`.
   (The older single-actor ideas in the first section are no longer used unless the owner asks.)
3. Produce it with the `motion-kece-by-alb` skill, style **B10 Slice of Life** (read the skill's B10 workflow first):
   9:16, 1080x1920, 60 fps, 25–35 s, no narration, short English captions (max 2 lines, Anton for chapter headers/labels/counters,
   Poppins Bold for captions), procedural Foley/ambience and NO music (the owner adds his own sound). Copy `projects/my-friends-vs-me/source/` (rig.py, fx.py, common/, board/render/make_audio) to
   `projects/<slug>/source/` and re-author story.py (the three roles, their activity, rep schedules, counters,
   collapses/turning points, captions, cues) and adapt scene.py/make_audio.py (lane names, colours, props, effects,
   effects). Each idea needs its own activity, props and acting, and its own ending lesson; never copy another
   channel's video, title or lines. Keep the lane layout: text only in the left column (x 18–190 of 540) and the
   header, actors in the lanes, nothing important below y 1620 or in the right-hand button rail.
   Structure (comeback, 32–38 s, 6 chapters, each with a big header word on top and a fast black whoosh cut between
   chapters, no text on the cut):
   1. **Mocked** (0–6 s): the hero shows his dream/idea; the other two laugh at him (laugh SFX, "HAHA!").
   2. **Obstacle 1**: life piles on (more work / no money / no time…), he keeps going anyway, usually at night.
   3. **Near-win → crash (the tense scene, must be there):** his progress bar climbs to 97–99%, the screen pulses red
      with a speeding heartbeat, it stalls … and it fails (crash, injury, rejection, broken thing): red flash, shake,
      error/boom, back to 0%.
   4. **Rock bottom**: the worst hit (fired / dumped / mocked publicly), rain or darkness, empty set, tears; the others
      laugh again.
   5. **One more try**: silence, he lifts his head, starts from zero; a second short stall at 97% (near silence) … then
      100%: big win (flash, cha-ching / crowd / boom).
   6. **Comeback**: his counter rockets while the others' fall in red; he overtakes them on screen, his label upgrades
      (e.g. FIRED → FOUNDER → BOSS); the others react (panic, "Buy his company!"); his last line is cool and short;
      the closing line asks the viewer a question ("Who laughed at YOUR dream?").
   The other two lanes are dimmed during his tense scenes so the eye stays on him. Every chapter needs at least one
   visible action and one hit sound; no dead seconds.
   **Title style:** relatable "everyone vs me" / role comparisons where the hero is the different one (see the style
   note in ideas.md). The hero lane is always the bottom lane and always cyan.
   **Title:** use the exact title from ideas.md for the episode (they are planned ahead and all different);
   otherwise every episode gets its own title built from its three roles, e.g.
   `Spender vs Saver vs Investor: 365 Days 💰 #shorts` (≤ 60 chars). Never reuse a title (check `log.md` and
   `queue.json`); never use "365 Days" / "Day 1" in titles any more; vary the hook ("They Laughed", "Who Laughs Last?", "The Comeback"…) and the emoji.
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
7. Uploading follows the rules at the top (only on a day Kota Ngawur leaves free, STILLRISE account only, one upload per run).

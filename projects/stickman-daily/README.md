# The Quiet Stickman — daily production rules

Read by the scheduled daily session. Channel: **The Quiet Stickman** (Windsor.ai YouTube account id **197651**).
**Never** upload to account 190818 (that is the owner's other account / CuanToon; it is posted manually).

## Daily flow (fires 15:10 WIB = 08:10 UTC, right after the Windsor.ai daily quota resets)
1. If `queue.json` has an entry with `"status": "ready"`, upload that one (step 5) instead of making a new video.
2. Otherwise pick the first idea in `ideas.md` not listed in `log.md`.
3. Produce it with the `motion-kece-by-alb` skill, style **B10 Slice of Life**, 9:16, 1080x1920, 60 fps, ~20 s, no narration,
   short English captions (max 2 lines), faceless white stickman, original procedural music/Foley/ambience.
   Use `projects/tomorrow-ill-start/source/` (rig.py, world.py, story.py, scene.py, make_audio.py, render.py) as the
   reusable base: copy it to `projects/<slug>/`, re-author story.py (poses, walks, camera, captions, cues) and adapt
   world.py if the location changes. Structure: relatable behaviour → exaggerated consequence → small hopeful twist,
   final 2-line caption. Check frame boards before encoding; every pose must pass the reach check.
4. Commit and push the project (final MP4 must be committed; the repo is public so the raw URL is fetchable).
5. Upload with Windsor.ai `execute_action` → connector `youtube`, action `upload_video`, account `197651`:
   - `video_url`: `https://raw.githubusercontent.com/r0606544105-hash/clipping-cuan/<commit-sha>/<path-to-mp4>`
   - `title`: `<hook title> <emoji> #shorts` (≤ 60 chars)
   - `description`: 1-line hook, blank line, comment question + 👇, blank line, hashtags incl. #stickman #shorts
   - `tags`: 8–12 relevant tags · `category_id`: "1" · `made_for_kids`: false
   - `privacy_status`: "private" and `publish_at`: today **12:00:00Z (19:00 WIB)**. If it is already past 11:30Z,
     upload as `public` instead.
6. Append a line to `log.md` (date, slug, title, YouTube URL, pinned-comment text) and set queue entry to `posted`.
   Commit + push. Report the link and the comment to pin.
7. If the upload fails (e.g. quota used), keep the video, add it to `queue.json` as `ready`, and report why.

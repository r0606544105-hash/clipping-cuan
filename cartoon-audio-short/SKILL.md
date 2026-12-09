---
name: cartoon-audio-short
description: Turn a script + voiceover into a finished vertical cartoon short (MP4, 1080x1920) in one pass, with subtitles, music, SFX, a Follow CuanToon CTA and the digital-product promo. Use for any cartoon short / animated story video request; also offers ideas or a script when the user has none.
---

# Cartoon short: script + voiceover → finished MP4, in one pass

The engine is **already written** and lives in this skill folder. Per video you write ONE small
file, `scenes.json`, and run ONE command. You do not write drawing, animation, subtitle, music,
transition or CTA code.

Look (fixed by the engine, never restyle it): flat 2D bean-head characters with plum outlines in a
colourful painted 2.5D world with black ink outlines, parallax depth, depth-of-field on close-ups,
gliding cameras; Inter Display Black subtitles (white, plum stroke, active word yellow); march music
bed + synth SFX at 50 % of the voice. Output 1080x1920, 30 fps, H.264 (preset veryfast, CRF 17)
+ AAC 192k, −14 LUFS, −1 dBFS, exactly voice length + the CTA/promo tail.

## The flow: receive → deliver (no questions, no previews)
Input = **script text + voiceover file**. As soon as both are there, do all of this without stopping:

1. `bash <skill>/scripts/setup.sh` (instant when deps are already installed; never reinstall).
2. `mkdir -p ~/shorts/<slug>`; copy the voiceover in; write `~/shorts/<slug>/scenes.json` (below).
3. `python3 <skill>/scripts/render.py ~/shorts/<slug>` (one run: timing → plan → render → mix → encode → check).
   Run it in the foreground (a 30 s video renders in about 1–2 min on 4 cores).
4. Look at `out/check.jpg` ONCE (4 frames: start, middle, last story beat, CTA). If it is fine, send.
   Fix only something actually broken (wrong word, cut-off face), then re-run once.
5. Send the MP4 with SendUserFile plus **one line** of notes. No report, no shot list.

Never: ask for confirmation, send a plan/storyboard/stills first, ask approval per stage, render
test videos, re-time the voice, or hand-set timings. If something is ambiguous, pick the most
sensible option, continue, and mention it in the one-line note.

`<skill>` = the folder holding this SKILL.md (`find / -name SKILL.md -path "*cartoon-audio-short*" 2>/dev/null`).
The skill folder is read-only; projects live in `~/shorts/`.

## scenes.json (the only per-video file)
One scene per sentence or short beat, in script order. The `say` texts joined together MUST equal
the script word for word (that is how timing is found). Everything else has a default; write only
what the sentence needs.

```json
{
  "title": "Pedagang yang Kaya karena Satu Koin",
  "cast": {"budi": {"preset": "merchant"}, "rina": {"preset": "hijabi", "hijab": "#C25B7A"}},
  "scenes": [
    {"say": "Seorang pedagang jadi kaya cuma karena satu kebiasaan aneh.",
     "bg": "market", "chars": [{"id": "budi", "face": "money", "pose": "thumb"}],
     "props": [{"icon": "coin", "screen": true, "x": 800, "y": 560, "size": 220, "at": "kaya"}]},
    {"say": "Tetangganya tertawa. Satu koin? Buat apa?",
     "chars": [{"id": "budi", "face": "confused", "pose": "shrug"},
               {"id": "rina", "face": "laugh", "pose": "belly", "act": "laugh@tertawa",
                "beats": [{"at": "Buat", "pose": "point", "face": "smug"}]}]},
    {"say": "Sepuluh tahun kemudian, celengannya penuh sampai pecah.",
     "bg": "room", "light": "golden", "shot": "wide",
     "chars": [{"id": "budi", "x": -200, "face": "shock", "pose": "scared", "beats": [{"at": "pecah", "act": "jump"}]}],
     "props": [{"icon": "piggy", "x": 170, "size": 300, "anim": "shake", "until": "pecah"},
               {"icon": "coins", "x": 170, "size": 280, "at": "pecah"}],
     "fx": ["coins@pecah", "shake@pecah"]}
  ]
}
```

**Scene keys** (all optional except `say`):
- `bg` set, `light` (day golden dusk night storm indoor lab). Carries over from the previous scene.
- `chars`: list of `{"id", "x", "z", "dir", "face", "pose", "hold", "act", "beats", "enter", "exit"}`.
  `x` stage px from centre (auto: 1 char 0, 2 chars ±210, 3 chars −300/0/300). `z` depth 0.7–1.1.
  `dir` 1 right / −1 left / 0 front (auto: face the centre). `hold` an icon name or
  `{"icon","text","size"}`. `act` "jump@word". `beats`: `[{"at", "face", "pose", "act", "walk": x, "dir", "hold"}]`.
  `enter`/`exit`: pop left right drop fade, with `enter_at`/`exit_at`.
- `props`: `{"icon", "x", "y" (height above ground), "size" (px, default 300), "at", "until",
  "anim" (pop float spin drop grow shake pulse fly fade none), "text", "color", "screen": true}`.
  `screen: true` = overlay in screen px (x 0–1080, y 0–1920; keep x < 900 and y 250–1450).
- `fx`: `"name@word"`: leaves snow rain confetti coins hearts zzz sparkle stars dust smoke speed shake.
- `sfx`: `"name@word"` extra cues (most SFX are automatic: cuts, pops, acts, props, fx, twist, CTA).
- `shot` wide medium close xclose insert, `move` push pull pan_l pan_r rise drift, `focus` char id,
  `trans` glide flash cut whip, `twist` true/false, `promo` true. Defaults vary shots automatically
  (hook close-up → wide → medium …), glide within a place, white flash on a place/time change.
- `at` / `until` = a word of that scene's `say` (lands 2 frames before it), a fraction 0–1, or `"1.5s"`.

**Top-level keys**: `title`, `cast` (id → `{"preset", …overrides}`), `subtitles` (default true),
`voice` (default: the audio file in the folder), `cta` (false to disable), `brand` (override any
`assets/brand.json` field for this video).

**Library** (run `python3 render.py --catalog` for the live list; previews in `assets/catalog/`):
- presets: boss chef courier cowboy doctor farmer girl grad grandpa granny hero hijabi kid king knight
  merchant mom office pirate police queen rich roman scientist soldier student sultan thief wizard worker.
  Override any look key: skin (0–5) hair (short side long bun ponytail spiky curly mohawk bald hijab)
  hair_color hijab hat (cap helmet roman crown tophat straw chef hardhat peci beret pirate wizard caping
  beanie grad police cowboy turban) hat_color beard (full mustache goatee) glasses (round square shades)
  shirt pants shoes sleeves coat vest tie apron armor cape dress sarong belt scarf badge stripes build height.
- faces (28), poses (25), acts (11), bgs (21 sets), icons (85), fx, sfx: see `--catalog`.
- Text props (sign board banner label price speech thought tag book phone calendar coin) take `"text"`.

**Only if an object truly is not in the library**: add `extra.py` next to scenes.json
(never edit the skill):
```python
from toon.props import register
@register('gerobak')                      # design square 300x300, centre (150,150)
def _(p, o):
    p.rect(40, 120, 260, 230, (200, 120, 60), r=10)   # p = Pen: rect ellipse circle poly blob line text
    p.circle(90, 245, 30, (60, 60, 70)); p.circle(210, 245, 30, (60, 60, 70))
```

## What the engine does automatically
- **Timing**: reads the voice length, splits the script into phrases at punctuation and maps them to
  the voice's pauses (or uses faster-whisper word timestamps when installed, `setup.sh --whisper`).
  Cuts land 2 frames before their first word; word-level beats, subtitles and SFX follow.
- **Subtitles**: 1–3 word chunks, active word highlighted, centred at y≈1270 (clear of TikTok's
  right rail and bottom caption).
- **Twist**: the last story scene (or `"twist": true`) gets the sting: music stops, low hit, push-in with roll; a drone continues.
- **Follow CTA** (from `assets/brand.json`): small "Follow @CuanToon" tag top-left from 3 s to 5 s;
  at the end a card with the channel avatar (first cast member), "@CuanToon", a Follow button that a
  hand taps → "Following ✓", heart bounce and heart burst, with click/pop SFX.
  - Script already has a promo line (link di bio, ebook, produk, …; or `"promo": true`): the CTA card
    appears **together with** that promo scene (camera goes wide so the cast stays visible).
  - Script has no "follow" line: the closing subtitle "Follow CuanToon biar nggak ketinggalan video
    berikutnya!" is added in a short tail after the voice (voice untouched; music bed returns under it).
- **Digital-product promo**: a spoken promo stays exactly as recorded. A visual promo set once in
  `assets/brand.json` → `promo` (`"mode": "card"` with title/lines/button/icon, or `"mode": "clip"`
  with a ready-made promo video/image file appended unchanged) plays after the CTA.
- **Sound**: music gated RMS locked to −6.0 dB vs the voice, SFX ≤ −6 dB with peaks ≤ 0.7× voice peak,
  one linear gain to −14 LUFS + −1 dBFS limiter. `render.py` prints the measured levels.

## Rules (unchanged)
- Stories, characters and shots are original. No real, named living people; no brand mascots or logos.
- Diegetic text must read correctly (the engine never mirrors text props).
- Never edit or re-time the voice.
- Nothing graphic or political; frame legends as "konon" / "legend says".

## If the user has no script yet
Only then: give 10 numbered ideas (title, hook line, twist, why it animates well, true/legend
— verify facts with a web search), then a script at ~3.7 words/s (hook → setting → 2–4 escalating
beats → pivot → short ironic twist; numbers as words), plus recording tips (one warm narrator,
ElevenLabs speed ~1.05–1.1, stability 45–55 %, export without music). Then: "Upload the voiceover
and I'll make the video." When it arrives, run the flow above with no further questions.

## Engine map (for fixing the engine, not per video)
`scripts/render.py` CLI · `toon/plan.py` scenes.json → frame plan · `toon/timing.py` alignment ·
`toon/compose.py` camera, parallax, DOF, cast/props compositing · `toon/cast.py` characters ·
`toon/props.py` icons · `toon/world.py` sets + lights (cached in `~/.cache/cartoon-short`) ·
`toon/overlay.py` fx, subtitles, CTA, promo · `toon/audio.py` music, SFX, mix · `toon/gfx.py` Pen,
textures, blits. Frames are rendered in parallel and piped straight into ffmpeg (no frame files).
Debug only: `render.py DIR --stills 0,120,300`.

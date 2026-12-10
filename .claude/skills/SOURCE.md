# Sumber skill

`cartoon-3d-short` dan `captions` disalin dari
[fahniazz/claude-shorts-skills](https://github.com/fahniazz/claude-shorts-skills)
(commit `a40095fcc78212956e11fb8a742fe028e1f6f7ac`, 8 Des 2026), lisensi MIT
(lihat `LICENSE-fahniazz-claude-shorts-skills`).

Perubahan lokal (10 Des 2026): subtitle di-burn ke video final (`captions.py --burn`, langkah 12 di
`cartoon-3d-short/SKILL.md`); klip green screen/alpha tetap dibuat untuk After Effects. Kalau update dari upstream,
pertahankan perubahan ini.

Untuk update: clone repo itu lagi dan salin ulang `skills/cartoon-3d-short` dan `skills/captions`.

## Kebutuhan
- Node 20+, Python 3 (pillow, numpy), ffmpeg
- Proyek Remotion: `npx create-video@latest`, lalu `npm install @remotion/three three @react-three/fiber`
- Opsional: API key ElevenLabs untuk voiceover (`templates/scripts/eleven_voice.py`)

## Pakai
Di Claude Code, di dalam repo ini:
"Pakai cartoon short skill, buat short tentang <topik>. Bahasa: Indonesia"
Subtitle otomatis di-burn ke video final: `<Judul> (subtitle).mp4` = file untuk upload. Klip green screen/alpha
terpisah juga dibuat untuk After Effects. Hanya subtitle: "pakai captions skill".

# Sumber skill

`cartoon-3d-short` dan `captions` disalin dari
[fahniazz/claude-shorts-skills](https://github.com/fahniazz/claude-shorts-skills)
(commit `a40095fcc78212956e11fb8a742fe028e1f6f7ac`, 8 Des 2026), lisensi MIT
(lihat `LICENSE-fahniazz-claude-shorts-skills`).

Untuk update: clone repo itu lagi dan salin ulang `skills/cartoon-3d-short` dan `skills/captions`.

## Kebutuhan
- Node 20+, Python 3 (pillow, numpy), ffmpeg
- Proyek Remotion: `npx create-video@latest`, lalu `npm install @remotion/three three @react-three/fiber`
- Opsional: API key ElevenLabs untuk voiceover (`templates/scripts/eleven_voice.py`)

## Pakai
Di Claude Code, di dalam repo ini:
"Pakai cartoon short skill, buat short tentang <topik>. Bahasa: Indonesia"
Untuk teks/subtitle: "pakai captions skill" (hasilnya klip green screen terpisah).

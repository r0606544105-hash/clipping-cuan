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

## Revisi lokal (2026-12-10)
- Subtitle selalu dibuat: `captions.py --burn <film.mp4>` menghasilkan `<film> - subtitle.mp4` (subtitle tertempel,
  siap upload), plus `captions_green.mp4` (untuk After Effects) dan `captions.srt` (untuk upload YouTube/TikTok).
- `--keep "frasa"` sekarang benar-benar ada di script (sebelumnya cuma tertulis di SKILL.md).
- `scripts/words_fallback.py`: timing kata tanpa whisper (kalau huggingface diblokir).
- Video untuk user di-encode yuv420p + faststart supaya bisa dibuka di HP.
- Opsi `--key-color` di SKILL.md lama tidak ada di script, jadi dihapus dari daftar opsi.

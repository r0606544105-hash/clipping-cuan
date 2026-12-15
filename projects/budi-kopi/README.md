# Budi, Pengusaha Kopi (B10 Slice of Life, 9:16)

Video motion untuk naskah voice-over ElevenLabs “Ini Budi. Budi resmi jadi pengusaha kopi…”.

- **Gaya:** B10 Slice of Life. Stickman putih tanpa wajah, satu set warung kopi, emosi lewat gerak tubuh.
  - Cahaya hangat di awal, berubah suram di “hari ketiga puluh” dan saat Budi sadar.
  - Kembali hangat keemasan saat pembeli datang.
- **Format:** 1080×1920, 60 fps, 31 detik, H.264 CRF 16 + AAC 48 kHz.
- **Suara:** voice-over asli (tidak diubah) sebagai suara utama.
  - Musik prosedural orisinal turun otomatis saat ada suara narasi.
  - Efek suara dan ambience ditempatkan dari timeline yang sama dengan gambar (`source/story.py`).
- **Caption:** Bahasa Indonesia, maksimal 2 baris.
  - Setiap baris muncul tepat saat kata itu diucapkan.
  - Kata kunci diberi warna emas, cyan atau coral.

## Alur cerita (sinkron ke voice-over)

| Waktu | Narasi | Aksi |
|---|---|---|
| 0.0–3.3 | Ini Budi. Budi resmi jadi pengusaha kopi. | Budi melambai, papan KOPI BUDI jatuh, confetti, dasi CEO |
| 3.5–5.7 | Hari pertama, bikin logo. | Mengetik di laptop, logo tergambar lalu tampil besar |
| 5.9–7.8 | Hari kedua, kartu nama. | Tumpukan kartu dilempar dan berhamburan, kartu “BUDI / CEO & Founder” |
| 7.9–9.9 | Hari ketiga, foto branding. | Ring light dan kamera tripod, pose dengan cangkir, dua kali flash |
| 9.9–11.7 | Hari ketiga puluh… | Kalender berputar ke 30, ruangan suram, jangkrik, Budi bosan bersandar |
| 11.7–14.0 | …kopinya terjual tiga gelas. | Tiga cangkir muncul satu per satu, trombon sedih |
| 14.0–15.6 | Dua dibeli ibunya. | Ibu (hijab pink) masuk dan mengambil dua cangkir |
| 15.6–19.0 | Satu lagi… ibunya juga, tapi nyamar. | Ibu kembali memakai topi, kacamata dan kumis palsu; kumis jatuh, ibu kabur |
| 19.0–23.9 | Budi sadar, dia sibuk jadi CEO… lupa jadi tukang jualan. | “!”; Budi melepas dasi dan memakai celemek |
| 23.9–26.2 | Sekarang Budi nggak punya ring light. | Budi mendorong ring light hingga jatuh berdebum |
| 26.3–27.8 | Tapi punya pembeli. | Tiga pembeli antre; ka-ching untuk penjualan pertama |
| 27.8–31.0 | Jualan dulu. Gaya belakangan. | Penghitung TERJUAL naik ke 87, pembeli bersorak, cahaya hangat |

## File

- `output/budi-kopi_9x16.mp4`: video final.
- `output/captions.id.srt`: subtitle Bahasa Indonesia, kalau platform butuh file terpisah.
- `audio/`:
  - `mix.wav`, plus stem `voice`, `music`, `effects` dan `ambience`;
  - `cue-manifest.json` (107 cue);
  - `measurements.json`.
- `source/`:
  - `world.py` (set dan properti), `story.py` (timeline, pose, jalan kaki), `scene.py` (kamera, aktor, efek, caption);
  - `make_audio.py`, `render.py`, `board.py`.

Build ulang:

```bash
cd source && python3 make_audio.py && python3 render.py ../output/picture.mp4
ffmpeg -i ../output/picture.mp4 -i ../audio/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart ../output/budi-kopi_9x16.mp4
```

## Status review

Lihat bagian “Hasil cek” di bawah. Video belum diunggah ke mana pun. Konten ini berbahasa Indonesia dan bertema bisnis, jadi **tidak** masuk antrean harian The Quiet Stickman.

## Hasil cek (2026-12-15)

**Teknis (diukur):**

- 1080×1920, H.264, 60 fps, 1860 frame, 31,00 detik.
- AAC 256 kbps, 48 kHz.
- Loudness −16,3 LUFS, true peak −1,3 dBTP (ffmpeg loudnorm).
- Pose dicek di semua 1860 frame dengan pemeriksaan jangkauan tulang (STRICT): 0 pelanggaran.

**Gambar (dicek di contact sheet setiap 0,5 detik, `review/final_sheet_*.jpg`):**

- Semua beat naskah muncul berurutan dan tetap bisa dipahami tanpa suara.
- Caption tidak terpotong di tepi layar.
- Kartu nama jatuh ke lantai, tidak melayang.

**Catatan jujur:**

- Audio tidak bisa aku dengarkan langsung di lingkungan ini. Yang dicek hanya level, sinkron cue dan peak.
- Tanda “!” saat Budi sadar (19 s) cukup kecil di shot lebar.

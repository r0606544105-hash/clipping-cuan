# clipping-cuan

`cartoon-audio-short/` — skill Claude untuk video kartun vertikal CuanToon.
Input: naskah + voice-over → output: MP4 1080x1920 (subtitle, musik, SFX, CTA Follow, promo).

- Pakai: unggah `cartoon-audio-short.zip` sebagai skill (atau salin folder `cartoon-audio-short/`).
- Per video Claude hanya menulis `scenes.json`, lalu `python3 scripts/render.py <folder-proyek>`.
- Brand/CTA/promo diatur sekali di `cartoon-audio-short/assets/brand.json`.

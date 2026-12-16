# PROGRES KARTU CHALLENGE

Repo: https://github.com/VER-Steh/cafe2an-discord-bot (file utama: `main.py`, bukan `bot_komunitas.py`)
Worktree kerja: C:\Users\Lenovo\AppData\Local\Temp\opencode\cafe2an-card-render (HEAD 05185a6)

## Status tugas

| Tugas | Status | Catatan |
|---|---|---|
| 0 - Penemuan | SELESAI | Laporan disampaikan di chat; tidak ada perubahan kode. |
| 1 - Modul render (card_renderer.py) | SELESAI | Modul + tests + demo dibuat; belum di-wire ke bot. |
| 2 - Integrasi ke bot | SELESAI | Di-wire ke `main.py` (create challenge). Tidak ada flow edit/join/leave/counter di repo nyata. |
| 3 - Pratinjau dan checklist | SELESAI | 3 PNG di `preview/` + `CHECKLIST-MANUAL-KARTU-CHALLENGE.md`. |
| 4A - Revisi card_renderer.py | SELESAI | 13 tes renderer + 19 tes semua lulus; 8 preview baru di `preview/`; static font Montserrat-Bold + OpenSans-Regular ditambahkan. Tidak ada perubahan `main.py`. |
| 4B - Jalur poster dan integrasi | SELESAI | `poster_pipeline.py` + integrasi di `main.py` + Dockerfile. 6 tes baru; seluruh tes 25 OK; py_compile OK. Tidak ada commit. |

## Catatan penting (dari Tugas 0)
- File target prompt adalah `bot_komunitas.py`, tetapi repo ini memakai `main.py` (single-file). Tidak ada `bot_komunitas.py`.
- Tidak ada tombol join/leave/counter peserta pada challenge. Tidak ada alur edit pesan challenge (counter/status/admin edit) selain pembuatan awal.
- Poster challenge saat ini: attachment Discord diunduh saat modal submit, dikirim ulang sebagai file `poster<ext>`; URL attachment Discord disimpan di DB kolom `attachment_url` (bisa kedaluwarsa). Embed memakai `attachment://poster<ext>`.
- DB: SQLite `data/cafe2an.db` (tabel `challenges`, dll). Folder data: `data/`.
- Python 3.13.5 (lokal), discord.py 2.7.1 (lokal), Pillow BELUM terpasang lokal. Docker image: python:3.13-slim.
- Tidak ada folder font/tes di repo.

## Log
- 2026-12-16: Tugas 0 selesai (penemuan, tanpa ubah kode).
- 2026-12-16: Tugas 1 selesai. `card_renderer.py` + `tests/test_card_renderer.py` + `scripts/render_card_demo.py` + `assets/fonts/*` + `requirements.txt` (Pillow). Demo: `preview/card_demo.png` (960x708). Tests: 12 OK. Py_compile OK.
- 2026-12-16: Tugas 2 selesai (adaptasi ke struktur nyata). `main.py` sekarang render kartu PNG saat create challenge (`asyncio.to_thread`), simpan poster lokal ke `data/posters/`, simpan `poster_path` di DB (migrasi), fallback ke embed legacy saat render gagal / `CHALLENGE_CARD_IMAGE=0`. Tes mock adaptif lulus; compile main.py lulus.
- 2026-12-16: Tugas 3 selesai. `scripts/render_card_demo.py` menghasilkan `preview/card_demo.png` (960x708), `preview/card_demo_no_poster.png` (960x276), `preview/card_demo_long.png` (960x928). Checklist manual: `CHECKLIST-MANUAL-KARTU-CHALLENGE.md`. Seluruh tes: 18 OK.
- 2026-12-16: Tugas 4A selesai. Kanvas RGBA transparan 400 logis -> PNG 800px; font statis Montserrat-Bold/OpenSans-Regular ditambahkan; dash simetris; alpha poster dipertahankan. Tes renderer 13 OK, seluruh tes 19 OK. Delapan preview baru: `demo/panjang/tanpa_poster/poster_transparan` × (`_on_dark`, `_1x`). Font lama yang dipakai preview sebelumnya: `Montserrat[wght].ttf` variabel pada axis default 100 (Thin) untuk label, `OpenSans-Regular.ttf` variabel pada axis default 400 (Regular) untuk isi. Tidak ada perubahan pada `main.py`.
- 2026-12-16: Tugas 4B selesai. `poster_pipeline.py` menormalkan poster alpha -> RGBA + PNG, frame pertama GIF/WebP, batas 1600 px alpha-preserving. `main.py` memakai hasil normalisasi untuk render, file fallback legacy, dan penyimpanan lokal. Dockerfile menyalin `poster_pipeline.py`. Tes baru 6 OK; seluruh tes 25 OK; py_compile OK. Tidak ada commit.

## Checklist uji manual (TUGAS 4B)

- [ ] Buat challenge **BARU** memakai poster PNG transparan. Pesan lama tidak berubah otomatis.
- [ ] Latar poster tetap transparan: tidak ada latar putih, tidak ada kotak-kotak hitam.
- [ ] Gambar kartu tampil selebar ±400 px di Discord dan teks masih terbaca (tidak mengecil).
- [ ] Tidak ada panel yang lebih terang di sekeliling kartu.
- [ ] Label LOMBA / HADIAH / DEADLINE tebal dan berwarna krem.
- [ ] Join beberapa kali: counter berubah, gambar kartu tetap ada.
- [ ] Cek di HP: keterbacaan teks masih oke.
- [ ] Cek tema terang: teks krem tidak terbaca — batasan yang diketahui, hanya dilaporkan.

Catatan: poster lama yang tersimpan lokal setelah konversi RGB **tidak bisa dipulihkan**; unggah ulang poster aslinya bila ingin alpha kembali.

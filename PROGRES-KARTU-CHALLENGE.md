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

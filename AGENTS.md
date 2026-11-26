# CAFE2_AN Bot — Project Instructions

## Identitas

| Item | Nilai |
| --- | --- |
| Nama | CAFE2_AN Discord Bot |
| Lokasi kerja | `C:\Users\Lenovo\Desktop\Cafe2_an BOT` |
| Entry point | `main.py` (satu-satunya file kode utama) |
| Warna embed | `#C3B3A4` (Cream Latte, dari logo) |
| Database | `data/cafe2an.db` |
| Repo | `VER-Steh/cafe2an-discord-bot` (private, sudah ada) |
| Image | `ghcr.io/ver-steh/cafe2an-discord-bot:latest` (private, perlu PAT `read:packages` di mini server) |

## Aturan

1. `main.py` tetap satu file; jangan memecah jadi cogs/package.
2. Fitur harus tetap setara SIMPUL. Kalau ada perubahan perilaku, tulis dulu ke `docs/FEATURES.md`.
3. Teks UI memakai `CAFE2_AN`. Nama role/channel default tetap memakai nama lama (`tentang-simpul`, role `SIMPUL`, dll.) dan wajib bisa dioverride lewat `.env`.
4. Jangan menulis nilai `.env`, token, atau GUILD_ID ke kode/docs/repo.
5. Jangan menyentuh database SIMPUL. Bot ini hanya memakai `data/cafe2an.db`.
6. Sebelum commit, jalankan `py -m py_compile main.py` dan smoke test.
7. Setelah ubah kode/konfigurasi, commit + push ke `main` segera. Push memicu build GHCR.
8. Deploy memakai compose terpisah di `deploy/`. Jangan mengubah compose `minipc-monitoring`; cAdvisor sudah otomatis memantau container baru.
9. Jangan menjalankan bot live tanpa izin eksplisit.

## Verifikasi cepat

```powershell
py -m py_compile main.py
py "C:\Users\Lenovo\AppData\Local\Temp\opencode\smoke_cafe2an.py"
```

## Peta file

```text
main.py                 kode bot
requirements.txt        dependensi
Dockerfile              image bot
.github/workflows/      build GHCR
assets/                 banner kartu
data/                   DB runtime (diabaikan git)
deploy/                 compose + update script
docs/                   canon fitur & keputusan
.env.example            nama key saja
```

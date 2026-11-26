# DEVELOPMENT STATUS — CAFE2_AN Discord Bot

> Kondisi terakhir diverifikasi: **2026-11-26**.

## Environment

| Item | Nilai |
| --- | --- |
| Python | 3.13.5 |
| discord.py | 2.7.1 |
| Entry point | `main.py` (satu file) |
| Warna embed | `#C3B3A4` |
| Database | `data/cafe2an.db` |
| Image | `ghcr.io/ver-steh/cafe2an-discord-bot:latest` |
| Repo | `VER-Steh/cafe2an-discord-bot` (private) |
| Commit | `843b4fa` Initial CAFE2_AN bot with full SIMPUL feature parity |

## Sudah dibuat

- [x] `main.py` hasil port penuh dari SIMPUL, 22 command.
- [x] Identitas UI `CAFE2_AN`; sisa string `SIMPUL`/`simpul` hanya pada default nama channel/role (sesuai pilihan "teks UI saja") dan bisa dioverride lewat `.env`.
- [x] Warna `#C3B3A4` untuk embed, kartu, dan QR.
- [x] Override nama channel/role lewat `.env`.
- [x] `requirements.txt`, `Dockerfile`, workflow GitHub Actions.
- [x] `deploy/compose.yaml` + script update.
- [x] `README.md`, `FEATURES.md`, `DECISIONS.md`.
- [x] `py -m py_compile main.py` lolos.
- [x] Smoke test import + 22 command lolos (DB sementara).
- [x] GitHub repo `VER-Steh/cafe2an-discord-bot` dibuat dan commit `843b4fa` di-push ke `main`.
- [ ] Image GHCR selesai dibuild (workflow `45776748610` masih berjalan saat pengecekan terakhir).
- [ ] Deploy ke mini server dan live test di server baru.

## Verifikasi yang sudah dijalankan

```text
py -m py_compile main.py     -> OK
smoke_cafe2an.py             -> SMOKE_OK, COMMAND_COUNT 22
```

## Catatan

- Bot belum dijalankan live; tidak ada perubahan pada server Discord mana pun.
- `.env`, `data/cafe2an.db`, dan token tidak pernah ditulis ke repo.
- Monitoring tidak perlu diubah; cAdvisor sudah mencakup container baru.

# CAFE2_AN Discord Bot

Bot privat satu server dengan **fitur lengkap sama seperti SIMPUL**, tetapi memakai identitas `CAFE2_AN` dan warna embed khas **Cream Latte `#C3B3A4`** dari logo.

## Perbedaan dari SIMPUL

| Item | CAFE2_AN |
| --- | --- |
| Nama tampilan/teks UI | `CAFE2_AN` |
| Warna embed & kartu | `#C3B3A4` |
| Warna embed QR | `#C3B3A4` |
| Database | `data/cafe2an.db` |
| Role/channel default | Tetap memakai nama lama, tetapi bisa dioverride lewat `.env` |
| Repo/GHCR | Repo baru, image `ghcr.io/<owner>/<repo>:latest` |
| Monitoring | Container otomatis terlihat di Grafana lewat cAdvisor yang sudah ada |

Tidak ada pengurangan fitur: welcome, verifikasi, perkenalan, moderasi, logging, challenge, aturan, About, link shortener, dan QR maker semuanya ada.

## Menjalankan lokal

```powershell
Copy-Item .env.example .env
# Isi DISCORD_TOKEN dan GUILD_ID di .env (jangan commit .env)
py -m pip install -r requirements.txt
py -m py_compile main.py
py main.py
```

## Konfigurasi nama channel/role

Semua nama penting bisa dioverride di `.env`; kalau kosong, `main.py` memakai default lama.

```text
WELCOME_CHANNEL_NAME        default: 👋・selamat-datang
WELCOME_FALLBACK_KEYWORD    default: selamat-datang
ABOUT_CHANNEL_KEYWORD       default: tentang-simpul
GUIDE_CHANNEL_KEYWORD       default: panduan-komunitas
INTRODUCTION_CHANNEL_KEYWORD default: perkenalan
GENERAL_CHANNEL_KEYWORD     default: general
RULES_CHANNEL_KEYWORD       default: aturan
JANGAN_CHAT_CHANNEL_KEYWORD default: jangan-chat

NEWCOMER_ROLE_NAME          default: ○ Newcomer
MEMBER_ROLE_NAME            default: ● Member
FOUNDER_ROLE_NAME           default: ✦ Founder
MANAGEMENT_CATEGORY_NAME    default: ⬡ MANAGEMENT
EXEMPT_ROLE_NAMES           default: ✦ Founder,◈ Administrator,◆ Moderator,◇ Staff,SIMPUL,⚙ Bots
GENDER_ROLE_MALE            default: ♂ Male,Male,Lelaki
GENDER_ROLE_FEMALE          default: ♀ Female,Female,Perempuan
```

Rekomendasi **warna role** (nama role tetap sama) ada di [`docs/ROLE_COLORS.md`](docs/ROLE_COLORS.md).
Warna di-set manual di Discord; tidak ada perubahan `.env`.

## GitHub + Docker

1. Repo sudah dibuat: `https://github.com/VER-Steh/cafe2an-discord-bot` (private).
2. Remote `origin` sudah terpasang dan commit pertama sudah di-push ke `main`. Untuk update berikutnya:

```powershell
git add -A
git commit -m "Deskripsi perubahan"
git push
```

3. Push ke `main` memicu GitHub Actions membangun image:

```text
ghcr.io/ver-steh/cafe2an-discord-bot:latest
```

Karena repo private, image juga private: mini server perlu `docker login ghcr.io`
dengan PAT yang punya akses `read:packages` sebelum `docker compose pull`.

4. Di mini server, salin folder `deploy/` ke lokasi misalnya `/home/dki/hosting/bots/cafe2an-bot`, lalu:

```bash
cd /home/dki/hosting/bots/cafe2an-bot
cp /path/ke/.env .env
mkdir -p data
docker compose pull --quiet
docker compose up -d --no-build --remove-orphans
```

5. Setelah itu, update bisa menjalankan `./update-cafe2an-bot.sh`.

## Monitoring

Tidak perlu mengubah compose `minipc-monitoring`. Prometheus/Grafana sudah memakai cAdvisor dengan `--docker_only=true`, sehingga container `cafe2an-bot` otomatis ikut terpantau bersama container lain.

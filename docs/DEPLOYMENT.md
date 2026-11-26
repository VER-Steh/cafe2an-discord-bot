# DEPLOYMENT — CAFE2_AN

## 1. Repo GitHub

Repo belum dibuat otomatis karena tool GitHub CLI tidak tersedia di mesin ini. Buat repo **empty** dulu:

```text
nama: cafe2an-discord-bot
owner: VER-Steh
public/private: bebas (GHCR perlu akses bila private)
```

Lalu di folder proyek:

```powershell
git init
git add -A
git commit -m "Initial CAFE2_AN bot"
git remote add origin https://github.com/VER-Steh/cafe2an-discord-bot.git
git push -u origin main
```

## 2. Image

Push ke `main` memicu `.github/workflows/build.yml`:

```text
ghcr.io/ver-steh/cafe2an-discord-bot:latest
ghcr.io/ver-steh/cafe2an-discord-bot:<sha>
```

## 3. Mini server

Salin isi folder `deploy/` ke:

```text
/home/dki/hosting/bots/cafe2an-bot
```

Siapkan `.env` (dari `.env.example`, isi `DISCORD_TOKEN` dan `GUILD_ID`) kemudian:

```bash
cd /home/dki/hosting/bots/cafe2an-bot
mkdir -p data
docker compose pull --quiet
docker compose up -d --no-build --remove-orphans
docker logs -f cafe2an-bot
```

Update berikutnya:

```bash
/opt/bot-hosting/update-cafe2an-bot.sh
```

## 4. Monitoring

Tidak ada perubahan pada `minipc-monitoring`. Grafana/Prometheus melihat container ini lewat cAdvisor (`--docker_only=true`). Panel yang sama otomatis menampilkan `cafe2an-bot`.

## 5. Konfigurasi nama

Lihat README.md bagian **Konfigurasi nama channel/role**. Semua nilai opsional; kosong memakai default lama.

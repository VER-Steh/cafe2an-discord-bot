# DEPLOYMENT — CAFE2_AN

## 1. Repo GitHub

Repo **sudah dibuat**: `https://github.com/VER-Steh/cafe2an-discord-bot` (private, mengikuti repo SIMPUL).
Commit pertama `843b4fa` sudah di-push ke `main`, sehingga tidak perlu `git init` lagi.

Untuk update berikutnya dari folder proyek:

```powershell
git add -A
git commit -m "Deskripsi perubahan"
git push
```

> Karena repo private, GHCR image juga private. Mini server perlu `docker login ghcr.io`
> dengan PAT yang punya akses `read:packages` (sama seperti penyiapan SIMPUL)
> supaya `docker compose pull` berhasil.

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

# DECISIONS — CAFE2_AN Discord Bot

## D1 — Fitur setara SIMPUL, identitas UI diganti

**Keputusan:** Seluruh fitur dari SIMPUL disalin ke `main.py` baru. Semua teks yang dilihat pemain memakai `CAFE2_AN`. Role dan channel tidak diganti nama di kode; nama default tetap sama supaya kompatibel, tetapi bisa dioverride.

## D2 — Warna khas dari logo

**Keputusan:** Pemilik memilih **Cream Latte `#C3B3A4`**, warna paling dominan pada logo `CAFE^2 AN.jpeg`. Warna ini dipakai untuk `EMBED_COLOR`, kartu Components V2, dan `QR_EMBED_COLOR`. Logo hanya dipakai sebagai referensi warna, bukan dipaksa menjadi aset kartu.

## D3 — Server baru & konfigurasi fleksibel

**Keputusan:** Bot dipakai di server Discord baru. Nama channel/role utama dibaca dari `.env` dengan fallback nilai lama. Perintah yang menyasar channel memakai channel tempat command dijalankan atau keyword yang bisa diubah, bukan hard-code mutlak.

## D4 — Repo dan image terpisah

**Keputusan:** CAFE2_AN memakai repo GitHub baru dan image GHCR sendiri. Workflow build disalin dari SIMPUL sehingga push ke `main` otomatis membangun image. Bot SIMPUL tidak diubah.

## D5 — Deploy terpisah, monitoring tetap

**Keputusan:** Bot dijalankan lewat compose project sendiri (`name: cafe2an-bot`). Compose `minipc-monitoring` tidak diubah: cAdvisor sudah memantau semua container Docker, jadi `cafe2an-bot` otomatis muncul di Grafana.

## D6 — Database terpisah

**Keputusan:** Database memakai `data/cafe2an.db`. File DB SIMPUL tidak pernah disalin atau dibaca oleh bot ini.

## D7 — Token

**Keputusan:** CAFE2_AN memakai Discord application dan token sendiri. Repository hanya menyimpan `.env.example` berisi nama key tanpa nilai.

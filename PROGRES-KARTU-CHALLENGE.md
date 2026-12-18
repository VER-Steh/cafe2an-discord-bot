# PROGRES KARTU CHALLENGE

Repo: https://github.com/VER-Steh/cafe2an-discord-bot (file utama: `main.py`, bukan `bot_komunitas.py`)
Worktree kerja: C:\Users\Lenovo\AppData\Local\Temp\opencode\cafe2an-card-render (HEAD c548c5c)

## Status tugas

| Tugas | Status | Catatan |
|---|---|---|
| 0 - Penemuan | SELESAI | Laporan disampaikan di chat; tidak ada perubahan kode. |
| 1 - Modul render (card_renderer.py) | SELESAI | Modul + tests + demo dibuat; belum di-wire ke bot. |
| 2 - Integrasi ke bot | SELESAI | Di-wire ke `main.py` (create challenge). Tidak ada flow edit/join/leave/counter di repo nyata. |
| 3 - Pratinjau dan checklist | SELESAI | 3 PNG di `preview/` + `CHECKLIST-MANUAL-KARTU-CHALLENGE.md`. |
| 4A - Revisi card_renderer.py | SELESAI | 13 tes renderer + 19 tes semua lulus; 8 preview baru di `preview/`; static font Montserrat-Bold + OpenSans-Regular ditambahkan. Tidak ada perubahan `main.py`. |
| 4B - Jalur poster dan integrasi | SELESAI | `poster_pipeline.py` + integrasi di `main.py` + Dockerfile. 6 tes baru; seluruh tes 25 OK; py_compile OK. Tidak ada commit. |
| 5A - Kesetiaan input + teks embed | SELESAI | `card_text.py` normalisasi; deadline modal `paragraph`; judul `✦ CHALLANGES CAFE2_AN`; counter hanya di description. 33 tes OK. Commit `c548c5c`. |
| 5B - Renderer adaptif | SELESAI | Profil embed/attachment adaptif (5A-5C lama), 5 langkah font A-E, OpenSans-Medium, OUTPUT_SCALE=3, poster cover/contain/alpha-contain, truncation terlapor. 34 tes OK. Commit `c548c5c`. |
| 5C - Notifikasi + mode lampiran | SELESAI | Lampiran profil 520 + notifikasi truncasi ephemeral (superseded oleh 6A). 38 tes OK. Commit `c548c5c`. |
| 6A - Perbaikan renderer dan mode | SELESAI | Profil embed 400x300 / attachment 550x340, POSTER_MIN tegak, glyph-missing dibuang, mode `CHALLENGE_CARD_MODE` (default attachment), preview baru. Commit `abaefac`. |
| 6B - Info pengiriman native | SELESAI | Opsi `/challange` `kirim_ke` + `catatan_kirim` (<=100, 1 baris), simpan opsional di DB (migrasi), baris native `-# Kirim di: ...` di attachment (baris 3) / embed (baris 2 deskripsi), `allowed_mentions.none()`, counter builder dukung status+delivery. Tidak ada command edit challenge di repo. 53 tes OK. |
| 6C - Checklist manual | SELESAI | `CHECKLIST-MANUAL-KARTU-CHALLENGE.md` diperbarui untuk perilaku 6A/6B (mode, delivery, fallback, batasan). |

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
- 2026-12-16: Tugas 5A LANGKAH 1B + 2A selesai. Diagnosis: `data/cafe2an.db` tidak ada di worktree (hanya `.gitkeep`), jadi 1c/1e/1f dijawab dari kode; tidak ada karakter non-ASCII nyata yang bisa diukur untuk LANGKAH 1d. `card_text.py` menormalkan CRLF/CR, literal `\n`, spasi tepi baris, maksimal 2 baris kosong; dipakai di `on_submit`, `card_renderer._clean_text`, dan `_potong_field`. Deadline modal `paragraph` (max_length 120 tetap). Kedua builder embed memakai title `✦ CHALLANGES CAFE2_AN` dan description `-# OPEN • NN/50`. Dockerfile menyalin modul baru. Tes baru 8 OK; seluruh tes 33 OK; py_compile OK. Tidak ada commit.
- 2026-12-16: Tugas 5B selesai. `card_renderer.py` memakai `CARD_PROFILES` (`embed` 400/300, `attachment` 520/400 untuk 5C), `geometry_for_width` (400 → `192/168/236/160/392`; 520 → `250/226/294/222/512`), langkah font A–E, `OpenSans-Medium.ttf`, `OUTPUT_SCALE=3`/`RENDER_SCALE=6` (bisa 2/3/4 lewat `CHALLENGE_CARD_SCALE`), warna baru, label `CHALLANGES`, dan poster cover/contain/alpha-contain. `_wrap_text` tidak lagi memotong tetap; kalau langkah E masih meluap, baris dipangkas dengan `…` dan dicatat di `RenderResult.truncated`/`layout.truncated`. Tes renderer ditulis ulang jadi 14 tes; seluruh tes 34 OK; py_compile OK. Enam preview: `demo`, `tanpa_poster`, `poster_transparan`, `ramai`, `sangat_panjang`, `contoh_user`. Tidak ada commit.
- 2026-12-16: Tugas 5C selesai. `main.py` memakai `_env_flag`, `CHALLENGE_CARD_ATTACHMENT` (default aktif), merender kartu kedua dengan profil `attachment` sebagai `challenge-NN-lampiran.png`, dan mengirim follow-up ephemeral berisi notifikasi pemotongan (`LOMBA`/`HADIAH`/`DEADLINE`/`TINGGI`) untuk kartu maupun lampiran. Embed tetap memakai kartu profil `embed`; lampiran non-gambar tetap ikut. `.env.example` ditambah tiga nama key kartu. Tes integrasi baru 4; seluruh tes 38 OK; py_compile OK. Siap commit sesuai permintaan owner.

- 2026-12-16: Tugas 6A selesai. card_renderer.py: profil ttachment 550x340 (ganti 520x400), POSTER_MIN=round(0.20*W) (400->80, 550->110), pemilihan langkah font menolak langkah yang menyisakan ruang poster < POSTER_MIN, build memaksa poster_h >= POSTER_MIN (truncate baris terbanyak dulu bila perlu). Penyebab bug ~55px: kode lama menerima langkah bila height<=MAX_H saja dan menghitung poster_h = min(ideal, max_h-non_poster) tanpa floor POSTER_MIN; saat non_poster besar, poster terjepit ke 55px tapi total masih <=300 sehingga lolos seleksi. Glyph-missing: _clean_text membuang char yang mask-nya sama dengan U+FFFF (perbandingan bytes/getbbox), log logger.info, dan menghapus spasi tepat setelah # bila ada glyph-missing di wilayah itu. main.py: CHALLENGE_CARD_MODE default ttachment (content native, tanpa embed, 1 PNG challenge-<id>.png profil attachment) / mbed (1 embed+set_image profil embed, tanpa kartu kedua); CHALLENGE_CARD_IMAGE=0 tetap legacy; counter/edit konten tidak dirender ulang (helper content tersedia). .env.example ganti ke CHALLENGE_CARD_MODE. Tes: 47 OK. Preview: 8 skenario x 2 profil (*_embed/*_attachment _on_dark/_1x) + cetak metrik. kasus_ramai embed: step D poster_h=92 height=300 truncated False. kasus_ramai attachment: step C poster_h=114 height=340 truncated False. kasus_pendek attachment: step A truncated False.

## Checklist uji manual (TUGAS 4B)

- [ ] Buat challenge **BARU** memakai poster PNG transparan. Pesan lama tidak berubah otomatis.
- [ ] Latar poster tetap transparan: tidak ada latar putih, tidak ada kotak-kotak hitam.
- [ ] Gambar kartu tampil selebar ±400 px di Discord dan teks masih terbaca (tidak mengecil).
- [ ] Tidak ada panel yang lebih terang di sekeliling kartu.
- [ ] Label CHALLANGES / HADIAH / DEADLINE tebal dan berwarna krem.
- [ ] Join beberapa kali: counter berubah, gambar kartu tetap ada.
- [ ] Cek di HP: keterbacaan teks masih oke.
- [ ] Cek tema terang: teks krem tidak terbaca — batasan yang diketahui, hanya dilaporkan.

Catatan: poster lama yang tersimpan lokal setelah konversi RGB **tidak bisa dipulihkan**; unggah ulang poster aslinya bila ingin alpha kembali.

- 2026-12-16: Tugas 6B selesai. Investigasi (step 1): /challange (main.py:4017-4043) hanya punya modal tanpa param; tidak ada command/button edit challenge (yang ada hanya /challange-menang). challenges pakai kolom eksplisit + migrasi ALTER TABLE ... ADD COLUMN try/except; challenge send tanpa llowed_mentions. Implementasi: tambah param /challange opsional kirim_ke (channel) + catatan_kirim (<=100, 1 baris, dinormalisasi); simpan opsional ke DB (delivery_channel_id INTEGER nullable, delivery_note TEXT default '') via migrasi; helper _normalize_delivery_note/uild_delivery_line; uild_challenge_content/uild_challenge_image_embed menambah baris delivery bila ada (attachment: baris ke-3 content; embed: baris ke-2 description setelah status). Kirim challenge pakai llowed_mentions=discord.AllowedMentions.none() (catatan @everyone tidak ping). Counter/edit belum ada di repo; builder mendukung status+delivery untuk preservasi. Tes baru 6 (ChallengeDelivery6BTests a-e + note normalize) = total 53 OK; py_compile OK. Penyesuaian kecil: test 	est_status_lain_yang_ada_mengikuti_format_sama (6A) diubah agar menerima status default OPEN pada uild_challenge_image_embed (dibutuhkan untuk preservasi status+delivery 6B; format output tetap sama). Tidak ada commit/push sampai tahap laporan.
- 2026-12-16: Tugas 6C selesai. CHECKLIST-MANUAL-KARTU-CHALLENGE.md diperbarui sesuai perilaku 6A/6B (preview profil embed/attachment, mode attachment/embed/legacy, 4 kombinasi delivery, anti-ping allowed_mentions.none, kompatibilitas data lama, batasan known). 53 tes OK.

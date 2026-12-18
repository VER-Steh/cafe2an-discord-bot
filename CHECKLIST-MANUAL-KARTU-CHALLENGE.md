# Checklist Manual - Kartu Challenge PNG (CAFE2_AN)

Checklist ini diperbarui untuk status 6A/6B (6C). Cek otomatis sudah lulus (`53 tests OK`, `py_compile OK`); item di bawah untuk verifikasi manual owner di Discord / pratinjau visual.

## A. Pratinjau statis 6A (Pillow, folder `preview/`)

Preview 6A ada per skenario x profil (`embed` 400px, `attachment` 550px) x latar (`_1x.png` = skala 1x di `#2B2D31`, `_on_dark.png` = komposit latar gelap). Skenario utama 6A: `kasus_ramai` dan `kasus_pendek` (plus skenario lama).

- [ ] `kasus_ramai_embed_1x.png` (400x300) dan `kasus_ramai_attachment_1x.png` (550x340): poster tetap terbaca (tidak "gepeng"/kecil), teks utama masih terbaca; tidak ada ruang kosong besar yang tidak perlu.
- [ ] `kasus_pendek_embed_1x.png` dan `kasus_pendek_attachment_1x.png`: layout proporsional (poster tidak mendominasi berlebihan), tinggi kartu wajar.
- [ ] Untuk semua preview `_on_dark.png`: kartu transparan menempel rapi di latar gelap (tidak ada panel/kotak putih/hitam mengelilingi kartu).
- [ ] Poster alpha/transparan (`poster_transparan_*_1x.png`) tetap transparan (bukan kotak-kotak hitam / latar putih).
- [ ] Label `CHALLANGES` / `HADIAH` / `DEADLINE` terbaca; divider diamond oranye terlihat; teks tidak tumpang tindih.
- [ ] `tanpa_poster_*`: blok poster hilang total, tidak ada ruang kosong besar di atas.
- [ ] `sangat_panjang_*`: bila ada pemotongan, elipsis `.` muncul dan hanya pada kasus yang memang kepanjangan (cek metrik 6A: `kasus_ramai`/`kasus_pendek` tidak truncated).
- [ ] Tidak ada kotak tofu/glyph aneh yang mengganggu untuk karakter umum; emoji yang tidak didukung memang dibuang (bukan digambar kotak).

## B. Mode pengiriman 6A (Discord manual / owner)

- [ ] Default `CHALLENGE_CARD_MODE=attachment` (atau env tidak diset): pesan challenge terkirim **tanpa embed**, berisi teks native + **1 lampiran PNG** `challenge-<nomor>.png` (profil 550x340). Tidak ada kartu kedua.
- [ ] Isi content native default (tanpa delivery): baris 1 `**✦ CHALLANGES CAFE2_AN**`, baris 2 `-# OPEN • NN/50`.
- [ ] `CHALLENGE_CARD_MODE=embed`: pesan pakai **1 embed** + gambar kartu (set image), **tanpa** lampiran kartu PNG kedua. Judul/description/status tetap benar.
- [ ] `CHALLENGE_CARD_IMAGE=0`: fallback ke embed legacy lama (field LOMBA/HADIAH/DEADLINE + poster lama) tanpa error/crash.
- [ ] Render gagal (simulasi): bot tidak crash; fallback ke legacy embed.
- [ ] Tombol/komponen bawah kartu (jika ada di deploy) tetap berfungsi; `/challange-menang` tetap berfungsi.

## C. Info pengiriman native 6B (Discord manual / owner)

Perintah: `/challange` (admin) dengan opsi opsional `kirim_ke` (channel) dan `catatan_kirim` (maks 100 char, 1 baris). **Tidak ada command edit challenge** di repo.

- [ ] Cuma `kirim_ke` diisi: baris delivery muncul sebagai `-# Kirim di: <#channel>` (mention channel valid, tampil native).
- [ ] Cuma `catatan_kirim` diisi: baris delivery muncul sebagai `-# Kirim di: {catatan}`.
- [ ] `kirim_ke` + `catatan_kirim` diisi: `-# Kirim di: <#channel> • {catatan}`.
- [ ] Tanpa `kirim_ke` dan tanpa `catatan_kirim`: **tidak ada** baris `Kirim di:` sama sekali (format lama tetap).
- [ ] Mode attachment: baris delivery jadi **baris ke-3** content (setelah judul + status).
- [ ] Mode embed: baris delivery jadi **baris ke-2** description (setelah baris status).
- [ ] Catatan mengandung `@everyone` / mention: **tidak ada ping massal** (pesan dikirim dengan `allowed_mentions` none).
- [ ] `catatan_kirim` > 100 char / mengandung newline: dipotong/dirapikan aman (1 baris, max 100).
- [ ] Data challenge lama (tanpa kolom delivery) tetap tampil normal; tidak ada baris delivery kosong/aneh.
- [ ] Counter/status (jika nanti ada jalur edit): konten/status berubah tapi baris delivery tetap ikut (dicakup test builder; belum ada jalur edit di repo).

## D. Penyimpanan / kompatibilitas

- [ ] Poster disimpan lokal di `data/posters/<nomor><ext>` dan `poster_path` terisi di DB.
- [ ] Kolom `delivery_channel_id` / `delivery_note` tersimpan di DB (opsional, boleh kosong/NULL).
- [ ] Lampiran non-gambar asli (jika ada) tetap ikut terkirim bersama kartu.
- [ ] Pesan challenge lama tidak berubah otomatis.

## E. Batasan yang diketahui (bukan bug 6A/6B)

- [ ] Tidak ada alur join/leave/counter peserta challenge.
- [ ] Tidak ada admin-edit pesan challenge (counter/status edit belum ada di repo).
- [ ] Tema terang: teks krem bisa kurang kontras (batasan desain yang diketahui).
- [ ] `data/cafe2an.db` nyata tidak ada di worktree lokal pengujian ini; verifikasi data lama nyata dilakukan manual oleh owner.

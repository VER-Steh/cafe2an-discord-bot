# Checklist Manual — Kartu Challenge PNG (CAFE2_AN)

Buka file di folder `preview/`:
- `demo_1x.png` — demo dengan placeholder poster (400×300).
- `tanpa_poster_1x.png` — tanpa poster (400×124).
- `poster_transparan_1x.png` — poster alpha (400×300).
- `ramai_1x.png` — teks banyak baris + poster (400×300).
- `sangat_panjang_1x.png` — truncasi terlapor (400×298).
- `contoh_user_1x.png` — contoh teks/poster pemilik (400×300).

## A. Pratinjau statis (Pillow)

- [ ] `demo_1x.png` berukuran **400×300**, latar kartu transparan; pratinjau `demo_on_dark.png` menempel di tiga latar gelap.
- [ ] Blok poster ada di atas, sudut membulat, border tipis, dan teks `POSTER` di tengah (placeholder demo).
- [ ] `CHALLANGES` di kiri, `HADIAH` di kanan; keduanya sejajar, tidak tumpang tindih dengan divider.
- [ ] Garis putus-putus vertikal di tengah dan diamond kecil dengan titik tengah oranye terlihat jelas.
- [ ] `DEADLINE` ada di bawah dua kolom, teks tidak keluar area kartu.
- [ ] `tanpa_poster_1x.png` berukuran **400×124**: blok poster benar-benar hilang, `y_kolom = 0`, tidak ada ruang kosong besar di atas.
- [ ] `sangat_panjang_1x.png` berukuran **400×298**: langkah font turun ke E, elipsis `…` muncul, dan metrik `truncated` di konsol mencantumkan `lomba`/`hadiah`.
- [ ] Emoji di teks tidak dirender sebagai kotak/`?` (memang sengaja dibuang oleh renderer).
- [ ] Karakter aksen (`é`, `ï`, `—`) masih terbaca normal.

## B. Perilaku di Discord (setelah deploy / manual oleh owner)

- [ ] `/challange` dengan `CHALLENGE_CARD_IMAGE=1` mengirim embed berjudul `✦ CHALLANGES CAFE2_AN` dan description `-# OPEN • NN/50`.
- [ ] Isi LOMBA/HADIAH/DEADLINE sudah **tidak** lagi jadi field embed; tampil di dalam attachment `challenge-<nomor>.png`.
- [ ] Embed hanya memakai satu attachment PNG untuk kartu; lampiran non-gambar (jika ada) tetap ikut terpasang.
- [ ] Dengan `CHALLENGE_CARD_ATTACHMENT=1`, pesan juga memuat `challenge-<nomor>-lampiran.png` (profil 520) yang bisa dibuka ukuran penuh.
- [ ] Follow-up ephemeral admin menyebut nama lampiran dan, bila ada, notifikasi `Teks dipangkas: ...` untuk kartu/lampiran.
- [ ] Poster yang dikirim user ikut ter-embed di PNG, bukan lagi dikirim sebagai file terpisah `poster.*` pada mode gambar.
- [ ] File poster tersimpan di `data/posters/<nomor><ext>` dan kolom `challenges.poster_path` terisi di SQLite `data/cafe2an.db`.
- [ ] Jika modul `card_renderer`/font gagal di-load atau render error, bot **tidak crash**: fallback ke embed lama berisi field LOMBA / ornamen / HADIAH / DEADLINE + poster `poster.*`.
- [ ] Jika `CHALLENGE_CARD_IMAGE=0`, bot memakai embed lama (mode gambar mati) tanpa error.
- [ ] Jika `CHALLENGE_CARD_ATTACHMENT=0`, hanya kartu embed yang dikirim (tanpa file lampiran 520).
- [ ] Tombol/komponen bawah kartu (jika ada di versi deploy) tetap berfungsi seperti sebelumnya — integrasi ini tidak mengubah tombol.
- [ ] `/challange-menang` tetap berfungsi seperti sebelumnya (tidak tersentuh).

## C. Yang sengaja tidak ada di repo ini

- [ ] Tidak ada alur join/leave/counter peserta pada challenge, jadi tidak ada tes “counter berubah tapi gambar tetap”.
- [ ] Tidak ada admin-edit pesan challenge, jadi tidak ada tes “edit without re-render”. Jika nanti ditambahkan, pakai `poster_path`/`attachment_url` yang sudah disimpan.

Centang semua kotak di A sebelum lanjut deploy; B dilakukan manual oleh owner di server.

# Checklist Manual — Kartu Challenge PNG (CAFE2_AN)

Buka file di folder `preview/`:
- `card_demo.png` — demo dengan placeholder poster.
- `card_demo_no_poster.png` — tanpa poster.
- `card_demo_long.png` — teks panjang + poster nyata (crop cover).

## A. Pratinjau statis (Pillow)

- [ ] `card_demo.png` berukuran **960×708**, latar abu tua opaque (`#2B2D31`), tidak transparan.
- [ ] Blok poster ada di atas, sudut membulat, border tipis, dan teks `POSTER` di tengah (placeholder demo).
- [ ] `LOMBA` di kiri, `HADIAH` di kanan; keduanya sejajar, tidak tumpang tindih dengan divider.
- [ ] Garis putus-putus vertikal di tengah dan diamond kecil dengan titik tengah oranye terlihat jelas.
- [ ] `DEADLINE` ada di bawah dua kolom, teks tidak keluar area kartu.
- [ ] `card_demo_no_poster.png` berukuran **960×276**: blok poster benar-benar hilang, `y_kolom = 0`, tidak ada ruang kosong besar di atas.
- [ ] `card_demo_long.png` berukuran **960×928**: poster ter-crop cover (tidak gepeng), teks panjang ter-wrap rapi,ada elipsis `…` jika terpotong, dan tidak ada teks yang menimpa divider/kolom lain.
- [ ] Emoji di teks tidak dirender sebagai kotak/`?` (memang sengaja dibuang oleh renderer).
- [ ] Karakter aksen (`é`, `ï`, `—`) masih terbaca normal.

## B. Perilaku di Discord (setelah deploy / manual oleh owner)

- [ ] `/challange` dengan `CHALLENGE_CARD_IMAGE=1` mengirim embed yang judulnya tetap `✦ CHALLANGES CAFE2_AN · NN/50` (termasuk ejaan `CHALLANGES`) dan deskripsi/status tetap `OPEN · NN/50`.
- [ ] Isi LOMBA/HADIAH/DEADLINE sudah **tidak** lagi jadi field embed; tampil di dalam satu attachment `challenge-<id>.png`.
- [ ] Embed hanya memakai satu attachment PNG untuk kartu; lampiran non-gambar (jika ada) tetap ikut terpasang.
- [ ] Poster yang dikirim user ikut ter-embed di PNG (crop cover), bukan lagi dikirim sebagai file terpisah `poster.*` pada mode gambar.
- [ ] File poster tersimpan di `data/posters/<nomor><ext>` dan kolom `challenges.poster_path` terisi di SQLite `data/cafe2an.db`.
- [ ] Jika modul `card_renderer`/font gagal di-load atau render error, bot **tidak crash**: fallback ke embed lama berisi field LOMBA / ornamen / HADIAH / DEADLINE + poster `poster.*`.
- [ ] Jika `CHALLENGE_CARD_IMAGE=0`, bot memakai embed lama (mode gambar mati) tanpa error.
- [ ] Tombol/komponen bawah kartu (jika ada di versi deploy) tetap berfungsi seperti sebelumnya — integrasi ini tidak mengubah tombol.
- [ ] `/challange-menang` tetap berfungsi seperti sebelumnya (tidak tersentuh).

## C. Yang sengaja tidak ada di repo ini

- [ ] Tidak ada alur join/leave/counter peserta pada challenge, jadi tidak ada tes “counter berubah tapi gambar tetap”.
- [ ] Tidak ada admin-edit pesan challenge, jadi tidak ada tes “edit without re-render”. Jika nanti ditambahkan, pakai `poster_path`/`attachment_url` yang sudah disimpan.

Centang semua kotak di A sebelum lanjut deploy; B dilakukan manual oleh owner di server.

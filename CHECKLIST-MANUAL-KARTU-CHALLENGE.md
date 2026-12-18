# Checklist Manual - Kartu Challenge (CAFE2_AN)

Checklist ini diperbarui untuk **TAHAP 7C** (tata letak bawaan Components V2). Cek otomatis terakhir: `67 tests OK`, `py_compile OK`. Item di bawah untuk verifikasi manual owner di Discord asli; saya tidak bisa melihat gambar, jadi mohon langsung dicentang dan dilaporkan (termasuk ukuran poster).

## A. Buat challenge BARU dengan tata letak V2

Perintah: `/challange` (admin), isi modal seperti biasa. **Jangan edit/hapus pesan challenge lama** — pesan lama berformat embed harus tetap tidak berubah dan tombol lamanya tetap bekerja.

- [ ] Challenge baru terkirim sebagai **SATU pesan**: tanpa `content` dan tanpa embed.
- [ ] Pesan berupa **kotak berlatar panel dengan garis aksen beige di sisi kiri** (`#ECDCC8`).
- [ ] Urutan isi dari atas ke bawah persis:
  1. Judul tebal `**✦ CHALLANGES CAFE2_AN**` + baris kecil `-# OPEN • NN/50`.
  2. Poster di atas (hanya bila ada poster).
  3. Garis pemisah.
  4. `**CHALLANGES**` + isi lomba.
  5. `**HADIAH**` + isi hadiah.
  6. `**DEADLINE**` + isi deadline.
  7. (Bila `kirim_ke`/`catatan_kirim` diisi) garis pemisah + `-# Kirim di: ...`.
  8. Garis pemisah + baris tombol.
- [ ] Ejaan judul tetap `CHALLANGES` (bukan `CHALLENGES`); label `HADIAH`, `DEADLINE` persis.
- [ ] Tidak ada teks ganda: tidak ada salinan isi di `content` maupun embed.

## B. Poster PNG transparan

- [ ] Poster dengan alpha (transparan) tampil **di atas latar panel**, bukan kotak hitam, bukan latar putih.
- [ ] Poster tidak terpotong/terpenggal; seluruh gambar masih terlihat.
- [ ] Bila tanpa poster sama sekali: tidak ada MediaGallery / ruang kosong di atas teks.
- [ ] **Ukur ukuran poster yang tampil di Discord** (lebar × tinggi, dalam px): `__________ × __________ px`. Mohon laporkan angkanya.
- [ ] Bandingkan dengan kartu gambar lama (embed ≈400×300, lampiran ≈550×350): poster V2 tampil lebih besar/tidak mengecil.

## C. Isi ramai (teks panjang)

Buat challenge dengan isi lebih kurang: lomba **6 baris**, hadiah **5 baris**, deadline **3 baris**.

- [ ] Ke-6 baris lomba, ke-5 baris hadiah, dan ke-3 baris deadline **muncul utuh**.
- [ ] Tidak ada elipsis `…`, tidak ada pemotongan, tidak ada baris yang menghilang.
- [ ] Ukuran font teks **tidak mengecil** dibanding challenge pendek (tidak ada "step terkecil" seperti pada kartu PNG).
- [ ] Baris baru dari modal tetap jadi baris baru (bukan literal `\n`).
- [ ] Teks tidak tumpang tindih dengan poster, garis pemisah, atau tombol.
- [ ] Bila total teks sengaja dibuat >4000 karakter: submit ditolak dengan pesan ephemeral `Total teks terlalu panjang (X dari maks 4000 karakter)` dan **tidak ada challenge yang dibuat**.

## D. Info pengiriman (`kirim_ke` / `catatan_kirim`)

- [ ] Isi `kirim_ke` dengan channel sungguhan: tampil sebagai `-# Kirim di: <#channel>` dan **mention bisa diklik** (membuka channel).
- [ ] Isi `catatan_kirim = @everyone`: **tidak ada notifikasi/@everyone ping** sama sekali; teks hanya tampil sebagai catatan biasa.
- [ ] `kirim_ke` + catatan keduanya diisi: dipisah ` • `; bagian yang kosong hilang beserta pemisahnya.
- [ ] Tanpa keduanya: tidak ada baris `Kirim di:` sama sekali.
- [ ] `catatan_kirim` >100 karakter / mengandung newline: tetap 1 baris, maks 100 karakter.

## E. Tombol Join/Keluar dan counter

- [ ] Tombol `Join (0)` dan `Keluar (0)` tampil di baris bawah panel, custom_id tidak berubah antar update.
- [ ] Klik `Join` beberapa kali (oleh beberapa akun): angka pada label tombol **bertambah** (`Join (1)`, `Join (2)`, ...).
- [ ] Klik `Keluar`: angka **berkurang**; klik berulang tidak menghapus/menambah dua kali.
- [ ] Setiap kali counter berubah: **poster dan seluruh teks tetap ada**, tidak hilang, tidak berubah ukuran.
- [ ] Saat peserta mencapai 50: status berubah menjadi `FULL`; Join berikutnya ditolak dengan pesan ephemeral, bot tidak error.
- [ ] Balasan ephemeral setelah klik hanya terlihat oleh yang menekan.

## F. Restart bot

- [ ] Restart bot tanpa menghapus pesan challenge V2.
- [ ] Tombol `Join`/`Keluar` pada challenge V2 yang **sudah ada** tetap merespons dan counter masih benar (view didaftarkan ulang dari arsip DB).
- [ ] Challenge lama berformat embed tidak berubah dan tidak ikut mendapat tombol V2.

## G. Tema terang & HP

- [ ] Discord **tema terang**: teks di dalam panel tetap terbaca (kontras cukup, garis beige masih terlihat).
- [ ] Discord **tema gelap**: teks tetap terbaca seperti sebelumnya.
- [ ] **HP / mobile**: panel, poster, tiga bagian teks, dan dua tombol tidak terpotong; tombol masih bisa diketuk.
- [ ] Layar sempit: baris panjang membungkus rapi, tidak menimpa tombol.

## H. Mode lama (tetap tersedia, bukan bawaan)

- [ ] `CHALLENGE_CARD_MODE=attachment`: pesan tanpa embed dengan content `**✦ CHALLANGES CAFE2_AN**` / `-# OPEN • NN/50` + 1 lampiran kartu PNG (perilaku 6A).
- [ ] `CHALLENGE_CARD_MODE=embed`: 1 embed + gambar kartu, tanpa lampiran kartu kedua.
- [ ] `CHALLENGE_CARD_IMAGE=0`: paksa embed legacy; bot tidak crash.
- [ ] Simulasi kegagalan pengiriman V2: error dicatat, bot tetap hidup, pesan jatuh ke tampilan legacy.
- [ ] Tidak ada command edit challenge di repo; `kirim_ke`/`catatan_kirim` hanya bisa diisi saat membuat challenge.

## I. Catatan pengukuran untuk laporan

Mohon isi dan kirim kembali:

- Ukuran poster tampil (V2): `__________ × __________ px`
- Ukuran font teks ramai vs pendek: `sama / lebih kecil / lebih besar`
- Tema terang terbaca: `YA / TIDAK` · Mobile terbaca: `YA / TIDAK`
- Tombol setelah restart bekerja: `YA / TIDAK`
- `@everyone` memicu notifikasi: `YA / TIDAK`

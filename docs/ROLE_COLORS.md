# ROLE COLORS — CAFE2_AN

> Nama role **sama seperti server SIMPUL**. Yang berubah hanya **warna**, dan warna
> di-set manual di Discord (bukan oleh bot). Tidak ada perubahan kode maupun `.env`.

Palet ini berangkat dari warna khas logo **Cream Latte `#C3B3A4`**, lalu dibuat
**lebih terang dan lebih bervariasi** supaya tidak terasa flat di tema gelap
Discord. Versi v1 terlalu banyak greige; v2 menaikkan *lightness* dan menambah
perbedaan hue yang masih hangat (cream, honey, rose, soft blue).

Catatan: Discord **tidak mendukung gradient** pada warna role — satu role hanya
satu hex. "Tidak flat" di sini dicapai dengan **jenjang terang → gelap yang jelas**
dan **perbedaan saturasi** antar tier, bukan efek gradasi.

## Role inti & staff

| Role | Warna | Nama warna |
| --- | --- | --- |
| `✦ Founder` | `#E8D5B7` | Bright Cream — paling terang, role tertinggi |
| `◈ Administrator` | `#DCC3A0` | Latte Cream |
| `◆ Moderator` | `#C9A77E` | Warm Caramel |
| `◇ Staff` | `#B08D6B` | Light Mocha |
| `SIMPUL` (role bot, nama tetap) | `#E0B7B2` | Soft Rose — sengaja beda dari Member |
| `⚙ Bots` | `#C7BDB2` | Light Greige |

## Role anggota

| Role | Warna | Nama warna |
| --- | --- | --- |
| `○ Newcomer` | `#B9B0A4` | Warm Gray — lebih terang dari v1 |
| `● Member` | `#F0E2CC` | Vanilla Glow — cerah, bukan putih murni |

## Role umur (gradasi coffee, versi cerah)

| Role | Warna | Nama warna |
| --- | --- | --- |
| `< 18` | `#F6E8D2` | Cream Mist |
| `18-20` | `#EAD3AE` | Vanilla Latte |
| `21-24` | `#DCBC90` | Honey Latte |
| `25-29` | `#CBA476` | Light Caramel |
| `>30` | `#B98D63` | Warm Mocha — tetap terang, enak dibaca |

## Role gender

| Role | Warna | Nama warna |
| --- | --- | --- |
| `♂ Male` | `#A8C6D4` | Soft Sky — biru muda desaturated, tetap selaras |
| `♀ Female` | `#E4B6B2` | Soft Rose — versi lebih cerah dari Rose Latte |

## Cara pasang

1. **Server Settings → Roles → pilih role → Role Color → Custom**, masukkan hex di atas.
2. Urutan role (drag) — **penting supaya warnanya tidak seragam lagi**:

   ```text
   ✦ Founder → ◈ Administrator → ◆ Moderator → ◇ Staff →
   SIMPUL → ⚙ Bots → role umur → role gender →
   ● Member → ○ Newcomer
   ```

3. Discord hanya menampilkan **satu warna**, yaitu warna role dengan posisi paling
   tinggi yang punya warna. Karena `● Member` sekarang berwarna cerah (`#F0E2CC`),
   role umur/gender **wajib diletakkan di atasnya** kalau mau warnanya ikut tampil.
   Kalau tidak, semua anggota akan terlihat vanilla dan tetap terasa flat.

## Catatan

- Role bernama `SIMPUL` sengaja tetap dipakai sesuai keputusan "teks UI saja".
- File ini hanya dokumentasi; bot tidak mengubah warna role secara otomatis.
- `.env.example` dan `.env` tidak berubah.
- Perubahan v1 → v2: semua hex dinaikkan lightness-nya, rose/blue diberi saturasi
  sedikit lebih kuat, dan urutan role diubah supaya variasi warna benar-benar tampil.

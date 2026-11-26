# ROLE COLORS — CAFE2_AN

> Nama role **sama seperti server SIMPUL**. Yang berubah hanya **warna**, dan warna
> di-set manual di Discord (bukan oleh bot). Tidak ada perubahan kode maupun `.env`.

Palet ini berangkat dari warna khas logo **Cream Latte `#C3B3A4`**, lalu
dinetralkan supaya enak dibaca di tema gelap Discord.

## Role inti & staff

| Role | Warna | Nama warna |
| --- | --- | --- |
| `✦ Founder` | `#C3B3A4` | Cream Latte — warna khas brand, role tertinggi |
| `◈ Administrator` | `#D8C4A8` | Latte Foam |
| `◆ Moderator` | `#B59A7F` | Mocha Latte |
| `◇ Staff` | `#947C66` | Flat White |
| `SIMPUL` (role bot, nama tetap) | `#E6D8C3` | Vanilla Cream |
| `⚙ Bots` | `#B7ADA0` | Greige / abu susu |

## Role anggota

| Role | Warna | Nama warna |
| --- | --- | --- |
| `○ Newcomer` | `#A9A196` | Greige muda — kesan "masih baru" |
| `● Member` | `#C9B091` | Biscuit — hangat, naik kelas dari Newcomer |

## Role umur (gradasi coffee)

| Role | Warna | Nama warna |
| --- | --- | --- |
| `< 18` | `#DCCBB6` | Cream ringan |
| `18-20` | `#CBB59A` | Latte |
| `21-24` | `#B89F84` | Café au lait |
| `25-29` | `#A1876E` | Mocha |
| `>30` | `#8B735D` | Espresso lembut |

## Role gender

| Role | Warna | Nama warna |
| --- | --- | --- |
| `♂ Male` | `#9FB2BD` | Blue Gray — desaturated, selaras dengan palet hangat |
| `♀ Female` | `#C9A3A0` | Rose Latte — diambil dari tone rose logo |

## Cara pasang

1. **Server Settings → Roles → pilih role → Role Color → Custom**, masukkan hex di atas.
2. Urutan role (drag):  
   `✦ Founder` → `◈ Administrator` → `◆ Moderator` → `◇ Staff` → `SIMPUL` →
   `⚙ Bots` → `● Member` → `○ Newcomer` → role umur → role gender.
3. Discord hanya menampilkan **satu warna**, yaitu warna role dengan posisi paling
   tinggi yang punya warna. Kalau ingin warna `● Member` yang tampil, taruh role
   umur/gender di bawahnya atau set warnanya ke **Default**. Kalau ingin warna
   umur/gender ikut tampil, taruh di atas `● Member` (warna Member akan kalah).

## Catatan

- Role bernama `SIMPUL` sengaja tetap dipakai sesuai keputusan "teks UI saja".
- File ini hanya dokumentasi; bot tidak mengubah warna role secara otomatis.
- `.env.example` dan `.env` tidak berubah.

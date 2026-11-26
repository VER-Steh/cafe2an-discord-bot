# FEATURES — Canon Fitur CAFE2_AN

> Identitas UI memakai **CAFE2_AN**, warna embed **#C3B3A4 (Cream Latte)**, database `data/cafe2an.db`.
> Nama channel/role bisa dioverride lewat `.env` (lihat README.md). Fitur tetap setara SIMPUL.

> File ini adalah **sumber kebenaran untuk scope fitur**.
> Pemilik project akan memberikan daftar fitur beserta detailnya; daftar itu
> ditulis di sini **sebelum** implementasi dimulai.

## Status fitur V1 (sudah ada di `main.py`)

| # | Fitur | Status | Pemicu | Effect |
| --- | --- | --- | --- | --- |
| F1 | Auto role Newcomer | ✅ Implemented | `on_member_join` | Role `○ Newcomer` diberikan otomatis ke anggota baru (non-bot, guild sesuai `GUILD_ID`) |
| F2 | Kartu Welcome | ✅ Implemented | `on_member_join`, `/testwelcome` | `LayoutView` + `welcome.png`: sapaan, mention, nomor anggota, tanggal gabung, tombol verifikasi |
| F3 | Tombol verifikasi permanen | ✅ Implemented | Klik `✦ Mulai Verifikasi` | `custom_id = simpul:onboarding:start`, tetap aktif setelah restart lewat `add_view()` |
| F4 | Wizard verifikasi 2 langkah | ✅ Implemented | `/verify` atau tombol welcome | Intro → **perkenalan wajib** → role Member; deskripsi tiap step pendek |
| F5 | ~~Pilihan minat~~ | 🗑 Dihapus (D45) | — | Langkah "Pilih minat" dicopot: tidak ada fitur yang memakai datanya |
| F6 | Selesaikan verifikasi | ✅ Implemented | Otomatis saat perkenalan terkirim | Tambah `● Member`, hapus `○ Newcomer`, set flag Verify Member Discord (`bypass_verification=True`, D48), balas ephemeral berisi status + role |
| F7 | Pesan About | ✅ Implemented | `/postabout` | Kartu `about.png`, di-pin, menyimpan `message_id` untuk diedit berikutnya |
| F8 | Slash command admin | ✅ Implemented | `/testwelcome`, `/postabout`, `/postwarningchat` | `default_permissions(administrator=True)` + `has_permissions` |
| F9 | Logging & error handling | ✅ Implemented | Seluruh alur | Logger `simpul` + log channel bergulir satu pesan (D47; fallback D46), pesan perbaikan untuk token/intent/sync/izin |
| F10 | Auto-kick channel hasil `/postwarningchat` + hapus pesan + kartu peringatan | ✅ Implemented | `on_message` + `/postwarningchat` | Channel tempat command dijalankan jadi auto-kick; pesan dihapus, DM dikirim, lalu kick |
| F11 | Akses channel setelah verifikasi | ✅ Implemented | `finish_verification` | Otomatis saat verifikasi; Member melihat semua channel kecuali kategori `⬡ MANAGEMENT` |
| F12 | Member join & leave tracking | ✅ Implemented | `on_member_join`, `on_member_remove` | Tabel `member_events` + log |
| F13 | Deteksi anggota bergabung kembali | ✅ Implemented | `on_member_join` | Cek event `leave` lama, flag `is_rejoin`, log khusus |
| F14 | Warning | ✅ Implemented | `/warn` | Simpan case, DM, log |
| F15 | Timeout / untimeout | ✅ Implemented | `/timeout`, `/untimeout` | Maks 28 hari, log |
| F16 | Kick & Ban | ✅ Implemented | `/kick`, `/ban` | Cek posisi role, log |
| F17 | Unban | ✅ Implemented | `/unban` | Berdasarkan ID user, log |
| F18 | Purge | ✅ Implemented | `/purge` | Maks 100; > 10 butuh konfirmasi tombol |
| F19 | Riwayat moderasi | ✅ Implemented | `/history` | 25 entri terakhir per target |
| F20 | Anti-Spam | ✅ Implemented | `on_message` | 5 pesan / 5 detik |
| F21 | Anti-Flood | ✅ Implemented | `on_message` | Jendela sama dengan F20 |
| F22 | Duplicate Message Detection | ✅ Implemented | `on_message` | 3 identik berturut / 5 detik |
| F23 | Mention Protection | ✅ Implemented | `on_message` | 5 mention per pesan |
| F24 | Member join & leave log | ✅ Implemented | `on_member_join`, `on_member_remove` | `/setlogchannel` |
| F25 | Message delete & edit log | ✅ Implemented | `on_message_delete`, `on_message_edit` | Butuh Message Content Intent |
| F26 | Moderation log | ✅ Implemented | Semua aksi F14–F23 | `/setlogchannel` |
| F27 | Role changes log | ✅ Implemented | `on_member_update` | Role ditambah/dicabut |
| F28 | Reset data percobaan `/destroydata` | ✅ Implemented | `/destroydata` | Admin / `✦ Founder`; kosongkan moderasi + tracking + challange, reset ID, DB file tetap ada |
| F29 | Lihat foto profil `/profile` | ✅ Implemented | `/profile [member]` | Kartu Components V2, avatar diperbesar; publik; dua avatar bila berbeda |
| F30 | Perkenalan lewat pop-up `/perkenalan` | ✅ Implemented | `/perkenalan`, `/setintroduction`, tombol "Buat perkenalan" (wizard + kartu) | Modal 5 field: dropdown gender wajib + 4 teks; usia angka 1–100; kartu gender di atas + auto thread; role umur otomatis; verifikasi langsung selesai |
| F31 | Challenge & pemenang (admin) | ✅ Implemented (belum live test) | `/challange`, `/challange-menang` | Pop-up 3 field (`challangenya`, `hadiahnya`, lampiran opsional via FileUpload); kartu Components V2 bergaya About dengan banner opsional; kode `challange 1` untuk challenge pertama; `/challange-menang` pilih banyak user lalu umumkan |
| F33 | Kartu Aturan CAFE2_AN | ✅ Implemented (belum live test) | `/postrule` | Kartu Components V2 format `/postabout`, isi 5 aturan persis dari pre-join question, banner opsional `assets/rule_cafe2an.png`, posting/edit + pin di channel tempat command dijalankan |
| F34 | Permalink pendek `/link shorten` | ✅ Implemented (belum live test) | `/link shorten` | Pop-up URL + alias opsional; validasi http/https; alias 5–30 karakter `[A-Za-z0-9_]`; da.gd → tinyurl → is.gd dengan fallback alias; balasan publik + tombol "Shorten Another" / "Try Again" |
| F35 | QR maker admin `/dev qr` | ✅ Implemented (belum live test) | `/dev qr` | Pop-up teks/link; embed publik `QR Code` memakai endpoint qrserver 300×300; satu tombol sekunder "Make QR" (D50) |

## Detail perilaku

### F1 — Auto role Newcomer

- Hanya untuk `member.guild.id == GUILD_ID` dan `not member.bot`.
- Role dicari **berdasarkan nama** `NEWCOMER_ROLE_NAME = "○ Newcomer"`.
- Kalau role tidak ada / bot tidak punya `Manage Roles` / posisi role bot di bawahnya,
  error dicatat dan welcome tetap dikirim.

### F2 — Kartu Welcome

- Channel dicari persis `WELCOME_CHANNEL_NAME = "👋・selamat-datang"`, fallback kata
  kunci `selamat-datang`.
- Kartu: `MediaGallery(welcome.png)` → `Section` dengan sapaan + `Thumbnail` foto profil
  → separator → ajakan verifikasi → tombol → footer.
- Fallback: kalau `assets/welcome.png` tidak ada, pesan tetap dikirim tanpa banner.

### F4 — Wizard verifikasi

| Langkah | Fokus | Interaksi | Teks step (singkat) |
| --- | --- | --- | --- |
| 1 | Lihat dulu | 4 link channel + `Lanjut ke perkenalan` | "Buka channel di bawah, lalu tekan **Lanjut ke perkenalan**." |
| 2 | Perkenalan **wajib** | `Buat perkenalan` | "Tekan **Buat perkenalan**, lalu isi pop-up (gender ada di dalamnya). Verifikasi selesai otomatis setelah perkenalan terkirim." |

- Deskripsi step sengaja satu kalimat agar langsung dibaca dan diamalkan.
- **Perkenalan wajib & verifikasi otomatis:** tidak ada tombol
  `Selesai & jadi Member`. Begitu kartu perkenalan berhasil dikirim, bot
  menyimpan `bot_messages["introduction_done:<user_id>"]` lalu memanggil
  `finish_verification()` untuk memberi `● Member`, menghapus `○ Newcomer`, dan
  membuka akses channel. Balasan ephemeral menyebut status verifikasi **dan**
  nama role yang diberikan (role umur + role Member).
- Sejak **D48**, `finish_verification()` juga menyetel flag Discord
  `BYPASSES_VERIFICATION` lewat `member.edit(bypass_verification=True)` —
  setara tombol **Verify Member** bawaan Discord. Flag ini bukan role/badge dan
  tidak terlihat member lain; gunanya melewati onboarding/server verification.
  Kegagalan izin/API bersifat non-fatal dan hanya dicatat di log.
- Tidak ada langkah minat lagi (D45); hanya perkenalan yang tidak bisa dilewati.
- Seluruh pesan wizard `ephemeral = True`.
- Kalau member sudah punya `● Member`, `/verify` langsung membalas bahwa verifikasi
  selesai (tidak mengulang wizard).

### F5 — Daftar minat (dihapus)

F5 dicopot lewat **D45**. Dulu langkah ini memakai `INTEREST_OPTIONS` (7 opsi),
`InterestView`, dan tabel `member_interests`, tetapi pilihannya **tidak dibaca fitur
mana pun** — tidak mengubah role, channel, kartu perkenalan, maupun "Cari
se-Domisili" (itu memakai domisili). Sekarang wizard langsung dari "Lihat dulu"
ke "Perkenalan wajib". Helper `save_interests`/`get_interests`, konstanta
`INTEREST_OPTIONS`, `step_three_embed()`, dan tabel `member_interests` sudah
dibersihkan dari `main.py`. Catatan: kolom **Hobi/minat** di `IntroductionModal`
(lihat F30) **bukan** F5 dan tetap ada.

### F7 — Pesan About

- Channel dicari dengan kata kunci `tentang-simpul` (bisa dioverride lewat `ABOUT_CHANNEL_KEYWORD`).
- Isi: deskripsi CAFE2_AN, 6 poin aktivitas, ajakan santai, footer.
- Pesan lama berformat embed **dihapus lalu dikirim ulang** supaya menjadi Components V2.
- Pin gagal → dijelaskan di balasan perintah, tidak dibungkam.

### F10 — Auto-kick channel hasil `/postwarningchat`

**Tujuan:** menjaga channel yang ditentukan admin tetap kosong. Siapa pun yang
mengirim pesan di sana mendapat DM peringatan, pesannya dihapus, lalu ditendang.

**Channel tidak hard-coded.** Channel auto-kick adalah **channel tempat perintah
`/postwarningchat` dijalankan**. Menjalankan perintah itu di channel lain memindahkan
auto-kick ke channel tersebut. State disimpan di
`bot_messages["autokick_channel:<guild_id>"]`. Fallback untuk setup lama: key
`jangan_chat_warning`, lalu channel bernama mengandung `jangan-chat` — supaya perilaku
lama tetap jalan sebelum admin menjalankan ulang perintah.

**Pemicu:** event `on_message`. Tidak perlu Message Content Intent karena bot hanya
membaca `channel` dan `author`, bukan isi pesan.

**Kriteria pemicu (semua harus terpenuhi):**

1. `message.guild` ada dan `guild.id == GUILD_ID`.
2. `message.author` bukan bot dan bukan `guild.owner`.
3. Penulis tidak punya salah satu role: `✦ Founder`, `◈ Administrator`,
   `◆ Moderator`, `◇ Staff`, `CAFE2_AN`, `⚙ Bots`.
4. Penulis tidak punya izin `Administrator` maupun `Kick Members`.
5. `message.channel` adalah channel auto-kick yang terdaftar untuk guild itu.

**Urutan aksi:**

1. **Hapus pesan pelanggar** dari channel supaya tetap kosong. Butuh izin
   `Manage Messages` di channel itu. `Message.delete()` di discord.py 2.7.1
   **tidak menerima argumen `reason`** — jangan menambahkannya.
2. Kirim DM berisi kartu peringatan (gambar + teks) ke pelanggar.
3. Panggil `member.kick(reason="CAFE2_AN: mengirim pesan di channel auto-kick")`.
4. Catat ke log. Kalau DM gagal (DM tertutup) **atau** penghapusan gagal
   (izin/NotFound), tetap lanjut kick — kegagalan hanya dicatat, tidak memblokir.
5. Kalau bot tidak punya `Kick Members` atau role bot tidak lebih tinggi dari role
   pelanggar, kick dibatalkan dan error dicatat — bot tidak diam-diam gagal.

**Kartu peringatan:**

- `LayoutView` + `Container(accent_colour=EMBED_COLOR)` bergaya kartu welcome/About.
- Banner: `assets/warning_auto_kick.png` (sudah ada). Kalau file tidak ada,
  kartu dikirim tanpa banner + `log.warning` (fallback tetap dipertahankan).
- Isi: peringatan bahwa channel ini bukan untuk chat, bahwa pesan memicu auto-kick,
  dan arahan untuk pindah ke channel lain.
- Footer: `CAFE2_AN • Connect, Share, Build`.
- Dipasang permanen & di-pin di channel lewat `/postwarningchat`, dengan state
  disimpan di `bot_messages["autokick_channel:<guild_id>"]` supaya diedit, bukan
  menumpuk. Command hanya bisa dijalankan di channel teks.

**Rollout:** admin menjalankan `/postwarningchat` di channel yang ingin dijaga —
kartu dipasang sekaligus channel itu terdaftar sebagai auto-kick.

**Catatan risiko:** role `CAFE2_AN` ikut dikecualikan sesuai permintaan. Jika role itu
diberikan ke seluruh anggota, auto-kick tidak akan pernah terpicu untuk mereka.
Perlu dikonfirmasi saat live test.

### F11 — Akses channel setelah verifikasi

**Tujuan:** setelah menjadi `● Member`, anggota bisa melihat semua channel,
**kecuali** kategori `⬡ MANAGEMENT` beserta channel di dalamnya.

**Mekanisme:** permission overwrite pada **role** `● Member` (bukan per-member).
Sekali diterapkan berlaku untuk semua anggota yang punya role itu.

**Aturan overwrite:**

| Channel | `view_channel` untuk Member | `connect` (voice/stage) |
| --- | --- | --- |
| Semua channel di luar MANAGEMENT | `True` | `True` |
| Kategori `⬡ MANAGEMENT` + anakannya | `False` | `False` |

- Overwrite existing dibaca dulu (`channel.overwrites_for(member_role)`), lalu hanya
  field `view_channel` / `connect` yang diubah. Izin lain tidak dihapus.
- Kategori **dan** tiap channel di dalamnya sama-sama diatur, supaya tidak bergantung
  pada pewarisan overwrite kategori.
- Nama kategori dicari persis `⬡ MANAGEMENT`, fallback `MANAGEMENT`, lalu fallback
  kata kunci `MANAGEMENT` (case-insensitive).

**Kapan dijalankan:**

1. Otomatis di akhir `finish_verification()`, setelah role Member diberikan.
   Pertama kali bisa memakan waktu karena harus mengatur banyak channel; modal
   perkenalan sudah di-`defer` sebelum memanggilnya, jadi tidak melewati batas
   3 detik Discord.

Command manual `/setupverifiedaccess` sudah dihapus sesuai permintaan pemilik
(lihat D27). Apply ulang cukup dengan verifikasi anggota berikutnya atau mengatur
overwrite role `● Member` langsung di Discord.

**Guard & `force=True` (D39):** hasil disimpan di cache
`VERIFIED_ACCESS_SETTLED[guild.id]`. `finish_verification()` sekarang memanggil
`apply_verified_channel_access(guild, member_role, force=True)`, jadi guard sengaja
**dilewati setiap verifikasi**. Ini memastikan channel yang dibuat **setelah**
verifikasi pertama tetap mendapat overwrite `● Member` (`view_channel=True`,
`connect=True`, kecuali `⬡ MANAGEMENT`) — sesuai permintaan pemilik agar setelah
verifikasi semua channel tampak, bukan hanya channel dari pre-question. Biaya
`force=True` adalah `set_permissions()` diulang tiap verifikasi. Sejak **D49**,
panggilan ini dijalankan di **background** (`spawn_background`) supaya balasan
akhir verifikasi tidak menunggu semua channel diproses — member langsung melihat
"Verifikasi selesai", sementara akses channel menyusul beberapa detik kemudian.
Bila channel tetap tersembunyi, cek izin `Manage Channels` bot dan posisi role
`● Member` (harus di bawah role bot).

**Syarat:** bot perlu izin `Manage Channels` di server dan di tiap channel yang diubah.
Channel yang gagal dicatat di log dan dikembalikan sebagai string hasil fungsi
(dipakai `apply_verified_access_background` untuk log); channel lain tetap diproses.

**Catatan:** role admin/moderator tidak tersentuh — mereka memakai role sendiri,
bukan `● Member`, jadi akses MANAGEMENT mereka tetap mengikuti pengaturan existing.

## Fitur lanjutan (diterima pemilik 2026-11-21)

> Ditetapkan sebagai **canon scope** dan sudah diimplementasikan di `main.py`
> pada 2026-11-21. Status di tabel bawah adalah kondisi kode, bukan hasil live test.
> Nomor lanjut dari F11.

| # | Grup | Fitur | Prioritas | Status |
| --- | --- | --- | --- | --- |
| F12 | Member Management | Member join & leave tracking | P1 | ✅ Implemented |
| F13 | Member Management | Deteksi anggota bergabung kembali (rejoin) | P1 | ✅ Implemented |
| F14 | Moderation | Warning | P1 | ✅ Implemented |
| F15 | Moderation | Timeout | P1 | ✅ Implemented |
| F16 | Moderation | Kick & Ban | P1 | ✅ Implemented |
| F17 | Moderation | Unban | P2 | ✅ Implemented |
| F18 | Moderation | Purge (hapus massal pesan) | P2 | ✅ Implemented |
| F19 | Moderation | Riwayat tindakan moderasi | P1 | ✅ Implemented |
| F20 | Auto Moderation | Anti-Spam | P2 | ✅ Implemented |
| F21 | Auto Moderation | Anti-Flood | P2 | ✅ Implemented |
| F22 | Auto Moderation | Duplicate Message Detection | P2 | ✅ Implemented |
| F23 | Auto Moderation | Mention Protection | P2 | ✅ Implemented |
| F24 | Logging | Member join & leave log | P1 | ✅ Implemented |
| F25 | Logging | Message delete & edit log | P2 | ✅ Implemented |
| F26 | Logging | Moderation log | P1 | ✅ Implemented |
| F27 | Logging | Role changes log | P2 | ✅ Implemented |

**Urutan implementasi yang diusulkan:** F12 → F13 → F24 → F14–F16 → F19 → F26 →
F17–F18 → F20–F23 → F25 → F27. Alasan: tracking + logging dulu supaya aksi moderasi
langsung punya jejak, baru auto moderation yang paling sensitif.

---

### Member Management — F12, F13

**F12 — Member join & leave tracking**

- Pemicu: `on_member_join` dan `on_member_remove`.
- Simpan ke tabel baru `member_events` (`CREATE TABLE IF NOT EXISTS`, DB lama aman):
  `guild_id`, `user_id`, `username`, `event` (`join`/`leave`), `timestamp`,
  `created_at`.
- Tidak mengganti perilaku F1/F2: welcome tetap jalan, tracking hanya mencatat.
- Bot yang join/leave tidak dicatat.
- Query ringkas: total join, total leave, dan anggota saat ini ≈ join − leave.

**F13 — Deteksi anggota bergabung kembali**

- Saat `on_member_join`, cek apakah `user_id` pernah punya event `leave` sebelumnya.
- Kalau iya → tandai `is_rejoin = True` pada event join baru, dan kirim notifikasi
  ke channel log (F24) bertema "kembali bergabung" — bukan kartu welcome ganda.
- Untuk rejoin tetap berlaku alur F1/F2 seperti anggota baru (tanpa pengecualian),
  kecuali pemilik memutuskan lain.
- Butuh F12 aktif sebagai sumber data.

---

### Moderation — F14–F19

**Kesamaan untuk semua command moderasi:**

- Slash command, dibatasi role/izin moderator (role pasti belum ditentukan → lihat
  bagian **Keputusan yang dibutuhkan**).
- Setiap aksi **wajib** ditulis ke tabel `moderation_actions` dan ke channel log (F26):
  `guild_id`, `actor_id`, `target_id`, `action`, `reason`, `duration` (bila ada),
  `timestamp`, `case_id`.
- Alasan wajib diisi lewat opsi `reason` (default `"Tidak diberikan"`).
- Bot tidak bisa bertindak pada owner, dirinya sendiri, atau role di atasnya —
  cek posisi role dulu, gagal → balasan ephemeral yang jelas.
- Target dapat DM notifikasi bila memungkinkan; gagal DM tidak memblokir aksi.

| # | Command | Perilaku |
| --- | --- | --- |
| F14 | `/warn @user [reason]` | Simpan warning ke `moderation_actions`, DM ke target, **tidak** mengubah role/channel. Batas warning belum ditentukan. |
| F15 | `/timeout @user <durasi> [reason]` | `member.timeout(duration, reason=...)`. Durasi maks 28 hari (batas Discord). `/untimeout` sebagai kebalikannya. |
| F16 | `/kick @user [reason]` dan `/ban @user [reason] [delete_days]` | `member.kick()` / `member.ban()`. `delete_days` 0–7. |
| F17 | `/unban <user_id> [reason]` | `guild.unban(discord.Object(id=user_id), reason=...)`. User tidak harus masih di server. |
| F18 | `/purge <jumlah>` | `channel.purge(limit=n)`, maksimal 100 per eksekusi (batas Discord), konfirmasi dulu bila jumlah besar — ambang belum ditentukan. |
| F19 | `/history @user` atau `/cases` | Baca `moderation_actions`, tampilkan ringkasan per target + detail `case_id`. |

---

### Auto Moderation — F20–F23

> **Semua fitur di grup ini membaca isi pesan**, sehingga tidak bisa jalan tanpa
> **Message Content Intent** yang diaktifkan di Discord Developer Portal.
> Catatan: kalau tidak diaktifkan, F20–F23 dan F25 tidak diimplementasikan.
> Pengecualian: owner, bot, dan role staff/moderator (daftar sama seperti F10).

- **F20 Anti-Spam:** batasi jumlah pesan per user dalam jendela waktu tertentu
  (mis. 5 pesan / 5 detik). Threshold belum dikonfirmasi.
- **F21 Anti-Flood:** mirip F20 tapi fokus pesan berturut-turut tanpa jeda /
  karakter berulang; bisa digabung implementasinya dengan F20 tetapi tetap
  dicatat sebagai aksi berbeda.
- **F22 Duplicate Message Detection:** user mengirim teks yang sama persis
  (atau sangat mirip) beberapa kali berturut-turut dalam jendela waktu.
- **F23 Mention Protection:** batasi jumlah mention (`@user`/`@role`/`@everyone`)
  dalam satu pesan; di atas ambang → pesan dihapus + peringatan.

Tindakan default (sudah dikonfirmasi): hapus pesan → timeout 60 detik → DM
peringatan → catat ke `moderation_actions` + log.

State anti-spam/flood/duplicate disimpan **di memory** (dict per `user_id`),
bukan di DB, supaya ringan dan hilang saat restart.

---

### Logging — F24–F27

- Semua log dikirim ke channel hasil `/setlogchannel` (dinamis per server).
- **Format aktif sejak D47 — rolling:** satu pesan `text` yang terus di-edit, berisi
  maksimal 30 entri terakhir. Tiap entri: `HH:MM KEYWORD · detail` — tanpa
  embed/kartu, footer, atau catatan "Audit Log". Jam ditulis per baris karena
  Discord hanya memberi satu timestamp untuk pesan bergulir ini.
- **Alternatif D46:** set `LOG_STYLE = "lines"` untuk kembali ke satu pesan teks per
  event (`KEYWORD · detail`, tanpa jam — Discord menampilkan jam per pesan). Isi
  esensialnya identik; yang beda hanya wadahnya.
- Keyword uppercase di depan (`JOIN`, `VERIFY`, `MOD`, …) supaya mudah dicari di
  search Discord, baik di dalam pesan bergulir maupun sebagai pesan tersendiri.
- Role onboarding (`Newcomer`, umur, gender, `Member`) **tidak** dibuatkan empat entri;
  semuanya ringkas jadi satu baris `VERIFY`. `on_member_update` hanya mencatat
  perubahan role di luar onboarding.
- Channel log gagal dikirim → `log.error`, jangan menghentikan fitur utama.

| # | Keyword | Event yang dicatat | Isi log (esensial saja) |
| --- | --- | --- | --- |
| F24 | `JOIN` / `LEAVE` | `on_member_join`, `on_member_remove` | User + ID, flag `rejoin`, total anggota |
| F25 | `DEL` / `EDIT` | `on_message_delete`, `on_message_edit` | Penulis + ID, channel, isi lama→baru (terpotong) |
| F26 | `MOD` / `AUTO` / `PURGE` / `RESET` | Aksi moderasi manual & auto | `case_id`, aksi, target, aktor, alasan, durasi/jumlah |
| F27 | `ROLE` | `on_member_update` (role anggota) | User + ID, role ditambah/dicabut (di luar onboarding) |
| F30 | `VERIFY` | Perkenalan selesai | User + ID + semua role onboarding dalam satu baris |

---

### F28 — Reset data percobaan `/destroydata`

**Tujuan:** membersihkan data hasil percobaan (warning, timeout, kick/ban, purge,
auto moderation, join/leave, **dan challange F31**) supaya nomor case dan nomor
challange kembali dari awal.

**Nama command:** `/destroydata` — Discord/discord.py menolak huruf kapital pada
nama slash command (`validate_name()` mewajibkan lowercase), jadi tidak bisa
`/destroyData`.

**Siapa boleh:** pemegang izin `Administrator` **atau** role `✦ Founder`.
Tidak ada tombol konfirmasi — langsung hapus sesuai permintaan pemilik. Balasan
ephemeral, dan ringkasan dikirim ke channel log bila sudah di-set.

**Yang dihapus (hanya isi tabel, bukan file DB):**

| Tabel | Aksi | Alasan |
| --- | --- | --- |
| `moderation_actions` | `DELETE FROM` + reset `sqlite_sequence` | Semua case warn/timeout/kick/ban/purge/auto mod hilang, `case_id` mulai #1 lagi |
| `member_events` | `DELETE FROM` + reset `sqlite_sequence` | Jejak join/leave hilang, `event_id` mulai #1 lagi |
| `challenges` | `DELETE FROM` | Arsip challange + pemenang hilang, nomor challange mulai dari 1 lagi (tanpa `AUTOINCREMENT`) |

**Yang TIDAK diubah:**

- `data/cafe2an.db` **tidak dihapus, ditimpa, atau dibuat ulang** (invariabel project).
- `bot_messages` — konfigurasi `about`, `autokick_channel:<guild_id>`, dan
  `log_channel:<guild_id>` tetap ada, jadi tidak perlu pasang ulang warning/log.
- Tidak ada lagi tabel `member_interests` di skema baru (D45), jadi tidak ada
  data minat yang ikut direset.
- Role, channel, dan pesan di Discord tidak tersentuh.

**Juga dikosongkan:** state auto moderation di memory (`SPAM_HITS`,
`DUPLICATE_HITS`) supaya flag percobaan tidak terbawa setelah reset.

**Kegagalan:** kalau `sqlite3.Error`, command membalas bahwa reset gagal dan error
dicatat di log — tidak ada penghapusan sebagian yang dilaporkan sebagai sukses.

---

### F29 — Lihat foto profil `/profile`

**Tujuan:** memperbesar dan melihat foto profil anggota yang dipilih, langsung di channel.

**Pemicu:** `/profile [member]`. Parameter opsional — kalau kosong, yang ditampilkan
adalah pemanggil command. Bisa dipakai semua anggota, tidak perlu izin khusus.

**Visibilitas:** **publik di channel** (bukan ephemeral), supaya orang lain juga bisa
melihat kartu avatarnya.

**Sumber gambar (`display_avatar` vs `avatar`):**

- Kalau anggota punya **avatar khusus server** (`guild_avatar`) DAN berbeda dengan
  avatar globalnya → tampilkan **dua gambar besar** dalam satu `MediaGallery`:
  "Avatar server" dan "Avatar global".
- Kalau hanya salah satu / keduanya sama → tampilkan satu gambar besar
  (`display_avatar`, sudah termasuk fallback avatar default).
- URL memakai `.replace(size=4096)` supaya hasilnya benar-benar diperbesar.
- Tidak mengunduh/menyimpan gambar — kartu memakai URL aset Discord.

**Kartu (Components V2):** `LayoutView(timeout=None)` → `Container(accent_colour=...)`
→ `Section` (nama + ID + tanggal gabung, `Thumbnail` kecil) → `Separator` →
`MediaGallery` berisi 1–2 `MediaGalleryItem` dengan deskripsi → footer lewat
`make_embed` tidak dipakai di sini; identitas kartu memakai `TextDisplay`.

**Kegagalan:** kalau aset gagal dirender, Discord yang menampilkan placeholder;
command tetap sukses. Tidak ada file baru di `assets/`.

---

### F30 — Perkenalan lewat pop-up `/perkenalan`

**Tujuan:** anggota membuat perkenalan memakai **pop-up (Discord Modal)**, lalu
hasilnya tampil sebagai kartu rapi di channel yang sudah ditentukan admin, dengan
**thread obrolan otomatis** langsung di bawah kartu itu.

**Revisi tampilan (feedback pemilik):** judul besar "Team Introduction" dihapus;
kartu dibuat lebih rapat (tanpa baris kosong antar field, separator kecil);
tombol "Minta Kenalin" dihapus; tombol hijau kini dipakai untuk **membuat
perkenalan baru** supaya orang cukup menekan tombol tanpa mencari slash command.

**Channel tujuan:**

- Admin menjalankan `/setintroduction` **di channel tujuan**. Channel tempat
  command itu dijalankan yang disimpan, bukan nama hard-coded.
- State: `bot_messages["introduction_channel:<guild_id>"]`, memakai helper
  `save_bot_message()` / `get_bot_message()` yang sudah ada (message_id = 0).
- Belum di-set → `/perkenalan` dan tombol "Buat perkenalan" **ditolak** dengan
  pesan ephemeral yang jelas: minta admin menjalankan `/setintroduction` dulu.
  Tidak ada fallback ke nama channel.
- Pengecekan channel dilakukan dua kali: saat membuka modal dan saat submit,
  supaya perubahan channel oleh admin tidak membuat kartu terkirim ke tempat lama.

**Pemicu:**

1. `/perkenalan` — bisa dipakai semua anggota, kapan saja.
2. Tombol **"Buat perkenalan"** di langkah 3 wizard verifikasi (`FinishView`).
3. Tombol hijau **"Buat perkenalan"** di bawah kartu perkenalan mana pun —
   siapa pun boleh menekan untuk ikut membuat perkenalan, tanpa slash command.

Semua jalur memanggil `open_introduction()`: `IntroductionModal` langsung terbuka
dalam satu klik (hanya pemanggil yang melihat/mengisinya). Gender **tidak lagi**
memakai view terpisah — dropdown wajib itu kini menjadi bagian dari modal lewat
`discord.ui.Label(text="Gender", component=discord.ui.Select(...))` (komponen
Label tipe 18, didukung discord.py ≥ 2.6). Error `50035` lama hanya terjadi untuk
Select **bare/ActionRow** di modal, bukan Select di dalam Label. Perkenalan via
`/perkenalan` atau tombol hijau juga **menghitung sebagai syarat verifikasi**,
jadi anggota tidak harus mengulang lewat wizard.

**Verifikasi otomatis:** setelah kartu berhasil dikirim, bot menyimpan
`bot_messages["introduction_done:<user_id>"]` lewat `mark_introduction_done()`,
lalu `finish_verification()` langsung memberi `● Member`, menghapus `○ Newcomer`,
dan membuka akses channel (F11). Tidak ada tombol konfirmasi lagi. Balasan
menyebut: link kartu, thread, role umur, status verifikasi, dan nama role Member.
Kalau modal dibuka dari tombol **Buat perkenalan** di wizard langkah 3, pesan
wizard itu **di-edit** menjadi balasan akhir lewat `edit_original_response()`
(embed dan tombolnya dihapus), jadi tidak ada pesan ephemeral baru. Jalur
`/perkenalan` dan tombol hijau kartu tetap memakai followup ephemeral karena
tidak ada pesan wizard yang bisa di-edit. Kegagalan mencatat penanda atau memberi
role dicatat di log dan diberitahukan di balasan, supaya anggota tahu harus
menghubungi pengurus.

**Dropdown gender di dalam modal (wajib):**

| Opsi | Value | Tampil di kartu |
| --- | --- | --- |
| Lelaki | `lelaki` | `Lelaki` |
| Perempuan | `perempuan` | `Perempuan` |

Placeholder: `Pilih gender (wajib)`, `min_values = 1`, `max_values = 1`,
`required = True`. Kalau payload kosong sampai ke `on_submit()`, bot menolak
dengan "Gender wajib dipilih, ya." sebelum kartu dikirim.

**Field modal (5 Label — batas maksimal komponen modal Discord):**

| Urutan | Field | Wajib | Isi awal / contoh |
| --- | --- | --- | --- |
| 1 | Gender (Select) | Ya | Dropdown Lelaki / Perempuan |
| 2 | Nama | Ya | Diisi otomatis dengan `display_name` anggota, bisa diubah |
| 3 | Usia | Ya | **Angka saja**, 1–100; contoh `22`; `max_length = 3` |
| 4 | Domisili | Tidak | Contoh `Jakarta`; kosong tampil `-` |
| 5 | Hobi/minat | Tidak | Contoh `Main game, ngobrol` |

Kelima field dibungkus `discord.ui.Label`; TextInput memakai `label=None` supaya
judul tidak dobel. Gender sengaja paling atas, mengikuti posisinya di kartu.
Tidak ada field "Harapan masuk server".

**Validasi usia:** sebelum kartu dikirim, nilai harus `isdigit()` dan berada di
rentang 1–100. Huruf, desimal, atau angka di luar rentang ditolak dengan balasan
ephemeral: "Usia harus angka antara 1 sampai 100."

**Role umur otomatis:** setelah perkenalan terkirim, usia dipetakan ke role dan
langsung diberikan ke anggota. Pencarian role memakai **angka di nama role**,
jadi aman terhadap prefiks `◆` dan tanda hubung en-dash.

| Usia | Role (dari gambar) |
| --- | --- |
| 1–17 | `< 18` |
| 18–20 | `18-20` |
| 21–24 | `21-24` |
| 25–30 | `25-29` |
| 31–100 | `>30` (artinya "lebih dari 30", mulai usia 31) |

Usia tepat **30** masih memakai `25-29` supaya tidak jatuh ke role kosong. Bila
diinginkan 30 ikut `>30`, ubah batas atas aturan `25-29` dari `30` jadi `29`.

Role umur lama dilepas bila anggota membuat perkenalan ulang dengan usia beda.
Role tidak diberikan kalau tidak ditemukan atau bot tidak punya `Manage Roles` /
posisi role di bawah bot; kegagalan dicatat, kartu tetap dianggap berhasil.

**Role gender:** pilihan dropdown **Lelaki** → role **`♂ Male`**, **Perempuan** →
role **`♀ Female`** (nama persis sesuai copyan pemilik; `Male` / `Female` polos
dan alias `Lelaki` / `Perempuan` juga dikenali lewat `normalize_role_name()`).
Pencocokan memakai kesamaan penuh hasil normalisasi — bukan substring — supaya
`female` tidak salah terbaca sebagai `male`. `sync_gender_role()` dipanggil
langsung setelah `sync_age_role()` saat
submit, jadi role gender sudah melekat sebelum balasan akhir dikirim. Role
gender lawan dilepas bila anggota membuat perkenalan ulang dengan gender beda.
Balasan menyebut `Role gender **<nama>** sudah diberikan.` Bila role tidak
ditemukan / izin kurang, kegagalan dicatat dan balasan memakai catatan
"Role gender belum bisa diberikan (cek izin bot).".

**Kartu hasil (publik):** `LayoutView(timeout=None)` → `TextDisplay` root →
`Container` → `Section` (`**Nama:**`, `**Gender:**` + spasi lebar, lalu Usia,
Domisili, Hobi/minat; `Thumbnail` avatar) → separator kecil → **satu `ActionRow`
berisi tiga tombol yang menyamping**. Mention anggota sengaja diletakkan di
**`TextDisplay` root sebelum `Container`** (di atas kartu, jadi tetap terlihat
"di luar embed") dengan format `<mention> Salam kenal ya semoga nyaman!!`. Field
`content` tidak dipakai karena pesan Components V2 melarangnya;
`allowed_mentions` mengizinkan user mention supaya tag-nya benar-benar berfungsi:

| Tombol (satu baris) | Fungsi |
| --- | --- |
| **Wave** (primary) | Kirim sapaan **publik ke thread** perkenalan: `👋 <pengklik> menyapamu <@pembuat> ayo kenalan!!`. Klik oleh pembuat sendiri **ditolak** dengan pesan ephemeral `Maaf yah, gabisa wave ke diri sendiri ;)) Wave ke admin dong` (anti-spam self-wave) |
| **Cari se-Domisili** (secondary) | **Gacha privat** salah satu kartu perkenalan anggota lain yang domisilinya sama (lihat bawah) |
| **Buat perkenalan** (success/hijau) | Buka `IntroductionModal` (dropdown gender sudah ada di dalamnya) untuk membuat perkenalan baru |

Semua emoji tombol dihapus sesuai permintaan pemilik (label saja). Tidak ada
"Team Introduction", "Minta Kenalin", dan "Kenalan sama <nama>" lagi. Field
ditulis rapat satu per baris tanpa baris kosong; separator memakai
`visible=False, spacing=small`; footer tetap kecil di bawah.

**Auto thread:** segera setelah kartu terkirim, bot memanggil
`posted.create_thread(name="Kenalan sama <nama>", auto_archive_duration=10080)`
(arsip otomatis 7 hari). Thread melekat pada pesan kartu, jadi obrolan tidak
membanjiri channel. Referensi thread disimpan di tombol Wave lewat
`IntroductionLayout.set_thread()` — dengan demikian klik Wave menulis ke thread
yang benar. Kalau thread gagal dibuat (kurang izin `create_public_thread`), error
dicatat di log, kartu tetap dianggap berhasil, dan tombol Wave memberi pesan
ephemeral bahwa thread tidak aktif.

**Cari se-Domisili (gacha privat):** setiap perkenalan yang berhasil dikirim
disimpan di tabel `introductions` (PRIMARY KEY `(user_id, guild_id)`) lewat
`save_introduction()` — jadi perkenalan ulang menimpa data lama. Kunci pencarian
**selalu domisili perkenalan terakhir si pencari** (`get_introduction_domisili()`),
bukan domisili yang tercetak di kartu yang tombolnya diklik. Jadi boleh saja
tombolnya berasal dari kartu hasil gacha atau kartu lama akun lain — yang dicari
tetap domisili si pencari, dan pemilik kartu itu dibuang dari kandidat supaya
"akunya sama" tidak muncul lagi. `region_candidates()` lalu memanggil
`find_same_region()`: semua perkenalan di guild yang sama dengan domisili sama
(di-`casefold`, bukan peduli huruf besar/kecil), **tanpa si pencari**. Salah satu
dipilih `random.choice()` lewat
`pick_region_candidate()`; penekanan berikutnya menghindari kartu yang baru saja
tampil bila ada lebih dari satu kandidat (rolling, satu kartu per tekan). Hasilnya
adalah **`IntroductionLayout` yang sama persis** (root mention, `**Nama:**`,
`**Gender:**`, Usia, Domisili, Hobi, 3 tombol menyamping) dikirim sebagai
**ephemeral** — hanya si pencari yang melihat. Tidak ada `create_thread()` untuk
kartu hasil ini; kalau Wave ditekan di kartu tersebut, bot mengambil thread asli
pemilik perkenalan lewat `PartialMessage.fetch_thread()` (dari `channel_id` +
`message_id` yang tersimpan), bukan membuat thread baru. Bila tidak ada kandidat,
muncul ephemeral `Belum ada warga lain dari <domisili pencari> yang memperkenalkan diri.`

**Kegagalan:** channel hilang/terhapus atau admin memindahkan channel saat modal
sedang dibuka → submit ditolak ephemeral, kartu tidak dikirim. `sqlite3.Error`
dicatat di log dan diberi pesan yang bisa ditindaklanjuti.

**Perubahan teks tombol existing (lebih mudah dipahami):**

| Sebelum | Sesudah |
| --- | --- |
| `Lanjut` (langkah 1) | `Lanjut ke perkenalan` (D45) |
| `Lanjut` (langkah 2) | *(dihapus — langkah minat dicopot di D45)* |
| `Lewati` | *(dihapus — langkah minat dicopot di D45)* |
| `Selesaikan verifikasi` | *(dihapus — verifikasi otomatis setelah perkenalan)* |

**Teks kartu welcome:** kata "Member" pada ajakan verifikasi diganti tag role
`● Member` (mention role bila role ditemukan, teks `● Member` sebagai fallback).

---

### F31 — Challenge admin & penentuan pemenang

Disetujui pemilik 2026-11-23. Dua slash command baru (total **17 → 19**),
keduanya **admin only** dengan `@app_commands.default_permissions(administrator=True)`
dan `@app_commands.checks.has_permissions(administrator=True)`:

| Command | Fungsi |
| --- | --- |
| `/challange` | Buat challenge lewat pop-up; lampiran opsional **di dalam pop-up** |
| `/challange-menang` | Pilih satu atau beberapa pemenang lalu umumkan |

Ejaan **`challange`** dipakai persis sesuai permintaan pemilik (bukan `challenge`).

**Lampiran di dalam pop-up (revisi 2026-11-23):** keputusan awal D41 memakai
option slash command karena modal dianggap tidak punya attachment. Ternyata
**discord.py 2.7 menyediakan `discord.ui.FileUpload`** (komponen tipe 19) dan
Discord mewajibkannya dibungkus `Label`. Jadi option slash `lampiran` **dihapus**;
kolom *Lampiran (opsional)* kini ada langsung di dalam pop-up bersama dua field
teks. Detail ada di D42.

**Banner opsional (revisi 2026-11-24):** kartu challange kini mengikuti pola
kartu *Mengenal CAFE2_AN* — banner duduk paling atas lewat `MediaGallery`.
Cukup taruh file di **`assets/challange.png`**; kalau file itu tidak ada, kartu
tetap dikirim tanpa gambar (tidak error, tidak perlu mengisi apa pun di modal).
Ini berbeda dengan lampiran modal: banner bersifat statis dan opsional, sedangkan
lampiran bersifat dinamis per challenge. Detail ada di D43.

**Database:** tabel baru `challenges`, dibuat dengan `CREATE TABLE IF NOT EXISTS`
di dalam `init_db()`:

```text
guild_id, number, code, challenge_text, reward_text,
channel_id, message_id, created_by, attachment_url, winners, timestamp
```

`number` auto-increment per guild. Kode challenge = `challange <number>`, jadi
challenge pertama adalah **`challange 1`** dan tampil sebagai **`1/50`**.
Angka **50 hanya batas tampilan**, bukan batas keras: command tidak menolak
challenge ke-51 dan seterusnya.

**`/challange`:**

- Modal berisi **tiga `Label`**: dua `TextInput` wajib — **`challangenya`**
  (style paragraph, bebas markdown/format apa pun, boleh berisi `<@id>` /
  `<#id>` termasuk voice channel) dan **`hadiahnya`** — plus **`FileUpload`**
  opsional `Lampiran (opsional)` (0–10 berkas, gambar atau file lain).
- Isi teks dikirim **apa adanya** ke `TextDisplay`. Mention dirender lewat
  `AllowedMentions(users=True, roles=True, everyone=False)`; `@everyone` mati.
  Channel/voice mention memakai ID asli hasil paste dari Discord.
- Sebelum modal diproses, `build_challenge_banner()` mengecek
  `assets/challange.png`. Kalau ada, file dikirim sebagai
  `attachment://challange.png` dan dirender `MediaGallery` di **urutan pertama**
  di dalam `Container` (sama seperti `AboutLayout`). Kalau tidak ada, cukup
  dicatat di log dan kartu tetap tampil.
- Berkas hasil upload di-`to_file()` lalu dikirim bareng kartu lewat `files=`.
  Gambar tampil di `MediaGallery` memakai `attachment://<nama>`; file non-gambar
  memakai komponen `File`. Berkas yang gagal diunduh dibuang supaya referensi
  tidak mengarah ke file kosong. Banner dan lampiran bisa hadir bersamaan.
- Kartu memakai `LayoutView` + `Container` dan **sengaja dibuat ~180° berbeda**
  dari referensi (embed `"Daily Challenge #22/100 … - Ayhoo!"`): header
  `## ✦ TANTANGAN CAFE2_AN · 01/50` (H2, lebih kecil), **tanpa baris kode**.
  **Tanpa garis pemisah setelah judul** — jaraknya cukup `\n\n` di ujung teks
  judul. Label **__🧩 TANTANGAN__** dan **__💎 HADIAH__** memakai bold + garis
  bawah + huruf kapital supaya terasa lebih gede **tanpa margin ekstra heading**
  (`#`/`##`/`###` bikin jarak membengkak; `-#` bikin label nyaris tak terlihat).
  Emoji sengaja berbeda dari referensi Ayhoo. Kartu dipandang sebagai **dua grup**:
  A = `Tantangan` + isi + garis pembatas, B = `Hadiah` + isi + garis pembatas.
  Isi tiap grup langsung mengikuti labelnya (tanpa `\n\n` di dalam grup).
  Garis grup A memakai `Separator(small)`, lalu ada `Separator(visible=False,
  spacing=small)` sebagai **jarak antar A dan B** supaya keduanya tidak
  berdekatan; garis grup B adalah separator sebelum footer. Jarak dalam grup
  sengaja tidak diubah (`Separator(large)` dulu terbukti terlalu jauh).
  Lampiran opsional, footer
  `-# FOOTER_TEXT`. Kode
  `challange <n>` tetap tersimpan di DB dan dipakai pengumuman pemenang.
- Kartu dikirim ke channel tempat command dijalankan.

**`/challange-menang`:**

- Dropdown daftar challenge (terbaru lebih dulu) →
  `UserSelect(min_values=1, max_values=25)` → tombol konfirmasi. Bisa lebih
  dari satu pemenang.
- View dibatasi hanya untuk admin yang menjalankan command; interaksi memakai
  ephemeral.
- Respons **publik di channel asal challenge**:
  `@u1, @u2 memenangkan challange **<isi challangenya>** (challange 1)`.
- ID pemenang dicatat ke kolom `winners` sebagai arsip.

---

### F33 — Kartu Aturan CAFE2_AN

**Tujuan:** mengisi channel `#📜・aturan` lewat bot dengan bentuk yang sama
persis seperti kartu *Mengenal CAFE2_AN* (`/postabout`).

**Cara kerja:**

- `/postrule` (admin) memakai **channel tempat command dijalankan**, bukan
  hard-coded channel nama; bot tidak perlu tahu channel bernama "aturan".
- `RuleLayout` = `Container` dengan `MediaGallery("attachment://rule_cafe2an.png")`
  opsional di urutan pertama, judul `# 📜 ATURAN CAFE2_AN`, teks aturan sebagai
  deskripsi, separator, lalu `footer`. Components V2 — **tanpa `content` / `embed`**.
- `build_rule_message()` memakai `RULE_IMAGE_PATH` (`assets/rule_cafe2an.png`).
  Sama seperti `about.png` / `challange.png`: kalau file belum ada, kartu tetap
  dikirim tanpa banner dan ada warning di log.
- `publish_rule()` menyimpan `bot_messages["rules"]`, menyedit pesan lama bila
  channel sama (bukan menumpuk), menghapus pesan lama berformat embed, lalu
  mem-pin kartu. Izin yang dicek sama dengan `/postabout`.
- Isi aturan berada di konstanta `RULES_TEXT`, **disalin persis dari 5 baris
  aturan pada pre-join question** (screenshot pemilik, 2026-11-24). Teks UI
  Discord seperti "Server Rules", "Members must agree…", dan "+ Add a rule"
  **tidak** ikut dipakai. Baris ke-4 (`Hormati privasi`) sengaja tanpa titik
  sesuai teks aslinya. Jangan mengarang atau merapikan isi aturan.

---

### F34 - `/link shorten`

**Tujuan:** memindahkan persis perilaku *Link Shortener* dari `bot_komunitas.py`
ke CAFE2_AN tanpa mengubah pesan, urutan layanan, atau aturan alias.

**Cara kerja:**

- Command `/link shorten` terbuka untuk anggota (tanpa izin admin khusus)
  dan langsung membuka modal **Shorten Link**:
  - `Long URL` wajib, placeholder `https://…`, maksimal 800 karakter.
  - `Custom name (optional)` opsional, placeholder
    `e.g. study_group (letters, numbers, _ ; 5-30)`, maksimal 30 karakter.
- Validasi memakai `urlparse`: skema harus `http`/`https` dan ada hostname.
  Kalau tidak, balasan **ephemeral** persis:
  `The URL must start with http:// or https://`.
- Alias di-`strip`; kalau kosong jadi `None`. Kalau tidak cocok
  `^[A-Za-z0-9_]{5,30}$`, balasan **ephemeral** persis:
  `Custom name must be 5-30 characters: only letters, numbers, and \`_\` (no spaces).`
- Setelah valid, interaksi di-`defer` (publik), lalu layanan dicoba dalam
  urutan ini dengan `aiohttp` + `ClientTimeout(total=15)` dan header
  `User-Agent` browser yang sama persis dengan bot lama:
  1. Alias: `https://da.gd/s` (`url`, `shorturl`), lalu
     `https://is.gd/create.php` (`format=simple`, `url`, `shorturl`).
  2. Tanpa alias / alias gagal: `https://da.gd/s` (`url`), lalu
     `https://tinyurl.com/api-create.php` (`url`), lalu
     `https://is.gd/create.php` (`format=simple`, `url`).
- Hasil dari layanan hanya diterima kalau `_link_valid()` melihat teks
  dimulai `http`, tanpa `<`, spasi, atau newline, dan panjangnya < 300.
  Exception jaringan jadi `None`, bukan error command.
- Kalau alias tidak bisa dipakai tapi link biasa berhasil, teks ditambah
  catatan persis:
  `The custom name \`<alias>\` could not be used (it may already be taken), so here is a normal short link instead.`
- Balasan sukses **publik**: `**Short link:** <url>` + catatan (bila ada)
  dengan satu tombol primer **Shorten Another**. Kalau semua layanan gagal,
  balasan **publik**:
  `All link shortener services are unreachable right now. Please try again in a few minutes.`
  dengan satu tombol primer **Try Again**. Kedua tombol membuka ulang modal.

---

### F35 - `/dev qr`

**Tujuan:** memindahkan pembuat QR dari grup dev bot komunitas.

**Cara kerja:**

- `/dev qr` berada di grup `dev` dengan izin `Manage Server`
  (`default_permissions` + `guild_only`), sama seperti `grup("dev", …, admin=True)`
  di bot lama. Deskripsi grup tetap
  `JSON, regex, base64, hash, QR (Manage Server only)`.
- Modal **Make QR** berisi satu field wajib `Text or link`, maksimal 500
  karakter.
- Balasan **publik** berupa embed persis bot lama: judul `QR Code`, warna
  `0x5865F2`, tanpa deskripsi/footer, dengan gambar
  `https://api.qrserver.com/v1/create-qr-code/?size=300x300&data=` + `quote(teks)`.
- Sesuai keputusan pemilik (D50), bar 5 tombol `BAR_DV` tidak ikut dipindah.
  Yang dipakai adalah satu tombol sekunder **Make QR** yang membuka ulang
  modal; empat tool dev lain sengaja tidak ditambahkan ke CAFE2_AN.

---

## Keputusan desain (diputuskan pemilik 2026-11-21)

| # | Topik | Keputusan |
| --- | --- | --- |
| 1 | Message Content Intent | **Diaktifkan** di kode (`intents.message_content = True`). Pemilik tetap wajib mengaktifkan toggle di Discord Developer Portal → Bot → Privileged Gateway Intents. |
| 2 | Role moderator | **Berbasis izin Discord**, bukan hard-code role. Butuh `Moderate Members` untuk warn/timeout, `Kick Members` untuk kick, `Ban Members` untuk ban/unban, `Manage Messages` untuk purge. |
| 3 | Channel log | **Dinamis lewat slash command `/setlogchannel`**. Channel tempat perintah dijalankan yang dipakai sebagai log. State: `bot_messages["log_channel:<guild_id>"]`. Pola sama seperti `/postwarningchat`. |
| 4 | Tindakan auto moderation | **Hapus pesan → timeout 60 detik → DM peringatan → catat log**. |
| 5 | Threshold | Anti-spam **5 pesan / 5 detik**; anti-flood memakai jendela & ambang yang sama; duplicate **3 pesan sama berturut / 5 detik**; mention **5 mention / pesan**. |
| 6 | Batas warning | Warning **tidak kedaluwarsa otomatis**, **tidak ada eskalasi otomatis**. Tersimpan sebagai catatan di `moderation_actions`. |
| 7 | Ambang `/purge` | Konfirmasi lewat tombol bila jumlah > **10** pesan. |

Semua nilai di atas didefinisikan sebagai konstanta di dekat atas `main.py`, mudah diubah.
Skema DB baru memakai `CREATE TABLE IF NOT EXISTS` — tabel `bot_messages` tidak
dihapus/diubah strukturnya. Tabel `member_interests` sudah dikeluarkan dari skema
(D45); kalau masih ada di file DB lama, dibiarkan apa adanya (tidak di-`DROP`).

### Penyesuaian pada spesifikasi di atas

- F24–F27 mengirim ke channel hasil `/setlogchannel`, bukan channel hard-coded.
  Kalau belum di-set, log hanya ditulis ke terminal (`log.warning` sekali).
- F26 juga dipanggil oleh F20–F23 (auto moderation), bukan hanya command manual.
- F13 notifikasi rejoin dikirim ke channel log yang sama.

## Fitur yang dilarang di V1

- Bot publik / multi-guild.
- Slash command tanpa pembatasan admin untuk `/testwelcome` dan `/postabout`.
- Menulis token, GUILD_ID, atau data `.env` lain ke file/docs/kode.
- Memecah `main.py` menjadi beberapa file kode tanpa izin.

"""
CAFE2_AN Bot — V1 Foundation: Welcome System + Interactive Onboarding + About Post
Private, single-server, hybrid Discord bot.
"""

import asyncio
import io
import json
import logging
import os
import random
import re
import sqlite3
import sys
import time
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote, urlparse

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

from card_text import normalize_card_text

# ------------------------------------------------------------------
# KONFIGURASI
# ------------------------------------------------------------------
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
BOT_NAME = "CAFE2_AN"


def _env(name: str, default: str) -> str:
    """Ambil nilai dari .env; kosong/tidak ada -> default."""
    return (os.getenv(name) or default).strip() or default


def _env_list(name: str, default):
    """Daftar dipisah koma dari .env; kosong/tidak ada -> default."""
    raw = os.getenv(name)
    if raw is None:
        return default
    items = tuple(part.strip() for part in raw.split(",") if part.strip())
    return items or default


def _env_flag(name: str, default: str = "1") -> bool:
    """Flag 0/false/no/off -> mati; nilai lain -> nyala."""
    return (os.getenv(name) or default).strip().lower() not in {"0", "false", "no", "off"}

WELCOME_IMAGE_PATH = BASE_DIR / "assets" / "welcome.png"
ABOUT_IMAGE_PATH = BASE_DIR / "assets" / "about.png"
# F33 — banner opsional kartu aturan (sama polanya dengan about.png).
# Taruh file di assets/rule_cafe2an.png; kalau belum ada, kartu tetap dikirim.
RULE_IMAGE_PATH = BASE_DIR / "assets" / "rule_cafe2an.png"
RULE_DB_KEY = "rules"
# Isi ini disalin persis dari daftar aturan pre-join question server.
# Baris ke-4 sengaja tanpa titik, mengikuti teks aslinya.
RULES_TEXT = (
    "```1 . Saling menghargai sesama anggota.\n\n"
    "2. Dilarang melakukan spam, flood, dan provokasi.\n\n"
    "3. Gunakan channel sesuai fungsinya.\n\n"
    "4. Hormati privasi\n\n"
    "5. Dilarang melakukan penipuan dan menyebarkan konten berbahaya.```"
)

# F34/F35 — port dari bot_komunitas.py. Pesan dan endpoint sengaja tidak
# diterjemahkan supaya perilakunya identik dengan bot lama.
BROWSER_UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
}
LINK_HTTP_TIMEOUT = aiohttp.ClientTimeout(total=15)
ALIAS_RE = re.compile(r"^[A-Za-z0-9_]{5,30}$")
QR_EMBED_COLOR = 0xC3B3A4

DB_PATH = BASE_DIR / "data" / "cafe2an.db"

# F10 — auto-kick channel #・jangan-chat
# Pemilik project akan menambahkan file assets/warning_auto_kick.png sendiri.
WARNING_IMAGE_PATH = BASE_DIR / "assets" / "warning_auto_kick.png"
WARNING_DB_KEY = "jangan_chat_warning"  # key lama, dibaca sebagai fallback
AUTOKICK_DB_PREFIX = "autokick_channel:"
JANGAN_CHAT_CHANNEL_KEYWORD = _env("JANGAN_CHAT_CHANNEL_KEYWORD", "jangan-chat")
FOUNDER_ROLE_NAME = _env("FOUNDER_ROLE_NAME", "✦ Founder")  # F28 — /destroydata
EXEMPT_ROLE_NAMES = _env_list(
    "EXEMPT_ROLE_NAMES",
    ("✦ Founder", "◈ Administrator", "◆ Moderator", "◇ Staff", "SIMPUL", "⚙ Bots"),
)
WARNING_TITLE = "# 🚫 JANGAN CHAT DI SINI 🚫\n\n\n"
WARNING_DESCRIPTION = (
    "\n\nMengirim pesan apa pun di sini akan memicu **auto-kick** oleh bot.\n"
    "Kalau ingin ngobrol, silakan pindah ke channel yang sesuai.\n"
    "### Tujuan nya agar terhindar dari spam dan link phising"
)
KICK_REASON = "CAFE2_AN: mengirim pesan di channel auto-kick"
DELETE_REASON = "CAFE2_AN: pesan di channel auto-kick tidak diizinkan"

# F11 — akses channel setelah verifikasi
MANAGEMENT_CATEGORY_NAME = _env("MANAGEMENT_CATEGORY_NAME", "⬡ MANAGEMENT")
VERIFIED_ACCESS_SETTLED: dict[int, bool] = {}

# F30 — channel perkenalan (di-set lewat /setintroduction)
INTRODUCTION_DB_PREFIX = "introduction_channel:"
# F30 — penanda anggota sudah membuat perkenalan (syarat wajib verifikasi)
INTRODUCTION_DONE_PREFIX = "introduction_done:"
# F30 — usia maksimal dan role umur.
# ">30" = lebih dari 30, jadi mulai 31. Usia tepat 30 masih memakai 25-29
# supaya tidak ada angka yang jatuh ke role kosong. Kalau 30 harus ikut >30,
# ubah batas atas aturan 25-29 dari 30 jadi 29.
MAX_AGE = 100
AGE_ROLE_RULES = (
    (1, 17, (18,)),        # < 18
    (18, 20, (18, 20)),
    (21, 24, (21, 24)),
    (25, 30, (25, 29)),    # 25-29 (termasuk 30, lihat catatan di atas)
    (31, MAX_AGE, (30,)),  # > 30
)
AGE_ROLE_NUMBERS = tuple(rule[2] for rule in AGE_ROLE_RULES)
# F30 — role gender diberikan langsung dari dropdown di modal perkenalan.
# Nama persis di server: "♂ Male" / "♀ Female" (simbol type 2642/2640).
# Pencocokan memakai normalisasi supaya "Male"/"Female" polos juga tetap ketemu.
GENDER_ROLE_NAMES = {
    "Lelaki": _env_list("GENDER_ROLE_MALE", ("♂ Male", "Male", "Lelaki")),
    "Perempuan": _env_list("GENDER_ROLE_FEMALE", ("♀ Female", "Female", "Perempuan")),
}
# F30 — kartu terakhir yang ditampilkan "Cari se-Domisili" per pencari.
# Dipakai supaya penekanan berikutnya berganti ke perkenalan lain (rolling).
REGION_LAST_SHOWN: dict[tuple[int, int, str], int] = {}

# F31 — challenge admin. Angka ini HANYA untuk tampilan "1/50", bukan batas
# keras: challenge ke-51 dan seterusnya tetap boleh dibuat.
CHALLENGE_TOTAL = 50
CHALLENGE_CARD_IMAGE = _env_flag("CHALLENGE_CARD_IMAGE", "1")
# TUGAS 7B - mode kartu: "v2" (BARU, bawaan) | "attachment" | "embed".
# CHALLENGE_CARD_IMAGE=0 tetap memaksa tampilan legacy.
CHALLENGE_CARD_MODE = (os.getenv("CHALLENGE_CARD_MODE") or "v2").strip().lower()
if CHALLENGE_CARD_MODE not in {"v2", "attachment", "embed"}:
    CHALLENGE_CARD_MODE = "v2"
POSTERS_DIR = BASE_DIR / "data" / "posters"

# TUGAS 7B - konstanta Components V2 (label/judul disimpan di satu tempat).
CHALLENGE_V2_TEXT_LIMIT = 4000          # discord/ui/view.py:891-898
CHALLENGE_V2_COMPONENT_LIMIT = 40       # discord/ui/view.py:846-847
CHALLENGE_V2_LABEL_CHALLANGES = "CHALLANGES"
CHALLENGE_V2_LABEL_HADIAH = "HADIAH"
CHALLENGE_V2_LABEL_DEADLINE = "DEADLINE"
CHALLENGE_V2_JOIN_LABEL = "Join"
CHALLENGE_V2_LEAVE_LABEL = "Keluar"
CHALLENGE_V2_JOIN_ID = "cafe2an:challenge:join"
CHALLENGE_V2_LEAVE_ID = "cafe2an:challenge:leave"

try:
    from card_renderer import (
        CardData,
        render_card as _render_card,
        render_card_png as _render_card_png,
    )
except Exception:  # pragma: no cover - fallback jika modul/font belum siap
    CardData = None
    _render_card = None
    _render_card_png = None

try:
    from poster_pipeline import normalize_poster_bytes as _normalize_poster_bytes
except Exception:  # pragma: no cover - fallback jika Pillow/modul belum siap
    _normalize_poster_bytes = None

# F12-F27 - member management, moderasi, auto moderation, logging
LOG_DB_PREFIX = "log_channel:"
SPAM_LIMIT = 5           # 5 pesan ...
SPAM_WINDOW = 5.0        # ... dalam 5 detik (dipakai anti-spam & anti-flood)
DUPLICATE_LIMIT = 3      # 3 pesan identik berturut ...
DUPLICATE_WINDOW = 5.0   # ... dalam 5 detik
MENTION_LIMIT = 5        # maksimal 5 mention per pesan
AUTO_TIMEOUT_SECONDS = 60
PURGE_CONFIRM_THRESHOLD = 10
SPAM_HITS: dict[int, list[float]] = {}
DUPLICATE_HITS: dict[tuple[int, int], tuple[str, int, float]] = {}

TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID_RAW = os.getenv("GUILD_ID")

WELCOME_CHANNEL_NAME = _env("WELCOME_CHANNEL_NAME", "👋・selamat-datang")
WELCOME_FALLBACK_KEYWORD = _env("WELCOME_FALLBACK_KEYWORD", "selamat-datang")
ABOUT_CHANNEL_KEYWORD = _env("ABOUT_CHANNEL_KEYWORD", "tentang-simpul")
GUIDE_CHANNEL_KEYWORD = _env("GUIDE_CHANNEL_KEYWORD", "panduan-komunitas")
INTRODUCTION_CHANNEL_KEYWORD = _env("INTRODUCTION_CHANNEL_KEYWORD", "perkenalan")
GENERAL_CHANNEL_KEYWORD = _env("GENERAL_CHANNEL_KEYWORD", "general")
RULES_CHANNEL_KEYWORD = _env("RULES_CHANNEL_KEYWORD", "aturan")
NEWCOMER_ROLE_NAME = _env("NEWCOMER_ROLE_NAME", "○ Newcomer")
MEMBER_ROLE_NAME = _env("MEMBER_ROLE_NAME", "● Member")

EMBED_COLOR = 0xC3B3A4  # Warna semua embed/kartu CAFE2_AN
CHALLENGE_EMBED_COLOR = 0xECDCC8  # Aksen kartu challange (cream lebih terang, lebih menonjol)
FOOTER_TEXT = "CAFE2_AN • Connect, Share, Build, Grow"
# Log channel. "rolling" = satu pesan yang terus di-edit; "lines" = satu baris per
# event (gaya D46). Ganti LOG_STYLE untuk membandingkan kedua tampilan.
LOG_STYLE = "rolling"
LOG_LINE_LIMIT = 1900
LOG_ROLL_DB_PREFIX = "log_roll:"
LOG_ROLL_LIMIT = 30          # maksimal entri terakhir yang disimpan
LOG_ROLL_CHARS = 1900        # batas aman isi code block
LOG_ROLL_LINE_CHARS = 180    # satu entri dipangkas supaya muat beberapa baris
LOG_ROLL_LOCKS: dict[int, asyncio.Lock] = {}

# Kata kunci channel untuk navigasi pada welcome (dicocokkan ke nama channel)
NAV_CHANNELS = [
    (ABOUT_CHANNEL_KEYWORD, f"Kenali {BOT_NAME}"),
    (GUIDE_CHANNEL_KEYWORD, "Panduan bergabung"),
    (INTRODUCTION_CHANNEL_KEYWORD, "Ceritakan dirimu"),
    (GENERAL_CHANNEL_KEYWORD, "Mulai ngobrol"),
]

# ------------------------------------------------------------------
# LOGGING
# ------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger("cafe2an")

# ------------------------------------------------------------------
# VALIDASI KONFIGURASI & VERSI
# ------------------------------------------------------------------
if not hasattr(discord.ui, "LayoutView"):
    log.critical(
        "Versi discord.py terlalu lama (butuh 2.6+). "
        "Jalankan: py -m pip install -U discord.py"
    )
    sys.exit(1)

if not TOKEN:
    log.critical("DISCORD_TOKEN belum diisi di file .env")
    sys.exit(1)

if not GUILD_ID_RAW or not GUILD_ID_RAW.strip().isdigit():
    log.critical("GUILD_ID belum diisi atau bukan angka di file .env")
    sys.exit(1)

GUILD_ID = int(GUILD_ID_RAW.strip())
GUILD_OBJECT = discord.Object(id=GUILD_ID)

BOT_VERSION = "v1.4.5"
# Default ID pemilik project; bisa ditimpa lewat RESTART_NOTIFY_USER_ID di .env.
RESTART_NOTIFY_USER_ID_RAW = os.getenv(
    "RESTART_NOTIFY_USER_ID", "1375751076829204530"
).strip()
RESTART_NOTIFY_USER_ID = int(RESTART_NOTIFY_USER_ID_RAW) if RESTART_NOTIFY_USER_ID_RAW.isdigit() else None


# ------------------------------------------------------------------
# DATABASE (SQLite)
# ------------------------------------------------------------------
def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB_PATH)) as conn:
        # F30 — data perkenalan untuk pencarian "Cari se-Domisili"
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS introductions (
                user_id    INTEGER NOT NULL,
                guild_id   INTEGER NOT NULL,
                nama       TEXT NOT NULL,
                gender     TEXT NOT NULL,
                usia       TEXT NOT NULL,
                domisili   TEXT NOT NULL,
                hobi       TEXT NOT NULL,
                avatar_url TEXT NOT NULL DEFAULT '',
                channel_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (user_id, guild_id)
            )
            """
        )
        # F31 — challenge admin & arsip pemenang
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS challenges (
                guild_id       INTEGER NOT NULL,
                number         INTEGER NOT NULL,
                code           TEXT NOT NULL,
                challenge_text TEXT NOT NULL,
                reward_text    TEXT NOT NULL,
                channel_id     INTEGER NOT NULL,
                message_id     INTEGER NOT NULL,
                created_by     INTEGER NOT NULL,
                attachment_url TEXT NOT NULL DEFAULT '',
                winners        TEXT NOT NULL DEFAULT '',
                timestamp      TEXT NOT NULL,
                deadline       TEXT NOT NULL DEFAULT '',
                PRIMARY KEY (guild_id, number)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bot_messages (
                key        TEXT PRIMARY KEY,
                channel_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        # F12/F13 — jejak join/leave anggota
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS member_events (
                event_id  INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id  INTEGER NOT NULL,
                user_id   INTEGER NOT NULL,
                username  TEXT NOT NULL,
                event     TEXT NOT NULL,
                is_rejoin INTEGER NOT NULL DEFAULT 0,
                timestamp TEXT NOT NULL
            )
            """
        )
        # F14–F19/F26 — riwayat tindakan moderasi
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS moderation_actions (
                case_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id  INTEGER NOT NULL,
                actor_id  INTEGER NOT NULL,
                target_id INTEGER NOT NULL,
                action    TEXT NOT NULL,
                reason    TEXT NOT NULL,
                duration  INTEGER,
                timestamp TEXT NOT NULL
            )
            """
        )
        # Migrasi ringan: tambah kolom deadline untuk challenge lama.
        try:
            conn.execute("ALTER TABLE challenges ADD COLUMN deadline TEXT NOT NULL DEFAULT ''")
        except sqlite3.OperationalError:
            pass
        # Migrasi ringan: path poster lokal untuk render kartu PNG.
        try:
            conn.execute("ALTER TABLE challenges ADD COLUMN poster_path TEXT NOT NULL DEFAULT ''")
        except sqlite3.OperationalError:
            pass

        # TUGAS 6B - info pengiriman native (opsional).
        try:
            conn.execute("ALTER TABLE challenges ADD COLUMN delivery_channel_id INTEGER")
        except sqlite3.OperationalError:
            pass
        try:
            conn.execute("ALTER TABLE challenges ADD COLUMN delivery_note TEXT NOT NULL DEFAULT ''")
        except sqlite3.OperationalError:
            pass

        # TUGAS 7B - jejak peserta & penanda tata letak V2 (opsional untuk data lama).
        try:
            conn.execute("ALTER TABLE challenges ADD COLUMN joiners TEXT NOT NULL DEFAULT ''")
        except sqlite3.OperationalError:
            pass
        try:
            conn.execute(
                "ALTER TABLE challenges ADD COLUMN layout_mode TEXT NOT NULL DEFAULT 'legacy'"
            )
        except sqlite3.OperationalError:
            pass
        conn.commit()


def save_introduction(guild_id: int, user_id: int, data: dict,
                      channel_id: int, message_id: int, avatar_url: str) -> None:
    """F30 — simpan/timpa data perkenalan untuk pencarian se-domisili."""
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute(
            """
            INSERT INTO introductions
                (user_id, guild_id, nama, gender, usia, domisili, hobi,
                 avatar_url, channel_id, message_id, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, guild_id) DO UPDATE SET
                nama = excluded.nama,
                gender = excluded.gender,
                usia = excluded.usia,
                domisili = excluded.domisili,
                hobi = excluded.hobi,
                avatar_url = excluded.avatar_url,
                channel_id = excluded.channel_id,
                message_id = excluded.message_id,
                updated_at = excluded.updated_at
            """,
            (
                user_id, guild_id,
                data["nama"], data["gender"], data["usia"],
                data["domisili"], data["hobi"], avatar_url,
                channel_id, message_id, datetime.now(timezone.utc).isoformat(),
            ),
        )
        conn.commit()


def find_same_region(guild_id: int, domisili: str, exclude_user_id: int) -> list[dict]:
    """F30 — cari perkenalan anggota lain dengan domisili yang sama.

    Perbandingan memakai ``casefold`` agar tidak peduli huruf besar/kecil.
    """
    norm = (domisili or "").strip().casefold()
    if not norm:
        return []
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT user_id, nama, gender, usia, domisili, hobi,
                       avatar_url, channel_id, message_id
                FROM introductions
                WHERE guild_id = ? AND user_id != ?
                """,
                (guild_id, exclude_user_id),
            ).fetchall()
        return [
            dict(row) for row in rows
            if (row["domisili"] or "").strip().casefold() == norm
        ]
    except sqlite3.Error as e:
        log.error("Gagal mencari perkenalan se-domisili: %s", e)
        return []


def get_introduction_domisili(guild_id: int, user_id: int) -> str | None:
    """F30 — domisili dari perkenalan terakhir si pencari (None bila belum ada)."""
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            row = conn.execute(
                "SELECT domisili FROM introductions "
                "WHERE guild_id = ? AND user_id = ?",
                (guild_id, user_id),
            ).fetchone()
        return row[0] if row else None
    except sqlite3.Error as e:
        log.error("Gagal membaca domisili perkenalan user %s: %s", user_id, e)
        return None


def region_candidates(guild_id: int, clicker_id: int, card_author_id: int,
                      fallback_domisili: str) -> tuple[str, list[dict]]:
    """F30 — kunci pencarian = perkenalan terakhir si pencari, bukan kartu klik.

    Kartu hasil gacha / kartu lama akun lain boleh saja dipakai sebagai pintu
    masuk, tapi domisili yang dicari tetap domisili si pencari. Pemilik kartu
    yang diklik juga dibuang supaya akun yang sama tidak muncul lagi.
    """
    tersimpan = get_introduction_domisili(guild_id, clicker_id)
    domisili = (tersimpan if tersimpan is not None
                else fallback_domisili or "").strip()
    calon = find_same_region(guild_id, domisili, clicker_id)
    if card_author_id != clicker_id:
        calon = [c for c in calon if c["user_id"] != card_author_id]
    return domisili, calon


def pick_region_candidate(candidates: list[dict], key: tuple) -> dict:
    """F30 — gacha kandidat; tekan lagi harus berganti bila ada lebih dari satu."""
    last = REGION_LAST_SHOWN.get(key)
    if len(candidates) > 1 and last is not None:
        sisa = [c for c in candidates if c["user_id"] != last]
        pool = sisa or candidates
    else:
        pool = candidates
    chosen = random.choice(pool)
    REGION_LAST_SHOWN[key] = chosen["user_id"]
    return chosen


# ------------------------------------------------------------------
# F31 — CHALLENGE (helper database)
# ------------------------------------------------------------------
def next_challenge_number(guild_id: int) -> int:
    """F31 — nomor challenge berikutnya per guild, mulai dari 1."""
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(number), 0) + 1 FROM challenges "
                "WHERE guild_id = ?",
                (guild_id,),
            ).fetchone()
        return int(row[0]) if row else 1
    except sqlite3.Error as e:
        log.error("Gagal membaca nomor challenge guild %s: %s", guild_id, e)
        return 1


def challenge_code(number: int) -> str:
    """F31 — kode challenge memakai ejaan 'challange' sesuai permintaan pemilik."""
    return f"challange {number}"


def save_challenge(guild_id: int, number: int, code: str, challenge_text: str,
                   reward_text: str, channel_id: int, message_id: int,
                   created_by: int, attachment_url: str = "", deadline: str = "",
                   poster_path: str = "", delivery_channel_id: int | None = None,
                   delivery_note: str = "", layout_mode: str = "legacy") -> bool:
    """F31 - simpan challenge yang sudah berhasil dikirim."""
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            conn.execute(
                """
                INSERT INTO challenges (
                    guild_id, number, code, challenge_text, reward_text,
                    channel_id, message_id, created_by, attachment_url,
                    winners, timestamp, deadline, poster_path,
                    delivery_channel_id, delivery_note, layout_mode
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?, ?, ?, ?, ?)
                """,
                (
                    guild_id, number, code, challenge_text, reward_text,
                    channel_id, message_id, created_by, attachment_url,
                    datetime.now(timezone.utc).isoformat(), deadline, poster_path,
                    delivery_channel_id, (delivery_note or ""), layout_mode,
                ),
            )
            conn.commit()
        return True
    except sqlite3.Error as e:
        log.error("Gagal menyimpan challenge %s: %s", code, e)
        return False


def format_winner_announcement(winner_ids: list[int], challenge_text: str,
                               code: str) -> str:
    """F31 — format: [users] memenangkan challange [isi challange] (kode)."""
    sebutan = ", ".join(f"<@{uid}>" for uid in winner_ids)
    return f"{sebutan} memenangkan challange **{challenge_text}** ({code})"


def get_challenges(guild_id: int) -> list[dict]:
    """F31 — daftar challenge terbaru lebih dulu, dipakai dropdown pemenang."""
    kolom = (
        "number", "code", "challenge_text", "reward_text", "channel_id",
        "message_id", "created_by", "attachment_url", "winners", "timestamp",
        "deadline", "delivery_channel_id", "delivery_note",
    )
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            rows = conn.execute(
                "SELECT " + ", ".join(kolom) + " FROM challenges "
                "WHERE guild_id = ? ORDER BY number DESC",
                (guild_id,),
            ).fetchall()
        return [dict(zip(kolom, row)) for row in rows]
    except sqlite3.Error as e:
        log.error("Gagal membaca daftar challenge guild %s: %s", guild_id, e)
        return []


def set_challenge_winners(guild_id: int, number: int, winner_ids: list[int]) -> bool:
    """F31 — arsipkan ID pemenang sebagai JSON pada baris challenge."""
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            conn.execute(
                "UPDATE challenges SET winners = ? "
                "WHERE guild_id = ? AND number = ?",
                (json.dumps(winner_ids), guild_id, number),
            )
            conn.commit()
        return True
    except sqlite3.Error as e:
        log.error("Gagal menyimpan pemenang challenge %s: %s", number, e)
        return False


# ------------------------------------------------------------------
# TUGAS 7B - jejak peserta & pendaftaran ulang view V2 (helper database)
# ------------------------------------------------------------------
def _challenge_joiners_from_row(row: dict | None) -> list[int]:
    """Baca JSON peserta; data lama tanpa kolom joiners dianggap kosong."""
    if not row:
        return []
    raw = row.get("joiners") or ""
    if not raw:
        return []
    try:
        data = json.loads(raw)
        return [int(x) for x in data] if isinstance(data, list) else []
    except (ValueError, TypeError):
        return []


def get_challenge_row(guild_id: int, number: int) -> dict | None:
    """Satu baris challenge untuk callback tombol V2."""
    kolom = (
        "guild_id", "number", "channel_id", "message_id", "challenge_text",
        "reward_text", "deadline", "poster_path", "delivery_channel_id",
        "delivery_note", "joiners", "layout_mode",
    )
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            row = conn.execute(
                "SELECT " + ", ".join(kolom) + " FROM challenges "
                "WHERE guild_id = ? AND number = ?",
                (guild_id, number),
            ).fetchone()
        return dict(zip(kolom, row)) if row else None
    except sqlite3.Error as e:
        log.error("Gagal membaca challenge %s/%s: %s", guild_id, number, e)
        return None


def set_challenge_joiners(guild_id: int, number: int, joiners: list[int]) -> bool:
    """Simpan daftar ID peserta; dipakai tombol Join/Keluar V2."""
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            conn.execute(
                "UPDATE challenges SET joiners = ? "
                "WHERE guild_id = ? AND number = ?",
                (json.dumps(joiners), guild_id, number),
            )
            conn.commit()
        return True
    except sqlite3.Error as e:
        log.error("Gagal menyimpan peserta challenge %s: %s", number, e)
        return False


def get_v2_challenge_rows() -> list[dict]:
    """Challenge ber-tata-letak V2 untuk didaftarkan ulang saat bot start."""
    kolom = (
        "guild_id", "number", "challenge_text", "reward_text", "deadline",
        "poster_path", "delivery_channel_id", "delivery_note", "joiners",
    )
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            rows = conn.execute(
                "SELECT " + ", ".join(kolom) + " FROM challenges "
                "WHERE layout_mode = 'v2' ORDER BY guild_id, number",
            ).fetchall()
        return [dict(zip(kolom, row)) for row in rows]
    except sqlite3.Error as e:
        log.error("Gagal membaca challenge V2 untuk pendaftaran ulang: %s", e)
        return []


def save_bot_message(key: str, channel_id: int, message_id: int) -> None:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute(
            """
            INSERT INTO bot_messages (key, channel_id, message_id, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                channel_id = excluded.channel_id,
                message_id = excluded.message_id,
                updated_at = excluded.updated_at
            """,
            (key, channel_id, message_id, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()


def get_bot_message(key: str):
    """Return (channel_id, message_id) atau None."""
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            row = conn.execute(
                "SELECT channel_id, message_id FROM bot_messages WHERE key = ?", (key,)
            ).fetchone()
        return (row[0], row[1]) if row else None
    except sqlite3.Error as e:
        log.error("Gagal membaca bot_messages '%s': %s", key, e)
        return None


def save_member_event(guild_id: int, user_id: int, username: str, event: str,
                      is_rejoin: bool = False) -> None:
    """F12/F13 — catat event join/leave anggota."""
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            conn.execute(
                """
                INSERT INTO member_events
                    (guild_id, user_id, username, event, is_rejoin, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    guild_id,
                    user_id,
                    username,
                    event,
                    int(is_rejoin),
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            conn.commit()
    except sqlite3.Error as e:
        log.error("Gagal menyimpan member event %s untuk %s: %s", event, user_id, e)


def has_left_before(guild_id: int, user_id: int) -> bool:
    """F13 — apakah user pernah tercatat keluar sebelumnya."""
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            row = conn.execute(
                "SELECT 1 FROM member_events WHERE guild_id = ? AND user_id = ? "
                "AND event = 'leave' LIMIT 1",
                (guild_id, user_id),
            ).fetchone()
        return row is not None
    except sqlite3.Error as e:
        log.error("Gagal mengecek riwayat leave user %s: %s", user_id, e)
        return False


def save_mod_action(guild_id: int, actor_id: int, target_id: int, action: str,
                    reason: str, duration: int | None = None) -> int:
    """F14–F19/F26 — simpan satu tindakan, kembalikan case_id."""
    case_id = 0
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            cur = conn.execute(
                """
                INSERT INTO moderation_actions
                    (guild_id, actor_id, target_id, action, reason, duration, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    guild_id,
                    actor_id,
                    target_id,
                    action,
                    reason,
                    duration,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            conn.commit()
            case_id = cur.lastrowid or 0
    except sqlite3.Error as e:
        log.error("Gagal menyimpan aksi moderasi %s: %s", action, e)
    return case_id


def get_mod_history(guild_id: int, target_id: int) -> list:
    """F19 — ambil riwayat moderasi sebuah target, terbaru dulu."""
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            return conn.execute(
                """
                SELECT case_id, actor_id, action, reason, duration, timestamp
                FROM moderation_actions
                WHERE guild_id = ? AND target_id = ?
                ORDER BY case_id DESC LIMIT 25
                """,
                (guild_id, target_id),
            ).fetchall()
    except sqlite3.Error as e:
        log.error("Gagal membaca riwayat moderasi user %s: %s", target_id, e)
        return []


def reset_moderation_data():
    """F28/F31 — kosongkan moderasi, tracking & challange, reset ID.

    Return (cases, events, challenges) atau None.
    Nomor challange otomatis mulai dari 1 lagi karena tabel challenges
    tidak memakai AUTOINCREMENT.
    """
    try:
        with closing(sqlite3.connect(DB_PATH)) as conn:
            cases = conn.execute("SELECT COUNT(*) FROM moderation_actions").fetchone()[0]
            events = conn.execute("SELECT COUNT(*) FROM member_events").fetchone()[0]
            challenges = conn.execute("SELECT COUNT(*) FROM challenges").fetchone()[0]

            conn.execute("DELETE FROM moderation_actions")
            conn.execute("DELETE FROM member_events")
            conn.execute("DELETE FROM challenges")

            # Reset AUTOINCREMENT supaya case_id/event_id mulai dari 1 lagi.
            # sqlite_sequence bisa belum ada kalau tabel baru saja dibuat.
            try:
                conn.execute(
                    "DELETE FROM sqlite_sequence "
                    "WHERE name IN ('moderation_actions', 'member_events')"
                )
            except sqlite3.Error:
                log.warning("sqlite_sequence belum tersedia; counter tidak di-reset.")

            conn.commit()
        return cases, events, challenges
    except sqlite3.Error as e:
        log.error("Gagal mereset data moderasi, tracking & challange: %s", e)
        return None


# ------------------------------------------------------------------
# HELPER UMUM
# ------------------------------------------------------------------
# Tugas latar non-esensial (mis. akses channel) supaya balasan interaction tidak
# menunggu puluhan panggilan API. Referensi disimpan agar task tidak di-GC.
BACKGROUND_TASKS: set[asyncio.Task] = set()


def spawn_background(coro) -> asyncio.Task:
    """Jalankan coroutine di background dan buang referensinya setelah selesai."""
    task = asyncio.create_task(coro)
    BACKGROUND_TASKS.add(task)
    task.add_done_callback(BACKGROUND_TASKS.discard)
    return task


def find_channel(guild: discord.Guild, keyword: str):
    """Cari text channel berdasarkan kata kunci pada nama."""
    for channel in guild.text_channels:
        if keyword in channel.name:
            return channel
    return None


def find_welcome_channel(guild: discord.Guild):
    channel = discord.utils.get(guild.text_channels, name=WELCOME_CHANNEL_NAME)
    if channel is None:
        channel = find_channel(guild, WELCOME_FALLBACK_KEYWORD)
    return channel


def make_embed(title: str, description: str) -> discord.Embed:
    embed = discord.Embed(title=title, description=description, color=EMBED_COLOR)
    embed.set_footer(text=FOOTER_TEXT)
    return embed


def mark_introduction_done(user_id: int, guild_id: int) -> None:
    """F30 — tandai anggota sudah perkenalan; dipakai sebagai syarat verifikasi."""
    save_bot_message(f"{INTRODUCTION_DONE_PREFIX}{user_id}", guild_id, 0)


def has_introduction_done(user_id: int) -> bool:
    """F30 — True kalau anggota sudah pernah mengirim perkenalan."""
    return get_bot_message(f"{INTRODUCTION_DONE_PREFIX}{user_id}") is not None


def _role_age_numbers(role_name: str) -> tuple[int, ...]:
    """Ambil angka dari nama role, toleran terhadap '◆' dan en dash."""
    return tuple(int(n) for n in re.findall(r"\d+", role_name))


def find_age_role(guild: discord.Guild, age: int):
    """F30 — cari role umur yang cocok untuk usia tertentu."""
    for low, high, angka in AGE_ROLE_RULES:
        if low <= age <= high:
            for role in guild.roles:
                if _role_age_numbers(role.name) == angka:
                    return role
            return None
    return None


def get_age_roles(guild: discord.Guild) -> list:
    """F30 — semua role umur yang dikenal, dipakai saat mengganti role lama."""
    return [r for r in guild.roles if _role_age_numbers(r.name) in AGE_ROLE_NUMBERS]


def get_log_channel(guild: discord.Guild):
    """F24–F27 — channel log hasil /setlogchannel, atau None."""
    saved = get_bot_message(f"{LOG_DB_PREFIX}{guild.id}")
    if saved is None:
        return None
    return guild.get_channel(saved[0])


def get_introduction_channel(guild: discord.Guild):
    """F30 — channel perkenalan hasil /setintroduction, atau None."""
    saved = get_bot_message(f"{INTRODUCTION_DB_PREFIX}{guild.id}")
    if saved is None:
        return None
    channel = guild.get_channel(saved[0])
    if channel is None:
        log.warning(
            "Channel perkenalan tersimpan (ID %s) tidak ditemukan; minta admin "
            "menjalankan /setintroduction lagi.",
            saved[0],
        )
    return channel


def _format_log_line(event: str, detail: str, *, with_time: bool = False) -> str:
    """Satu entri log. Keyword uppercase tetap di depan supaya mudah dicari."""
    line = f"{event} · {detail}" if detail else event
    if with_time:
        line = f"{datetime.now().strftime('%H:%M')} {line}"
    batas = LOG_ROLL_LINE_CHARS if with_time else LOG_LINE_LIMIT
    return line if len(line) <= batas else line[: batas - 3] + "..."


def _roll_content(lines: list[str]) -> str:
    return "```text\n" + "\n".join(lines) + "\n```"


def _parse_roll(content: str | None) -> list[str]:
    """Baca entri lama dari code block pesan log bergulir."""
    if not content:
        return []
    isi = content.strip()
    if isi.startswith("```"):
        isi = isi.split("\n", 1)[1] if "\n" in isi else ""
        if isi.endswith("```"):
            isi = isi[:-3]
    return [baris for baris in isi.splitlines() if baris.strip()]


def _roll_lock(guild_id: int) -> asyncio.Lock:
    kunci = LOG_ROLL_LOCKS.get(guild_id)
    if kunci is None:
        kunci = asyncio.Lock()
        LOG_ROLL_LOCKS[guild_id] = kunci
    return kunci


async def _send_log_line(guild: discord.Guild, event: str, detail: str = "") -> bool:
    """Gaya D46: satu pesan teks per event, tanpa embed/footer."""
    channel = get_log_channel(guild)
    if channel is None:
        log.warning("Log channel belum di-set; '%s' hanya dicatat di terminal.", event)
        return False
    try:
        await channel.send(
            _format_log_line(event, detail),
            allowed_mentions=discord.AllowedMentions.none(),
        )
        return True
    except (discord.Forbidden, discord.HTTPException) as e:
        log.error("Gagal mengirim log ke #%s: %s", channel.name, e)
        return False


async def _send_log_rolling(guild: discord.Guild, event: str, detail: str = "") -> bool:
    """Gaya D47: satu pesan log yang terus di-edit, isi 30 entri terakhir."""
    channel = get_log_channel(guild)
    if channel is None:
        log.warning("Log channel belum di-set; '%s' hanya dicatat di terminal.", event)
        return False

    key = f"{LOG_ROLL_DB_PREFIX}{guild.id}"
    async with _roll_lock(guild.id):
        saved = get_bot_message(key)
        target = None
        if saved is not None and saved[1]:
            try:
                target = await channel.fetch_message(saved[1])
            except (discord.NotFound, discord.Forbidden, discord.HTTPException) as e:
                log.info("Pesan log bergulir lama tidak bisa dipakai: %s", e)

        lines = _parse_roll(target.content if target is not None else "")
        lines.append(_format_log_line(event, detail, with_time=True))
        lines = lines[-LOG_ROLL_LIMIT:]
        content = _roll_content(lines)
        while len(content) > LOG_ROLL_CHARS and len(lines) > 1:
            lines.pop(0)
            content = _roll_content(lines)
        if len(content) > LOG_ROLL_CHARS:
            lines[-1] = lines[-1][: LOG_ROLL_LINE_CHARS - 3] + "..."
            content = _roll_content(lines)

        mention = discord.AllowedMentions.none()
        try:
            if target is None:
                pesan = await channel.send(content, allowed_mentions=mention)
                save_bot_message(key, channel.id, pesan.id)
            else:
                await target.edit(content=content, allowed_mentions=mention)
            return True
        except (discord.Forbidden, discord.HTTPException) as e:
            log.error("Gagal menulis log bergulir ke #%s: %s", channel.name, e)
            return False


async def send_log(guild: discord.Guild, event: str, detail: str = "") -> bool:
    """Satu pintu log; tampilan dipilih lewat `LOG_STYLE`."""
    if LOG_STYLE == "rolling":
        return await _send_log_rolling(guild, event, detail)
    return await _send_log_line(guild, event, detail)


def truncate(text: str | None, limit: int = 900) -> str:
    """Potong isi pesan supaya embed tidak melebihi batas Discord."""
    if not text:
        return "_(kosong)_"
    return text if len(text) <= limit else text[: limit - 3] + "..."


# ------------------------------------------------------------------
# TOMBOL ONBOARDING (permanen)
# ------------------------------------------------------------------
class OnboardingStartButton(discord.ui.Button):
    """Tombol permanen 'Mulai Onboarding' (tetap berfungsi setelah bot restart)."""

    def __init__(self):
        super().__init__(
            label="✦ Mulai Verifikasi",
            style=discord.ButtonStyle.primary,
            custom_id="cafe2an:onboarding:start",
        )

    async def callback(self, interaction: discord.Interaction):
        await start_onboarding(interaction)


class PersistentOnboardingLayout(discord.ui.LayoutView):
    """Hanya untuk didaftarkan saat bot start, supaya tombol di pesan lama tetap aktif."""

    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(discord.ui.ActionRow(OnboardingStartButton()))


# ------------------------------------------------------------------
# WELCOME — kartu (Components V2: banner di atas + foto profil user)
# ------------------------------------------------------------------
class WelcomeLayout(discord.ui.LayoutView):
    """Kartu welcome: banner, sapaan + foto profil, navigasi, info anggota, tombol."""

    def __init__(self, member: discord.Member, guild: discord.Guild, with_banner: bool):
        super().__init__(timeout=None)

        container = discord.ui.Container(accent_colour=discord.Colour(EMBED_COLOR))

        # Nama role ditulis biasa, tanpa mention, supaya tidak men-tag @Member.
        member_tag = "member"

        # Banner
        if with_banner:
            container.add_item(
                discord.ui.MediaGallery(discord.MediaGalleryItem("attachment://welcome.png"))
            )

        # Sapaan + foto profil user (thumbnail di kanan)
        container.add_item(
            discord.ui.Section(
                discord.ui.TextDisplay(
                    "# ✦ WELCOME TO CAFE2_AN\n"
                    f"Hii selamat datang!! {member.mention}!\n"   # Informasi anggota
                    f"Anggota ke-**{guild.member_count}**\n"
                    f"Bergabung: {discord.utils.format_dt(discord.utils.utcnow(), style='D')}\n"
                ),
                accessory=discord.ui.Thumbnail(member.display_avatar.url),
            )
        )
        container.add_item(
            discord.ui.Separator(visible=True, spacing=discord.SeparatorSpacing.large)
        )
        # Navigasi awal
        nav_lines = []
        for keyword, label in NAV_CHANNELS:
            channel = find_channel(guild, keyword)
            if channel:
                nav_lines.append(f"{channel.mention} — {label}")
            else:
                nav_lines.append(f"`#{keyword}` — {label}")
                log.warning("Channel navigasi '%s' tidak ditemukan.", keyword)
        # Ajakan onboarding + tombol
        container.add_item(
            discord.ui.TextDisplay(
                "## Langkah Verifikasi\n"
                f"Tekan tombol di bawah untuk menjadi {member_tag} dan membuka lebih banyak akses\n"
                "dan membuka semua VOICE CHANNEL"
            )
        )
        container.add_item(discord.ui.ActionRow(OnboardingStartButton()))

        container.add_item(
            discord.ui.Separator(visible=False, spacing=discord.SeparatorSpacing.small)
        )
        container.add_item(discord.ui.TextDisplay(f"-# {FOOTER_TEXT}"))

        self.add_item(container)


def build_welcome_message(member: discord.Member, guild: discord.Guild):
    """Return (layout, file). file = None jika banner tidak ditemukan."""
    file = None
    if WELCOME_IMAGE_PATH.is_file():
        file = discord.File(WELCOME_IMAGE_PATH, filename="welcome.png")
    else:
        log.warning(
            "File banner tidak ditemukan di %s — welcome dikirim tanpa gambar.",
            WELCOME_IMAGE_PATH,
        )
    return WelcomeLayout(member, guild, with_banner=file is not None), file


async def send_welcome(member: discord.Member, guild: discord.Guild) -> bool:
    """Kirim welcome ke channel selamat-datang. Return True jika berhasil."""
    channel = find_welcome_channel(guild)
    if channel is None:
        log.error("Channel welcome '%s' tidak ditemukan.", WELCOME_CHANNEL_NAME)
        return False

    layout, file = build_welcome_message(member, guild)
    try:
        kwargs = {"view": layout}
        if file:
            kwargs["file"] = file
        await channel.send(**kwargs)
        return True
    except discord.Forbidden:
        log.error(
            "Bot tidak punya izin mengirim pesan/file di #%s.", channel.name
        )
    except discord.HTTPException as e:
        log.error("Gagal mengirim welcome: %s", e)
    return False


# ------------------------------------------------------------------
# ABOUT — pesan "Mengenal CAFE2_AN" (Components V2: banner di atas)
# ------------------------------------------------------------------
class AboutLayout(discord.ui.LayoutView):
    """Kartu 'Mengenal CAFE2_AN': banner besar di atas, teks besar, jarak lega."""

    def __init__(self, with_banner: bool):
        super().__init__(timeout=None)

        container = discord.ui.Container(accent_colour=discord.Colour(EMBED_COLOR))

        if with_banner:
            container.add_item(
                discord.ui.MediaGallery(discord.MediaGalleryItem("attachment://about.png"))
            )

        container.add_item(
            discord.ui.TextDisplay(
                "# Mengenal CAFE2_AN\n"
                "CAFE2_AN adalah ruang terbuka untuk siapa saja yang ingin terhubung, "
                "berbagi pengetahuan, bertukar ide, mengembangkan kemampuan, dan "
                "membangun sesuatu bersama.\n"
            )
        )
        container.add_item(
            discord.ui.Separator(visible=True, spacing=discord.SeparatorSpacing.large)
        )

        container.add_item(
            discord.ui.TextDisplay(
                "## Apa yang bisa kamu lakukan di CAFE2_AN?\n"
                "• Menemukan teman dan koneksi baru.\n"
                "• Belajar serta berbagi pengetahuan.\n"
                "• Berdiskusi dan bertukar perspektif.\n"
                "• Mengembangkan ide dan proyek.\n"
                "• Berkolaborasi dengan anggota lain.\n"
                "• Mengikuti kegiatan komunitas."
            )
        )
        container.add_item(
            discord.ui.Separator(visible=True, spacing=discord.SeparatorSpacing.large)
        )

        container.add_item(
            discord.ui.TextDisplay(
                "Tidak harus ahli untuk bergabung. Tidak harus selalu aktif untuk menjadi "
                "bagian dari komunitas."
            )
        )
        container.add_item(
            discord.ui.Separator(visible=False, spacing=discord.SeparatorSpacing.large)
        )
        container.add_item(discord.ui.TextDisplay(f"-# {FOOTER_TEXT}"))

        self.add_item(container)


def build_about_message():
    """Return (layout, file). file = None jika banner tidak ditemukan."""
    file = None
    if ABOUT_IMAGE_PATH.is_file():
        file = discord.File(ABOUT_IMAGE_PATH, filename="about.png")
    else:
        log.warning(
            "File banner about tidak ditemukan di %s — pesan dikirim tanpa gambar.",
            ABOUT_IMAGE_PATH,
        )
    return AboutLayout(with_banner=file is not None), file


async def publish_about(channel: discord.TextChannel) -> str:
    """Kirim pesan Mengenal CAFE2_AN (atau edit yang lama), lalu pin. Return pesan hasil."""
    guild = channel.guild
    perms = channel.permissions_for(guild.me)

    missing = [
        name
        for name, ok in (
            ("View Channel", perms.view_channel),
            ("Send Messages", perms.send_messages),
            ("Embed Links", perms.embed_links),
            ("Attach Files", perms.attach_files),
            ("Read Message History", perms.read_message_history),
        )
        if not ok
    ]
    if missing:
        return (
            f"Bot belum punya izin di {channel.mention}: **{', '.join(missing)}**. "
            "Beri izin tersebut pada role bot di pengaturan channel, lalu coba lagi."
        )

    layout, file = build_about_message()

    # Cari pesan lama (untuk diedit)
    message = None
    saved = get_bot_message("about")
    if saved and saved[0] == channel.id:
        try:
            message = await channel.fetch_message(saved[1])
        except discord.NotFound:
            log.info("Pesan about lama sudah tidak ada; akan dikirim ulang.")
        except (discord.Forbidden, discord.HTTPException) as e:
            log.error("Gagal mengambil pesan about lama: %s", e)
            return "Gagal mengambil pesan lama. Cek log di terminal untuk detailnya."

    # Pesan lama versi embed tidak bisa diubah ke format kartu baru -> hapus lalu kirim ulang
    if message is not None and not getattr(message.flags, "components_v2", False):
        try:
            await message.delete()
            log.info("Pesan about versi lama (embed) dihapus untuk diganti format baru.")
            message = None
        except (discord.Forbidden, discord.HTTPException) as e:
            log.error("Gagal menghapus pesan about lama: %s", e)
            return (
                "Pesan lama masih berformat embed dan gagal dihapus otomatis. "
                "Hapus pesan lama secara manual, lalu jalankan `/postabout` lagi."
            )

    try:
        if message is not None:
            await message.edit(view=layout, attachments=[file] if file else [])
            action = "diperbarui"
        else:
            kwargs = {"view": layout}
            if file:
                kwargs["file"] = file
            message = await channel.send(**kwargs)
            save_bot_message("about", channel.id, message.id)
            action = "dikirim"
    except discord.Forbidden:
        log.error("Forbidden saat mengirim/mengedit pesan about di #%s.", channel.name)
        return f"Bot tidak diizinkan mengirim atau mengedit pesan di {channel.mention}."
    except discord.HTTPException as e:
        log.error("Gagal mengirim/mengedit pesan about: %s", e)
        return "Gagal mengirim pesan. Cek log di terminal untuk detailnya."

    # Pin
    pin_note = ""
    if not message.pinned:
        try:
            await message.pin(reason="CAFE2_AN: pesan Mengenal CAFE2_AN")
            pin_note = " Pesan juga sudah di-pin."
        except discord.Forbidden:
            log.error("Bot tidak punya izin untuk pin pesan di #%s.", channel.name)
            pin_note = (
                " Namun pesan **belum ter-pin** karena bot tidak punya izin "
                "(Manage Messages / Pin Messages). Pin manual atau beri izin lalu jalankan lagi."
            )
        except discord.HTTPException as e:
            log.error("Gagal pin pesan about: %s", e)
            pin_note = " Namun pin gagal. Cek log di terminal."
    else:
        pin_note = " Pesan tetap ter-pin."

    return f"Pesan Mengenal CAFE2_AN {action} di {channel.mention}.{pin_note}"


# ------------------------------------------------------------------
# F33 — kartu "Aturan CAFE2_AN" (Components V2, format sama seperti About)
# ------------------------------------------------------------------
class RuleLayout(discord.ui.LayoutView):
    """Kartu aturan: banner opsional di atas, isi aturan sebagai deskripsi."""

    def __init__(self, with_banner: bool):
        super().__init__(timeout=None)

        container = discord.ui.Container(accent_colour=discord.Colour(EMBED_COLOR))

        if with_banner:
            container.add_item(
                discord.ui.MediaGallery(
                    discord.MediaGalleryItem("attachment://rule_cafe2an.png")
                )
            )

        container.add_item(
            discord.ui.TextDisplay(f"# 📜 ATURAN CAFE2_AN\n\n{RULES_TEXT}")
        )
        container.add_item(
            discord.ui.Separator(visible=True, spacing=discord.SeparatorSpacing.large)
        )
        container.add_item(discord.ui.TextDisplay(f"-# {FOOTER_TEXT}"))

        self.add_item(container)


def build_rule_message():
    """Return (layout, file). file = None jika assets/rule_cafe2an.png belum ada."""
    file = None
    if RULE_IMAGE_PATH.is_file():
        file = discord.File(RULE_IMAGE_PATH, filename="rule_cafe2an.png")
    else:
        log.warning(
            "File banner aturan tidak ditemukan di %s — pesan dikirim tanpa gambar.",
            RULE_IMAGE_PATH,
        )
    return RuleLayout(with_banner=file is not None), file


async def publish_rule(channel: discord.TextChannel) -> str:
    """Kirim/perbarui kartu aturan di channel tempat /postrule dipanggil, lalu pin."""
    guild = channel.guild
    perms = channel.permissions_for(guild.me)

    missing = [
        name
        for name, ok in (
            ("View Channel", perms.view_channel),
            ("Send Messages", perms.send_messages),
            ("Embed Links", perms.embed_links),
            ("Attach Files", perms.attach_files),
            ("Read Message History", perms.read_message_history),
        )
        if not ok
    ]
    if missing:
        return (
            f"Bot belum punya izin di {channel.mention}: **{', '.join(missing)}**. "
            "Beri izin tersebut pada role bot di pengaturan channel, lalu coba lagi."
        )

    layout, file = build_rule_message()

    message = None
    saved = get_bot_message(RULE_DB_KEY)
    if saved and saved[0] == channel.id:
        try:
            message = await channel.fetch_message(saved[1])
        except discord.NotFound:
            log.info("Pesan aturan lama sudah tidak ada; akan dikirim ulang.")
        except (discord.Forbidden, discord.HTTPException) as e:
            log.error("Gagal mengambil pesan aturan lama: %s", e)
            return "Gagal mengambil pesan lama. Cek log di terminal untuk detailnya."

    # Pesan lama versi embed tidak bisa diubah ke Components V2 -> kirim ulang.
    if message is not None and not getattr(message.flags, "components_v2", False):
        try:
            await message.delete()
            log.info("Pesan aturan versi lama (embed) dihapus untuk diganti format baru.")
            message = None
        except (discord.Forbidden, discord.HTTPException) as e:
            log.error("Gagal menghapus pesan aturan lama: %s", e)
            return (
                "Pesan lama masih berformat embed dan gagal dihapus otomatis. "
                "Hapus pesan lama secara manual, lalu jalankan `/postrule` lagi."
            )

    try:
        if message is not None:
            await message.edit(view=layout, attachments=[file] if file else [])
            action = "diperbarui"
        else:
            kwargs = {"view": layout}
            if file:
                kwargs["file"] = file
            message = await channel.send(**kwargs)
            save_bot_message(RULE_DB_KEY, channel.id, message.id)
            action = "dikirim"
    except discord.Forbidden:
        log.error("Forbidden saat mengirim/mengedit pesan aturan di #%s.", channel.name)
        return f"Bot tidak diizinkan mengirim atau mengedit pesan di {channel.mention}."
    except discord.HTTPException as e:
        log.error("Gagal mengirim/mengedit pesan aturan: %s", e)
        return "Gagal mengirim pesan. Cek log di terminal untuk detailnya."

    pin_note = ""
    if not message.pinned:
        try:
            await message.pin(reason="CAFE2_AN: pesan Aturan CAFE2_AN")
            pin_note = " Pesan juga sudah di-pin."
        except discord.Forbidden:
            log.error("Bot tidak punya izin untuk pin pesan aturan di #%s.", channel.name)
            pin_note = (
                " Namun pesan **belum ter-pin** karena bot tidak punya izin "
                "(Manage Messages / Pin Messages). Pin manual atau beri izin lalu jalankan lagi."
            )
        except discord.HTTPException as e:
            log.error("Gagal pin pesan aturan: %s", e)
            pin_note = " Namun pin gagal. Cek log di terminal."
    else:
        pin_note = " Pesan tetap ter-pin."

    return f"Pesan Aturan CAFE2_AN {action} di {channel.mention}.{pin_note}"


# ------------------------------------------------------------------
# F10 — AUTO-KICK #・jangan-chat — KARTU PERINGATAN
# ------------------------------------------------------------------
class WarningLayout(discord.ui.LayoutView):
    """Kartu peringatan auto-kick: banner, judul, penjelasan, footer."""

    def __init__(self, with_banner: bool):
        super().__init__(timeout=None)

        container = discord.ui.Container(accent_colour=discord.Colour(EMBED_COLOR))

        if with_banner:
            container.add_item(
                discord.ui.MediaGallery(
                    discord.MediaGalleryItem("attachment://warning_auto_kick.png")
                )
            )

        container.add_item(discord.ui.TextDisplay(WARNING_TITLE + WARNING_DESCRIPTION))
        container.add_item(
            discord.ui.Separator(visible=True, spacing=discord.SeparatorSpacing.large)
        )
        container.add_item(discord.ui.TextDisplay(f"-# {FOOTER_TEXT}"))

        self.add_item(container)


def build_warning_message():
    """Return (layout, file). file = None kalau banner belum ditambahkan."""
    file = None
    if WARNING_IMAGE_PATH.is_file():
        file = discord.File(WARNING_IMAGE_PATH, filename="warning_auto_kick.png")
    else:
        log.warning(
            "Banner warning belum ada di %s — kartu dikirim tanpa gambar. "
            "Letakkan file di assets/warning_auto_kick.png.",
            WARNING_IMAGE_PATH,
        )
    return WarningLayout(with_banner=file is not None), file


async def publish_warning(channel: discord.TextChannel) -> str:
    """Pasang/perbarui kartu peringatan di channel, lalu pin. Return pesan status."""
    perms = channel.permissions_for(channel.guild.me)

    missing = [
        name
        for name, ok in (
            ("View Channel", perms.view_channel),
            ("Send Messages", perms.send_messages),
            ("Embed Links", perms.embed_links),
            ("Attach Files", perms.attach_files),
            ("Read Message History", perms.read_message_history),
        )
        if not ok
    ]
    if missing:
        return (
            f"Bot belum punya izin di {channel.mention}: **{', '.join(missing)}**. "
            "Beri izin tersebut pada role bot di pengaturan channel, lalu coba lagi."
        )

    layout, file = build_warning_message()

    # Channel tempat perintah dijalankan yang didaftarkan sebagai auto-kick.
    # Key lama tetap dibaca supaya setup yang sudah ada tidak hilang.
    db_key = f"{AUTOKICK_DB_PREFIX}{channel.guild.id}"
    message = None
    saved = get_bot_message(db_key)
    if saved is None:
        saved = get_bot_message(WARNING_DB_KEY)
    if saved and saved[0] == channel.id:
        try:
            message = await channel.fetch_message(saved[1])
        except discord.NotFound:
            log.info("Pesan warning lama sudah tidak ada; akan dikirim ulang.")
        except (discord.Forbidden, discord.HTTPException) as e:
            log.error("Gagal mengambil pesan warning lama: %s", e)
            return "Gagal mengambil pesan lama. Cek log di terminal untuk detailnya."

    # Pesan lama versi embed tidak bisa diubah ke format kartu baru
    if message is not None and not getattr(message.flags, "components_v2", False):
        try:
            await message.delete()
            log.info("Pesan warning versi lama (embed) dihapus untuk diganti format baru.")
            message = None
        except (discord.Forbidden, discord.HTTPException) as e:
            log.error("Gagal menghapus pesan warning lama: %s", e)
            return (
                "Pesan lama masih berformat embed dan gagal dihapus otomatis. "
                "Hapus pesan lama secara manual, lalu jalankan `/postwarningchat` lagi."
            )

    try:
        if message is not None:
            await message.edit(view=layout, attachments=[file] if file else [])
            action = "diperbarui"
        else:
            kwargs = {"view": layout}
            if file:
                kwargs["file"] = file
            message = await channel.send(**kwargs)
            save_bot_message(db_key, channel.id, message.id)
            action = "dikirim"
    except discord.Forbidden:
        log.error("Forbidden saat mengirim/mengedit pesan warning di #%s.", channel.name)
        return f"Bot tidak diizinkan mengirim atau mengedit pesan di {channel.mention}."
    except discord.HTTPException as e:
        log.error("Gagal mengirim/mengedit pesan warning: %s", e)
        return "Gagal mengirim pesan. Cek log di terminal untuk detailnya."

    pin_note = ""
    if not message.pinned:
        try:
            await message.pin(reason="CAFE2_AN: peringatan auto-kick")
            pin_note = " Pesan juga sudah di-pin."
        except discord.Forbidden:
            log.error("Bot tidak punya izin untuk pin pesan warning di #%s.", channel.name)
            pin_note = (
                " Namun pesan **belum ter-pin** karena bot tidak punya izin "
                "(Manage Messages / Pin Messages). Pin manual atau beri izin lalu jalankan lagi."
            )
        except discord.HTTPException as e:
            log.error("Gagal pin pesan warning: %s", e)
            pin_note = " Namun pin gagal. Cek log di terminal."
    else:
        pin_note = " Pesan tetap ter-pin."

    return f"Pesan peringatan auto-kick {action} di {channel.mention}.{pin_note}"


async def send_warning_dm(member: discord.Member) -> bool:
    """Kirim kartu peringatan ke DM pelanggar. Return True kalau berhasil."""
    layout, file = build_warning_message()
    try:
        kwargs = {"view": layout}
        if file:
            kwargs["file"] = file
        await member.send(**kwargs)
        return True
    except discord.Forbidden:
        log.warning("Gagal mengirim DM peringatan ke %s (DM tertutup).", member)
    except discord.HTTPException as e:
        log.error("Gagal mengirim DM peringatan ke %s: %s", member, e)
    return False


def is_exempt_from_kick(member: discord.Member, guild: discord.Guild) -> bool:
    """Role/izin yang dikecualikan dari auto-kick."""
    if member.bot or member.id == guild.owner_id:
        return True

    role_names = {role.name for role in member.roles}
    if any(name in role_names for name in EXEMPT_ROLE_NAMES):
        return True

    perms = member.guild_permissions
    return perms.administrator or perms.kick_members


def get_autokick_channel(guild: discord.Guild):
    """Channel auto-kick = hasil /postwarningchat terakhir di guild ini."""
    key = f"{AUTOKICK_DB_PREFIX}{guild.id}"
    saved = get_bot_message(key)
    if saved is None:
        saved = get_bot_message(WARNING_DB_KEY)

    if saved is not None:
        channel = guild.get_channel(saved[0])
        if channel is not None:
            return channel
        log.warning(
            "Channel auto-kick tersimpan (ID %s) tidak ditemukan; pakai fallback nama.",
            saved[0],
        )

    return find_channel(guild, JANGAN_CHAT_CHANNEL_KEYWORD)


async def handle_autokick_channel(message: discord.Message) -> bool:
    """Hapus pesan + kick otomatis di channel hasil /postwarningchat.

    Return True kalau pesan memang ditangani auto-kick.
    """
    guild = message.guild
    if guild is None or guild.id != GUILD_ID:
        return False

    member = message.author
    if not isinstance(member, discord.Member):
        return False
    if is_exempt_from_kick(member, guild):
        return False

    channel = get_autokick_channel(guild)
    if channel is None or message.channel.id != channel.id:
        return False

    if not guild.me.guild_permissions.kick_members:
        log.error("Auto-kick gagal: bot tidak punya izin Kick Members di %s.", guild.name)
        return False
    if member.top_role >= guild.me.top_role:
        log.error(
            "Auto-kick gagal untuk %s: role tertingginya (%s) tidak lebih rendah "
            "dari role bot.",
            member,
            member.top_role,
        )
        return False

    log.info("Auto-kick: %s mengirim pesan di #%s", member, channel.name)

    # Hapus pesan pelanggar dulu supaya #・jangan-chat tetap kosong
    if message.channel.permissions_for(guild.me).manage_messages:
        try:
            # discord.py 2.7.1: Message.delete() tidak menerima argumen reason
            await message.delete()
            log.info("Pesan dari %s di #%s dihapus (%s).", member, channel.name, DELETE_REASON)
        except discord.NotFound:
            log.info("Pesan pelanggar sudah terhapus lebih dulu.")
        except (discord.Forbidden, discord.HTTPException) as e:
            log.error("Gagal menghapus pesan di #%s: %s", channel.name, e)
    else:
        log.warning(
            "Bot tidak punya izin Manage Messages di #%s; pesan tidak dihapus.",
            channel.name,
        )

    await send_warning_dm(member)

    try:
        await member.kick(reason=KICK_REASON)
        log.info("Auto-kick berhasil: %s (ID: %s)", member, member.id)
    except discord.Forbidden:
        log.error("Auto-kick Forbidden untuk %s. Cek izin & posisi role bot.", member)
    except discord.HTTPException as e:
        log.error("Auto-kick gagal untuk %s: %s", member, e)

    return True


# ------------------------------------------------------------------
# F29 — LIHAT FOTO PROFIL (/profile)
# ------------------------------------------------------------------
class ProfileLayout(discord.ui.LayoutView):
    """Kartu foto profil: identitas singkat + avatar besar (server & global)."""

    def __init__(self, member: discord.Member):
        super().__init__(timeout=None)

        container = discord.ui.Container(accent_colour=discord.Colour(EMBED_COLOR))

        joined = (
            discord.utils.format_dt(member.joined_at, style="D")
            if member.joined_at
            else "tidak diketahui"
        )
        container.add_item(
            discord.ui.Section(
                discord.ui.TextDisplay(
                    "# ✦ FOTO PROFIL\n"
                    f"**{member.display_name}** · {member.mention}\n"
                    f"Bergabung: {joined}"
                ),
                accessory=discord.ui.Thumbnail(member.display_avatar.url),
            )
        )
        container.add_item(
            discord.ui.Separator(visible=True, spacing=discord.SeparatorSpacing.large)
        )

        server_avatar = member.guild_avatar
        global_avatar = member.avatar
        gallery = []
        if (
            server_avatar is not None
            and global_avatar is not None
            and server_avatar.key != global_avatar.key
        ):
            gallery.append(
                discord.MediaGalleryItem(
                    str(server_avatar.replace(size=4096)),
                    description="Avatar server",
                )
            )
            gallery.append(
                discord.MediaGalleryItem(
                    str(global_avatar.replace(size=4096)),
                    description="Avatar global",
                )
            )
        else:
            gallery.append(
                discord.MediaGalleryItem(
                    str(member.display_avatar.replace(size=4096)),
                    description="Foto profil",
                )
            )

        container.add_item(discord.ui.MediaGallery(*gallery))
        container.add_item(discord.ui.TextDisplay(f"-# {FOOTER_TEXT}"))

        self.add_item(container)


# ------------------------------------------------------------------
# F30 — PERKENALAN (MODAL + KARTU)
# ------------------------------------------------------------------
class IntroductionActionButton(discord.ui.Button):
    """Tombol kartu perkenalan: sapai di thread, cari domisili, atau buat perkenalan."""

    def __init__(self, label: str, emoji: str, style: discord.ButtonStyle,
                 author_id: int, author_name: str, kind: str, extra: str = "",
                 source_channel_id: int | None = None,
                 source_message_id: int | None = None):
        if emoji:
            super().__init__(label=label, emoji=emoji, style=style)
        else:
            super().__init__(label=label, style=style)
        self.author_id = author_id
        self.author_name = author_name
        self.kind = kind
        self.extra = extra
        self.thread = None  # Diisi setelah auto thread berhasil dibuat
        # Kartu hasil "Cari se-Domisili" tidak membuat thread baru. Kalau Wave
        # ditekan di kartu itu, thread asli pemilik perkenalan yang dipakai.
        self.source_channel_id = source_channel_id
        self.source_message_id = source_message_id

    async def callback(self, interaction: discord.Interaction):
        # Tombol hijau: buka pop-up langsung, tanpa perlu mengetik /perkenalan
        if self.kind == "create":
            channel = get_introduction_channel(interaction.guild)
            if channel is None:
                await interaction.response.send_message(
                    "Channel perkenalan belum di-set. Minta admin menjalankan "
                    "`/setintroduction` di channel perkenalan dulu, ya.",
                    ephemeral=True,
                )
                return
            await open_introduction(interaction, channel)
            return

        author = f"<@{self.author_id}>"

        # Wave: sapaan tampil publik di thread, bukan balasan ephemeral
        if self.kind == "wave":
            # Dilarang menyapa diri sendiri (dulu bisa di-spam berulang kali).
            if interaction.user.id == self.author_id:
                await interaction.response.send_message(
                    "Maaf yah, gabisa wave ke diri sendiri ;)) Wave ke admin dong",
                    ephemeral=True,
                )
                return
            # Kartu hasil pencarian memakai thread asli pemilik perkenalan.
            if (self.thread is None and self.source_channel_id is not None
                    and self.source_message_id is not None):
                try:
                    channel = interaction.guild.get_channel(self.source_channel_id)
                    if channel is not None:
                        self.thread = await channel.get_partial_message(
                            self.source_message_id
                        ).fetch_thread()
                except Exception as e:
                    log.warning("Gagal mengambil thread perkenalan: %s", e)
            if self.thread is None or self.thread.archived or self.thread.locked:
                await interaction.response.send_message(
                    "Thread perkenalan ini sudah tidak aktif, ya.", ephemeral=True
                )
                return
            await interaction.response.defer(ephemeral=True)
            pesan = f"👋 {interaction.user.mention} menyapamu {author} ayo kenalan!!"
            try:
                await self.thread.send(
                    pesan,
                    allowed_mentions=discord.AllowedMentions(
                        users=True, roles=False, everyone=False
                    ),
                )
            except (discord.Forbidden, discord.HTTPException) as e:
                log.error("Gagal mengirim sapaan ke thread %s: %s", self.thread.id, e)
                await interaction.followup.send(
                    "Gagal mengirim sapaan ke thread. Coba lagi sebentar.",
                    ephemeral=True,
                )
                return
            await interaction.followup.send(
                "Sapaanmu sudah masuk ke thread perkenalan.", ephemeral=True
            )
            return

        if self.kind == "region":
            guild = interaction.guild
            domisili, calon = region_candidates(
                guild.id, interaction.user.id, self.author_id, self.extra
            )
            norm = domisili.casefold()
            if not calon:
                await interaction.response.send_message(
                    f"Belum ada warga lain dari {domisili or '-'} yang "
                    "memperkenalkan diri.",
                    ephemeral=True,
                )
                return

            # Rolling: ditekan lagi tampilkan perkenalan lain bila ada lebih dari satu.
            kunci = (interaction.user.id, guild.id, norm)
            matched = pick_region_candidate(calon, kunci)

            avatar = matched.get("avatar_url") or (
                "https://cdn.discordapp.com/embed/avatars/"
                f"{matched['user_id'] % 5}.png"
            )
            tampilan = SimpleNamespace(
                id=matched["user_id"],
                mention=f"<@{matched['user_id']}>",
                display_name=matched["nama"],
                display_avatar=SimpleNamespace(url=avatar),
            )
            matched_data = {
                "nama": matched["nama"],
                "usia": matched["usia"],
                "domisili": matched["domisili"],
                "hobi": matched["hobi"],
                "gender": matched["gender"],
            }
            matched_view = IntroductionLayout(
                tampilan, matched_data,
                source_channel_id=matched["channel_id"],
                source_message_id=matched["message_id"],
            )
            # Tidak perlu auto thread: kartu ephemeral saja, thread asli sudah ada.
            await interaction.response.send_message(
                view=matched_view,
                ephemeral=True,
                allowed_mentions=discord.AllowedMentions(
                    users=True, roles=False, everyone=False
                ),
            )
            return

        pesan = f"💬 Yuk kenalan sama {author}!"
        await interaction.response.send_message(pesan, ephemeral=True)


class IntroductionLayout(discord.ui.LayoutView):
    """Kartu perkenalan ringkas; thread obrolan dibuat otomatis setelah kirim."""

    def __init__(self, member: discord.Member, data: dict, *,
                 source_channel_id: int | None = None,
                 source_message_id: int | None = None):
        super().__init__(timeout=None)

        nama = data["nama"].strip() or member.display_name
        usia = data["usia"].strip() or "-"
        domisili = data["domisili"].strip() or "-"
        hobi = data["hobi"].strip() or "-"
        gender = data["gender"]

        # Tag/mention tampil di luar kartu. Pesan Components V2 tidak boleh
        # memakai field `content`, jadi teks ini jadi TextDisplay root sebelum
        # Container (tetap terlihat di atas kartu, bukan di dalamnya).
        self.intro_content = f"{member.mention} Salam kenal ya semoga nyaman!!"
        self.add_item(discord.ui.TextDisplay(self.intro_content))

        container = discord.ui.Container(accent_colour=discord.Colour(EMBED_COLOR))
        # Gender dan nama sejajar di baris pertama; mention tidak lagi di sini.
        container.add_item(
            discord.ui.Section(
                discord.ui.TextDisplay(
                    f"**Nama:** {nama}\n"
                    f"**Gender:** {gender}\u3000\u3000\u3000\u3000\u3000\u3000\u3000\u3000\u3000\u3000\u3000\u3000\u3000\u3000\u3000\u3000\n"
                    f"**Usia:** {usia}\n"
                    f"**Domisili:** {domisili}\n"
                    f"**Hobi/minat:** {hobi}"
                ),
                accessory=discord.ui.Thumbnail(member.display_avatar.url),
            )
        )
        container.add_item(
            discord.ui.Separator(visible=False, spacing=discord.SeparatorSpacing.small)
        )
        self.wave_button = IntroductionActionButton(
            "Wave", "", discord.ButtonStyle.primary,
            member.id, nama, "wave",
            source_channel_id=source_channel_id,
            source_message_id=source_message_id,
        )
        # Semua tombol dalam satu baris supaya tampil menyamping/berdampingan.
        container.add_item(
            discord.ui.ActionRow(
                self.wave_button,
                IntroductionActionButton(
                    "Cari se-Domisili", "", discord.ButtonStyle.secondary,
                    member.id, nama, "region", domisili,
                    source_channel_id=source_channel_id,
                    source_message_id=source_message_id,
                ),
                IntroductionActionButton(
                    "Buat perkenalan", "", discord.ButtonStyle.success,
                    member.id, nama, "create",
                    source_channel_id=source_channel_id,
                    source_message_id=source_message_id,
                ),
            )
        )
        container.add_item(discord.ui.TextDisplay(f"-# {FOOTER_TEXT}"))

        self.add_item(container)

    def set_thread(self, thread) -> None:
        """Simpan auto thread ke tombol Wave supaya sapaan masuk ke thread itu."""
        self.wave_button.thread = thread


async def sync_age_role(guild: discord.Guild, member: discord.Member, age: int):
    """F30 — beri role umur sesuai usia, lepas role umur lama bila berubah."""
    target = find_age_role(guild, age)
    if target is None:
        log.warning("Role umur untuk usia %s tidak ditemukan di guild %s.", age, guild.id)
        return None
    if not guild.me.guild_permissions.manage_roles or target >= guild.me.top_role:
        log.error("Bot tidak bisa mengatur role umur '%s'.", target.name)
        return None

    try:
        lama = [r for r in get_age_roles(guild) if r != target and r in member.roles]
        if lama:
            await member.remove_roles(*lama, reason="CAFE2_AN: perkenalan diperbarui")
        if target not in member.roles:
            await member.add_roles(target, reason="CAFE2_AN: role umur dari perkenalan")
    except (discord.Forbidden, discord.HTTPException) as e:
        log.error("Gagal mengatur role umur untuk %s: %s", member, e)
        return None
    return target


def normalize_role_name(name: str) -> str:
    """Buang simbol/spasi dekoratif di ujung nama role: '♂ Male' → 'male'.

    Perhatian: jangan pakai substring 'male' karena 'female' mengandung 'male'.
    Perbandingan dilakukan setelah normalisasi penuh, bukan `in`.
    """
    return re.sub(r"^\W+|\W+$", "", str(name or ""), flags=re.UNICODE).strip().casefold()


def find_gender_role(guild: discord.Guild, gender: str):
    """Cari role gender; terima '♂ Male'/'♀ Female', 'Male'/'Female', alias lokal."""
    names = GENDER_ROLE_NAMES.get(gender, ())
    # Exact dulu supaya prioritas nama sesuai urutan di GENDER_ROLE_NAMES.
    for name in names:
        role = discord.utils.get(guild.roles, name=name)
        if role is not None:
            return role
    # Fallback bila nama di server pakai simbol/spasi yang sedikit beda.
    normal = {normalize_role_name(name) for name in names}
    for role in guild.roles:
        if normalize_role_name(role.name) in normal:
            return role
    return None


async def sync_gender_role(guild: discord.Guild, member: discord.Member, gender: str):
    """F30 — beri role gender sesuai dropdown dan lepas role gender lama."""
    target = find_gender_role(guild, gender)
    if target is None:
        log.warning("Role gender untuk '%s' tidak ditemukan di guild %s.", gender, guild.id)
        return None
    if not guild.me.guild_permissions.manage_roles or target >= guild.me.top_role:
        log.error("Bot tidak bisa mengatur role gender '%s'.", target.name)
        return None

    try:
        lama = []
        for pilihan in GENDER_ROLE_NAMES:
            if pilihan == gender:
                continue
            role = find_gender_role(guild, pilihan)
            if role is not None and role != target and role in member.roles:
                lama.append(role)
        if lama:
            await member.remove_roles(*lama, reason="CAFE2_AN: gender diperbarui")
        if target not in member.roles:
            await member.add_roles(target, reason="CAFE2_AN: role gender dari perkenalan")
    except (discord.Forbidden, discord.HTTPException) as e:
        log.error("Gagal mengatur role gender untuk %s: %s", member, e)
        return None
    return target


# ------------------------------------------------------------------
# F31 — CHALLENGE (kartu, pop-up, dan pemilihan pemenang)
# ------------------------------------------------------------------
EKSTENSI_GAMBAR_EMBED = (".png", ".jpg", ".jpeg", ".gif", ".webp")

# Discord Embed tidak punya divider vertikal. Field inline ke-3 dipakai sebagai
# kolom tengah berisi garis putus-putus + diamond kecil, supaya LOMBA/HADIAH
# tetap sejajar (bukan turun ke satu kolom) dan ornamen tidak jadi fokus.
DIAMOND_DIVIDER = "⋮\n⋮\n◇\n⋮\n⋮"


def _potong_field(teks: str | None, batas: int = 1024) -> str:
    teks = normalize_card_text(teks).strip() or "-"
    return teks if len(teks) <= batas else teks[: batas - 1] + "…"


def build_challenge_embed(number: int, challenge_text: str, reward_text: str,
                          deadline: str = "", poster_name: str = "") -> discord.Embed:
    """Kartu challange legacy (fallback): judul, status, LOMBA/HADIAH/DEADLINE, poster."""
    embed = discord.Embed(
        title="✦ CHALLANGES CAFE2_AN",
        description=f"-# OPEN • {number:02d}/{CHALLENGE_TOTAL}",
        color=CHALLENGE_EMBED_COLOR,
    )
    # Tiga field inline = tiga kolom sejajar: kiri LOMBA, tengah ornamen,
    # kanan HADIAH. Nama kolom tengah sengaja kosong (spasi biasa, bukan
    # spasi unicode) supaya tidak menambah teks di kartu.
    embed.add_field(name="LOMBA", value=_potong_field(challenge_text), inline=True)
    embed.add_field(name=" ", value=DIAMOND_DIVIDER, inline=True)
    embed.add_field(name="HADIAH", value=_potong_field(reward_text), inline=True)
    embed.add_field(name="DEADLINE", value=_potong_field(deadline), inline=False)
    if poster_name:
        embed.set_image(url=f"attachment://{poster_name}")
    return embed


def _normalize_delivery_note(note: str | None) -> str:
    """Catatan kirim: teks pendek, satu baris, maks 100 karakter."""
    note = (note or "").replace("\r", " ").replace("\n", " ").strip()
    if len(note) > 100:
        note = note[:100].rstrip()
    return note


def build_delivery_line(delivery_channel_id: int | None = None,
                        delivery_note: str | None = None) -> str:
    """Baris native info pengiriman (6B). Kosong bila tidak ada info."""
    note = _normalize_delivery_note(delivery_note)
    parts = []
    if delivery_channel_id:
        parts.append(f"<#{int(delivery_channel_id)}>")
    if note:
        parts.append(note)
    if not parts:
        return ""
    return "-# Kirim di: " + " \u2022 ".join(parts)


def build_challenge_content(number: int, status: str = "OPEN",
                            delivery_channel_id: int | None = None,
                            delivery_note: str | None = None) -> str:
    """Baris native untuk mode attachment (tanpa embed)."""
    lines = [
        f"**\u2726 CHALLANGES CAFE2_AN**",
        f"-# {status} \u2022 {number:02d}/{CHALLENGE_TOTAL}",
    ]
    delivery = build_delivery_line(delivery_channel_id, delivery_note)
    if delivery:
        lines.append(delivery)
    return "\n".join(lines)


def build_challenge_image_embed(number: int, image_name: str,
                                delivery_channel_id: int | None = None,
                                delivery_note: str | None = None,
                                status: str = "OPEN") -> discord.Embed:
    """Kartu challange mode embed: judul/status sama, konten dari PNG attachment."""
    desc_lines = [f"-# {status} \u2022 {number:02d}/{CHALLENGE_TOTAL}"]
    delivery = build_delivery_line(delivery_channel_id, delivery_note)
    if delivery:
        desc_lines.append(delivery)
    embed = discord.Embed(
        title="\u2726 CHALLANGES CAFE2_AN",
        description="\n".join(desc_lines),
        color=CHALLENGE_EMBED_COLOR,
    )
    embed.set_image(url=f"attachment://{image_name}")
    return embed


def _format_truncation_notice(truncated: dict | None) -> str:
    """Notifikasi admin untuk baris/tinggi yang dipangkas renderer."""
    if not truncated:
        return ""
    nama = {"lomba": "LOMBA", "hadiah": "HADIAH", "deadline": "DEADLINE", "height": "TINGGI"}
    potong = [nama[key] for key in ("lomba", "hadiah", "deadline", "height") if truncated.get(key)]
    if not potong:
        return ""
    return "Teks dipangkas: " + ", ".join(potong) + "."


def build_challenge_followup(code: str, number: int, notices: dict | None,
                             mode: str = "attachment") -> str:
    """Balasan ephemeral: sukses + notifikasi truncasi mode aktif."""
    pesan = f"Challenge **{code}** berhasil dikirim."
    notice = _format_truncation_notice((notices or {}).get(mode))
    if notice:
        pesan += "\n" + notice
    return pesan


# ------------------------------------------------------------------
# TUGAS 7B - Components V2 (satu pesan, tanpa content/embed)
# ------------------------------------------------------------------
def build_challenge_v2_texts(number: int, lomba: str, hadiah: str, deadline: str,
                             *, status: str = "OPEN",
                             delivery_channel_id: int | None = None,
                             delivery_note: str | None = None) -> list[str]:
    """Semua TextDisplay V2, urut persis sesuai spesifikasi 7B."""
    texts = [
        f"**✦ CHALLANGES {BOT_NAME}**\n-# {status} • {number:02d}/{CHALLENGE_TOTAL}",
        f"**{CHALLENGE_V2_LABEL_CHALLANGES}**\n{normalize_card_text(lomba)}",
        f"**{CHALLENGE_V2_LABEL_HADIAH}**\n{normalize_card_text(hadiah)}",
        f"**{CHALLENGE_V2_LABEL_DEADLINE}**\n{normalize_card_text(deadline)}",
    ]
    delivery = build_delivery_line(delivery_channel_id, delivery_note)
    if delivery:
        texts.append(delivery)
    return texts


def challenge_v2_text_total(number: int, lomba: str, hadiah: str, deadline: str,
                            *, status: str = "OPEN",
                            delivery_channel_id: int | None = None,
                            delivery_note: str | None = None) -> int:
    """Total karakter lintas TextDisplay (batas 4000, lihat 7A)."""
    return sum(len(t) for t in build_challenge_v2_texts(
        number, lomba, hadiah, deadline, status=status,
        delivery_channel_id=delivery_channel_id, delivery_note=delivery_note,
    ))


def validate_challenge_v2_text(number: int, lomba: str, hadiah: str,
                               deadline: str, *,
                               delivery_channel_id: int | None = None,
                               delivery_note: str | None = None) -> str:
    """Pesan error saat total teks melebihi batas; kosong bila aman."""
    total = challenge_v2_text_total(
        number, lomba, hadiah, deadline,
        delivery_channel_id=delivery_channel_id, delivery_note=delivery_note,
    )
    if total > CHALLENGE_V2_TEXT_LIMIT:
        return (
            f"Total teks terlalu panjang ({total} dari maks "
            f"{CHALLENGE_V2_TEXT_LIMIT} karakter)"
        )
    return ""


def challenge_poster_name(number: int, poster_path: str = "") -> str:
    """Nama lampiran poster V2: selalu poster-<nomor>.png (lihat 7B.2)."""
    # poster_path dipakai untuk memuat ulang view; ekstensi aslinya tidak
    # memengaruhi attachment:// karena lampiran V2 selalu dikirim sebagai PNG.
    return f"poster-{number}.png"


def _v2_poster_png(poster_bytes: bytes | None) -> bytes | None:
    """Pastikan lampiran bernama .png benar-benar PNG; alpha tidak dibuang."""
    if not poster_bytes:
        return None
    if poster_bytes[:8] == b"\x89PNG\r\n\x1a\n":
        return poster_bytes
    try:
        from PIL import Image as _Image

        buf = io.BytesIO()
        with _Image.open(io.BytesIO(poster_bytes)) as img:
            img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        return poster_bytes


class ChallengeJoinButton(discord.ui.Button):
    """TUGAS 7B - tombol Join permanen pada pesan challenge V2."""

    def __init__(self, guild_id: int, number: int, join_count: int = 0):
        super().__init__(
            label=f"{CHALLENGE_V2_JOIN_LABEL} ({join_count})",
            style=discord.ButtonStyle.primary,
            custom_id=f"{CHALLENGE_V2_JOIN_ID}:{guild_id}:{number}",
        )

    async def callback(self, interaction: discord.Interaction):
        await _change_challenge_joiners(interaction, self.view, +1)


class ChallengeLeaveButton(discord.ui.Button):
    """TUGAS 7B - tombol Keluar permanen pada pesan challenge V2."""

    def __init__(self, guild_id: int, number: int, join_count: int = 0):
        super().__init__(
            label=f"{CHALLENGE_V2_LEAVE_LABEL} ({join_count})",
            style=discord.ButtonStyle.secondary,
            custom_id=f"{CHALLENGE_V2_LEAVE_ID}:{guild_id}:{number}",
        )

    async def callback(self, interaction: discord.Interaction):
        await _change_challenge_joiners(interaction, self.view, -1)


def build_challenge_v2_view(number: int, lomba: str, hadiah: str, deadline: str,
                            *, guild_id: int = 0, status: str = "OPEN",
                            delivery_channel_id: int | None = None,
                            delivery_note: str | None = None,
                            poster_name: str = "", join_count: int = 0) -> discord.ui.LayoutView:
    """Rakit LayoutView dengan urutan komponen persis 1-8 dari spesifikasi 7B."""
    view = discord.ui.LayoutView(timeout=None)
    container = discord.ui.Container(accent_colour=discord.Colour(CHALLENGE_EMBED_COLOR))
    texts = build_challenge_v2_texts(
        number, lomba, hadiah, deadline, status=status,
        delivery_channel_id=delivery_channel_id, delivery_note=delivery_note,
    )

    # 1. judul + status
    container.add_item(discord.ui.TextDisplay(texts[0]))
    # 2. MediaGallery hanya bila ada poster
    if poster_name:
        container.add_item(
            discord.ui.MediaGallery(
                discord.MediaGalleryItem(f"attachment://{poster_name}")
            )
        )
    # 3. separator
    container.add_item(discord.ui.Separator())
    # 4-6. tiga bagian teks utuh (tanpa pemotongan)
    for text in texts[1:4]:
        container.add_item(discord.ui.TextDisplay(text))
    # 7. info pengiriman opsional
    if len(texts) > 4:
        container.add_item(discord.ui.Separator())
        container.add_item(discord.ui.TextDisplay(texts[4]))
    # 8. separator + ActionRow tombol
    container.add_item(discord.ui.Separator())
    container.add_item(discord.ui.ActionRow(
        ChallengeJoinButton(guild_id, number, join_count),
        ChallengeLeaveButton(guild_id, number, join_count),
    ))

    view.add_item(container)
    view.guild_id = guild_id
    view.number = number
    view.poster_name = poster_name
    view.join_count = join_count
    view.status = status
    return view


async def _change_challenge_joiners(interaction: discord.Interaction,
                                    view: discord.ui.LayoutView, delta: int) -> None:
    """Update counter/status, bangun ulang V2, edit pesan tanpa menyentuh attachment."""
    guild_id = getattr(view, "guild_id", None)
    number = getattr(view, "number", None)
    if guild_id is None or number is None:
        await interaction.response.send_message(
            "Tombol challenge tidak valid.", ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=True)
    row = get_challenge_row(guild_id, number)
    if row is None:
        await interaction.followup.send(
            "Challenge ini sudah tidak ditemukan di arsip.", ephemeral=True
        )
        return

    joiners = _challenge_joiners_from_row(row)
    uid = interaction.user.id
    if delta > 0:
        if len(joiners) >= CHALLENGE_TOTAL:
            await interaction.followup.send(
                f"Challenge sudah penuh ({CHALLENGE_TOTAL} peserta).", ephemeral=True
            )
            return
        if uid not in joiners:
            joiners.append(uid)
    elif uid in joiners:
        joiners.remove(uid)
    set_challenge_joiners(guild_id, number, joiners)

    status = "FULL" if len(joiners) >= CHALLENGE_TOTAL else "OPEN"
    new_view = build_challenge_v2_view(
        number,
        row.get("challenge_text") or "",
        row.get("reward_text") or "",
        row.get("deadline") or "",
        guild_id=guild_id,
        status=status,
        delivery_channel_id=row.get("delivery_channel_id"),
        delivery_note=row.get("delivery_note") or "",
        poster_name=challenge_poster_name(number, row.get("poster_path") or ""),
        join_count=len(joiners),
    )
    # edit(view=...) sengaja tanpa attachments/content/embed: lampiran lama tetap ada.
    await interaction.message.edit(view=new_view)
    kata = "bergabung" if delta > 0 else "keluar"
    await interaction.followup.send(
        f"Kamu {kata} challenge ini. Peserta: {len(joiners)}/{CHALLENGE_TOTAL}.",
        ephemeral=True,
    )


async def send_challenge_v2(channel, *, number: int, lomba: str, hadiah: str,
                            deadline: str, guild_id: int = 0,
                            poster_bytes: bytes | None = None,
                            delivery_channel_id: int | None = None,
                            delivery_note: str | None = None):
    """Kirim V2; bila gagal, log error lalu jatuh ke tampilan legacy."""
    poster_name = f"poster-{number}.png"
    png = _v2_poster_png(poster_bytes)
    try:
        view = build_challenge_v2_view(
            number, lomba, hadiah, deadline,
            guild_id=guild_id,
            delivery_channel_id=delivery_channel_id,
            delivery_note=delivery_note,
            poster_name=poster_name if png else "",
        )
        files = (
            [discord.File(io.BytesIO(png), filename=poster_name)] if png else []
        )
        posted = await channel.send(
            content=None,
            embed=None,
            files=files,
            view=view,
            allowed_mentions=discord.AllowedMentions.none(),
        )
        return posted, view, "v2"
    except (discord.HTTPException, AttributeError, TypeError, ValueError) as e:
        log.error(
            "Pengiriman challenge V2 %s gagal (%s: %s); jatuh ke tampilan legacy.",
            number, type(e).__name__, e, exc_info=True,
        )
        embed = build_challenge_embed(
            number, lomba, hadiah, deadline,
            poster_name=poster_name if png else "",
        )
        files = (
            [discord.File(io.BytesIO(png), filename=poster_name)] if png else []
        )
        posted = await channel.send(
            content=None,
            embed=embed,
            files=files,
            allowed_mentions=discord.AllowedMentions.none(),
        )
        return posted, None, "legacy"


class ChallengeModal(discord.ui.Modal, title="Buat challenge"):
    """F31 — pop-up isi challenge; lampiran jadi FileUpload di dalam modal."""

    def __init__(self, kirim_ke: discord.abc.GuildChannel | None = None,
                 catatan_kirim: str | None = None):
        super().__init__(timeout=900)
        self.delivery_channel_id = kirim_ke.id if kirim_ke is not None else None
        self.delivery_note = _normalize_delivery_note(catatan_kirim)

        def kotak(**kw):
            # Sama seperti F30: teks label ada di pembungkus Label.
            return discord.ui.TextInput(label=None, **kw)

        self.challangenya = kotak(
            placeholder="Tulis tantangan di sini. Boleh pakai @user / #channel.",
            style=discord.TextStyle.paragraph,
            max_length=2000,
            required=True,
        )
        self.hadiahnya = kotak(
            placeholder="Contoh: 300 EXP + 50 koin",
            style=discord.TextStyle.paragraph,
            max_length=1000,
            required=True,
        )
        self.deadline = kotak(
            placeholder="Contoh: 20 Des 2026, 23:59 WIB",
            style=discord.TextStyle.paragraph,
            max_length=120,
            required=True,
        )
        # discord.py 2.7 menyediakan FileUpload (tipe 19). Discord mewajibkannya
        # dibungkus Label, sama seperti Select gender di F30 (D33).
        self.lampiran = discord.ui.FileUpload(
            required=False, min_values=0, max_values=10
        )
        self.add_item(discord.ui.Label(text="Challangenya", component=self.challangenya))
        self.add_item(discord.ui.Label(text="Hadiahnya", component=self.hadiahnya))
        self.add_item(discord.ui.Label(text="Deadline", component=self.deadline))
        self.add_item(discord.ui.Label(
            text="Lampiran (opsional)",
            description="Bisa gambar atau file lain, maksimal 10 berkas.",
            component=self.lampiran,
        ))

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        challenge_text = normalize_card_text(self.challangenya.value)
        reward_text = normalize_card_text(self.hadiahnya.value)
        deadline = normalize_card_text(self.deadline.value or "")
        guild = interaction.guild
        channel = interaction.channel
        if guild is None or not isinstance(channel, discord.TextChannel):
            await interaction.followup.send(
                "Challenge hanya bisa dibuat di dalam channel server.", ephemeral=True
            )
            return

        nomor = next_challenge_number(guild.id)
        code = challenge_code(nomor)

        # TUGAS 7B - V2 tidak memotong teks; tolak submit bila total > 4000.
        if CHALLENGE_CARD_MODE == "v2" and CHALLENGE_CARD_IMAGE:
            terlalu_panjang = validate_challenge_v2_text(
                nomor, challenge_text, reward_text, deadline,
                delivery_channel_id=self.delivery_channel_id,
                delivery_note=self.delivery_note,
            )
            if terlalu_panjang:
                await interaction.followup.send(terlalu_panjang, ephemeral=True)
                return

        poster_bytes: bytes | None = None
        poster_ext = ".png"
        poster_index: int | None = None
        lampiran = list(self.lampiran.values)
        files: list[discord.File] = []
        for item in lampiran:
            try:
                file = await item.to_file()
            except Exception:
                log.warning("Gagal membaca lampiran challenge %s", code, exc_info=True)
                continue
            ext = Path(file.filename or "").suffix.lower()
            if poster_bytes is None and ext in EKSTENSI_GAMBAR_EMBED:
                try:
                    file.fp.seek(0)
                    poster_bytes = file.fp.read()
                    file.fp.seek(0)
                except Exception:
                    poster_bytes = None
                if poster_bytes is not None:
                    poster_ext = ext or ".png"
                    poster_index = len(files)
                    file.filename = f"poster{poster_ext}"
            files.append(file)

        if poster_bytes is not None and _normalize_poster_bytes is not None:
            norm = _normalize_poster_bytes(poster_bytes, poster_ext)
            if norm is not None:
                poster_bytes = norm.data
                poster_ext = norm.ext
                if poster_index is not None:
                    # Fallback legacy ikut memakai poster ternormalisasi.
                    files[poster_index] = discord.File(
                        io.BytesIO(norm.data), filename=f"poster{norm.ext}"
                    )
            else:
                log.warning("Poster challenge %s tidak valid; kartu dibuat tanpa poster.", code)
                poster_bytes = None

        attachment_url = ", ".join(item.url for item in lampiran)
        poster_path = ""

        # CHALLENGE_CARD_IMAGE=0 memaksa legacy; V2 tidak memakai card_renderer.
        active_mode = CHALLENGE_CARD_MODE if CHALLENGE_CARD_IMAGE else "legacy"
        use_image = (
            active_mode in {"attachment", "embed"}
            and _render_card is not None and CardData is not None
        )
        render_failed = False
        card_png: bytes | None = None
        notices: dict[str, dict] = {}
        card_name = f"challenge-{nomor}.png"

        if use_image:
            try:
                card_data = CardData(
                    lomba=challenge_text,
                    hadiah=reward_text,
                    deadline=deadline,
                    poster=poster_bytes,
                )
                result = await asyncio.to_thread(_render_card, card_data, profile=active_mode)
                card_png = result.png
                notices[active_mode] = result.truncated
            except Exception:
                render_failed = True
                log.error("Gagal render kartu challenge %s", code, exc_info=True)

            if poster_bytes and not render_failed:
                try:
                    POSTERS_DIR.mkdir(parents=True, exist_ok=True)
                    safe_ext = poster_ext if poster_ext in EKSTENSI_GAMBAR_EMBED else ".png"
                    poster_path = str((POSTERS_DIR / f"{nomor}{safe_ext}").resolve())
                    Path(poster_path).write_bytes(poster_bytes)
                except Exception:
                    poster_path = ""
                    log.warning("Gagal menyimpan poster lokal challenge %s", code, exc_info=True)

        posted = None
        if active_mode == "v2":
            # Satu pesan Components V2; fallback legacy ada di send_challenge_v2.
            try:
                posted, _v2_view, active_mode = await send_challenge_v2(
                    channel,
                    number=nomor,
                    lomba=challenge_text,
                    hadiah=reward_text,
                    deadline=deadline,
                    guild_id=guild.id,
                    poster_bytes=poster_bytes,
                    delivery_channel_id=self.delivery_channel_id,
                    delivery_note=self.delivery_note,
                )
            except (discord.Forbidden, discord.HTTPException) as e:
                log.error("Gagal mengirim challenge %s: %s", code, e)
                await interaction.followup.send(
                    "Challenge gagal dikirim. Cek izin bot (View/Send/Attach Files) di channel ini.",
                    ephemeral=True,
                )
                return

        if active_mode != "v2":
            send_content: str | None = None
            send_embed: discord.Embed | None = None
        if use_image and card_png and not render_failed:
            send_files = [discord.File(io.BytesIO(card_png), filename=card_name)]
            # Pertahankan lampiran non-gambar asli (jika ada) agar tidak hilang.
            for f in files:
                ext = Path(f.filename or "").suffix.lower()
                if ext not in EKSTENSI_GAMBAR_EMBED:
                    send_files.append(f)
            if active_mode == "attachment":
                # Mode bawaan: tanpa embed, kartu sebagai lampiran biasa.
                send_content = build_challenge_content(
                    nomor,
                    delivery_channel_id=self.delivery_channel_id,
                    delivery_note=self.delivery_note,
                )
                send_embed = None
            else:
                # Mode embed: satu embed + satu gambar kartu, tanpa lampiran kartu kedua.
                send_content = None
                send_embed = build_challenge_image_embed(
                    nomor,
                    card_name,
                    delivery_channel_id=self.delivery_channel_id,
                    delivery_note=self.delivery_note,
                )
        else:
            # legacy fallback (or toggle off / render failed)
            poster_name_legacy = next((f.filename for f in files if (Path(f.filename or '').suffix.lower() in EKSTENSI_GAMBAR_EMBED)), "")
            send_embed = build_challenge_embed(nomor, challenge_text, reward_text, deadline, poster_name=poster_name_legacy)
            send_content = None
            send_files = files

        if posted is None:
            try:
                posted = await channel.send(
                    content=send_content,
                    embed=send_embed,
                    files=send_files,
                    allowed_mentions=discord.AllowedMentions.none(),
                )
            except (discord.Forbidden, discord.HTTPException) as e:
                log.error("Gagal mengirim challenge %s: %s", code, e)
                await interaction.followup.send(
                    "Challenge gagal dikirim. Cek izin bot (View/Send/Attach Files) di channel ini.",
                    ephemeral=True,
                )
                return

        save_challenge(
            guild_id=guild.id,
            number=nomor,
            code=code,
            challenge_text=challenge_text,
            reward_text=reward_text,
            channel_id=channel.id,
            message_id=posted.id,
            created_by=interaction.user.id,
            attachment_url=attachment_url,
            deadline=deadline,
            poster_path=poster_path,
            delivery_channel_id=self.delivery_channel_id,
            delivery_note=self.delivery_note,
            layout_mode=active_mode,
        )
        await interaction.followup.send(
            build_challenge_followup(
                code,
                nomor,
                {} if (not use_image or render_failed) else notices,
                active_mode,
            ),
            ephemeral=True,
        )

class ChallengeWinnerSelect(discord.ui.UserSelect):
    """F31 — pilih pemenang, boleh lebih dari satu (maksimal 25)."""

    def __init__(self):
        super().__init__(
            placeholder="Pilih pemenang (bisa lebih dari 1)",
            min_values=1,
            max_values=25,
        )

    async def callback(self, interaction: discord.Interaction):
        self.view.winner_ids = [user.id for user in self.values]
        await interaction.response.defer()


class ChallengeConfirmButton(discord.ui.Button):
    """F31 — umumkan pemenang secara publik di channel challenge asal."""

    def __init__(self):
        super().__init__(label="Umumkan pemenang", style=discord.ButtonStyle.success)

    async def callback(self, interaction: discord.Interaction):
        view = self.view
        if view.done:
            await interaction.response.send_message(
                "Pemenang challenge ini sudah diumumkan.", ephemeral=True
            )
            return
        if view.selected is None:
            await interaction.response.send_message(
                "Pilih challenge dulu, ya.", ephemeral=True
            )
            return
        if not view.winner_ids:
            await interaction.response.send_message(
                "Pilih minimal satu pemenang, ya.", ephemeral=True
            )
            return

        item = view.selected
        guild = interaction.guild
        channel = guild.get_channel(item["channel_id"]) if guild else None
        if channel is None:
            try:
                channel = await interaction.client.fetch_channel(item["channel_id"])
            except (discord.HTTPException, discord.Forbidden, discord.NotFound):
                channel = None
        if channel is None:
            await interaction.response.send_message(
                "Channel asal challenge sudah tidak ada, jadi pengumuman dibatalkan.",
                ephemeral=True,
            )
            return

        isi = format_winner_announcement(
            view.winner_ids, item["challenge_text"], item["code"]
        )
        try:
            await channel.send(
                isi,
                allowed_mentions=discord.AllowedMentions(
                    users=True, roles=True, everyone=False
                ),
            )
        except (discord.Forbidden, discord.HTTPException) as e:
            log.warning("Gagal mengumumkan pemenang challenge %s: %s", item["code"], e)
            await interaction.response.send_message(
                f"Gagal mengirim pengumuman ke {channel.mention}. Periksa izin bot.",
                ephemeral=True,
            )
            return

        view.done = True
        tersimpan = set_challenge_winners(
            guild.id, item["number"], view.winner_ids
        ) if guild else False
        pesan = f"Pemenang **{item['code']}** sudah diumumkan di {channel.mention}."
        if not tersimpan:
            pesan += "\nPeringatan: pengumuman terkirim, tapi arsip DB gagal ditulis."
        await interaction.response.edit_message(content=pesan, view=None, embed=None)


class ChallengeWinnerView(discord.ui.View):
    """F31 — alur pemilihan pemenang, hanya untuk admin yang memanggil."""

    def __init__(self, owner_id: int, challenges: list[dict]):
        super().__init__(timeout=900)
        self.owner_id = owner_id
        self.selected = None
        self.winner_ids: list[int] = []
        self.done = False
        self.add_item(ChallengePickSelect(challenges))
        self.add_item(ChallengeWinnerSelect())
        self.add_item(ChallengeConfirmButton())

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "Hanya admin yang menjalankan command ini yang bisa memilih pemenang.",
                ephemeral=True,
            )
            return False
        return True

    async def on_error(self, interaction, error, item) -> None:
        log.exception("Error pada view pemenang challenge", exc_info=error)
        pesan = "Terjadi kesalahan. Coba lagi dengan `/challange-menang`."
        if interaction.response.is_done():
            await interaction.followup.send(pesan, ephemeral=True)
        else:
            await interaction.response.send_message(pesan, ephemeral=True)


class IntroductionModal(discord.ui.Modal, title="Buat perkenalan"):
    """Pop-up perkenalan: gender jadi dropdown wajib di dalam modal.

    discord.py >= 2.6 membungkus Select dengan ``discord.ui.Label`` (komponen
    tipe 18), jadi Select tidak lagi ditaruh di View terpisah. Kelima field
    memakai Label, sehingga batas 5 children modal tetap terpenuhi.
    """

    def __init__(self, channel: discord.TextChannel, member: discord.Member,
                 *, edit_origin: bool = False):
        super().__init__(timeout=900)
        self.channel = channel
        # True hanya untuk modal yang dibuka dari tombol wizard langkah 3.
        self.edit_origin = edit_origin

        def kotak(**kw):
            # Teks label ada di pembungkus, jadi TextInput memakai label=None
            return discord.ui.TextInput(label=None, **kw)

        self.gender = discord.ui.Select(
            placeholder="Pilih gender (wajib)",
            min_values=1,
            max_values=1,
            required=True,
            options=[
                discord.SelectOption(label="Lelaki", value="lelaki"),
                discord.SelectOption(label="Perempuan", value="perempuan"),
            ],
        )
        self.nama = kotak(
            placeholder="Nama yang ingin ditampilkan",
            max_length=50, required=True,
        )
        self.usia = kotak(
            placeholder="Angka saja, 1-100",
            max_length=3, required=True,
        )
        self.domisili = kotak(
            placeholder="Contoh: Jakarta (boleh kosong)",
            max_length=50, required=False,
        )
        self.hobi = kotak(
            placeholder="Contoh: Main game, ngobrol",
            max_length=150, style=discord.TextStyle.paragraph, required=False,
        )

        # Urutan add_item menentukan tampilan: gender paling atas, seperti kartu.
        self.add_item(discord.ui.Label(text="Gender", component=self.gender))
        self.add_item(discord.ui.Label(text="Nama", component=self.nama))
        self.add_item(discord.ui.Label(text="Usia", component=self.usia))
        self.add_item(discord.ui.Label(text="Domisili", component=self.domisili))
        self.add_item(discord.ui.Label(text="Hobi/minat", component=self.hobi))
        self.nama.default = member.display_name

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        channel = get_introduction_channel(guild)
        if channel is None or channel.id != self.channel.id:
            await interaction.response.send_message(
                "Channel perkenalan sudah berubah. Jalankan `/perkenalan` lagi, ya.",
                ephemeral=True,
            )
            return

        perms = channel.permissions_for(guild.me)
        if not (perms.view_channel and perms.send_messages):
            await interaction.response.send_message(
                f"Bot belum bisa mengirim pesan di {channel.mention}. "
                "Beri izin View Channel dan Send Messages, lalu coba lagi.",
                ephemeral=True,
            )
            return

        # Gender dropdown wajib dipilih (required=True sudah dicek Discord;
        # pengecekan ini jaga-jaga kalau payload kosong sampai ke on_submit).
        pilihan_gender = list(self.gender.values or [])
        if len(pilihan_gender) != 1 or pilihan_gender[0] not in ("lelaki", "perempuan"):
            await interaction.response.send_message(
                "Gender wajib dipilih, ya.", ephemeral=True
            )
            return
        gender = pilihan_gender[0].capitalize()

        # Usia wajib angka bulat 1-100 (TextInput tidak bisa membatasi huruf)
        usia = str(self.usia.value).strip()
        if not usia.isdigit() or not 1 <= int(usia) <= MAX_AGE:
            await interaction.response.send_message(
                "Usia harus angka antara 1 sampai 100.", ephemeral=True
            )
            return

        # Kirim + buat thread butuh dua panggilan API, jadi defer dulu
        await interaction.response.defer()

        async def kirim_balasan(teks: str) -> None:
            """Edit pesan wizard bila ada; kalau tidak, followup ephemeral."""
            if self.edit_origin:
                try:
                    # Ephemeral hanya bisa diedit lewat interaction token.
                    await interaction.edit_original_response(
                        content=teks, embed=None, view=None
                    )
                    return
                except (discord.Forbidden, discord.HTTPException) as e:
                    log.warning("Gagal mengedit pesan wizard perkenalan: %s", e)
            await interaction.followup.send(teks, ephemeral=True)

        data = {
            "nama": str(self.nama.value),
            "usia": usia,
            "domisili": str(self.domisili.value),
            "hobi": str(self.hobi.value),
            "gender": gender,
        }
        view = IntroductionLayout(interaction.user, data)
        try:
            posted = await channel.send(
                view=view,
                allowed_mentions=discord.AllowedMentions(
                    users=True, roles=False, everyone=False
                ),
            )
        except (discord.Forbidden, discord.HTTPException) as e:
            log.error("Gagal mengirim kartu perkenalan ke #%s: %s", channel.name, e)
            await kirim_balasan(
                "Gagal mengirim perkenalan. Cek izin bot di channel itu, lalu coba lagi."
            )
            return

        # Auto thread melekat pada kartu, langsung dibuat tanpa perintah tambahan
        nama = data["nama"].strip() or interaction.user.display_name
        thread_info = ""
        try:
            thread = await posted.create_thread(
                name=f"Kenalan sama {nama}",
                auto_archive_duration=10080,
            )
            view.set_thread(thread)
            thread_info = f" Thread obrolan: {thread.mention}."
        except (discord.Forbidden, discord.HTTPException) as e:
            # Kartu tetap sukses; Wave akan memberi pesan kalau thread tidak ada
            log.error("Gagal membuat thread perkenalan untuk pesan %s: %s", posted.id, e)

        # Simpan data perkenalan supaya tombol "Cari se-Domisili" bisa menggacha
        # kartu anggota lain yang domisilinya sama.
        try:
            save_introduction(
                guild.id, interaction.user.id, data,
                channel.id, posted.id, interaction.user.display_avatar.url,
            )
        except sqlite3.Error as e:
            log.error("Gagal menyimpan perkenalan user %s: %s", interaction.user.id, e)

        catatan = ""
        try:
            mark_introduction_done(interaction.user.id, guild.id)
        except sqlite3.Error as e:
            log.error("Gagal menandai perkenalan untuk user %s: %s", interaction.user.id, e)
            catatan = (
                " Catatan: status perkenalan gagal disimpan; hubungi pengurus "
                "kalau role Member belum muncul."
            )

        member_role_obj = discord.utils.get(guild.roles, name=MEMBER_ROLE_NAME)
        already_member = (
            member_role_obj is not None and member_role_obj in interaction.user.roles
        )

        # Verifikasi dulu, baru role umur/gender. Ini mencegah state buruk:
        # umur/gender sudah ada tapi Member gagal diberikan.
        verifikasi_note = ""
        role_member = member_role_obj if already_member else None
        if not already_member:
            try:
                verifikasi_note, role_member = await finish_verification(
                    interaction.user, guild
                )
            except Exception as e:
                log.exception("Gagal menyelesaikan verifikasi otomatis", exc_info=e)
                verifikasi_note = "Verifikasi otomatis gagal; hubungi pengurus CAFE2_AN."
                role_member = None
            if role_member is None:
                await kirim_balasan(
                    f"Perkenalanmu sudah terkirim ke {channel.mention}. "
                    f"[Lihat pesannya]({posted.jump_url}).{thread_info} "
                    f"{verifikasi_note}{catatan}"
                )
                return

        role_note = ""
        role_umur = None
        try:
            role_umur = await sync_age_role(guild, interaction.user, int(usia))
            if role_umur is not None:
                role_note = f" Role umur **{role_umur.name}** sudah diberikan."
            else:
                role_note = " Role umur belum bisa diberikan (cek izin bot)."
        except Exception as e:
            log.exception("Gagal memberi role umur setelah perkenalan", exc_info=e)
            role_note = " Role umur belum bisa diberikan."

        # Gender role langsung diberikan sesuai dropdown di modal perkenalan.
        gender_note = ""
        role_gender = None
        try:
            role_gender = await sync_gender_role(guild, interaction.user, gender)
            if role_gender is not None:
                gender_note = f" Role gender **{role_gender.name}** sudah diberikan."
            else:
                gender_note = " Role gender belum bisa diberikan (cek izin bot)."
        except Exception as e:
            log.exception("Gagal memberi role gender setelah perkenalan", exc_info=e)
            gender_note = " Role gender belum bisa diberikan."

        # Untuk member yang sudah terverifikasi, pastikan status Member tetap lengkap.
        if already_member:
            try:
                verifikasi_note, role_member = await finish_verification(
                    interaction.user, guild
                )
            except Exception as e:
                log.exception("Gagal memastikan verifikasi member", exc_info=e)
                verifikasi_note = "Gagal memastikan role Member; hubungi pengurus CAFE2_AN."
                role_member = discord.utils.get(guild.roles, name=MEMBER_ROLE_NAME)

        # Satu baris log untuk seluruh role onboarding, bukan empat entri terpisah.
        peran = [
            role.name
            for role in (role_umur, role_gender, role_member)
            if role is not None
        ]
        await send_log(
            guild,
            "✅ VERIFY",
            (
                f"{interaction.user} ({interaction.user.id})"
                + (f" · +{', +'.join(peran)}" if peran else "")
            ),
        )

        await kirim_balasan(
            f"Perkenalanmu sudah terkirim ke {channel.mention}. "
            f"[Lihat pesannya]({posted.jump_url}).{thread_info}{role_note}{gender_note}"
            f" {verifikasi_note}{catatan}".strip()
        )

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        log.exception("Error pada modal perkenalan", exc_info=error)
        if not interaction.response.is_done():
            await interaction.response.send_message(
                "Terjadi kesalahan saat menyimpan perkenalan. Coba lagi sebentar.",
                ephemeral=True,
            )


async def open_introduction(interaction: discord.Interaction, channel,
                            *, edit_origin: bool = False) -> None:
    """Buka pop-up perkenalan langsung (satu klik).

    Gender sudah berupa dropdown wajib di dalam modal lewat ``discord.ui.Label``,
    jadi tidak ada lagi view terpisah. Dipakai oleh `/perkenalan`, tombol hijau
    kartu, dan tombol wizard. ``edit_origin=True`` (wizard) membuat pesan
    langkah 3 di-edit menjadi balasan akhir, tanpa mengirim pesan baru.
    """
    await interaction.response.send_modal(
        IntroductionModal(channel, interaction.user, edit_origin=edit_origin)
    )


# ------------------------------------------------------------------
# F14–F19 — GUARD MODERASI
# ------------------------------------------------------------------
def moderation_guard(interaction: discord.Interaction, target) -> str | None:
    """Return alasan kalau target tidak boleh dimoderasi, None kalau boleh."""
    if target is None:
        return "Anggota tidak ditemukan."
    if target.id == interaction.user.id:
        return "Tidak bisa bertindak pada diri sendiri."
    if target.id == interaction.guild.owner_id:
        return "Tidak bisa bertindak pada owner server."
    if target.bot:
        return "Tidak bisa bertindak pada bot."
    if (
        not interaction.user.guild_permissions.administrator
        and interaction.user.top_role <= target.top_role
    ):
        return "Role kamu tidak lebih tinggi dari target."
    if interaction.guild.me.top_role <= target.top_role:
        return "Role bot tidak lebih tinggi dari target."
    return None


def is_admin_or_founder(interaction: discord.Interaction) -> bool:
    """F28 — administrator atau pemegang role ✦ Founder."""
    if interaction.user.guild_permissions.administrator:
        return True
    return any(role.name == FOUNDER_ROLE_NAME for role in interaction.user.roles)


async def log_mod_action(interaction: discord.Interaction, target, action: str,
                         reason: str, case_id: int, duration: int | None = None) -> None:
    """Tulis satu baris log (F26) untuk aksi moderasi manual."""
    detail = (
        f"#{case_id or '-'} {action} · {target} ({target.id}) · "
        f"oleh {interaction.user} ({interaction.user.id}) · {reason}"
    )
    if duration is not None:
        detail += f" · {duration}s"
    await send_log(interaction.guild, "⚖ MOD", detail)


# ------------------------------------------------------------------
# F20–F23 — AUTO MODERATION
# ------------------------------------------------------------------
def is_exempt_from_automod(member: discord.Member) -> bool:
    """Owner, bot, staff, dan pemegang izin moderasi tidak kena auto moderation."""
    if member.bot or member.id == member.guild.owner_id:
        return True
    role_names = {role.name for role in member.roles}
    if any(name in role_names for name in EXEMPT_ROLE_NAMES):
        return True
    perms = member.guild_permissions
    return (
        perms.administrator
        or perms.moderate_members
        or perms.kick_members
        or perms.ban_members
        or perms.manage_messages
    )


def count_mentions(message: discord.Message) -> int:
    content = message.content or ""
    return (
        len(message.mentions)
        + len(message.role_mentions)
        + content.count("@everyone")
        + content.count("@here")
    )


async def handle_auto_moderation(message: discord.Message) -> None:
    """F20–F23: hapus + timeout singkat saat terdeteksi pelanggaran."""
    guild = message.guild
    if guild is None or guild.id != GUILD_ID or not message.content:
        return
    member = message.author
    if not isinstance(member, discord.Member) or is_exempt_from_automod(member):
        return

    now = time.monotonic()

    # Anti-spam & anti-flood memakai jendela yang sama
    hits = SPAM_HITS.setdefault(member.id, [])
    hits[:] = [t for t in hits if now - t <= SPAM_WINDOW]
    hits.append(now)
    spam = len(hits) >= SPAM_LIMIT

    # Duplicate message detection
    key = (member.id, message.channel.id)
    previous = DUPLICATE_HITS.get(key)
    if previous and previous[0].strip() == message.content.strip() \
            and now - previous[2] <= DUPLICATE_WINDOW:
        streak = previous[1] + 1
    else:
        streak = 1
    DUPLICATE_HITS[key] = (message.content, streak, now)
    duplicate = streak >= DUPLICATE_LIMIT

    # Mention protection
    too_many_mentions = count_mentions(message) >= MENTION_LIMIT

    if not (spam or duplicate or too_many_mentions):
        return

    flags = []
    if spam:
        flags.append("anti-spam/flood")
    if duplicate:
        flags.append("duplicate")
    if too_many_mentions:
        flags.append("mention")
    reason = "CAFE2_AN: " + ", ".join(flags)
    bot_id = guild.me.id if guild.me else 0

    if message.channel.permissions_for(guild.me).manage_messages:
        try:
            # discord.py 2.7.1: Message.delete() tidak menerima reason
            await message.delete()
        except (discord.NotFound, discord.Forbidden, discord.HTTPException) as e:
            log.error("Auto moderation gagal menghapus pesan: %s", e)

    try:
        await member.timeout(timedelta(seconds=AUTO_TIMEOUT_SECONDS), reason=reason)
    except (discord.Forbidden, discord.HTTPException) as e:
        log.error("Auto moderation gagal memberi timeout ke %s: %s", member, e)

    try:
        await member.send(
            f"Pesan kamu di #{message.channel.name} terkena auto moderation "
            f"({', '.join(flags)}). Kamu di-timeout {AUTO_TIMEOUT_SECONDS} detik. "
            "Gunakan channel dengan bijak, ya."
        )
    except (discord.Forbidden, discord.HTTPException):
        log.info("DM auto moderation gagal untuk %s (DM tertutup).", member)

    case_id = save_mod_action(
        guild.id, bot_id, member.id, "AUTO_" + "+".join(flags), reason,
        AUTO_TIMEOUT_SECONDS,
    )
    await send_log(
        guild,
        "🛡 AUTO",
        (
            f"#{case_id or '-'} {','.join(flags)} · {member} ({member.id}) · "
            f"#{message.channel.name} · {truncate(message.content, 200)} · "
            f"hapus+timeout {AUTO_TIMEOUT_SECONDS}s"
        ),
    )


# ------------------------------------------------------------------
# F11 — AKSES CHANNEL SETELAH VERIFIKASI
# ------------------------------------------------------------------
def find_management_category(guild: discord.Guild):
    """Cari kategori ⬡ MANAGEMENT dengan dua kali fallback."""
    category = discord.utils.get(guild.categories, name=MANAGEMENT_CATEGORY_NAME)
    if category is None:
        category = discord.utils.get(guild.categories, name="MANAGEMENT")
    if category is None:
        category = next(
            (cat for cat in guild.categories if "MANAGEMENT" in cat.name.upper()), None
        )
    if category is None:
        log.warning("Kategori '%s' tidak ditemukan.", MANAGEMENT_CATEGORY_NAME)
    return category


def is_in_management(channel, category) -> bool:
    """Channel termasuk kategori MANAGEMENT (atau kategori itu sendiri)."""
    if category is None:
        return False
    return channel.id == category.id or getattr(channel, "category_id", None) == category.id


def verified_access_is_applied(guild: discord.Guild, member_role: discord.Role, category) -> bool:
    """Cek dari overwrite nyata supaya aman setelah bot restart."""
    if VERIFIED_ACCESS_SETTLED.get(guild.id):
        return True
    if category is not None and category.overwrites_for(member_role).view_channel is not False:
        return False
    for channel in guild.text_channels:
        if not is_in_management(channel, category):
            return channel.overwrites_for(member_role).view_channel is True
    return False


async def apply_verified_channel_access(
    guild: discord.Guild, member_role: discord.Role, force: bool = False
) -> str:
    """Buka semua channel untuk Member, kecuali kategori MANAGEMENT."""
    if member_role is None:
        return "role Member tidak ditemukan"
    if not guild.me.guild_permissions.manage_channels:
        log.error("Bot tidak punya izin Manage Channels untuk mengatur akses Member.")
        return "izin Manage Channels kurang"

    category = find_management_category(guild)

    if not force and verified_access_is_applied(guild, member_role, category):
        return "sudah diterapkan"

    opened = 0
    locked = 0
    failures = []

    for channel in guild.channels:
        try:
            channel_perms = channel.permissions_for(guild.me)
            if not channel_perms.manage_channels or not channel_perms.view_channel:
                failures.append(channel.name)
                continue

            # Baca overwrite lama supaya izin lain tidak ikut terhapus
            overwrite = channel.overwrites_for(member_role)
            in_management = is_in_management(channel, category)
            is_voice = isinstance(
                channel, (discord.CategoryChannel, discord.VoiceChannel, discord.StageChannel)
            )

            if in_management:
                overwrite.view_channel = False
                if is_voice:
                    overwrite.connect = False
                locked += 1
            else:
                overwrite.view_channel = True
                if is_voice:
                    overwrite.connect = True
                opened += 1

            await channel.set_permissions(
                member_role,
                overwrite=overwrite,
                reason="CAFE2_AN: akses Member setelah verifikasi",
            )
        except (discord.Forbidden, discord.HTTPException) as e:
            log.error("Gagal mengatur akses Member di '%s': %s", channel.name, e)
            failures.append(channel.name)

    if not failures:
        VERIFIED_ACCESS_SETTLED[guild.id] = True

    result = f"{opened} channel dibuka, {locked} dikunci"
    if failures:
        result += f", {len(failures)} gagal ({', '.join(failures[:5])})"
    log.info("Akses Member: %s", result)
    return result


async def apply_verified_access_background(
    guild: discord.Guild, member_role: discord.Role
) -> None:
    """Jalankan F11 di latar belakang setelah verifikasi selesai."""
    try:
        access_note = await apply_verified_channel_access(guild, member_role, force=True)
        log.info("Akses channel setelah verifikasi %s: %s", guild.id, access_note)
    except Exception as e:
        log.exception("Gagal mengatur akses channel setelah verifikasi", exc_info=e)


# ------------------------------------------------------------------
# ONBOARDING — VIEWS
# ------------------------------------------------------------------
class OwnedView(discord.ui.View):
    """View yang hanya bisa dipakai oleh pemilik alur onboarding."""

    def __init__(self, owner_id: int):
        super().__init__(timeout=900)
        self.owner_id = owner_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "Ini bukan alur onboarding milikmu. Tekan tombol **Mulai Verifikasi** "
                "atau gunakan `/verifikasi` untuk memulai sendiri.",
                ephemeral=True,
            )
            return False
        return True

    async def on_error(self, interaction, error, item) -> None:
        log.exception("Error pada verifikasi view", exc_info=error)
        message = "Terjadi kesalahan pada onboarding. Coba lagi dengan `/verifikasi`."
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)


def step_one_embed() -> discord.Embed:
    return make_embed(
        "✦ Langkah 1/2 — Lihat dulu",
        "Buka channel di bawah, lalu tekan **Lanjut ke perkenalan**.",
    )


def step_two_embed() -> discord.Embed:
    return make_embed(
        "✦ Langkah 2/2 — Perkenalan wajib",
        "Tekan **Buat perkenalan**, lalu isi pop-up (gender ada di dalamnya). "
        "Verifikasi selesai otomatis setelah perkenalan terkirim.",
    )


class IntroView(OwnedView):
    """Langkah 1 — Introduction & Explore."""

    def __init__(self, owner_id: int, guild: discord.Guild):
        super().__init__(owner_id)
        links = [
            (ABOUT_CHANNEL_KEYWORD, f"Tentang {BOT_NAME}"),
            (RULES_CHANNEL_KEYWORD, "Aturan"),
            (GUIDE_CHANNEL_KEYWORD, "Panduan"),
            (GENERAL_CHANNEL_KEYWORD, "Community Hub"),
        ]
        for keyword, label in links:
            channel = find_channel(guild, keyword)
            if channel:
                self.add_item(
                    discord.ui.Button(
                        style=discord.ButtonStyle.link, label=label, url=channel.jump_url
                    )
                )
            else:
                log.warning("Channel verifikasi '%s' tidak ditemukan.", keyword)

    @discord.ui.button(label="Lanjut ke perkenalan", style=discord.ButtonStyle.primary)
    async def next_step(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Langkah minat dihapus: tidak ada fitur yang memakai datanya.
        view = FinishView(self.owner_id, interaction.guild)
        await interaction.response.edit_message(embed=step_two_embed(), view=view)
        self.stop()


class FinishView(OwnedView):
    """Langkah 2 — Connection & Completion."""

    def __init__(self, owner_id: int, _guild: discord.Guild):
        # Tombol "Buka channel perkenalan" sengaja dihapus: member langsung
        # menekan "Buat perkenalan" yang membuka pop-up di tempat.
        super().__init__(owner_id)

    @discord.ui.button(
        label="Buat perkenalan",
        style=discord.ButtonStyle.primary,
        custom_id="cafe2an:introduction:create",
    )
    async def buat_perkenalan(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        channel = get_introduction_channel(interaction.guild)
        if channel is None:
            await interaction.response.send_message(
                "Channel perkenalan belum di-set. Minta admin menjalankan "
                "`/setintroduction` di channel perkenalan dulu, ya.",
                ephemeral=True,
            )
            return
        # Pesan langkah 3 nanti di-edit jadi balasan akhir, bukan pesan baru.
        await open_introduction(interaction, channel, edit_origin=True)


# ------------------------------------------------------------------
# ONBOARDING — LOGIKA
# ------------------------------------------------------------------
async def start_onboarding(interaction: discord.Interaction) -> None:
    guild = interaction.guild
    member = interaction.user

    if guild is None or guild.id != GUILD_ID or not isinstance(member, discord.Member):
        await interaction.response.send_message(
            "verifikasi hanya dapat dilakukan di server CAFE2_AN.", ephemeral=True
        )
        return

    if member.bot:
        await interaction.response.send_message(
            "verifikasi hanya untuk anggota komunitas.", ephemeral=True
        )
        return

    member_role = discord.utils.get(guild.roles, name=MEMBER_ROLE_NAME)
    if member_role is not None and member_role in member.roles:
        await interaction.response.send_message(
            "Kamu sudah menyelesaikan verifikasi dan menjadi Member CAFE2_AN. "
            "Selamat berkegiatan!",
            ephemeral=True,
        )
        return

    # Recovery: user sudah isi perkenalan/umur/gender tapi role Member hilang.
    # Lengkapi verifikasi tanpa memaksa isi ulang, supaya tidak ada state setengah jadi.
    if has_introduction_done(member.id):
        try:
            verifikasi_note, recovered_role = await finish_verification(member, guild)
        except Exception as e:
            log.exception("Recovery verifikasi gagal untuk %s", member.id, exc_info=e)
            verifikasi_note, recovered_role = (
                "Verifikasi otomatis gagal; hubungi pengurus CAFE2_AN.",
                None,
            )
        if recovered_role is not None:
            await interaction.response.send_message(
                f"{verifikasi_note} Aksesmu sudah dilengkapi.",
                ephemeral=True,
            )
            return
        log.warning(
            "Recovery verifikasi belum berhasil untuk %s: %s",
            member.id,
            verifikasi_note,
        )

    await interaction.response.send_message(
        embed=step_one_embed(),
        view=IntroView(member.id, guild),
        ephemeral=True,
    )


async def finish_verification(member: discord.Member, guild: discord.Guild):
    """Selesaikan verifikasi otomatis setelah perkenalan terkirim.

    Return (catatan_untuk_anggota, role_member). Tidak memakai interaction karena
    dipanggil dari modal yang sudah di-defer; balasan dikirim lewat followup.
    """
    member_role = discord.utils.get(guild.roles, name=MEMBER_ROLE_NAME)
    newcomer_role = discord.utils.get(guild.roles, name=NEWCOMER_ROLE_NAME)

    if member_role is None:
        log.error("Role '%s' tidak ditemukan.", MEMBER_ROLE_NAME)
        return (
            "Verifikasi belum selesai: role Member tidak ditemukan. "
            "Hubungi pengurus CAFE2_AN ya.",
            None,
        )

    me = guild.me
    missing_manage_roles = not (me and me.guild_permissions.manage_roles)
    role_too_high = bool(me and member_role >= me.top_role)
    if missing_manage_roles or role_too_high:
        reasons = []
        if me is None:
            reasons.append("data bot di server belum siap (guild.me kosong)")
        if missing_manage_roles and me is not None:
            reasons.append("bot tidak punya izin Manage Roles")
        if role_too_high:
            top = me.top_role
            reasons.append(
                f"role '{member_role.name}' (posisi {member_role.position}) "
                f"tidak boleh di atas/sama dengan role tertinggi bot "
                f"'{top.name}' (posisi {top.position})"
            )
        alasan = "; ".join(reasons)
        log.error("Bot tidak dapat memberi role '%s': %s", member_role.name, alasan)
        return (
            "Verifikasi belum selesai: bot belum bisa memberi role Member. "
            f"Detail: {alasan}. "
            "Minta admin cek: di Server Settings → Roles, role bot CAFE2_AN harus "
            "DI ATAS role Member, dan bot harus punya Manage Roles.",
            None,
        )

    try:
        if member_role not in member.roles:
            await member.add_roles(member_role, reason="CAFE2_AN: verifikasi selesai")
        if newcomer_role is not None and newcomer_role in member.roles:
            await member.remove_roles(newcomer_role, reason="CAFE2_AN: verifikasi selesai")
    except discord.Forbidden:
        log.error("Forbidden saat mengubah role verifikasi untuk %s.", member)
        return (
            "Verifikasi belum selesai: Discord menolak perubahan role (Forbidden). "
            "Biasanya role bot CAFE2_AN masih DI BAWAH role Member di Server Settings → Roles, "
            "atau bot tidak punya Manage Roles. Hubungi pengurus CAFE2_AN ya.",
            None,
        )
    except discord.HTTPException as e:
        log.error("Gagal mengubah role onboarding untuk %s: %s", member, e)
        return (
            "Verifikasi belum selesai: gangguan saat memberi role. Coba lagi sebentar.",
            None,
        )

    # F48 — setara tombol "Verify Member" bawaan Discord: flag BYPASSES_VERIFICATION.
    # Ini bukan role/badge; hanya menandai member sudah lewat verifikasi server.
    # Non-fatal: kalau izin/API gagal, role Member tetap diberikan dan verifikasi selesai.
    if not member.flags.bypasses_verification:
        try:
            await member.edit(
                bypass_verification=True,
                reason="CAFE2_AN: verifikasi selesai",
            )
            log.info("Flag Verify Member Discord disetel untuk %s.", member)
        except discord.Forbidden:
            log.warning(
                "Bot tidak punya izin menyetel Verify Member untuk %s "
                "(butuh Manage Guild / Manage Roles / Moderate+Kick+Ban).",
                member,
            )
        except discord.HTTPException as e:
            log.warning("Gagal menyetel Verify Member untuk %s: %s", member, e)

    # F11 — akses channel dijalankan di background. force=True tetap dipakai
    # supaya channel baru ikut ter-override, tetapi set_permissions() untuk
    # seluruh channel tidak menahan balasan verifikasi ke member.
    spawn_background(apply_verified_access_background(guild, member_role))

    log.info("verifikasi selesai otomatis: %s (ID: %s)", member, member.id)
    return (
        f"Verifikasi selesai — kamu sekarang **{member_role.name}**. "
        f"Selamat bergabung di CAFE2_AN!",
        member_role,
    )


# ------------------------------------------------------------------
# BOT
# ------------------------------------------------------------------
class SimpulBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True  # wajib untuk on_member_join
        intents.message_content = True  # F20–F23 & F25: baca isi pesan
        super().__init__(
            command_prefix=commands.when_mentioned,  # tidak dipakai; semua via slash
            intents=intents,
            help_command=None,
        )

    async def setup_hook(self):
        init_db()

        # Tombol onboarding tetap aktif setelah bot restart
        self.add_view(PersistentOnboardingLayout())

        # TUGAS 7B - daftar ulang tombol Join/Keluar pada challenge V2 lama.
        for row in get_v2_challenge_rows():
            number = int(row["number"])
            joiners = _challenge_joiners_from_row(row)
            status = "FULL" if len(joiners) >= CHALLENGE_TOTAL else "OPEN"
            self.add_view(build_challenge_v2_view(
                number,
                row.get("challenge_text") or "",
                row.get("reward_text") or "",
                row.get("deadline") or "",
                guild_id=int(row["guild_id"]),
                status=status,
                delivery_channel_id=row.get("delivery_channel_id"),
                delivery_note=row.get("delivery_note") or "",
                poster_name=challenge_poster_name(number, row.get("poster_path") or ""),
                join_count=len(joiners),
            ))

        # Daftarkan command ke guild CAFE2_AN lalu sinkronisasi.
        self.tree.copy_global_to(guild=GUILD_OBJECT)
        try:
            synced = await self.tree.sync(guild=GUILD_OBJECT)
            log.info("Slash command tersinkronisasi: %d command.", len(synced))
        except discord.Forbidden:
            log.error(
                "SYNC GAGAL (403 Missing Access). Bot tetap berjalan, tetapi slash command "
                "belum terdaftar. Penyebab umum: bot belum ada di server GUILD_ID ini, "
                "GUILD_ID salah, atau bot diundang tanpa scope 'applications.commands'. "
                "Lihat daftar server yang diakses bot pada log berikutnya."
            )
        except discord.HTTPException as e:
            log.error("Sync gagal: %s", e)

    async def on_ready(self):
        log.info("Login sebagai %s (ID: %s)", self.user, self.user.id)
        log.info("Server yang dapat diakses bot:")
        for g in self.guilds:
            marker = "  <-- GUILD_ID cocok" if g.id == GUILD_ID else ""
            log.info(" - %s (ID: %s)%s", g.name, g.id, marker)
        if not any(g.id == GUILD_ID for g in self.guilds):
            log.error(
                "Bot TIDAK berada di server dengan GUILD_ID=%s. "
                "Periksa GUILD_ID atau undang ulang bot.",
                GUILD_ID,
            )

        # Kirim DM notifikasi restart sekali per proses bot (bukan tiap reconnect).
        if getattr(self, "_restart_notify_sent", False):
            return
        self._restart_notify_sent = True
        if RESTART_NOTIFY_USER_ID is None:
            log.info("RESTART_NOTIFY_USER_ID belum diisi; DM restart dilewati.")
            return
        try:
            owner = await self.fetch_user(RESTART_NOTIFY_USER_ID)
            await owner.send(
                "✅ Bot CAFE2_AN sudah di-restart dan siap.\n"
                f"Silakan coba update terbaru — versi **{BOT_VERSION}**."
            )
            log.info("DM restart terkirim ke user %s (versi %s).", owner.id, BOT_VERSION)
        except discord.NotFound:
            log.error("DM restart gagal: user %s tidak ditemukan.", RESTART_NOTIFY_USER_ID)
        except discord.Forbidden:
            log.error(
                "DM restart gagal: user %s menutup DM / bot diblokir.",
                RESTART_NOTIFY_USER_ID,
            )
        except discord.HTTPException as e:
            log.warning("DM restart gagal ke %s: %s", RESTART_NOTIFY_USER_ID, e)

    async def on_message(self, message: discord.Message):
        # F10 — auto-kick di channel hasil /postwarningchat
        if await handle_autokick_channel(message):
            return
        # F20–F23 — auto moderation untuk pesan biasa
        await handle_auto_moderation(message)
        # Tetap proses command (prefix mention) seperti semula
        await self.process_commands(message)

    async def on_member_join(self, member: discord.Member):
        if member.guild.id != GUILD_ID:
            return
        if member.bot:
            return

        guild = member.guild
        log.info("Anggota baru: %s (ID: %s)", member, member.id)

        # F12/F13 — tracking + deteksi rejoin
        rejoin = has_left_before(guild.id, member.id)
        save_member_event(guild.id, member.id, str(member), "join", is_rejoin=rejoin)
        await send_log(
            guild,
            "👋 JOIN",
            (
                f"{member} ({member.id})"
                + (" · rejoin" if rejoin else "")
                + f" · total {guild.member_count}"
            ),
        )

        # 1. Role Newcomer otomatis
        role = discord.utils.get(guild.roles, name=NEWCOMER_ROLE_NAME)
        if role is None:
            log.error("Role '%s' tidak ditemukan.", NEWCOMER_ROLE_NAME)
        else:
            try:
                await member.add_roles(role, reason="CAFE2_AN: auto role Newcomer")
                log.info("Role '%s' diberikan ke %s.", role.name, member)
            except discord.Forbidden:
                log.error(
                    "Gagal memberi role '%s': pastikan bot punya Manage Roles dan "
                    "role bot berada DI ATAS role tersebut.",
                    role.name,
                )
            except discord.HTTPException as e:
                log.error("Gagal memberi role: %s", e)

        # 2. Welcome
        await send_welcome(member, guild)

    async def on_member_remove(self, member: discord.Member):
        """F12/F24 — anggota keluar/kick: catat jejak + log."""
        if member.guild.id != GUILD_ID or member.bot:
            return
        guild = member.guild
        save_member_event(guild.id, member.id, str(member), "leave")
        await send_log(
            guild,
            "👋 LEAVE",
            f"{member} ({member.id}) · total {guild.member_count}",
        )

    async def on_message_delete(self, message: discord.Message):
        """F25 — log pesan yang dihapus."""
        guild = getattr(message, "guild", None)
        if guild is None or guild.id != GUILD_ID or message.author.bot:
            return
        await send_log(
            guild,
            "🗑 DEL",
            (
                f"{message.author} ({message.author.id}) · "
                f"#{message.channel.name} · {truncate(message.content, 300)}"
            ),
        )

    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        """F25 — log pesan yang diedit (hanya bila isi teks berubah)."""
        guild = getattr(before, "guild", None)
        if guild is None or guild.id != GUILD_ID or before.author.bot:
            return
        if before.content == after.content:
            return
        await send_log(
            guild,
            "✏️ EDIT",
            (
                f"{before.author} ({before.author.id}) · #{before.channel.name} · "
                f"{truncate(before.content, 200)} → {truncate(after.content, 200)}"
            ),
        )

    async def on_member_update(self, before: discord.Member, after: discord.Member):
        """F27 — log perubahan role di luar onboarding.

        Role Newcomer/umur/gender/Member sudah tercatat di satu baris JOIN/VERIFY,
        jadi tidak dibuatkan empat entri terpisah lagi.
        """
        if after.guild.id != GUILD_ID or after.bot:
            return
        before_roles = {role.id for role in before.roles}
        after_roles = {role.id for role in after.roles}
        added = after_roles - before_roles
        removed = before_roles - after_roles
        if not added and not removed:
            return

        onboarding_ids = {role.id for role in get_age_roles(after.guild)}
        for name in (
            *(n for names in GENDER_ROLE_NAMES.values() for n in names),
            NEWCOMER_ROLE_NAME,
            MEMBER_ROLE_NAME,
        ):
            role = discord.utils.get(after.guild.roles, name=name)
            if role is not None:
                onboarding_ids.add(role.id)
        newcomer = discord.utils.get(after.guild.roles, name=NEWCOMER_ROLE_NAME)
        only_newcomer_removed = (
            {newcomer.id} if newcomer is not None else set()
        )
        if added <= onboarding_ids and removed <= only_newcomer_removed:
            return

        def names(ids):
            return ", ".join(
                role.name for role in after.guild.roles if role.id in ids
            ) or "—"

        await send_log(
            after.guild,
            "🎭 ROLE",
            (
                f"{after} ({after.id}) · +{names(added)}"
                + (f" · -{names(removed)}" if removed else "")
            ),
        )


bot = SimpulBot()


# ------------------------------------------------------------------
# F34/F35 — LINK SHORTENER & QR MAKER (port dari bot_komunitas.py)
# ------------------------------------------------------------------
def _link_valid(teks):
    """Terima hanya URL pendek yang bersih; tolak HTML / pesan error."""
    t = (teks or "").strip()
    if (
        t.startswith("http")
        and "<" not in t
        and " " not in t
        and "\n" not in t
        and len(t) < 300
    ):
        return t
    return None


async def _coba_layanan(endpoint, params):
    try:
        async with aiohttp.ClientSession(timeout=LINK_HTTP_TIMEOUT) as session:
            async with session.get(
                endpoint, params=params, headers=BROWSER_UA
            ) as response:
                return _link_valid(await response.text())
    except Exception:
        return None


async def pendekkan_link(url, alias=None):
    """Return (short_url or None, note) — urutan layanan sama seperti bot lama."""
    catatan = ""
    if alias:
        for endpoint, params in (
            ("https://da.gd/s", {"url": url, "shorturl": alias}),
            (
                "https://is.gd/create.php",
                {"format": "simple", "url": url, "shorturl": alias},
            ),
        ):
            hasil = await _coba_layanan(endpoint, params)
            if hasil:
                return hasil, ""
        catatan = (
            f"The custom name `{alias}` could not be used (it may already be taken), "
            "so here is a normal short link instead."
        )

    for endpoint, params in (
        ("https://da.gd/s", {"url": url}),
        ("https://tinyurl.com/api-create.php", {"url": url}),
        ("https://is.gd/create.php", {"format": "simple", "url": url}),
    ):
        hasil = await _coba_layanan(endpoint, params)
        if hasil:
            return hasil, catatan
    return None, catatan


def qr_embed(teks: str) -> discord.Embed:
    """Embed QR persis bot komunitas: blurple, tanpa deskripsi/footer."""
    embed = discord.Embed(title="QR Code", color=QR_EMBED_COLOR)
    embed.set_image(
        url="https://api.qrserver.com/v1/create-qr-code/?size=300x300&data="
        + quote(teks)
    )
    return embed


class LinkAnotherView(discord.ui.View):
    """Satu tombol primer seperti `tombol(("Shorten Another", …, "p"))`."""

    @discord.ui.button(
        label="Shorten Another", style=discord.ButtonStyle.primary
    )
    async def buka_modal(self, interaction: discord.Interaction, button):
        await interaction.response.send_modal(LinkShortenModal())


class LinkRetryView(discord.ui.View):
    """Satu tombol primer seperti `tombol(("Try Again", …, "p"))`."""

    @discord.ui.button(label="Try Again", style=discord.ButtonStyle.primary)
    async def buka_modal(self, interaction: discord.Interaction, button):
        await interaction.response.send_modal(LinkShortenModal())


class QrAgainView(discord.ui.View):
    """D50 — bar QR disederhanakan jadi satu tombol sekunder Make QR."""

    @discord.ui.button(label="Make QR", style=discord.ButtonStyle.secondary)
    async def buka_modal(self, interaction: discord.Interaction, button):
        await interaction.response.send_modal(QrModal())


class LinkShortenModal(discord.ui.Modal, title="Shorten Link"):
    def __init__(self):
        super().__init__(timeout=900)
        self.url = discord.ui.TextInput(
            label=None,
            placeholder="https://…",
            max_length=800,
            required=True,
        )
        self.alias = discord.ui.TextInput(
            label=None,
            placeholder="e.g. study_group (letters, numbers, _ ; 5-30)",
            max_length=30,
            required=False,
        )
        self.add_item(discord.ui.Label(text="Long URL", component=self.url))
        self.add_item(
            discord.ui.Label(text="Custom name (optional)", component=self.alias)
        )

    async def on_submit(self, interaction: discord.Interaction):
        url = str(self.url.value)
        p = urlparse(url)
        if p.scheme not in ("http", "https") or not p.hostname:
            await interaction.response.send_message(
                "The URL must start with http:// or https://", ephemeral=True
            )
            return

        alias = (str(self.alias.value or "").strip()) or None
        if alias and not ALIAS_RE.match(alias):
            await interaction.response.send_message(
                "Custom name must be 5-30 characters: only letters, numbers, "
                "and `_` (no spaces).",
                ephemeral=True,
            )
            return

        # Validasi ephemeral selesai; hasil sukses/gagal tetap publik seperti lama.
        await interaction.response.defer()
        hasil, catatan = await pendekkan_link(url, alias)
        if not hasil:
            await interaction.followup.send(
                "All link shortener services are unreachable right now. "
                "Please try again in a few minutes.",
                view=LinkRetryView(),
            )
            return

        teks = f"**Short link:** {hasil}"
        if catatan:
            teks += f"\n{catatan}"
        await interaction.followup.send(teks, view=LinkAnotherView())


class QrModal(discord.ui.Modal, title="Make QR"):
    def __init__(self):
        super().__init__(timeout=900)
        self.teks = discord.ui.TextInput(
            label=None, max_length=500, required=True
        )
        self.add_item(discord.ui.Label(text="Text or link", component=self.teks))

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            embed=qr_embed(str(self.teks.value)), view=QrAgainView()
        )


link_group = app_commands.Group(
    name="link",
    description="Shorten long URLs (custom name optional)",
    guild_only=True,
)
dev_group = app_commands.Group(
    name="dev",
    description="JSON, regex, base64, hash, QR (Manage Server only)",
    guild_only=True,
    default_permissions=discord.Permissions(manage_guild=True),
)


@link_group.command(
    name="shorten", description="Shorten a URL (optional custom name)"
)
async def link_shorten(interaction: discord.Interaction):
    await interaction.response.send_modal(LinkShortenModal())


@dev_group.command(name="qr", description="Make a QR code from text / link")
async def dev_qr(interaction: discord.Interaction):
    await interaction.response.send_modal(QrModal())


bot.tree.add_command(link_group)
bot.tree.add_command(dev_group)


# ------------------------------------------------------------------
# SLASH COMMANDS
# ------------------------------------------------------------------
@bot.tree.command(
    name="testwelcome",
    description="Uji tampilan welcome (khusus administrator).",
)
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.guild_only()
async def testwelcome(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)

    guild = interaction.guild
    member = interaction.user  # hanya simulasi, role Newcomer TIDAK diberikan

    channel = find_welcome_channel(guild)
    if channel is None:
        await interaction.followup.send(
            f"Channel `{WELCOME_CHANNEL_NAME}` tidak ditemukan.", ephemeral=True
        )
        return

    ok = await send_welcome(member, guild)
    if ok:
        await interaction.followup.send(
            f"Simulasi welcome terkirim ke {channel.mention}.", ephemeral=True
        )
    else:
        await interaction.followup.send(
            "Simulasi welcome gagal dikirim. Cek log di terminal untuk detailnya.",
            ephemeral=True,
        )


@bot.tree.command(
    name="verify",
    description="Mulai atau lanjutkan verifikasi CAFE2_AN.",
)
@app_commands.guild_only()
async def onboarding(interaction: discord.Interaction):
    await start_onboarding(interaction)


@bot.tree.command(
    name="profile",
    description="Perbesar dan lihat foto profil anggota.",
)
@app_commands.guild_only()
async def profile(
    interaction: discord.Interaction, member: discord.Member | None = None
):
    target = member or interaction.user
    await interaction.response.send_message(view=ProfileLayout(target))


# ------------------------------------------------------------------
# F30 — PERKENALAN
# ------------------------------------------------------------------
@bot.tree.command(
    name="setintroduction",
    description="Jadikan channel ini sebagai tempat perkenalan (admin).",
)
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.guild_only()
async def setintroduction(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)

    channel = interaction.channel
    if not isinstance(channel, discord.TextChannel):
        await interaction.followup.send(
            "Jalankan perintah ini di channel teks.", ephemeral=True
        )
        return

    # message_id = 0 karena channel perkenalan tidak menyimpan pesan pin
    save_bot_message(
        f"{INTRODUCTION_DB_PREFIX}{interaction.guild.id}", channel.id, 0
    )
    log.info(
        "Channel perkenalan untuk guild %s: #%s", interaction.guild.id, channel.name
    )
    await interaction.followup.send(
        f"Semua perkenalan sekarang dibuat di {channel.mention}. "
        "Jalankan di channel lain untuk memindahkannya.",
        ephemeral=True,
    )


@bot.tree.command(
    name="perkenalan",
    description="Buat perkenalan lewat pop-up.",
)
@app_commands.guild_only()
async def perkenalan(interaction: discord.Interaction):
    channel = get_introduction_channel(interaction.guild)
    if channel is None:
        await interaction.response.send_message(
            "Channel perkenalan belum di-set. Minta admin menjalankan "
            "`/setintroduction` di channel perkenalan dulu, ya.",
            ephemeral=True,
        )
        return

    await open_introduction(interaction, channel)


@bot.tree.command(
    name="postabout",
    description="Kirim atau perbarui pesan 'Mengenal CAFE2_AN' di channel yang dikonfigurasi (admin).",
)
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.guild_only()
async def postabout(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)

    channel = find_channel(interaction.guild, ABOUT_CHANNEL_KEYWORD)
    if channel is None:
        await interaction.followup.send(
            f"Channel dengan nama mengandung `{ABOUT_CHANNEL_KEYWORD}` tidak ditemukan.",
            ephemeral=True,
        )
        return

    result = await publish_about(channel)
    await interaction.followup.send(result, ephemeral=True)


@bot.tree.command(
    name="postrule",
    description="Kirim atau perbarui kartu Aturan CAFE2_AN di channel ini (admin).",
)
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.guild_only()
async def postrule(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)

    # F33 — channel tempat command dijalankan, tidak hard-coded.
    channel = interaction.channel
    if not isinstance(channel, discord.TextChannel):
        await interaction.followup.send(
            "Jalankan perintah ini di channel teks yang ingin diisi aturan.",
            ephemeral=True,
        )
        return

    result = await publish_rule(channel)
    await interaction.followup.send(result, ephemeral=True)


@bot.tree.command(
    name="postwarningchat",
    description="Pasang warning & jadikan channel ini sebagai channel auto-kick (admin).",
)
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.guild_only()
async def postwarningchat(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)

    # Channel tempat perintah dipanggil yang dipakai, bukan nama hard-coded
    channel = interaction.channel
    if not isinstance(channel, discord.TextChannel):
        await interaction.followup.send(
            "Jalankan perintah ini di channel teks yang ingin dijadikan "
            "channel auto-kick.",
            ephemeral=True,
        )
        return

    result = await publish_warning(channel)
    await interaction.followup.send(
        f"{result}\n\nChannel {channel.mention} sekarang menjadi channel auto-kick "
        "untuk server ini. Jalankan kembali di channel lain untuk memindahkannya.",
        ephemeral=True,
    )


# ------------------------------------------------------------------
# F24–F27 — KONFIGURASI CHANNEL LOG
# ------------------------------------------------------------------
@bot.tree.command(
    name="setlogchannel",
    description="Jadikan channel ini sebagai tujuan semua log bot (admin).",
)
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.guild_only()
async def setlogchannel(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)

    channel = interaction.channel
    if not isinstance(channel, discord.TextChannel):
        await interaction.followup.send(
            "Jalankan perintah ini di channel teks.", ephemeral=True
        )
        return

    # message_id = 0 karena log channel tidak menyimpan pesan pin
    save_bot_message(f"{LOG_DB_PREFIX}{interaction.guild.id}", channel.id, 0)
    log.info("Log channel untuk guild %s: #%s", interaction.guild.id, channel.name)
    await interaction.followup.send(
        f"Semua log sekarang dikirim ke {channel.mention}. "
        "Jalankan di channel lain untuk memindahkannya.",
        ephemeral=True,
    )


# ------------------------------------------------------------------
# F28/F31 — RESET DATA PERCOBAAN
# ------------------------------------------------------------------
@bot.tree.command(
    name="destroydata",
    description="Hapus data moderasi, tracking & challange (admin / ✦ Founder).",
)
@app_commands.guild_only()
async def destroydata(interaction: discord.Interaction):
    if not is_admin_or_founder(interaction):
        await interaction.response.send_message(
            f"Perintah ini hanya untuk administrator atau role `{FOUNDER_ROLE_NAME}`.",
            ephemeral=True,
        )
        return

    await interaction.response.defer(ephemeral=True)
    result = reset_moderation_data()
    if result is None:
        await interaction.followup.send(
            "Reset gagal. Tidak ada data yang dihapus; detail ada di log terminal.",
            ephemeral=True,
        )
        return

    # Flag anti moderation dari sesi percobaan ikut dibersihkan
    SPAM_HITS.clear()
    DUPLICATE_HITS.clear()

    cases, events, challenges = result
    await send_log(
        interaction.guild,
        "🧹 RESET",
        (
            f"oleh {interaction.user} ({interaction.user.id}) · "
            f"{cases} case, {events} event, {challenges} challange · ID mulai #1"
        ),
    )
    await interaction.followup.send(
        f"Data percobaan dihapus: {cases} catatan moderasi, {events} event join/leave, "
        f"dan {challenges} challange. case_id & event_id mulai dari #1, nomor challange "
        "mulai dari 1. Konfigurasi channel tetap ada.",
        ephemeral=True,
    )


# ------------------------------------------------------------------
# F14–F19 — COMMAND MODERASI
# ------------------------------------------------------------------
class PurgeConfirmView(discord.ui.View):
    """Konfirmasi purge saat jumlah pesan di atas ambang."""

    def __init__(self, channel, amount: int, actor_id: int):
        super().__init__(timeout=60)
        self.channel = channel
        self.amount = amount
        self.actor_id = actor_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.actor_id:
            await interaction.response.send_message(
                "Hanya pemanggil command yang bisa mengonfirmasi.", ephemeral=True
            )
            return False
        return True

    @discord.ui.button(label="Ya, hapus", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        deleted = await do_purge(
            interaction, self.channel, self.amount, "CAFE2_AN: purge massal"
        )
        await interaction.edit_original_response(content=f"{deleted} pesan dihapus.")
        self.stop()

    @discord.ui.button(label="Batal", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Purge dibatalkan.", ephemeral=True)
        self.stop()


async def do_purge(interaction: discord.Interaction, channel, amount: int,
                   reason: str) -> int:
    """Hapus pesan + catat case moderasi. Return jumlah pesan terhapus."""
    deleted = await channel.purge(limit=amount, reason=reason)
    case_id = save_mod_action(
        interaction.guild.id,
        interaction.user.id,
        interaction.user.id,
        "PURGE",
        f"{reason} ({len(deleted)} pesan di #{channel.name})",
    )
    await send_log(
        interaction.guild,
        "🧹 PURGE",
        (
            f"#{case_id or '-'} · #{channel.name} · {len(deleted)} pesan · "
            f"oleh {interaction.user} ({interaction.user.id})"
        ),
    )
    return len(deleted)


@bot.tree.command(name="warn", description="Beri peringatan tertulis ke anggota.")
@app_commands.describe(member="Anggota yang diberi peringatan", reason="Alasan")
@app_commands.guild_only()
@app_commands.checks.has_permissions(moderate_members=True)
async def warn(interaction: discord.Interaction, member: discord.Member,
               reason: str = "Tidak diberikan"):
    await interaction.response.defer(ephemeral=True)
    guard = moderation_guard(interaction, member)
    if guard:
        await interaction.followup.send(guard, ephemeral=True)
        return

    case_id = save_mod_action(
        interaction.guild.id, interaction.user.id, member.id, "WARN", reason
    )
    try:
        await member.send(f"Kamu mendapat peringatan dari server CAFE2_AN: **{reason}**.")
    except (discord.Forbidden, discord.HTTPException):
        log.info("DM warning gagal untuk %s.", member)
    await log_mod_action(interaction, member, "WARN", reason, case_id)
    await interaction.followup.send(
        f"Warning #{case_id or '—'} untuk {member.mention} tersimpan.", ephemeral=True
    )


@bot.tree.command(name="timeout", description="Berikan timeout sementara ke anggota.")
@app_commands.describe(
    member="Anggota yang di-timeout",
    minutes="Durasi menit (maksimal 40320 / 28 hari)",
    reason="Alasan",
)
@app_commands.guild_only()
@app_commands.checks.has_permissions(moderate_members=True)
async def timeout(interaction: discord.Interaction, member: discord.Member,
                  minutes: int, reason: str = "Tidak diberikan"):
    await interaction.response.defer(ephemeral=True)
    guard = moderation_guard(interaction, member)
    if guard:
        await interaction.followup.send(guard, ephemeral=True)
        return
    if not 1 <= minutes <= 40320:
        await interaction.followup.send(
            "Durasi harus antara 1 sampai 40320 menit (28 hari).", ephemeral=True
        )
        return

    seconds = minutes * 60
    try:
        await member.timeout(timedelta(seconds=seconds), reason=reason)
    except (discord.Forbidden, discord.HTTPException) as e:
        await interaction.followup.send(f"Gagal memberi timeout: {e}", ephemeral=True)
        return

    case_id = save_mod_action(
        interaction.guild.id, interaction.user.id, member.id, "TIMEOUT", reason, seconds
    )
    await log_mod_action(interaction, member, "TIMEOUT", reason, case_id, seconds)
    await interaction.followup.send(
        f"{member.mention} di-timeout {minutes} menit (case #{case_id or '—'}).",
        ephemeral=True,
    )


@bot.tree.command(name="untimeout", description="Cabut timeout anggota.")
@app_commands.describe(member="Anggota yang dicabut timeout-nya", reason="Alasan")
@app_commands.guild_only()
@app_commands.checks.has_permissions(moderate_members=True)
async def untimeout(interaction: discord.Interaction, member: discord.Member,
                    reason: str = "Tidak diberikan"):
    await interaction.response.defer(ephemeral=True)
    guard = moderation_guard(interaction, member)
    if guard:
        await interaction.followup.send(guard, ephemeral=True)
        return
    try:
        await member.timeout(None, reason=reason)
    except (discord.Forbidden, discord.HTTPException) as e:
        await interaction.followup.send(f"Gagal mencabut timeout: {e}", ephemeral=True)
        return

    case_id = save_mod_action(
        interaction.guild.id, interaction.user.id, member.id, "UNTIMEOUT", reason
    )
    await log_mod_action(interaction, member, "UNTIMEOUT", reason, case_id)
    await interaction.followup.send(
        f"Timeout {member.mention} dicabut (case #{case_id or '—'}).", ephemeral=True
    )


@bot.tree.command(name="kick", description="Keluarkan anggota dari server.")
@app_commands.describe(member="Anggota yang dikeluarkan", reason="Alasan")
@app_commands.guild_only()
@app_commands.checks.has_permissions(kick_members=True)
async def kick(interaction: discord.Interaction, member: discord.Member,
               reason: str = "Tidak diberikan"):
    await interaction.response.defer(ephemeral=True)
    guard = moderation_guard(interaction, member)
    if guard:
        await interaction.followup.send(guard, ephemeral=True)
        return
    try:
        await member.kick(reason=reason)
    except (discord.Forbidden, discord.HTTPException) as e:
        await interaction.followup.send(f"Gagal meng-kick: {e}", ephemeral=True)
        return

    case_id = save_mod_action(
        interaction.guild.id, interaction.user.id, member.id, "KICK", reason
    )
    await log_mod_action(interaction, member, "KICK", reason, case_id)
    await interaction.followup.send(
        f"{member} ter-kick (case #{case_id or '—'}).", ephemeral=True
    )


@bot.tree.command(name="ban", description="Ban anggota dari server.")
@app_commands.describe(
    member="Anggota yang di-ban",
    reason="Alasan",
    delete_days="Hapus pesan lama 0–7 hari",
)
@app_commands.guild_only()
@app_commands.checks.has_permissions(ban_members=True)
async def ban(interaction: discord.Interaction, member: discord.Member,
              reason: str = "Tidak diberikan", delete_days: int = 0):
    await interaction.response.defer(ephemeral=True)
    guard = moderation_guard(interaction, member)
    if guard:
        await interaction.followup.send(guard, ephemeral=True)
        return
    if not 0 <= delete_days <= 7:
        await interaction.followup.send(
            "delete_days harus antara 0 sampai 7.", ephemeral=True
        )
        return
    try:
        await member.ban(delete_message_days=delete_days, reason=reason)
    except (discord.Forbidden, discord.HTTPException) as e:
        await interaction.followup.send(f"Gagal mem-ban: {e}", ephemeral=True)
        return

    case_id = save_mod_action(
        interaction.guild.id, interaction.user.id, member.id, "BAN", reason
    )
    await log_mod_action(interaction, member, "BAN", reason, case_id)
    await interaction.followup.send(
        f"{member} ter-ban (case #{case_id or '—'}).", ephemeral=True
    )


@bot.tree.command(name="unban", description="Cabut ban berdasarkan ID user.")
@app_commands.describe(user_id="ID user yang akan di-unban", reason="Alasan")
@app_commands.guild_only()
@app_commands.checks.has_permissions(ban_members=True)
async def unban(interaction: discord.Interaction, user_id: str,
                reason: str = "Tidak diberikan"):
    await interaction.response.defer(ephemeral=True)
    if not user_id.strip().isdigit():
        await interaction.followup.send("ID user harus berupa angka.", ephemeral=True)
        return
    target_id = int(user_id.strip())
    try:
        await interaction.guild.unban(discord.Object(id=target_id), reason=reason)
    except discord.NotFound:
        await interaction.followup.send(
            "User itu tidak sedang di-ban di server ini.", ephemeral=True
        )
        return
    except (discord.Forbidden, discord.HTTPException) as e:
        await interaction.followup.send(f"Gagal meng-unban: {e}", ephemeral=True)
        return

    case_id = save_mod_action(
        interaction.guild.id, interaction.user.id, target_id, "UNBAN", reason
    )
    await send_log(
        interaction.guild,
        "⚖ MOD",
        (
            f"#{case_id or '-'} UNBAN · {target_id} · "
            f"oleh {interaction.user} ({interaction.user.id}) · {reason}"
        ),
    )
    await interaction.followup.send(
        f"User {target_id} sudah di-unban (case #{case_id or '—'}).", ephemeral=True
    )


@bot.tree.command(name="history", description="Lihat riwayat moderasi sebuah anggota.")
@app_commands.describe(member="Anggota yang dilihat riwayatnya")
@app_commands.guild_only()
@app_commands.checks.has_permissions(moderate_members=True)
async def history(interaction: discord.Interaction, member: discord.Member):
    await interaction.response.defer(ephemeral=True)
    rows = get_mod_history(interaction.guild.id, member.id)
    if not rows:
        await interaction.followup.send(
            f"Tidak ada catatan moderasi untuk {member}.", ephemeral=True
        )
        return

    lines = [f"**Riwayat moderasi {member}** ({len(rows)} entri terakhir)"]
    for case_id, actor_id, action, reason, duration, timestamp in rows:
        extra = f" · {duration}s" if duration else ""
        lines.append(
            f"`#{case_id}` **{action}**{extra} — {reason} · {timestamp[:19]}"
        )
    await interaction.followup.send("\n".join(lines)[:1900], ephemeral=True)


@bot.tree.command(name="purge", description="Hapus sejumlah pesan terbaru di channel ini.")
@app_commands.describe(amount="Jumlah pesan (maksimal 100)")
@app_commands.guild_only()
@app_commands.checks.has_permissions(manage_messages=True)
async def purge(interaction: discord.Interaction, amount: int):
    await interaction.response.defer(ephemeral=True)
    if not 1 <= amount <= 100:
        await interaction.followup.send(
            "Jumlah harus antara 1 sampai 100.", ephemeral=True
        )
        return

    channel = interaction.channel
    if not isinstance(channel, discord.TextChannel):
        await interaction.followup.send(
            "Command ini hanya untuk channel teks.", ephemeral=True
        )
        return

    if amount > PURGE_CONFIRM_THRESHOLD:
        view = PurgeConfirmView(channel, amount, interaction.user.id)
        await interaction.followup.send(
            f"Yakin ingin menghapus **{amount}** pesan terbaru di {channel.mention}?",
            ephemeral=True,
            view=view,
        )
        return

    deleted = await do_purge(interaction, channel, amount, "CAFE2_AN: purge")
    await interaction.followup.send(f"{deleted} pesan dihapus.", ephemeral=True)


# ------------------------------------------------------------------
# F31 — CHALLENGE (slash commands, admin only)
# ------------------------------------------------------------------
@bot.tree.command(
    name="challange",
    description="Buat challenge baru lewat pop-up (admin).",
)
@app_commands.describe(
    kirim_ke="Channel tujuan pengiriman (opsional).",
    catatan_kirim="Catatan singkat pengiriman (opsional, maks 100 karakter).",
)
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.guild_only()
async def challange(
    interaction: discord.Interaction,
    kirim_ke: discord.abc.GuildChannel | None = None,
    catatan_kirim: str | None = None,
):
    channel = interaction.channel
    if not isinstance(channel, discord.TextChannel):
        await interaction.response.send_message(
            "Jalankan `/challange` di channel teks.", ephemeral=True
        )
        return

    perms = channel.permissions_for(interaction.guild.me)
    if not (perms.view_channel and perms.send_messages):
        await interaction.response.send_message(
            f"Bot belum bisa mengirim pesan di {channel.mention}. "
            "Beri izin View Channel dan Send Messages, lalu coba lagi.",
            ephemeral=True,
        )
        return

    # Sejak discord.py 2.7, file diunggah langsung lewat FileUpload di modal.
    await interaction.response.send_modal(
        ChallengeModal(kirim_ke=kirim_ke, catatan_kirim=catatan_kirim)
    )


@bot.tree.command(
    name="challange-menang",
    description="Pilih pemenang challenge, bisa lebih dari satu (admin).",
)
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.guild_only()
async def challange_menang(interaction: discord.Interaction):
    daftar = get_challenges(interaction.guild.id)
    if not daftar:
        await interaction.response.send_message(
            "Belum ada challenge. Buat dulu dengan `/challange`.", ephemeral=True
        )
        return

    view = ChallengeWinnerView(interaction.user.id, daftar)
    await interaction.response.send_message(
        "Pilih challenge, lalu pilih pemenangnya (bisa lebih dari satu).",
        view=view,
        ephemeral=True,
    )


@bot.tree.error
async def on_app_command_error(
    interaction: discord.Interaction, error: app_commands.AppCommandError
):
    if isinstance(error, app_commands.MissingPermissions):
        daftar = ", ".join(error.missing_permissions) or "izin tertentu"
        message = f"Kamu tidak punya izin: {daftar}."
    else:
        log.exception("Error pada slash command", exc_info=error)
        message = "Terjadi kesalahan saat menjalankan command. Sudah dicatat di log."

    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)


# ------------------------------------------------------------------
# JALANKAN
# ------------------------------------------------------------------
if __name__ == "__main__":
    try:
        bot.run(TOKEN, log_handler=None)
    except discord.LoginFailure:
        log.critical("Token tidak valid. Periksa DISCORD_TOKEN di .env.")
    except discord.PrivilegedIntentsRequired:
        log.critical(
            "Server Members Intent belum diaktifkan di Discord Developer Portal "
            "(Bot > Privileged Gateway Intents)."
        )

"""Prototipe Components V2 untuk data ``kasus_ramai`` (TUGAS 7A).

Tanpa jaringan, tanpa token, tanpa mengimpor ``main.py`` (yang menyalakan bot).
Membangun satu ``discord.ui.LayoutView``, lalu mencetak:
  - pohon komponen (jenis + isi tiap komponen),
  - jumlah komponen (top-level dan total termasuk turunan),
  - total panjang teks (``LayoutView.content_length()``).

Struktur mengikuti urutan yang direncanakan TUGAS 7B. Tombol di repo saat ini
BELUM ADA pada pesan challenge, jadi ActionRow di sini memakai tombol placeholder
yang dinonaktifkan -- bukan klaim bahwa tombol itu sudah ada di bot.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import discord

try:  # konsol Windows memakai cp1252 secara default
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SCRIPTS))

from render_card_demo import SCENARIOS  # noqa: E402

# Warna aksen dibaca dari main.py sebagai teks, tanpa mengeksekusi modul bot.
_SUMBER = (ROOT / "main.py").read_text(encoding="utf-8")
_COCOK = re.search(r"^CHALLENGE_EMBED_COLOR\s*=\s*(0x[0-9A-Fa-f]+)", _SUMBER, re.M)
ACCENT = int(_COCOK.group(1), 16) if _COCOK else 0xECDCC8

NAMA = "CAFE2_AN"
STATUS = "OPEN"
NOMOR = 35
TOTAL = 50
POSTER_NAME = f"poster-{NOMOR}.png"

# Label/judul prototype; di 7B akan dipindah ke satu tempat di main.py.
TEKS_HEADER = f"**✦ CHALLANGES {NAMA}**\n-# {STATUS} • {NOMOR:02d}/{TOTAL}"
TEKS_LOMBA_LABEL = "**CHALLANGES**"
TEKS_HADIAH_LABEL = "**HADIAH**"
TEKS_DEADLINE_LABEL = "**DEADLINE**"


def _delivery_line(channel_id: int | None, catatan: str | None) -> str:
    catatan = (catatan or "").replace("\r", " ").replace("\n", " ").strip()
    parts = []
    if channel_id:
        parts.append(f"<#{int(channel_id)}>")
    if catatan:
        parts.append(catatan)
    return "-# Kirim di: " + " • ".join(parts) if parts else ""


def build_v2_view(data, *, with_poster: bool = True,
                  delivery_channel_id: int | None = 987654321098765432,
                  delivery_note: str | None = "cek #general") -> discord.ui.LayoutView:
    """Susun LayoutView sesuai urutan 7B untuk satu CardData."""
    view = discord.ui.LayoutView(timeout=None)
    container = discord.ui.Container(accent_colour=discord.Colour(ACCENT))

    # 1. judul + status
    container.add_item(discord.ui.TextDisplay(TEKS_HEADER))

    # 2. MediaGallery hanya bila ada poster
    if with_poster and data.poster:
        container.add_item(
            discord.ui.MediaGallery(
                discord.MediaGalleryItem(f"attachment://{POSTER_NAME}")
            )
        )

    # 3. separator
    container.add_item(discord.ui.Separator())

    # 4-6. tiga bagian teks utuh (tanpa pemotongan)
    container.add_item(discord.ui.TextDisplay(f"{TEKS_LOMBA_LABEL}\n{data.lomba}"))
    container.add_item(discord.ui.TextDisplay(f"{TEKS_HADIAH_LABEL}\n{data.hadiah}"))
    container.add_item(discord.ui.TextDisplay(f"{TEKS_DEADLINE_LABEL}\n{data.deadline}"))

    # 7. info pengiriman opsional
    kirim = _delivery_line(delivery_channel_id, delivery_note)
    if kirim:
        container.add_item(discord.ui.Separator())
        container.add_item(discord.ui.TextDisplay(kirim))

    # 8. separator + ActionRow tombol
    container.add_item(discord.ui.Separator())
    container.add_item(
        discord.ui.ActionRow(
            discord.ui.Button(
                label="(tombol challenge belum ada di repo)",
                style=discord.ButtonStyle.secondary,
                custom_id="cafe2an:challenge:prototype",
                disabled=True,
            )
        )
    )

    view.add_item(container)
    return view


def _ringkas(item) -> str:
    t = getattr(item, "type", None)
    nama = getattr(t, "name", type(item).__name__)
    if isinstance(item, discord.ui.TextDisplay):
        return f"{nama} content={item.content!r}"
    if isinstance(item, discord.ui.MediaGallery):
        media = [getattr(getattr(g, "media", None), "url", None) for g in item.items]
        return f"{nama} media={media!r}"
    if isinstance(item, discord.ui.Button):
        return f"{nama} label={item.label!r} custom_id={item.custom_id!r} disabled={item.disabled}"
    if isinstance(item, discord.ui.Container):
        return f"{nama} accent_colour=#{int(item.accent_colour):06X}"
    return nama


def cetak_pohon(item, tingkat: int = 0) -> None:
    print("  " * tingkat + "- " + _ringkas(item))
    children = getattr(item, "children", ())
    for child in children:
        cetak_pohon(child, tingkat + 1)


def main() -> None:
    data = next(item for name, item, _ in SCENARIOS if name == "kasus_ramai")

    print("=== TUGAS 7A: prototipe LayoutView (kasus_ramai) ===")
    print(f"discord.py={discord.__version__} accent=#{ACCENT:06X} poster={POSTER_NAME}")
    view = build_v2_view(data)

    print("\n--- pohon komponen ---")
    for child in view.children:
        cetak_pohon(child)

    total = sum(1 for _ in view.walk_children())
    print("\n--- metrik ---")
    print(f"komponen top-level: {len(view.children)}")
    print(f"total komponen (termasuk turunan): {total}")
    print(f"view._total_children: {view._total_children}")
    print(f"total panjang teks (content_length): {view.content_length()} / 4000")
    print(f"batas komponen LayoutView: 40")
    print(f"is_persistent(): {view.is_persistent()}")

    # Verifikasi tanpa jaringan bahwa LayoutView bisa didaftarkan permanen.
    klien = discord.Client(intents=discord.Intents.default())
    try:
        klien.add_view(view)
        print("Client.add_view(LayoutView): OK")
    except Exception as e:
        print(f"Client.add_view(LayoutView): GAGAL {type(e).__name__}: {e}")

    # Polymorfisme payload mentah (tanpa HTTP) untuk memastikan referensi attachment.
    payload = view.to_components()
    print(f"to_components(): {len(payload)} komponen top-level, payload valid")


if __name__ == "__main__":
    main()

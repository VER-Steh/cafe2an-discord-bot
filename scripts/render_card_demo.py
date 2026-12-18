"""Hasilkan pratinjau kartu challenge TUGAS 6A.

Untuk TIAP skenario dan TIAP profil (embed, attachment) tulis:
  preview/<skenario>_<profil>_on_dark.png  : 3 salinan di atas #1E1F22/#2B2D31/#313338
  preview/<skenario>_<profil>_1x.png       : diperkecil LANCZOS ke lebar W px di atas #2B2D31

Cetak per kombinasi: langkah, ukuran font, poster_h, poster_mode, height, truncated.
"""

from __future__ import annotations

import sys
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from card_renderer import (  # noqa: E402
    CARD_PROFILES,
    FONT_STEPS,
    OUTPUT_SCALE,
    CardData,
    render_card,
)

PREVIEW = ROOT / "preview"
PREVIEW.mkdir(exist_ok=True)

DARKS = ["#1E1F22", "#2B2D31", "#313338"]
GAP = 20
ONE_X_BG = "#2B2D31"


def _png(img: Image.Image) -> bytes:
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _flat_poster(color: str, size=(640, 250)) -> bytes:
    return _png(Image.new("RGB", size, color))


def _transparent_poster() -> bytes:
    img = Image.new("RGBA", (600, 300), (0, 0, 0, 0))
    px = img.load()
    cx, cy = 300, 150
    for y in range(300):
        for x in range(600):
            if ((x - cx) / 210) ** 2 + ((y - cy) / 110) ** 2 <= 1:
                px[x, y] = (138, 138, 138, 255)
            elif (x // 40 + y // 40) % 2 == 0:
                px[x, y] = (255, 255, 255, 0)
            else:
                px[x, y] = (0, 0, 0, 0)
    return _png(img)


def _contoh_poster() -> bytes:
    # poster sintetis opak 1200x390 #3A3A3A + persegi panjang #E8DCC8 di tengah
    img = Image.new("RGB", (1200, 390), (0x3A, 0x3A, 0x3A))
    ImageDraw.Draw(img).rectangle((300, 110, 900, 280), fill=(0xE8, 0xDC, 0xC8))
    return _png(img)


SCENARIOS = [
    (
        "demo",
        CardData("[Deskripsi singkat tantangan]", "[Hadiah yang disediakan]", "[Tanggal dan waktu]"),
        True,
    ),
    (
        "tanpa_poster",
        CardData("Challenge singkat", "Voucher 50K", "31 Des 2026, 23:59"),
        False,
    ),
    (
        "poster_transparan",
        CardData("Challenge transparan", "Merch eksklusif", "31 Des 2026", _transparent_poster()),
        False,
    ),
    (
        "ramai",
        CardData(
            "Kirim tiga foto kafe\nSertakan cerita singkat\nTag satu teman\nUpload di thread",
            "Voucher 50K\nMerch tote bag\nBadge komunitas",
            "31 Des 2026, 23:59 WIB\nKumpul di #fotpic",
            _flat_poster("#5A4A40"),
        ),
        False,
    ),
    (
        "sangat_panjang",
        CardData("word " * 150, "prize " * 150, "z " * 100),
        False,
    ),
    (
        "contoh_user",
        CardData(
            "Desain ulang logo kafe\nMinimalis, warna krem\nKirim PNG di thread\nSertakan satu kalimat ide",
            "20 Des 2026, 23:59 WIB\nKumpul di #fotpic",
            "24 Des 2026, 21:00 WIB\nThread #jangan-chat",
            _contoh_poster(),
        ),
        False,
    ),
    (
        "kasus_ramai",
        CardData(
            "Tulis cerita 3 kalimat\n- Tema: hujan di kafe\n- Kirim di thread ini\n- Tanpa akun anonim\n#jangan-chat",
            "400 EXP + 75 koin\nRole 'Penjaga Cerita'\nDitampilkan di gallery #interface",
            "26 Des 2026, 23:00 WIB\nentry per anggota #general",
            _contoh_poster(),
        ),
        False,
    ),
    (
        "kasus_pendek",
        CardData(
            "sadddddddddd",
            "asddddddddd",
            "sadddddddddddddddd",
            _contoh_poster(),
        ),
        False,
    ),
]


def main() -> None:
    for name, data, placeholder in SCENARIOS:
        for profile in ("embed", "attachment"):
            res = render_card(data, placeholder_poster=placeholder, profile=profile)
            L = res.layout
            card = Image.open(BytesIO(res.png)).convert("RGBA")
            card_w = CARD_PROFILES[profile]["W"]

            total_w = card.width * 3 + GAP * 2
            dark = Image.new("RGBA", (total_w, card.height), (0, 0, 0, 255))
            for i, color in enumerate(DARKS):
                c = color.lstrip("#")
                swatch = Image.new(
                    "RGBA",
                    (card.width, card.height),
                    (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), 255),
                )
                dark.alpha_composite(swatch, dest=(i * (card.width + GAP), 0))
            for i in range(3):
                dark.alpha_composite(card, dest=(i * (card.width + GAP), 0))
            dark.convert("RGB").save(PREVIEW / f"{name}_{profile}_on_dark.png")

            display_h = max(1, round(card.height / OUTPUT_SCALE))
            one_x = card.resize((card_w, display_h), Image.LANCZOS)
            bg = Image.new("RGBA", one_x.size, (43, 45, 49, 255))
            bg.alpha_composite(one_x)
            bg.convert("RGB").save(PREVIEW / f"{name}_{profile}_1x.png")

            step = L.font_step
            size = FONT_STEPS[step]["isi"]
            print(
                f"{name} [{profile}]: step={step} font={size} poster_h={L.poster_h} "
                f"poster_mode={L.poster_mode} height={L.height} truncated={res.truncated}"
            )


if __name__ == "__main__":
    main()

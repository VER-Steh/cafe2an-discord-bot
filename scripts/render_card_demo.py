from __future__ import annotations

import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PIL import Image

from card_renderer import CardData, load_fonts, render_card


def _font_name(font) -> str:
    path = getattr(font, "path", None)
    if path:
        return str(path)
    return getattr(font, "name", None) or repr(font)[:80]


def _make_poster_bytes(width: int, height: int, color: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buf, format="PNG")
    return buf.getvalue()


def _render_and_save(name: str, data: CardData, *, placeholder: bool,
                    out_dir: Path, fonts: dict) -> None:
    result = render_card(data, placeholder_poster=placeholder)
    out_path = out_dir / f"{name}.png"
    out_path.write_bytes(result.png)
    img = Image.open(out_path)
    print(f"--- {name} ---")
    print(f"PNG size: {img.size[0]}x{img.size[1]}")
    print(f"y_kolom: {result.layout.y_kolom}")
    print(f"H_kolom: {result.layout.h_kolom}")
    print(f"height: {result.layout.height}")
    print(f"font label used: {_font_name(fonts['label'])}")
    print(f"font text used: {_font_name(fonts['text'])}")
    print(f"poster_dipakai: {result.poster_dipakai}")
    print(f"output: {out_path}")


def main() -> None:
    fonts = load_fonts()
    out_dir = ROOT / "preview"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Demo utama: placeholder poster aktif (mockup asli)
    _render_and_save(
        "card_demo",
        CardData(
            lomba="[Deskripsi singkat tantangan]",
            hadiah="[Hadiah yang disediakan]",
            deadline="[Tanggal dan waktu]",
            poster=None,
        ),
        placeholder=True,
        out_dir=out_dir,
        fonts=fonts,
    )

    # 2. Tanpa poster: blok poster benar-benar dihilangkan
    _render_and_save(
        "card_demo_no_poster",
        CardData(
            lomba="Buat thread diskusi bertema kopi susu.",
            hadiah="Badge eksklusif CAFE2_AN.",
            deadline="20 Desember 2026, 23.59 WIB",
            poster=None,
        ),
        placeholder=False,
        out_dir=out_dir,
        fonts=fonts,
    )

    # 3. Teks panjang + poster nyata (crop cover)
    long_lomba = (
        "Tulis cerita pendek bertema kopi dan persahabatan di cafe. "
        "Minimal 500 kata, boleh ditambahkan foto suasana cafe, dan "
        "pastikan tidak ada plagiat serta gunakan bahasa yang sopan."
    )
    long_hadiah = (
        "Saldo 100.000 Robux untuk 5 peserta terbaik, badge eksklusif "
        "CAFE2_AN, dan kesempatan tampil di gallery komunitas."
    )
    long_deadline = (
        "31 Desember 2026 pukul 23.59 WIB. Kumpulkan karya lewat channel "
        "#challange sebelum deadline berakhir."
    )
    poster = _make_poster_bytes(1200, 600, (88, 72, 64))
    _render_and_save(
        "card_demo_long",
        CardData(lomba=long_lomba, hadiah=long_hadiah, deadline=long_deadline, poster=poster),
        placeholder=False,
        out_dir=out_dir,
        fonts=fonts,
    )


if __name__ == "__main__":
    main()

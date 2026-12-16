"""Diagnosa teks challenge yang tersimpan (TUGAS 5A / LANGKAH 1B).

Tanpa argumen: baca ``data/cafe2an.db`` di root repo.
Dengan argumen: baca path DB yang diberikan (dipakai untuk uji lokal).

Skrip hanya membaca dan mencetak. Tidak mengubah data maupun perilaku bot.
"""

from __future__ import annotations

import sqlite3
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data" / "cafe2an.db"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
except Exception:
    pass

FIELD_MAP = (
    ("lomba", "challenge_text"),
    ("hadiah", "reward_text"),
    ("deadline", "deadline"),
)


def _load_fonts():
    try:
        from card_renderer import FONT_INFO, load_fonts

        return load_fonts(), FONT_INFO
    except Exception as exc:
        print(f"Font aktif tidak dapat dimuat: {exc}")
        return {}, {}


def _glyph(font, ch: str):
    """Return (punya_glyph, panjang) memakai perbandingan with .notdef."""
    if font is None:
        return None, None
    try:
        notdef = font.getmask("\uffff")
        punya = font.getmask(ch) != notdef
        panjang = float(font.getlength(ch))
        return punya, panjang
    except Exception as exc:
        return f"ERROR {exc}", None


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    db_path = Path(args[0]) if args else DEFAULT_DB

    print(f"DB: {db_path}")
    print(f"Folder data: {db_path.parent}")
    if not db_path.is_file():
        print("DB tidak ditemukan. Tidak ada challenge tersimpan yang bisa didiagnosa.")
        return 0

    fonts, info = _load_fonts()
    print("Font isi :", info.get("body", {}))
    print("Font label:", info.get("label", {}))

    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        kolom = {row[1] for row in conn.execute("PRAGMA table_info(challenges)")}
        if not kolom:
            print("Tabel 'challenges' tidak ditemukan.")
            conn.close()
            return 0
        urutan = "number" if "number" in kolom else ("timestamp" if "timestamp" in kolom else "rowid")
        rows = conn.execute(
            f"SELECT * FROM challenges ORDER BY {urutan} DESC LIMIT 10"
        ).fetchall()
        conn.close()
    except Exception as exc:
        print(f"Gagal membaca DB: {exc}")
        return 0

    print(f"Challenge terakhir terbaca: {len(rows)}")
    if not rows:
        return 0

    for nomor, row in enumerate(rows, 1):
        data = dict(row)
        print(f"\n=== challenge #{nomor} (number={data.get('number')!r}, code={data.get('code')!r}) ===")
        for nama_field, kolom_field in FIELD_MAP:
            teks = data.get(kolom_field)
            if teks is None:
                teks = ""
            teks = str(teks)
            print(f"[{nama_field}] repr: {teks!r}")
            literal = "\\" + "n"
            print(f"[{nama_field}] backslash+n literal: {literal in teks}")

            non_ascii = [(i, ch) for i, ch in enumerate(teks) if ord(ch) > 127]
            if not non_ascii:
                print(f"[{nama_field}] karakter non-ASCII: tidak ada")
                continue

            for indeks, ch in non_ascii:
                try:
                    nama = unicodedata.name(ch)
                except ValueError:
                    nama = "<tanpa nama>"
                body_glyph, body_len = _glyph(fonts.get("body"), ch)
                label_glyph, label_len = _glyph(fonts.get("label"), ch)
                panjang_body = "-" if body_len is None else f"{body_len:.3f}"
                panjang_label = "-" if label_len is None else f"{label_len:.3f}"
                print(
                    f"[{nama_field}] idx={indeks} U+{ord(ch):04X} name={nama} "
                    f"isspace={ch.isspace()} "
                    f"body_glyph={body_glyph} body_len={panjang_body} "
                    f"label_glyph={label_glyph} label_len={panjang_label}"
                )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

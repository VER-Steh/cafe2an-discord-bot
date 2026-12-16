"""Normalisasi teks kartu challenge (TUGAS 5A / LANGKAH 2A).

Aturan:
- CRLF dan CR menjadi LF.
- Urutan literal backslash + "n" menjadi baris baru.
- Spasi di tepi tiap baris dirapikan (termasuk spasi di awal baris, supaya
  "a \\n b" menjadi "a\\nb").
- Maksimal dua baris kosong berurutan.
- Baris tidak pernah digabungkan.
"""

from __future__ import annotations

import re

_LITERAL_NEWLINE_RE = re.compile(r"\\n")


def normalize_card_text(teks: str | None) -> str:
    """Kembalikan teks dengan newline dan baris kosong yang konsisten."""
    s = (teks or "").replace("\r\n", "\n").replace("\r", "\n")
    s = _LITERAL_NEWLINE_RE.sub("\n", s)

    hasil: list[str] = []
    kosong_berurutan = 0
    for baris in s.split("\n"):
        baris = baris.strip(" ")
        if baris == "":
            kosong_berurutan += 1
            if kosong_berurutan > 2:
                continue
        else:
            kosong_berurutan = 0
        hasil.append(baris)
    return "\n".join(hasil)

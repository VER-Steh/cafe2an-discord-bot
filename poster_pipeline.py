"""Normalisasi poster challenge sebelum disimpan / dirender (TUGAS 4B).

Poster ber-alpha dinormalisasi ke RGBA dan disimpan sebagai PNG. Poster tanpa
alpha menjadi RGB. Frame pertama dipakai untuk GIF/WebP animasi. Sisi terpanjang
dibatasi 1600 px dengan LANCZOS; channel alpha tidak pernah dibuang.
"""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from typing import Optional

from PIL import Image

MAX_POSTER_PIXELS = 25_000_000
MAX_POSTER_SIDE = 1600
ALPHA_MODES = {"RGBA", "LA", "PA"}


@dataclass
class NormalizedPoster:
    data: bytes
    ext: str
    mode: str
    had_alpha: bool
    resized: bool
    source_format: str


def _has_alpha(img: Image.Image) -> bool:
    if img.mode in ALPHA_MODES:
        return True
    if img.mode == "P" and "transparency" in img.info:
        return True
    if img.mode == "RGBa":  # alpha ter-premultiply tetap alpha
        return True
    return False


def normalize_poster_bytes(data: Optional[bytes], ext: str = ".png") -> Optional[NormalizedPoster]:
    """Kembalikan poster ternormalisasi, atau None bila tidak bisa dibuka."""
    if not data:
        return None
    try:
        Image.MAX_IMAGE_PIXELS = MAX_POSTER_PIXELS
        with Image.open(BytesIO(data)) as opened:
            try:
                opened.seek(0)
            except Exception:
                pass
            frame = opened.copy()
            source_format = (opened.format or "").lower()
    except Exception:
        return None

    w, h = frame.size
    if w <= 0 or h <= 0 or w * h > MAX_POSTER_PIXELS:
        return None

    alpha = _has_alpha(frame)
    if alpha and frame.mode != "RGBA":
        # convert("RGBA") mempertahankan nilai RGB asli, termasuk pada piksel
        # ber-alpha 0. Tidak pernah memakai convert("RGB").
        frame = frame.convert("RGBA")
    elif not alpha and frame.mode != "RGB":
        frame = frame.convert("RGB")

    resized = max(frame.size) > MAX_POSTER_SIDE
    if resized:
        # thumbnail() menjaga channel A tetap ada saat mengecilkan RGBA.
        frame.thumbnail((MAX_POSTER_SIDE, MAX_POSTER_SIDE), Image.LANCZOS)

    if alpha:
        out = BytesIO()
        frame.save(out, format="PNG")
        return NormalizedPoster(
            data=out.getvalue(),
            ext=".png",
            mode="RGBA",
            had_alpha=True,
            resized=resized,
            source_format=source_format,
        )

    # JPEG opak tidak perlu di-encode ulang bila belum dikecilkan.
    if source_format == "jpeg" and frame.mode == "RGB" and not resized:
        return NormalizedPoster(
            data=data,
            ext=ext if ext in {".jpg", ".jpeg"} else ".jpg",
            mode="RGB",
            had_alpha=False,
            resized=False,
            source_format=source_format,
        )

    out = BytesIO()
    frame.save(out, format="PNG")
    return NormalizedPoster(
        data=out.getvalue(),
        ext=".png",
        mode="RGB",
        had_alpha=False,
        resized=resized,
        source_format=source_format,
    )

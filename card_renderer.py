from __future__ import annotations

"""Renderer kartu challenge (TUGAS 4A).

Kanvas RGBA transparan, 400 satuan logis, final PNG 800 px. Tidak ada
konversi ke RGB: alpha poster dipertahankan.
"""

import os
import re
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
ASSETS_FONTS = BASE_DIR / "assets" / "fonts"

W = 400
RENDER_SCALE = 4
OUTPUT_SCALE = 2
MAX_H = 300
MAX_IMAGE_PIXELS = 25_000_000


def _env_bg() -> Optional[str]:
    raw = (os.getenv("CHALLENGE_CARD_BG") or "").strip()
    if not raw:
        return None
    if re.fullmatch(r"#[0-9A-Fa-f]{6}", raw):
        return raw
    return None


CARD_STYLE = {
    "bg": _env_bg(),
    "LABEL": "#F2E8D8",
    "TEXT": "#D0D1D4",
    "DASH": "#6B6D74",
    "DIAMOND_LINE": "#B8B2A7",
    "DIAMOND_DOT": "#E8A36B",
    "POSTER_BORDER": "#4A4C52",
    "PLACEHOLDER_GRADIENT": ("#756C62", "#4B423B", "#66584B"),
    "PLACEHOLDER_TEXT": "#A39B90",
    "POSTER_W": 400,
    "POSTER_MIN_H": 96,
    "POSTER_MAX_H": 160,
    "POSTER_RADIUS": 8,
    "POSTER_BORDER_W": 1,
    "GAP_POSTER": 20,
    "LABEL_TO_TEXT": 20,
    "LINE_H": 18,
    "COL_LEFT_X": 4,
    "COL_LEFT_W": 168,
    "CENTER_X": 192,
    "COL_RIGHT_X": 236,
    "COL_RIGHT_W": 160,
    "H_KOLOM_MIN": 56,
    "GAP_BLOK": 18,
    "DEADLINE_X": 4,
    "DEADLINE_W": 392,
    "BOTTOM_PAD": 4,
    "LABEL_SIZE": 10,
    "LABEL_SPACING": 1.2,
    "TEXT_SIZE": 13,
    "PLACEHOLDER_SIZE": 24,
    "PLACEHOLDER_SPACING": 5,
    "DIAMOND_HALF": 11,
    "DIAMOND_LINE_W": 1.5,
    "DIAMOND_DOT_R": 2.2,
    "DASH_W": 1.5,
    "DASH_LEN": 10,
    "DASH_GAP": 8,
    "DASH_MIN": 3,
    "MAX_BARIS": {"lomba": 4, "hadiah": 4, "deadline": 2},
    "MAX_CHARS": {"lomba": 300, "hadiah": 300, "deadline": 160},
    "ALPHA_TRANSPARENT_RATIO": 0.005,
    "ALPHA_CONTENT": 8,
}

FONT_INFO: Dict[str, Dict[str, object]] = {
    "label": {"path": "", "style": "", "variabel": False},
    "body": {"path": "", "style": "", "variabel": False},
}

_WARNED = False


@dataclass
class CardData:
    lomba: str
    hadiah: str
    deadline: str
    poster: Optional[bytes] = None


@dataclass
class CardLayout:
    height: int
    poster_h: Optional[int]
    poster_rect: Optional[Tuple[int, int, int, int]]
    y_kolom: int
    h_kolom: int
    cy: float
    center_x: int
    left_x: int
    right_x: int
    y_deadline: int
    lomba_lines: List[str]
    hadiah_lines: List[str]
    deadline_lines: List[str]
    poster_dipakai: bool
    non_poster: int


@dataclass
class RenderResult:
    png: bytes
    poster_dipakai: bool
    poster_transparan: bool
    layout: CardLayout


def _warn(msg: str) -> None:
    global _WARNED
    if not _WARNED:
        print(f"[card_renderer] WARNING: {msg}")
        _WARNED = True


def _name(value) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8", "ignore")
    return str(value)


def _load_one(candidates: List[Path], size: int, wanted_style: str):
    for path in candidates:
        if not path.is_file():
            continue
        try:
            font = ImageFont.truetype(str(path), size=size)
        except Exception:
            continue
        style = wanted_style
        variabel = False
        try:
            names = [_name(n) for n in (font.get_variation_names() or [])]
            if names:
                variabel = True
                target = "bold" if wanted_style == "Bold" else "regular"
                chosen = None
                for n in names:
                    if n.strip().lower() == target:
                        chosen = n
                        break
                if chosen:
                    font.set_variation_by_name(chosen)
                    style = chosen
                else:
                    axes = font.get_variation_axes() or []
                    vals = []
                    weight_found = False
                    for axis in axes:
                        axis_name = _name(axis.get("name", "")).lower()
                        if "weight" in axis_name or axis_name == "wght":
                            vals.append(700 if wanted_style == "Bold" else 400)
                            weight_found = True
                        else:
                            default = axis.get("default")
                            if default is None:
                                default = (axis.get("minimum", 0) + axis.get("maximum", 0)) / 2
                            vals.append(default)
                    if weight_found:
                        font.set_variation_by_axes(vals)
                    style = wanted_style
            else:
                try:
                    style = font.getname()[1] or wanted_style
                except Exception:
                    pass
        except Exception:
            style = wanted_style
        info = {"path": str(path), "style": style, "variabel": variabel}
        return font, info

    fallback = (
        Path(r"C:\Windows\Fonts\DejaVuSans-Bold.ttf")
        if wanted_style == "Bold"
        else Path(r"C:\Windows\Fonts\DejaVuSans.ttf")
    )
    if not fallback.is_file():
        fallback = Path(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            if wanted_style == "Bold"
            else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        )
    if fallback.is_file():
        _warn(
            f"font statis tidak ditemukan; memakai {fallback}. "
            "Taruh Montserrat-Bold.ttf dan OpenSans-Regular.ttf di assets/fonts/."
        )
        try:
            style = ImageFont.truetype(str(fallback), size=size).getname()[1] or wanted_style
        except Exception:
            style = wanted_style
        return ImageFont.truetype(str(fallback), size=size), {
            "path": str(fallback),
            "style": style,
            "variabel": False,
        }

    _warn("font TrueType tidak ditemukan; memakai default PIL.")
    return ImageFont.load_default(), {
        "path": "PIL default",
        "style": wanted_style,
        "variabel": False,
    }


def load_fonts(scale: int = 1) -> dict:
    """Muat font aktif. FONT_INFO diisi dengan path/style/status variabel."""
    label, label_info = _load_one(
        [
            ASSETS_FONTS / "Montserrat-Bold.ttf",
            ASSETS_FONTS / "Montserrat[wght].ttf",
        ],
        CARD_STYLE["LABEL_SIZE"] * scale,
        "Bold",
    )
    body, body_info = _load_one(
        [
            ASSETS_FONTS / "OpenSans-Regular.ttf",
            ASSETS_FONTS / "OpenSans[wdth,wght].ttf",
        ],
        CARD_STYLE["TEXT_SIZE"] * scale,
        "Regular",
    )
    FONT_INFO["label"] = label_info
    FONT_INFO["body"] = body_info
    return {"label": label, "body": body}


_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002700-\U000027BF"
    "\U00002600-\U000026FF"
    "\U0000FE00-\U0000FE0F"
    "\U0001F1E6-\U0001F1FF"
    "\U0000200D"
    "]+",
    flags=re.UNICODE,
)


def _clean_text(text: str | None, max_chars: int) -> str:
    s = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    s = _EMOJI_RE.sub("", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    s = s.strip()
    if not s:
        return "-"
    if len(s) > max_chars:
        s = s[:max_chars].rstrip()
    return s or "-"


def _text_width(font: ImageFont.FreeTypeFont, text: str) -> float:
    try:
        return float(font.getlength(text))
    except Exception:
        bb = font.getbbox(text)
        return float(bb[2] - bb[0])


def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int, max_lines: int) -> List[str]:
    lines: List[str] = []
    for para in text.split("\n"):
        words = para.split()
        if not words:
            if not lines or lines[-1] != "":
                lines.append("")
            continue
        cur = ""
        for word in words:
            cand = f"{cur} {word}" if cur else word
            if _text_width(font, cand) <= max_width:
                cur = cand
                continue
            if cur:
                lines.append(cur)
                cur = ""
            if _text_width(font, word) > max_width:
                chunk = ""
                for ch in word:
                    cand2 = chunk + ch
                    if chunk and _text_width(font, cand2) > max_width:
                        lines.append(chunk)
                        chunk = ch
                    else:
                        chunk = cand2
                cur = chunk
            else:
                cur = word
        lines.append(cur)

    while lines and lines[-1] == "":
        lines.pop()
    if not lines:
        lines = ["-"]

    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1].rstrip()
        ell = "\u2026"
        while last and _text_width(font, last + ell) > max_width:
            last = last[:-1].rstrip()
        lines[-1] = (last + ell) if last else ell
    return lines


def compute_layout(data: CardData, fonts: dict | None = None, *, poster_dipakai: bool = False) -> CardLayout:
    if fonts is None:
        fonts = load_fonts()
    body_font = fonts["body"]

    lomba_lines = _wrap_text(
        _clean_text(data.lomba, CARD_STYLE["MAX_CHARS"]["lomba"]),
        body_font,
        CARD_STYLE["COL_LEFT_W"],
        CARD_STYLE["MAX_BARIS"]["lomba"],
    )
    hadiah_lines = _wrap_text(
        _clean_text(data.hadiah, CARD_STYLE["MAX_CHARS"]["hadiah"]),
        body_font,
        CARD_STYLE["COL_RIGHT_W"],
        CARD_STYLE["MAX_BARIS"]["hadiah"],
    )
    deadline_lines = _wrap_text(
        _clean_text(data.deadline, CARD_STYLE["MAX_CHARS"]["deadline"]),
        body_font,
        CARD_STYLE["DEADLINE_W"],
        CARD_STYLE["MAX_BARIS"]["deadline"],
    )

    max_col_lines = max(len(lomba_lines), len(hadiah_lines))
    h_kolom = max(
        CARD_STYLE["H_KOLOM_MIN"],
        CARD_STYLE["LABEL_TO_TEXT"] + max_col_lines * CARD_STYLE["LINE_H"],
    )
    deadline_block = CARD_STYLE["LABEL_TO_TEXT"] + len(deadline_lines) * CARD_STYLE["LINE_H"]
    non_poster = (
        CARD_STYLE["GAP_POSTER"]
        + h_kolom
        + CARD_STYLE["GAP_BLOK"]
        + deadline_block
        + CARD_STYLE["BOTTOM_PAD"]
    )

    if poster_dipakai:
        poster_h = min(
            CARD_STYLE["POSTER_MAX_H"],
            max(CARD_STYLE["POSTER_MIN_H"], MAX_H - non_poster),
        )
        height = poster_h + non_poster
        y_kolom = poster_h + CARD_STYLE["GAP_POSTER"]
        poster_rect = (0, 0, W, poster_h)
    else:
        poster_h = None
        height = h_kolom + CARD_STYLE["GAP_BLOK"] + deadline_block + CARD_STYLE["BOTTOM_PAD"]
        y_kolom = 0
        poster_rect = None

    y_deadline = y_kolom + h_kolom + CARD_STYLE["GAP_BLOK"]
    cy = y_kolom + h_kolom / 2

    return CardLayout(
        height=height,
        poster_h=poster_h,
        poster_rect=poster_rect,
        y_kolom=y_kolom,
        h_kolom=h_kolom,
        cy=cy,
        center_x=CARD_STYLE["CENTER_X"],
        left_x=CARD_STYLE["COL_LEFT_X"],
        right_x=CARD_STYLE["COL_RIGHT_X"],
        y_deadline=y_deadline,
        lomba_lines=lomba_lines,
        hadiah_lines=hadiah_lines,
        deadline_lines=deadline_lines,
        poster_dipakai=poster_dipakai,
        non_poster=non_poster,
    )


def _hex_rgba(color: str, alpha: int = 255) -> Tuple[int, int, int, int]:
    c = color.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha)


def _draw_text_spaced(draw: ImageDraw.ImageDraw, xy, text: str, font, fill,
                      spacing: float) -> float:
    x, y = float(xy[0]), float(xy[1])
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        try:
            w = font.getlength(ch)
        except Exception:
            bb = font.getbbox(ch)
            w = bb[2] - bb[0]
        x += w + spacing
    return x


def _make_placeholder(size: Tuple[int, int]) -> Image.Image:
    w, h = size
    c1, c2, c3 = [_hex_rgba(c)[:3] for c in CARD_STYLE["PLACEHOLDER_GRADIENT"]]
    img = Image.new("RGBA", (w, h), (*c2, 255))
    px = img.load()
    for y in range(h):
        for x in range(w):
            t = (x / max(1, w - 1) + y / max(1, h - 1)) / 2.0
            if t < 0.5:
                a, b, tt = c1, c2, t / 0.5
            else:
                a, b, tt = c2, c3, (t - 0.5) / 0.5
            px[x, y] = (
                int(a[0] + (b[0] - a[0]) * tt),
                int(a[1] + (b[1] - a[1]) * tt),
                int(a[2] + (b[2] - a[2]) * tt),
                255,
            )
    return img


def _load_poster_image(poster: Optional[bytes]):
    """Return (image_rgba | None, transparan: bool). Tidak pernah convert ke RGB."""
    if not poster:
        return None, False
    try:
        Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
        img = Image.open(BytesIO(poster))
        w, h = img.size
        if w <= 0 or h <= 0 or w * h > MAX_IMAGE_PIXELS:
            return None, False
        try:
            img.seek(0)
        except Exception:
            pass
        frame = img.copy()
        # Semua mode dinormalisasi ke RGBA supaya alpha tidak pernah dibuang.
        if frame.mode != "RGBA":
            frame = frame.convert("RGBA")
        frame.load()
        alpha = frame.getchannel("A")
        hist = alpha.histogram()
        transparent_count = sum(hist[:250])
        transparan = (transparent_count / (w * h)) >= CARD_STYLE["ALPHA_TRANSPARENT_RATIO"]

        if transparan:
            mask = alpha.point(lambda v: 255 if v > CARD_STYLE["ALPHA_CONTENT"] else 0)
            bbox = mask.getbbox()
            if not bbox:
                return None, True
            frame = frame.crop(bbox)
        return frame, transparan
    except Exception:
        return None, False


def _cover_crop(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    sw, sh = img.size
    scale = max(target_w / sw, target_h / sh)
    resized = img.resize(
        (max(1, int(round(sw * scale))), max(1, int(round(sh * scale)))),
        Image.LANCZOS,
    )
    left = (resized.width - target_w) // 2
    top = (resized.height - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def _contain_paste(img: Image.Image, target_w: int, target_h: int) -> Tuple[Image.Image, int, int]:
    sw, sh = img.size
    scale = min(target_w / sw, target_h / sh)
    resized = img.resize(
        (max(1, int(round(sw * scale))), max(1, int(round(sh * scale)))),
        Image.LANCZOS,
    )
    x = (target_w - resized.width) // 2
    y = (target_h - resized.height) // 2
    return resized, x, y


def _draw_dash_segment(draw, cx_r: int, y_near: float, direction: int,
                       y_min: float, y_max: float, color) -> None:
    dash = CARD_STYLE["DASH_LEN"]
    gap = CARD_STYLE["DASH_GAP"]
    half_w = max(1, int(round(CARD_STYLE["DASH_W"] * RENDER_SCALE / 2)))
    y = y_near
    limit = y_min - (dash + gap) if direction < 0 else y_max + (dash + gap)
    while (direction < 0 and y >= limit) or (direction > 0 and y <= limit):
        end = y + direction * dash
        lo, hi = sorted((y, end))
        clip_lo = max(lo, y_min)
        clip_hi = min(hi, y_max)
        if clip_hi > clip_lo and (clip_hi - clip_lo) >= CARD_STYLE["DASH_MIN"]:
            draw.rectangle(
                [cx_r - half_w, int(round(clip_lo * RENDER_SCALE)),
                 cx_r + half_w - 1, int(round(clip_hi * RENDER_SCALE)) - 1],
                fill=color,
            )
        y = y + direction * (dash + gap)


def render_card(data: CardData, *, placeholder_poster: bool = False) -> RenderResult:
    fonts_logical = load_fonts(1)
    fonts_r = load_fonts(RENDER_SCALE)
    label_font = fonts_r["label"]
    body_font = fonts_r["body"]
    poster_font = _load_one(
        [
            ASSETS_FONTS / "Montserrat-Bold.ttf",
            ASSETS_FONTS / "Montserrat[wght].ttf",
        ],
        CARD_STYLE["PLACEHOLDER_SIZE"] * RENDER_SCALE,
        "Bold",
    )[0]

    poster_img, poster_transparan = _load_poster_image(data.poster)
    poster_dipakai = poster_img is not None or placeholder_poster
    layout = compute_layout(data, fonts_logical, poster_dipakai=poster_dipakai)

    W_r = W * RENDER_SCALE
    H_r = layout.height * RENDER_SCALE
    bg = CARD_STYLE.get("bg")
    base_color = _hex_rgba(bg) if bg else (0, 0, 0, 0)
    base = Image.new("RGBA", (W_r, H_r), base_color)
    layer = Image.new("RGBA", (W_r, H_r), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")

    # Poster
    if layout.poster_rect:
        x0, y0, x1, y1 = layout.poster_rect
        pw = (x1 - x0) * RENDER_SCALE
        ph = (y1 - y0) * RENDER_SCALE
        if poster_img is not None and poster_transparan:
            resized, px_off, py_off = _contain_paste(poster_img, pw, ph)
            layer.alpha_composite(resized, dest=(x0 * RENDER_SCALE + px_off, y0 * RENDER_SCALE + py_off))
        else:
            if poster_img is not None:
                poster_draw = _cover_crop(poster_img, pw, ph)
            else:
                poster_draw = _make_placeholder((pw, ph))
            mask = Image.new("L", (pw, ph), 0)
            ImageDraw.Draw(mask).rounded_rectangle(
                [0, 0, pw - 1, ph - 1],
                radius=CARD_STYLE["POSTER_RADIUS"] * RENDER_SCALE,
                fill=255,
            )
            layer.paste(poster_draw, (x0 * RENDER_SCALE, y0 * RENDER_SCALE), mask)
            border = max(1, int(round(CARD_STYLE["POSTER_BORDER_W"] * RENDER_SCALE)))
            draw.rounded_rectangle(
                [x0 * RENDER_SCALE, y0 * RENDER_SCALE,
                 x1 * RENDER_SCALE - 1, y1 * RENDER_SCALE - 1],
                radius=CARD_STYLE["POSTER_RADIUS"] * RENDER_SCALE,
                outline=_hex_rgba(CARD_STYLE["POSTER_BORDER"]),
                width=border,
            )
            if poster_img is None and placeholder_poster:
                label = "POSTER"
                spacing = CARD_STYLE["PLACEHOLDER_SPACING"] * RENDER_SCALE
                total = sum(poster_font.getlength(ch) for ch in label) + spacing * (len(label) - 1)
                bb = poster_font.getbbox(label)
                text_h = bb[3] - bb[1]
                tx = x0 * RENDER_SCALE + (pw - total) / 2
                ty = y0 * RENDER_SCALE + (ph - text_h) / 2 - bb[1]
                _draw_text_spaced(
                    draw, (tx, ty), label, poster_font,
                    _hex_rgba(CARD_STYLE["PLACEHOLDER_TEXT"]), spacing,
                )

    label_color = _hex_rgba(CARD_STYLE["LABEL"])
    text_color = _hex_rgba(CARD_STYLE["TEXT"])
    label_spacing = CARD_STYLE["LABEL_SPACING"] * RENDER_SCALE
    y_k = layout.y_kolom
    line_h = CARD_STYLE["LINE_H"]

    _draw_text_spaced(
        draw,
        (layout.left_x * RENDER_SCALE, y_k * RENDER_SCALE),
        "LOMBA".upper(), label_font, label_color, label_spacing,
    )
    _draw_text_spaced(
        draw,
        (layout.right_x * RENDER_SCALE, y_k * RENDER_SCALE),
        "HADIAH".upper(), label_font, label_color, label_spacing,
    )

    for i, line in enumerate(layout.lomba_lines):
        draw.text(
            (layout.left_x * RENDER_SCALE, (y_k + CARD_STYLE["LABEL_TO_TEXT"] + i * line_h) * RENDER_SCALE),
            line, font=body_font, fill=text_color,
        )
    for i, line in enumerate(layout.hadiah_lines):
        draw.text(
            (layout.right_x * RENDER_SCALE, (y_k + CARD_STYLE["LABEL_TO_TEXT"] + i * line_h) * RENDER_SCALE),
            line, font=body_font, fill=text_color,
        )

    # Pemisah tengah: simetris terhadap cy.
    cx_r = layout.center_x * RENDER_SCALE
    cy_r = layout.cy * RENDER_SCALE
    gap = CARD_STYLE["DASH_GAP"]
    half = CARD_STYLE["DIAMOND_HALF"]
    y_top = y_k * RENDER_SCALE
    y_bot = (y_k + layout.h_kolom) * RENDER_SCALE
    dash_color = _hex_rgba(CARD_STYLE["DASH"])
    _draw_dash_segment(draw, cx_r, layout.cy - half - gap, -1,
                       y_k, layout.cy - half - gap, dash_color)
    _draw_dash_segment(draw, cx_r, layout.cy + half + gap, +1,
                       layout.cy + half + gap, y_k + layout.h_kolom, dash_color)

    half_r = half * RENDER_SCALE
    diamond = [
        (cx_r, cy_r - half_r),
        (cx_r + half_r, cy_r),
        (cx_r, cy_r + half_r),
        (cx_r - half_r, cy_r),
    ]
    draw.polygon(diamond, fill=(0, 0, 0, 0))
    draw.line(
        diamond + [diamond[0]],
        fill=_hex_rgba(CARD_STYLE["DIAMOND_LINE"]),
        width=max(1, int(round(CARD_STYLE["DIAMOND_LINE_W"] * RENDER_SCALE))),
        joint="curve",
    )
    dot_r = CARD_STYLE["DIAMOND_DOT_R"] * RENDER_SCALE
    draw.ellipse(
        [cx_r - dot_r, cy_r - dot_r, cx_r + dot_r, cy_r + dot_r],
        fill=_hex_rgba(CARD_STYLE["DIAMOND_DOT"]),
    )

    _draw_text_spaced(
        draw,
        (CARD_STYLE["DEADLINE_X"] * RENDER_SCALE, layout.y_deadline * RENDER_SCALE),
        "DEADLINE".upper(), label_font, label_color, label_spacing,
    )
    for i, line in enumerate(layout.deadline_lines):
        draw.text(
            (CARD_STYLE["DEADLINE_X"] * RENDER_SCALE,
             (layout.y_deadline + CARD_STYLE["LABEL_TO_TEXT"] + i * line_h) * RENDER_SCALE),
            line, font=body_font, fill=text_color,
        )

    composed = Image.alpha_composite(base, layer)
    final = composed.resize(
        (W * OUTPUT_SCALE, layout.height * OUTPUT_SCALE),
        Image.LANCZOS,
    )
    buf = BytesIO()
    final.save(buf, format="PNG")
    return RenderResult(
        png=buf.getvalue(),
        poster_dipakai=poster_dipakai,
        poster_transparan=poster_transparan,
        layout=layout,
    )


def render_card_png(data: CardData) -> bytes:
    return render_card(data, placeholder_poster=False).png


def render_demo_png() -> bytes:
    data = CardData(
        lomba="[Deskripsi singkat tantangan]",
        hadiah="[Hadiah yang disediakan]",
        deadline="[Tanggal dan waktu]",
        poster=None,
    )
    return render_card(data, placeholder_poster=True).png

from __future__ import annotations

"""Renderer kartu challenge (TUGAS 5B).

Kanvas RGBA transparan. Profil ``embed`` memakai 400 satuan logis dan
png 400*OUTPUT_SCALE px; profil ``attachment`` disiapkan untuk 5C.
Font, tinggi baris, dan jarak label menyesuaikan isi lewat lima langkah.
Tidak ada konversi ke RGB: alpha poster dipertahankan.
"""

import logging
import os
import re
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional, Tuple

log = logging.getLogger(__name__)

from PIL import Image, ImageDraw, ImageFont

from card_text import normalize_card_text

BASE_DIR = Path(__file__).resolve().parent
ASSETS_FONTS = BASE_DIR / "assets" / "fonts"


def _env_bg() -> Optional[str]:
    raw = (os.getenv("CHALLENGE_CARD_BG") or "").strip()
    if not raw:
        return None
    if re.fullmatch(r"#[0-9A-Fa-f]{6}", raw):
        return raw
    return None


def _env_scale() -> int:
    raw = (os.getenv("CHALLENGE_CARD_SCALE") or "").strip()
    return int(raw) if raw in {"2", "3", "4"} else 3


OUTPUT_SCALE = _env_scale()
RENDER_SCALE = 2 * OUTPUT_SCALE
MAX_IMAGE_PIXELS = 25_000_000

CARD_PROFILES = {
    "embed": {"W": 400, "MAX_H": 300},
    "attachment": {"W": 550, "MAX_H": 340},
}
W = CARD_PROFILES["embed"]["W"]
MAX_H = CARD_PROFILES["embed"]["MAX_H"]

FONT_STEPS = {
    "A": {"isi": 16, "label": 12, "tinggi baris": 22, "label→teks": 24, "jarak huruf label": 1.3},
    "B": {"isi": 15, "label": 11.5, "tinggi baris": 21, "label→teks": 23, "jarak huruf label": 1.3},
    "C": {"isi": 14, "label": 11, "tinggi baris": 20, "label→teks": 22, "jarak huruf label": 1.2},
    "D": {"isi": 13, "label": 10, "tinggi baris": 18, "label→teks": 20, "jarak huruf label": 1.2},
    "E": {"isi": 12, "label": 9.5, "tinggi baris": 17, "label→teks": 19, "jarak huruf label": 1.2},
}


def geometry_for_width(width: int) -> Dict[str, int]:
    center_x = round(0.48 * width)
    left_x = 4
    right_x = center_x + 44
    return {
        "W": width,
        "LEFT_X": left_x,
        "LEFT_W": center_x - left_x - 20,
        "CENTER_X": center_x,
        "RIGHT_X": right_x,
        "RIGHT_W": width - 4 - right_x,
        "DEADLINE_X": 4,
        "DEADLINE_W": width - 8,
        "POSTER_MIN": round(0.20 * width),
        "POSTER_MAX": round(0.425 * width),
    }


BASE_STYLE = {
    "bg": _env_bg(),
    "LABEL": "#F7EEDF",
    "TEXT": "#EDEEF0",
    "DASH": "#8E9097",
    "DIAMOND_LINE": "#D8D2C6",
    "DIAMOND_DOT": "#E8A36B",
    "POSTER_BORDER": "#4A4C52",
    "PLACEHOLDER_GRADIENT": ("#756C62", "#4B423B", "#66584B"),
    "PLACEHOLDER_TEXT": "#A39B90",
    "POSTER_RADIUS": 8,
    "POSTER_BORDER_W": 1,
    "GAP_POSTER": 20,
    "H_KOLOM_MIN": 56,
    "GAP_BLOK": 18,
    "BOTTOM_PAD": 4,
    "PLACEHOLDER_SIZE": 24,
    "PLACEHOLDER_SPACING": 5,
    "DIAMOND_HALF": 11,
    "DIAMOND_LINE_W": 1.5,
    "DIAMOND_DOT_R": 2.2,
    "DASH_W": 1.5,
    "DASH_LEN": 10,
    "DASH_GAP": 8,
    "DASH_MIN": 3,
    "ALPHA_TRANSPARENT_RATIO": 0.005,
    "ALPHA_CONTENT": 8,
}


def style_for_profile(profile: str = "embed") -> Dict[str, object]:
    prof = CARD_PROFILES.get(profile) or CARD_PROFILES["embed"]
    style = dict(BASE_STYLE)
    style.update(geometry_for_width(prof["W"]))
    style["MAX_H"] = prof["MAX_H"]
    style.update(
        {
            "LABEL_SIZE": FONT_STEPS["A"]["label"],
            "TEXT_SIZE": FONT_STEPS["A"]["isi"],
            "LABEL_SPACING": FONT_STEPS["A"]["jarak huruf label"],
            "LINE_H": FONT_STEPS["A"]["tinggi baris"],
            "LABEL_TO_TEXT": FONT_STEPS["A"]["label→teks"],
        }
    )
    return style


CARD_STYLE = style_for_profile("embed")

FONT_INFO: Dict[str, Dict[str, object]] = {
    "label": {"path": "", "style": "", "variabel": False, "size": 0, "step": ""},
    "body": {"path": "", "style": "", "variabel": False, "size": 0, "step": ""},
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
    poster_draw_rect: Optional[Tuple[int, int, int, int]]
    poster_mode: str
    y_kolom: int
    h_kolom: int
    cy: float
    center_x: int
    left_x: int
    left_w: int
    right_x: int
    right_w: int
    y_deadline: int
    deadline_x: int
    deadline_w: int
    lomba_lines: List[str]
    hadiah_lines: List[str]
    deadline_lines: List[str]
    poster_dipakai: bool
    non_poster: int
    font_step: str
    truncated: Dict[str, bool]


@dataclass
class RenderResult:
    png: bytes
    poster_dipakai: bool
    poster_transparan: bool
    layout: CardLayout
    truncated: Dict[str, bool]


def _warn(msg: str) -> None:
    global _WARNED
    if not _WARNED:
        print(f"[card_renderer] WARNING: {msg}")
        _WARNED = True


def _name(value) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8", "ignore")
    return str(value)


def _load_one(candidates: List[Path], size: float, wanted_style: str):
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
                target = "bold" if wanted_style == "Bold" else wanted_style.lower()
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
                            value = 700 if wanted_style == "Bold" else (500 if wanted_style == "Medium" else 400)
                            vals.append(value)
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
        info = {
            "path": str(path),
            "style": style,
            "variabel": variabel,
            "size": size,
        }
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
            "font statis tidak ditemukan; memakai {}. "
            "Taruh Montserrat-Bold.ttf dan OpenSans-Medium.ttf di assets/fonts/.".format(fallback)
        )
        try:
            style = ImageFont.truetype(str(fallback), size=size).getname()[1] or wanted_style
        except Exception:
            style = wanted_style
        return ImageFont.truetype(str(fallback), size=size), {
            "path": str(fallback),
            "style": style,
            "variabel": False,
            "size": size,
        }

    _warn("font TrueType tidak ditemukan; memakai default PIL.")
    return ImageFont.load_default(), {
        "path": "PIL default",
        "style": wanted_style,
        "variabel": False,
        "size": size,
    }


def load_fonts(scale: float = 1, step: Optional[str] = None) -> dict:
    """Muat font untuk satu langkah. FONT_INFO diisi path/style/ukuran."""
    step_key = step if step in FONT_STEPS else "A"
    sizes = FONT_STEPS[step_key]
    label_size = sizes["label"] * scale
    body_size = sizes["isi"] * scale

    label, label_info = _load_one(
        [
            ASSETS_FONTS / "Montserrat-Bold.ttf",
            ASSETS_FONTS / "Montserrat[wght].ttf",
        ],
        label_size,
        "Bold",
    )
    body, body_info = _load_one(
        [
            ASSETS_FONTS / "OpenSans-Medium.ttf",
            ASSETS_FONTS / "OpenSans-Regular.ttf",
            ASSETS_FONTS / "OpenSans[wdth,wght].ttf",
        ],
        body_size,
        "Medium",
    )
    FONT_INFO["label"] = {**label_info, "step": step_key}
    FONT_INFO["body"] = {**body_info, "step": step_key}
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


def _clean_text(text: str | None, font: ImageFont.FreeTypeFont | None = None) -> str:
    s = normalize_card_text(text)
    # Buang emoji (tidak pernah digambar di kartu).
    s = _EMOJI_RE.sub("", s)

    if font is None:
        # Untuk pemanggilan langsung (tes/util), coba pakai font body aktif.
        try:
            font = load_fonts(1, "A")["body"]
        except Exception:
            font = None

    if font is not None:
        try:
            missing_mask = font.getmask("\uFFFF")
            missing_bytes = bytes(missing_mask)
        except Exception:
            missing_mask = None
            missing_bytes = None
        if missing_mask is not None:
            out: list[str] = []
            dropped: list[str] = []
            dropped_since_hash = False
            seen_hash = False
            hash_out_index = 0
            for ch in s:
                if ch in (" ", "\n"):
                    if seen_hash and dropped_since_hash:
                        # Spasi setelah '#' dalam wilayah yang mengandung glyph-missing: buang.
                        if ch == "\n":
                            out.append(ch)
                            seen_hash = False
                            dropped_since_hash = False
                        # else: skip space
                    else:
                        out.append(ch)
                        if ch == "\n":
                            seen_hash = False
                            dropped_since_hash = False
                    continue

                is_missing = False
                try:
                    m = font.getmask(ch)
                    # Spec: sama dengan getmask("\uFFFF"). Dibandingkan isi mask
                    # (bukan identitas objek) agar stabil lintas Pillow.
                    is_missing = (bytes(m) == missing_bytes) or (m.getbbox() is None)
                except Exception:
                    is_missing = False

                if is_missing:
                    dropped.append(f"U+{ord(ch):04X}")
                    if seen_hash and not dropped_since_hash:
                        # Hapus spasi yang sudah terlanjur ditulis tepat setelah '#'.
                        while len(out) > hash_out_index and out[-1] == " ":
                            out.pop()
                        dropped_since_hash = True
                    elif seen_hash:
                        dropped_since_hash = True
                    continue

                # visible kept char
                out.append(ch)
                if ch == "#":
                    seen_hash = True
                    dropped_since_hash = False
                    hash_out_index = len(out)
                else:
                    seen_hash = False
                    dropped_since_hash = False

            if dropped:
                seen_codes: set[str] = set()
                uniq: list[str] = []
                for code in dropped:
                    if code not in seen_codes:
                        seen_codes.add(code)
                        uniq.append(code)
                log.info("card_renderer: dropped missing-glyph chars: %s", " ".join(uniq))
            s = "".join(out)

    if not s.strip():
        return "-"
    return s


def _text_width(font: ImageFont.FreeTypeFont, text: str) -> float:
    try:
        return float(font.getlength(text))
    except Exception:
        bb = font.getbbox(text)
        return float(bb[2] - bb[0])


def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> List[str]:
    """Bungkus semua baris; pemotongan jumlah baris dilakukan pemanggil."""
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
    return lines


def _truncate_lines(
    lines: List[str], max_lines: int, font: ImageFont.FreeTypeFont, max_width: int
) -> Tuple[List[str], bool]:
    if len(lines) <= max_lines:
        return list(lines), False
    if max_lines < 1:
        max_lines = 1
    kept = list(lines[:max_lines])
    ell = "\u2026"
    last = kept[-1].rstrip()
    while last and _text_width(font, last + ell) > max_width:
        last = last[:-1].rstrip()
    kept[-1] = (last + ell) if last else ell
    return kept, True


def _poster_ideal_height(style: Dict[str, object], poster_size: Optional[Tuple[int, int]]) -> int:
    width = int(style["W"])
    minimum = int(style["POSTER_MIN"])
    maximum = int(style["POSTER_MAX"])
    if poster_size:
        sw, sh = poster_size
        aspect = max(1, sw) / max(1, sh)
    else:
        aspect = width / maximum
    ideal = round(width / aspect)
    return max(minimum, min(maximum, ideal))


def _poster_mode(
    box_w: int,
    box_h: int,
    poster_size: Optional[Tuple[int, int]],
    poster_transparan: bool,
) -> str:
    if poster_size is None:
        return "cover"
    if poster_transparan:
        return "alpha-contain"
    box_aspect = box_w / max(1, box_h)
    img_aspect = max(1, poster_size[0]) / max(1, poster_size[1])
    factor = max(box_aspect / img_aspect, img_aspect / box_aspect)
    return "cover" if factor <= 1.20 else "contain"


def _contain_rect(
    poster_size: Tuple[int, int], box: Tuple[int, int, int, int]
) -> Tuple[int, int, int, int]:
    box_w = box[2] - box[0]
    box_h = box[3] - box[1]
    sw, sh = poster_size
    scale = min(box_w / max(1, sw), box_h / max(1, sh))
    dw = max(1, int(round(sw * scale)))
    dh = max(1, int(round(sh * scale)))
    dx = box[0] + (box_w - dw) // 2
    dy = box[1] + (box_h - dh) // 2
    return (dx, dy, dx + dw, dy + dh)


def compute_layout(
    data: CardData,
    fonts: dict | None = None,
    *,
    poster_dipakai: bool = False,
    profile: str = "embed",
    poster_size: Optional[Tuple[int, int]] = None,
    poster_transparan: bool = False,
    step: Optional[str] = None,
) -> CardLayout:
    style = style_for_profile(profile)
    width = int(style["W"])
    max_h = int(style["MAX_H"])
    poster_min = int(style["POSTER_MIN"])
    poster_ideal = _poster_ideal_height(style, poster_size) if poster_dipakai else None

    def build(step_key: str, use_fonts: Optional[dict] = None) -> CardLayout:
        active_fonts = use_fonts if use_fonts is not None else load_fonts(1, step_key)
        sizes = FONT_STEPS[step_key]
        body_font = active_fonts["body"]
        line_h = int(sizes["tinggi baris"])
        label_to_text = int(sizes["label→teks"])

        lomba = _wrap_text(_clean_text(data.lomba, body_font), body_font, int(style["LEFT_W"]))
        hadiah = _wrap_text(_clean_text(data.hadiah, body_font), body_font, int(style["RIGHT_W"]))
        deadline = _wrap_text(_clean_text(data.deadline, body_font), body_font, int(style["DEADLINE_W"]))
        truncated = {"lomba": False, "hadiah": False, "deadline": False, "height": False}

        def measure():
            h_kolom = max(
                int(style["H_KOLOM_MIN"]),
                label_to_text + max(len(lomba), len(hadiah)) * line_h,
            )
            deadline_block = label_to_text + len(deadline) * line_h
            non_poster = (
                (int(style["GAP_POSTER"]) if poster_dipakai else 0)
                + h_kolom
                + int(style["GAP_BLOK"])
                + deadline_block
                + int(style["BOTTOM_PAD"])
            )
            return h_kolom, deadline_block, non_poster

        def over_limit(non_poster: int) -> bool:
            # Dengan poster, langkah dianggap muat hanya bila ruang poster
            # minimum (POSTER_MIN) masih tersedia di bawah MAX_H.
            if poster_dipakai:
                return non_poster + poster_min > max_h
            return non_poster > max_h

        h_kolom, deadline_block, non_poster = measure()
        # Langkah E adalah batas bawah. Bila masih meluap, baris dipangkas
        # (baris terbanyak dulu) dan dipandai, tidak pernah dipotong diam-diam.
        while over_limit(non_poster):
            pilihan = [
                (len(lomba), "lomba", int(style["LEFT_W"])),
                (len(hadiah), "hadiah", int(style["RIGHT_W"])),
                (len(deadline), "deadline", int(style["DEADLINE_W"])),
            ]
            pilihan = [item for item in pilihan if item[0] > 1]
            if not pilihan:
                truncated["height"] = True
                break
            _, key, col_w = max(pilihan, key=lambda item: item[0])
            if key == "lomba":
                lomba, cut = _truncate_lines(lomba, len(lomba) - 1, body_font, col_w)
            elif key == "hadiah":
                hadiah, cut = _truncate_lines(hadiah, len(hadiah) - 1, body_font, col_w)
            else:
                deadline, cut = _truncate_lines(deadline, len(deadline) - 1, body_font, col_w)
            truncated[key] = truncated[key] or cut
            h_kolom, deadline_block, non_poster = measure()

        if poster_dipakai:
            available = max_h - non_poster
            poster_h = min(int(poster_ideal), available)
            if poster_h < poster_min:
                # Seharusnya tidak terjadi karena over_limit() menjaga ruang.
                poster_h = poster_min
            height = poster_h + non_poster
            poster_rect: Optional[Tuple[int, int, int, int]] = (0, 0, width, poster_h)
            mode = _poster_mode(width, poster_h, poster_size, poster_transparan)
            if mode in {"contain", "alpha-contain"} and poster_size:
                poster_draw_rect = _contain_rect(poster_size, poster_rect)
            else:
                poster_draw_rect = poster_rect
            y_kolom = poster_h + int(style["GAP_POSTER"])
        else:
            poster_h = None
            height = non_poster
            poster_rect = None
            poster_draw_rect = None
            mode = "none"
            y_kolom = 0

        y_deadline = y_kolom + h_kolom + int(style["GAP_BLOK"])
        return CardLayout(
            height=height,
            poster_h=poster_h,
            poster_rect=poster_rect,
            poster_draw_rect=poster_draw_rect,
            poster_mode=mode,
            y_kolom=y_kolom,
            h_kolom=h_kolom,
            cy=y_kolom + h_kolom / 2,
            center_x=int(style["CENTER_X"]),
            left_x=int(style["LEFT_X"]),
            left_w=int(style["LEFT_W"]),
            right_x=int(style["RIGHT_X"]),
            right_w=int(style["RIGHT_W"]),
            y_deadline=y_deadline,
            deadline_x=int(style["DEADLINE_X"]),
            deadline_w=int(style["DEADLINE_W"]),
            lomba_lines=lomba,
            hadiah_lines=hadiah,
            deadline_lines=deadline,
            poster_dipakai=poster_dipakai,
            non_poster=non_poster,
            font_step=step_key,
            truncated=truncated,
        )

    if step is not None:
        layout = build(step, fonts)
    elif fonts is not None:
        layout = build("A", fonts)
    else:
        layout = None
        for key in FONT_STEPS:
            candidate = build(key)
            poster_ok = (not poster_dipakai) or ((max_h - candidate.non_poster) >= poster_min)
            if poster_ok and candidate.height <= max_h and not any(candidate.truncated.values()):
                layout = candidate
                break
        if layout is None:
            # E adalah langkah terakhir; di sini pemotongan boleh terjadi,
            # tetapi harus selalu ditandai di layout/RenderResult.
            layout = build("E")
    load_fonts(1, layout.font_step)
    return layout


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


def _make_placeholder(size: Tuple[int, int], style: Dict[str, object]) -> Image.Image:
    w, h = size
    c1, c2, c3 = [_hex_rgba(c)[:3] for c in style["PLACEHOLDER_GRADIENT"]]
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


def _load_poster_image(poster: Optional[bytes], style: Dict[str, object] | None = None):
    """Return (image_rgba | None, transparan: bool). Tidak pernah convert ke RGB."""
    if not poster:
        return None, False
    active = style or CARD_STYLE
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
        transparan = (transparent_count / (w * h)) >= float(active["ALPHA_TRANSPARENT_RATIO"])

        if transparan:
            mask = alpha.point(lambda v: 255 if v > int(active["ALPHA_CONTENT"]) else 0)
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


def render_card(data: CardData, *, placeholder_poster: bool = False,
                profile: str = "embed") -> RenderResult:
    style = style_for_profile(profile)
    width = int(style["W"])
    poster_img, poster_transparan = _load_poster_image(data.poster, style)
    poster_dipakai = poster_img is not None or placeholder_poster
    poster_size = poster_img.size if poster_img is not None else None

    layout = compute_layout(
        data,
        poster_dipakai=poster_dipakai,
        profile=profile,
        poster_size=poster_size,
        poster_transparan=poster_transparan,
    )
    sizes = FONT_STEPS[layout.font_step]
    fonts_r = load_fonts(RENDER_SCALE, layout.font_step)
    label_font = fonts_r["label"]
    body_font = fonts_r["body"]
    poster_font = _load_one(
        [
            ASSETS_FONTS / "Montserrat-Bold.ttf",
            ASSETS_FONTS / "Montserrat[wght].ttf",
        ],
        int(style["PLACEHOLDER_SIZE"]) * RENDER_SCALE,
        "Bold",
    )[0]

    W_r = width * RENDER_SCALE
    H_r = layout.height * RENDER_SCALE
    bg = style.get("bg")
    base_color = _hex_rgba(bg) if bg else (0, 0, 0, 0)
    base = Image.new("RGBA", (W_r, H_r), base_color)
    layer = Image.new("RGBA", (W_r, H_r), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")

    # Poster
    if layout.poster_rect:
        x0, y0, x1, y1 = layout.poster_rect
        pw = (x1 - x0) * RENDER_SCALE
        ph = (y1 - y0) * RENDER_SCALE
        if layout.poster_mode == "alpha-contain":
            resized, px_off, py_off = _contain_paste(poster_img, pw, ph)
            layer.alpha_composite(
                resized,
                dest=(x0 * RENDER_SCALE + px_off, y0 * RENDER_SCALE + py_off),
            )
        elif layout.poster_mode == "contain":
            resized, px_off, py_off = _contain_paste(poster_img, pw, ph)
            dx = x0 * RENDER_SCALE + px_off
            dy = y0 * RENDER_SCALE + py_off
            dw, dh = resized.size
            mask = Image.new("L", (dw, dh), 0)
            ImageDraw.Draw(mask).rounded_rectangle(
                [0, 0, dw - 1, dh - 1],
                radius=int(style["POSTER_RADIUS"]) * RENDER_SCALE,
                fill=255,
            )
            layer.paste(resized, (dx, dy), mask)
            border = max(1, int(round(int(style["POSTER_BORDER_W"]) * RENDER_SCALE)))
            draw.rounded_rectangle(
                [dx, dy, dx + dw - 1, dy + dh - 1],
                radius=int(style["POSTER_RADIUS"]) * RENDER_SCALE,
                outline=_hex_rgba(style["POSTER_BORDER"]),
                width=border,
            )
        else:
            if poster_img is not None:
                poster_draw = _cover_crop(poster_img, pw, ph)
            else:
                poster_draw = _make_placeholder((pw, ph), style)
            mask = Image.new("L", (pw, ph), 0)
            ImageDraw.Draw(mask).rounded_rectangle(
                [0, 0, pw - 1, ph - 1],
                radius=int(style["POSTER_RADIUS"]) * RENDER_SCALE,
                fill=255,
            )
            layer.paste(poster_draw, (x0 * RENDER_SCALE, y0 * RENDER_SCALE), mask)
            border = max(1, int(round(int(style["POSTER_BORDER_W"]) * RENDER_SCALE)))
            draw.rounded_rectangle(
                [x0 * RENDER_SCALE, y0 * RENDER_SCALE,
                 x1 * RENDER_SCALE - 1, y1 * RENDER_SCALE - 1],
                radius=int(style["POSTER_RADIUS"]) * RENDER_SCALE,
                outline=_hex_rgba(style["POSTER_BORDER"]),
                width=border,
            )
            if poster_img is None and placeholder_poster:
                label = "POSTER"
                spacing = int(style["PLACEHOLDER_SPACING"]) * RENDER_SCALE
                total = sum(poster_font.getlength(ch) for ch in label) + spacing * (len(label) - 1)
                bb = poster_font.getbbox(label)
                text_h = bb[3] - bb[1]
                tx = x0 * RENDER_SCALE + (pw - total) / 2
                ty = y0 * RENDER_SCALE + (ph - text_h) / 2 - bb[1]
                _draw_text_spaced(
                    draw, (tx, ty), label, poster_font,
                    _hex_rgba(style["PLACEHOLDER_TEXT"]), spacing,
                )

    label_color = _hex_rgba(style["LABEL"])
    text_color = _hex_rgba(style["TEXT"])
    label_spacing = float(sizes["jarak huruf label"]) * RENDER_SCALE
    line_h = int(sizes["tinggi baris"])
    label_to_text = int(sizes["label→teks"])
    y_k = layout.y_kolom

    _draw_text_spaced(
        draw,
        (layout.left_x * RENDER_SCALE, y_k * RENDER_SCALE),
        "CHALLANGES".upper(), label_font, label_color, label_spacing,
    )
    _draw_text_spaced(
        draw,
        (layout.right_x * RENDER_SCALE, y_k * RENDER_SCALE),
        "HADIAH".upper(), label_font, label_color, label_spacing,
    )

    for i, line in enumerate(layout.lomba_lines):
        draw.text(
            (layout.left_x * RENDER_SCALE, (y_k + label_to_text + i * line_h) * RENDER_SCALE),
            line, font=body_font, fill=text_color,
        )
    for i, line in enumerate(layout.hadiah_lines):
        draw.text(
            (layout.right_x * RENDER_SCALE, (y_k + label_to_text + i * line_h) * RENDER_SCALE),
            line, font=body_font, fill=text_color,
        )

    # Pemisah tengah: simetris terhadap cy.
    cx_r = layout.center_x * RENDER_SCALE
    cy_r = layout.cy * RENDER_SCALE
    gap = CARD_STYLE["DASH_GAP"]
    half = CARD_STYLE["DIAMOND_HALF"]
    y_top = y_k * RENDER_SCALE
    y_bot = (y_k + layout.h_kolom) * RENDER_SCALE
    dash_color = _hex_rgba(style["DASH"])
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
        fill=_hex_rgba(style["DIAMOND_LINE"]),
        width=max(1, int(round(CARD_STYLE["DIAMOND_LINE_W"] * RENDER_SCALE))),
        joint="curve",
    )
    dot_r = CARD_STYLE["DIAMOND_DOT_R"] * RENDER_SCALE
    draw.ellipse(
        [cx_r - dot_r, cy_r - dot_r, cx_r + dot_r, cy_r + dot_r],
        fill=_hex_rgba(style["DIAMOND_DOT"]),
    )

    _draw_text_spaced(
        draw,
        (layout.deadline_x * RENDER_SCALE, layout.y_deadline * RENDER_SCALE),
        "DEADLINE".upper(), label_font, label_color, label_spacing,
    )
    for i, line in enumerate(layout.deadline_lines):
        draw.text(
            (layout.deadline_x * RENDER_SCALE,
             (layout.y_deadline + label_to_text + i * line_h) * RENDER_SCALE),
            line, font=body_font, fill=text_color,
        )

    composed = Image.alpha_composite(base, layer)
    final = composed.resize(
        (width * OUTPUT_SCALE, layout.height * OUTPUT_SCALE),
        Image.LANCZOS,
    )
    buf = BytesIO()
    final.save(buf, format="PNG", optimize=True)
    return RenderResult(
        png=buf.getvalue(),
        poster_dipakai=poster_dipakai,
        poster_transparan=poster_transparan,
        layout=layout,
        truncated=layout.truncated,
    )


def render_card_png(data: CardData, *, profile: str = "embed") -> bytes:
    return render_card(data, placeholder_poster=False, profile=profile).png


def render_demo_png(*, profile: str = "embed") -> bytes:
    data = CardData(
        lomba="[Deskripsi singkat tantangan]",
        hadiah="[Hadiah yang disediakan]",
        deadline="[Tanggal dan waktu]",
        poster=None,
    )
    return render_card(data, placeholder_poster=True, profile=profile).png

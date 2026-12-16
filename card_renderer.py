from __future__ import annotations

"""Renderer kartu challenge (murni, tanpa discord/jaringan).

Emoji/karakter yang tidak ada di font dibuang sebelum render (rentang emoji umum
+ variation selector). Emoji tidak didukung secara visual.
"""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import re
from typing import List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
ASSETS_FONTS = BASE_DIR / "assets" / "fonts"

W = 480
RENDER_SCALE = 4
OUTPUT_SCALE = 2
MAX_IMAGE_PIXELS = 25_000_000

CARD_STYLE = {
    "BG": "#2B2D31",
    "POSTER_BORDER": "#4A4C52",
    "LABEL": "#F2E8D8",
    "TEXT": "#C9C9CC",
    "DASH": "#5E6068",
    "DIAMOND_LINE": "#B8B2A7",
    "DIAMOND_DOT": "#E8A36B",
    "PLACEHOLDER_GRADIENT": ("#756C62", "#4B423B", "#66584B"),
    "PLACEHOLDER_TEXT": "#A39B90",
    "POSTER_W": 480,
    "POSTER_H": 190,
    "POSTER_RADIUS": 8,
    "POSTER_BORDER_W": 1,
    "GAP_POSTER_COL": 26,
    "COL_LEFT_X": 4,
    "COL_RIGHT_X": 290,
    "COL_TEXT_W": 186,
    "DEADLINE_X": 4,
    "DEADLINE_W": 472,
    "LABEL_SIZE": 11,
    "LABEL_SPACING": 1.3,
    "TEXT_SIZE": 15,
    "LINE_H": 22,
    "PLACEHOLDER_SIZE": 28,
    "PLACEHOLDER_SPACING": 6,
    "DIAMOND_HALF": 12,
    "DIAMOND_LINE_W": 1.5,
    "DIAMOND_DOT_R": 2.5,
    "DASH_W": 2,
    "DASH_LEN": 10,
    "DASH_GAP": 8,
    "DIVIDER_X": 240,
    "MAX_LINES_COL": 6,
    "MAX_LINES_DEADLINE": 4,
    "MAX_CHARS_COL": 300,
    "MAX_CHARS_DEADLINE": 120,
    "BOTTOM_PAD": 6,
}

_FONT_WARNING_EMITTED = False


@dataclass
class CardData:
    lomba: str
    hadiah: str
    deadline: str
    poster: Optional[bytes] = None


@dataclass
class CardLayout:
    height: int
    poster_rect: Optional[Tuple[int, int, int, int]]
    y_kolom: int
    h_kolom: int
    left_x: int
    right_x: int
    diamond_center: Tuple[int, int]
    y_deadline_label: int
    y_deadline_text: int
    lomba_lines: List[str]
    hadiah_lines: List[str]
    deadline_lines: List[str]
    poster_dipakai: bool


@dataclass
class RenderResult:
    png: bytes
    poster_dipakai: bool
    layout: CardLayout


def _warn_fallback(msg: str) -> None:
    global _FONT_WARNING_EMITTED
    if not _FONT_WARNING_EMITTED:
        print(f"[card_renderer] WARNING: {msg}")
        _FONT_WARNING_EMITTED = True


def _load_font(candidates: List[Path], size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    for path in candidates:
        if path.is_file():
            try:
                font = ImageFont.truetype(str(path), size=size)
                if bold:
                    try:
                        # Variable font (Montserrat/OpenSans) supports named/axis variation.
                        names = {n.lower() for n in (font.get_variation_names() or [])}
                        if "bold" in names:
                            font.set_variation_by_name("Bold")
                        else:
                            axes = font.get_variation_axes() or []
                            # set weight axis (wght) to 700 when present
                            vals = []
                            for axis in axes:
                                if axis.get("name", "").lower() in ("weight", "wght"):
                                    vals.append(700)
                                else:
                                    vals.append(axis.get("default", 0))
                            if vals and any(a.get("name", "").lower() in ("weight", "wght") for a in axes):
                                font.set_variation_by_axes(vals)
                    except Exception:
                        pass
                return font
            except Exception:
                continue
    # system fallback
    fallbacks = [
        Path(r"C:\Windows\Fonts\DejaVuSans-Bold.ttf") if bold else Path(r"C:\Windows\Fonts\DejaVuSans.ttf"),
        Path(r"C:\Windows\Fonts\arialbd.ttf") if bold else Path(r"C:\Windows\Fonts\arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf") if bold else Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for path in fallbacks:
        if path.is_file():
            _warn_fallback(
                f"font cadangan dipakai: {path.name}. "
                "Taruh Montserrat-Bold.ttf dan OpenSans-Regular.ttf di assets/fonts/."
            )
            return ImageFont.truetype(str(path), size=size)
    _warn_fallback("font TrueType tidak ditemukan, memakai default PIL.")
    return ImageFont.load_default()


def _load_fonts() -> dict:
    bold = _load_font([
        ASSETS_FONTS / "Montserrat-Bold.ttf",
        ASSETS_FONTS / "Montserrat[wght].ttf",
    ], size=CARD_STYLE["LABEL_SIZE"], bold=True)
    regular = _load_font([
        ASSETS_FONTS / "OpenSans-Regular.ttf",
        ASSETS_FONTS / "OpenSans[wdth,wght].ttf",
        ASSETS_FONTS / "OpenSans-Regular.ttf",
    ], size=CARD_STYLE["TEXT_SIZE"], bold=False)
    poster_font = _load_font([
        ASSETS_FONTS / "Montserrat-Bold.ttf",
        ASSETS_FONTS / "Montserrat[wght].ttf",
    ], size=CARD_STYLE["PLACEHOLDER_SIZE"], bold=True)
    return {"label": bold, "text": regular, "poster": poster_font}


_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"  # symbols & pictographs extended
    "\U00002700-\U000027BF"  # dingbats
    "\U00002600-\U000026FF"  # misc symbols
    "\U0000FE00-\U0000FE0F"  # variation selectors
    "\U0001F1E6-\U0001F1FF"  # flags
    "\U0000200D"             # ZWJ
    "]+",
    flags=re.UNICODE,
)


def _clean_text(text: str | None, max_chars: int) -> str:
    s = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    s = _EMOJI_RE.sub("", s)
    # collapse >2 consecutive newlines to 2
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
        bbox = font.getbbox(text)
        return float(bbox[2] - bbox[0])


def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int, max_lines: int) -> List[str]:
    # preserve newlines as separators (max 2 consecutive already normalized)
    paragraphs = text.split("\n")
    lines: List[str] = []
    for pi, para in enumerate(paragraphs):
        words = para.split(" ") if para != "" else [""]
        # handle empty paragraph as blank line (but keep as separator)
        if para == "":
            if lines and lines[-1] != "":
                lines.append("")
            elif not lines:
                lines.append("")
            continue
        cur = ""
        for word in words:
            if word == "":
                candidate = cur
            else:
                candidate = word if not cur else cur + " " + word
            if _text_width(font, candidate) <= max_width:
                cur = candidate
                continue
            # push current
            if cur:
                lines.append(cur)
                cur = ""
            # word itself too long -> break by char
            if _text_width(font, word) > max_width:
                chunk = ""
                for ch in word:
                    cand2 = chunk + ch
                    if _text_width(font, cand2) <= max_width or not chunk:
                        chunk = cand2
                    else:
                        lines.append(chunk)
                        chunk = ch
                cur = chunk
            else:
                cur = word
        if cur != "" or (para == "" and not lines):
            lines.append(cur)
    # remove trailing empty line artifacts but keep intentional blanks
    if not lines:
        lines = ["-"]
    # enforce max lines
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1].rstrip()
        # add ellipsis, ensuring fits
        ell = "…"
        while last and _text_width(font, last + ell) > max_width:
            last = last[:-1].rstrip()
        lines[-1] = (last + ell) if last else ell
    # ensure no empty-only result
    if all(not l for l in lines):
        lines = ["-"]
    return lines

def load_fonts() -> dict:
    return _load_fonts()


def compute_layout(data: CardData, fonts: dict | None = None, *, poster_dipakai: bool = False) -> CardLayout:
    if fonts is None:
        fonts = _load_fonts()
    lomba = _clean_text(data.lomba, CARD_STYLE["MAX_CHARS_COL"])
    hadiah = _clean_text(data.hadiah, CARD_STYLE["MAX_CHARS_COL"])
    deadline = _clean_text(data.deadline, CARD_STYLE["MAX_CHARS_DEADLINE"])

    lomba_lines = _wrap_text(lomba, fonts["text"], CARD_STYLE["COL_TEXT_W"], CARD_STYLE["MAX_LINES_COL"])
    hadiah_lines = _wrap_text(hadiah, fonts["text"], CARD_STYLE["COL_TEXT_W"], CARD_STYLE["MAX_LINES_COL"])
    deadline_lines = _wrap_text(deadline, fonts["text"], CARD_STYLE["DEADLINE_W"], CARD_STYLE["MAX_LINES_DEADLINE"])

    poster_rect = None
    if poster_dipakai:
        poster_rect = (0, 0, CARD_STYLE["POSTER_W"], CARD_STYLE["POSTER_H"])
        y_kolom = CARD_STYLE["POSTER_H"] + CARD_STYLE["GAP_POSTER_COL"]  # 216
    else:
        y_kolom = 0

    max_lines = max(len(lomba_lines), len(hadiah_lines))
    h_kolom = max(66, 22 + max_lines * 22)

    diamond_center = (CARD_STYLE["DIVIDER_X"], y_kolom + h_kolom // 2)
    y_deadline_label = y_kolom + h_kolom + 22
    y_deadline_text = y_deadline_label + 22
    height = y_deadline_text + len(deadline_lines) * 22 + CARD_STYLE["BOTTOM_PAD"]

    return CardLayout(
        height=height,
        poster_rect=poster_rect,
        y_kolom=y_kolom,
        h_kolom=h_kolom,
        left_x=CARD_STYLE["COL_LEFT_X"],
        right_x=CARD_STYLE["COL_RIGHT_X"],
        diamond_center=diamond_center,
        y_deadline_label=y_deadline_label,
        y_deadline_text=y_deadline_text,
        lomba_lines=lomba_lines,
        hadiah_lines=hadiah_lines,
        deadline_lines=deadline_lines,
        poster_dipakai=poster_dipakai,
    )


def _scale(v: float) -> int:
    return int(round(v * RENDER_SCALE))


def _draw_text_spaced(draw: ImageDraw.ImageDraw, xy: Tuple[int, int], text: str,
                      font: ImageFont.FreeTypeFont, fill: str, spacing: float) -> None:
    x, y = float(xy[0]), float(xy[1])
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        try:
            w = font.getlength(ch)
        except Exception:
            bb = font.getbbox(ch)
            w = bb[2] - bb[0]
        x += w + spacing


def _parse_hex(color: str) -> Tuple[int, int, int]:
    color = color.lstrip('#')
    return tuple(int(color[i:i+2], 16) for i in (0, 2, 4))


def _make_placeholder(size: Tuple[int, int]) -> Image.Image:
    # diagonal gradient top-left to bottom-right using 3 stops
    w, h = size
    c1, c2, c3 = [_parse_hex(c) for c in CARD_STYLE["PLACEHOLDER_GRADIENT"]]
    img = Image.new('RGB', (w, h), c2)
    px = img.load()
    for y in range(h):
        for x in range(w):
            t = (x / max(1, w - 1) + y / max(1, h - 1)) / 2.0  # 0..1 diagonal
            if t < 0.5:
                tt = t / 0.5
                a, b = c1, c2
            else:
                tt = (t - 0.5) / 0.5
                a, b = c2, c3
            px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * tt) for i in range(3))
    return img


def _cover_crop(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    src_w, src_h = img.size
    if src_w <= 0 or src_h <= 0:
        return Image.new('RGB', (target_w, target_h), _parse_hex(CARD_STYLE["BG"]))
    scale = max(target_w / src_w, target_h / src_h)
    new_w = int(round(src_w * scale))
    new_h = int(round(src_h * scale))
    resized = img.resize((new_w, new_h), Image.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def _load_poster_image(poster: Optional[bytes]) -> Optional[Image.Image]:
    if not poster:
        return None
    try:
        Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
        img = Image.open(BytesIO(poster))
        # guard decompression bomb / huge images
        w, h = img.size
        if w * h > MAX_IMAGE_PIXELS:
            return None
        # animation: first frame only
        try:
            img.seek(0)
        except Exception:
            pass
        frame = img.convert('RGB')
        frame.load()  # force decode now
        img.close()
        return frame
    except Exception:
        return None


def _draw_dashed_vline(draw: ImageDraw.ImageDraw, x: int, y1: int, y2: int,
                       width: int, dash: int, gap: int, color: str) -> None:
    # dash pertama selalu mulai tepat di ujung atas segmen
    y = y1
    while y < y2:
        y_end = min(y + dash, y2)
        draw.rectangle([x - width // 2, y, x + (width - width // 2) - 1, y_end - 1], fill=color)
        y = y_end + gap

def render_card(data: CardData, *, placeholder_poster: bool = False) -> RenderResult:
    fonts_logical = _load_fonts()
    # create scaled fonts for render
    def scaled_font(candidates, size, bold=False):
        return _load_font(candidates, size=size * RENDER_SCALE, bold=bold)

    font_label = scaled_font([
        ASSETS_FONTS / "Montserrat-Bold.ttf",
        ASSETS_FONTS / "Montserrat[wght].ttf",
    ], CARD_STYLE["LABEL_SIZE"], bold=True)
    font_text = scaled_font([
        ASSETS_FONTS / "OpenSans-Regular.ttf",
        ASSETS_FONTS / "OpenSans[wdth,wght].ttf",
    ], CARD_STYLE["TEXT_SIZE"], bold=False)
    font_poster = scaled_font([
        ASSETS_FONTS / "Montserrat-Bold.ttf",
        ASSETS_FONTS / "Montserrat[wght].ttf",
    ], CARD_STYLE["PLACEHOLDER_SIZE"], bold=True)

    poster_img = _load_poster_image(data.poster)
    poster_dipakai = poster_img is not None or placeholder_poster
    # placeholder poster counts as "poster dipakai" for demo layout? Spec says:
    # "Placeholder ... HANYA dipakai oleh render_demo_png()" and "Kalau poster None,
    # BLOK POSTER DIHILANGKAN..." but demo uses placeholder poster aktif.
    # So demo should behave as with poster block present.
    layout = compute_layout(data, fonts_logical, poster_dipakai=poster_dipakai)

    W_r = _scale(W)
    H_r = _scale(layout.height)
    bg = CARD_STYLE["BG"]
    img = Image.new('RGB', (W_r, H_r), _parse_hex(bg))
    draw = ImageDraw.Draw(img)

    # Poster
    if layout.poster_rect:
        x0, y0, x1, y1 = [_scale(v) for v in layout.poster_rect]
        pw, ph = x1 - x0, y1 - y0
        radius = _scale(CARD_STYLE["POSTER_RADIUS"])
        border = max(1, _scale(CARD_STYLE["POSTER_BORDER_W"]))

        if poster_img is not None:
            poster_resized = _cover_crop(poster_img, pw, ph)
        else:
            # placeholder gradient (demo only)
            poster_resized = _make_placeholder((pw, ph))

        # rounded mask
        mask = Image.new('L', (pw, ph), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=radius, fill=255)
        img.paste(poster_resized, (x0, y0), mask)

        # border
        draw.rounded_rectangle([x0, y0, x1 - 1, y1 - 1], radius=radius,
                               outline=_parse_hex(CARD_STYLE["POSTER_BORDER"]), width=border)

        # placeholder text only for demo placeholder
        if poster_img is None and placeholder_poster:
            label = "POSTER"
            spacing = CARD_STYLE["PLACEHOLDER_SPACING"] * RENDER_SCALE
            # measure total width
            total_w = 0.0
            for i, ch in enumerate(label):
                total_w += _text_width(font_poster, ch)
                if i < len(label) - 1:
                    total_w += spacing
            tx = x0 + (pw - total_w) / 2
            ty = y0 + (ph - (font_poster.size if hasattr(font_poster, 'size') else CARD_STYLE['PLACEHOLDER_SIZE']*RENDER_SCALE)) / 2
            # better vertical centering using bbox
            bbox = font_poster.getbbox("POSTER")
            th = bbox[3] - bbox[1]
            ty = y0 + (ph - th) / 2 - bbox[1]
            _draw_text_spaced(draw, (tx, ty), label, font_poster,
                              CARD_STYLE["PLACEHOLDER_TEXT"], spacing)

    # Labels
    label_color = CARD_STYLE["LABEL"]
    label_spacing = CARD_STYLE["LABEL_SPACING"] * RENDER_SCALE
    y_k = layout.y_kolom
    _draw_text_spaced(draw, (_scale(layout.left_x), _scale(y_k)), "LOMBA", font_label, label_color, label_spacing)
    _draw_text_spaced(draw, (_scale(layout.right_x), _scale(y_k)), "HADIAH", font_label, label_color, label_spacing)

    # Body text
    text_color = CARD_STYLE["TEXT"]
    line_h = CARD_STYLE["LINE_H"]
    for i, line in enumerate(layout.lomba_lines):
        draw.text((_scale(layout.left_x), _scale(y_k + 22 + i * line_h)), line, font=font_text, fill=text_color)
    for i, line in enumerate(layout.hadiah_lines):
        draw.text((_scale(layout.right_x), _scale(y_k + 22 + i * line_h)), line, font=font_text, fill=text_color)

    # Divider
    cx, cy = layout.diamond_center
    cxr, cyr = _scale(cx), _scale(cy)
    half = _scale(CARD_STYLE["DIAMOND_HALF"])
    # dashed segments
    top_y = _scale(y_k)
    bot_y = _scale(y_k + layout.h_kolom)
    gap_around = _scale(12 + 8)
    seg1_end = cyr - gap_around
    seg2_start = cyr + gap_around
    dash_w = max(1, _scale(CARD_STYLE["DASH_W"]))
    dash_len = _scale(CARD_STYLE["DASH_LEN"])
    dash_gap = _scale(CARD_STYLE["DASH_GAP"])
    if seg1_end > top_y:
        _draw_dashed_vline(draw, cxr, top_y, seg1_end, dash_w, dash_len, dash_gap, CARD_STYLE["DASH"])
    if bot_y > seg2_start:
        _draw_dashed_vline(draw, cxr, seg2_start, bot_y, dash_w, dash_len, dash_gap, CARD_STYLE["DASH"])

    # diamond (rotated square)
    diamond = [(cxr, cyr - half), (cxr + half, cyr), (cxr, cyr + half), (cxr - half, cyr)]
    line_w = max(1, int(round(CARD_STYLE["DIAMOND_LINE_W"] * RENDER_SCALE)))
    draw.polygon(diamond, fill=_parse_hex(bg), outline=_parse_hex(CARD_STYLE["DIAMOND_LINE"]))
    # redraw outline with width by drawing lines (polygon outline width support varies)
    draw.line(diamond + [diamond[0]], fill=_parse_hex(CARD_STYLE["DIAMOND_LINE"]), width=line_w, joint="curve")
    # center dot
    dot_r = max(1, int(round(CARD_STYLE["DIAMOND_DOT_R"] * RENDER_SCALE)))
    draw.ellipse([cxr - dot_r, cyr - dot_r, cxr + dot_r, cyr + dot_r], fill=_parse_hex(CARD_STYLE["DIAMOND_DOT"]))

    # Deadline
    _draw_text_spaced(draw, (_scale(CARD_STYLE["DEADLINE_X"]), _scale(layout.y_deadline_label)),
                      "DEADLINE", font_label, label_color, label_spacing)
    for i, line in enumerate(layout.deadline_lines):
        draw.text((_scale(CARD_STYLE["DEADLINE_X"]), _scale(layout.y_deadline_text + i * line_h)),
                  line, font=font_text, fill=text_color)

    # downscale
    out_w = W * OUTPUT_SCALE
    out_h = layout.height * OUTPUT_SCALE
    out = img.resize((out_w, out_h), Image.LANCZOS)

    buf = BytesIO()
    out.save(buf, format='PNG')
    return RenderResult(png=buf.getvalue(), poster_dipakai=poster_dipakai, layout=layout)

def render_card_png(data: CardData) -> bytes:
    """Render kartu menjadi PNG bytes. Jika poster invalid, render tanpa poster."""
    return render_card(data, placeholder_poster=False).png


def render_demo_png() -> bytes:
    """Render demo dengan data mockup + placeholder poster aktif."""
    data = CardData(
        lomba="[Deskripsi singkat tantangan]",
        hadiah="[Hadiah yang disediakan]",
        deadline="[Tanggal dan waktu]",
        poster=None,
    )
    return render_card(data, placeholder_poster=True).png

import os
import random
import unittest
from io import BytesIO
from unittest.mock import patch

from PIL import Image, ImageDraw

import card_renderer as cr
from card_renderer import (
    CARD_PROFILES,
    CARD_STYLE,
    FONT_INFO,
    FONT_STEPS,
    MAX_H,
    OUTPUT_SCALE,
    RENDER_SCALE,
    W,
    CardData,
    _env_scale,
    _text_width,
    compute_layout,
    geometry_for_width,
    load_fonts,
    render_card,
    render_demo_png,
)


def _px(img, x, y):
    return img.getpixel((x, y))


def _png(img):
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _new_poster_rgba():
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
    return img


class TestCardRenderer5B(unittest.TestCase):
    def _render(self, lomba="Juara 1", hadiah="Voucher 50K", deadline="31 Des 2026",
                poster=None, placeholder=False, profile="embed"):
        return render_card(
            CardData(lomba=lomba, hadiah=hadiah, deadline=deadline, poster=poster),
            placeholder_poster=placeholder,
            profile=profile,
        )

    def test_a_profiles_and_resolution(self):
        self.assertIn(OUTPUT_SCALE, (2, 3, 4))
        self.assertEqual(RENDER_SCALE, 2 * OUTPUT_SCALE)
        for profile, spec in CARD_PROFILES.items():
            with self.subTest(profile=profile):
                res = self._render(profile=profile)
                img = Image.open(BytesIO(res.png))
                self.assertEqual(img.mode, "RGBA")
                self.assertEqual(img.size, (spec["W"] * OUTPUT_SCALE, res.layout.height * OUTPUT_SCALE))
                self.assertLessEqual(res.layout.height, spec["MAX_H"])
                self.assertEqual(res.truncated, res.layout.truncated)

    def test_b_env_scale_values(self):
        for raw, expected in [("2", 2), ("3", 3), ("4", 4), ("5", 3), ("x", 3), ("", 3)]:
            with self.subTest(raw=raw):
                with patch.dict(os.environ, {"CHALLENGE_CARD_SCALE": raw}):
                    self.assertEqual(_env_scale(), expected)

    def test_c_geometry(self):
        g400 = geometry_for_width(400)
        self.assertEqual(
            (g400["LEFT_X"], g400["LEFT_W"], g400["CENTER_X"],
             g400["RIGHT_X"], g400["RIGHT_W"], g400["DEADLINE_W"]),
            (4, 168, 192, 236, 160, 392),
        )
        g550 = geometry_for_width(550)
        self.assertEqual(
            (g550["LEFT_X"], g550["LEFT_W"], g550["CENTER_X"],
             g550["RIGHT_X"], g550["RIGHT_W"], g550["DEADLINE_W"]),
            (4, 240, 264, 308, 238, 542),
        )
        # 6A: POSTER_MIN = round(0.20 * W)
        self.assertEqual(g400["POSTER_MIN"], 80)
        self.assertEqual(g550["POSTER_MIN"], 110)
        self.assertEqual(g400["POSTER_MAX"], 170)
        self.assertEqual(g550["POSTER_MAX"], 234)

        L = self._render().layout
        self.assertEqual(L.left_x, 4)
        self.assertEqual(L.left_w, 168)
        self.assertEqual(L.right_x, 236)
        self.assertEqual(L.right_w, 160)
        self.assertEqual(L.center_x, 192)
        self.assertEqual(L.deadline_x, 4)
        self.assertEqual(L.deadline_w, 392)
        self.assertAlmostEqual(L.cy, L.y_kolom + L.h_kolom / 2)
        self.assertGreaterEqual(L.h_kolom, CARD_STYLE["H_KOLOM_MIN"])

    def test_d_font_steps_and_medium_body(self):
        for key, sizes in FONT_STEPS.items():
            with self.subTest(step=key):
                fonts = load_fonts(1, key)
                self.assertEqual(fonts["body"].size, sizes["isi"])
                self.assertEqual(fonts["label"].size, sizes["label"])
                self.assertEqual(FONT_INFO["body"]["style"], "Medium")
                self.assertEqual(FONT_INFO["body"]["step"], key)
                self.assertIn("OpenSans-Medium.ttf", str(FONT_INFO["body"]["path"]))
                self.assertEqual(FONT_INFO["label"]["style"], "Bold")

    def test_e_adaptive_steps(self):
        short = self._render()
        self.assertEqual(short.layout.font_step, "A")
        self.assertFalse(any(short.truncated.values()))

        data = CardData("word " * 50, "prize " * 50, "31 Des 2026 " * 6)
        steps = {key: compute_layout(data, step=key) for key in FONT_STEPS}
        self.assertLessEqual(steps["E"].height, steps["A"].height)
        chosen = render_card(data)
        self.assertIn(chosen.layout.font_step, FONT_STEPS)
        self.assertLessEqual(chosen.layout.height, MAX_H)
        if any(chosen.truncated.values()):
            self.assertEqual(chosen.layout.font_step, "E")

    def test_f_truncation_is_reported(self):
        # Tidak ada lagi batas MAX_CHARS diam-diam di _clean_text.
        self.assertEqual(len(cr._clean_text("A" * 350)), 350)
        teks_cukup = ("word " * 50).strip()
        cukup = self._render(lomba=teks_cukup, hadiah="x", deadline="y")
        self.assertEqual(
            len("".join(cukup.layout.lomba_lines).replace(" ", "")),
            len(teks_cukup.replace(" ", "")),
        )
        self.assertFalse(cukup.truncated["lomba"])

        penuh = self._render(lomba="word " * 150, hadiah="prize " * 150, deadline="z " * 100)
        self.assertTrue(any(penuh.truncated.values()))
        for key in ("lomba", "hadiah", "deadline"):
            if penuh.truncated[key]:
                self.assertTrue(penuh.layout.__dict__[f"{key}_lines"][-1].endswith("\u2026"))
        self.assertIs(penuh.truncated, penuh.layout.truncated)

    def test_g_transparency_corners(self):
        res = self._render()
        img = Image.open(BytesIO(res.png))
        self.assertLessEqual(_px(img, 2, 2)[3], 5)
        self.assertLessEqual(_px(img, 2, img.height - 3)[3], 5)
        self.assertLessEqual(_px(img, img.width - 3, 2)[3], 5)

    def test_h_diamond_and_dash_symmetry(self):
        res = self._render("A" * 120, "B" * 120, "C")
        img = Image.open(BytesIO(res.png))
        L = res.layout
        x = L.center_x * OUTPUT_SCALE
        y = int(round(L.cy * OUTPUT_SCALE))
        p = _px(img, x, y)
        self.assertGreaterEqual(p[3], 200)
        expected = CARD_STYLE["DIAMOND_DOT"].lstrip("#")
        er, eg, eb = (int(expected[i:i + 2], 16) for i in (0, 2, 4))
        self.assertLess(abs(p[0] - er), 45)
        self.assertLess(abs(p[1] - eg), 45)
        self.assertLess(abs(p[2] - eb), 45)

        tx = (L.center_x + CARD_STYLE["DIAMOND_HALF"]) * OUTPUT_SCALE
        found = any(
            _px(img, tx + dx, y + dy)[3] > 100
            for dx in range(-3, 4)
            for dy in range(-3, 4)
        )
        self.assertTrue(found)

        cy = L.cy * OUTPUT_SCALE
        y0 = int(round(L.y_kolom * OUTPUT_SCALE))
        y1 = int(round((L.y_kolom + L.h_kolom) * OUTPUT_SCALE))
        band = (CARD_STYLE["DIAMOND_HALF"] + 2) * OUTPUT_SCALE
        pairs = good = 0
        for yy in range(y0, y1):
            if abs(yy - cy) <= band:
                continue
            mirror = int(round(2 * cy - yy))
            if not (y0 <= mirror < y1):
                continue
            a = _px(img, x, yy)[3]
            b = _px(img, x, mirror)[3]
            pairs += 1
            if abs(a - b) <= 40:
                good += 1
        self.assertGreater(pairs, 0)
        self.assertGreaterEqual(good / pairs, 0.95)

    def test_i_new_colors_and_labels(self):
        self.assertEqual(CARD_STYLE["TEXT"], "#EDEEF0")
        self.assertEqual(CARD_STYLE["LABEL"], "#F7EEDF")
        self.assertEqual(CARD_STYLE["DASH"], "#8E9097")
        self.assertEqual(CARD_STYLE["DIAMOND_LINE"], "#D8D2C6")

        seen = []
        original = cr._draw_text_spaced

        def spy(draw, xy, text, font, fill, spacing):
            seen.append(text)
            return original(draw, xy, text, font, fill, spacing)

        with patch.object(cr, "_draw_text_spaced", side_effect=spy):
            self._render()
        self.assertIn("CHALLANGES", seen)
        self.assertIn("HADIAH", seen)
        self.assertIn("DEADLINE", seen)
        self.assertNotIn("LOMBA", seen)

    def test_j_poster_modes(self):
        cover = self._render(poster=_png(Image.new("RGB", (640, 250), (58, 58, 58))))
        self.assertEqual(cover.layout.poster_mode, "cover")
        self.assertEqual(cover.layout.poster_draw_rect, cover.layout.poster_rect)

        tall = self._render(poster=_png(Image.new("RGB", (300, 1200), (58, 58, 58))))
        self.assertEqual(tall.layout.poster_mode, "contain")
        self.assertLess(
            tall.layout.poster_draw_rect[2] - tall.layout.poster_draw_rect[0],
            tall.layout.poster_rect[2] - tall.layout.poster_rect[0],
        )

        alpha = self._render(poster=_png(_new_poster_rgba()))
        self.assertTrue(alpha.poster_transparan)
        self.assertEqual(alpha.layout.poster_mode, "alpha-contain")

        none = self._render()
        self.assertEqual(none.layout.poster_mode, "none")
        self.assertIsNone(none.layout.poster_rect)
        self.assertIsNone(none.layout.poster_draw_rect)

    def test_k_contain_border_on_image_itself(self):
        res = self._render(poster=_png(Image.new("RGB", (300, 1200), (58, 58, 58))))
        img = Image.open(BytesIO(res.png))
        L = res.layout
        dx, dy, ex, ey = L.poster_draw_rect
        self.assertEqual(L.poster_mode, "contain")
        self.assertLessEqual(abs((dx + ex) / 2 - W / 2), 1)

        mid_y = int(round((dy + ey) / 2 * OUTPUT_SCALE))
        self.assertGreater(_px(img, dx * OUTPUT_SCALE + 1, mid_y)[3], 100)
        self.assertLessEqual(_px(img, 2 * OUTPUT_SCALE, mid_y)[3], 5)

    def test_l_transparent_poster_alpha(self):
        res = self._render(poster=_png(_new_poster_rgba()))
        img = Image.open(BytesIO(res.png))
        L = res.layout
        dx, dy, ex, ey = L.poster_draw_rect
        outside_x = (dx - 3) * OUTPUT_SCALE
        mid_y = int(round((dy + ey) / 2 * OUTPUT_SCALE))
        self.assertLessEqual(_px(img, outside_x, mid_y)[3], 5)
        cx = int(round((dx + ex) / 2 * OUTPUT_SCALE))
        self.assertGreaterEqual(_px(img, cx, mid_y)[3], 250)

    def test_m_extreme_inputs_stay_inside_columns(self):
        cases = [
            ("A" * 300, "B" * 300, "C" * 160),
            ("😀😀😀", "🎉🎊", "📅"),
            ("", "", ""),
            ("éèêëáàâäçñüöåæø", "ÉÈÊË", "ÅÆØ"),
            ("a\n\n\n\n\n\n\n\n\n\nb", "x\n\n\n\n\n\n\n\n\n\ny", "z\n\n\n\n\n\n\n\n\n\nw"),
        ]
        for lomba, hadiah, deadline in cases:
            with self.subTest(lomba=lomba[:10]):
                res = self._render(lomba, hadiah, deadline)
                img = Image.open(BytesIO(res.png))
                self.assertEqual(img.mode, "RGBA")
                self.assertLessEqual(res.layout.height, MAX_H)
                fonts = load_fonts(1, res.layout.font_step)
                for lines, width in [
                    (res.layout.lomba_lines, res.layout.left_w),
                    (res.layout.hadiah_lines, res.layout.right_w),
                    (res.layout.deadline_lines, res.layout.deadline_w),
                ]:
                    for line in lines:
                        self.assertLessEqual(_text_width(fonts["body"], line), width + 1)

    def test_n_demo_png(self):
        img = Image.open(BytesIO(render_demo_png()))
        self.assertEqual(img.mode, "RGBA")
        self.assertEqual(img.width, W * OUTPUT_SCALE)



class TestCardRenderer6A(unittest.TestCase):
    def _poster_ramai(self):
        # 6A: opak sintetis 1200x390 #3A3A3A + persegi panjang #E8DCC8 di tengah
        img = Image.new('RGB', (1200, 390), (0x3A, 0x3A, 0x3A))
        ImageDraw.Draw(img).rectangle((300, 110, 900, 280), fill=(0xE8, 0xDC, 0xC8))
        buf = BytesIO(); img.save(buf, format='PNG'); return buf.getvalue()

    def _data_ramai(self):
        return CardData(
            lomba="Tulis cerita 3 kalimat\n- Tema: hujan di kafe\n- Kirim di thread ini\n- Tanpa akun anonim\n#jangan-chat",
            hadiah="400 EXP + 75 koin\nRole 'Penjaga Cerita'\nDitampilkan di gallery #interface",
            deadline="26 Des 2026, 23:00 WIB\nentry per anggota #general",
            poster=self._poster_ramai(),
        )

    def _data_pendek(self):
        return CardData(
            lomba="sadddddddddd",
            hadiah="asddddddddd",
            deadline="sadddddddddddddddd",
            poster=self._poster_ramai(),
        )

    def test_6a_a_ramai_embed_poster_min_or_truncated(self):
        res = render_card(self._data_ramai(), profile='embed')
        L = res.layout
        # poster_h >= 80 ATAU truncated True; height <= 300; tidak pernah poster_h < POSTER_MIN
        self.assertLessEqual(L.height, 300)
        self.assertTrue((L.poster_h is not None and L.poster_h >= 80) or any(res.truncated.values()))
        # never poster_h < POSTER_MIN on any combination where poster used
        if L.poster_h is not None:
            self.assertGreaterEqual(L.poster_h, 80)

    def test_6a_b_ramai_attachment_poster_and_height(self):
        res = render_card(self._data_ramai(), profile='attachment')
        L = res.layout
        self.assertGreaterEqual(L.poster_h, 110)
        self.assertLessEqual(L.height, 340)
        # Cetak langkah yang terpilih (berguna saat run test -v)
        print(f"\n[kasus_ramai attachment] step={L.font_step} poster_h={L.poster_h} height={L.height} truncated={res.truncated}")

    def test_6a_c_pendek_attachment_step_a(self):
        res = render_card(self._data_pendek(), profile='attachment')
        self.assertEqual(res.layout.font_step, 'A')
        self.assertFalse(any(res.truncated.values()))

    def test_6a_d_constants_w400_w550(self):
        g400 = geometry_for_width(400)
        g550 = geometry_for_width(550)
        self.assertEqual((g400['LEFT_X'], g400['LEFT_W'], g400['CENTER_X'], g400['RIGHT_X'], g400['RIGHT_W'], g400['DEADLINE_W']), (4,168,192,236,160,392))
        self.assertEqual((g550['LEFT_X'], g550['LEFT_W'], g550['CENTER_X'], g550['RIGHT_X'], g550['RIGHT_W'], g550['DEADLINE_W']), (4,240,264,308,238,542))
        self.assertEqual(g400['POSTER_MIN'], 80)
        self.assertEqual(g550['POSTER_MIN'], 110)

    def test_6a_e_missing_glyph_cleaned_and_gap(self):
        from card_renderer import _clean_text
        for ch in ["・", "┃", "｜", "│", "💬"]:
            cleaned = _clean_text("Kumpul di #" + ch + "fotpic")
            self.assertEqual(cleaned, "Kumpul di #fotpic", msg=f"char {repr(ch)}")

        # spasi yang memang diketik biasa tidak berubah
        self.assertEqual(_clean_text("Kumpul di fotpic"), "Kumpul di fotpic")

        # Pada render, celah antara "#" dan "f" <= 3 satuan (bounding box piksel non-transparan)
        # Render teks terisolasi untuk mengukur celah.
        fonts = load_fonts(1, 'A')
        font = fonts['body']
        img = Image.new('RGBA', (400, 80), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        # simulate cleaned text drawing
        text = _clean_text("Kumpul di #\u30FBfotpic", font)  # ・ is missing glyph in OpenSans
        self.assertEqual(text, "Kumpul di #fotpic")
        draw.text((10, 20), text, font=font, fill=(255, 255, 255, 255))
        # find bbox columns of '#' and following 'f'
        # locate '#' x position by measuring prefix
        prefix = "Kumpul di "
        prefix_w = _text_width(font, prefix)
        hash_x = 10 + int(prefix_w)
        # scan for non-transparent pixels: find right edge of '#' block and left edge of 'f' block
        # around the hash area
        bbox = img.getbbox()
        self.assertIsNotNone(bbox)
        # find gap: look at row band where text is
        y0, y1 = 20, 20 + font.size + 10
        # columns with any non-transparent pixel in text band
        cols = []
        for x in range(img.width):
            has = False
            for y in range(max(0,y0), min(img.height,y1)):
                if img.getpixel((x,y))[3] > 10:
                    has = True; break
            if has:
                cols.append(x)
        # identify gap between the '#' glyph and the 'f' glyph
        # '#' is drawn at hash_x; find end of hash ink and start of next ink
        # split columns into contiguous runs
        runs = []
        if cols:
            run_start = cols[0]; prev = cols[0]
            for c in cols[1:]:
                if c == prev + 1:
                    prev = c
                else:
                    runs.append((run_start, prev))
                    run_start = c; prev = c
            runs.append((run_start, prev))
        # find the run that contains hash_x (the '#') and the next run ('f')
        hash_run_idx = None
        for i,(a,b) in enumerate(runs):
            if a <= hash_x + 2 <= b + 2:
                hash_run_idx = i
                break
        if hash_run_idx is None:
            # fallback: find nearest run starting near hash_x
            for i,(a,b) in enumerate(runs):
                if abs(a - hash_x) <= font.size:
                    hash_run_idx = i
                    break
        self.assertIsNotNone(hash_run_idx, f"could not find hash run, runs={runs[:8]}")
        if hash_run_idx is not None and hash_run_idx + 1 < len(runs):
            gap = runs[hash_run_idx+1][0] - runs[hash_run_idx][1] - 1
            self.assertLessEqual(gap, 3, f"gap too wide: {gap}px runs={runs[:8]}")

    def test_6a_no_poster_min_never_below(self):
        # Ensure poster_h never < POSTER_MIN on any step when poster used (embed & attachment)
        poster = self._poster_ramai()
        data = self._data_ramai()
        for profile in ('embed', 'attachment'):
            min_h = round(0.20 * CARD_PROFILES[profile]['W'])
            for step in FONT_STEPS:
                L = compute_layout(data, poster_dipakai=True, profile=profile, poster_size=(1200, 390), step=step)
                self.assertIsNotNone(L.poster_h)
                self.assertGreaterEqual(L.poster_h, min_h, msg=f"{profile} step {step}")
            res = render_card(data, profile=profile)
            self.assertIsNotNone(res.layout.poster_h)
            self.assertGreaterEqual(res.layout.poster_h, min_h)

if __name__ == "__main__":
    unittest.main()

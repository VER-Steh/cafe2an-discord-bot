import os
import random
import unittest
from io import BytesIO
from unittest.mock import patch

from PIL import Image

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
        g520 = geometry_for_width(520)
        self.assertEqual(
            (g520["LEFT_X"], g520["LEFT_W"], g520["CENTER_X"],
             g520["RIGHT_X"], g520["RIGHT_W"], g520["DEADLINE_W"]),
            (4, 226, 250, 294, 222, 512),
        )
        self.assertEqual(g400["POSTER_MIN"], 72)
        self.assertEqual(g400["POSTER_MAX"], 170)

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


if __name__ == "__main__":
    unittest.main()

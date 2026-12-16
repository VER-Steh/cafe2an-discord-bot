import io
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PIL import Image

from card_renderer import (
    CARD_STYLE,
    CardData,
    compute_layout,
    load_fonts,
    render_card,
    render_demo_png,
)


def _px(img, x, y):
    return img.getpixel((x, y))[:3]


def _close(c1, c2, tol=3):
    return all(abs(int(a) - int(b)) <= tol for a, b in zip(c1, c2))


def _diff(c1, c2):
    return max(abs(int(a) - int(b)) for a, b in zip(c1, c2))


def _hex(color):
    color = color.lstrip('#')
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


BG = _hex(CARD_STYLE['BG'])
DOT = _hex(CARD_STYLE['DIAMOND_DOT'])


class CardRendererTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fonts = load_fonts()

    def _render(self, data, placeholder=False):
        return render_card(data, placeholder_poster=placeholder)

    def test_a_size(self):
        data = CardData('lomba', 'hadiah', 'deadline', None)
        res = self._render(data)
        img = Image.open(io.BytesIO(res.png))
        self.assertEqual(img.size[0], 960)
        self.assertEqual(img.size[1], res.layout.height * 2)

    def test_b_geometry(self):
        data = CardData('lomba', 'hadiah', 'deadline', b'fake')
        layout = compute_layout(data, self.fonts, poster_dipakai=True)
        self.assertEqual(layout.poster_rect, (0, 0, 480, 190))
        self.assertEqual(layout.y_kolom, 216)
        self.assertEqual(layout.left_x, 4)
        self.assertEqual(layout.right_x, 290)
        self.assertEqual(layout.diamond_center[0], 240)
        self.assertEqual(layout.diamond_center[1], layout.y_kolom + layout.h_kolom // 2)
        self.assertGreaterEqual(layout.h_kolom, 66)
        self.assertGreater(layout.y_deadline_label, layout.y_kolom + layout.h_kolom)

        layout2 = compute_layout(data, self.fonts, poster_dipakai=False)
        self.assertEqual(layout2.y_kolom, 0)
        self.assertIsNone(layout2.poster_rect)

    def test_c_background_corner(self):
        res = self._render(CardData('lomba', 'hadiah', 'deadline', None))
        img = Image.open(io.BytesIO(res.png))
        px = _px(img, 2, img.size[1] - 3)
        self.assertTrue(_close(px, BG, 3), px)

    def test_d_diamond_dot(self):
        res = self._render(CardData('lomba', 'hadiah', 'deadline', None))
        img = Image.open(io.BytesIO(res.png))
        cx, cy = res.layout.diamond_center
        px = _px(img, cx * 2, cy * 2)
        self.assertTrue(_close(px, DOT, 45), px)

    def test_e_diamond_tip(self):
        res = self._render(CardData('lomba', 'hadiah', 'deadline', None))
        img = Image.open(io.BytesIO(res.png))
        cx, cy = res.layout.diamond_center
        tipx, tipy = (cx + 12) * 2, cy * 2
        found = False
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                x = tipx + dx
                y = tipy + dy
                if 0 <= x < img.size[0] and 0 <= y < img.size[1]:
                    if _diff(_px(img, x, y), BG) > 40:
                        found = True
                        break
            if found:
                break
        self.assertTrue(found, 'diamond right tip not found')

    def test_f_dashed_line(self):
        # use taller content so the dash pattern has room (multiple dashes/gaps)
        long_text = "baris satu dua tiga\nbaris empat lima enam\nbaris tujuh delapan sembilan"
        res = self._render(CardData(long_text, long_text, 'deadline', None))
        img = Image.open(io.BytesIO(res.png))
        cx, cy = res.layout.diamond_center
        y_start = res.layout.y_kolom * 2
        y_end = (cy - 20) * 2
        non_bg = 0
        total = 0
        transitions = 0
        prev_on = None
        for y in range(y_start, y_end):
            on = False
            for dx in (-2, -1, 0, 1, 2):
                px = _px(img, cx * 2 + dx, y)
                if _diff(px, BG) > 30:
                    on = True
                    break
            total += 1
            if on:
                non_bg += 1
            if prev_on is not None and on != prev_on:
                transitions += 1
            prev_on = on
        ratio = non_bg / max(1, total)
        self.assertGreaterEqual(ratio, 0.35, ratio)
        self.assertLessEqual(ratio, 0.75, ratio)
        self.assertGreaterEqual(transitions, 2, transitions)

    def test_g_empty_zones(self):
        res = self._render(CardData('lomba singkat', 'hadiah singkat', 'deadline', None))
        img = Image.open(io.BytesIO(res.png))
        y0 = res.layout.y_kolom * 2
        y1 = (res.layout.y_kolom + res.layout.h_kolom) * 2
        for x_log in list(range(198, 225)) + list(range(256, 287)):
            x = x_log * 2
            for y in range(y0, y1, 2):
                px = _px(img, x, y)
                self.assertTrue(_close(px, BG, 3), (x_log, y, px))

    def test_h_text_not_outside_columns(self):
        res = self._render(CardData('lomba teks panjang untuk uji kolom kiri', 'hadiah teks panjang untuk uji kolom kanan', 'deadline', None))
        img = Image.open(io.BytesIO(res.png))
        y0 = res.layout.y_kolom * 2
        y1 = (res.layout.y_kolom + res.layout.h_kolom) * 2
        left_xs = []
        right_xs = []
        # exclude divider/diamond zone around center (240px logical = 480px)
        divider_lo = (240 - 16) * 2
        divider_hi = (240 + 16) * 2
        for x in range(0, 960):
            if divider_lo <= x <= divider_hi:
                continue
            for y in range(y0, y1, 2):
                if _diff(_px(img, x, y), BG) > 35:
                    if x < divider_lo:
                        left_xs.append(x)
                    elif x > divider_hi:
                        right_xs.append(x)
        if left_xs:
            self.assertGreaterEqual(min(left_xs), 4 * 2 - 2)
            self.assertLessEqual(max(left_xs), 194 * 2 + 4)
        if right_xs:
            self.assertGreaterEqual(min(right_xs), 290 * 2 - 4)
            self.assertLessEqual(max(right_xs), 476 * 2 + 2)

    def test_i_extreme_cases(self):
        # long no-space text
        data = CardData('A' * 300, 'B' * 300, 'C' * 120, None)
        res = self._render(data)
        self.assertTrue(len(res.png) > 100)
        # many newlines
        data2 = CardData("baris\n" * 10, "x\n" * 10, "d\n" * 10, None)
        res2 = self._render(data2)
        self.assertLessEqual(len(res2.layout.lomba_lines), 6)
        self.assertTrue(res2.layout.lomba_lines[-1].endswith('\u2026'))
        # empty
        res3 = self._render(CardData('', '', '', None))
        self.assertEqual(res3.layout.lomba_lines, ['-'])
        # accented / Indonesian
        res4 = self._render(CardData('lomba caf\u00e9 na\u00efve', 'hadiah Rp 1.000,\u2014', '20 D\u00e9s 2026', None))
        self.assertTrue(len(res4.png) > 100)
        # emoji stripped without error
        res5 = self._render(CardData('halo \U0001F600\U0001F525', 'hadiah \U0001F381', 'besok \u23F0', None))
        self.assertTrue(len(res5.png) > 100)

    def test_j_poster_cases(self):
        def mk(w, h, color):
            buf = io.BytesIO()
            Image.new('RGB', (w, h), color).save(buf, format='PNG')
            return buf.getvalue()

        base_no_poster = self._render(CardData('a', 'b', 'c', None))
        for size in [(1000, 1000), (300, 100), (2000, 500)]:
            res = self._render(CardData('a', 'b', 'c', mk(*size, (200, 100, 50))))
            img = Image.open(io.BytesIO(res.png))
            # poster present => same width, taller than no-poster by poster block
            self.assertEqual(img.size[0], 960)
            self.assertEqual(img.size[1], (base_no_poster.layout.height + 190 + 26) * 2)
            self.assertTrue(res.poster_dipakai)
        # garbage bytes -> fallback to no poster, no crash
        res_bad = self._render(CardData('a', 'b', 'c', b'not an image'))
        self.assertFalse(res_bad.poster_dipakai)
        self.assertTrue(len(res_bad.png) > 100)
        # >25M pixels constant guard
        from card_renderer import MAX_IMAGE_PIXELS
        self.assertEqual(MAX_IMAGE_PIXELS, 25_000_000)

    def test_k_no_poster_height(self):
        with_poster = self._render(CardData('a', 'b', 'c', None), placeholder=True)
        without = self._render(CardData('a', 'b', 'c', None), placeholder=False)
        diff = (with_poster.layout.height - without.layout.height)
        self.assertEqual(diff, 190 + 26)
        img_a = Image.open(io.BytesIO(with_poster.png))
        img_b = Image.open(io.BytesIO(without.png))
        self.assertEqual(img_a.size[1] - img_b.size[1], (190 + 26) * 2)

    def test_demo_png(self):
        png = render_demo_png()
        img = Image.open(io.BytesIO(png))
        self.assertEqual(img.size[0], 960)
        self.assertGreater(img.size[1], 100)


if __name__ == '__main__':
    unittest.main()

import random
import unittest
from io import BytesIO

from PIL import Image

from card_renderer import (
    CARD_STYLE,
    FONT_INFO,
    MAX_H,
    OUTPUT_SCALE,
    W,
    CardData,
    compute_layout,
    load_fonts,
    render_card,
    render_demo_png,
)


def _px(img, x, y):
    return img.getpixel((x, y))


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


def _png(img):
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class TestCardRenderer4A(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fonts = load_fonts()
        print("FONT_INFO =", FONT_INFO)

    def _render(self, lomba="Juara 1", hadiah="Voucher 50K", deadline="31 Des 2026", poster=None,
                placeholder=False):
        return render_card(
            CardData(lomba=lomba, hadiah=hadiah, deadline=deadline, poster=poster),
            placeholder_poster=placeholder,
        )

    def test_a_png_size_mode_and_max_height(self):
        combos = [
            ("", "", "", False), ("", "", "", True),
            ("A" * 300, "B" * 300, "C" * 160, False),
            ("A" * 300, "B" * 300, "C" * 160, True),
            ("L\n\n\nH", "H\n\n\nD", "D\n\nE", False),
            ("L\n\n\nH", "H\n\n\nD", "D\n\nE", True),
            ("🎉 event 🎉", "🏆 hadiah 🏆", "📅 31 Des", False),
            ("🎉 event 🎉", "🏆 hadiah 🏆", "📅 31 Des", True),
            ("word " * 50, "word " * 50, "word " * 20, False),
            ("word " * 50, "word " * 50, "word " * 20, True),
            ("éèêëáàâä", "çñüö", "åæø", False),
            ("éèêëáàâä", "çñüö", "åæø", True),
            ("-" * 300, "-" * 300, "-" * 160, True),
        ]
        for lomba, hadiah, deadline, ph in combos:
            with self.subTest(lomba=lomba[:8], ph=ph):
                res = self._render(lomba, hadiah, deadline, placeholder=ph)
                img = Image.open(BytesIO(res.png))
                self.assertEqual(img.mode, "RGBA")
                self.assertEqual(img.size, (W * OUTPUT_SCALE, res.layout.height * OUTPUT_SCALE))
                self.assertLessEqual(res.layout.height, MAX_H)

    def test_b_geometry(self):
        combos = [
            ("A", "B", "C", False), ("A" * 300, "B" * 300, "C" * 160, True),
            ("L\n\n\nH", "H\n\n\nD", "D\n\nE", True), ("", "", "", True),
        ]
        for lomba, hadiah, deadline, ph in combos:
            with self.subTest(ph=ph):
                res = self._render(lomba, hadiah, deadline, placeholder=ph)
                L = res.layout
                if L.poster_h is not None:
                    self.assertTrue(96 <= L.poster_h <= 160)
                    self.assertEqual(L.y_kolom, L.poster_h + 20)
                else:
                    self.assertEqual(L.y_kolom, 0)
                self.assertEqual(L.left_x, 4)
                self.assertEqual(L.right_x, 236)
                self.assertEqual(L.center_x, 192)
                self.assertAlmostEqual(L.cy, L.y_kolom + L.h_kolom / 2)
                self.assertGreaterEqual(L.h_kolom, 56)
                self.assertLessEqual(len(L.lomba_lines), 4)
                self.assertLessEqual(len(L.hadiah_lines), 4)
                self.assertLessEqual(len(L.deadline_lines), 2)

        worst = self._render("A" * 300, "B" * 300, "C" * 160, placeholder=True)
        self.assertEqual(worst.layout.height, 300)

    def test_c_transparency_corners(self):
        for ph, poster in [(False, None), (True, _png(Image.new("RGB", (300, 300), (90, 70, 60))))]:
            with self.subTest(ph=ph):
                res = self._render(poster=poster, placeholder=ph)
                img = Image.open(BytesIO(res.png))
                self.assertLessEqual(_px(img, 2, 2)[3], 5)
                self.assertLessEqual(_px(img, 2, img.height - 3)[3], 5)
                if poster is not None:
                    self.assertLessEqual(_px(img, 1, 1)[3], 5)

    def test_d_diamond_dot(self):
        res = self._render()
        img = Image.open(BytesIO(res.png))
        x = res.layout.center_x * OUTPUT_SCALE
        y = int(round(res.layout.cy * OUTPUT_SCALE))
        p = _px(img, x, y)
        self.assertGreaterEqual(p[3], 200)
        expected = CARD_STYLE["DIAMOND_DOT"].lstrip("#")
        er, eg, eb = (int(expected[i:i + 2], 16) for i in (0, 2, 4))
        self.assertLess(abs(p[0] - er), 45)
        self.assertLess(abs(p[1] - eg), 45)
        self.assertLess(abs(p[2] - eb), 45)

    def test_e_diamond_right_tip(self):
        res = self._render()
        img = Image.open(BytesIO(res.png))
        tx = (res.layout.center_x + CARD_STYLE["DIAMOND_HALF"]) * OUTPUT_SCALE
        ty = int(round(res.layout.cy * OUTPUT_SCALE))
        found = False
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                if _px(img, tx + dx, ty + dy)[3] > 100:
                    found = True
        self.assertTrue(found)

    def test_f_dash_symmetry(self):
        res = self._render("A" * 120, "B" * 120, "C", placeholder=False)
        img = Image.open(BytesIO(res.png))
        L = res.layout
        x = L.center_x * OUTPUT_SCALE
        cy = L.cy * OUTPUT_SCALE
        y0 = int(round(L.y_kolom * OUTPUT_SCALE))
        y1 = int(round((L.y_kolom + L.h_kolom) * OUTPUT_SCALE))
        band = CARD_STYLE["DIAMOND_HALF"] + 2
        pairs = 0
        good = 0
        for y in range(y0, y1):
            if abs(y - cy) <= band * OUTPUT_SCALE:
                continue
            mirror = int(round(2 * cy - y))
            if not (y0 <= mirror < y1):
                continue
            a = _px(img, x, y)[3]
            b = _px(img, x, mirror)[3]
            pairs += 1
            if abs(a - b) <= 40:
                good += 1
        self.assertGreater(pairs, 0)
        self.assertGreaterEqual(good / pairs, 0.95)

    def test_g_empty_zones(self):
        res = self._render()
        img = Image.open(BytesIO(res.png))
        L = res.layout
        cy = L.cy
        for y in range(L.y_kolom, L.y_kolom + L.h_kolom):
            inside = abs(y - cy) <= 12
            ranges = [(176, 180), (204, 232)] if inside else [(176, 188), (196, 232)]
            for xa, xb in ranges:
                for x in range(xa * OUTPUT_SCALE, xb * OUTPUT_SCALE):
                    self.assertLessEqual(_px(img, x, y * OUTPUT_SCALE)[3], 5)

    def test_h_text_within_columns(self):
        res = self._render("A" * 300, "B" * 300, "C" * 160, placeholder=False)
        img = Image.open(BytesIO(res.png))
        L = res.layout

        def bbox_alpha(xa, xb, ya, yb):
            xa, xb, ya, yb = [v * OUTPUT_SCALE for v in (xa, xb, ya, yb)]
            crop = img.crop((xa, ya, xb, yb))
            alpha = crop.getchannel("A").point(lambda v: 255 if v > 20 else 0)
            bb = alpha.getbbox()
            if not bb:
                return None
            return (bb[0] + xa, bb[1] + ya, bb[2] + xa, bb[3] + ya)

        left = bbox_alpha(0, 173, L.y_kolom + 15, L.y_kolom + L.h_kolom)
        right = bbox_alpha(235, 397, L.y_kolom + 15, L.y_kolom + L.h_kolom)
        deadline = bbox_alpha(3, 397, L.y_deadline, min(L.y_deadline + 60, L.height))
        self.assertIsNotNone(left)
        self.assertIsNotNone(right)
        self.assertIsNotNone(deadline)
        self.assertGreaterEqual(left[0], 3 * OUTPUT_SCALE - 2)
        self.assertLessEqual(left[2], 173 * OUTPUT_SCALE + 2)
        self.assertGreaterEqual(right[0], 235 * OUTPUT_SCALE - 2)
        self.assertLessEqual(right[2], 397 * OUTPUT_SCALE + 2)
        self.assertGreaterEqual(deadline[0], 3 * OUTPUT_SCALE - 2)
        self.assertLessEqual(deadline[2], 397 * OUTPUT_SCALE + 2)

    def test_i_font_info(self):
        self.assertIn(
            FONT_INFO["label"]["style"],
            {"Bold", "ExtraBold", "Black", "SemiBold"},
        )
        if FONT_INFO["label"]["variabel"]:
            self.assertIn("Bold", str(FONT_INFO["label"]["style"]))
        print("FONT_INFO =", FONT_INFO)

    def test_j_transparent_poster_alpha(self):
        poster = _png(_new_poster_rgba())
        res = self._render(poster=poster, placeholder=False)
        img = Image.open(BytesIO(res.png))
        L = res.layout
        self.assertTrue(res.poster_transparan)
        px_h, py_h = L.poster_rect[2] * OUTPUT_SCALE, L.poster_rect[3] * OUTPUT_SCALE
        # Kotak "contain" dihitung dari bbox alpha>8 poster (421x221) dan poster_h aktif.
        poster_box_w = 421
        poster_box_h = 221
        scale = min(W / poster_box_w, L.poster_h / poster_box_h)
        contained_w = int(round(poster_box_w * scale)) * OUTPUT_SCALE
        contained_h = int(round(poster_box_h * scale)) * OUTPUT_SCALE
        left = ((px_h - contained_w) // 2)
        top = ((py_h - contained_h) // 2)
        rng = random.Random(42)
        outside = 0
        while outside < 200:
            x = rng.randrange(1, px_h - 1)
            y = rng.randrange(1, py_h - 1)
            if left <= x < left + contained_w and top <= y < top + contained_h:
                continue
            outside += 1
            self.assertLessEqual(_px(img, x, y)[3], 5)
        cx = px_h // 2
        cy = py_h // 2
        self.assertGreaterEqual(_px(img, cx, cy)[3], 250)
        white = black = total = 0
        for y in range(0, py_h, 3):
            for x in range(0, px_h, 3):
                p = _px(img, x, y)
                total += 1
                if p[3] > 20 and p[0] > 245 and p[1] > 245 and p[2] > 245:
                    white += 1
                if p[3] > 20 and p[0] < 10 and p[1] < 10 and p[2] < 10:
                    black += 1
        self.assertLess((white + black) / total, 0.01)

    def test_k_opaque_poster(self):
        poster = _png(Image.new("RGB", (300, 300), (90, 70, 60)))
        res = self._render(poster=poster)
        img = Image.open(BytesIO(res.png))
        L = res.layout
        cx = L.poster_rect[2] * OUTPUT_SCALE // 2
        cy = L.poster_rect[3] * OUTPUT_SCALE // 2
        self.assertEqual(_px(img, cx, cy)[3], 255)
        border_found = False
        for d in range(0, 8):
            if _px(img, d, cy)[3] > 200:
                border_found = True
        self.assertTrue(border_found)

    def test_l_extreme_inputs(self):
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

    def test_demo_png(self):
        img = Image.open(BytesIO(render_demo_png()))
        self.assertEqual(img.mode, "RGBA")
        self.assertEqual(img.width, 800)


if __name__ == "__main__":
    unittest.main()

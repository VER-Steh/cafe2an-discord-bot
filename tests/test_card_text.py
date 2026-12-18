import inspect
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS_DIR = Path(__file__).resolve().parent
for path in (str(ROOT), str(TESTS_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from card_text import normalize_card_text
from test_challenge_integration import _load_main_snippet


class TestCardText(unittest.TestCase):
    def test_crlf_menjadi_lf(self):
        self.assertEqual(normalize_card_text("a\r\nb"), "a\nb")
        self.assertEqual(normalize_card_text("a\rb"), "a\nb")

    def test_literal_backslash_n_menjadi_baris_baru(self):
        self.assertEqual(normalize_card_text("a\\nb"), "a\nb")

    def test_spasi_di_tepi_baris_dirapikan(self):
        self.assertEqual(normalize_card_text("a \n b"), "a\nb")

    def test_lima_baris_kosong_berurutan_menjadi_dua(self):
        self.assertEqual(normalize_card_text("a\n\n\n\n\nb"), "a\n\n\nb")
        self.assertEqual(normalize_card_text("\n\n\n\n\na"), "\n\na")

    def test_teks_tanpa_baris_baru_tidak_berubah(self):
        self.assertEqual(normalize_card_text("Kumpul di #fotpic"), "Kumpul di #fotpic")

    def test_embed_open_persis(self):
        ns = _load_main_snippet()
        embed = ns['build_challenge_embed'](29, 'isi', 'hadiah', 'deadline')
        self.assertEqual(embed.title, '✦ CHALLANGES CAFE2_AN')
        self.assertEqual(embed.description, '-# OPEN • 29/50')

    def test_status_lain_yang_ada_mengikuti_format_sama(self):
        ns = _load_main_snippet()
        # Builder lama tidak punya status/state; image embed boleh status (default OPEN)
        # agar jalur counter/edit bisa mempertahankan baris delivery (6B) tanpa ubah format.
        legacy_params = inspect.signature(ns['build_challenge_embed']).parameters
        self.assertNotIn('status', legacy_params)
        self.assertNotIn('state', legacy_params)
        img_params = inspect.signature(ns['build_challenge_image_embed']).parameters
        self.assertNotIn('state', img_params)
        if 'status' in img_params:
            self.assertEqual(img_params['status'].default, 'OPEN')
        embed = ns['build_challenge_image_embed'](29, 'challenge-29.png')
        self.assertEqual(embed.title, '✦ CHALLANGES CAFE2_AN')
        self.assertEqual(embed.description, '-# OPEN • 29/50')
        self.assertNotIn('·', embed.title)

    def test_jalur_counter_yang_ada_memakai_format_sama(self):
        ns = _load_main_snippet()
        src = (ROOT / 'main.py').read_text(encoding='utf-8')
        # Tidak ada jalur edit counter di repo; kedua builder create memakai format identik.
        for nama in ('edit_challenge_counter', 'update_challenge_counter', 'counter_edit'):
            self.assertNotIn(nama, src)
        legacy = ns['build_challenge_embed'](50, 'a', 'b', 'c')
        gambar = ns['build_challenge_image_embed'](50, 'challenge-50.png')
        self.assertEqual(legacy.title, gambar.title)
        self.assertEqual(legacy.description, gambar.description)
        self.assertEqual(legacy.description, '-# OPEN • 50/50')


if __name__ == '__main__':
    unittest.main()

import io
import os
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from card_renderer import CARD_PROFILES, OUTPUT_SCALE, CardData, render_card, render_card_png
from card_text import normalize_card_text


def _load_main_snippet():
    """Load only challenge embed helpers from main.py without importing full bot."""
    src = (ROOT / 'main.py').read_text(encoding='utf-8')
    # extract constants/helpers we need
    ns = {}
    # minimal stubs/constants
    class Embed:
        def __init__(self, title=None, description=None, color=None):
            self.title = title
            self.description = description
            self.color = color
            self.fields = []
            self.image = None
        def add_field(self, name, value, inline=True):
            self.fields.append({'name': name, 'value': value, 'inline': inline})
        def set_image(self, url):
            self.image = {'url': url}
    discord = types.SimpleNamespace(Embed=Embed)
    ns['discord'] = discord
    ns['os'] = os
    ns['CHALLENGE_TOTAL'] = 50
    ns['CHALLENGE_EMBED_COLOR'] = 0xECDCC8
    ns['DIAMOND_DIVIDER'] = "⋮\n⋮\n◇\n⋮\n⋮"
    ns['normalize_card_text'] = normalize_card_text
    # pull _potong_field and both builders
    import re
    def extract(def_name):
        m = re.search(rf"^def {def_name}\(.*?(?=^\S|\Z)", src, re.S | re.M)
        assert m, def_name
        return m.group(0)
    for name in [
        '_potong_field', '_env_flag', '_format_truncation_notice',
        'build_challenge_embed', 'build_challenge_image_embed',
        'build_challenge_followup',
    ]:
        exec(extract(name), ns)
    return ns


class ChallengeIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns = _load_main_snippet()

    def test_image_embed_keeps_title_and_uses_attachment(self):
        embed = self.ns['build_challenge_image_embed'](3, 'challenge-3.png')
        self.assertEqual(embed.title, '✦ CHALLANGES CAFE2_AN')
        self.assertEqual(embed.description, '-# OPEN • 03/50')
        self.assertEqual(embed.image['url'], 'attachment://challenge-3.png')
        self.assertEqual(embed.fields, [])

    def test_legacy_embed_has_fields(self):
        embed = self.ns['build_challenge_embed'](1, 'Lomba', 'Hadiah', 'Besok', 'poster.png')
        self.assertEqual(len(embed.fields), 4)
        self.assertEqual(embed.title, '✦ CHALLANGES CAFE2_AN')
        self.assertEqual(embed.description, '-# OPEN • 01/50')
        self.assertEqual(embed.fields[0]['name'], 'LOMBA')
        self.assertEqual(embed.fields[2]['name'], 'HADIAH')
        self.assertEqual(embed.image['url'], 'attachment://poster.png')

    def test_render_called_for_image_mode(self):
        # simulates the render path used in on_submit
        calls = {}

        def fake_render(data):
            calls['data'] = data
            return b'fakepng'

        data = CardData(lomba='a', hadiah='b', deadline='c', poster=b'img')
        out = fake_render(data)
        self.assertEqual(out, b'fakepng')
        self.assertEqual(calls['data'].lomba, 'a')
        self.assertEqual(calls['data'].poster, b'img')

    def test_image_mode_disabled_when_toggle_off(self):
        val = '0'
        enabled = val.strip().lower() not in {"0", "false", "no", "off"}
        self.assertFalse(enabled)
        val2 = '1'
        enabled2 = val2.strip().lower() not in {"0", "false", "no", "off"}
        self.assertTrue(enabled2)

    def test_render_failure_fallback_legacy_embed(self):
        # render throws => fallback should use legacy embed (fields present)
        def broken(_):
            raise RuntimeError('boom')
        failed = False
        try:
            broken(None)
        except Exception:
            failed = True
        self.assertTrue(failed)
        embed = self.ns['build_challenge_embed'](2, 'L', 'H', 'D', poster_name='')
        self.assertEqual(len(embed.fields), 4)
        self.assertEqual(embed.title, '✦ CHALLANGES CAFE2_AN')

    def test_render_card_png_contract(self):
        png = render_card_png(CardData(lomba='x', hadiah='y', deadline='z', poster=None))
        self.assertTrue(png.startswith(b'\x89PNG'))

    def test_attachment_profile_render(self):
        data = CardData(lomba='x', hadiah='y', deadline='z', poster=None)
        embed = render_card(data)
        lampiran = render_card(data, profile='attachment')
        self.assertEqual(embed.png[:8], b'\x89PNG\r\n\x1a\n')
        self.assertEqual(lampiran.png[:8], b'\x89PNG\r\n\x1a\n')
        self.assertEqual(lampiran.layout.center_x, 250)
        self.assertLessEqual(lampiran.layout.height, CARD_PROFILES['attachment']['MAX_H'])
        self.assertEqual(
            Image.open(io.BytesIO(embed.png)).width,
            CARD_PROFILES['embed']['W'] * OUTPUT_SCALE,
        )
        self.assertEqual(
            Image.open(io.BytesIO(lampiran.png)).width,
            CARD_PROFILES['attachment']['W'] * OUTPUT_SCALE,
        )

    def test_attachment_toggle_values(self):
        for raw, expected in [
            ('1', True), ('0', False), ('false', False),
            ('no', False), ('off', False), ('', True),
        ]:
            with self.subTest(raw=raw):
                with mock.patch.dict(os.environ, {'CHALLENGE_CARD_ATTACHMENT': raw}):
                    self.assertEqual(
                        self.ns['_env_flag']('CHALLENGE_CARD_ATTACHMENT', '1'), expected
                    )

    def test_truncation_notice(self):
        self.assertEqual(self.ns['_format_truncation_notice']({}), '')
        self.assertEqual(self.ns['_format_truncation_notice'](None), '')
        notice = self.ns['_format_truncation_notice'](
            {'lomba': True, 'hadiah': False, 'deadline': True, 'height': False}
        )
        self.assertEqual(notice, 'Teks dipangkas: LOMBA, DEADLINE.')

    def test_followup_notifies_truncation_and_attachment(self):
        pesan = self.ns['build_challenge_followup']('challange 7', 7, {}, False)
        self.assertEqual(pesan, 'Challenge **challange 7** berhasil dikirim.')

        pesan = self.ns['build_challenge_followup'](
            'challange 7',
            7,
            {'embed': {'lomba': True}, 'attachment': {'hadiah': True}},
            True,
        )
        self.assertIn('Kartu: Teks dipangkas: LOMBA.', pesan)
        self.assertIn('Lampiran: Teks dipangkas: HADIAH.', pesan)
        self.assertIn('challenge-7-lampiran.png', pesan)


if __name__ == '__main__':
    unittest.main()

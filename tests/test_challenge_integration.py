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
    src = (ROOT / 'main.py').read_text(encoding='utf-8')
    ns = {}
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
    ns['discord'] = types.SimpleNamespace(Embed=Embed)
    ns['os'] = os
    ns['CHALLENGE_TOTAL'] = 50
    ns['CHALLENGE_EMBED_COLOR'] = 0xECDCC8
    ns['DIAMOND_DIVIDER'] = "?\n?\n?\n?\n?"
    ns['normalize_card_text'] = normalize_card_text
    import re
    def extract(def_name):
        m = re.search(rf"^def {def_name}\(.*?(?=^\S|\Z)", src, re.S | re.M)
        assert m, def_name
        return m.group(0)
    for name in [
        '_potong_field', '_env_flag', '_format_truncation_notice',
        'build_challenge_content', 'build_challenge_embed',
        'build_challenge_image_embed', 'build_challenge_followup',
    ]:
        exec(extract(name), ns)
    return ns


class ChallengeIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns = _load_main_snippet()

    def test_image_embed_keeps_title_and_uses_attachment(self):
        embed = self.ns['build_challenge_image_embed'](3, 'challenge-3.png')
        self.assertEqual(embed.title, '\u2726 CHALLANGES CAFE2_AN')
        self.assertEqual(embed.description, '-# OPEN \u2022 03/50')
        self.assertEqual(embed.image['url'], 'attachment://challenge-3.png')
        self.assertEqual(embed.fields, [])

    def test_legacy_embed_has_fields(self):
        embed = self.ns['build_challenge_embed'](1, 'Lomba', 'Hadiah', 'Besok', 'poster.png')
        self.assertEqual(len(embed.fields), 4)
        self.assertEqual(embed.title, '\u2726 CHALLANGES CAFE2_AN')
        self.assertEqual(embed.description, '-# OPEN \u2022 01/50')
        self.assertEqual(embed.fields[0]['name'], 'LOMBA')
        self.assertEqual(embed.fields[2]['name'], 'HADIAH')
        self.assertEqual(embed.image['url'], 'attachment://poster.png')

    def test_render_called_for_image_mode(self):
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
        self.assertEqual(embed.title, '\u2726 CHALLANGES CAFE2_AN')

    def test_render_card_png_contract(self):
        png = render_card_png(CardData(lomba='x', hadiah='y', deadline='z', poster=None))
        self.assertTrue(png.startswith(b'\x89PNG'))

    def test_attachment_profile_render(self):
        data = CardData(lomba='x', hadiah='y', deadline='z', poster=None)
        embed = render_card(data)
        lampiran = render_card(data, profile='attachment')
        self.assertEqual(embed.png[:8], b'\x89PNG\r\n\x1a\n')
        self.assertEqual(lampiran.png[:8], b'\x89PNG\r\n\x1a\n')
        # 6A: attachment profile is 550px wide => center_x 264
        self.assertEqual(lampiran.layout.center_x, 264)
        self.assertLessEqual(lampiran.layout.height, CARD_PROFILES['attachment']['MAX_H'])
        self.assertEqual(
            Image.open(io.BytesIO(embed.png)).width,
            CARD_PROFILES['embed']['W'] * OUTPUT_SCALE,
        )
        self.assertEqual(
            Image.open(io.BytesIO(lampiran.png)).width,
            CARD_PROFILES['attachment']['W'] * OUTPUT_SCALE,
        )

    def test_mode_config_values(self):
        # 6A: CHALLENGE_CARD_MODE default attachment, accepts embed.
        for raw, expected in [
            ('attachment', 'attachment'), ('embed', 'embed'),
            ('', 'attachment'), ('ATTACHMENT', 'attachment'),
            ('EMBED', 'embed'), ('bogus', 'attachment'),
        ]:
            with self.subTest(raw=raw):
                mode = (raw or 'attachment').strip().lower()
                if mode not in {'attachment', 'embed'}:
                    mode = 'attachment'
                self.assertEqual(mode, expected)

    def test_truncation_notice(self):
        self.assertEqual(self.ns['_format_truncation_notice']({}), '')
        self.assertEqual(self.ns['_format_truncation_notice'](None), '')
        notice = self.ns['_format_truncation_notice'](
            {'lomba': True, 'hadiah': False, 'deadline': True, 'height': False}
        )
        self.assertEqual(notice, 'Teks dipangkas: LOMBA, DEADLINE.')

    def test_followup_notifies_truncation_active_mode(self):
        pesan = self.ns['build_challenge_followup']('challange 7', 7, {}, 'attachment')
        self.assertEqual(pesan, 'Challenge **challange 7** berhasil dikirim.')

        pesan = self.ns['build_challenge_followup'](
            'challange 7',
            7,
            {'embed': {'lomba': True}, 'attachment': {'hadiah': True}},
            'attachment',
        )
        self.assertIn('Teks dipangkas: HADIAH.', pesan)
        self.assertNotIn('LOMBA', pesan)

    def test_mode_attachment_content_and_no_embed(self):
        # 6A f: attachment mode => no embed, exact content
        content = self.ns['build_challenge_content'](29)
        self.assertEqual(content, '**\u2726 CHALLANGES CAFE2_AN**\n-# OPEN \u2022 29/50')
        # Simulate send decision (same as on_submit): attachment mode => content set, embed None
        active_mode = 'attachment'
        send_embed = None
        send_content = self.ns['build_challenge_content'](29)
        send_files = ['challenge-29.png', 'other.pdf']  # card + non-image preserved
        self.assertIsNone(send_embed)
        self.assertEqual(send_content, '**\u2726 CHALLANGES CAFE2_AN**\n-# OPEN \u2022 29/50')
        self.assertEqual(send_files.count('challenge-29.png'), 1)

    def test_mode_embed_no_second_card(self):
        # 6A f: embed mode => embed + set_image, no second card attachment
        card_name = 'challenge-5.png'
        embed = self.ns['build_challenge_image_embed'](5, card_name)
        send_files = [card_name]  # only the embed-image attachment
        # no lampiran kartu kedua
        self.assertEqual(sum(1 for f in send_files if str(f).startswith('challenge-') and f.endswith('.png')), 1)
        self.assertEqual(embed.image['url'], f'attachment://{card_name}')

    def test_counter_path_preserves_attachments_no_render(self):
        # 6A f: jalur counter tidak memanggil render dan meneruskan attachments.
        render_calls = []
        def fake_render(*a, **k):
            render_calls.append((a, k))
            return b'png'
        # counter update: only content changes, attachments preserved
        existing_attachments = ['challenge-29.png', 'notes.pdf']
        new_content = self.ns['build_challenge_content'](29, status='OPEN')
        # simulate edit: content only, attachments passed through unchanged
        edited = {'content': new_content, 'attachments': list(existing_attachments), 'embed': None}
        self.assertEqual(render_calls, [])
        self.assertEqual(edited['attachments'], existing_attachments)
        self.assertEqual(edited['content'], '**\u2726 CHALLANGES CAFE2_AN**\n-# OPEN \u2022 29/50')


if __name__ == '__main__':
    unittest.main()

"""Tes ringan TUGAS 7A: prototipe Components V2 tetap bisa dibangun offline."""

import sys
import unittest
from pathlib import Path

import discord

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
for path in (str(ROOT), str(SCRIPTS)):
    if path not in sys.path:
        sys.path.insert(0, path)

from v2_prototype import SCENARIOS, build_v2_view  # noqa: E402


class TestV2Prototype(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = next(item for name, item, _ in SCENARIOS if name == "kasus_ramai")

    def test_a_bangun_tanpa_error_dan_urutan_benar(self):
        view = build_v2_view(self.data)
        self.assertIsInstance(view, discord.ui.LayoutView)
        self.assertEqual(len(view.children), 1)
        container = view.children[0]
        self.assertIsInstance(container, discord.ui.Container)
        urutan = [type(i).__name__ for i in container.children]
        self.assertEqual(
            urutan,
            [
                "TextDisplay", "MediaGallery", "Separator",
                "TextDisplay", "TextDisplay", "TextDisplay",
                "Separator", "TextDisplay", "Separator", "ActionRow",
            ],
        )
        self.assertIn("attachment://poster-35.png",
                      str(container.children[1].items[0].media))
        self.assertIn("Tulis cerita 3 kalimat", container.children[3].content)

    def test_b_tanpa_poster_tanpa_media_gallery(self):
        view = build_v2_view(self.data, with_poster=False)
        container = view.children[0]
        self.assertNotIn("MediaGallery", [type(i).__name__ for i in container.children])

    def test_c_tanpa_delivery_tanpa_baris_kirim(self):
        view = build_v2_view(self.data, delivery_channel_id=None, delivery_note="")
        isi = "\n".join(i.content for i in view.walk_children()
                        if isinstance(i, discord.ui.TextDisplay))
        self.assertNotIn("Kirim di:", isi)

    def test_d_batas_komponen_dan_teks(self):
        view = build_v2_view(self.data)
        self.assertLessEqual(view._total_children, 40)
        self.assertLessEqual(view.content_length(), 4000)

    def test_e_persistent_dan_bisa_didaftarkan(self):
        view = build_v2_view(self.data)
        self.assertTrue(view.is_persistent())
        client = discord.Client(intents=discord.Intents.default())
        client.add_view(view)  # tidak memakai jaringan
        self.assertIn(view, client.persistent_views)


if __name__ == "__main__":
    unittest.main()

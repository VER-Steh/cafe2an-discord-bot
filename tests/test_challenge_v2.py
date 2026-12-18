"""TUGAS 7B - tes Components V2 tanpa jaringan (Discord dipalsukan)."""

import ast
import asyncio
import io
import logging
import os
import re
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

import discord

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from card_text import normalize_card_text

SRC = (ROOT / "main.py").read_text(encoding="utf-8")


def _const(name):
    m = re.search(rf"^{name}\s*=\s*(.+)$", SRC, re.M)
    assert m, name
    return ast.literal_eval(m.group(1).strip())


def _load_v2_ns():
    ns = {
        "discord": discord,
        "os": os,
        "io": io,
        "Path": Path,
        "json": __import__("json"),
        "asyncio": asyncio,
        "normalize_card_text": normalize_card_text,
        "log": logging.getLogger("test-challenge-v2"),
    }
    for name in [
        "BOT_NAME", "CHALLENGE_TOTAL", "CHALLENGE_EMBED_COLOR", "DIAMOND_DIVIDER",
        "CHALLENGE_V2_TEXT_LIMIT", "CHALLENGE_V2_COMPONENT_LIMIT",
        "CHALLENGE_V2_LABEL_CHALLANGES", "CHALLENGE_V2_LABEL_HADIAH",
        "CHALLENGE_V2_LABEL_DEADLINE", "CHALLENGE_V2_JOIN_LABEL",
        "CHALLENGE_V2_LEAVE_LABEL", "CHALLENGE_V2_JOIN_ID",
        "CHALLENGE_V2_LEAVE_ID", "EKSTENSI_GAMBAR_EMBED",
    ]:
        ns[name] = _const(name)

    def extract(name):
        keyword = "class" if name[0].isupper() else r"(?:async )?def"
        m = re.search(rf"^{keyword} {name}\(.*?(?=^\S|\Z)", SRC, re.S | re.M)
        assert m, name
        return m.group(0)

    for name in [
        "_potong_field", "_normalize_delivery_note", "build_delivery_line",
        "build_challenge_content", "build_challenge_embed",
        "build_challenge_v2_texts", "challenge_v2_text_total",
        "validate_challenge_v2_text", "challenge_poster_name",
        "_v2_poster_png", "_challenge_joiners_from_row",
        "ChallengeJoinButton", "ChallengeLeaveButton",
        "build_challenge_v2_view", "_change_challenge_joiners",
        "send_challenge_v2",
    ]:
        exec(extract(name), ns)
    return ns


class _FakeResponse:
    def __init__(self):
        self.deferred = None

    async def defer(self, **kw):
        self.deferred = kw


class _FakeFollowup:
    def __init__(self):
        self.messages = []

    async def send(self, message, **kw):
        self.messages.append((message, kw))


class _FakeMessage:
    def __init__(self, message_id=1234):
        self.id = message_id
        self.edits = []

    async def edit(self, **kw):
        self.edits.append(kw)
        return self


class _FakeInteraction:
    def __init__(self, user_id=42):
        self.response = _FakeResponse()
        self.followup = _FakeFollowup()
        self.message = _FakeMessage()
        self.user = types.SimpleNamespace(id=user_id)
        self.guild = types.SimpleNamespace(id=1)


class _FakeChannel:
    def __init__(self, fail_first=False):
        self.calls = []
        self.fail_first = fail_first

    async def send(self, **kw):
        self.calls.append(kw)
        if self.fail_first and len(self.calls) == 1:
            response = mock.Mock(status=400, reason="Bad Request")
            raise discord.HTTPException(response, "Components V2 not supported")
        return _FakeMessage()


class ChallengeV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns = _load_v2_ns()

    def _view(self, **kw):
        args = dict(number=35, lomba="L", hadiah="H", deadline="D")
        args.update(kw)
        return self.ns["build_challenge_v2_view"](**args)

    def test_a_tree_exact_with_poster_and_delivery(self):
        view = self._view(
            guild_id=7,
            poster_name="poster-35.png",
            delivery_channel_id=999,
            delivery_note="cek #general",
        )
        self.assertIsInstance(view, discord.ui.LayoutView)
        self.assertEqual(len(view.children), 1)
        container = view.children[0]
        self.assertIsInstance(container, discord.ui.Container)
        self.assertEqual(int(container.accent_colour), 0xECDCC8)
        self.assertEqual(
            [type(i).__name__ for i in container.children],
            [
                "TextDisplay", "MediaGallery", "Separator",
                "TextDisplay", "TextDisplay", "TextDisplay",
                "Separator", "TextDisplay", "Separator", "ActionRow",
            ],
        )
        self.assertEqual(
            container.children[0].content,
            "**✦ CHALLANGES CAFE2_AN**\n-# OPEN • 35/50",
        )
        self.assertIn(
            "attachment://poster-35.png",
            str(container.children[1].items[0].media),
        )
        self.assertEqual(container.children[3].content, "**CHALLANGES**\nL")
        self.assertEqual(container.children[4].content, "**HADIAH**\nH")
        self.assertEqual(container.children[5].content, "**DEADLINE**\nD")
        self.assertEqual(
            container.children[7].content,
            "-# Kirim di: <#999> • cek #general",
        )
        self.assertEqual(len(container.children[9].children), 2)
        self.assertLessEqual(view._total_children, 40)
        self.assertLessEqual(view.content_length(), 4000)
        self.assertTrue(view.is_persistent())

    def test_a_without_poster_or_delivery(self):
        view = self._view()
        kinds = [type(i).__name__ for i in view.children[0].children]
        self.assertNotIn("MediaGallery", kinds)
        self.assertEqual(
            kinds,
            [
                "TextDisplay", "Separator", "TextDisplay", "TextDisplay",
                "TextDisplay", "Separator", "ActionRow",
            ],
        )
        isi = "\n".join(
            i.content for i in view.walk_children()
            if isinstance(i, discord.ui.TextDisplay)
        )
        self.assertNotIn("Kirim di:", isi)

        with_poster = self._view(poster_name="poster-35.png")
        self.assertEqual(
            [type(i).__name__ for i in with_poster.children[0].children],
            [
                "TextDisplay", "MediaGallery", "Separator",
                "TextDisplay", "TextDisplay", "TextDisplay",
                "Separator", "ActionRow",
            ],
        )

    def test_b_long_text_kept_whole(self):
        panjang = "a" * 900
        lomba = "\n".join([panjang, "baris2", "baris3", "baris4", "baris5"])
        hadiah = "\n".join(["h1", "h2", "h3", "h4"])
        view = self._view(lomba=lomba, hadiah=hadiah, deadline="d1\nd2\nd3")
        isi = [i.content for i in view.walk_children()
               if isinstance(i, discord.ui.TextDisplay)]
        self.assertEqual(isi[1], "**CHALLANGES**\n" + lomba)
        self.assertEqual(isi[2], "**HADIAH**\n" + hadiah)
        self.assertEqual(isi[3], "**DEADLINE**\n" + "d1\nd2\nd3")
        self.assertNotIn("…", "".join(isi))
        self.assertIn(panjang, isi[1])
        self.assertEqual(len(isi[1]), len("**CHALLANGES**\n") + len(lomba))

    def test_c_over_limit_rejected_before_creating(self):
        total = self.ns["challenge_v2_text_total"](
            35, "x" * 4000, "H", "D"
        )
        pesan = self.ns["validate_challenge_v2_text"](
            35, "x" * 4000, "H", "D"
        )
        self.assertEqual(
            pesan,
            f"Total teks terlalu panjang ({total} dari maks 4000 karakter)",
        )
        self.assertGreater(total, 4000)
        self.assertEqual(
            self.ns["validate_challenge_v2_text"](35, "aman", "H", "D"), ""
        )
        # Validation dipanggil sebelum next_challenge_number (tidak ada challenge dibuat).
        self.assertLess(
            SRC.index("validate_challenge_v2_text("),
            SRC.index("nomor = next_challenge_number(guild.id)"),
        )

    def test_d_buttons_and_counter_update_preserving_attachments(self):
        view = self._view(guild_id=7)
        row = view.children[0].children[-1]
        ids = [b.custom_id for b in row.children]
        labels = [b.label for b in row.children]
        self.assertEqual(
            ids,
            [
                "cafe2an:challenge:join:7:35",
                "cafe2an:challenge:leave:7:35",
            ],
        )
        self.assertEqual(labels, ["Join (0)", "Keluar (0)"])

        state = {"joiners": []}
        self.ns["get_challenge_row"] = lambda gid, num: {
            "challenge_text": "L", "reward_text": "H", "deadline": "D",
            "poster_path": "", "delivery_channel_id": None,
            "delivery_note": "", "joiners": __import__("json").dumps(state["joiners"]),
        }
        self.ns["set_challenge_joiners"] = lambda gid, num, data: state.update(
            joiners=list(data)
        )

        interaction = _FakeInteraction(user_id=42)
        asyncio.run(row.children[0].callback(interaction))
        self.assertEqual(state["joiners"], [42])
        self.assertEqual(len(interaction.message.edits), 1)
        self.assertEqual(set(interaction.message.edits[0]), {"view"})
        new_view = interaction.message.edits[0]["view"]
        self.assertEqual(new_view.join_count, 1)
        new_row = new_view.children[0].children[-1]
        self.assertEqual([b.custom_id for b in new_row.children], ids)
        self.assertEqual([b.label for b in new_row.children], ["Join (1)", "Keluar (1)"])

        interaction2 = _FakeInteraction(user_id=42)
        asyncio.run(new_row.children[1].callback(interaction2))
        self.assertEqual(state["joiners"], [])
        after = interaction2.message.edits[0]["view"]
        self.assertEqual(after.join_count, 0)
        self.assertEqual(
            [b.label for b in after.children[0].children[-1].children], labels
        )

    def test_e_everyone_note_no_ping(self):
        channel = _FakeChannel()
        posted, view, mode = asyncio.run(self.ns["send_challenge_v2"](
            channel,
            number=35,
            lomba="L",
            hadiah="H",
            deadline="D",
            guild_id=1,
            delivery_channel_id=999,
            delivery_note="@everyone halo",
        ))
        self.assertEqual(mode, "v2")
        self.assertIsInstance(view, discord.ui.LayoutView)
        kw = channel.calls[0]
        self.assertIsNone(kw["content"])
        self.assertIsNone(kw["embed"])
        am = kw["allowed_mentions"]
        self.assertIsInstance(am, discord.AllowedMentions)
        self.assertFalse(am.everyone)
        self.assertFalse(am.roles)
        self.assertFalse(am.users)
        text = "".join(
            i.content for i in view.walk_children()
            if isinstance(i, discord.ui.TextDisplay)
        )
        self.assertIn("<#999>", text)
        self.assertIn("@everyone halo", text)

    def test_f_old_data_without_columns(self):
        row = {}
        self.assertEqual(self.ns["_challenge_joiners_from_row"](row), [])
        self.assertEqual(self.ns["challenge_poster_name"](10, ""), "poster-10.png")
        view = self.ns["build_challenge_v2_view"](
            10, "L", "H", "D",
            guild_id=1,
            poster_name=self.ns["challenge_poster_name"](
                10, row.get("poster_path") or ""
            ),
            delivery_channel_id=row.get("delivery_channel_id"),
            delivery_note=row.get("delivery_note") or "",
        )
        isi = "\n".join(
            i.content for i in view.walk_children()
            if isinstance(i, discord.ui.TextDisplay)
        )
        self.assertNotIn("Kirim di:", isi)
        self.assertIn("10/50", isi)

    def test_g_http_exception_falls_back_to_legacy(self):
        channel = _FakeChannel(fail_first=True)
        posted, view, mode = asyncio.run(self.ns["send_challenge_v2"](
            channel, number=35, lomba="L", hadiah="H", deadline="D",
            guild_id=1,
        ))
        self.assertEqual(mode, "legacy")
        self.assertIsNone(view)
        self.assertEqual(len(channel.calls), 2)
        self.assertIsNone(channel.calls[1]["content"])
        self.assertIsInstance(channel.calls[1]["embed"], discord.Embed)
        self.assertFalse(channel.calls[1]["allowed_mentions"].everyone)

    def test_h_attachment_and_embed_modes_still_work(self):
        content = self.ns["build_challenge_content"](
            29, delivery_channel_id=123, delivery_note="note"
        )
        self.assertEqual(
            content,
            "**✦ CHALLANGES CAFE2_AN**\n-# OPEN • 29/50\n-# Kirim di: <#123> • note",
        )
        embed = self.ns["build_challenge_embed"](
            3, "L", "H", "D", poster_name="challenge-3.png"
        )
        self.assertEqual(embed.title, "✦ CHALLANGES CAFE2_AN")
        self.assertEqual(len(embed.fields), 4)
        self.assertIn("CHALLENGE_CARD_MODE = (os.getenv(\"CHALLENGE_CARD_MODE\") or \"v2\")", SRC)
        self.assertIn('{"v2", "attachment", "embed"}', SRC)


if __name__ == "__main__":
    unittest.main()

import os
import unittest
from unittest.mock import Mock, patch

from telegram import ForceReply, Message, Update
from telegram.constants import MessageLimit

from modilipi_bot import main


class StartupTests(unittest.TestCase):
    def test_missing_or_blank_token_stops_before_polling(self):
        with (
            patch.dict(os.environ, {"TOKEN": "  "}),
            self.assertRaisesRegex(SystemExit, "TOKEN"),
        ):
            main.main()


class HandlerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.message = Mock(spec=Message)
        self.update = Mock(spec=Update, message=self.message, effective_user=None)
        self.context = Mock()

    async def test_help_without_user(self):
        await main.start_help_command(self.update, self.context)
        help_text = self.message.reply_html.await_args.args[0]
        self.assertIn("नमस्कार,", help_text)
        self.assertIn("/generate", help_text)

    async def test_generate_without_input_requests_reply(self):
        self.message.text = "/generate@MoDiLipiBot   "
        await main.generate_command(self.update, self.context)
        self.message.reply_html.assert_awaited_once_with(
            main.PROMPT, reply_markup=ForceReply(selective=True)
        )
        self.message.reply_photo.assert_not_awaited()

    async def test_generate_preserves_paragraphs_and_escapes_html(self):
        self.message.text = "/generate@MoDiLipiBot नमस्कार\n\n<test> &"
        with patch.object(main, "render_png", return_value=b"image") as render:
            await main.generate_command(self.update, self.context)
        render.assert_called_once_with("𑘡𑘦𑘭𑘿𑘎𑘰𑘨\n\n<test> &")
        self.message.reply_html.assert_awaited_once_with(
            "<b>Modi Lipi:</b>\n\n<code>𑘡𑘦𑘭𑘿𑘎𑘰𑘨\n\n&lt;test&gt; &amp;</code>"
        )
        self.message.reply_photo.assert_awaited_once_with(
            photo=b"image", filename="quote.png"
        )

    async def test_direct_message_produces_modi_and_png(self):
        self.message.text = "माझी मोडी लिपी"
        await main.translated_text(self.update, self.context)
        self.assertIn("𑘦𑘰𑘖𑘲 𑘦𑘻𑘚𑘲 𑘩𑘲𑘢𑘲", self.message.reply_html.await_args.args[0])
        png = self.message.reply_photo.await_args.kwargs["photo"]
        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))

    async def test_long_text_is_preserved_even_when_it_cannot_fit_an_image(self):
        self.message.text = "अ" * 4096
        await main.translated_text(self.update, self.context)
        replies = self.message.reply_html.await_args_list
        parts = [
            call.args[0].split("<code>")[1].removesuffix("</code>") for call in replies
        ]
        self.assertEqual("".join(parts), "𑘀" * 4096)
        for part in parts:
            units = len(f"Modi Lipi:\n\n{part}".encode("utf-16-le")) // 2
            self.assertLessEqual(units, MessageLimit.MAX_TEXT_LENGTH)
        self.message.reply_photo.assert_not_awaited()
        self.message.reply_text.assert_awaited_once()

    async def test_render_failure_keeps_copyable_text(self):
        self.message.text = "मोडी"
        with (
            patch.object(main, "render_png", side_effect=OSError("private data")),
            self.assertLogs(main.logger, level="ERROR") as logs,
        ):
            await main.translated_text(self.update, self.context)
        self.assertNotIn("private data", "".join(logs.output))
        self.message.reply_html.assert_awaited_once()
        self.message.reply_text.assert_awaited_once()
        self.message.reply_photo.assert_not_awaited()

    async def test_transliteration_failure_skips_rendering(self):
        self.message.text = "मोडी"
        with (
            patch.object(main.transliterate, "process", side_effect=ValueError),
            self.assertLogs(main.logger, level="ERROR"),
        ):
            await main.translated_text(self.update, self.context)
        self.message.reply_text.assert_awaited_once()
        self.message.reply_html.assert_not_awaited()
        self.message.reply_photo.assert_not_awaited()


class ChunkTests(unittest.TestCase):
    def test_boundary_does_not_separate_vowel_mark(self):
        prefix = "𑘀" * (main.CHUNK_SIZE - 1)
        self.assertEqual(list(main._chunks(prefix + "𑘦𑘻")), [prefix, "𑘦𑘻"])

import os
import unittest
from unittest.mock import ANY, Mock, patch

from telegram import CallbackQuery, ForceReply, Message, Update
from telegram.constants import ChatType, MessageLimit, ParseMode
from telegram.error import BadRequest

from modilipi_bot import main
from modilipi_bot.window import Theme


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
        self.message.chat.type = ChatType.PRIVATE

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
        render.assert_called_once_with("𑘡𑘦𑘭𑘿𑘎𑘰𑘨\n\n<test> &", Theme.DAWN)
        self.message.reply_html.assert_not_awaited()
        self.message.reply_photo.assert_awaited_once_with(
            photo=b"image",
            filename="modi.png",
            caption="<code>𑘡𑘦𑘭𑘿𑘎𑘰𑘨\n\n&lt;test&gt; &amp;</code>",
            parse_mode=ParseMode.HTML,
            reply_markup=ANY,
        )

    async def test_direct_message_produces_modi_and_png(self):
        self.message.text = "माझी मोडी लिपी"
        await main.translated_text(self.update, self.context)
        photo = self.message.reply_photo.await_args.kwargs
        modi = "𑘦𑘰𑘖𑘲 𑘦𑘻𑘚𑘲 𑘩𑘲𑘢𑘲"
        self.assertEqual(photo["caption"], f"<code>{modi}</code>")
        styles, actions = photo["reply_markup"].inline_keyboard
        self.assertEqual(
            [b.callback_data for b in styles], ["selected", "theme:Tide", "theme:Night"]
        )
        self.assertEqual(actions[0].copy_text.text, modi)
        self.assertEqual(actions[1].callback_data, "png:Dawn")
        self.assertEqual(photo["photo"], main.render_png(modi, Theme.DAWN))

    async def test_prasad_generates_same_image_as_devanagari(self):
        self.message.text = "prasad"
        await main.translated_text(self.update, self.context)
        photo = self.message.reply_photo.await_args.kwargs
        modi = "𑘢𑘿𑘨𑘭𑘰𑘟"
        self.assertEqual(photo["caption"], f"<b>प्रसाद</b>\n\n<code>{modi}</code>")
        self.assertEqual(
            photo["reply_markup"].inline_keyboard[1][0].copy_text.text, modi
        )
        self.message.text = "प्रसाद"
        await main.translated_text(self.update, self.context)
        original = self.message.reply_photo.await_args.kwargs
        self.assertEqual(original["caption"], f"<code>{modi}</code>")
        self.assertEqual(photo["photo"], original["photo"])

    async def test_roman_generate_preserves_breaks_and_escapes_both_scripts(self):
        self.message.text = "/generate Prasad &\n\nAmit"
        await main.generate_command(self.update, self.context)
        photo = self.message.reply_photo.await_args.kwargs
        self.assertEqual(
            photo["caption"],
            "<b>प्रसाद &amp;\n\nअमित</b>\n\n<code>𑘢𑘿𑘨𑘭𑘰𑘟 &amp;\n\n𑘀𑘦𑘲𑘝</code>",
        )

    async def test_group_roman_text_requires_command_or_prompt(self):
        self.message.chat.type = ChatType.GROUP
        self.message.reply_to_message = None
        self.message.text = "prasad"
        await main.translated_text(self.update, self.context)
        self.message.reply_photo.assert_not_awaited()
        self.message.reply_to_message = Mock(
            text=main.PROMPT, from_user=self.context.bot
        )
        await main.translated_text(self.update, self.context)
        self.message.reply_photo.assert_awaited_once()
        self.message.text = "/generate prasad"
        await main.generate_command(self.update, self.context)
        self.assertEqual(self.message.reply_photo.await_count, 2)

    def test_omit_marathi_preview_when_combined_caption_would_be_too_long(self):
        modi = "𑘀" * 400
        self.assertEqual(main._caption(modi, "अ" * 400), f"<code>{modi}</code>")

    async def test_long_caption_remains_copyable_without_oversized_button(self):
        controls = main._controls("𑘀" * 200, Theme.TIDE)
        actions = controls.inline_keyboard[1]
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].callback_data, "png:Tide")

    async def test_beyond_caption_limit_sends_text_and_file(self):
        self.message.text = "अ" * 513
        with patch.object(main, "render_png", return_value=b"image"):
            await main.translated_text(self.update, self.context)
        self.message.reply_html.assert_awaited_once()
        self.message.reply_document.assert_awaited_once_with(
            document=b"image", filename=ANY
        )
        self.message.reply_photo.assert_not_awaited()

    async def test_invalid_text_offers_example_only_in_private_chats(self):
        self.message.text = "!!!"
        self.message.chat.type = ChatType.GROUP
        await main.translated_text(self.update, self.context)
        self.message.reply_html.assert_not_awaited()
        self.message.chat.type = ChatType.PRIVATE
        await main.translated_text(self.update, self.context)
        self.assertIn(main.EXAMPLE, self.message.reply_html.await_args.args[0])
        self.message.reply_photo.assert_not_awaited()

    async def test_failed_photo_still_returns_copyable_text(self):
        self.message.text = "मोडी"
        self.message.reply_photo.side_effect = BadRequest("failed")
        with self.assertLogs(main.logger, level="WARNING"):
            await main.translated_text(self.update, self.context)
        self.assertIn("𑘦𑘻𑘚𑘲", self.message.reply_html.await_args.args[0])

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


class ActionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.message = Mock(spec=Message, caption="𑘦𑘻𑘚𑘲 & <hello>")
        self.message.parse_caption_entities.return_value = {}
        self.query = Mock(spec=CallbackQuery, message=self.message)
        self.update = Mock(spec=Update, callback_query=self.query)

    async def click(self, action):
        self.query.data = action
        await main.result_action(self.update, Mock())
        self.query.answer.assert_awaited_once()

    async def test_switch_updates_existing_photo_from_plain_caption(self):
        with patch.object(main, "render_png", return_value=b"image") as render:
            await self.click("theme:Night")
        render.assert_called_once_with(self.message.caption, Theme.NIGHT)
        args = self.query.edit_message_media.await_args
        self.assertEqual(args.args[0].caption, "<code>𑘦𑘻𑘚𑘲 &amp; &lt;hello&gt;</code>")
        self.assertEqual(
            args.kwargs["reply_markup"].inline_keyboard[1][1].callback_data, "png:Night"
        )
        self.message.reply_photo.assert_not_awaited()

    async def test_roman_theme_change_uses_only_modi_and_retains_preview(self):
        # Use real Telegram entities. Each Modi character takes two UTF-16 units.
        self.query.message = Message.de_json(
            {
                "message_id": 1,
                "date": 1700000000,
                "chat": {"id": 1, "type": "private"},
                "caption": "प्रसाद\n\n𑘢𑘿𑘨𑘭𑘰𑘟",
                "caption_entities": [
                    {"type": "bold", "offset": 0, "length": 6},
                    {"type": "code", "offset": 8, "length": 12},
                ],
            },
            None,
        )
        with patch.object(main, "render_png", return_value=b"image") as render:
            await self.click("theme:Tide")
        render.assert_called_once_with("𑘢𑘿𑘨𑘭𑘰𑘟", Theme.TIDE)
        self.assertEqual(
            self.query.edit_message_media.await_args.args[0].caption,
            "<b>प्रसाद</b>\n\n<code>𑘢𑘿𑘨𑘭𑘰𑘟</code>",
        )

    async def test_download_regenerates_lossless_file_in_selected_theme(self):
        await self.click("png:Tide")
        self.message.reply_document.assert_awaited_once_with(
            document=main.render_png(self.message.caption, Theme.TIDE),
            filename="modi-tide.png",
        )
        self.query.edit_message_media.assert_not_awaited()

    async def test_missing_caption_is_acknowledged(self):
        self.message.caption = None
        await self.click("theme:Dawn")
        self.assertTrue(self.query.answer.await_args.kwargs["show_alert"])
        self.query.edit_message_media.assert_not_awaited()

    async def test_sample_button_converts_real_text(self):
        await self.click("example")
        self.message.reply_photo.assert_awaited_once()

    async def test_prompt_button_requests_input(self):
        await self.click("prompt")
        self.message.reply_html.assert_awaited_once_with(
            main.PROMPT, reply_markup=ForceReply(selective=True)
        )

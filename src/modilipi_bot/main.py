"""Telegram commands and polling entry point."""

import asyncio
import logging
import os
from collections.abc import Iterator
from html import escape

import regex
from aksharamukha import transliterate
from PIL import features
from telegram import (
    BotCommand,
    CopyTextButton,
    ForceReply,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    Message,
    Update,
)
from telegram.constants import (
    ChatType,
    InlineKeyboardButtonLimit,
    MessageLimit,
    ParseMode,
)
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from modilipi_bot.quote2image import render_png
from modilipi_bot.window import DEFAULT_THEME, Theme

logger = logging.getLogger(__name__)

EXAMPLE = "मराठी भाषा, माझा अभिमान"
PROMPT = "देवनागरीत मजकूर पाठवा.\nSend a name, a line or a quote in Devanagari."
DEVANAGARI = regex.compile(r"\p{Devanagari}")
HEADER = "Modi Lipi:"
# Allow for the header and two UTF-16 units per Modi character.
CHUNK_SIZE = (MessageLimit.MAX_TEXT_LENGTH - len(HEADER) - 2) // 2
THEMES = tuple(Theme)
THEME_ICONS = {Theme.DAWN: "🌅", Theme.TIDE: "🌊", Theme.NIGHT: "🌙"}


async def post_init(application: Application) -> None:
    await application.bot.set_my_commands(
        [
            BotCommand("start", "Welcome and sample • सुरुवात"),
            BotCommand("generate", "Convert text to Modi • मोडी लिपी"),
            BotCommand("help", "How to copy and save • मदत"),
        ]
    )


async def start_help_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    if not (message := update.message):
        return

    user = update.effective_user
    greeting = f"नमस्कार {user.mention_html()}," if user else "नमस्कार,"
    await message.reply_html(
        f"{greeting}\n\n"
        "<b>देवनागरी → मोडी लिपी</b>\n"
        "तुमचं नाव किंवा एखादं वाक्य पाठवा. मोडी मजकूर आणि चित्र मिळवा.\n\n"
        "Send Devanagari text directly or try\n"
        f"<code>/generate {EXAMPLE}</code>\n\n"
        "Tap a theme to change the picture. Tap the text to copy it "
        "or use <b>Save PNG</b> for the full-size image.",
        reply_markup=InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("Try an example", callback_data="example"),
                    InlineKeyboardButton("Write my own", callback_data="prompt"),
                ]
            ]
        ),
    )


def _chunks(text: str) -> Iterator[str]:
    """Keep combining marks with their base when splitting long replies."""
    while len(text) > CHUNK_SIZE:
        end = 0
        for cluster in regex.finditer(r"\X", text):
            if cluster.end() > CHUNK_SIZE:
                break
            end = cluster.end()
        end = end or CHUNK_SIZE  # Even a single oversized cluster must advance.
        yield text[:end]
        text = text[end:]
    if text:
        yield text


def _units(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def _controls(modi: str, theme: Theme) -> InlineKeyboardMarkup:
    styles = [
        InlineKeyboardButton(
            f"{'✓' if style == theme else THEME_ICONS[style]} {style}",
            callback_data="selected" if style == theme else f"theme:{style}",
        )
        for style in THEMES
    ]
    actions = []
    if _units(modi) <= InlineKeyboardButtonLimit.MAX_COPY_TEXT:
        actions.append(
            InlineKeyboardButton("Copy Modi", copy_text=CopyTextButton(modi))
        )
    actions.append(InlineKeyboardButton("↓ Save PNG", callback_data=f"png:{theme}"))
    return InlineKeyboardMarkup([styles, actions])


def _caption(modi: str) -> str:
    return f"<code>{escape(modi)}</code>"


async def _send_text(message: Message, modi: str) -> None:
    for chunk in _chunks(modi):
        await message.reply_html(f"<b>{HEADER}</b>\n\n{_caption(chunk)}")


async def _send_png(message: Message, png: bytes, theme: Theme) -> None:
    await message.reply_document(document=png, filename=f"modi-{theme.lower()}.png")


async def _process_translation(message: Message, text: str) -> None:
    if not text.strip():
        await message.reply_html(PROMPT, reply_markup=ForceReply(selective=True))
        return
    if not DEVANAGARI.search(text):
        await message.reply_html(f"{PROMPT}\n\n<code>{EXAMPLE}</code>")
        return

    try:
        modi = await asyncio.to_thread(
            transliterate.process, "Devanagari", "Modi", text
        )
    except Exception as error:
        logger.error("Transliteration failed (%s)", type(error).__name__)
        await message.reply_text("I couldn't convert that text. Please try again.")
        return

    if not modi or not modi.strip():
        await message.reply_text(PROMPT)
        return

    theme = DEFAULT_THEME
    try:
        png = await asyncio.to_thread(render_png, modi, theme)
    except Exception as error:
        logger.error("Rendering failed (%s)", type(error).__name__)
        await _send_text(message, modi)
        await message.reply_text("I couldn't create the image. Please try again later.")
        return

    if png is None:
        await _send_text(message, modi)
        await message.reply_text(
            "Please send a shorter passage to fit it in one image."
        )
    elif _units(modi) > MessageLimit.CAPTION_LENGTH:
        await _send_text(message, modi)
        await _send_png(message, png, theme)
    else:
        try:
            await message.reply_photo(
                photo=png,
                filename="modi.png",
                caption=_caption(modi),
                parse_mode=ParseMode.HTML,
                reply_markup=_controls(modi, theme),
            )
        except TelegramError as error:
            logger.warning("Photo reply failed (%s)", type(error).__name__)
            await _send_text(message, modi)


async def result_action(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query:
        return
    message = query.message
    if not isinstance(message, Message) or not isinstance(query.data, str):
        await query.answer("Please send the text again.", show_alert=True)
        return

    if query.data in ("prompt", "example"):
        await query.answer()
        await _process_translation(message, EXAMPLE if query.data == "example" else "")
        return
    if query.data == "selected":
        await query.answer("This theme is already selected.")
        return

    # Telegram returns the plain caption without HTML. No quote storage is needed.
    modi = message.caption
    action, _, name = query.data.partition(":")
    if not modi or action not in ("theme", "png") or name not in THEMES:
        await query.answer("Please send the text again.", show_alert=True)
        return

    await query.answer()
    theme = Theme(name)
    try:
        png = await asyncio.to_thread(render_png, modi, theme)
        if png is None:
            await message.reply_text("Please send a shorter passage.")
        elif action == "png":
            await _send_png(message, png, theme)
        else:
            await query.edit_message_media(
                InputMediaPhoto(
                    png,
                    filename="modi.png",
                    caption=_caption(modi),
                    parse_mode=ParseMode.HTML,
                ),
                reply_markup=_controls(modi, theme),
            )
    except Exception as error:
        logger.error("Image action failed (%s)", type(error).__name__)
        await message.reply_text("I couldn't update the image. Please try again.")


async def generate_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if message := update.message:
        # context.args collapses newlines and spaces in quotes.
        parts = (message.text or "").split(maxsplit=1)
        await _process_translation(message, parts[1] if len(parts) == 2 else "")


async def translated_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if (message := update.message) and message.text is not None:
        if message.chat.type != ChatType.PRIVATE and not DEVANAGARI.search(
            message.text
        ):
            return
        await _process_translation(message, message.text)


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    # Updates and network exceptions may contain private text or the bot token.
    logger.error("Telegram update failed (%s)", type(context.error).__name__)


def build_application(token: str) -> Application:
    application = Application.builder().token(token).post_init(post_init).build()
    application.add_handler(CommandHandler(["start", "help"], start_help_command))
    application.add_handler(CommandHandler("generate", generate_command))
    application.add_handler(CallbackQueryHandler(result_action))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, translated_text)
    )
    application.add_error_handler(on_error)
    return application


def main() -> None:
    token = os.getenv("TOKEN", "").strip()
    if not token:
        raise SystemExit(
            "Set TOKEN to your Telegram bot token before starting the bot."
        )

    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO,
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    if not features.check("raqm"):
        logger.warning("Pillow lacks RAQM. Modi glyphs may be shaped incorrectly.")

    build_application(token).run_polling()


if __name__ == "__main__":
    main()

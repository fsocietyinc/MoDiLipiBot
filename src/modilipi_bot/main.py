"""Telegram commands and polling entry point."""

import asyncio
import logging
import os
from collections.abc import Iterator
from html import escape

import regex
from aksharamukha import transliterate
from PIL import features
from telegram import BotCommand, ForceReply, Message, Update
from telegram.constants import MessageLimit
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from modilipi_bot.quote2image import render_png

logger = logging.getLogger(__name__)

PROMPT = "कृपया तुमचा मोडीमधे हवा असणार मजकूर देवनागरीत लिहून पाठवा."
HEADER = "Modi Lipi:"
# Allow for the header and two UTF-16 units per Modi character.
CHUNK_SIZE = (MessageLimit.MAX_TEXT_LENGTH - len(HEADER) - 2) // 2


async def post_init(application: Application) -> None:
    await application.bot.set_my_commands(
        [
            BotCommand("start", "Start the bot"),
            BotCommand("help", "Show help message"),
            BotCommand("generate", "Convert Devanagari to Modi Lipi"),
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
        "Send me text in Devanagari script, and I'll convert it to Modi Lipi "
        "and send it as an image!\n\n"
        "<b>Commands:</b>\n"
        "/start or /help - Show this help message\n"
        "/generate &lt;text&gt; - Convert the given text to Modi Lipi\n"
        "/generate - Prompt for text to convert\n\n"
        "<i>You can also just send me any Devanagari text directly to convert it.</i>"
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


async def _process_translation(message: Message, text: str) -> None:
    if not text.strip():
        await message.reply_html(PROMPT, reply_markup=ForceReply(selective=True))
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
        await message.reply_text("Please send some text in Devanagari.")
        return

    for chunk in _chunks(modi):
        await message.reply_html(f"<b>{HEADER}</b>\n\n<code>{escape(chunk)}</code>")

    try:
        photo = await asyncio.to_thread(render_png, modi)
    except Exception as error:
        logger.error("Rendering failed (%s)", type(error).__name__)
        await message.reply_text("I couldn't create the image. Please try again later.")
        return

    if photo is None:
        await message.reply_text(
            "Please send a shorter passage to fit it in one image."
        )
        return

    await message.reply_photo(photo=photo, filename="quote.png")


async def generate_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if message := update.message:
        # context.args collapses newlines and spaces in quotes.
        parts = (message.text or "").split(maxsplit=1)
        await _process_translation(message, parts[1] if len(parts) == 2 else "")


async def translated_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if (message := update.message) and message.text is not None:
        await _process_translation(message, message.text)


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    # Updates and network exceptions may contain private text or the bot token.
    logger.error("Telegram update failed (%s)", type(context.error).__name__)


def build_application(token: str) -> Application:
    application = Application.builder().token(token).post_init(post_init).build()
    application.add_handler(CommandHandler(["start", "help"], start_help_command))
    application.add_handler(CommandHandler("generate", generate_command))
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
    # HTTPX logs request URLs, which contain the bot token, at INFO.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    if not features.check("raqm"):
        logger.warning("Pillow lacks RAQM. Modi glyphs may be shaped incorrectly.")

    build_application(token).run_polling()


if __name__ == "__main__":
    main()

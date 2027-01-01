"""Fit Modi text to a 1080p screenshot and encode it in memory."""

from functools import cache
from io import BytesIO
from itertools import accumulate

from PIL import Image, ImageDraw, ImageFont

from modilipi_bot.window import (
    CONTENT_CENTER,
    DEFAULT_THEME,
    FONT,
    MAX_HEIGHT,
    MAX_WIDTH,
    Theme,
    window,
)

FONT_SIZES = (212, 188, 164, 144, 124, 108, 92, 78, 66, 56, 48, 40, 34, 28)


def _wrap(text: str, font: ImageFont.FreeTypeFont) -> str | None:
    """Keep paragraphs and attribution breaks. Retry smaller if a word won't fit."""
    lines: list[str] = []
    # Keep measured words local to this request and font size.
    measure = cache(font.getlength)
    space = measure(" ")
    for paragraph in text.replace(" - ", "\n— ").split("\n"):
        words = paragraph.split()
        start = 0
        width = 0.0
        breaks = []
        for index, word in enumerate(words):
            word_width = measure(word)
            if word_width > MAX_WIDTH:
                return None
            if width + word_width > MAX_WIDTH:
                breaks.append(index)
                if (len(lines) + len(breaks)) * font.size > MAX_HEIGHT:
                    return None
                width = 0.0
            width += word_width + space

        # Balance a two-line quote instead of stranding the last word.
        if len(breaks) == 1:
            widths = list(accumulate(measure(word) + space for word in words))
            breaks[0] = min(
                range(1, len(words)),
                key=lambda i: abs(widths[-1] - 2 * widths[i - 1]),
            )
        for end in [*breaks, len(words)]:
            lines.append(" ".join(words[start:end]))
            start = end

    return "\n".join(lines).strip()


def render_png(text: str, theme: Theme = DEFAULT_THEME) -> bytes | None:
    """Return an independent PNG, or None if the text cannot fit legibly."""
    text = text.strip()
    if not text:
        return None

    draw = ImageDraw.Draw(Image.new("L", (1, 1)))
    for size in FONT_SIZES:
        font = ImageFont.truetype(FONT, size)
        wrapped = _wrap(text, font)
        if wrapped is None:
            continue

        spacing = size // 6
        left, top, right, bottom = draw.multiline_textbbox(
            (0, 0), wrapped, font=font, align="center", spacing=spacing
        )
        if right - left > MAX_WIDTH or bottom - top > MAX_HEIGHT:
            continue

        # Center the visible glyphs, including their vowel marks.
        x, y = CONTENT_CENTER
        origin = (x - (left + right) / 2, y - (top + bottom) / 2)
        image = window(theme).copy()
        ImageDraw.Draw(image).multiline_text(
            origin, wrapped, font=font, align="center", fill=theme.ink, spacing=spacing
        )
        with BytesIO() as output:
            image.save(output, format="PNG", compress_level=5)
            return output.getvalue()

    return None

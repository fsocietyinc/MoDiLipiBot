"""Render Modi text on a reusable 1080p background."""

from functools import cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ASSETS = Path(__file__).with_name("assets")
SIZE = (1920, 1080)
MAX_WIDTH, MAX_HEIGHT = (int(side * 0.85) for side in SIZE)
FONT_SIZES = (120, 100, 80, 64, 52, 42, 34, 28)


@cache
def _background() -> Image.Image:
    """Prepare the template once. Always draw on a copy."""
    with Image.open(ASSETS / "background1.png") as source:
        fitted = ImageOps.fit(source, SIZE, Image.Resampling.LANCZOS)
    return fitted.filter(ImageFilter.GaussianBlur(radius=8)).convert("RGB")


def _wrap(text: str, font: ImageFont.FreeTypeFont) -> str | None:
    """Keep paragraphs and attribution breaks. Retry smaller if a word won't fit."""
    lines: list[str] = []
    # Keep measured words local to this request and font size.
    measure = cache(font.getlength)
    space = measure(" ")
    for paragraph in text.split("\n"):
        line: list[str] = []
        width = 0.0
        for word in paragraph.split():
            # Stop measuring once this size cannot fit vertically.
            if len(lines) * font.size > MAX_HEIGHT:
                return None

            if word == "-":
                if line:
                    lines.append(" ".join(line))
                lines.extend(("", "-"))
                line = []
                width = 0.0
                continue

            word_width = measure(word)
            if word_width > MAX_WIDTH:
                return None
            if width + word_width > MAX_WIDTH:
                lines.append(" ".join(line))
                line = []
                width = 0.0
            line.append(word)
            width += word_width + space

        if line or not paragraph.strip():
            lines.append(" ".join(line))
    return "\n".join(lines).strip()


def render_png(text: str) -> bytes | None:
    """Return an independent PNG, or None if the text cannot fit legibly."""
    text = text.strip()
    if not text:
        return None

    image = _background().copy()
    draw = ImageDraw.Draw(image)
    for size in FONT_SIZES:
        font = ImageFont.truetype(ASSETS / "NotoSansModiAdvanced.ttf", size)
        wrapped = _wrap(text, font)
        if wrapped is None:
            continue

        stroke = max(1, size // 25)
        left, top, right, bottom = draw.multiline_textbbox(
            (0, 0), wrapped, font=font, align="center", stroke_width=stroke
        )
        if right - left > MAX_WIDTH or bottom - top > MAX_HEIGHT:
            continue

        # The glyph bounds can start away from the origin, especially with marks.
        origin = ((SIZE[0] - left - right) / 2, (SIZE[1] - top - bottom) / 2)
        draw.multiline_text(
            origin,
            wrapped,
            font=font,
            align="center",
            fill="white",
            stroke_width=stroke,
            stroke_fill="black",
        )
        with BytesIO() as output:
            image.save(output, format="PNG", compress_level=5)
            return output.getvalue()

    return None

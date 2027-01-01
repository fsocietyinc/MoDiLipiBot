"""Draw a macOS-style window over layered, curved gradients."""

from enum import StrEnum
from functools import cache
from math import pi, sin
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont, ImageOps

FONT = Path(__file__).with_name("assets") / "NotoSansModiAdvanced.ttf"
SIZE = (1920, 1080)
WINDOW = (184, 154, 1736, 926)
TITLE_HEIGHT = 88
CONTENT_CENTER = (SIZE[0] // 2, (SIZE[1] + TITLE_HEIGHT) // 2)
MAX_WIDTH = WINDOW[2] - WINDOW[0] - 144
MAX_HEIGHT = WINDOW[3] - WINDOW[1] - TITLE_HEIGHT - 96


class Theme(StrEnum):
    DAWN = "Dawn"
    TIDE = "Tide"
    NIGHT = "Night"

    @property
    def ink(self) -> str:
        return "#f7f6ff" if self == Theme.NIGHT else "#222130"


DEFAULT_THEME = Theme.DAWN

# Each pair describes the colors along a sweep of the wallpaper.
PALETTES = {
    Theme.DAWN: (
        ("#ffad85", "#ffdf91"),
        ("#ff5681", "#ff9561"),
        ("#be287e", "#ff5a52"),
        ("#532277", "#ef3379"),
        ("#302067", "#9b48cb"),
    ),
    Theme.TIDE: (
        ("#8de5ff", "#c8ffdf"),
        ("#268ce7", "#32e5c6"),
        ("#2849ab", "#00bfbf"),
        ("#172c7a", "#0088b0"),
        ("#091d54", "#2565b3"),
    ),
    Theme.NIGHT: (
        ("#241556", "#1657ae"),
        ("#722dd7", "#599cff"),
        ("#ed53cb", "#834de5"),
        ("#733abc", "#2233ae"),
        ("#191051", "#3c1a84"),
    ),
}


def _wallpaper(theme: Theme) -> Image.Image:
    # Generate gradient bands at half resolution and soften only their edges.
    width, height = SIZE[0] // 2, SIZE[1] // 2
    gradient = Image.linear_gradient("L").rotate(90).resize((width, height))
    sky, *bands = PALETTES[theme]
    canvas = ImageOps.colorize(gradient, *sky)
    phase = {Theme.DAWN: 0, Theme.TIDE: -0.9, Theme.NIGHT: 1.4}[theme]
    for index, colors in enumerate(bands, start=1):
        band = ImageOps.colorize(gradient, *colors)
        edge = []
        for x in range(width + 1):
            t = 1 - x / width if theme == Theme.TIDE else x / width
            y = 0.55 + 0.22 * index - 1.12 * t
            y += 0.19 * sin(2 * pi * t + index * 0.72 + phase)
            edge.append((x, round(y * height)))
        mask = Image.new("L", canvas.size)
        ImageDraw.Draw(mask).polygon([(0, height), *edge, (width, height)], 255)
        canvas.paste(band, mask=mask.filter(ImageFilter.GaussianBlur(1.2)))
    return canvas.resize(SIZE, Image.Resampling.BICUBIC)


@cache
def window(theme: Theme) -> Image.Image:
    """Cache the three empty templates. Callers draw only on a copy."""
    image = _wallpaper(theme)
    dark = theme == Theme.NIGHT
    left, top, right, bottom = WINDOW
    mask = Image.new("L", SIZE)
    ImageDraw.Draw(mask).rounded_rectangle(WINDOW, radius=36, fill=255)
    glass = image.filter(ImageFilter.GaussianBlur(56))
    tint = "#141424" if dark else "#ffffff"
    glass = Image.blend(glass, Image.new("RGB", SIZE, tint), 0.85)

    shadow = Image.new("L", SIZE)
    ImageDraw.Draw(shadow).rounded_rectangle(
        (left, top + 36, right, bottom + 36), radius=36, fill=115
    )
    image.paste("#0e071f", (0, 0, *SIZE), shadow.filter(ImageFilter.GaussianBlur(44)))
    image.paste(glass, mask=mask)

    draw = ImageDraw.Draw(image, "RGBA")
    draw.rounded_rectangle(
        WINDOW, 36, outline=(255, 255, 255, 95 if dark else 210), width=2
    )
    divider = top + TITLE_HEIGHT
    draw.line((left, divider, right, divider), (*ImageColor.getrgb(theme.ink), 34), 2)
    for i, color in enumerate(("#ff5f57", "#ffbd2e", "#28c840")):
        x, y = left + 48 + i * 44, top + TITLE_HEIGHT // 2
        draw.ellipse((x - 14, y - 14, x + 14, y + 14), color, (0, 0, 0, 30))
    draw.text(
        (SIZE[0] // 2, top + TITLE_HEIGHT // 2),
        "मोडी लिपी",
        anchor="mm",
        font=ImageFont.truetype(FONT, 36),
        fill=(*ImageColor.getrgb(theme.ink), 188),
    )
    return image

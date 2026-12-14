"""Генерация иконки и заставки для Android-сборки.

Запуск:  python -m tools.make_assets
Результат: assets/icon.png (512x512), assets/presplash.png (1280x720).
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

NAVY_TOP = (12, 16, 38)
NAVY_BOTTOM = (26, 22, 66)
GOLD = (245, 201, 92)
GOLD_SOFT = (214, 168, 62)
TEXT = (240, 244, 255)
MUTED = (154, 164, 192)
ELEMENTS = [
    (255, 122, 89),   # огонь
    (111, 199, 255),  # лёд
    (111, 224, 152),  # лес
    (201, 161, 90),   # земля
    (217, 202, 255),  # ветер
    (177, 138, 255),  # тьма
]

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def _background(width: int, height: int) -> Image.Image:
    image = Image.new("RGB", (width, height), NAVY_TOP)
    draw = ImageDraw.Draw(image)
    for y in range(height):
        t = y / max(1, height - 1)
        color = tuple(
            int(NAVY_TOP[i] + (NAVY_BOTTOM[i] - NAVY_TOP[i]) * t) for i in range(3)
        )
        draw.line([(0, y), (width, y)], fill=color)

    # мягкое свечение в центре
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    radius = int(min(width, height) * 0.55)
    steps = 60
    for step in range(steps, 0, -1):
        r = radius * step // steps
        alpha = int(10 + 26 * (1 - step / steps))
        gdraw.ellipse(
            (width // 2 - r, height // 2 - r, width // 2 + r, height // 2 + r),
            fill=(*GOLD_SOFT, alpha),
        )
    glow = glow.filter(ImageFilter.GaussianBlur(radius // 8))
    image = Image.alpha_composite(image.convert("RGBA"), glow).convert("RGB")
    return image


def _ring(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int, width: int) -> None:
    draw.ellipse(
        (cx - radius, cy - radius, cx + radius, cy + radius),
        outline=GOLD,
        width=width,
    )
    # десять меток по кругу — десять зон
    for index in range(10):
        angle = math.radians(-90 + index * 36)
        x = cx + math.cos(angle) * radius
        y = cy + math.sin(angle) * radius
        dot = max(2, radius // 22)
        color = ELEMENTS[index % len(ELEMENTS)]
        draw.ellipse((x - dot, y - dot, x + dot, y + dot), fill=color)


def make_icon() -> Path:
    size = 512
    image = _background(size, size)
    draw = ImageDraw.Draw(image)
    _ring(draw, size // 2, int(size * 0.45), int(size * 0.30), 9)

    font = _font(FONT_BOLD, int(size * 0.32))
    text = "10"
    box = draw.textbbox((0, 0), text, font=font)
    draw.text(
        ((size - (box[2] - box[0])) / 2 - box[0], size * 0.45 - (box[3] - box[1]) / 2 - box[1]),
        text,
        font=font,
        fill=GOLD,
    )

    small = _font(FONT_BOLD, int(size * 0.058))
    label = "АРЕНА ЗОН"
    box = draw.textbbox((0, 0), label, font=small)
    draw.text(
        ((size - (box[2] - box[0])) / 2 - box[0], size * 0.80),
        label,
        font=small,
        fill=TEXT,
    )

    ASSETS.mkdir(parents=True, exist_ok=True)
    path = ASSETS / "icon.png"
    image.save(path)
    return path


def make_presplash() -> Path:
    width, height = 1280, 720
    image = _background(width, height)
    draw = ImageDraw.Draw(image)
    _ring(draw, width // 2, int(height * 0.37), int(height * 0.27), 8)

    big = _font(FONT_BOLD, 170)
    box = draw.textbbox((0, 0), "10", font=big)
    draw.text(
        ((width - (box[2] - box[0])) / 2 - box[0], height * 0.37 - (box[3] - box[1]) / 2 - box[1]),
        "10",
        font=big,
        fill=GOLD,
    )

    title = _font(FONT_BOLD, 44)
    label = "АРЕНА ДЕСЯТИ ЗОН"
    box = draw.textbbox((0, 0), label, font=title)
    draw.text(
        ((width - (box[2] - box[0])) / 2 - box[0], height * 0.70),
        label,
        font=title,
        fill=TEXT,
    )

    sub = _font(FONT_REGULAR, 22)
    subtitle = "карточная стратегия на Kivy"
    box = draw.textbbox((0, 0), subtitle, font=sub)
    draw.text(
        ((width - (box[2] - box[0])) / 2 - box[0], height * 0.79),
        subtitle,
        font=sub,
        fill=MUTED,
    )

    ASSETS.mkdir(parents=True, exist_ok=True)
    path = ASSETS / "presplash.png"
    image.save(path)
    return path


def main() -> None:
    print("icon:", make_icon())
    print("presplash:", make_presplash())


if __name__ == "__main__":
    main()

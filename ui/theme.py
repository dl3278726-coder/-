"""Цвета, шрифты и вспомогательные функции оформления."""
from __future__ import annotations

import os

from kivy import kivy_data_dir
from kivy.metrics import dp, sp

from game.cards import ELEMENT_COLORS, ELEMENT_DARK_COLORS, ELEMENT_LETTERS, Element

# ---------------------------------------------------------------------------
# Палитра
# ---------------------------------------------------------------------------
BG_TOP = (0.043, 0.055, 0.105, 1.0)
BG_BOTTOM = (0.016, 0.020, 0.043, 1.0)
PANEL = (0.078, 0.098, 0.165, 1.0)
PANEL_2 = (0.110, 0.137, 0.220, 1.0)
PANEL_3 = (0.145, 0.176, 0.275, 1.0)
LINE = (0.255, 0.318, 0.470, 1.0)

TEXT = (0.941, 0.953, 1.0, 1.0)
MUTED = (0.612, 0.671, 0.796, 1.0)
DIM = (0.404, 0.455, 0.576, 1.0)

GOLD = (0.976, 0.792, 0.361, 1.0)
GOLD_DEEP = (0.639, 0.471, 0.153, 1.0)
DANGER = (1.0, 0.396, 0.396, 1.0)
DANGER_DEEP = (0.545, 0.149, 0.169, 1.0)
SUCCESS = (0.384, 0.859, 0.565, 1.0)
INFO = (0.478, 0.729, 1.0, 1.0)
TRAP = (0.776, 0.514, 1.0, 1.0)
SHADOW = (0.0, 0.0, 0.0, 0.45)

ELEMENT_FACE = dict(ELEMENT_COLORS)
ELEMENT_DEEP = dict(ELEMENT_DARK_COLORS)

# ---------------------------------------------------------------------------
# Шрифты
# ---------------------------------------------------------------------------
_REGULAR = os.path.join(kivy_data_dir, "fonts", "Roboto-Regular.ttf")
_BOLD = os.path.join(kivy_data_dir, "fonts", "Roboto-Bold.ttf")
FONT_REGULAR = _REGULAR if os.path.exists(_REGULAR) else None
FONT_BOLD = _BOLD if os.path.exists(_BOLD) else None


def font_title() -> dict:
    kwargs = {"font_name": FONT_BOLD} if FONT_BOLD else {"bold": True}
    return kwargs


# ---------------------------------------------------------------------------
# Работа с цветом
# ---------------------------------------------------------------------------
def clamp01(value: float) -> float:
    return 0.0 if value < 0.0 else (1.0 if value > 1.0 else value)


def mix(c1, c2, t: float):
    """Смешать два RGBA-цвета (t=0 -> c1, t=1 -> c2)."""
    t = clamp01(t)
    return (
        c1[0] + (c2[0] - c1[0]) * t,
        c1[1] + (c2[1] - c1[1]) * t,
        c1[2] + (c2[2] - c1[2]) * t,
        (c1[3] if len(c1) > 3 else 1.0) + ((c2[3] if len(c2) > 3 else 1.0) - (c1[3] if len(c1) > 3 else 1.0)) * t,
    )


def alpha(color, value: float):
    return (color[0], color[1], color[2], value)


def lighten(color, t: float = 0.25):
    return mix(color, (1.0, 1.0, 1.0, 1.0), t)


def darken(color, t: float = 0.25):
    return mix(color, (0.0, 0.0, 0.0, 1.0), t)


def element_color(element: Element | None):
    return ELEMENT_FACE.get(element, INFO)


def element_deep(element: Element | None):
    return ELEMENT_DEEP.get(element, PANEL_2)


def element_letter(element: Element | None) -> str:
    return ELEMENT_LETTERS.get(element, "?")


# ---------------------------------------------------------------------------
# Текстуры (создаются один раз и кэшируются)
# ---------------------------------------------------------------------------
_GRADIENT_CACHE: dict = {}
_RADIAL_CACHE: dict = {}


def gradient_texture(top, bottom, steps: int = 96):
    """Вертикальный градиент 1xN как текстура Kivy."""
    key = (tuple(top), tuple(bottom), steps)
    if key in _GRADIENT_CACHE:
        return _GRADIENT_CACHE[key]
    from kivy.graphics.texture import Texture

    texture = Texture.create(size=(1, steps), colorfmt="rgba")
    buf = bytearray()
    for i in range(steps):
        t = i / (steps - 1)
        color = mix(bottom, top, t)
        buf.extend(
            (
                int(clamp01(color[0]) * 255),
                int(clamp01(color[1]) * 255),
                int(clamp01(color[2]) * 255),
                int(clamp01(color[3]) * 255),
            )
        )
    texture.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    texture.min_filter = "linear"
    texture.mag_filter = "linear"
    _GRADIENT_CACHE[key] = texture
    return texture


def radial_texture(color, size: int = 128, power: float = 2.2):
    """Мягкое круглое свечение (radial gradient) как текстура."""
    key = (tuple(color), size, power)
    if key in _RADIAL_CACHE:
        return _RADIAL_CACHE[key]
    from kivy.graphics.texture import Texture

    texture = Texture.create(size=(size, size), colorfmt="rgba")
    buf = bytearray(size * size * 4)
    center = (size - 1) / 2.0
    max_dist = center if center > 0 else 1.0
    index = 0
    for y in range(size):
        for x in range(size):
            dx = (x - center) / max_dist
            dy = (y - center) / max_dist
            dist = min(1.0, (dx * dx + dy * dy) ** 0.5)
            falloff = (1.0 - dist) ** power
            buf[index] = int(clamp01(color[0]) * 255)
            buf[index + 1] = int(clamp01(color[1]) * 255)
            buf[index + 2] = int(clamp01(color[2]) * 255)
            buf[index + 3] = int(clamp01(falloff * (color[3] if len(color) > 3 else 1.0)) * 255)
            index += 4
    texture.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    texture.min_filter = "linear"
    texture.mag_filter = "linear"
    _RADIAL_CACHE[key] = texture
    return texture


__all__ = [
    "BG_TOP",
    "BG_BOTTOM",
    "PANEL",
    "PANEL_2",
    "PANEL_3",
    "LINE",
    "TEXT",
    "MUTED",
    "DIM",
    "GOLD",
    "GOLD_DEEP",
    "DANGER",
    "DANGER_DEEP",
    "SUCCESS",
    "INFO",
    "TRAP",
    "SHADOW",
    "ELEMENT_FACE",
    "ELEMENT_DEEP",
    "FONT_REGULAR",
    "FONT_BOLD",
    "font_title",
    "mix",
    "alpha",
    "lighten",
    "darken",
    "element_color",
    "element_deep",
    "element_letter",
    "gradient_texture",
    "radial_texture",
    "dp",
    "sp",
]

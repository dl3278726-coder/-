"""Предпросмотр компоновки интерфейса (макет, не скриншот Kivy).

Рисует ту же сетку 5x2 зон, руку, боковую панель и цвета, что и ui/screens.py.
Запуск:  python -m tools.preview
Результат: docs/preview.png
"""
from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from game.cards import CARDS_BY_ID, ZONES

W, H = 1400, 900
OUT = Path(__file__).resolve().parent.parent / "docs" / "preview.png"

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
FONT_REG = os.path.join(FONT_DIR, "DejaVuSans.ttf")
FONT_BOLD = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")


def rgb(color) -> tuple[int, int, int]:
    return tuple(int(max(0.0, min(1.0, c)) * 255) for c in color[:3])


def blend(bg, color, t: float):
    """Непрозрачный цвет: color поверх bg с прозрачностью t (как в Kivy)."""
    return tuple(bg[i] + (color[i] - bg[i]) * max(0.0, min(1.0, t)) for i in range(3))


BG_TOP = (0.043, 0.055, 0.105)
BG_BOTTOM = (0.016, 0.020, 0.043)
PANEL = (0.078, 0.098, 0.165)
PANEL_2 = (0.110, 0.137, 0.220)
PANEL_3 = (0.145, 0.176, 0.275)
LINE = (0.255, 0.318, 0.470)
TEXT = (0.941, 0.953, 1.0)
MUTED = (0.612, 0.671, 0.796)
DIM = (0.404, 0.455, 0.576)
GOLD = (0.976, 0.792, 0.361)
DANGER = (1.0, 0.396, 0.396)
SUCCESS = (0.384, 0.859, 0.565)
INFO = (0.478, 0.729, 1.0)
TRAP = (0.776, 0.514, 1.0)
DARK_TEXT = (0.055, 0.060, 0.095)

ELEM_COLORS = {
    "fire": (1.00, 0.42, 0.24),
    "ice": (0.36, 0.78, 0.98),
    "forest": (0.42, 0.82, 0.45),
    "earth": (0.80, 0.62, 0.36),
    "wind": (0.66, 0.90, 0.82),
    "dark": (0.68, 0.48, 0.96),
}
ELEM_DEEP = {
    "fire": (0.34, 0.11, 0.06),
    "ice": (0.06, 0.20, 0.30),
    "forest": (0.07, 0.24, 0.13),
    "earth": (0.26, 0.18, 0.08),
    "wind": (0.10, 0.26, 0.24),
    "dark": (0.18, 0.10, 0.30),
}
ELEM_LETTERS = {"fire": "О", "ice": "Л", "forest": "С", "earth": "З", "wind": "В", "dark": "Т"}

_fonts: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(size: int, bold: bool = False):
    key = ("bold" if bold else "reg", size)
    if key not in _fonts:
        try:
            _fonts[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
        except OSError:
            _fonts[key] = ImageFont.load_default()
    return _fonts[key]


def text(draw, xy, value, size=12, color=TEXT, bold=False, anchor="la"):
    draw.text(xy, str(value), font=font(size, bold), fill=rgb(color), anchor=anchor)


def wrap(draw, value, max_width, size, bold=False):
    words = str(value).split()
    lines, current = [], ""
    for word in words:
        probe = (current + " " + word).strip()
        if draw.textlength(probe, font=font(size, bold)) <= max_width:
            current = probe
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def rounded(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def elem(key):
    return ELEM_COLORS.get(key, INFO)


def deep(key):
    return ELEM_DEEP.get(key, PANEL_2)


def dot(draw, cx, cy, r, key):
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rgb(elem(key)))
    text(draw, (cx, cy + 1), ELEM_LETTERS.get(key, "?"), max(7, int(r * 1.1)), DARK_TEXT, True, "mm")


# ---------------------------------------------------------------------------
# Фон
# ---------------------------------------------------------------------------
def draw_background(image: Image.Image) -> None:
    draw = ImageDraw.Draw(image)
    for y in range(H):
        draw.line((0, y, W, y), fill=rgb(blend(BG_BOTTOM, BG_TOP, 1.0 - y / H)))

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow = ImageDraw.Draw(layer)
    for color, (cx, cy), radius, alpha in (
        ((0.16, 0.30, 0.95), (0.10, 0.30), 560, 90),
        ((1.00, 0.52, 0.24), (0.92, 0.78), 480, 55),
        ((0.55, 0.25, 1.00), (0.60, 0.02), 520, 60),
    ):
        glow.ellipse(
            (cx * W - radius, cy * H - radius, cx * W + radius, cy * H + radius),
            fill=(*rgb(color), alpha),
        )
    layer = layer.filter(ImageFilter.GaussianBlur(160))
    image.alpha_composite(layer)


# ---------------------------------------------------------------------------
# Зоны и карты
# ---------------------------------------------------------------------------
def draw_character_card(draw, box, data):
    x1, y1, x2, y2 = box
    accent = elem(data.get("element", "wind"))
    doubled = data.get("doubled", False)
    body = blend(PANEL_2, accent, 0.17 if doubled else 0.07)
    border = GOLD if doubled else accent

    rounded(draw, box, 9, fill=rgb(body),
            outline=rgb(border), width=2 if doubled else 1)
    text(draw, (x1 + 7, y1 + 4), data.get("name", ""), 13,
         GOLD if doubled else TEXT, True)

    if doubled:
        rounded(draw, (x2 - 32, y1 + 5, x2 - 6, y1 + 21), 4, fill=rgb(GOLD))
        text(draw, ((x2 - 32 + x2 - 6) / 2, y1 + 13), "x2", 9, DARK_TEXT, True, "mm")

    chip_w = (x2 - x1 - 18) / 2
    chip_fill = blend(body, GOLD, 0.20)
    rounded(draw, (x1 + 5, y1 + 26, x1 + 5 + chip_w, y1 + 44), 5, fill=rgb(chip_fill))
    text(draw, (x1 + 5 + chip_w / 2, y1 + 35), f"СИЛА {data.get('attack', 0)}", 10, GOLD, True, "mm")

    hp_fill = blend(body, SUCCESS, 0.20)
    rounded(draw, (x1 + 13 + chip_w, y1 + 26, x2 - 5, y1 + 44), 5, fill=rgb(hp_fill))
    text(draw, ((x1 + 13 + chip_w + x2 - 5) / 2, y1 + 35),
         f"ЗД {data.get('health', 0)}", 10, SUCCESS, True, "mm")

    status = data.get("status")
    if status:
        color = {"ЩИТ": INFO, "СОН": MUTED, "ПРОКЛЯТ": TRAP}.get(status, INFO)
        rounded(draw, (x1 + 5, y1 + 48, x1 + 61, y1 + 63), 4,
                fill=rgb(blend(body, color, 0.22)))
        text(draw, (x1 + 33, y1 + 55), status, 8, color, True, "mm")

    ratio = max(0.0, min(1.0, data.get("health", 1) / max(1, data.get("max_health", 1))))
    bar_color = blend(DANGER, SUCCESS, ratio)
    rounded(draw, (x1 + 5, y2 - 8, x2 - 5, y2 - 3), 2, fill=rgb((0.05, 0.06, 0.09)))
    if ratio > 0:
        rounded(draw, (x1 + 5, y2 - 8, x1 + 5 + (x2 - x1 - 10) * ratio, y2 - 3), 2,
                fill=rgb(bar_color))


def draw_zone(draw, box, zone, character=None, trap=False, trap_label="?", highlight=None, selected=False):
    x1, y1, x2, y2 = box
    accent = elem(zone.element.value)
    body = blend(PANEL, deep(zone.element.value), 0.55)
    rounded(draw, box, 12, fill=rgb(body), outline=rgb(blend(body, accent, 0.42)), width=1)

    if highlight == "target":
        rounded(draw, box, 12, outline=rgb(blend(body, DANGER, 0.95)), width=2)
    elif highlight == "play":
        rounded(draw, box, 12, outline=rgb(blend(body, SUCCESS, 0.95)), width=2)
    elif selected:
        rounded(draw, box, 12, outline=rgb(blend(body, GOLD, 0.95)), width=2)

    text(draw, (x1 + 7, y1 + 6), zone.name.upper(), 10, accent, True)
    dot(draw, x2 - 16, y1 + 14, 8, zone.element.value)

    if trap:
        rounded(draw, (x2 - 50, y1 + 6, x2 - 28, y1 + 22), 4,
                fill=rgb(blend(body, TRAP, 0.38)), outline=rgb(blend(body, TRAP, 0.85)))
        text(draw, (x2 - 39, y1 + 14), trap_label, 10, TRAP, True, "mm")

    content = (x1 + 4, y1 + 24, x2 - 4, y2 - 4)
    if character is None:
        text(draw, ((x1 + x2) / 2, (content[1] + content[3]) / 2), "+", 24,
             blend(body, MUTED, 0.40), False, "mm")
        return
    draw_character_card(draw, content, character)


def draw_hand_card(draw, box, card, selected=False):
    x1, y1, x2, y2 = box
    accent = elem(card.element.value) if card.element else (TRAP if card.is_trap else INFO)
    body = blend(PANEL_2, accent, 0.12)
    rounded(draw, (x1, y1 - 4, x2, y2 - 4), 11, fill=rgb((0.02, 0.03, 0.05)))
    rounded(draw, box, 11, fill=rgb(body),
            outline=rgb(GOLD if selected else blend(body, LINE, 0.75)),
            width=2 if selected else 1)
    rounded(draw, (x1 + 1, y1 + 1, x2 - 1, y1 + 8), 7, fill=rgb(accent))

    rounded(draw, (x1 + 5, y1 + 12, x1 + 31, y1 + 38), 13, fill=rgb(GOLD))
    text(draw, (x1 + 18, y1 + 26), card.cost, 13, DARK_TEXT, True, "mm")
    if card.element is not None:
        dot(draw, x2 - 15, y1 + 25, 9, card.element.value)

    name_lines = wrap(draw, card.name, x2 - x1 - 14, 11, True)
    for index, line in enumerate(name_lines[:2]):
        text(draw, ((x1 + x2) / 2, y1 + 52 + index * 13), line, 11, TEXT, True, "mm")
    kind_label = {"character": "ПЕРСОНАЖ", "buff": "СПОСОБНОСТЬ", "trap": "ЛОВУШКА"}[card.kind]
    text(draw, ((x1 + x2) / 2, y1 + 52 + len(name_lines[:2]) * 13 + 4), kind_label, 8,
         accent, True, "mm")

    if card.is_character:
        chip_w = (x2 - x1 - 16) / 2
        rounded(draw, (x1 + 6, y2 - 48, x1 + 6 + chip_w, y2 - 12), 6,
                fill=rgb(blend(body, GOLD, 0.20)))
        text(draw, (x1 + 6 + chip_w / 2, y2 - 39), "СИЛА", 8, MUTED, False, "mm")
        text(draw, (x1 + 6 + chip_w / 2, y2 - 24), card.attack, 13, GOLD, True, "mm")
        rounded(draw, (x1 + 10 + chip_w, y2 - 48, x2 - 6, y2 - 12), 6,
                fill=rgb(blend(body, SUCCESS, 0.20)))
        text(draw, (x1 + 10 + chip_w + (x2 - x1 - 16 - chip_w) / 2, y2 - 39), "ЗД", 8,
             MUTED, False, "mm")
        text(draw, (x1 + 10 + chip_w + (x2 - x1 - 16 - chip_w) / 2, y2 - 24), card.health,
             13, SUCCESS, True, "mm")
    else:
        lines = wrap(draw, card.text, x2 - x1 - 14, 8)[:4]
        start_y = y2 - 16 - len(lines) * 10
        for index, line in enumerate(lines):
            text(draw, ((x1 + x2) / 2, start_y + index * 10), line, 8, MUTED, False, "mm")


# ---------------------------------------------------------------------------
# Боковая панель
# ---------------------------------------------------------------------------
def panel(draw, box, radius=14, fill=PANEL):
    rounded(draw, box, radius, fill=rgb(fill), outline=rgb(blend(fill, LINE, 0.55)))


def draw_side_panel(draw, x1, y1, x2, y2):
    turn_box = (x1, y1, x2, y1 + 86)
    panel(draw, turn_box)
    text(draw, ((x1 + x2) / 2, y1 + 32), "ВАШ ХОД", 22, GOLD, True, "mm")
    text(draw, ((x1 + x2) / 2, y1 + 62), "РАУНД 5  ·  ЭНЕРГИЯ 4/10", 10, MUTED, False, "mm")

    energy_box = (x1, y1 + 94, x2, y1 + 156)
    panel(draw, energy_box)
    text(draw, (x1 + 11, y1 + 103), "ЭНЕРГИЯ", 10, MUTED)
    text(draw, (x2 - 11, y1 + 103), "4 / 10", 11, GOLD, True, "ra")
    pip_w = (x2 - x1 - 20 - 9 * 3) / 10
    for i in range(10):
        px = x1 + 10 + i * (pip_w + 3)
        py = y1 + 133
        rounded(draw, (px, py, px + pip_w, py + 8), 3,
                fill=rgb(GOLD) if i < 4 else rgb(blend(PANEL, GOLD, 0.16)))

    hint_box = (x1, y1 + 164, x2, y1 + 256)
    panel(draw, hint_box, fill=blend(PANEL, PANEL_2, 0.8))
    hint = ("Игнис (сила 1000) выбран. Кликните по персонажу противника, "
            "чтобы атаковать.")
    for index, line in enumerate(wrap(draw, hint, x2 - x1 - 22, 10)):
        text(draw, (x1 + 11, y1 + 176 + index * 14), line, 10, TEXT)

    end_box = (x1, y1 + 264, x2, y1 + 314)
    rounded(draw, (x1, y1 + 266, x2, y1 + 312), 12, fill=rgb((0.02, 0.02, 0.03)))
    rounded(draw, end_box, 12, fill=rgb(GOLD))
    text(draw, ((x1 + x2) / 2, y1 + 289), "ЗАВЕРШИТЬ ХОД", 14, DARK_TEXT, True, "mm")

    row_y = y1 + 322
    small_w = (x2 - x1 - 8) / 2
    for index, label in enumerate(("ПРАВИЛА", "В МЕНЮ")):
        bx = x1 + index * (small_w + 8)
        panel(draw, (bx, row_y, bx + small_w, row_y + 30), radius=9, fill=PANEL_2)
        text(draw, (bx + small_w / 2, row_y + 16), label, 10, MUTED, True, "mm")

    log_y = row_y + 44
    text(draw, (x1, log_y), "ЖУРНАЛ БОЯ", 9, MUTED, True)
    log_box = (x1, log_y + 18, x2, y2)
    panel(draw, log_box)

    lines = [
        ("Вы выставляете «Игнис» в зону «Вулкан» — сила удвоена!", INFO),
        ("Фроста получает 1000 урона (осталось 750)", DANGER),
        ("Фроста отвечает ударом на 500", (1.0, 0.62, 0.32)),
        ("Ловушка «Медвежий капкан» срабатывает в зоне «Чаща»!", TRAP),
        ("Сильва получает 750 урона (осталось 0)", DANGER),
        ("Сильва повержен!", DANGER),
        ("Вы ставите карту рубашкой вверх в зону «Утёс ветров»", TRAP),
        ("Ход противника · раунд 5", GOLD),
        ("Противник выставляет «Голем» в зону «Пустошь»", INFO),
        ("Голем (сила 500) атакует Игниса", DANGER),
        ("Игнис получает 500 урона (осталось 250)", DANGER),
        ("Игнис отвечает ударом на 500", (1.0, 0.62, 0.32)),
        ("Ваш ход. Энергия: 4. Разыграйте карту или атакуйте.", MUTED),
    ]
    ty = log_y + 28
    for line, color in lines:
        for chunk in wrap(draw, line, x2 - x1 - 22, 10):
            if ty > y2 - 14:
                return
            text(draw, (x1 + 10, ty), chunk, 10, color)
            ty += 13
        ty += 3


# ---------------------------------------------------------------------------
# Сборка макета
# ---------------------------------------------------------------------------
def main() -> None:
    image = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    draw_background(image)
    draw = ImageDraw.Draw(image)

    pad = 14
    left_x1, left_x2 = pad, W - pad - 302 - 12
    top, bottom = 12, H - 12

    text(draw, (left_x1, top + 4), "ТЁМНЫЙ ЖРЕЦ", 11, (1.0, 0.40, 0.50), True)
    text(draw, (left_x1 + 120, top + 5),
         "·   рука 3   ·   колода 5   ·   персонажи 4/6", 10, MUTED)

    grid_h = 303
    enemy_top = top + 26
    cell_w = (left_x2 - left_x1 - 4 * 6) / 5
    cell_h = (grid_h - 6) / 2

    enemy_state = {
        1: dict(name="Фроста", element="ice", attack=500, health=500, max_health=1000,
                doubled=True, status="ЩИТ"),
        3: dict(name="Голем", element="earth", attack=1000, health=1000, max_health=1000,
                doubled=True),
        7: dict(name="Игнис", element="fire", attack=500, health=250, max_health=750,
                status="СОН"),
    }
    enemy_traps = {9}

    for zone in ZONES:
        row, col = divmod(zone.index, 5)
        x1 = left_x1 + col * (cell_w + 6)
        y1 = enemy_top + row * (cell_h + 6)
        draw_zone(
            draw,
            (x1, y1, x1 + cell_w, y1 + cell_h),
            zone,
            enemy_state.get(zone.index),
            trap=zone.index in enemy_traps,
            highlight="target" if zone.index in (1, 3, 7) else None,
        )

    divider_y = enemy_top + grid_h + 6
    text(draw, ((left_x1 + left_x2) / 2, divider_y + 13), "—  РАУНД 5  —", 10, MUTED, True, "mm")

    player_top = divider_y + 28
    player_state = {
        0: dict(name="Игнис", element="fire", attack=1000, health=750, max_health=750,
                doubled=True),
        2: dict(name="Сильва", element="forest", attack=1500, health=250, max_health=500,
                doubled=True, status="ПРОКЛЯТ"),
        4: dict(name="Зефир", element="wind", attack=500, health=500, max_health=500,
                doubled=True, status="СОН"),
        5: dict(name="Ноктис", element="dark", attack=750, health=500, max_health=750),
    }
    player_traps = {8: "П"}

    for zone in ZONES:
        row, col = divmod(zone.index, 5)
        x1 = left_x1 + col * (cell_w + 6)
        y1 = player_top + row * (cell_h + 6)
        draw_zone(
            draw,
            (x1, y1, x1 + cell_w, y1 + cell_h),
            zone,
            player_state.get(zone.index),
            trap=zone.index in player_traps,
            trap_label=player_traps.get(zone.index, "?"),
            selected=zone.index == 0,
        )

    header_y = player_top + grid_h + 9
    text(draw, (left_x1, header_y), "ВЫ", 11, GOLD, True)
    text(draw, (left_x1 + 28, header_y + 1),
         "·   рука 6   ·   колода 7   ·   персонажи 5/6", 10, MUTED)

    hand_y = bottom - 170
    hand_cards = [
        CARDS_BY_ID["noctis"],
        CARDS_BY_ID["blessing"],
        CARDS_BY_ID["bear_trap"],
        CARDS_BY_ID["double_strike"],
        CARDS_BY_ID["stone_skin"],
        CARDS_BY_ID["living_water"],
    ]
    card_w, card_h, gap = 108, 148, 8
    for index, card in enumerate(hand_cards):
        x1 = left_x1 + 6 + index * (card_w + gap)
        y1 = hand_y + 12 - (9 if index == 1 else 0)
        draw_hand_card(draw, (x1, y1, x1 + card_w, y1 + card_h), card, selected=index == 1)

    draw_side_panel(draw, W - pad - 302, top, W - pad, bottom)

    # Виньетка по краям.
    vignette = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vdraw = ImageDraw.Draw(vignette)
    vdraw.rectangle((0, 0, W, H), outline=(0, 0, 0, 110), width=30)
    vignette = vignette.filter(ImageFilter.GaussianBlur(28))
    image = image.convert("RGBA")
    image.alpha_composite(vignette)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(OUT, quality=95)
    print(f"Сохранено: {OUT}")


if __name__ == "__main__":
    main()

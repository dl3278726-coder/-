"""Данные игры: стихии, зоны, карты и состав колоды.

Правила (кратко):
  * у каждого игрока 10 зон, у каждой зоны своя стихия;
  * если персонаж стоит в зоне своей стихии, его сила (атака) удваивается;
  * минимальное значение силы и здоровья — 250, все значения кратны 250;
  * в колоде ровно 16 карт: 6 персонажей + 10 карт способностей
    (6 усилений и 4 ловушки);
  * побеждает тот, кто уничтожит всех персонажей противника.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

# --------------------------------------------------------------------------
# Константы баланса
# --------------------------------------------------------------------------

MIN_STAT = 250          # минимальное значение силы/здоровья
STAT_STEP = 250         # шаг, которому кратны все значения

MAX_ENERGY = 10         # предел энергии
START_ENERGY = 0
ENERGY_PER_TURN = 2     # прирост энергии в начале хода
SECOND_PLAYER_ENERGY = 1  # компенсация второму игроку за второй ход
START_HAND = 4          # карт в стартовой руке
DRAW_PER_TURN = 1

ZONES_PER_PLAYER = 10
ZONE_COLS = 5           # раскладка поля для интерфейса и соседства зон

DECK_CHARACTERS = 6
DECK_ABILITIES = 10


class Element(str, Enum):
    """Стихии персонажей и зон."""

    FIRE = "fire"
    ICE = "ice"
    FOREST = "forest"
    EARTH = "earth"
    WIND = "wind"
    DARK = "dark"


ELEMENT_NAMES: dict[Element, str] = {
    Element.FIRE: "Огонь",
    Element.ICE: "Лёд",
    Element.FOREST: "Лес",
    Element.EARTH: "Земля",
    Element.WIND: "Ветер",
    Element.DARK: "Тьма",
}

# Буква-эмблема для бейджа стихии (кириллица, чтобы не зависеть от шрифтов).
ELEMENT_LETTERS: dict[Element, str] = {
    Element.FIRE: "О",
    Element.ICE: "Л",
    Element.FOREST: "С",
    Element.EARTH: "З",
    Element.WIND: "В",
    Element.DARK: "Т",
}

# RGBA для интерфейса.
ELEMENT_COLORS: dict[Element, tuple[float, float, float, float]] = {
    Element.FIRE: (1.00, 0.42, 0.24, 1.0),
    Element.ICE: (0.36, 0.78, 0.98, 1.0),
    Element.FOREST: (0.42, 0.82, 0.45, 1.0),
    Element.EARTH: (0.80, 0.62, 0.36, 1.0),
    Element.WIND: (0.66, 0.90, 0.82, 1.0),
    Element.DARK: (0.68, 0.48, 0.96, 1.0),
}

ELEMENT_DARK_COLORS: dict[Element, tuple[float, float, float, float]] = {
    Element.FIRE: (0.34, 0.11, 0.06, 1.0),
    Element.ICE: (0.06, 0.20, 0.30, 1.0),
    Element.FOREST: (0.07, 0.24, 0.13, 1.0),
    Element.EARTH: (0.26, 0.18, 0.08, 1.0),
    Element.WIND: (0.10, 0.26, 0.24, 1.0),
    Element.DARK: (0.18, 0.10, 0.30, 1.0),
}


# --------------------------------------------------------------------------
# Зоны
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class ZoneDef:
    index: int
    name: str
    element: Element

    @property
    def element_name(self) -> str:
        return ELEMENT_NAMES[self.element]


ZONES: tuple[ZoneDef, ...] = (
    ZoneDef(0, "Вулкан", Element.FIRE),
    ZoneDef(1, "Ледник", Element.ICE),
    ZoneDef(2, "Чаща", Element.FOREST),
    ZoneDef(3, "Пустошь", Element.EARTH),
    ZoneDef(4, "Утёс ветров", Element.WIND),
    ZoneDef(5, "Бездна", Element.DARK),
    ZoneDef(6, "Кузня", Element.FIRE),
    ZoneDef(7, "Тундра", Element.ICE),
    ZoneDef(8, "Болото", Element.FOREST),
    ZoneDef(9, "Затмение", Element.DARK),
)

assert len(ZONES) == ZONES_PER_PLAYER


def _build_neighbors() -> dict[int, tuple[int, ...]]:
    result: dict[int, tuple[int, ...]] = {}
    for index in range(len(ZONES)):
        row, col = divmod(index, ZONE_COLS)
        neigh = []
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            r, c = row + dr, col + dc
            if 0 <= r < len(ZONES) // ZONE_COLS and 0 <= c < ZONE_COLS:
                neigh.append(r * ZONE_COLS + c)
        result[index] = tuple(neigh)
    return result


#: Соседние зоны (по раскладке 5x2) — нужны для «Руны взрыва».
ZONE_NEIGHBORS: dict[int, tuple[int, ...]] = _build_neighbors()


# --------------------------------------------------------------------------
# Карты
# --------------------------------------------------------------------------

CARD_CHARACTER = "character"
CARD_BUFF = "buff"
CARD_TRAP = "trap"

# Цели карт способностей
TARGET_NONE = "none"
TARGET_CHARACTER = "character"
TARGET_ZONE = "zone"


@dataclass(frozen=True)
class Card:
    id: str
    name: str
    kind: str
    cost: int
    text: str
    element: Element | None = None
    attack: int = 0
    health: int = 0
    effect: str = ""
    amount: int = 0
    target: str = TARGET_NONE
    lore: str = ""

    # ---- удобные свойства -------------------------------------------------
    @property
    def is_character(self) -> bool:
        return self.kind == CARD_CHARACTER

    @property
    def is_buff(self) -> bool:
        return self.kind == CARD_BUFF

    @property
    def is_trap(self) -> bool:
        return self.kind == CARD_TRAP

    @property
    def kind_name(self) -> str:
        return {
            CARD_CHARACTER: "Персонаж",
            CARD_BUFF: "Способность",
            CARD_TRAP: "Ловушка",
        }[self.kind]

    @property
    def element_name(self) -> str:
        return ELEMENT_NAMES[self.element] if self.element else ""


# ---- 6 карт персонажей ----------------------------------------------------

CHARACTERS: tuple[Card, ...] = (
    Card(
        id="zephyr",
        name="Зефир",
        kind=CARD_CHARACTER,
        cost=1,
        element=Element.WIND,
        attack=250,
        health=500,
        text="Быстрый разведчик. В зоне Ветра сила 500.",
        lore="Дышит легко и бьёт внезапно.",
    ),
    Card(
        id="frosta",
        name="Фроста",
        kind=CARD_CHARACTER,
        cost=2,
        element=Element.ICE,
        attack=250,
        health=1000,
        text="Ледяная стена. В зоне Льда сила 500.",
        lore="Её броня не трескается под ударами.",
    ),
    Card(
        id="ignis",
        name="Игнис",
        kind=CARD_CHARACTER,
        cost=2,
        element=Element.FIRE,
        attack=500,
        health=750,
        text="Пламенный боец. В зоне Огня сила 1000.",
        lore="Оставляет за собой пепел арен.",
    ),
    Card(
        id="silva",
        name="Сильва",
        kind=CARD_CHARACTER,
        cost=3,
        element=Element.FOREST,
        attack=750,
        health=500,
        text="Хищница чащи. В зоне Леса сила 1500.",
        lore="Её стрелы находят цель в любых зарослях.",
    ),
    Card(
        id="golem",
        name="Голем",
        kind=CARD_CHARACTER,
        cost=3,
        element=Element.EARTH,
        attack=500,
        health=1000,
        text="Живая скала. В зоне Земли сила 1000.",
        lore="Медлителен, но почти неразрушим.",
    ),
    Card(
        id="noctis",
        name="Ноктис",
        kind=CARD_CHARACTER,
        cost=4,
        element=Element.DARK,
        attack=750,
        health=750,
        text="Тень затмения. В зоне Тьмы сила 1500.",
        lore="Появляется там, где гаснет свет.",
    ),
)

# ---- 10 карт способностей: 6 усилений + 4 ловушки -------------------------

BUFFS: tuple[Card, ...] = (
    Card(
        id="blessing",
        name="Благословение силы",
        kind=CARD_BUFF,
        cost=1,
        effect="attack_up",
        amount=500,
        target=TARGET_CHARACTER,
        text="+500 к силе выбранного персонажа (навсегда).",
    ),
    Card(
        id="stone_skin",
        name="Каменная кожа",
        kind=CARD_BUFF,
        cost=1,
        effect="health_up",
        amount=500,
        target=TARGET_CHARACTER,
        text="+500 к здоровью: запас растёт, раны затягиваются.",
    ),
    Card(
        id="double_strike",
        name="Двойной удар",
        kind=CARD_BUFF,
        cost=2,
        effect="double_strike",
        amount=1,
        target=TARGET_CHARACTER,
        text="Персонаж атакует дважды в этот ход.",
    ),
    Card(
        id="ancestors_shield",
        name="Щит предков",
        kind=CARD_BUFF,
        cost=2,
        effect="shield",
        amount=50,
        target=TARGET_CHARACTER,
        text="Персонаж получает вдвое меньше урона до вашего следующего хода.",
    ),
    Card(
        id="living_water",
        name="Живая вода",
        kind=CARD_BUFF,
        cost=1,
        effect="heal",
        amount=750,
        target=TARGET_CHARACTER,
        text="Восстанавливает 750 здоровья выбранному персонажу.",
    ),
    Card(
        id="war_totem",
        name="Тотем войны",
        kind=CARD_BUFF,
        cost=2,
        effect="attack_all",
        amount=250,
        target=TARGET_NONE,
        text="+250 к силе всем вашим персонажам на поле.",
    ),
)

TRAPS: tuple[Card, ...] = (
    Card(
        id="bear_trap",
        name="Медвежий капкан",
        kind=CARD_TRAP,
        cost=1,
        effect="trap_damage",
        amount=750,
        target=TARGET_ZONE,
        text="Когда враг атакует персонажа в этой зоне, атакующий получает 750 урона.",
    ),
    Card(
        id="mirror_barrier",
        name="Зеркальный барьер",
        kind=CARD_TRAP,
        cost=1,
        effect="trap_mirror",
        amount=250,
        target=TARGET_ZONE,
        text="Отменяет атаку по этой зоне, атакующий получает 250 урона.",
    ),
    Card(
        id="blast_rune",
        name="Руна взрыва",
        kind=CARD_TRAP,
        cost=2,
        effect="trap_blast",
        amount=500,
        target=TARGET_ZONE,
        text="Атакующий получает 500 урона, а его соседи по полю — по 250.",
    ),
    Card(
        id="weakness_seal",
        name="Печать слабости",
        kind=CARD_TRAP,
        cost=2,
        effect="trap_curse",
        amount=50,
        target=TARGET_ZONE,
        text="Атака атакующего навсегда уменьшается вдвое (минимум 250), удар ослабляется вдвое.",
    ),
)

ABILITIES: tuple[Card, ...] = BUFFS + TRAPS

assert len(CHARACTERS) == DECK_CHARACTERS
assert len(ABILITIES) == DECK_ABILITIES
assert len(BUFFS) + len(TRAPS) == DECK_ABILITIES

#: Полный состав колоды: 6 персонажей + 10 способностей = 16 карт.
DECK: tuple[Card, ...] = CHARACTERS + ABILITIES
assert len(DECK) == DECK_CHARACTERS + DECK_ABILITIES

CARDS_BY_ID: dict[str, Card] = {card.id: card for card in DECK}


def build_deck() -> list[Card]:
    """Новая колода из 16 карт (копия списка, карты неизменяемы)."""
    return list(DECK)

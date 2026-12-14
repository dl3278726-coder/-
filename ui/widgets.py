"""Переиспользуемые визуальные компоненты интерфейса.

Всё рисуется средствами Kivy (canvas / OpenGL): градиенты, карты, зоны,
бейджи, кнопки и журнал боя не требуют внешних картинок.
"""
from __future__ import annotations

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import (
    BooleanProperty,
    ListProperty,
    NumericProperty,
    ObjectProperty,
    StringProperty,
)
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.cards import Card, ZoneDef

from . import theme as T


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------
def fit_text(label: Label) -> Label:
    """Держать text_size равным размеру виджета (для центрирования)."""
    label.text_size = (label.width, label.height)
    label.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
    return label


def contrast_text(color) -> tuple[float, float, float, float]:
    """Тёмный или светлый текст в зависимости от яркости фона."""
    luminance = 0.299 * color[0] + 0.587 * color[1] + 0.114 * color[2]
    return (0.05, 0.06, 0.10, 1.0) if luminance > 0.55 else T.TEXT


class Chip(Label):
    """Маленькая плашка с закруглённым фоном."""

    bg_color = ListProperty([0.0, 0.0, 0.0, 0.0])
    border_color = ListProperty([0.0, 0.0, 0.0, 0.0])
    radius = NumericProperty(dp(7))

    def __init__(self, **kwargs) -> None:
        kwargs.setdefault("font_size", sp(10))
        kwargs.setdefault("color", T.TEXT)
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        super().__init__(**kwargs)
        self.text_size = (self.width, self.height)
        with self.canvas.before:
            self._bg_color = Color(rgba=self.bg_color)
            self._bg = RoundedRectangle(radius=[self.radius], pos=self.pos, size=self.size)
            self._bc_color = Color(rgba=self.border_color)
            self._border = Line(width=1)
        self.bind(
            pos=self._sync,
            size=self._sync,
            bg_color=self._sync_colors,
            border_color=self._sync_colors,
            radius=self._sync,
        )
        self._sync()

    def _sync(self, *_args) -> None:
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._bg.radius = [self.radius]
        self._border.rounded_rectangle = (
            self.x,
            self.y,
            self.width,
            self.height,
            self.radius,
        )
        self.text_size = (self.width, self.height)

    def _sync_colors(self, *_args) -> None:
        self._bg_color.rgba = self.bg_color
        self._bc_color.rgba = self.border_color


class ElementDot(Widget):
    """Кружок с цветом и буквой стихии."""

    element = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        with self.canvas.before:
            self._color = Color(rgba=T.element_color(None))
            self._circle = Ellipse(pos=self.pos, size=self.size)
            self._ring_color = Color(rgba=(1, 1, 1, 0.28))
            self._ring = Line(width=1)
        self._letter = Label(
            text="?",
            font_size=sp(10),
            bold=True,
            color=(0.05, 0.05, 0.08, 1),
            halign="center",
            valign="middle",
        )
        self.add_widget(self._letter)
        fit_text(self._letter)
        self.bind(pos=self._sync, size=self._sync, element=self._refresh)
        self._refresh()

    def _refresh(self, *_args) -> None:
        self._color.rgba = T.element_color(self.element)
        self._letter.text = T.element_letter(self.element)
        self._sync()

    def _sync(self, *_args) -> None:
        size = min(self.width, self.height)
        offset_x = (self.width - size) / 2.0
        offset_y = (self.height - size) / 2.0
        self._circle.pos = (self.x + offset_x, self.y + offset_y)
        self._circle.size = (size, size)
        self._ring.circle = (
            self.x + self.width / 2.0,
            self.y + self.height / 2.0,
            size / 2.0 - 0.5,
        )
        self._letter.pos = (0, 0)
        self._letter.size = self.size
        self._letter.text_size = (self.width, self.height)
        self._letter.font_size = max(sp(8), size * 0.58)


# ---------------------------------------------------------------------------
# Фон
# ---------------------------------------------------------------------------
class GlowBackground(Widget):
    """Градиентный фон с мягкими цветными пятнами."""

    def __init__(
        self,
        top=T.BG_TOP,
        bottom=T.BG_BOTTOM,
        glows=(
            ((0.20, 0.32, 0.90, 0.30), (0.16, 0.20), (0.75, 0.75)),
            ((0.85, 0.45, 0.20, 0.20), (0.86, 0.72), (0.60, 0.60)),
            ((0.45, 0.20, 0.85, 0.22), (0.55, 0.05), (0.65, 0.65)),
        ),
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self._top = top
        self._bottom = bottom
        with self.canvas.before:
            self._bg_color = Color(rgba=(1, 1, 1, 1))
            self._bg = Rectangle(
                texture=T.gradient_texture(top, bottom), pos=self.pos, size=self.size
            )
            self._glows = []
            for color, (rx, ry), (rw, rh) in glows:
                # Цвет и прозрачность уже зашиты в текстуру свечения.
                gcolor = Color(rgba=(1, 1, 1, 1))
                ellipse = Ellipse(texture=T.radial_texture(color))
                self._glows.append((gcolor, ellipse, rx - rw / 2, ry - rh / 2, rw, rh))
        self.bind(pos=self._sync, size=self._sync)
        self._sync()

    def _sync(self, *_args) -> None:
        self._bg.pos = self.pos
        self._bg.size = self.size
        base = min(self.width, self.height)
        for _color, ellipse, rx, ry, rw, rh in self._glows:
            ellipse.size = (self.width * rw, base * rh)
            ellipse.pos = (
                self.x + self.width * rx,
                self.y + self.height * ry,
            )


# ---------------------------------------------------------------------------
# Кнопки
# ---------------------------------------------------------------------------
class ActionButton(ButtonBehavior, FloatLayout):
    """Кнопка с закруглённым фоном и подсветкой при нажатии."""

    text = StringProperty("")
    accent = ListProperty(list(T.GOLD))
    enabled = BooleanProperty(True)

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._hover = False
        with self.canvas.before:
            self._shadow_color = Color(rgba=(0, 0, 0, 0.35))
            self._shadow = RoundedRectangle(radius=[dp(12)], pos=self.pos, size=self.size)
            self._body_color = Color(rgba=self.accent)
            self._body = RoundedRectangle(radius=[dp(12)], pos=self.pos, size=self.size)
            self._shine_color = Color(rgba=(1, 1, 1, 0.0))
            self._shine = RoundedRectangle(radius=[dp(12)], pos=self.pos, size=self.size)
            self._border_color = Color(rgba=(1, 1, 1, 0.0))
            self._border = Line(width=1)

        self._label = Label(
            text=self.text,
            font_size=sp(14),
            bold=True,
            color=contrast_text(self.accent),
            halign="center",
            valign="middle",
            size_hint=(None, None),
        )
        self.add_widget(self._label)
        fit_text(self._label)

        self.bind(
            pos=self._sync,
            size=self._sync,
            text=self._on_text,
            accent=self._on_accent,
            state=self._on_state,
            enabled=self._on_enabled,
        )
        self._sync()

    # -- геометрия -----------------------------------------------------
    def _sync(self, *_args) -> None:
        for rect in (self._shadow, self._body, self._shine):
            rect.pos = self.pos
            rect.size = self.size
        self._shadow.pos = (self.x, self.y - dp(3))
        self._border.rounded_rectangle = (
            self.x,
            self.y,
            self.width,
            self.height,
            dp(12),
        )
        self._label.pos = (0, 0)
        self._label.size = self.size
        self._label.text_size = (self.width, self.height)

    def _on_text(self, *_args) -> None:
        self._label.text = self.text

    def _on_accent(self, *_args) -> None:
        self._body_color.rgba = self.accent
        self._label.color = contrast_text(self.accent)

    def _on_state(self, *_args) -> None:
        if not self.enabled:
            return
        if self.state == "down":
            self._body_color.rgba = T.lighten(self.accent, 0.18)
        else:
            self._body_color.rgba = self.accent

    def _on_enabled(self, *_args) -> None:
        self.disabled = not self.enabled
        self.opacity = 1.0 if self.enabled else 0.45


class SmallButton(ButtonBehavior, FloatLayout):
    """Компактная кнопка для панели."""

    text = StringProperty("")

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        with self.canvas.before:
            self._body_color = Color(rgba=T.PANEL_2)
            self._body = RoundedRectangle(radius=[dp(9)], pos=self.pos, size=self.size)
            self._border_color = Color(rgba=T.alpha(T.LINE, 0.8))
            self._border = Line(width=1)
        self._label = Label(
            text=self.text,
            font_size=sp(11),
            color=T.MUTED,
            halign="center",
            valign="middle",
            size_hint=(None, None),
        )
        self.add_widget(self._label)
        fit_text(self._label)
        self.bind(pos=self._sync, size=self._sync, text=self._on_text, state=self._on_state)
        self._sync()

    def _sync(self, *_args) -> None:
        self._body.pos = self.pos
        self._body.size = self.size
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(9))
        self._label.pos = (0, 0)
        self._label.size = self.size
        self._label.text_size = (self.width, self.height)

    def _on_text(self, *_args) -> None:
        self._label.text = self.text

    def _on_state(self, *_args) -> None:
        if self.state == "down":
            self._body_color.rgba = T.PANEL_3
        else:
            self._body_color.rgba = T.PANEL_2


# ---------------------------------------------------------------------------
# Карты в руке
# ---------------------------------------------------------------------------
class HandCard(ButtonBehavior, FloatLayout):
    """Карта в руке игрока."""

    card = ObjectProperty(None, allownone=True)
    selected = BooleanProperty(False)
    playable = BooleanProperty(True)

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        with self.canvas.before:
            self._shadow_color = Color(rgba=T.SHADOW)
            self._shadow = RoundedRectangle(radius=[dp(11)], pos=self.pos, size=self.size)
            self._body_color = Color(rgba=T.PANEL_2)
            self._body = RoundedRectangle(radius=[dp(11)], pos=self.pos, size=self.size)
            self._band_color = Color(rgba=T.INFO)
            self._band = RoundedRectangle(radius=[dp(8)], pos=self.pos, size=self.size)
            self._border_color = Color(rgba=T.alpha(T.LINE, 0.7))
            self._border = Line(width=1.2)
            self._glow_color = Color(rgba=(0, 0, 0, 0))
            self._glow = RoundedRectangle(radius=[dp(11)], pos=self.pos, size=self.size)

        # верхняя строка: стоимость и стихия
        self.cost_chip = Chip(
            text="0",
            font_size=sp(13),
            bold=True,
            size_hint=(None, None),
            size=(dp(26), dp(26)),
            radius=dp(13),
            bg_color=T.GOLD,
            color=(0.06, 0.06, 0.09, 1),
        )
        self.element_dot = ElementDot(size_hint=(None, None), size=(dp(20), dp(20)))
        self.name_label = Label(
            text="",
            font_size=sp(11.5),
            bold=True,
            color=T.TEXT,
            halign="center",
            valign="middle",
            size_hint=(None, None),
        )
        self.type_label = Label(
            text="",
            font_size=sp(8.5),
            color=T.MUTED,
            halign="center",
            valign="middle",
            size_hint=(None, None),
        )
        self.text_label = Label(
            text="",
            font_size=sp(8),
            color=T.alpha(T.MUTED, 0.95),
            halign="center",
            valign="middle",
            size_hint=(None, None),
        )
        self.stat_row = BoxLayout(
            orientation="horizontal", spacing=dp(3), size_hint=(None, None), height=dp(34)
        )
        self.atk_cell = Chip(
            text="СИЛА\n250",
            font_size=sp(9),
            bg_color=T.alpha(T.GOLD, 0.16),
            radius=dp(7),
            color=T.GOLD,
            bold=True,
        )
        self.hp_cell = Chip(
            text="ЗД\n250",
            font_size=sp(9),
            bg_color=T.alpha(T.SUCCESS, 0.16),
            radius=dp(7),
            color=T.SUCCESS,
            bold=True,
        )
        self.stat_row.add_widget(self.atk_cell)
        self.stat_row.add_widget(self.hp_cell)

        for child in (
            self.name_label,
            self.type_label,
            self.text_label,
            self.cost_chip,
            self.element_dot,
            self.stat_row,
        ):
            self.add_widget(child)

        self.bind(
            pos=self._sync,
            size=self._sync,
            card=self._refresh,
            selected=self._on_selected,
            playable=self._on_playable,
        )
        self._sync()
        self._refresh()

    # -- геометрия -----------------------------------------------------
    def _sync(self, *_args) -> None:
        pad = dp(7)
        self._shadow.pos = (self.x, self.y - dp(4))
        self._shadow.size = self.size
        for rect in (self._body, self._glow):
            rect.pos = self.pos
            rect.size = self.size
        band_h = dp(6)
        self._band.pos = (self.x, self.y + self.height - band_h - dp(1))
        self._band.size = (self.width, band_h + dp(3))
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(11))

        inner_w = max(dp(20), self.width - pad * 2)
        height = self.height
        self.cost_chip.pos = (dp(5), height - dp(31))
        self.element_dot.pos = (self.width - dp(25), height - dp(29))

        name_h = max(dp(22), height * 0.18)
        self.name_label.pos = (pad, height * 0.62)
        self.name_label.size = (inner_w, name_h)
        self.name_label.text_size = (inner_w, name_h)

        type_h = max(dp(12), height * 0.08)
        self.type_label.pos = (pad, height * 0.54)
        self.type_label.size = (inner_w, type_h)
        self.type_label.text_size = (inner_w, type_h)

        self.stat_row.pos = (pad * 0.6, height * 0.05)
        self.stat_row.size = (inner_w, height * 0.22)

        text_h = max(dp(40), height * 0.36)
        self.text_label.pos = (pad, height * 0.14)
        self.text_label.size = (inner_w, text_h)
        self.text_label.text_size = (inner_w, text_h)

    # -- содержимое -----------------------------------------------------
    def _refresh(self, *_args) -> None:
        card: Card | None = self.card
        if card is None:
            return
        accent = T.element_color(card.element)
        if card.is_trap:
            accent = T.TRAP
        elif card.is_buff:
            accent = T.INFO
        self._band_color.rgba = accent
        self._body_color.rgba = T.mix(T.PANEL_2, accent, 0.10)
        self._glow_color.rgba = T.alpha(accent, 0.0)
        self.cost_chip.text = str(card.cost)
        self.element_dot.element = card.element
        self.element_dot.opacity = 1.0 if card.is_character else 0.0
        self.name_label.text = card.name
        self.type_label.text = card.kind_name.upper()
        self.type_label.color = T.alpha(accent, 0.95)
        if card.is_character:
            self.atk_cell.text = f"СИЛА\n{card.attack}"
            self.hp_cell.text = f"ЗД\n{card.health}"
            self.atk_cell.opacity = 1
            self.hp_cell.opacity = 1
            self.stat_row.opacity = 1
            self.text_label.text = ""
            self.text_label.opacity = 0
        else:
            self.atk_cell.text = ""
            self.hp_cell.text = ""
            self.stat_row.opacity = 0
            self.text_label.opacity = 1
            self.text_label.text = card.text

    def _on_selected(self, *_args) -> None:
        self._border_color.rgba = T.GOLD if self.selected else T.alpha(T.LINE, 0.7)
        self._glow_color.rgba = T.alpha(T.GOLD, 0.16 if self.selected else 0.0)

    def _on_playable(self, *_args) -> None:
        self.opacity = 1.0 if self.playable else 0.48


# ---------------------------------------------------------------------------
# Персонаж на поле
# ---------------------------------------------------------------------------
class BoardCharacter(FloatLayout):
    """Компактная карта персонажа внутри зоны."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        with self.canvas.before:
            self._body_color = Color(rgba=T.PANEL_2)
            self._body = RoundedRectangle(radius=[dp(9)], pos=self.pos, size=self.size)
            self._border_color = Color(rgba=T.LINE)
            self._border = Line(width=1.1)
            self._bar_bg_color = Color(rgba=(0, 0, 0, 0.35))
            self._bar_bg = RoundedRectangle(radius=[dp(2)], pos=self.pos, size=self.size)
            self._bar_color = Color(rgba=T.SUCCESS)
            self._bar = RoundedRectangle(radius=[dp(2)], pos=self.pos, size=self.size)

        self.name_label = Label(
            text="",
            font_size=sp(12),
            bold=True,
            color=T.TEXT,
            halign="center",
            valign="middle",
            size_hint=(None, None),
        )
        self.atk_chip = Chip(
            text="",
            font_size=sp(10),
            bold=True,
            color=T.GOLD,
            bg_color=T.alpha(T.GOLD, 0.14),
            size_hint=(None, None),
        )
        self.hp_chip = Chip(
            text="",
            font_size=sp(10),
            bold=True,
            color=T.SUCCESS,
            bg_color=T.alpha(T.SUCCESS, 0.14),
            size_hint=(None, None),
        )
        self.double_chip = Chip(
            text="×2",
            font_size=sp(9),
            bold=True,
            bg_color=T.GOLD,
            color=(0.06, 0.06, 0.09, 1),
            size_hint=(None, None),
            size=(dp(26), dp(17)),
            radius=dp(5),
        )
        self.status_chip = Chip(
            text="",
            font_size=sp(8),
            bg_color=T.alpha(T.INFO, 0.22),
            color=T.INFO,
            size_hint=(None, None),
            size=(dp(42), dp(14)),
            radius=dp(4),
        )
        for child in (
            self.name_label,
            self.atk_chip,
            self.hp_chip,
            self.double_chip,
            self.status_chip,
        ):
            self.add_widget(child)

        self.bind(pos=self._sync, size=self._sync)
        self._sync()

    def render(self, data: dict) -> None:
        """data: name, attack, health, max_health, doubled, ready, shield, cursed, element."""
        accent = T.element_color(data.get("element"))
        doubled = bool(data.get("doubled"))
        self._body_color.rgba = T.mix(T.PANEL_2, accent, 0.16 if doubled else 0.07)
        self._border_color.rgba = T.GOLD if doubled else T.alpha(accent, 0.65)
        self.name_label.text = data.get("name", "")
        self.name_label.color = T.GOLD if doubled else T.TEXT
        self.atk_chip.text = f"СИЛА {data.get('attack', 0)}"
        self.hp_chip.text = f"ЗД {data.get('health', 0)}"
        self.double_chip.opacity = 1 if doubled else 0
        status = ""
        color = T.INFO
        bg = T.alpha(T.INFO, 0.22)
        if data.get("cursed"):
            status, color, bg = "ПРОКЛЯТ", T.TRAP, T.alpha(T.TRAP, 0.22)
        elif data.get("shield"):
            status, color, bg = "ЩИТ", T.INFO, T.alpha(T.INFO, 0.22)
        elif not data.get("ready", True):
            status, color, bg = "СОН", T.MUTED, T.alpha(T.MUTED, 0.18)
        self.status_chip.text = status
        self.status_chip.color = color
        self.status_chip.bg_color = bg
        self.status_chip.opacity = 1 if status else 0

        health = max(0, data.get("health", 0))
        maximum = max(1, data.get("max_health", 1))
        ratio = max(0.0, min(1.0, health / maximum))
        self._bar_color.rgba = T.mix(T.DANGER, T.SUCCESS, ratio)
        self._health_ratio = ratio
        self.opacity = 0.72 if not data.get("ready", True) else 1.0
        self._sync()

    def _sync(self, *_args) -> None:
        self._body.pos = self.pos
        self._body.size = self.size
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(9))

        pad = dp(5)
        inner_w = max(dp(10), self.width - pad * 2)
        self.name_label.pos = (pad, self.height - dp(24))
        self.name_label.size = (max(dp(30), inner_w - dp(27)), dp(18))
        self.name_label.text_size = self.name_label.size

        chip_h = dp(19)
        chip_w = max(dp(30), (inner_w - dp(4)) / 2)
        self.atk_chip.pos = (pad, dp(10))
        self.atk_chip.size = (chip_w, chip_h)
        self.hp_chip.pos = (pad + chip_w + dp(4), dp(10))
        self.hp_chip.size = (chip_w, chip_h)
        self.double_chip.pos = (self.width - dp(29), self.height - dp(20))
        self.status_chip.pos = (pad, dp(31))
        self.status_chip.size = (dp(52), dp(14))

        bar_h = dp(4)
        bar_y = dp(3)
        self._bar_bg.pos = (self.x + pad, self.y + bar_y)
        self._bar_bg.size = (inner_w, bar_h)
        ratio = getattr(self, "_health_ratio", 1.0)
        self._bar.pos = (self.x + pad, self.y + bar_y)
        self._bar.size = (max(dp(2), inner_w * ratio), bar_h)


# ---------------------------------------------------------------------------
# Зона поля
# ---------------------------------------------------------------------------
class ZoneSlot(ButtonBehavior, FloatLayout):
    """Одна из десяти зон игрока."""

    zone_def = ObjectProperty(None, allownone=True)
    highlight = StringProperty("none")  # none | play | target | select
    glow = NumericProperty(0.0)
    flash_alpha = NumericProperty(0.0)

    def __init__(self, player: int = 0, zone: int = 0, **kwargs) -> None:
        super().__init__(**kwargs)
        self.player = player
        self.zone = zone
        self._flash_rgba = T.DANGER
        self._pulse_anim = None
        self._character_view: BoardCharacter | None = None
        self._trap_widget: Widget | None = None

        with self.canvas.before:
            self._shadow_color = Color(rgba=(0, 0, 0, 0.28))
            self._shadow = RoundedRectangle(radius=[dp(12)], pos=self.pos, size=self.size)
            self._body_color = Color(rgba=T.PANEL)
            self._body = RoundedRectangle(radius=[dp(12)], pos=self.pos, size=self.size)
            self._accent_color = Color(rgba=T.alpha(T.LINE, 0.9))
            self._accent = Line(width=1.2)
            self._hl_color = Color(rgba=(0, 0, 0, 0))
            self._hl = RoundedRectangle(radius=[dp(12)], pos=self.pos, size=self.size)
            self._flash_color = Color(rgba=(0, 0, 0, 0))
            self._flash = RoundedRectangle(radius=[dp(12)], pos=self.pos, size=self.size)

        self.zone_label = Label(
            text="ЗОНА",
            font_size=sp(9),
            bold=True,
            color=T.MUTED,
            halign="left",
            valign="middle",
            size_hint=(None, None),
        )
        self.element_dot = ElementDot(size_hint=(None, None), size=(dp(17), dp(17)))
        self.empty_label = Label(
            text="+",
            font_size=sp(20),
            color=T.alpha(T.MUTED, 0.35),
            halign="center",
            valign="middle",
            size_hint=(None, None),
        )
        self.state_chip = Chip(
            text="",
            font_size=sp(7.5),
            bg_color=T.alpha(T.TRAP, 0.25),
            color=T.TRAP,
            size_hint=(None, None),
            size=(dp(46), dp(14)),
            radius=dp(4),
        )
        self.add_widget(self.zone_label)
        self.add_widget(self.element_dot)
        self.add_widget(self.empty_label)
        self.add_widget(self.state_chip)

        self._content = FloatLayout(size_hint=(None, None))
        self.add_widget(self._content)

        self.bind(
            pos=self._sync,
            size=self._sync,
            glow=self._on_glow,
            flash_alpha=self._on_flash,
            highlight=self._on_highlight,
        )
        self._sync()

    # -- данные ---------------------------------------------------------
    def set_zone(self, zone_def: ZoneDef) -> None:
        self.zone_def = zone_def
        self.zone_label.text = zone_def.name.upper()
        self.zone_label.color = T.alpha(T.element_color(zone_def.element), 0.95)
        self.element_dot.element = zone_def.element
        self._body_color.rgba = T.mix(T.PANEL, T.element_deep(zone_def.element), 0.55)
        self._accent_color.rgba = T.alpha(T.element_color(zone_def.element), 0.35)

    def render(self, character: dict | None, trap: str | None) -> None:
        """Перерисовать содержимое: данные персонажа и подпись ловушки."""
        self.empty_label.opacity = 0 if character else 1
        if character is None:
            if self._character_view is not None:
                self._content.remove_widget(self._character_view)
                self._character_view = None
        else:
            if self._character_view is None:
                self._character_view = BoardCharacter(size_hint=(None, None))
                self._content.add_widget(self._character_view)
            self._character_view.render(character)

        if trap:
            if self._trap_widget is None:
                self._trap_widget = TrapBadge(text=trap, size_hint=(None, None))
                self.add_widget(self._trap_widget)
            self._trap_widget.text = trap
            self._trap_widget.opacity = 1
        elif self._trap_widget is not None:
            self.remove_widget(self._trap_widget)
            self._trap_widget = None

        self.state_chip.opacity = 0
        self._sync()

    # -- подсветка ------------------------------------------------------
    def _on_highlight(self, *_args) -> None:
        colors = {
            "play": T.SUCCESS,
            "target": T.DANGER,
            "select": T.GOLD,
            "none": (0, 0, 0, 0),
        }
        self._flash_rgba = colors.get(self.highlight, (0, 0, 0, 0))
        active = self.highlight != "none"
        self._on_glow()
        if active:
            if self._pulse_anim is None:
                anim = (
                    Animation(glow=1.0, d=0.7, t="in_out_sine")
                    + Animation(glow=0.25, d=0.7, t="in_out_sine")
                )
                anim.repeat = True
                self._pulse_anim = anim
                anim.start(self)
        else:
            if self._pulse_anim is not None:
                self._pulse_anim.cancel(self)
                self._pulse_anim = None
            self.glow = 0.0

    def _on_glow(self, *_args) -> None:
        if self.highlight == "none":
            self._hl_color.rgba = (0.0, 0.0, 0.0, 0.0)
            return
        color = {
            "play": T.SUCCESS,
            "target": T.DANGER,
            "select": T.GOLD,
        }.get(self.highlight, T.GOLD)
        self._hl_color.rgba = T.alpha(color, 0.10 + 0.22 * max(0.0, min(1.0, self.glow)))

    def _on_flash(self, *_args) -> None:
        self._flash_color.rgba = T.alpha(self._flash_rgba, 0.55 * self.flash_alpha)

    def flash(self, color=T.DANGER, duration: float = 0.45) -> None:
        self._flash_rgba = color
        self.flash_alpha = 1.0
        anim = Animation(flash_alpha=0.0, d=duration, t="out_quad")
        anim.start(self)

    def shake(self) -> None:
        # Трясём содержимое зоны, а не саму зону: позицию ячейки задаёт GridLayout.
        content = self._content
        base_x = dp(4)
        anim = (
            Animation(x=base_x + dp(7), d=0.05)
            + Animation(x=base_x - dp(7), d=0.07)
            + Animation(x=base_x + dp(4), d=0.06)
            + Animation(x=base_x, d=0.05)
        )
        anim.start(content)

    def float_text(self, text: str, color=T.DANGER) -> None:
        label = Label(
            text=text,
            font_size=sp(19),
            bold=True,
            color=color,
            size_hint=(None, None),
            size=(max(dp(60), self.width), dp(26)),
            halign="center",
            valign="middle",
        )
        label.text_size = label.size
        label.pos = (0, self.height * 0.55)
        self.add_widget(label)
        anim = Animation(y=label.y + dp(34), opacity=0.0, d=0.85, t="out_quad")
        anim.bind(on_complete=lambda *_: self.remove_widget(label))
        anim.start(label)

    # -- геометрия ------------------------------------------------------
    def _sync(self, *_args) -> None:
        self._shadow.pos = (self.x, self.y - dp(2))
        self._shadow.size = self.size
        for rect in (self._body, self._hl, self._flash):
            rect.pos = self.pos
            rect.size = self.size
        self._accent.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(12))

        pad = dp(6)
        self.zone_label.pos = (pad, self.height - dp(18))
        self.zone_label.size = (max(dp(30), self.width - dp(80)), dp(14))
        self.zone_label.text_size = self.zone_label.size
        self.element_dot.pos = (self.width - dp(23), self.height - dp(20))
        self.empty_label.pos = (0, 0)
        self.empty_label.size = self.size
        self.empty_label.text_size = self.size
        self.state_chip.pos = (pad, dp(4))

        content_pos = (dp(4), dp(4))
        content_size = (max(dp(20), self.width - dp(8)), max(dp(20), self.height - dp(24)))
        self._content.pos = content_pos
        self._content.size = content_size
        if self._character_view is not None:
            self._character_view.pos = (0, 0)
            self._character_view.size = content_size
        if self._trap_widget is not None:
            self._trap_widget.pos = (self.width - dp(50), self.height - dp(21))
            self._trap_widget.size = (dp(22), dp(16))


class TrapBadge(Widget):
    """Рубашка ловушки: карта лицом вниз."""

    text = StringProperty("?")

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        with self.canvas.before:
            self._shadow_color = Color(rgba=(0, 0, 0, 0.4))
            self._shadow = RoundedRectangle(radius=[dp(5)], pos=self.pos, size=self.size)
            self._body_color = Color(rgba=T.mix(T.PANEL_3, T.TRAP, 0.35))
            self._body = RoundedRectangle(radius=[dp(5)], pos=self.pos, size=self.size)
            self._border_color = Color(rgba=T.alpha(T.TRAP, 0.8))
            self._border = Line(width=1)
        self._label = Label(
            text=self.text,
            font_size=sp(10),
            bold=True,
            color=T.TRAP,
            halign="center",
            valign="middle",
        )
        self.add_widget(self._label)
        fit_text(self._label)
        self.bind(pos=self._sync, size=self._sync, text=self._on_text)
        self._sync()

    def _on_text(self, *_args) -> None:
        self._label.text = self.text

    def _sync(self, *_args) -> None:
        self._shadow.pos = (self.x, self.y - dp(2))
        self._shadow.size = self.size
        self._body.pos = self.pos
        self._body.size = self.size
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(5))
        self._label.pos = (0, 0)
        self._label.size = self.size
        self._label.text_size = self.size


# ---------------------------------------------------------------------------
# Индикатор энергии
# ---------------------------------------------------------------------------
class EnergyPips(Widget):
    value = NumericProperty(0)
    maximum = NumericProperty(10)

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._pips = []
        with self.canvas:
            for _ in range(self.maximum):
                color = Color(rgba=T.alpha(T.GOLD, 0.18))
                rect = RoundedRectangle(radius=[dp(3)])
                self._pips.append((color, rect))
        self.bind(pos=self._sync, size=self._sync, value=self._sync, maximum=self._sync)
        self._sync()

    def _sync(self, *_args) -> None:
        count = max(1, int(self.maximum))
        gap = dp(3)
        pip_w = (self.width - gap * (count - 1)) / count
        pip_h = self.height
        for index, (color, rect) in enumerate(self._pips):
            rect.pos = (self.x + index * (pip_w + gap), self.y)
            rect.size = (max(dp(2), pip_w), pip_h)
            if index < self.value:
                color.rgba = T.GOLD
            else:
                color.rgba = T.alpha(T.GOLD, 0.16)


# ---------------------------------------------------------------------------
# Журнал боя
# ---------------------------------------------------------------------------
LOG_COLORS = {
    "turn": T.GOLD,
    "draw": T.MUTED,
    "play": T.INFO,
    "attack": T.DANGER,
    "damage": T.DANGER,
    "counter": (1.0, 0.62, 0.32, 1.0),
    "heal": T.SUCCESS,
    "destroy": T.DANGER,
    "buff": T.INFO,
    "trap": T.TRAP,
    "trap_set": T.TRAP,
    "info": T.MUTED,
    "game_over": T.GOLD,
}


class BattleLog(ScrollView):
    """Прокручиваемый журнал боя."""

    def __init__(self, **kwargs) -> None:
        kwargs.setdefault("do_scroll_x", False)
        kwargs.setdefault("bar_width", dp(4))
        kwargs.setdefault("scroll_type", ["bars"])
        super().__init__(**kwargs)
        self._content = BoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            spacing=dp(2),
            padding=(dp(2), dp(4)),
        )
        self._content.bind(minimum_height=self._content.setter("height"))
        self.add_widget(self._content)
        self._labels = []
        self.bind(width=self._resize_labels)

    def _resize_labels(self, *_args) -> None:
        width = max(dp(80), self.width - dp(18))
        for label in self._labels:
            label.text_size = (width, None)

    def add_line(self, text: str, kind: str = "info") -> None:
        color = LOG_COLORS.get(kind, T.MUTED)
        label = Label(
            text=text,
            font_size=sp(10.5),
            color=color,
            size_hint_y=None,
            halign="left",
            valign="top",
            text_size=(max(dp(80), self.width - dp(18)), None),
        )
        label.bind(texture_size=lambda inst, size: setattr(inst, "height", size[1] + dp(1)))
        self._content.add_widget(label)
        self._labels.append(label)
        while len(self._labels) > 90:
            old = self._labels.pop(0)
            self._content.remove_widget(old)
        Clock.schedule_once(self._scroll_to_bottom, 0.02)

    def _scroll_to_bottom(self, _dt) -> None:
        try:
            self.scroll_y = 0.0
        except Exception:
            pass

    def clear(self) -> None:
        for label in self._labels:
            self._content.remove_widget(label)
        self._labels.clear()


# ---------------------------------------------------------------------------
# Декоративные карты на фоне меню
# ---------------------------------------------------------------------------
class FloatingCard(Widget):
    """Полупрозрачная карта-силуэт для фона меню."""

    def __init__(self, accent=T.INFO, **kwargs) -> None:
        super().__init__(**kwargs)
        with self.canvas:
            self._body_color = Color(rgba=T.alpha(T.PANEL_2, 0.55))
            self._body = RoundedRectangle(radius=[dp(12)], pos=self.pos, size=self.size)
            self._band_color = Color(rgba=T.alpha(accent, 0.55))
            self._band = RoundedRectangle(radius=[dp(8)], pos=self.pos, size=self.size)
            self._border_color = Color(rgba=T.alpha(accent, 0.3))
            self._border = Line(width=1)
        self.bind(pos=self._sync, size=self._sync)
        self._sync()

    def _sync(self, *_args) -> None:
        self._body.pos = self.pos
        self._body.size = self.size
        self._band.pos = (self.x + dp(8), self.y + self.height - dp(22))
        self._band.size = (self.width - dp(16), dp(14))
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(12))


# ---------------------------------------------------------------------------
# Панель
# ---------------------------------------------------------------------------
class Panel(FloatLayout):
    """Полупрозрачная панель с закруглением и тонкой рамкой."""

    fill = ListProperty(list(T.PANEL))
    border = ListProperty(list(T.alpha(T.LINE, 0.55)))
    radius = NumericProperty(dp(14))

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        with self.canvas.before:
            self._fill_color = Color(rgba=self.fill)
            self._body = RoundedRectangle(radius=[self.radius], pos=self.pos, size=self.size)
            self._border_color = Color(rgba=self.border)
            self._line = Line(width=1)
        self.bind(
            pos=self._sync,
            size=self._sync,
            fill=self._sync_colors,
            border=self._sync_colors,
            radius=self._sync,
        )
        self._sync()

    def _sync(self, *_args) -> None:
        self._body.pos = self.pos
        self._body.size = self.size
        self._body.radius = [self.radius]
        self._line.rounded_rectangle = (
            self.x,
            self.y,
            self.width,
            self.height,
            self.radius,
        )

    def _sync_colors(self, *_args) -> None:
        self._fill_color.rgba = self.fill
        self._border_color.rgba = self.border


# ---------------------------------------------------------------------------
# Рука игрока
# ---------------------------------------------------------------------------
class HandBar(ScrollView):
    """Горизонтальная прокручиваемая рука карт."""

    card_width = NumericProperty(dp(108))
    card_height = NumericProperty(dp(148))
    gap = NumericProperty(dp(8))

    def __init__(self, on_card_click=None, **kwargs) -> None:
        kwargs.setdefault("do_scroll_x", True)
        kwargs.setdefault("do_scroll_y", False)
        kwargs.setdefault("bar_width", dp(4))
        kwargs.setdefault("scroll_type", ["bars"])
        super().__init__(**kwargs)
        self.on_card_click = on_card_click
        self._content = FloatLayout(size_hint=(None, 1))
        self.add_widget(self._content)
        self._cards: list[HandCard] = []
        self._signature = None

    # ------------------------------------------------------------------
    def set_hand(self, cards, selected_id: str | None, playable_ids) -> None:
        signature = (
            tuple(card.id for card in cards),
            selected_id,
            tuple(sorted(playable_ids)),
        )
        if signature == self._signature:
            return
        self._signature = signature

        while len(self._cards) < len(cards):
            widget = HandCard(
                size_hint=(None, None),
                size=(self.card_width, self.card_height),
            )
            widget.bind(on_release=self._handle_release)
            self._cards.append(widget)
            self._content.add_widget(widget)

        for index, card in enumerate(cards):
            widget = self._cards[index]
            widget.card = card
            widget.size = (self.card_width, self.card_height)
            widget.disabled = False
            widget.selected = card.id == selected_id
            widget.playable = card.id in playable_ids
            widget.opacity = 1.0 if widget.playable else 0.48
            rest_y = dp(10)
            widget._rest_y = rest_y
            widget.pos = (
                dp(6) + index * (self.card_width + self.gap),
                rest_y + (dp(9) if widget.selected else 0),
            )

        for widget in self._cards[len(cards):]:
            widget.opacity = 0.0
            widget.disabled = True

        self._content.width = max(
            self.width, dp(12) + len(cards) * (self.card_width + self.gap)
        )
        if selected_id is not None:
            for index, card in enumerate(cards):
                if card.id == selected_id:
                    Clock.schedule_once(
                        lambda _dt, i=index: self._scroll_to_index(i), 0.05
                    )
                    break

    def _scroll_to_index(self, index: int) -> None:
        available = self._content.width - self.width
        if available <= 0:
            return
        card_center = (
            dp(6) + index * (self.card_width + self.gap) + self.card_width / 2.0
        )
        target = (card_center - self.width / 2.0) / available
        self.scroll_x = max(0.0, min(1.0, target))

    def _handle_release(self, widget: HandCard) -> None:
        if widget.card is not None and self.on_card_click is not None:
            self.on_card_click(widget.card)

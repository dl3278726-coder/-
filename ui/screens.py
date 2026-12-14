"""Экраны игры: меню, правила, партия и итоги."""
from __future__ import annotations

import random

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.ai import SimpleAI
from game.cards import CARDS_BY_ID, DECK_CHARACTERS, TARGET_NONE, ZONES
from game.engine import Event, Game

from . import theme as T
from .widgets import (
    ActionButton,
    BattleLog,
    Chip,
    EnergyPips,
    FloatingCard,
    GlowBackground,
    HandBar,
    HandCard,
    Panel,
    SmallButton,
    ZoneSlot,
)

# ---------------------------------------------------------------------------
# Текст правил (markup Kivy)
# ---------------------------------------------------------------------------
RULES_MARKUP = """
[b][color=#f5c95c]ЦЕЛЬ ПАРТИИ[/color][/b]
Уничтожьте всех персонажей противника: на поле, в руке и в колоде не должно остаться ни одного из шести.

[b][color=#f5c95c]ПОЛЕ[/color][/b]
У каждого игрока десять зон, у каждой — своя стихия.
Вулкан и Кузня — Огонь. Ледник и Тундра — Лёд. Чаща и Болото — Лес.
Пустошь — Земля. Утёс ветров — Ветер. Бездна и Затмение — Тьма.

[b][color=#f5c95c]СИЛА ЗОНЫ[/color][/b]
Персонаж в зоне своей стихии бьёт вдвое сильнее: Игнис в Вулкане бьёт на 1000 вместо 500.
Минимальные сила и здоровье — 250, все характеристики кратны 250.

[b][color=#f5c95c]ХОД[/color][/b]
1. В начале хода вы получаете 2 энергии и берёте карту (в самом первом ходу карту не берёте).
2. Разыгрывайте карты: персонажа — в пустую зону, усиление — на своего персонажа, ловушку — в свою зону рубашкой вверх.
3. Каждый персонаж атакует один раз за ход и только со следующего хода после выставления.
4. Атака: цель теряет силу атакующего, затем отвечает половиной своей силы (минимум 250).
5. Ловушки срабатывают, когда враг атакует персонажа в этой зоне. Свои ловушки помечены буквой: К — капкан, З — зеркало, Р — руна, П — печать.
6. Завершите ход кнопкой справа или пробелом.

[b][color=#f5c95c]КОЛОДА[/color][/b]
6 персонажей + 10 карт способностей (6 усилений и 4 ловушки) = 16 карт.
Карты не возвращаются в колоду. Второй игрок получает 1 энергию компенсации.

[b][color=#f5c95c]УПРАВЛЕНИЕ[/color][/b]
Клик по карте — выбрать, клик по зоне — разыграть.
Клик по своему персонажу — выбрать атакующего, клик по врагу — атаковать.
Пробел — завершить ход. Esc — снять выбор или закрыть окно.

[b][color=#f5c95c]СОВЕТЫ[/color][/b]
[color=#8fe3a6]•[/color] Ставьте персонажей в родные зоны: удвоение силы важнее лишнего здоровья.
[color=#8fe3a6]•[/color] Ловушка в зоне с сильным персонажем заставляет врага искать другой путь.
[color=#8fe3a6]•[/color] «Печать слабости» навсегда уменьшает силу врага вдвое.
[color=#8fe3a6]•[/color] «Двойной удар» и «Благословение силы» отлично работают в паре.
"""


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------
def _fit(label: Label) -> Label:
    label.text_size = (label.width, label.height)
    label.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
    return label


def _spacer(height: float) -> Widget:
    return Widget(size_hint_y=None, height=height)


# ---------------------------------------------------------------------------
# Оверлеи
# ---------------------------------------------------------------------------
class Overlay(FloatLayout):
    """Затемнение поверх экрана с панелью по центру."""

    def __init__(
        self,
        on_close=None,
        dismissable: bool = True,
        panel_max=(dp(860), dp(720)),
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.on_close = on_close
        self.dismissable = dismissable
        self._panel_max = panel_max
        with self.canvas.before:
            self._scrim_color = Color(rgba=(0.006, 0.010, 0.024, 0.88))
            self._scrim = Rectangle(pos=self.pos, size=self.size)
        self._panel: Panel | None = None
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_args) -> None:
        self._scrim.pos = self.pos
        self._scrim.size = self.size
        if self._panel is not None:
            width = min(self._panel_max[0], max(dp(320), self.width - dp(48)))
            height = min(self._panel_max[1], max(dp(280), self.height - dp(48)))
            self._panel.size = (width, height)
            self._panel.pos = (
                (self.width - width) / 2.0,
                (self.height - height) / 2.0,
            )

    def dismiss(self) -> None:
        if self.on_close is not None:
            self.on_close(self)

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        if super().on_touch_down(touch):
            return True
        if self.dismissable and (
            self._panel is None or not self._panel.collide_point(*touch.pos)
        ):
            self.dismiss()
        return True


class RulesOverlay(Overlay):
    """Окно с правилами."""

    def __init__(self, on_close=None, **kwargs) -> None:
        super().__init__(on_close=on_close, dismissable=True, **kwargs)
        panel = Panel(size_hint=(None, None), size=(dp(860), dp(720)))
        self._panel = panel
        self.add_widget(panel)
        self._sync()

        box = BoxLayout(
            orientation="vertical",
            padding=(dp(18), dp(14)),
            spacing=dp(8),
            size_hint=(1, 1),
        )
        panel.add_widget(box)

        header = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(10))
        title = Label(
            text="ПРАВИЛА АРЕНЫ",
            font_size=sp(19),
            bold=True,
            color=T.GOLD,
            halign="left",
            valign="middle",
        )
        _fit(title)
        close = SmallButton(text="ЗАКРЫТЬ", size_hint=(None, None), size=(dp(110), dp(32)))
        close.bind(on_release=lambda *_: self.dismiss())
        header.add_widget(title)
        header.add_widget(close)
        box.add_widget(header)

        scroll = ScrollView(do_scroll_x=False, bar_width=dp(4), scroll_type=["bars"])
        content = BoxLayout(
            orientation="vertical",
            size_hint=(1, None),
            padding=(dp(4), dp(6), dp(12), dp(6)),
        )
        content.bind(minimum_height=content.setter("height"))
        text = Label(
            text=RULES_MARKUP,
            markup=True,
            font_size=sp(12),
            color=T.TEXT,
            halign="left",
            valign="top",
            size_hint_y=None,
        )
        text.bind(width=lambda w, *_: setattr(w, "text_size", (w.width, None)))
        text.bind(texture_size=lambda w, size: setattr(w, "height", size[1]))
        content.add_widget(text)
        scroll.add_widget(content)
        box.add_widget(scroll)

        hint = Label(
            text="Клик мимо окна или Esc — закрыть",
            font_size=sp(9.5),
            color=T.DIM,
            size_hint_y=None,
            height=dp(16),
        )
        box.add_widget(hint)

        Clock.schedule_once(lambda _dt: setattr(scroll, "scroll_y", 1.0), 0.05)


class ResultOverlay(Overlay):
    """Итог партии."""

    def __init__(self, title: str, subtitle: str, accent, on_again=None, on_menu=None, **kwargs) -> None:
        super().__init__(
            on_close=None,
            dismissable=False,
            panel_max=(dp(640), dp(440)),
            **kwargs,
        )
        panel = Panel(size_hint=(None, None), size=(dp(620), dp(420)))
        self._panel = panel
        self.add_widget(panel)
        self._sync()

        box = BoxLayout(
            orientation="vertical",
            padding=(dp(26), dp(24)),
            spacing=dp(10),
            size_hint=(1, 1),
        )
        panel.add_widget(box)

        self._title = Label(
            text=title,
            font_size=sp(46),
            bold=True,
            color=accent,
            size_hint_y=None,
            height=dp(62),
        )
        box.add_widget(self._title)

        line = Label(
            text="ПАРТИЯ ЗАВЕРШЕНА",
            font_size=sp(11),
            color=T.MUTED,
            size_hint_y=None,
            height=dp(18),
        )
        box.add_widget(line)

        sub = Label(
            text=subtitle,
            font_size=sp(12),
            color=T.TEXT,
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(70),
        )
        sub.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        box.add_widget(sub)

        box.add_widget(_spacer(dp(8)))

        again = ActionButton(
            text="РЕВАНШ", accent=list(T.GOLD), size_hint=(None, None), size=(dp(280), dp(52))
        )
        again.bind(on_release=lambda *_: on_again() if on_again else None)
        menu = ActionButton(
            text="В МЕНЮ", accent=list(T.PANEL_3), size_hint=(None, None), size=(dp(280), dp(44))
        )
        menu.bind(on_release=lambda *_: on_menu() if on_menu else None)
        for button in (again, menu):
            wrapper = BoxLayout(size_hint_y=None, height=button.height)
            wrapper.add_widget(_spacer(1))
            wrapper.add_widget(button)
            wrapper.add_widget(_spacer(1))
            box.add_widget(wrapper)


# ---------------------------------------------------------------------------
# Главное меню
# ---------------------------------------------------------------------------
class MenuScreen(Screen):
    def __init__(self, app, **kwargs) -> None:
        super().__init__(name="menu", **kwargs)
        self.app = app
        self._showcase: list[HandCard] = []

        self.add_widget(GlowBackground())

        left = BoxLayout(
            orientation="vertical",
            size_hint=(0.60, 1),
            pos_hint={"x": 0, "y": 0},
            padding=(dp(48), dp(38)),
            spacing=dp(4),
        )
        self.add_widget(left)

        brand = Chip(
            text="КАРТОЧНАЯ СТРАТЕГИЯ  ·  KIVY + OPENGL",
            font_size=sp(9.5),
            size_hint=(None, None),
            size=(dp(300), dp(24)),
            bg_color=T.alpha(T.PANEL_3, 0.85),
            color=T.MUTED,
            radius=dp(12),
        )
        left.add_widget(brand)
        left.add_widget(_spacer(dp(14)))

        title = Label(
            text="АРЕНА",
            font_size=sp(76),
            bold=True,
            color=T.TEXT,
            halign="left",
            valign="middle",
            size_hint_y=None,
            height=dp(96),
        )
        _fit(title)
        left.add_widget(title)

        subtitle = Label(
            text="ДЕСЯТИ ЗОН",
            font_size=sp(32),
            bold=True,
            color=T.GOLD,
            halign="left",
            valign="middle",
            size_hint_y=None,
            height=dp(46),
        )
        _fit(subtitle)
        left.add_widget(subtitle)
        left.add_widget(_spacer(dp(10)))

        description = Label(
            text=(
                "Выставляйте персонажей в зоны своей стихии,\n"
                "усиливайте их способностями и прячьте ловушки.\n"
                "Победа — когда у противника не останется ни одного персонажа."
            ),
            font_size=sp(13),
            color=T.MUTED,
            halign="left",
            valign="top",
            size_hint_y=None,
            height=dp(66),
        )
        _fit(description)
        left.add_widget(description)
        left.add_widget(_spacer(dp(22)))

        play = ActionButton(
            text="В БОЙ",
            accent=list(T.GOLD),
            size_hint=(None, None),
            size=(dp(300), dp(58)),
        )
        play.bind(on_release=lambda *_: self.app.start_game())
        left.add_widget(play)
        left.add_widget(_spacer(dp(8)))

        rules = ActionButton(
            text="ПРАВИЛА",
            accent=list(T.PANEL_3),
            size_hint=(None, None),
            size=(dp(300), dp(46)),
        )
        rules.bind(on_release=lambda *_: self.show_rules())
        left.add_widget(rules)
        left.add_widget(_spacer(dp(6)))

        quit_button = ActionButton(
            text="ВЫХОД",
            accent=list(T.PANEL_2),
            size_hint=(None, None),
            size=(dp(300), dp(42)),
        )
        quit_button.bind(on_release=lambda *_: self.app.stop())
        left.add_widget(quit_button)

        left.add_widget(_spacer(dp(16)))
        footer = Label(
            text="6 персонажей  ·  10 карт способностей  ·  10 зон  ·  минимум 250",
            font_size=sp(10),
            color=T.DIM,
            halign="left",
            valign="middle",
            size_hint_y=None,
            height=dp(18),
        )
        _fit(footer)
        left.add_widget(footer)

        # --- витрина карт справа ------------------------------------------
        showcase = FloatLayout(size_hint=(0.40, 1), pos_hint={"right": 1, "y": 0})
        self.add_widget(showcase)

        self._showcase_layout = []
        specs = [
            (CARDS_BY_ID["noctis"], 0.76, 0.36, 138.0, 190.0, 0.88),
            (CARDS_BY_ID["ignis"], 0.50, 0.58, 176.0, 242.0, 1.0),
            (CARDS_BY_ID["frosta"], 0.24, 0.34, 138.0, 190.0, 0.88),
        ]
        for card, cx, cy, width, height, opacity in specs:
            widget = HandCard(
                card=card,
                size_hint=(None, None),
                size=(dp(width), dp(height)),
                opacity=opacity,
                disabled=True,
            )
            showcase.add_widget(widget)
            self._showcase.append(widget)
            self._showcase_layout.append((widget, cx, cy))

        caption = Chip(
            text="В КОЛОДЕ 16 КАРТ",
            font_size=sp(9.5),
            size_hint=(None, None),
            size=(dp(220), dp(24)),
            bg_color=T.alpha(T.PANEL_2, 0.8),
            color=T.GOLD,
            radius=dp(12),
        )
        showcase.add_widget(caption)
        self._showcase_layout.append((caption, 0.5, 0.10))

        for index, (x, y, size) in enumerate(
            ((0.10, 0.72, 110.0), (0.86, 0.78, 96.0), (0.14, 0.16, 84.0))
        ):
            deco = FloatingCard(
                accent=(T.INFO, T.GOLD, T.TRAP)[index % 3],
                size_hint=(None, None),
                size=(dp(size * 0.66), dp(size)),
                opacity=0.5,
            )
            showcase.add_widget(deco)
            self._showcase_layout.append((deco, x, y))
            self._float_decor(deco, index)

        self._showcase_widget = showcase
        showcase.bind(pos=self._place_showcase, size=self._place_showcase)
        self._place_showcase()

        self._overlay = FloatLayout(size_hint=(1, 1))
        self.add_widget(self._overlay)
        Clock.schedule_once(self._start_animation, 0.4)

    # ------------------------------------------------------------------
    def _place_showcase(self, *_args) -> None:
        showcase = self._showcase_widget
        for widget, cx, cy in self._showcase_layout:
            widget.center = (
                showcase.x + showcase.width * cx,
                showcase.y + showcase.height * cy,
            )

    def _float_decor(self, widget, index: int) -> None:
        def start(_dt) -> None:
            base = widget.y
            amplitude = dp(10 + index * 4)
            duration = 3.6 + index * 0.7
            anim = Animation(
                y=base + amplitude, d=duration, t="in_out_sine"
            ) + Animation(y=base, d=duration, t="in_out_sine")
            anim.repeat = True
            anim.start(widget)

        Clock.schedule_once(start, 0.8 + index * 0.2)

    def _start_animation(self, _dt) -> None:
        for index, widget in enumerate(self._showcase):
            base = widget.y
            amplitude = dp(5 + index * 2)
            anim = Animation(
                y=base + amplitude, d=2.6 + index * 0.4, t="in_out_sine"
            ) + Animation(y=base, d=2.6 + index * 0.4, t="in_out_sine")
            anim.repeat = True
            anim.start(widget)

    # ------------------------------------------------------------------
    def show_rules(self) -> None:
        if self._overlay.children:
            return
        self._overlay.add_widget(RulesOverlay(on_close=self._close_overlay))

    def _close_overlay(self, overlay) -> None:
        if overlay in self._overlay.children:
            self._overlay.remove_widget(overlay)


# ---------------------------------------------------------------------------
# Игровой экран
# ---------------------------------------------------------------------------
class GameScreen(Screen):
    def __init__(self, app, **kwargs) -> None:
        super().__init__(name="game", **kwargs)
        self.app = app
        self.game: Game | None = None
        self.ai: SimpleAI | None = None
        self.busy = False
        self.selected_card = None
        self.selected_attacker_uid: int | None = None
        self._ai_event = None
        self._result_event = None
        self._result_shown = False
        self._hint_text = ""
        self._hint_color = T.TEXT
        self._zones: dict[int, list[ZoneSlot]] = {0: [], 1: []}

        self.add_widget(GlowBackground())
        self._build_layout()
        self._overlay = FloatLayout(size_hint=(1, 1))
        self.add_widget(self._overlay)

    # ------------------------------------------------------------------
    # Построение интерфейса
    # ------------------------------------------------------------------
    def _build_layout(self) -> None:
        root = BoxLayout(
            orientation="horizontal",
            padding=(dp(14), dp(12)),
            spacing=dp(12),
            size_hint=(1, 1),
        )
        self.add_widget(root)

        left = BoxLayout(orientation="vertical", spacing=dp(6), size_hint=(1, 1))
        root.add_widget(left)

        right = BoxLayout(
            orientation="vertical", spacing=dp(8), size_hint=(None, 1), width=dp(302)
        )
        root.add_widget(right)

        # --- поле -------------------------------------------------------
        self._enemy_header = self._make_header()
        left.add_widget(self._enemy_header)

        self._enemy_grid = GridLayout(cols=5, spacing=dp(6), size_hint=(1, 1))
        left.add_widget(self._enemy_grid)

        self._divider = Label(
            text="—  РАУНД 1  —",
            font_size=sp(10),
            bold=True,
            color=T.MUTED,
            size_hint_y=None,
            height=dp(26),
        )
        left.add_widget(self._divider)

        self._player_grid = GridLayout(cols=5, spacing=dp(6), size_hint=(1, 1))
        left.add_widget(self._player_grid)

        self._player_header = self._make_header()
        left.add_widget(self._player_header)

        self._hand = HandBar(
            on_card_click=self._on_card_click,
            size_hint_y=None,
            height=dp(170),
        )
        left.add_widget(self._hand)

        for player, grid in ((1, self._enemy_grid), (0, self._player_grid)):
            for zone_index, zone_def in enumerate(ZONES):
                slot = ZoneSlot(player=player, zone=zone_index, size_hint=(1, 1))
                slot.set_zone(zone_def)
                slot.bind(on_release=self._on_zone_release)
                grid.add_widget(slot)
                self._zones[player].append(slot)

        self._build_side_panel(right)

    def _make_header(self) -> Label:
        label = Label(
            markup=True,
            text="",
            font_size=sp(10.5),
            color=T.MUTED,
            halign="left",
            valign="middle",
            size_hint_y=None,
            height=dp(22),
        )
        label.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        return label

    def _build_side_panel(self, parent: BoxLayout) -> None:
        # ход
        turn_panel = Panel(size_hint_y=None, height=dp(86))
        turn_box = BoxLayout(
            orientation="vertical", padding=(dp(10), dp(6)), spacing=dp(0), size_hint=(1, 1)
        )
        self._turn_title = Label(
            text="ВАШ ХОД", font_size=sp(19), bold=True, color=T.GOLD, halign="center"
        )
        self._round_label = Label(
            text="РАУНД 1", font_size=sp(10), color=T.MUTED, halign="center"
        )
        turn_box.add_widget(self._turn_title)
        turn_box.add_widget(self._round_label)
        turn_panel.add_widget(turn_box)
        parent.add_widget(turn_panel)

        # энергия
        energy_panel = Panel(size_hint_y=None, height=dp(62))
        energy_box = BoxLayout(
            orientation="vertical", padding=(dp(10), dp(6)), spacing=dp(3), size_hint=(1, 1)
        )
        energy_row = BoxLayout(size_hint_y=None, height=dp(15))
        energy_caption = Label(
            text="ЭНЕРГИЯ", font_size=sp(9.5), color=T.MUTED, halign="left", valign="middle"
        )
        energy_caption.bind(
            size=lambda w, *_: setattr(w, "text_size", (w.width, w.height))
        )
        self._energy_label = Label(
            text="2 / 10",
            font_size=sp(10.5),
            bold=True,
            color=T.GOLD,
            halign="right",
            valign="middle",
        )
        self._energy_label.bind(
            size=lambda w, *_: setattr(w, "text_size", (w.width, w.height))
        )
        energy_row.add_widget(energy_caption)
        energy_row.add_widget(self._energy_label)
        energy_box.add_widget(energy_row)
        self._pips = EnergyPips(value=2, maximum=10, size_hint_y=None, height=dp(8))
        energy_box.add_widget(self._pips)
        energy_panel.add_widget(energy_box)
        parent.add_widget(energy_panel)

        # подсказка
        hint_panel = Panel(
            size_hint_y=None,
            height=dp(92),
            fill=T.alpha(T.PANEL_2, 0.75),
        )
        hint_box = BoxLayout(
            padding=(dp(10), dp(7)), size_hint=(1, 1)
        )
        self._hint_label = Label(
            text="",
            font_size=sp(10.5),
            color=T.TEXT,
            halign="left",
            valign="middle",
        )
        _fit(self._hint_label)
        hint_box.add_widget(self._hint_label)
        hint_panel.add_widget(hint_box)
        parent.add_widget(hint_panel)

        # завершение хода
        self._end_button = ActionButton(
            text="ЗАВЕРШИТЬ ХОД",
            accent=list(T.GOLD),
            size_hint_y=None,
            height=dp(50),
        )
        self._end_button.bind(on_release=lambda *_: self.end_turn())
        parent.add_widget(self._end_button)

        # правила и меню
        buttons_row = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(8))
        rules_button = SmallButton(text="ПРАВИЛА")
        menu_button = SmallButton(text="В МЕНЮ")
        rules_button.bind(on_release=lambda *_: self._show_rules())
        menu_button.bind(on_release=lambda *_: self.app.show_menu())
        buttons_row.add_widget(rules_button)
        buttons_row.add_widget(menu_button)
        parent.add_widget(buttons_row)

        log_caption = Label(
            text="ЖУРНАЛ БОЯ",
            font_size=sp(9.5),
            bold=True,
            color=T.MUTED,
            size_hint_y=None,
            height=dp(16),
            halign="left",
        )
        log_caption.bind(size=lambda w, *_: setattr(w, "text_size", (w.width, w.height)))
        parent.add_widget(log_caption)

        log_panel = Panel(size_hint=(1, 1))
        log_box = BoxLayout(padding=(dp(7), dp(6)), size_hint=(1, 1))
        self._log = BattleLog()
        log_box.add_widget(self._log)
        log_panel.add_widget(log_box)
        parent.add_widget(log_panel)

    # ------------------------------------------------------------------
    # Новая партия
    # ------------------------------------------------------------------
    def new_game(self, seed: int | None = None) -> None:
        if self._ai_event is not None:
            self._ai_event.cancel()
            self._ai_event = None
        if self._result_event is not None:
            self._result_event.cancel()
            self._result_event = None
        self._clear_overlays()
        self._result_shown = False
        self.busy = False
        self.selected_card = None
        self.selected_attacker_uid = None

        if seed is None:
            seed = random.randint(0, 10 ** 6)
        self.game = Game(seed=seed, names=("Вы", "Тёмный жрец"))
        self.ai = SimpleAI(self.game, 1)

        self._log.clear()
        for event in self.game.history:
            self._log.add_line(event.text, event.kind)
        self._set_hint("Выберите карту в руке, затем зону на своём поле.", T.TEXT)
        self.refresh()

    # ------------------------------------------------------------------
    # Обновление интерфейса
    # ------------------------------------------------------------------
    def refresh(self) -> None:
        g = self.game
        if g is None:
            return
        me = g.players[0]
        enemy = g.players[1]

        self._enemy_header.text = (
            f"[b][color=#ff657f]{enemy.name.upper()}[/color][/b]"
            f"   ·   рука {len(enemy.hand)}   ·   колода {len(enemy.deck)}"
            f"   ·   персонажи {g.characters_left(1)}/{DECK_CHARACTERS}"
        )
        self._player_header.text = (
            f"[b][color=#f5c95c]ВЫ[/color][/b]"
            f"   ·   рука {len(me.hand)}   ·   колода {len(me.deck)}"
            f"   ·   персонажи {g.characters_left(0)}/{DECK_CHARACTERS}"
        )
        self._divider.text = f"—  РАУНД {g.round}  —"

        if g.over:
            self._turn_title.text = "ПАРТИЯ ЗАВЕРШЕНА"
            self._turn_title.color = T.MUTED
        elif g.active == 0:
            self._turn_title.text = "ВАШ ХОД"
            self._turn_title.color = T.GOLD
        else:
            self._turn_title.text = "ХОД ПРОТИВНИКА"
            self._turn_title.color = T.INFO
        self._round_label.text = f"РАУНД {g.round}  ·  ЭНЕРГИЯ {me.energy}/{me.max_energy}"

        self._pips.value = me.energy
        self._energy_label.text = f"{me.energy} / {me.max_energy}"

        for player in (0, 1):
            for zone_index, slot in enumerate(self._zones[player]):
                state = g.players[player].zones[zone_index]
                character = None
                if state.character is not None:
                    char = state.character
                    character = {
                        "name": char.name,
                        "element": char.element,
                        "attack": g.effective_attack(char),
                        "health": char.health,
                        "max_health": char.max_health,
                        "doubled": g.zone_bonus(char),
                        "ready": char.summoned_turn < g.turn_counter,
                        "shield": char.shield,
                        "cursed": char.cursed,
                    }
                slot.render(character, self._trap_badge(player, state.trap))
                slot.highlight = self._highlight_for(player, zone_index)

        self._hand.set_hand(
            me.hand,
            self.selected_card.id if self.selected_card is not None else None,
            self._playable_ids(),
        )
        self._hint_label.text = self._hint_text
        self._hint_label.color = self._hint_color

        self._end_button.enabled = (
            g.active == 0 and not g.over and not self.busy
        )
        self._end_button.text = (
            "ЗАВЕРШИТЬ ХОД" if g.active == 0 else "ХОД ПРОТИВНИКА…"
        )
        self._end_button.accent = list(T.GOLD if g.active == 0 else T.PANEL_2)

    TRAP_CODES = {
        "bear_trap": "К",
        "mirror_barrier": "З",
        "blast_rune": "Р",
        "weakness_seal": "П",
    }

    def _trap_badge(self, player: int, trap) -> str | None:
        if trap is None:
            return None
        if player == 0:
            return self.TRAP_CODES.get(trap.id, "Л")
        return "?"

    def _playable_ids(self) -> set[str]:
        g = self.game
        if g is None or g.over or g.active != 0 or self.busy:
            return set()
        me = g.players[0]
        return {card.id for card in me.hand if card.cost <= me.energy}

    def _highlight_for(self, player: int, zone_index: int) -> str:
        g = self.game
        if g is None or g.over or self.busy or g.active != 0:
            return "none"
        if self.selected_card is not None:
            if player != 0:
                return "none"
            ok, _reason = g.can_play(0, self.selected_card, zone_index)
            return "play" if ok else "none"
        if self.selected_attacker_uid is not None:
            if player == 1:
                target = g.players[1].zones[zone_index].character
                if target is None:
                    return "none"
                ok, _reason = g.can_attack(0, self.selected_attacker_uid, target.uid)
                return "target" if ok else "none"
            char = g.players[0].zones[zone_index].character
            if char is not None and char.uid == self.selected_attacker_uid:
                return "select"
        return "none"

    def _set_hint(self, text: str, color=T.TEXT) -> None:
        self._hint_text = text
        self._hint_color = color
        if hasattr(self, "_hint_label"):
            self._hint_label.text = text
            self._hint_label.color = color

    # ------------------------------------------------------------------
    # Обработка кликов
    # ------------------------------------------------------------------
    def _on_card_click(self, card) -> None:
        g = self.game
        if g is None or self.busy or g.over:
            return
        if g.active != 0:
            self._set_hint("Сейчас ход противника — дождитесь его окончания.", T.MUTED)
            return
        global_buff = card.is_buff and card.target == TARGET_NONE
        if self.selected_card is card:
            if global_buff:
                self._play_card(card, None)
                return
            self.selected_card = None
            self._set_hint("Карта снята. Выберите другую карту или завершите ход.")
            self.refresh()
            return

        self.selected_card = card
        self.selected_attacker_uid = None
        if global_buff:
            self._set_hint(
                f"«{card.name}»: {card.text} Нажмите на карту ещё раз, чтобы разыграть.",
                T.INFO,
            )
        elif card.is_character:
            self._set_hint(
                f"«{card.name}» ({card.attack}/{card.health}). Выберите пустую зону; "
                f"в родной стихии сила удвоится.",
                T.INFO,
            )
        elif card.is_trap:
            self._set_hint(
                f"Ловушка «{card.name}». Поставьте её в свою зону — "
                f"она сработает, когда враг атакует там персонажа.",
                T.TRAP,
            )
        else:
            self._set_hint(
                f"«{card.name}»: {card.text} Выберите своего персонажа.",
                T.INFO,
            )
        self.refresh()

    def _on_zone_release(self, slot: ZoneSlot) -> None:
        g = self.game
        if g is None or self.busy or g.over:
            return
        if g.active != 0:
            return
        player, zone = slot.player, slot.zone

        if self.selected_card is not None:
            if player != 0:
                self._set_hint("Карты разыгрываются только на своём поле.", T.DANGER)
                return
            self._play_card(self.selected_card, zone)
            return

        if player == 0:
            char = g.players[0].zones[zone].character
            if char is None:
                self.selected_attacker_uid = None
                trap = g.players[0].zones[zone].trap
                if trap is not None:
                    self._set_hint(
                        f"Зона «{ZONES[zone].name}»: пусто, но здесь ваша ловушка "
                        f"«{trap.name}».",
                        T.TRAP,
                    )
                else:
                    self._set_hint("Зона пуста. Выберите карту персонажа в руке.", T.MUTED)
                self.refresh()
                return
            if self.selected_attacker_uid == char.uid:
                self.selected_attacker_uid = None
                self._set_hint("Атакующий снят с выбора.")
                self.refresh()
                return
            self._select_attacker(char)
            trap = g.players[0].zones[zone].trap
            if trap is not None:
                self._set_hint(
                    self._hint_text + f" Здесь ваша ловушка «{trap.name}».",
                    T.GOLD,
                )
            return

        if self.selected_attacker_uid is None:
            self._set_hint(
                "Сначала выберите своего персонажа, затем кликните по врагу.", T.MUTED
            )
            return
        self._try_attack(zone)

    def _play_card(self, card, zone) -> None:
        g = self.game
        if g is None:
            return
        ok, reason = g.can_play(0, card, zone)
        if not ok:
            self._set_hint(reason, T.DANGER)
            return
        try:
            events = g.play_card(0, card, zone)
        except Exception as error:  # защита от неожиданных состояний
            self._set_hint(str(error), T.DANGER)
            return
        self.selected_card = None
        self._after_action(events)

    def _select_attacker(self, char) -> None:
        g = self.game
        if char.summoned_turn >= g.turn_counter:
            self._set_hint(
                f"{char.name} только что выставлен: атаковать он сможет со следующего хода.",
                T.MUTED,
            )
            return
        if char.attacks_left <= 0:
            self._set_hint(f"{char.name} уже атаковал в этот ход.", T.MUTED)
            return
        self.selected_attacker_uid = char.uid
        self.selected_card = None
        enemies = g.board_characters(1)
        if not enemies:
            self._set_hint(
                f"{char.name} готов атаковать, но на поле противника нет персонажей.",
                T.MUTED,
            )
        else:
            self._set_hint(
                f"{char.name} (сила {g.effective_attack(char)}) выбран. "
                f"Кликните по персонажу противника.",
                T.GOLD,
            )
        self.refresh()

    def _try_attack(self, zone: int) -> None:
        g = self.game
        target = g.players[1].zones[zone].character
        if target is None:
            self._set_hint(
                "В этой зоне нет персонажа. Ловушки срабатывают только при атаке на персонажа.",
                T.MUTED,
            )
            return
        ok, reason = g.can_attack(0, self.selected_attacker_uid, target.uid)
        if not ok:
            self._set_hint(reason, T.DANGER)
            return
        try:
            events = g.attack(0, self.selected_attacker_uid, target.uid)
        except Exception as error:
            self._set_hint(str(error), T.DANGER)
            return
        self.selected_attacker_uid = None
        self._after_action(events)

    # ------------------------------------------------------------------
    # Ход и ИИ
    # ------------------------------------------------------------------
    def end_turn(self) -> None:
        g = self.game
        if g is None or g.over or self.busy or g.active != 0:
            return
        self.selected_card = None
        self.selected_attacker_uid = None
        events = g.end_turn()
        self._after_action(events)
        if not g.over:
            self._start_ai()

    def _start_ai(self) -> None:
        self.busy = True
        self._set_hint("Противник размышляет…", T.MUTED)
        self.refresh()
        self._ai_event = Clock.schedule_once(self._ai_step, 0.6)

    def _ai_step(self, _dt) -> None:
        self._ai_event = None
        g = self.game
        if g is None or g.over:
            self.busy = True
            return
        if g.active != 1:
            self.busy = False
            self.refresh()
            return
        events = None
        if self.ai is not None:
            try:
                events = self.ai.step()
            except Exception:
                events = None
        if events:
            self._after_action(events)
            if g.over:
                return
            self._ai_event = Clock.schedule_once(self._ai_step, 0.55)
            return

        # ИИ закончил — передаём ход игроку
        events = g.end_turn()
        self._after_action(events)
        self.busy = False
        self.refresh()
        if not g.over:
            self._set_hint(
                f"Ваш ход. Энергия: {g.players[0].energy}. "
                f"Разыграйте карту или атакуйте.",
                T.TEXT,
            )

    def _after_action(self, events) -> None:
        g = self.game
        if g is None:
            return
        for event in events:
            self._log_event(event)
        self.refresh()
        self._animate(events)
        if g.over:
            self.busy = True
            self.refresh()
            if self._result_event is not None:
                self._result_event.cancel()
            self._result_event = Clock.schedule_once(self._show_result, 0.9)

    def _log_event(self, event: Event) -> None:
        if not event.text:
            return
        self._log.add_line(event.text, event.kind)

    def _animate(self, events) -> None:
        for event in events:
            slot = self._slot_for(event.player, event.zone)
            if event.kind == "damage" and slot is not None:
                slot.float_text(f"-{event.amount}", T.DANGER)
                slot.flash(T.DANGER, 0.4)
                slot.shake()
            elif event.kind == "heal" and slot is not None:
                slot.float_text(f"+{event.amount}", T.SUCCESS)
                slot.flash(T.SUCCESS, 0.4)
            elif event.kind == "trap" and slot is not None:
                slot.float_text("ЛОВУШКА!", T.TRAP)
                slot.flash(T.TRAP, 0.5)
            elif event.kind == "play" and slot is not None:
                slot.flash(T.SUCCESS, 0.35)
            elif event.kind in ("buff",) and slot is not None:
                slot.flash(T.INFO, 0.35)
            elif event.kind == "destroy" and slot is not None:
                slot.float_text("ПОВЕРЖЕН", T.DANGER)
                slot.shake()

    def _slot_for(self, player, zone) -> ZoneSlot | None:
        if player is None or zone is None:
            return None
        try:
            return self._zones[int(player)][int(zone)]
        except (KeyError, IndexError, TypeError, ValueError):
            return None

    # ------------------------------------------------------------------
    # Итоги
    # ------------------------------------------------------------------
    def _show_result(self, _dt=None) -> None:
        g = self.game
        if g is None or not g.over or self._result_shown:
            return
        self._result_shown = True
        if g.is_draw:
            title, color = "НИЧЬЯ", T.MUTED
        elif g.winner == 0:
            title, color = "ПОБЕДА", T.GOLD
        else:
            title, color = "ПОРАЖЕНИЕ", T.DANGER
        subtitle = (
            f"Раундов: {g.round}\n"
            f"Ваши персонажи: {g.characters_left(0)} из {DECK_CHARACTERS}   ·   "
            f"Противника: {g.characters_left(1)} из {DECK_CHARACTERS}"
        )
        self._overlay.add_widget(
            ResultOverlay(
                title=title,
                subtitle=subtitle,
                accent=color,
                on_again=self._restart,
                on_menu=self.app.show_menu,
            )
        )

    def _restart(self) -> None:
        # Небольшая задержка: не удаляем оверлей прямо во время клика по кнопке.
        Clock.schedule_once(lambda _dt: self.new_game(), 0.05)

    def stop_timers(self) -> None:
        """Остановить отложенные действия (например, при выходе в меню)."""
        for attr in ("_ai_event", "_result_event"):
            event = getattr(self, attr, None)
            if event is not None:
                event.cancel()
                setattr(self, attr, None)

    def _clear_overlays(self) -> None:
        for child in list(self._overlay.children):
            self._overlay.remove_widget(child)

    def _show_rules(self) -> None:
        if self._overlay.children:
            return
        self._overlay.add_widget(RulesOverlay(on_close=self._close_overlay))

    def _close_overlay(self, overlay) -> None:
        if overlay in self._overlay.children:
            self._overlay.remove_widget(overlay)

    # ------------------------------------------------------------------
    # Клавиатура
    # ------------------------------------------------------------------
    def on_space(self) -> bool:
        if self._overlay.children:
            self._close_overlay(self._overlay.children[0])
            return True
        self.end_turn()
        return True

    def on_escape(self) -> bool:
        if self._overlay.children:
            self._close_overlay(self._overlay.children[0])
            return True
        if self.selected_card is not None or self.selected_attacker_uid is not None:
            self.selected_card = None
            self.selected_attacker_uid = None
            self._set_hint("Выбор снят.")
            self.refresh()
            return True
        if getattr(self.app, "mobile", False):
            # На телефоне «назад» не закрывает игру, а возвращает в меню.
            self.app.show_menu()
            return True
        return False

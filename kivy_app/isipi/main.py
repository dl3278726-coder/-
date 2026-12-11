# -*- coding: utf-8 -*-
"""
ИСИПИ · ПРОТОКОЛ УДЕРЖАНИЯ — Kivy-клиент.

Запуск:
    cd cpp && make && cd ..
    python3 kivy_app/main.py

Требуется:  pip install kivy
Движок:     C++ библиотека libisipi (рендер-мост через ctypes, см. engine_bridge.py)
"""
import os
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Rectangle
from kivy.metrics import dp
from kivy.properties import StringProperty, NumericProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.progressbar import ProgressBar
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.uix.widget import Widget

from isipi import engine_bridge as bridge

ATTR_HEX = {"PYRUS": "#FF6B35", "AQUOS": "#3FA7FF", "VENTUS": "#7EE0D4",
            "SUBTERRA": "#B8987A", "HAOS": "#FFD34D", "DARKUS": "#B06BFF"}
GATE_HEX = {"silver": "#DFE6F2", "gold": "#FFD34D", "void": "#C490FF"}
GATE_RU = {"silver": "СЕРЕБРО", "gold": "ЗОЛОТО", "void": "ПУСТОТА"}

# Ресурсы: сначала kivy_app/assets (самодостаточная APK), затем repo/assets/art (dev)
_KIVY_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO_ROOT = os.path.dirname(_KIVY_DIR)

def _find_asset(name):
    for base in (os.path.join(_KIVY_DIR, "assets"),
                 os.path.join(_REPO_ROOT, "assets", "art")):
        p = os.path.join(base, name)
        if os.path.exists(p):
            return p
    return os.path.join(_KIVY_DIR, "assets", name)

ART_HERO = _find_asset("hero.jpg")
ART_BACK = _find_asset("card_back.jpg")

COL_BG = (0.05, 0.055, 0.07, 1)
COL_PANEL = (0.09, 0.10, 0.125, 0.92)
COL_EDGE = (0.24, 0.27, 0.34, 1)
COL_TEXT = (0.91, 0.90, 0.86, 1)
COL_MUTED = (0.62, 0.63, 0.66, 1)
COL_YELLOW = (0.95, 0.76, 0.19, 1)
COL_RED = (0.89, 0.23, 0.18, 1)
COL_GREEN = (0.21, 0.78, 0.45, 1)
COL_STEEL = (0.50, 0.69, 0.85, 1)

DIFF_NAMES = {1: "СОТРУДНИК", 2: "СПЕЦИАЛИСТ", 3: "КЕТЕР"}
DIFF_DESC = {
    1: "Ядро даёт дивизии 2 ОД в ход. Разминка.",
    2: "Ядро даёт дивизии 3 ОД в ход. Честный бой.",
    3: "Ядро даёт дивизии 4 ОД в ход. Только для ветеранов.",
}


# ---------------------------------------------------------------- утилиты
def painted_box(widget, radius=14, fill=COL_PANEL, edge=COL_EDGE, lw=1.6):
    """Перерисовка скруглённой панели под pos/size виджета (canvas.before)."""
    def redraw(*_):
        canvas = widget.canvas.before
        canvas.clear()
        with canvas:
            Color(*edge)
            RoundedRectangle(pos=(widget.x - lw / 2, widget.y - lw / 2),
                             size=(widget.width + lw, widget.height + lw),
                             radius=[radius + lw / 2])
            Color(*fill)
            RoundedRectangle(pos=widget.pos, size=widget.size, radius=[radius])
    widget.bind(pos=redraw, size=redraw)
    redraw()


class Panel(BoxLayout):
    def __init__(self, **kwargs):
        kwargs.setdefault("padding", dp(10))
        kwargs.setdefault("spacing", dp(6))
        super().__init__(**kwargs)
        painted_box(self, radius=dp(12), fill=COL_PANEL, edge=COL_EDGE)


class HpBar(Widget):
    hp = NumericProperty(30)
    max_hp = NumericProperty(30)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._draw()
        self.bind(hp=lambda *_: self._draw(), max_hp=lambda *_: self._draw(),
                  pos=lambda *_: self._draw(), size=lambda *_: self._draw())

    def _draw(self):
        self.canvas.clear()
        frac = max(0.0, min(1.0, (self.hp / self.max_hp) if self.max_hp else 0.0))
        with self.canvas:
            Color(0.13, 0.14, 0.17, 1)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[self.height / 2])
            if frac > 0:
                fill = COL_RED if frac < 0.35 else (COL_YELLOW if frac < 0.7 else COL_GREEN)
                Color(*fill)
                RoundedRectangle(pos=self.pos, size=(self.width * frac, self.height),
                                 radius=[self.height / 2])


class UnitView(Button):
    """Карточка юнита на столе (кнопка: выбор атакующего / цели)."""

    def __init__(self, unit, side, on_pick, **kwargs):
        super().__init__(**kwargs)
        self.unit = unit
        self.side = side          # 'player' | 'ai'
        self.selected = False
        self.targetable = False
        self.size_hint = (None, 1)
        self.width = dp(150)
        self.background_normal = ""
        self.background_color = (0, 0, 0, 0)
        self.markup = True
        self.halign = "center"
        self.valign = "middle"
        self.font_size = dp(11)
        cls = (unit.get("scpClass") or "").upper()
        stripe = {"SAFE": "9CFF57", "EUCLID": "FFD34D", "KETER": "FF5147"}.get(cls, "9DB8D6")
        name = unit["name"].replace("\n", " ")
        cls_line = f"[size=9][color=#{stripe}]■ {cls}[/color][/size]\n" if cls else ""
        attr = (unit.get("attr") or "").upper()
        attr_line = f"[size=8][color={ATTR_HEX.get(attr, '#888888')}]◆ {attr}[/color][/size]\n" if attr else ""
        gate = unit.get("gate") or ""
        if gate:
            if unit.get("gateRevealed"):
                gate_line = f"[size=8][color={GATE_HEX.get(gate, '#AAAAAA')}]◎ {GATE_RU.get(gate, gate)}[/color][/size]\n"
            else:
                gate_line = "[size=8][color=#565A64]◎ ВРАТА: ?[/color][/size]\n"
        else:
            gate_line = ""
        stun = "\n[size=9][color=#8FD3FF]✦ СТАЗИС[/color][/size]" if unit.get("stunned") else ""
        self.text = (
            f"{cls_line}[b]{name}[/b]\n{attr_line}{gate_line}{stun}"
            f"[size=13]⚔{unit['atk']}   [color=#7CFFB2]✚{unit['hp']}/{unit['maxHp']}[/color][/size]"
        )
        self.bind(pos=self._redraw, size=self._redraw, on_release=lambda *_: on_pick(self))
        self._redraw()

    def set_selected(self, v):
        self.selected = v
        self._redraw()

    def set_targetable(self, v):
        self.targetable = v
        self._redraw()

    def _redraw(self, *_):
        self.text_size = (self.width - dp(12), self.height - dp(10))
        self.canvas.before.clear()
        edge = COL_YELLOW if self.selected else ((0.45, 0.75, 1, 1) if self.targetable else COL_EDGE)
        lw = 2.6 if (self.selected or self.targetable) else 1.6
        fill = (0.16, 0.13, 0.10, 1) if self.side == "ai" else (0.10, 0.13, 0.16, 1)
        with self.canvas.before:
            Color(*edge)
            RoundedRectangle(pos=(self.x - lw, self.y - lw),
                             size=(self.width + 2 * lw, self.height + 2 * lw),
                             radius=[dp(14)])
            Color(*fill)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(12)])


class HandCard(Button):
    """Карта в руке игрока."""

    def __init__(self, card, index, on_play, **kwargs):
        super().__init__(**kwargs)
        self.card = card
        self.index = index
        self.on_play = on_play
        self.size_hint = (None, 1)
        self.width = dp(132)
        self.background_normal = ""
        self.background_color = (0, 0, 0, 0)
        self.markup = True
        self.halign = "center"
        self.valign = "top"
        self.font_size = dp(10)
        ctype = card["type"]
        icon = {"personnel": "▣", "anomaly": "◈", "protocol": "⚙"}.get(ctype, "?")
        cls = (card.get("scpClass") or "").upper()
        stripe = {"SAFE": "#9CFF57", "EUCLID": "#FFD34D", "KETER": "#FF5147"}.get(cls, "#9DB8D6")
        stats = (f"\n[size=12][b]⚔{card['atk']}  ✚{card['hp']}[/b][/size]"
                 if card["atk"] or card["hp"] else "")
        cls_line = f"[color={stripe}]■ {cls}[/color]\n" if cls else ""
        attr = (card.get("attr") or "").upper()
        attr_line = f"[color={ATTR_HEX.get(attr, '#888888')}]◆ {attr}[/color]\n" if attr else ""
        self.text = (
            f"[b][size=15]{card['cost']}[/size][/b]  {icon}\n"
            f"{cls_line}{attr_line}[b]{card['name']}[/b]{stats}\n"
            f"[size=9][color=#B9B7AC]{card['text']}[/color][/size]"
        )
        self.bind(pos=self._redraw, size=self._redraw,
                  on_release=lambda *_: on_play(self.index))
        self._redraw()

    def _redraw(self, *_):
        self.text_size = (self.width - dp(14), self.height - dp(8))
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*COL_EDGE)
            RoundedRectangle(pos=(self.x - 2, self.y - 2),
                             size=(self.width + 4, self.height + 4), radius=[dp(13)])
            Color(0.13, 0.14, 0.17, 1)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(12)])


# ---------------------------------------------------------------- экраны
class MenuScreen(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        layout = FloatLayout()

        if os.path.exists(ART_HERO):
            bg = Image(source=ART_HERO, allow_stretch=True, keep_ratio=False,
                       size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
            layout.add_widget(bg)
        overlay = Widget(size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
        with overlay.canvas:
            Color(0.03, 0.03, 0.05, 0.78)
            Rectangle(pos=overlay.pos, size=overlay.size)
        overlay.bind(pos=lambda *_: self._paint_overlay(overlay),
                     size=lambda *_: self._paint_overlay(overlay))
        self._paint_overlay(overlay)
        layout.add_widget(overlay)

        column = BoxLayout(orientation="vertical", spacing=dp(10),
                           size_hint=(None, None), width=dp(640), height=dp(560),
                           pos_hint={"x": 0.055, "center_y": 0.52})
        column.add_widget(Label(text="З О Н А - 1 9", font_size=dp(15),
                                color=COL_YELLOW, halign="left", text_size=(dp(620), None),
                                size_hint_y=None, height=dp(24)))
        title = Label(text="[b]И С И П И[/b]", markup=True, font_size=dp(110),
                      color=COL_TEXT, halign="left", text_size=(dp(640), None),
                      size_hint_y=None, height=dp(140))
        column.add_widget(title)
        column.add_widget(Label(text="П Р О Т О К О Л   У Д Е Р Ж А Н И Я",
                                font_size=dp(22), color=COL_TEXT, halign="left",
                                text_size=(dp(640), None), size_hint_y=None, height=dp(34)))
        column.add_widget(Label(text="Фонд против Ядра Разлома.\nКарточная дуэль во вселенной SCP.",
                                font_size=dp(15), color=COL_MUTED, halign="left",
                                text_size=(dp(560), None), size_hint_y=None, height=dp(48)))
        column.add_widget(Widget(size_hint_y=None, height=dp(6)))

        diff_row = BoxLayout(orientation="horizontal", spacing=dp(10), size_hint_y=None, height=dp(64))
        self.diff_buttons = {}
        for d in (1, 2, 3):
            b = Button(text=DIFF_NAMES[d], font_size=dp(13), bold=True,
                       background_normal="", background_color=(0.15, 0.16, 0.2, 1),
                       color=COL_TEXT)
            b.bind(on_release=lambda *_, dd=d: self._set_difficulty(dd))
            self.diff_buttons[d] = b
            diff_row.add_widget(b)
        column.add_widget(diff_row)
        self.diff_desc = Label(text=DIFF_DESC[2], font_size=dp(12), color=COL_MUTED,
                               halign="left", text_size=(dp(620), None),
                               size_hint_y=None, height=dp(22))
        column.add_widget(self.diff_desc)
        self._set_difficulty(2, update=False)

        start_btn = Button(text="НАЧАТЬ ОПЕРАЦИЮ", font_size=dp(19), bold=True,
                           size_hint_y=None, height=dp(58),
                           background_normal="", background_color=COL_YELLOW,
                           color=(0.1, 0.08, 0.02, 1))
        start_btn.bind(on_release=lambda *_: self.app.start_game(self.difficulty))
        column.add_widget(start_btn)

        rules_btn = Button(text="Протокол игры: правила", font_size=dp(13),
                           size_hint_y=None, height=dp(38),
                           background_normal="", background_color=(0.16, 0.17, 0.21, 1),
                           color=COL_TEXT)
        rules_btn.bind(on_release=lambda *_: self.app.show_rules())
        column.add_widget(rules_btn)

        engine_line = bridge.Engine.version()
        column.add_widget(Label(text=f"C++ ядро · Kivy · OpenGL 3   |   {engine_line}",
                                font_size=dp(10), color=(0.45, 0.46, 0.5, 1),
                                halign="left", text_size=(dp(640), None),
                                size_hint_y=None, height=dp(18)))
        layout.add_widget(column)

        if os.path.exists(ART_BACK):
            back = Image(source=ART_BACK, size_hint=(None, None),
                         size=(dp(240), dp(288)),
                         pos_hint={"right": 0.94, "center_y": 0.52})
            layout.add_widget(back)

        self.add_widget(layout)

    def _paint_overlay(self, overlay):
        overlay.canvas.clear()
        with overlay.canvas:
            Color(0.03, 0.03, 0.05, 0.78)
            Rectangle(pos=overlay.pos, size=overlay.size)

    def _set_difficulty(self, d, update=True):
        self.difficulty = d
        for key, btn in self.diff_buttons.items():
            if key == d:
                btn.background_color = COL_YELLOW if d != 3 else COL_RED
                btn.color = (0.1, 0.08, 0.02, 1)
            else:
                btn.background_color = (0.15, 0.16, 0.2, 1)
                btn.color = COL_TEXT
        if update:
            self.diff_desc.text = DIFF_DESC[d]


RULES_TEXT = """[b]ИСИПИ · ПРОТОКОЛ УДЕРЖАНИЯ[/b]

[b]Цель.[/b] Свести HP Ядра Разлома к нулю раньше, чем оно сломает Зону-19 (30 HP). Лимит — 30 ходов; дальше побеждают очки.

[b]Ход.[/b] В начале вашего хода: +1 карта, ОД восполняются до 3. Карты стоят ОД. Юниты выходят на поле (максимум 4) и могут атаковать сразу. Протоколы применяются немедленно.

[b]Только SCP.[/b] Все карты персонажей — реальные SCP; люди Фонда в бою не участвуют. У каждого SCP есть [b]атрибут[/b].

[b]Атрибуты (Бакуган).[/b] Pyrus (пламя) · Aquos (вода) · Ventus (ветер) · Subterra (земля) · Haos (свет) · Darkus (тьма).
Круг силы (+2 в схватке): Pyrus > Ventus > Subterra > Pyrus; Aquos бьёт Pyrus; Haos и Darkus усиливают друг друга. Атака по базе атрибутом не усиливается.

[b]Врата Бакуган.[/b] Каждый призыв открывает следующие врата по порядку: Серебро → Золото → Пустота. До первой схватки врата скрыты («◎ ВРАТА: ?»).
• Серебро — +2 силы в любой схватке.
• Золото — +3 силы, если ваш атрибут сильнее атрибута цели.
• Пустота — владелец добирает 1 карту за убийство соперника в схватке.

[b]Бакт-ядро.[/b] Победитель схватки (выживший юнит) бросает Бакт-ядро: +1 сила или +1 HP.

[b]Урон и бой.[/b] В схватке урон = АТК + бонус атрибута + бонус врат; защитник отвечает своим АТК (тоже с бонусами). Атака по Ядру/Зоне — безответна.

[b]Управление.[/b]
• Тап по карте в руке — сыграть.
• Тап по вашему юниту — выбрать атакующего, повторный тап — отменить.
• Тап по аномалии — удар по ней; тап по Ядру — по базе.
• «Конец хода» — ход Разлома.

[b]Счётчик «Сдержано».[/b] Каждая уничтоженная аномалия считается закрытым досье.
Класс Keter краснеет сильнее всех.
"""


class RulesScreen(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        root = FloatLayout()
        if os.path.exists(ART_HERO):
            root.add_widget(Image(source=ART_HERO, allow_stretch=True, keep_ratio=False,
                                  size_hint=(1, 1)))
        shade = Widget(size_hint=(1, 1))
        root.add_widget(shade)
        shade.bind(pos=lambda *_: self._paint(shade), size=lambda *_: self._paint(shade))
        self._paint(shade)

        panel = Panel(orientation="vertical", size_hint=(None, None),
                      width=dp(720), height=dp(520),
                      pos_hint={"center_x": 0.5, "center_y": 0.52})
        panel.add_widget(Label(text="[b]ПРОТОКОЛ ИГРЫ[/b]", markup=True,
                               font_size=dp(24), color=COL_YELLOW,
                               size_hint_y=None, height=dp(40)))
        scroll = ScrollView()
        body = Label(text=RULES_TEXT, markup=True, font_size=dp(14), color=COL_TEXT,
                     halign="left", valign="top", size_hint_y=None,
                     text_size=(dp(660), None))
        body.bind(texture_size=lambda inst, val: setattr(inst, "height", val[1]))
        scroll.add_widget(body)
        panel.add_widget(scroll)
        back = Button(text="НАЗАД", size_hint_y=None, height=dp(46), bold=True,
                      background_normal="", background_color=(0.16, 0.17, 0.21, 1),
                      color=COL_TEXT)
        back.bind(on_release=lambda *_: self.app.show_menu())
        panel.add_widget(back)
        root.add_widget(panel)
        self.add_widget(root)

    def _paint(self, w):
        w.canvas.clear()
        with w.canvas:
            Color(0.03, 0.03, 0.05, 0.8)
            Rectangle(pos=w.pos, size=w.size)


class GameScreen(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self.engine = None
        self.selected_uid = None
        self.unit_widgets = []   # (widget, unit, side)
        self.log_lines = deque(maxlen=6)
        self._build()

    # ---------- построение UI ----------
    def _build(self):
        root = FloatLayout()
        if os.path.exists(ART_HERO):
            root.add_widget(Image(source=ART_HERO, allow_stretch=True, keep_ratio=False,
                                  size_hint=(1, 1)))
        shade = Widget(size_hint=(1, 1))
        root.add_widget(shade)
        shade.bind(pos=lambda *_: self._paint(shade), size=lambda *_: self._paint(shade))
        self._paint(shade)

        vbox = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10))

        # верхняя полоса: Ядро Разлома | ход | выход
        top = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(96), spacing=dp(10))
        self.ai_panel = Panel(orientation="vertical", size_hint_x=0.46)
        self.ai_title = Label(text="[b]ЯДРО РАЗЛОМА[/b]", markup=True, font_size=dp(15),
                              color=COL_RED, halign="left", text_size=(dp(400), None),
                              size_hint_y=None, height=dp(22))
        self.ai_bar = HpBar(size_hint_y=None, height=dp(20))
        self.ai_info = Label(text="", font_size=dp(11), color=COL_MUTED,
                             halign="left", text_size=(dp(400), None),
                             size_hint_y=None, height=dp(18))
        self.ai_panel.add_widget(self.ai_title)
        self.ai_panel.add_widget(self.ai_bar)
        self.ai_panel.add_widget(self.ai_info)
        self.ai_panel.bind(on_touch_down=self._ai_panel_touch)  # tap по Ядру = атака
        top.add_widget(self.ai_panel)

        mid = Panel(orientation="vertical", size_hint_x=0.34)
        self.turn_label = Label(text="ХОД 1", font_size=dp(26), bold=True, color=COL_TEXT,
                                size_hint_y=None, height=dp(32))
        self.phase_label = Label(text="Ваш ход", font_size=dp(12), color=COL_YELLOW,
                                 size_hint_y=None, height=dp(18))
        mid.add_widget(self.turn_label)
        mid.add_widget(self.phase_label)
        top.add_widget(mid)

        right = BoxLayout(orientation="vertical", size_hint_x=0.2, spacing=dp(6))
        quit_btn = Button(text="✕ В МЕНЮ", font_size=dp(12),
                          background_normal="", background_color=(0.2, 0.16, 0.16, 1),
                          color=COL_TEXT)
        quit_btn.bind(on_release=lambda *_: self.app.show_menu())
        self.diff_chip = Label(text="", font_size=dp(10), color=COL_MUTED)
        right.add_widget(quit_btn)
        right.add_widget(self.diff_chip)
        top.add_widget(right)
        vbox.add_widget(top)

        # ряд аномалий
        self.ai_field = Panel(orientation="horizontal", size_hint_y=None, height=dp(158),
                              spacing=dp(8))
        self.ai_caption = Label(text="А Н О М А Л И И", font_size=dp(11), color=COL_MUTED,
                                size_hint=(None, 1), width=dp(26))
        self.ai_units = BoxLayout(orientation="horizontal", spacing=dp(8))
        self.ai_field.add_widget(self.ai_caption)
        self.ai_field.add_widget(self.ai_units)
        vbox.add_widget(self.ai_field)

        # ряд сотрудников
        self.player_field = Panel(orientation="horizontal", size_hint_y=None, height=dp(158),
                                  spacing=dp(8))
        self.player_caption = Label(text="Ф О Н Д", font_size=dp(11), color=COL_STEEL,
                                    size_hint=(None, 1), width=dp(26))
        self.player_units = BoxLayout(orientation="horizontal", spacing=dp(8))
        self.player_field.add_widget(self.player_caption)
        self.player_field.add_widget(self.player_units)
        vbox.add_widget(self.player_field)

        # программа игрока: HP + лог
        status = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(58), spacing=dp(10))
        pstat = Panel(orientation="vertical", size_hint_x=0.5)
        self.p_title = Label(text="[b]ЗОНА-19[/b]", markup=True, font_size=dp(12),
                             color=COL_STEEL, halign="left", text_size=(dp(400), None),
                             size_hint_y=None, height=dp(16))
        self.p_bar = HpBar(size_hint_y=None, height=dp(20))
        pstat.add_widget(self.p_title)
        pstat.add_widget(self.p_bar)
        status.add_widget(pstat)
        self.log_label = Label(text="", font_size=dp(10), color=COL_MUTED,
                               halign="right", valign="middle",
                               size_hint_x=0.5, text_size=(dp(620), dp(56)))
        status.add_widget(self.log_label)
        vbox.add_widget(status)

        # нижняя полоса: рука + боковые кнопки
        bottom = BoxLayout(orientation="horizontal", spacing=dp(10), size_hint_y=None, height=dp(225))
        hand_panel = Panel(orientation="vertical", size_hint_x=0.74)
        hand_panel.add_widget(Label(text="В А Ш А   Р У К А", font_size=dp(11),
                                    color=COL_MUTED, halign="left", text_size=(dp(300), None),
                                    size_hint_y=None, height=dp(16)))
        self.hand_scroll = ScrollView(do_scroll_y=False, do_scroll_x=True, bar_width=dp(6))
        self.hand_box = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_x=None,
                                  height=dp(178))
        self.hand_box.bind(minimum_width=self.hand_box.setter("width"))
        self.hand_scroll.add_widget(self.hand_box)
        hand_panel.add_widget(self.hand_scroll)
        bottom.add_widget(hand_panel)

        side = BoxLayout(orientation="vertical", size_hint_x=0.26, spacing=dp(8))
        ap_panel = Panel(orientation="vertical", size_hint_y=None, height=dp(64))
        self.ap_label = Label(text="ОД  ●●●", font_size=dp(20), bold=True, color=COL_YELLOW)
        ap_panel.add_widget(self.ap_label)
        side.add_widget(ap_panel)

        self.end_turn_btn = Button(text="КОНЕЦ ХОДА", bold=True, font_size=dp(16),
                                   background_normal="", background_color=COL_RED,
                                   color=(1, 0.96, 0.9, 1))
        self.end_turn_btn.bind(on_release=lambda *_: self._end_turn())
        side.add_widget(self.end_turn_btn)
        self.hint_label = Label(text="Тапните по карте, чтобы сыграть её",
                                font_size=dp(10), color=COL_MUTED, size_hint_y=None, height=dp(30))
        side.add_widget(self.hint_label)
        bottom.add_widget(side)
        vbox.add_widget(bottom)

        root.add_widget(vbox)

        # оверлей «игра окончена»
        self.overlay = FloatLayout(size_hint=(1, 1), opacity=0, disabled=True)
        with self.overlay.canvas.before:
            Color(0, 0, 0, 0.72)
            self._overlay_bg = Rectangle(pos=self.overlay.pos, size=self.overlay.size)
        self.overlay.bind(pos=self._upd_overlay_bg, size=self._upd_overlay_bg)
        card = Panel(orientation="vertical", size_hint=(None, None),
                     width=dp(460), height=dp(300),
                     pos_hint={"center_x": 0.5, "center_y": 0.5})
        self.result_title = Label(text="", markup=True, font_size=dp(25), bold=True,
                                  color=COL_YELLOW, size_hint_y=None, height=dp(52))
        self.result_stats = Label(text="", font_size=dp(13), color=COL_TEXT,
                                  size_hint_y=None, height=dp(90))
        btn_row = BoxLayout(orientation="horizontal", spacing=dp(10), size_hint_y=None, height=dp(52))
        again = Button(text="РЕВАНШ", bold=True, background_normal="",
                       background_color=COL_YELLOW, color=(0.1, 0.08, 0.02, 1))
        again.bind(on_release=lambda *_: self.app.start_game(self.app.last_difficulty))
        menu = Button(text="В МЕНЮ", background_normal="",
                      background_color=(0.16, 0.17, 0.21, 1), color=COL_TEXT)
        menu.bind(on_release=lambda *_: self.app.show_menu())
        btn_row.add_widget(again)
        btn_row.add_widget(menu)
        card.add_widget(self.result_title)
        card.add_widget(self.result_stats)
        card.add_widget(btn_row)
        self.overlay.add_widget(card)
        root.add_widget(self.overlay)

        self.add_widget(root)

    # ---------- помощники ----------
    def _paint(self, w):
        w.canvas.clear()
        with w.canvas:
            Color(0.03, 0.03, 0.05, 0.72)
            Rectangle(pos=w.pos, size=w.size)

    def _upd_overlay_bg(self, *_):
        self._overlay_bg.pos = self.overlay.pos
        self._overlay_bg.size = self.overlay.size

    def _push_log(self, msg):
        self.log_lines.appendleft(msg)
        self.log_label.text = "\n".join(self.log_lines)

    # ---------- жизненный цикл игры ----------
    def new_game(self, difficulty):
        if self.engine:
            self.engine.close()
        self.engine = bridge.Engine(difficulty=difficulty, seed=0)
        self.selected_uid = None
        self.log_lines.clear()
        for ev in self.engine.poll_events():
            self._push_log(ev["msg"])
        self.difficulty = difficulty
        self.diff_chip.text = f"Угроза: {DIFF_NAMES.get(difficulty, difficulty)}"
        self.end_turn_btn.disabled = False
        self.overlay.opacity = 0
        self.overlay.disabled = True
        self.refresh()

    def refresh(self):
        s = self.engine.state()
        p, ai = s["player"], s["ai"]
        self.p_bar.hp, self.p_bar.max_hp = p["hp"], p["maxHp"]
        self.ai_bar.hp, self.ai_bar.max_hp = ai["hp"], ai["maxHp"]
        self.turn_label.text = f"ХОД {s['turn']}"
        self.phase_label.text = "Ваш ход" if s["winner"] == 0 else "Операция окончена"
        self.ai_info.text = f"Аномалий в колоде: {ai['deckCount']}   ·   На руке: {ai['handCount']}   ·   Сдержано: {ai['contained']}"
        filled = "●" * p["ap"]
        empty = "○" * max(0, p["apMax"] - p["ap"])
        self.ap_label.text = f"ОД  {filled}{empty}"
        self._rebuild_field(self.player_units, p["field"], side="player")
        self._rebuild_field(self.ai_units, ai["field"], side="ai")
        self._rebuild_hand(p["hand"])
        self._refresh_targeting()
        if s["winner"] != 0:
            self._show_game_over(s)

    def _rebuild_field(self, container, units, side):
        container.clear_widgets()
        self.unit_widgets = [t for t in self.unit_widgets if t[2] != side]
        for u in units:
            w = UnitView(u, side, self._on_unit_tap)
            container.add_widget(w)
            self.unit_widgets.append((w, u, side))

    def _rebuild_hand(self, hand):
        self.hand_box.clear_widgets()
        for i, card in enumerate(hand):
            self.hand_box.add_widget(HandCard(card, i, self._on_play_card))

    def _refresh_targeting(self):
        for w, u, side in self.unit_widgets:
            w.set_selected(side == "player" and u["uid"] == self.selected_uid)
            w.set_targetable(self.selected_uid is not None and side == "ai")
        if self.selected_uid is not None:
            self.hint_label.text = "Выберите цель: аномалия или Ядро (тап по верхней панели)"
        else:
            self.hint_label.text = "Тап по карте — сыграть · тап по своему юниту — атаковать"

    # ---------- ввод ----------
    def _on_play_card(self, index):
        if not self.engine or self.overlay_visible():
            return
        ok = self.engine.play_card(index)
        if not ok:
            self._push_log("Нельзя сыграть: не хватает ОД или места")
        for ev in self.engine.poll_events():
            self._push_log(ev["msg"])
        self.selected_uid = None
        self.refresh()

    def _on_unit_tap(self, w):
        if not self.engine or self.overlay_visible():
            return
        unit = w.unit
        if w.side == "player":
            if not unit.get("canAttack"):
                self._push_log("Этот юнит не может атаковать сейчас")
                return
            self.selected_uid = None if self.selected_uid == unit["uid"] else unit["uid"]
            self._refresh_targeting()
            return
        # side == 'ai': удар по выбранной цели
        if self.selected_uid is None:
            self._push_log("Сначала выберите атакующего из своих сотрудников")
            return
        if self.engine.attack(self.selected_uid, unit["uid"]):
            self.selected_uid = None
        for ev in self.engine.poll_events():
            self._push_log(ev["msg"])
        self.refresh()

    def _ai_panel_touch(self, widget, touch):
        if self.selected_uid is not None and widget.collide_point(*touch.pos):
            if self.engine.attack(self.selected_uid, -1):
                self.selected_uid = None
            for ev in self.engine.poll_events():
                self._push_log(ev["msg"])
            self.refresh()
            return True
        return False

    def _end_turn(self):
        if not self.engine or self.overlay_visible():
            return
        self.selected_uid = None
        self.phase_label.text = "РАЗЛОМ ДВИЖЕТСЯ…"
        self.end_turn_btn.disabled = True
        self.engine.end_turn()

        def finish(_dt):
            for ev in self.engine.poll_events():
                self._push_log(ev["msg"])
            self.refresh()
            self.end_turn_btn.disabled = self.engine.winner() != 0

        Clock.schedule_once(finish, 0.45)

    # ---------- игра окончена ----------
    def overlay_visible(self):
        return not self.overlay.disabled

    def _show_game_over(self, s):
        w = s["winner"]
        if w == 1:
            self.result_title.text = "ЗОНА-19 УСТОЯЛА"
            self.result_title.color = COL_GREEN
        elif w == 2:
            self.result_title.text = "РАЗЛОМ ВЫШЕЛ НАРУЖУ"
            self.result_title.color = COL_RED
        else:
            self.result_title.text = "ВЗАИМНОЕ УНИЧТОЖЕНИЕ"
            self.result_title.color = COL_YELLOW
        p, ai = s["player"], s["ai"]
        self.result_stats.text = (
            f"Ходов: {s['turn']}\n"
            f"Аномалий сдержано: {p['contained']}\n"
            f"Оперативников потеряно: {p['lostUnits']}\n"
            f"HP: Зона-19 {max(p['hp'], 0)} · Ядро {max(ai['hp'], 0)}"
        )
        self.overlay.opacity = 1
        self.overlay.disabled = False


class IsipiApp(App):
    title = "ИСИПИ · Протокол Удержания"
    last_difficulty = 2

    def build(self):
        try:
            from kivy.utils import platform as _platform
            if _platform != "android":
                Window.size = (1366, 768)
        except Exception:
            Window.size = (1366, 768)
        Window.clearcolor = COL_BG
        self.sm = ScreenManager(transition=FadeTransition(duration=0.25))
        self.menu = MenuScreen(self, name="menu")
        self.game = GameScreen(self, name="game")
        self.rules = RulesScreen(self, name="rules")
        for scr in (self.menu, self.game, self.rules):
            self.sm.add_widget(scr)
        return self.sm

    def start_game(self, difficulty):
        self.last_difficulty = difficulty
        self.game.new_game(difficulty)
        self.sm.current = "game"

    def show_menu(self):
        self.sm.current = "menu"

    def show_rules(self):
        self.sm.current = "rules"


if __name__ == "__main__":
    IsipiApp().run()

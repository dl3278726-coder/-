# -*- coding: utf-8 -*-
"""
ИСИПИ · ПРОТОКОЛ УДЕРЖАНИЯ — Kivy-клиент.

Запуск:
    cd cpp && make && cd ..
    python3 kivy_app/main.py

Требуется:  pip install kivy
Движок:     C++ библиотека libisipi (рендер-мост через ctypes, см. engine_bridge.py),
            на Android — чистый Python-движок (engine_fallback.py)
"""
import os
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kivy.app import App
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Rectangle, Ellipse
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.uix.widget import Widget

from isipi import engine_bridge as bridge

ATTR_HEX = {"PYRUS": "#FF6B35", "AQUOS": "#3FA7FF", "VENTUS": "#7EE0D4",
            "SUBTERRA": "#B8987A", "HAOS": "#FFD34D", "DARKUS": "#B06BFF"}
ATTR_RU = {"PYRUS": "пламя", "AQUOS": "вода", "VENTUS": "ветер",
           "SUBTERRA": "земля", "HAOS": "свет", "DARKUS": "тьма"}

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
    1: "Разлом ходит случайно. Разминка.",
    2: "Разлом играет всерьёз. Честный бой.",
    3: "Разлом берёт свободные врата и бьётся насмерть.",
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


class GatePip(Widget):
    """Круг-пип захваченных врат (3 за сторону)."""

    def __init__(self, won, side, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.size = (dp(30), dp(30))
        self.won, self.side = won, side
        self.bind(pos=lambda *_: self._draw(), size=lambda *_: self._draw())
        self.set_state(won, side)

    def set_state(self, won, side):
        self.won, self.side = won, side
        self._draw()

    def _draw(self):
        self.canvas.clear()
        with self.canvas:
            edge = (COL_STEEL if self.side == "player" else COL_RED) if self.won else (0.23, 0.25, 0.32, 1)
            Color(*edge)
            Ellipse(pos=self.pos, size=self.size)
            Color(0.13, 0.13, 0.15, 1)
            inset = dp(5)
            Ellipse(pos=(self.x + inset, self.y + inset),
                    size=(self.width - 2 * inset, self.height - 2 * inset))


def _final_power(gpower, attr, boosts, opposing_attr):
    total = gpower + (boosts or {}).get(attr, 0)
    if opposing_attr:
        adv = {("Pyrus", "Ventus"), ("Ventus", "Subterra"), ("Subterra", "Pyrus"),
               ("Aquos", "Pyrus"), ("Haos", "Darkus"), ("Darkus", "Haos")}
        if (attr, opposing_attr) in adv:
            total += 100
    return total


class BattlerView(Button):
    """Карточка Бакугана (команда игрока внизу / ячейка на вратах)."""

    def __init__(self, battler, side, final_power=None, **kwargs):
        super().__init__(**kwargs)
        self.battler = battler
        self.side = side            # 'player' | 'ai'
        self.final_power = final_power
        self.selected = False
        self.size_hint = (None, 1)
        self.width = dp(132)
        self.background_normal = ""
        self.background_color = (0, 0, 0, 0)
        self.markup = True
        self.halign = "center"
        self.valign = "middle"
        self.font_size = dp(11)
        attr = (battler.get("attr") or "").upper()
        power = final_power if final_power is not None else battler.get("gPower", 0)
        self.text = (
            f"[size=8][color={ATTR_HEX.get(attr, '#888888')}]◆ {attr}[/color][/size]\n"
            f"[b]{battler['name']}[/b]\n"
            f"[size=15][color=#FFD34D][b]{power}[/b][/color][color=#8F9096] G[/color][/size]"
        )
        self.bind(pos=self._redraw, size=self._redraw)
        self._redraw()

    def set_selected(self, v):
        self.selected = v
        self._redraw()

    def _redraw(self, *_):
        self.text_size = (self.width - dp(12), self.height - dp(10))
        self.canvas.before.clear()
        edge = COL_YELLOW if self.selected else COL_EDGE
        lw = 2.6 if self.selected else 1.6
        fill = (0.16, 0.13, 0.10, 1) if self.side == "ai" else (0.10, 0.13, 0.16, 1)
        with self.canvas.before:
            Color(*edge)
            RoundedRectangle(pos=(self.x - lw, self.y - lw),
                             size=(self.width + 2 * lw, self.height + 2 * lw),
                             radius=[dp(14)])
            Color(*fill)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(12)])


class GateSlot(Button):
    """Ячейка врат (сторона Фонда или Разлома)."""

    def __init__(self, gate_view, side, battler, final_power, on_tap, gate_index, **kwargs):
        super().__init__(**kwargs)
        self.side = side
        self.gate_index = gate_index
        self.background_normal = ""
        self.background_color = (0, 0, 0, 0)
        self.markup = True
        self.size_hint = (0.5, 1)
        self.targetable = False
        attr = (battler or {}).get("attr", "").upper() if battler else ""
        if battler:
            self.text = (
                f"[size=8][color={ATTR_HEX.get(attr, '#888')}]◆ {attr}[/color][/size]\n"
                f"[b]{battler['name']}[/b]\n"
                f"[size=14][color=#FFD34D][b]{final_power}[/b][/color][color=#8F9096] G[/color][/size]"
            )
        else:
            label = "Ф О Н Д" if side == "player" else "Р А З Л О М"
            self.text = f"[size=9][color=#565A64]{label}[/color][/size]\n[color=#3F434E]П У С Т О[/color]"
        self.font_size = dp(10)
        self.halign = "center"
        self.valign = "middle"
        self.bind(pos=self._redraw, size=self._redraw, on_release=lambda *_: on_tap(self))
        self._redraw()

    def set_targetable(self, v):
        self.targetable = v
        self._redraw()

    def _redraw(self, *_):
        self.text_size = (self.width - dp(10), self.height - dp(8))
        self.canvas.before.clear()
        if self.side == "ai":
            fill = (0.14, 0.09, 0.09, 1)
        else:
            fill = (0.08, 0.12, 0.16, 1)
        if self.targetable:
            edge, lw = (0.56, 0.83, 1, 1), 2.4
        else:
            edge, lw = COL_EDGE, 1.2
        with self.canvas.before:
            Color(*edge)
            RoundedRectangle(pos=(self.x - lw, self.y - lw),
                             size=(self.width + 2 * lw, self.height + 2 * lw),
                             radius=[dp(12)])
            Color(*fill)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])


class GateCard(Panel):
    """Вратная карта на столе: имя, 6 кругов усиления, две ячейки."""

    ATTR_ORDER = ["Pyrus", "Aquos", "Ventus", "Subterra", "Haos", "Darkus"]

    def __init__(self, gate_view, on_slot_tap, **kwargs):
        super().__init__(orientation="vertical", spacing=dp(6), **kwargs)
        self.gate_view = gate_view
        self.slot_widgets = []
        self.add_widget(Label(text=f"[b]◆ {gate_view['name'].upper()} ◆[/b]", markup=True,
                              font_size=dp(12), color=(0.80, 0.72, 1, 1),
                              size_hint_y=None, height=dp(20)))
        boosts_row = BoxLayout(orientation="horizontal", spacing=dp(4),
                               size_hint_y=None, height=dp(38))
        for attr in self.ATTR_ORDER:
            val = gate_view["boosts"].get(attr, 0)
            lbl = Label(text=f"[size=8][color={ATTR_HEX[attr.upper()]}]◆ {attr[:3].upper()}[/color]\n[b]+{val}[/b][/size]",
                        markup=True, font_size=dp(9))
            boosts_row.add_widget(lbl)
        self.add_widget(boosts_row)
        slots = BoxLayout(orientation="horizontal", spacing=dp(6))
        boosts = gate_view["boosts"]
        for side in ("player", "ai"):
            key = "playerBattler" if side == "player" else "aiBattler"
            b = gate_view.get(key)
            fp = None
            if b:
                fp = _final_power(b["gPower"], b["attr"], boosts, None)
            slot = GateSlot(gate_view, side, b, fp, on_slot_tap, gate_view["index"])
            self.slot_widgets.append(slot)
            slots.add_widget(slot)
        self.add_widget(slots)

    def set_targetable(self, v):
        for slot in self.slot_widgets:
            if slot.side == "player":
                slot.set_targetable(v)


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
        column.add_widget(Label(text="Фонд против Ядра Разлома.\nБакуган-дуэль во вселенной SCP.",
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

        start_btn = Button(text="НАЧАТЬ ДУЭЛЬ", font_size=dp(19), bold=True,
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


RULES_TEXT = """[b]ИСИПИ · ПРОТОКОЛ УДЕРЖАНИЯ — «БАКУГАН»-ФОРМАТ[/b]

[b]Только SCP.[/b] Все Бакуганы — SCP. Ни у игроков, ни у Разлома нет D-класса, МОГ и прочих людей; классов SCP тоже нет — карта знает только атрибут и G-Power.

[b]Команды.[/b] У каждого — команда из [b]5 Бакуган-SCP[/b] (случайная пятёрка из ростера на 7: у Фонда — «сдерживаемые», у Разлома — «вырвавшиеся»). Колод, рук и ОД нет.

[b]Цель.[/b] Первым захватить [b]3 вратные карты[/b].

[b]Врата на столе.[/b] Всегда открыты 1–2 вратные карты. Каждая несёт [b]шесть кругов усиления[/b] — по одному на каждый из шести атрибутов. Пустые ячейки принимают по одному Бакугану от каждой стороны.

[b]Ход.[/b] Фонд ходит первым, далее по очереди. В ход вы выводите одного Бакугана на свободную ячейку врат. Разлом отвечает своим выводом в тот же ход; его выбор делается [b]слепо[/b], до раскрытия вашего вывода, — как одновременное выкатывание в Бакугане.

[b]Схватка.[/b] Как только на вратах есть по Бакугану с каждой стороны, происходит бой:
[b]G-Power = база + бонус атрибута + бонус врат[/b]
• Бонус атрибута — [b]+100[/b] за превосходство: Pyrus > Ventus > Subterra > Pyrus; Aquos бьёт Pyrus; Haos и Darkus усиливают друг друга.
• Бонус врат — число в круге вашего атрибута на этой вратной карте (0–300).

[b]Ничья[/b] → бросок [b]Бакт-ядра[/b] решает, кому уйдут врата. Победитель забирает вратную карту; оба Бакугана уходят из игры («сдержаны»).

[b]Конец.[/b] Когда кто-нибудь набирает 3 врата — матч окончен. Если резервы обеих сторон опустели раньше, побеждает взявший больше врат (полное равенство — ничья).

[b]Атрибуты.[/b] Pyrus (пламя) · Aquos (вода) · Ventus (ветер) · Subterra (земля) · Haos (свет) · Darkus (тьма).

[b]Управление.[/b]
• Тап по Бакугану внизу — выбрать (повторный тап — отменить).
• Тап по синей (подсвеченной) ячейке ваших врат — вывести выбранного Бакугана.
• Выход — кнопка «✕ В МЕНЮ» сверху справа.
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
        body = Label(text=RULES_TEXT, markup=True, font_size=dp(13), color=COL_TEXT,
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
        self.selected_battler = None   # индекс в player.remaining
        self.team_widgets = []
        self.gate_widgets = []
        self.log_lines = deque(maxlen=5)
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

        # верхняя полоса: пипы Фонда | ход | пипы Разлома | выход
        top = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(96), spacing=dp(10))
        p_panel = Panel(orientation="vertical", size_hint_x=0.34)
        p_panel.add_widget(Label(text="[b]Ф О Н Д[/b]", markup=True, font_size=dp(13),
                                 color=COL_STEEL, halign="left", text_size=(dp(400), None),
                                 size_hint_y=None, height=dp(20)))
        self.player_pips = BoxLayout(orientation="horizontal", spacing=dp(6),
                                     size_hint_y=None, height=dp(34))
        p_panel.add_widget(self.player_pips)
        top.add_widget(p_panel)

        mid = Panel(orientation="vertical", size_hint_x=0.30)
        self.turn_label = Label(text="ХОД 1", font_size=dp(24), bold=True, color=COL_TEXT,
                                size_hint_y=None, height=dp(30))
        self.phase_label = Label(text="В А Ш   Х О Д", font_size=dp(11), color=COL_YELLOW,
                                 size_hint_y=None, height=dp(18))
        mid.add_widget(self.turn_label)
        mid.add_widget(self.phase_label)
        top.add_widget(mid)

        a_panel = Panel(orientation="vertical", size_hint_x=0.24)
        self.ai_pips = BoxLayout(orientation="horizontal", spacing=dp(6),
                                 size_hint_y=None, height=dp(34))
        a_panel.add_widget(Label(text="[b]Р А З Л О М[/b]", markup=True, font_size=dp(13),
                                 color=COL_RED, halign="right", text_size=(dp(400), None),
                                 size_hint_y=None, height=dp(20)))
        a_panel.add_widget(self.ai_pips)
        top.add_widget(a_panel)

        right = BoxLayout(orientation="vertical", size_hint_x=0.12, spacing=dp(6))
        quit_btn = Button(text="✕ В МЕНЮ", font_size=dp(12),
                          background_normal="", background_color=(0.2, 0.16, 0.16, 1),
                          color=COL_TEXT)
        quit_btn.bind(on_release=lambda *_: self.app.show_menu())
        self.diff_chip = Label(text="", font_size=dp(10), color=COL_MUTED)
        right.add_widget(quit_btn)
        right.add_widget(self.diff_chip)
        top.add_widget(right)
        vbox.add_widget(top)

        # врата на столе
        self.gates_row = BoxLayout(orientation="horizontal", spacing=dp(12))
        vbox.add_widget(self.gates_row)

        # лог
        self.log_label = Label(text="", font_size=dp(10), color=COL_MUTED,
                               halign="left", valign="top", size_hint_y=None, height=dp(56),
                               text_size=(dp(1000), dp(56)))
        vbox.add_widget(self.log_label)

        # нижняя полоса: команда игрока
        bottom = BoxLayout(orientation="horizontal", spacing=dp(10), size_hint_y=None, height=dp(215))
        team_panel = Panel(orientation="vertical", size_hint_x=0.78)
        team_panel.add_widget(Label(text="В А Ш А   К О М А Н Д А", font_size=dp(11),
                                    color=COL_MUTED, halign="left", text_size=(dp(300), None),
                                    size_hint_y=None, height=dp(16)))
        self.team_scroll = ScrollView(do_scroll_y=False, do_scroll_x=True, bar_width=dp(6))
        self.team_box = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_x=None,
                                  height=dp(168))
        self.team_box.bind(minimum_width=self.team_box.setter("width"))
        self.team_scroll.add_widget(self.team_box)
        team_panel.add_widget(self.team_scroll)
        bottom.add_widget(team_panel)

        side = BoxLayout(orientation="vertical", size_hint_x=0.22, spacing=dp(8))
        self.hint_panel = Panel(orientation="vertical")
        self.hint_label = Label(text="Тап по Бакугану — выбрать,\nзатем тап по синей ячейке врат",
                                font_size=dp(11), color=COL_MUTED, halign="center")
        self.hint_label.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        self.hint_panel.add_widget(self.hint_label)
        side.add_widget(self.hint_panel)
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
        self.result_title = Label(text="", markup=True, font_size=dp(23), bold=True,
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

    def _set_pips(self, container, count, side):
        container.clear_widgets()
        for i in range(3):
            container.add_widget(GatePip(i < count, side))

    # ---------- жизненный цикл игры ----------
    def new_game(self, difficulty):
        if self.engine:
            self.engine.close()
        self.engine = bridge.Engine(difficulty=difficulty, seed=0)
        self.selected_battler = None
        self.log_lines.clear()
        for ev in self.engine.poll_events():
            self._push_log(ev["msg"])
        self.difficulty = difficulty
        self.diff_chip.text = f"Угроза: {DIFF_NAMES.get(difficulty, difficulty)}"
        self.overlay.opacity = 0
        self.overlay.disabled = True
        self.refresh()

    def refresh(self):
        s = self.engine.state()
        p, ai = s["player"], s["ai"]
        self._set_pips(self.player_pips, p["gates"], "player")
        self._set_pips(self.ai_pips, ai["gates"], "ai")
        self.turn_label.text = f"ХОД {s['turn']}"
        self.phase_label.text = "В А Ш   Х О Д" if s["winner"] == 0 else "М А Т Ч   О К О Н Ч Е Н"
        self._rebuild_gates(s["field"])
        self._rebuild_team(p["remaining"])
        self._refresh_targeting()
        if s["winner"] != 0:
            self._show_game_over(s)

    def _rebuild_gates(self, field):
        self.gates_row.clear_widgets()
        self.gate_widgets = []
        for g in field:
            widget = GateCard(g, self._on_gate_slot_tap)
            self.gate_widgets.append(widget)
            self.gates_row.add_widget(widget)

    def _rebuild_team(self, remaining):
        self.team_box.clear_widgets()
        self.team_widgets = []
        for i, b in enumerate(remaining):
            w = BattlerView(b, "player")
            w.bind(on_release=lambda *_, idx=i: self._on_team_tap(idx))
            self.team_widgets.append(w)
            self.team_box.add_widget(w)

    def _refresh_targeting(self):
        has_selection = self.selected_battler is not None
        for i, w in enumerate(self.team_widgets):
            w.set_selected(has_selection and i == self.selected_battler)
        for gate in self.gate_widgets:
            gate.set_targetable(has_selection)
        if has_selection:
            self.hint_label.text = "Тапните по синей ячейке врат —\nвывести выбранного Бакугана"
        else:
            self.hint_label.text = "Тап по Бакугану — выбрать,\nзатем тап по синей ячейке врат"

    # ---------- ввод ----------
    def _on_team_tap(self, index):
        if not self.engine or self.overlay_visible():
            return
        self.selected_battler = None if self.selected_battler == index else index
        self._refresh_targeting()

    def _on_gate_slot_tap(self, slot):
        if not self.engine or self.overlay_visible():
            return
        if slot.side != "player":
            self._push_log("Ячейка Разлома — не ваша")
            return
        if self.selected_battler is None:
            self._push_log("Сначала выберите Бакугана внизу")
            return
        ok = self.engine.deploy(self.selected_battler, slot.gate_index)
        if not ok:
            self._push_log("Нельзя вывести сюда: ячейка занята")
        self.selected_battler = None
        for ev in self.engine.poll_events():
            self._push_log(ev["msg"])
        self.refresh()

    # ---------- игра окончена ----------
    def overlay_visible(self):
        return not self.overlay.disabled

    def _show_game_over(self, s):
        w = s["winner"]
        if w == 1:
            self.result_title.text = "ФОНД ЗАБРАЛ ВРАТА"
            self.result_title.color = COL_GREEN
        elif w == 2:
            self.result_title.text = "РАЗЛОМ ЗАБРАЛ ВРАТА"
            self.result_title.color = COL_RED
        else:
            self.result_title.text = "ВРАТА ПОДЕЛЕНЫ ПОРОВНУ"
            self.result_title.color = COL_YELLOW
        p, ai = s["player"], s["ai"]
        self.result_stats.text = (
            f"Ходов: {s['turn']}\n"
            f"Врата: Фонд {p['gates']} · Разлом {ai['gates']}\n"
            f"Сражено Бакуганов: {p['usedCount']}"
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

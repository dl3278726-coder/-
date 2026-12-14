"""Арена десяти зон — карточная стратегия на Kivy.

Запуск на компьютере:  python main.py
Сборка APK:            см. README.md, раздел «Android»
"""
from __future__ import annotations

import sys

try:
    from kivy.config import Config
    from kivy.utils import platform
except ImportError:  # pragma: no cover
    print(
        "Kivy не установлен.\n"
        "Установите зависимости:  pip install -r requirements.txt\n"
        "Затем запустите:         python main.py",
        file=sys.stderr,
    )
    raise SystemExit(1) from None

MOBILE = platform in ("android", "ios")

# Настройки окна — до создания Window и только на настольных системах.
if not MOBILE:
    Config.set("graphics", "width", "1400")
    Config.set("graphics", "height", "900")
    Config.set("graphics", "resizable", "1")
    Config.set("graphics", "minimum_width", "1120")
    Config.set("graphics", "minimum_height", "760")
    Config.set("input", "mouse", "mouse,multitouch_on_demand")
    Config.set("kivy", "exit_on_escape", "0")

from kivy.app import App  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.metrics import Metrics, dp  # noqa: E402
from kivy.uix.floatlayout import FloatLayout  # noqa: E402
from kivy.uix.screenmanager import FadeTransition, ScreenManager  # noqa: E402


def fit_mobile_metrics() -> None:
    """Умещает интерфейс 1120×800 dp на экран телефона.

    Раскладка рассчитана на 800 dp по высоте. Если экран меньше, плотность
    уменьшается — поле, рука и панель целиком помещаются, а шрифты слегка
    увеличиваются. Вызывается до импорта `ui`, чтобы все dp()-размеры
    (включая значения по умолчанию у виджетов) считались уже с новой
    плотностью.
    """
    width, height = Window.size
    if width <= 0 or height <= 0:
        width, height = Window.system_size
    if width > 0 and height > 0:
        target = min(width / 1120.0, height / 800.0)
        if 0 < target < Metrics.density:
            Metrics.density = target
            Metrics.fontscale = max(Metrics.fontscale, 1.25)
            return
    # Размер окна ещё неизвестен — берём безопасное значение для телефона.
    if Metrics.density > 1.5:
        Metrics.density = 1.5
        Metrics.fontscale = max(Metrics.fontscale, 1.25)


if MOBILE:
    fit_mobile_metrics()

from ui.screens import GameScreen, MenuScreen  # noqa: E402


class ArenaApp(App):
    """Точка входа приложения."""

    title = "Арена десяти зон"

    def build(self):
        self.mobile = MOBILE
        Window.clearcolor = (0.016, 0.020, 0.043, 1)

        self.root_widget = FloatLayout()
        self.sm = ScreenManager(transition=FadeTransition(duration=0.22))
        self.sm.size_hint = (1, 1)

        self.menu_screen = MenuScreen(self)
        self.game_screen = GameScreen(self)
        self.sm.add_widget(self.menu_screen)
        self.sm.add_widget(self.game_screen)
        self.root_widget.add_widget(self.sm)

        Window.bind(on_key_down=self._on_key_down)
        return self.root_widget

    # ------------------------------------------------------------------
    def on_pause(self):  # Android: не выгружать приложение из памяти
        return True

    def on_resume(self):
        pass

    # ------------------------------------------------------------------
    def start_game(self) -> None:
        self.game_screen.new_game()
        self.sm.current = "game"

    def show_menu(self) -> None:
        self.game_screen.stop_timers()
        self.sm.current = "menu"

    def _on_key_down(self, _window, key, _scancode, _codepoint, modifiers):
        if self.sm.current != "game":
            return False
        if key == 27:  # Esc / кнопка «назад» на Android
            return self.game_screen.on_escape()
        if key in (13, 32) and not any(mod in ("ctrl", "alt") for mod in modifiers):
            return self.game_screen.on_space()
        return False


def main() -> None:
    if not MOBILE:
        Window.minimum_width = int(dp(1120))
        Window.minimum_height = int(dp(760))
    ArenaApp().run()


if __name__ == "__main__":
    main()

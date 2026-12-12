"""BEASTCORE desktop entry point. Run `python main.py` with a C++17 compiler installed."""
import json
from pathlib import Path

from kivy.config import Config

Config.set('graphics', 'width', '1280')
Config.set('graphics', 'height', '720')
Config.set('graphics', 'multisamples', '4')
Config.set('graphics', 'maxfps', '60')
Config.set('input', 'mouse', 'mouse,disable_multitouch')
Config.set('kivy', 'exit_on_escape', '0')

from kivy.app import App
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.window import Window
from kivy.graphics import Callback
from kivy.logger import Logger
from kivy.uix.widget import Widget

from engine import ASSETS, SOUNDS, Renderer, load_game


class Arena(Widget):
    def __init__(self, preferences, wins, **kwargs):
        super().__init__(**kwargs)
        self.game = load_game(preferences, wins)
        self.game.window_state(1, bool(Window.fullscreen))
        self.renderer = Renderer(self.game)
        self.sounds = [SoundLoader.load(str(ASSETS / 'sfx' / f'{name}.wav')) for name in SOUNDS]
        self.settings = dict(prefs=preferences, wins=wins)
        self.touch = None
        self.keys = set()
        self.cursor = 0
        self.elapsed = 0
        with self.canvas:
            Callback(self.render, reset_context=True)
        Window.bind(mouse_pos=self.mouse, on_key_down=self.key_down, on_key_up=self.key_up,
                    focus=self.focus_changed, fullscreen=self.window_changed)
        Clock.schedule_interval(self.tick, 0)

    def tick(self, dt):
        self.elapsed += dt
        self.canvas.ask_update()

    def render(self, *_):
        w, h = map(int, Window.size)
        if w < 1 or h < 1:
            return
        frame = self.renderer.draw(self.elapsed, w, h)
        self.elapsed = 0
        for i, sound in enumerate(self.sounds):
            if sound and frame.sounds & (1 << i):
                sound.stop()
                sound.play()
        self.settings.update(prefs=frame.preferences, wins=frame.wins)
        if frame.cursor != self.cursor:
            self.cursor = frame.cursor
            Window.set_system_cursor(('arrow', 'hand', 'hand', 'crosshair')[self.cursor])

    def window_changed(self, _, fullscreen):
        self.game.window_state(1, bool(fullscreen))

    def handle(self, command):
        if command == 1:
            Window.fullscreen = False if Window.fullscreen else 'auto'
        return True

    def focus_changed(self, _, focused):
        if not focused:
            self.keys.clear()
            self.touch = None
            self.game.key(0)

    def pointer(self, event, pos):
        if not self.width or not self.height:
            return False
        return self.handle(self.game.pointer(event, pos[0] / self.width, 1 - pos[1] / self.height))

    def mouse(self, _, pos):
        if self.touch is None:
            self.pointer(0, pos)

    def on_touch_down(self, touch):
        if self.touch is not None or getattr(touch, 'button', 'left') not in ('left', None):
            return False
        self.touch = touch.uid
        return self.pointer(1, touch.pos)

    def on_touch_move(self, touch):
        if self.touch == touch.uid:
            return self.pointer(0, touch.pos)

    def on_touch_up(self, touch):
        if self.touch == touch.uid:
            self.touch = None
            return self.pointer(2, touch.pos)

    def key_down(self, window, key, scancode, text, modifiers):
        if key in self.keys:
            return True
        self.keys.add(key)
        # SDL's physical scancodes keep shortcuts usable on a Russian layout.
        shortcuts = {4: 65, 7: 68, 9: 70, 11: 72, 16: 77, 19: 80}
        code = shortcuts.get(scancode, {276: 37, 275: 39}.get(key, key))
        return self.handle(self.game.key(code))

    def key_up(self, window, key, *args):
        self.keys.discard(key)
        return True


class BeastcoreApp(App):
    title = 'BEASTCORE — Арена стихий'

    def build(self):
        self.save_file = None
        try:
            self.save_file = Path(self.user_data_dir) / 'settings.json'
            saved = json.loads(self.save_file.read_text())
            prefs, wins = int(saved['prefs']), int(saved['wins'])
        except (OSError, ValueError, TypeError, KeyError):
            prefs, wins = 4, 0
        return Arena(prefs, wins)

    def on_stop(self):
        if self.root and self.save_file:
            try:
                self.save_file.write_text(json.dumps(self.root.settings))
            except OSError as err:
                Logger.warning(f'BEASTCORE: {err}')


if __name__ == '__main__':
    BeastcoreApp().run()

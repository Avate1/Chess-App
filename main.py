from kivy.config import Config

Config.set('graphics', 'resizable', '0')
Config.set('graphics', 'width', '1120')
Config.set('graphics', 'height', '800')
Config.set('input', 'mouse', 'mouse,multitouch_on_demand')  # no red dots on right click

import json
import os
import subprocess
import sys

from kivy.core.window import Window
from kivy.lang import Builder
from kivy.properties import (BooleanProperty, DictProperty, ListProperty, StringProperty)
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex as hex_color
from kivymd.app import MDApp
from kivymd.uix.behaviors import HoverBehavior
from kivymd.uix.snackbar import Snackbar

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BASE_DIR, 'settings.json')
STATS_FILE = os.path.join(BASE_DIR, 'stats.txt')

ACCENTS = {
    'Orange': '#FF9800',
    'Red': '#E5484D',
    'Teal': '#12A594',
    'Blue': '#3E7BFA',
    'Purple': '#8E4EC6',
}

PALETTES = {
    # name: (background, hero panel, card, card hover, text, muted text, toggle track)
    'dark': ('#1E2026', '#16181D', '#2A2D35', '#353944', '#ECECF0', '#9A9EAA', '#4A4E5A'),
    'light': ('#F3F4F7', '#E6E8EE', '#FFFFFF', '#E9EBF1', '#1E2026', '#6B7080', '#C9CCD4'),
}


# ----------------------------------------------------------------------
# custom widgets (their look is defined in Login.kv)
# ----------------------------------------------------------------------

class MenuButton(ButtonBehavior, HoverBehavior, BoxLayout):
    """Card-style button with an icon, a title and an optional description."""
    text = StringProperty('')
    sub = StringProperty('')
    icon = StringProperty('')
    primary = BooleanProperty(False)
    selected = BooleanProperty(False)


class Toggle(ButtonBehavior, Widget):
    """On/off switch."""
    active = BooleanProperty(False)

    def on_release(self):
        self.active = not self.active


class Swatch(ButtonBehavior, HoverBehavior, Widget):
    """Round colour button for choosing the accent colour."""
    name = StringProperty('')
    swatch_color = ListProperty([1, 1, 1, 1])


# ----------------------------------------------------------------------
# screens
# ----------------------------------------------------------------------

class Menu(Screen):
    pass


class Setting(Screen):
    pass


class Play(Screen):
    pass


class Profile(Screen):
    pass


class Account(Screen):
    def on_pre_enter(self, *args):
        self.ids.name_input.text = MDApp.get_running_app().player_name


class Stats(Screen):
    pass


class WindowManager(ScreenManager):
    pass


# ----------------------------------------------------------------------
# app
# ----------------------------------------------------------------------

class MainApp(MDApp):
    muted = BooleanProperty(False)
    dark = BooleanProperty(True)
    accent_name = StringProperty('Orange')
    player_name = StringProperty('Player')
    play_as = StringProperty('white')
    stats = DictProperty({})

    # colours used by Login.kv (updated by apply_palette)
    bg_color = ListProperty([0, 0, 0, 1])
    hero_color = ListProperty([0, 0, 0, 1])
    surface_color = ListProperty([0, 0, 0, 1])
    hover_color = ListProperty([0, 0, 0, 1])
    text_color = ListProperty([1, 1, 1, 1])
    muted_color = ListProperty([1, 1, 1, 1])
    track_color = ListProperty([1, 1, 1, 1])
    accent_color = ListProperty([1, 1, 1, 1])

    accents = ACCENTS

    @staticmethod
    def hex_rgba(value):
        return hex_color(value)

    def build(self):
        self.title = 'Castle Creeper'
        Window.size = (1120, 800)
        self.load_settings()
        self.load_stats()
        self.apply_palette()
        return Builder.load_file(os.path.join(BASE_DIR, 'Login.kv'))

    # ---------------- appearance ----------------

    def apply_palette(self):
        palette = PALETTES['dark' if self.dark else 'light']
        (self.bg_color, self.hero_color, self.surface_color, self.hover_color,
         self.text_color, self.muted_color, self.track_color) = [hex_color(c) for c in palette]
        self.accent_color = hex_color(ACCENTS.get(self.accent_name, ACCENTS['Orange']))
        self.theme_cls.theme_style = 'Dark' if self.dark else 'Light'
        self.theme_cls.primary_palette = 'Orange'
        Window.clearcolor = self.bg_color

    def set_dark(self, value):
        if value != self.dark:
            self.dark = value
            self.apply_palette()
            self.save_settings()

    def set_accent(self, name):
        self.accent_name = name
        self.apply_palette()
        self.save_settings()

    def set_sound(self, on):
        self.muted = not on
        self.save_settings()

    # ---------------- navigation ----------------

    def go(self, screen):
        self.load_stats()
        self.root.current = screen

    def set_side(self, side):
        self.play_as = side
        self.save_settings()

    def open(self, level=None):
        """Launch the pygame chess board as its own process using the same Python.
        level=None means two player, otherwise play against the computer."""
        args = [sys.executable, os.path.join(BASE_DIR, 'ChessEngine.py'),
                '--accent', ACCENTS[self.accent_name], '--name', self.player_name]
        if level is not None:
            computer = 'black' if self.play_as == 'white' else 'white'
            args += ['--ai', computer, '--level', level]
            message = f'Starting a game vs the computer ({level.capitalize()})...'
        else:
            message = 'Starting a two player game...'
        if self.muted:
            args.append('--mute')
        if not self.dark:
            args.append('--light')
        subprocess.Popen(args, cwd=BASE_DIR)
        Snackbar(text=message, bg_color=self.surface_color, snackbar_x='16dp', snackbar_y='16dp',
                 size_hint_x=0.5).open()

    # ---------------- account ----------------

    def save_name(self, name):
        name = name.strip()[:20]
        self.player_name = name or 'Player'
        self.save_settings()
        self.go('Profile')

    # ---------------- saving / loading ----------------

    def load_settings(self):
        try:
            with open(SETTINGS_FILE) as f:
                data = json.load(f)
        except (OSError, ValueError):
            return
        self.muted = bool(data.get('muted', self.muted))
        self.dark = bool(data.get('dark', self.dark))
        if data.get('accent') in ACCENTS:
            self.accent_name = data['accent']
        self.player_name = str(data.get('name', self.player_name)) or 'Player'
        if data.get('play_as') in ('white', 'black'):
            self.play_as = data['play_as']

    def save_settings(self):
        data = {'muted': self.muted, 'dark': self.dark, 'accent': self.accent_name,
                'name': self.player_name, 'play_as': self.play_as}
        try:
            with open(SETTINGS_FILE, 'w') as f:
                json.dump(data, f, indent=2)
        except OSError:
            pass

    @staticmethod
    def read_stats():
        stats = {'white': 0, 'black': 0, 'draw': 0, 'player_wins': 0, 'computer_wins': 0}
        try:
            with open(STATS_FILE) as f:
                for line in f:
                    key, value = line.strip().split('=')
                    stats[key] = int(value)
        except (OSError, ValueError):
            pass
        return stats

    def load_stats(self):
        s = self.read_stats()
        s['games'] = s['white'] + s['black'] + s['draw']
        vs = s['player_wins'] + s['computer_wins']
        s['win_rate'] = f"{round(100 * s['player_wins'] / vs)}%" if vs else '-'
        self.stats = s

    def reset_stats(self):
        try:
            os.remove(STATS_FILE)
        except OSError:
            pass
        self.load_stats()


if __name__ == '__main__':
    MainApp().run()

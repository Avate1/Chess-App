from kivy.config import Config

Config.set('graphics', 'resizable', '0')
Config.set('graphics', 'width', '800')
Config.set('graphics', 'height', '800')

import os
import subprocess
import sys

from kivymd.app import MDApp
from kivy.core.window import Window
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.lang import Builder

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Menu(Screen):
    pass


class Setting(Screen):
    pass


class Play(Screen):
    pass


class Profile(Screen):
    pass


class Account(Screen):
    pass


class Stats(Screen):
    def on_pre_enter(self, *args):
        # refresh the numbers every time the screen is opened
        stats = MainApp.read_stats()
        self.ids.white_wins.text = f"White wins: {stats['white']}"
        self.ids.black_wins.text = f"Black wins: {stats['black']}"
        self.ids.draws.text = f"Draws: {stats['draw']}"
        self.ids.vs_computer.text = f"vs Computer - You {stats['player_wins']} : {stats['computer_wins']} Computer"


class WindowManager(ScreenManager):
    pass


class MainApp(MDApp):
    muted = False
    play_as = "white"

    def build(self):
        Window.size = [800, 800]
        self.theme_cls.theme_style_switch_animation = True
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Orange"
        return Builder.load_file(os.path.join(BASE_DIR, 'Login.kv'))

    def switch_theme_style(self):
        self.theme_cls.primary_palette = (
            "Orange" if self.theme_cls.primary_palette == "Red" else "Red"
        )
        self.theme_cls.theme_style = (
            "Dark" if self.theme_cls.theme_style == "Light" else "Light"
        )

    def toggle_mute(self):
        self.muted = not self.muted
        button = self.root.get_screen("Settings").ids.Mute
        button.text = "Unmute" if self.muted else "Mute"
        button.icon = "volume-high" if self.muted else "volume-mute"

    def toggle_side(self):
        self.play_as = "black" if self.play_as == "white" else "white"
        self.root.get_screen("Play").ids.side.text = f"Playing as: {self.play_as.capitalize()}"

    def open(self, level=None):
        # launch the pygame chess board as its own process using the same Python
        # level=None means two player, otherwise play against the computer
        args = [sys.executable, os.path.join(BASE_DIR, 'ChessEngine.py')]
        if level is not None:
            computer = "black" if self.play_as == "white" else "white"
            args += ["--ai", computer, "--level", level]
        if self.muted:
            args.append('--mute')
        subprocess.Popen(args, cwd=BASE_DIR)

    @staticmethod
    def read_stats():
        stats = {'white': 0, 'black': 0, 'draw': 0, 'player_wins': 0, 'computer_wins': 0}
        try:
            with open(os.path.join(BASE_DIR, 'stats.txt')) as f:
                for line in f:
                    key, value = line.strip().split('=')
                    stats[key] = int(value)
        except (OSError, ValueError):
            pass
        return stats


if __name__ == '__main__':
    MainApp().run()

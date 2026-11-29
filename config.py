import os

from const import ASSETS_DIR
from sound import Sound


class Config:

    def __init__(self, muted=False):
        self.muted = muted
        self.move_sound = Sound(os.path.join(ASSETS_DIR, 'sounds', 'move.wav'))
        self.capture_sound = Sound(os.path.join(ASSETS_DIR, 'sounds', 'capture.wav'))

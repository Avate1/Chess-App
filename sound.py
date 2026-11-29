import pygame


class Sound:

    def __init__(self, path):
        self.path = path
        try:
            self.sound = pygame.mixer.Sound(path)
        except pygame.error:
            self.sound = None  # no audio device - play silently

    def play(self):
        if self.sound is not None:
            self.sound.play()

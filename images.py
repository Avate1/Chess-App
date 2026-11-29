import pygame

_cache = {}


def get_image(path):
    """Loads an image once and reuses it (loading every frame is slow)."""
    if path not in _cache:
        _cache[path] = pygame.image.load(path).convert_alpha()
    return _cache[path]

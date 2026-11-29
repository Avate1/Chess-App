import pygame

_cache = {}


def get_image(path, size=None):
    """Loads an image once and reuses it (loading every frame is slow).
    If size is given the image is scaled to size x size pixels."""
    key = (path, size)
    if key not in _cache:
        img = pygame.image.load(path).convert_alpha()
        if size is not None:
            img = pygame.transform.smoothscale(img, (size, size))
        _cache[key] = img
    return _cache[key]

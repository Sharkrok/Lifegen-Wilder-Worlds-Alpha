import pygame

_images = {}


def load_image(path):


    if path not in _images:
        _images[path] = pygame.image.load(path).convert_alpha()
    return _images[path]

"""Read-only native sprite validation shared by import and optional editors."""
import logging
from contextlib import redirect_stderr
from io import StringIO

def render(cat, life_state=None):
    from scripts.cat.sprites.display_sprites import generate_sprite
    errors = []

    class Capture(logging.Handler):

        def emit(self, record):
            if record.levelno >= logging.ERROR:
                errors.append(record.getMessage())
    logger = logging.getLogger('scripts.cat.sprites.display_sprites')
    capture = Capture()
    handlers, propagate = (logger.handlers, logger.propagate)
    logger.handlers, logger.propagate = ([capture], False)
    try:
        with redirect_stderr(StringIO()):
            surface = generate_sprite(cat, life_state=life_state, disable_sick_sprite=life_state is not None)
    finally:
        logger.handlers, logger.propagate = (handlers, propagate)
    if errors:
        raise ValueError('This combination cannot be rendered with the loaded assets.')
    return surface

def render_all(cat):
    from .age_preview import STAGES
    for stage in STAGES:
        render(cat, stage)
    return render(cat)

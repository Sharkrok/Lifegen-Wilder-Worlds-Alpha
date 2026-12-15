"""Nondestructive view fallbacks for optional palette and marking assets."""
from copy import copy
from functools import wraps


def compatible_renderer(renderer, available_colours, available_markings=None):
    """Render or describe saved optional colours through display-only fallbacks.

    Known modern and cinnamon/fawn colours are adapted; optional markings are omitted
    from the view. The cat and saved appearance remain ready for re-enabling art.
    """
    available = frozenset(available_colours)
    markings = {key: frozenset(values) for key, values in (available_markings or {}).items()}
    pigment_fallbacks = {'CINNAMON': 'CHOCOLATE', 'FAWN': 'LILAC'}

    @wraps(renderer)
    def render(cat, *args, **kwargs):
        replacements = {}
        for key in ('colour', 'tortie_colour'):
            value = getattr(cat.pelt, key, None)
            if value not in available and value in pigment_fallbacks:
                base = pigment_fallbacks[value]
                if base in available:
                    replacements[key] = base
            if isinstance(value, str) and value.endswith('_MODERN') and value not in available:
                base = value.removesuffix('_MODERN')
                if base in available:
                    replacements[key] = base
        for key, supported in markings.items():
            value = getattr(cat.pelt, key, None)
            if value is not None and value not in supported:
                replacements[key] = None
        if not replacements:
            return renderer(cat, *args, **kwargs)
        view = copy(cat)
        view.pelt = copy(cat.pelt)
        for key, value in replacements.items():
            setattr(view.pelt, key, value)
        return renderer(view, *args, **kwargs)
    return render

"""Keep native camp sprite placements inside the actual background."""
from copy import deepcopy
from functools import wraps


def install(owner):
    if getattr(owner, '_ww_core_placement_bounds', False):
        return
    original = owner.choose_cat_positions

    @wraps(original)
    def choose(screen):
        import pygame
        from scripts.ui.scale import ui_scale
        background = screen.game_bgs[screen.active_bg].get_rect()
        prior = screen.layout
        layout = deepcopy(prior)
        excluded = []
        for name, positions in layout.items():
            if not name.endswith(' place'):
                continue
            valid = []
            for position in positions:
                rect = ui_scale(pygame.Rect(tuple(position[0]), (50, 50)))
                if background.contains(rect):
                    valid.append(position)
                else:
                    excluded.append((name, deepcopy(position)))
            layout[name] = valid
        screen.layout = layout
        try:
            result = original(screen)
        finally:
            screen.layout = prior
        # Native paired-seat offsets may extend past an otherwise valid edge
        # seat. Placement is transient UI state, not save chronology or location.
        for cat in screen.cats_in_camp:
            x, y = cat.placement
            cat.placement = (min(750, max(0, x)), min(650, max(0, y)))
            assert background.contains(ui_scale(pygame.Rect(cat.placement, (50, 50))))
        screen._ww_core_excluded_seats = excluded
        return result

    owner.choose_cat_positions = choose
    owner._ww_core_placement_bounds = True

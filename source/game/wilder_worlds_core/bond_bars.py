"""Read the other cat's opinion without making a relationship or rolling a reward."""
from functools import wraps
from html import escape

METRICS = ("like", "respect", "trust", "comfort", "romance")


def values(cat, player):
    if cat is None or player is None or cat is player or getattr(cat, "faded", False):
        return None
    record = cat.relationships.get(player.ID)
    if (record is None or getattr(record, "cat_from", None) is not cat
            or getattr(record, "cat_to", None) is not player):
        return None
    return tuple(getattr(record, key) for key in METRICS)


def delta(current, before):
    if before is None or current is None:
        return ("",) * len(METRICS)
    return tuple(f"{change:+g}" if (change := round(now - old, 4)) else ""
                 for now, old in zip(current, before))


def panel(cat, player, x, y, *, before=None, conversation=False, container=None):
    import pygame
    from scripts.cat_relations.enums import RelType
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.relation_status_fill_bar import UIRelationStatusFillBar
    from scripts.ui.elements.relation_status_scale_bar import UIRelationStatusScaleBar
    from scripts.ui.scale import ui_scale
    from . import feature_ui as ui

    current = values(cat, player)
    if current is None:
        return None
    record = cat.relationships[player.ID]
    width, height = (320, 155) if conversation else (212, 120)
    body = ui.inset(container, (x, y, width, height))
    title = "Feelings toward you"
    if conversation:
        title = escape(ui.fitted(cat.name, 137)) + "’s feelings toward you"
    ui.text(body, (7, 1, width - 10, 27), f"<b>{title}</b>", small=not conversation)
    for i, (key, value, change) in enumerate(zip(METRICS, current, delta(current, before))):
        row = 31 + i * 23 if conversation else 19 + i * 18
        label = ("Dislike" if value < 0 else "Like") if key == "like" else key.capitalize()
        ui.text(body, (7, row, 62, 26), label, small=True)
        rect = ui_scale(pygame.Rect(68, row + 7, 152 if conversation else 96, 12))
        if key == "romance":
            UIRelationStatusFillBar(rect, value, manager=MANAGER, container=body)
        else:
            _, tier = record.get_rel_type_attributes(RelType(key))
            bar = UIRelationStatusScaleBar(rect, tier, scale_position=value, manager=MANAGER, container=body)
            bar.pointer.set_relative_position((rect.x + bar.pointer.relative_rect.x, rect.y))
        amount = f"<b>{change}</b>" if change and not conversation else f"{value:g}"
        ui.text(body, (224 if conversation else 161, row, 48, 26), amount, centered=True, small=True)
        if change and conversation:
            ui.text(body, (270, row, 48, 26), f"<b>{change}</b>", centered=True, small=True)
    return body


def capture_action(cls, game):
    # Both the profile and camp begin their conversation with this action.
    original = cls.affect_relationship

    @wraps(original)
    def start(screen, *args, **kwargs):
        cat, player = screen.the_cat, game.clan.your_cat
        before = values(cat, player)
        result = original(screen, *args, **kwargs)
        game._ww_talk_start = (cat, player, before)
        return result

    cls.affect_relationship = start


def install_talk(cls, game):
    from scripts.game_structure.game.switches import Switch, switch_get_value

    enter, use, leave = cls.screen_switches, cls.on_use, cls.exit_screen

    @wraps(enter)
    def begin(screen, *args, **kwargs):
        cat = game.clan.your_cat.fetch_cat(switch_get_value(Switch.cat))
        player = game.clan.your_cat
        opening = getattr(game, "_ww_talk_start", None)
        game._ww_talk_start = None
        if not kwargs.get("resume"):
            screen._ww_bond_before = (opening[2] if opening and opening[:2] == (cat, player)
                                      else values(cat, player))
        screen._ww_bond_current = None
        result = enter(screen, *args, **kwargs)
        refresh(screen)
        return result

    def refresh(screen):
        player, cat = game.clan.your_cat, screen.the_cat
        current = values(cat, player)
        if screen._ww_bond_current == current:
            return
        clear(screen)
        screen._ww_bond_current = current
        screen._ww_bond_panel = panel(cat, player, 25, 69, before=screen._ww_bond_before, conversation=True)

    def clear(screen):
        old = getattr(screen, "_ww_bond_panel", None)
        if old is not None:
            old.kill()
            screen._ww_bond_panel = None

    @wraps(use)
    def update(screen, *args, **kwargs):
        result = use(screen, *args, **kwargs)
        refresh(screen)
        return result

    @wraps(leave)
    def exit_screen(screen, *args, **kwargs):
        clear(screen)
        return leave(screen, *args, **kwargs)

    cls.screen_switches, cls.on_use, cls.exit_screen = begin, update, exit_screen

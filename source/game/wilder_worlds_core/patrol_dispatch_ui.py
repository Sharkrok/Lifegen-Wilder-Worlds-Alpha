from functools import wraps

from . import patrol_dispatch as dispatch
from .hearing_jurisdiction import current_group


def clan_selection(owner, game):
    player = getattr(game.clan, "your_cat", None)
    return (
        player is not None
        and owner.all_cats.get(player.ID) is player
        and current_group(player, game.clan) is not None
    )


def pool(owner, game, kind, slots):
    if not clan_selection(owner, game) or getattr(
        game, "_ww_weekly_turn_processing", False
    ):
        return []
    player = game.clan.your_cat
    group = current_group(player, game.clan)
    result = []
    for cat in owner.all_cats.values():
        if (
            cat.dead
            or getattr(cat, "faded", False)
            or not cat.in_camp
            or cat.not_working()
            or cat.moons < (14 if kind == "date" else 6)
            or current_group(cat, game.clan) != group
            or dispatch.activity_spent(cat, game, kind)
        ):
            continue
        if cat is player and ("4" if kind == "date" else "3") in slots:
            continue
        if kind == "df" and (cat.history.beginning or {}).get("brook_soul_lost"):
            continue
        result.append(cat)
    return result


def date_pair(first, second, player):
    if first is second:
        return False
    if first is player:
        return second.is_dateable(first)
    if second is player:
        return first.is_dateable(second)
    return first.is_dateable(second) and second.is_dateable(first)


def populate(screen, owner, game, kind, slots):
    party = screen.current_patrol
    player = game.clan.your_cat
    if player in party:
        party[:] = [player, *(cat for cat in party if cat is not player)]
    elif kind == "df" and any(cat.joined_df for cat in party):
        first = next(cat for cat in party if cat.joined_df)
        party[:] = [first, *(cat for cat in party if cat is not first)]
    available = pool(owner, game, kind, slots)
    candidates = []
    for cat in available:
        if cat in party:
            continue
        if kind == "date":
            if party:
                if not date_pair(party[0], cat, player):
                    continue
            elif not any(date_pair(cat, other, player) for other in available):
                continue
        elif not party or not party[0].joined_df:
            if not cat.joined_df:
                continue
        elif cat is player:
            continue
        candidates.append(cat)
    screen.able_cats = candidates
    if screen.selected_cat not in party and screen.selected_cat not in candidates:
        screen.selected_cat = None
        screen.update_selected_cat()


def maximum(screen, game, native):
    return native if game.clan.your_cat in screen.current_patrol else 2


def player_spent(screen, game, slot, slots):
    return game.clan.your_cat in screen.current_patrol and slot in slots


def ready(screen, owner, game, kind, slots):
    party = screen.current_patrol
    if not party or kind == "date" and len(party) < 2:
        return False
    player = game.clan.your_cat
    available = pool(owner, game, kind, slots)
    if any(cat not in available for cat in party):
        return False
    if player not in party:
        try:
            dispatch.preview(game, owner, party, kind)
        except ValueError:
            return False
        return True
    if not party or party[0] is not player:
        return False
    if kind == "date":
        return 2 <= len(party) <= 3 and all(
            date_pair(player, cat, player) for cat in party[1:]
        )
    return 1 <= len(party) <= 2 and player.joined_df


def install_screen(screen_class):
    if screen_class.__dict__.get("_ww_dispatch_selection_installed", False):
        return
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    from scripts.game_structure.game.switches import Switch, switch_get_value

    original_update = screen_class.update_button

    @wraps(original_update)
    def update(screen):
        result = original_update(screen)
        if screen.patrol_stage != "choose_cats" or not clan_selection(Cat, game):
            return result
        kind = switch_get_value(Switch.patrol_category)
        slots = switch_get_value(Switch.patrolled)
        for key, category in (("date_icon", "date"), ("df_icon", "df")):
            candidates = pool(Cat, game, category, slots)
            available = (
                any(
                    date_pair(a, b, game.clan.your_cat)
                    for a in candidates
                    for b in candidates
                )
                if category == "date"
                else game.clan.your_cat.joined_df and any(cat.joined_df for cat in candidates)
            )
            button = screen.elements[key]
            button.enable() if available and kind != category else button.disable()
        if kind in ("date", "df"):
            if not ready(screen, Cat, game, kind, slots):
                screen.elements["patrol_start"].disable()
            if (
                screen.selected_cat not in screen.current_patrol
                and screen.selected_cat not in screen.able_cats
            ):
                screen.elements["add_remove_cat"].disable()
        return result

    original_run = screen_class.run_patrol_start

    @wraps(original_run)
    def run(screen):
        kind = switch_get_value(Switch.patrol_category)
        cats = tuple(screen.current_patrol)
        if kind in ("date", "df") and game.clan.your_cat not in cats:
            try:
                if getattr(screen.patrol_obj, dispatch.BINDING, None) is None:
                    dispatch.bind(screen.patrol_obj, game, Cat, cats, kind)
                else:
                    dispatch.prepare(screen.patrol_obj, game, cats)
            except ValueError as error:
                screen._ww_destination_error = str(error)
                screen.display_text = None
                return
        return original_run(screen)

    screen_class.update_button, screen_class.run_patrol_start = update, run
    screen_class._ww_dispatch_selection_installed = True
    from .patrol_authority_ui import install_screen as install_authority

    install_authority(screen_class, Cat, game)

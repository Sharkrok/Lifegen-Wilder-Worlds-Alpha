from copy import deepcopy

from integration.quarter_moon.clock import Calendar

KEY = "brook_manual_romance"
CAST_KEY = "ww_player_crush_ids"
NAMED_SCENES = frozenset("crush" + str(number) for number in range(91, 105))


def living(cat, registry):
    return (
        cat is not None
        and registry.get(str(cat.ID)) is cat
        and not cat.dead
        and not cat.faded
    )


def mark(game, registry, target, source):
    player = game.clan.your_cat
    if (
        source not in ("manual_flirt", "accepted_date")
        or target is player
        or not living(player, registry)
        or not living(target, registry)
    ):
        return
    player.history.beginning = player.history.beginning or {}
    player.history.beginning.setdefault(KEY, {})[str(target.ID)] = dict(
        source=source,
        moon=game.clan.age,
        ww_tick=Calendar.load(
            game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
        ).tick,
        accepted=True if source == "accepted_date" else None,
        target_name=str(target.name),
    )


def selected(player, registry):

    history = player.history.beginning or {}
    if not isinstance(history, dict):
        return []
    identifiers = set()
    choices = history.get(KEY)
    for identifier, row in choices.items() if isinstance(choices, dict) else ():
        if isinstance(row, dict) and (
            row.get("source") == "manual_flirt"
            or row.get("source") == "accepted_date"
            and row.get("accepted") is not False
        ):
            identifiers.add(str(identifier))
    courtship = history.get("ww_age_courtship")
    for row in courtship.values() if isinstance(courtship, dict) else ():
        if isinstance(row, dict) and str(row.get("actor")) == str(player.ID):
            identifiers.add(str(row.get("target")))
    events = history.get("brook_life_events")
    for row in events if isinstance(events, (list, tuple)) else ():
        if not isinstance(row, dict):
            continue
        involved = row.get("involved", ())
        if (
            row.get("kind") == "Flirt"
            and isinstance(involved, (list, tuple))
            and len(involved) >= 2
            and str(involved[0]) == str(player.ID)
        ):
            identifiers.add(str(involved[1]))
    return sorted(
        identifier
        for identifier in identifiers
        if identifier != str(player.ID) and living(registry.get(identifier), registry)
    )


def prepare(key, event, game, owner, resource_dir):

    if resource_dir != "events/lifegen_events/moon_events/living/":
        return event
    unnamed = key == "stable96" and str(game.clan.your_cat.status.rank) == "apprentice"
    if key not in NAMED_SCENES and not unnamed:
        return event
    identifiers = selected(game.clan.your_cat, owner.all_cats)
    if not identifiers:
        return None
    if unnamed:
        return event
    revised = deepcopy(event)
    revised["cats"]["r_c:0"][CAST_KEY] = identifiers
    return revised


def cat_allowed(cat, block):
    return CAST_KEY not in block or str(cat.ID) in block[CAST_KEY]


def date_resolved(patrol, game, owner, success, category, antagonize):

    player = game.clan.your_cat
    if (
        success is not True
        or category != "date"
        or antagonize
        or len(patrol.patrol_cats) != 2
        or player not in patrol.patrol_cats
    ):
        return
    target = next(cat for cat in patrol.patrol_cats if cat is not player)
    if patrol.random_cat is target:
        mark(game, owner.all_cats, target, "accepted_date")

from functools import wraps


def discard_cause(game, cause):

    game.dead_cats_to_grieve[:] = [
        cat for cat in game.dead_cats_to_grieve if cat is not cause
    ]
    for identifier, rows in list(game.clan.grief_strings.items()):
        kept = [
            row
            for row in rows
            if not (
                isinstance(row, (tuple, list))
                and len(row) == 3
                and isinstance(row[1], (tuple, list))
                and len(row[1]) == 2
                and str(row[1][0]) == str(cause.ID)
            )
        ]
        if kept:
            rows[:] = kept
        else:
            del game.clan.grief_strings[identifier]


def install_cat(owner, game):
    from wilder_worlds_core.afterlife_notices import install_cats

    install_cats(owner, game)
    if owner.__dict__.get("_ww_revival_grief_queue", False):
        return
    native = owner.revive

    @wraps(native)
    def revive(cat, *args, **kwargs):
        was_dead = cat.dead
        result = native(cat, *args, **kwargs)
        if was_dead and not cat.dead and getattr(game, "clan", None):
            discard_cause(game, cat)
        return result

    owner.revive = revive
    owner._ww_revival_grief_queue = True


def prepare(game, owner):
    from wilder_worlds_core.afterlife_notices import local_death

    registry = owner.all_cats

    def current(cat):
        return cat is not None and registry.get(str(getattr(cat, "ID", None))) is cat

    deaths = []
    seen = set()
    for cat in game.dead_cats_to_grieve:
        if (
            not current(cat)
            or not cat.dead
            or cat.dead_for > 1
            or cat.ID in seen
            or not local_death(cat, game)
        ):
            continue
        deaths.append(cat)
        seen.add(cat.ID)
    reactions = {}
    for identifier, rows in game.clan.grief_strings.items():
        recipient = registry.get(str(identifier))
        if (
            not current(recipient)
            or recipient.dead
            or not recipient.status.alive_in_your_cat_group
        ):
            continue
        kept = []
        for row in rows:
            if (
                not isinstance(row, (tuple, list))
                or len(row) != 3
                or not isinstance(row[1], (tuple, list))
                or len(row[1]) != 2
            ):
                raise ValueError("The pending native grief reaction needs review")
            cause = registry.get(str(row[1][0]))
            if str(row[1][1]) != str(recipient.ID):
                raise ValueError("The pending native grief recipient changed")
            if current(cause) and cause.dead:
                kept.append(row)
        if kept:
            reactions[identifier] = kept

    game.dead_cats_to_grieve[:] = deaths
    for identifier in list(game.clan.grief_strings):
        if identifier in reactions:
            game.clan.grief_strings[identifier][:] = reactions[identifier]
        else:
            del game.clan.grief_strings[identifier]

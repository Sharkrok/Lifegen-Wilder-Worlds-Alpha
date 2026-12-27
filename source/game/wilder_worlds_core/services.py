def rank(cat):
    return str(getattr(cat.status.rank, "value", cat.status.rank))


def patrol_supporting_cats(cast):

    aliases = (key for key in cast if key.startswith("r_c:"))
    return [cast[key] for key in sorted(aliases, key=lambda key: int(key[4:]))]


def history_beginning(cat):
    if cat.history.beginning is None:
        cat.history.beginning = {}
    return cat.history.beginning


def skill_paths(cat):
    skills = getattr(cat, "skills", None)
    return {
        str(getattr(getattr(skill, "path", None), "name", "")).upper()
        for skill in (
            getattr(skills, "primary", None),
            getattr(skills, "secondary", None),
        )
        if skill
    }


def foreign_population(
    actor, clan, role, count, owner, game, rng, preferred=(), *, transaction=None
):

    from .foreign_population_native import pick

    return pick(
        actor, clan, role, count, owner, game, rng, preferred, transaction=transaction
    )


def optional_callback(game, name):

    callbacks = getattr(game, "_ww_optional_callbacks", {})
    if not isinstance(callbacks, dict):
        raise ValueError("Optional feature callbacks require a mapping")
    callback = callbacks.get(name)
    if callback is not None and not callable(callback):
        raise ValueError("Optional feature callback must be callable: " + name)
    if name == "native.camp.away_on_journey":
        providers = [
            value
            for key, value in callbacks.items()
            if key.startswith("native.camp.absence.")
        ]
        if not all(callable(value) for value in providers):
            raise ValueError("Camp absence providers must be callable")
        if providers:
            checks = ([callback] if callback is not None else []) + providers
            return lambda cat: any(check(cat) for check in checks)
    return callback


def physically_in_camp(game, cat):
    """A duty on the schedule does not mean the patrol has left camp."""
    presence = optional_callback(game, "native.camp.physical-presence")
    if presence is not None:
        return presence()(cat)
    away = optional_callback(game, "native.camp.away_on_journey")
    return bool(cat.in_camp) and not (away and away(cat))


def register_optional_callbacks(game, callbacks):

    current = getattr(game, "_ww_optional_callbacks", {})
    if not isinstance(current, dict) or not isinstance(callbacks, dict):
        raise ValueError("Optional feature callbacks require mappings")
    for name, callback in callbacks.items():
        if not isinstance(name, str) or not name or not callable(callback):
            raise ValueError("Optional feature callback needs a name and callable")
        if name in current and current[name] is not callback:
            raise ValueError("Optional feature callback is already registered: " + name)
    game._ww_optional_callbacks = {**current, **callbacks}


def health_visible(game, patient, cats):
    callback = optional_callback(game, "native.health.visible")
    return callback(game, patient, cats) if callback is not None else True


def retain_health(game, patient, event_start, herb_start):
    callback = optional_callback(game, "native.health.retain")
    if callback is None:
        raise RuntimeError("Unobserved health needs its registered feature recorder")
    return callback(game, patient, event_start, herb_start)


gv_rank = pp_rank = rank
gv_history = pp_history = history_beginning
pp_skill = skill_paths

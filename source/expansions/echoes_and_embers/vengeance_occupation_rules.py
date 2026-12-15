from . import vengeance_clans as vclans
from .vengeance_rules import vengeance_flee_chance


def brook_vengeance_occupation_month(state, owner, game, rng, record):
    if state.get("pending_player_aid"):
        return False
    moon = int(game.clan.age)
    if moon <= state["last_moon"]:
        return False
    villain = owner.fetch_cat(state["villain_id"])
    if (
        villain is None
        or villain.dead
        or vclans.officer(state, owner, game) is not villain
    ):
        state.update(stage="ended", last_moon=moon)
        return False
    allies = {state["villain_id"], *state["recruit_ids"]}
    candidates = []
    for cat in owner.all_cats_list:
        if (
            not vclans.local(cat, state)
            or not vclans.on_site(cat, game)
            or cat.moons < 6
            or (str(cat.ID) in allies)
        ):
            continue
        rel = cat.relationships.get(villain.ID)
        scared = getattr(rel, "trust", 0) <= -40 or str(
            cat.personality.trait
        ).lower() in (
            "nervous",
            "insecure",
            "timid",
            "compassionate",
            "righteous",
            "loyal",
        )
        if scared:
            candidates.append(cat)
    if candidates and not state.get("pending_escape_choices") and rng.random() < vengeance_flee_chance(
        state["occupation_moon"], moon
    ):
        cat = rng.choice(candidates)
        from . import vengeance_escape

        request = vengeance_escape.prepare(
            cat, villain, state["trial_key"], owner, game, rng
        )
        if request is not None and game.clan.your_cat not in request.cats:
            if vengeance_escape.commit(request, "leave", owner, game, record=record):
                game._ww_vengeance_occupation_native_started = True
    noble = [
        c
        for c in candidates
        if str(c.personality.trait).lower() in ("compassionate", "righteous", "loyal")
    ]
    requested = {r["petitioner_id"] for r in state.setdefault("aid_requests", [])}
    from .vengeance_aid_travel import can_depart, depart

    noble = [
        c
        for c in noble
        if str(c.ID) not in requested and can_depart(c, state, owner, game)
    ]
    if noble and vclans.destinations(state, game) and (rng.random() < 0.15):
        petitioner = rng.choice(noble)
        destination = rng.choice(vclans.destinations(state, game))
        if petitioner is game.clan.your_cat:
            from .vengeance_player_aid import propose

            propose(
                state, petitioner, "petition", destination, game, petitioner=petitioner
            )
        else:
            depart(state, petitioner, destination, owner, game, record)
    state["last_moon"] = moon
    return True

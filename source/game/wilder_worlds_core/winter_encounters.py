from .field_winter import _fit
from .hearing_jurisdiction import current_group
from .services import optional_callback, rank
from .winter_rescues import signature


def _party(event, patrol, owner, game, choices, *, working=True):
    spec = REVIEWED[event.patrol_id]
    leader = getattr(patrol, "patrol_leader", None)
    if (
        choices.contract(choices._authored_event(event)) != spec["contract"]
        or leader is None
        or getattr(patrol, "patrol_cats", ()) != [leader]
        or getattr(patrol, "random_cat", None) is not leader
        or getattr(patrol, "patrol_apprentices", ())
        or rank(leader) not in ("warrior", "deputy", "leader")
        or leader.moons < 12
    ):
        return None
    group = current_group(leader, game.clan)
    if group is None or str(game.clan.current_season).casefold() != "leaf-bare":
        return None
    permission = optional_callback(game, "native.patrol.outing-context")
    bound = permission(patrol, "border") if permission is not None else None
    if (
        bound is False
        or permission is None
        and "the-warriors-path"
        in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
        or not _fit(leader, owner, game, group, working=working, bound=bound is True)
    ):
        return None
    route = getattr(patrol, "_ww_territory_route", None)
    if route is not None and (
        route.get("category") != "clangen"
        or route.get("expedition")
        or route.get("residence", {}).get("group", group) != group
    ):
        return None
    from .clan_relations import groups
    from .wildlife_patrols import environment
    from .ground_conditions import evidence

    territory = groups(game.clan)[group]
    biome = getattr(territory, "override_biome", None) or getattr(
        territory, "biome", ""
    )
    view = environment(patrol, game, biome, getattr(territory, "camp_bg", ""))
    if (
        view is None
        or view["biome"] not in ("beach", "forest", "plains")
        or evidence("snow", leader, game) is None
    ):
        return None
    return group


def allowed(event, patrol, owner, game, choices):
    return (
        event.patrol_id not in REVIEWED
        or _party(event, patrol, owner, game, choices) is not None
    )


def permits(patrol, outcome, owner, game, choices):
    spec = REVIEWED.get(patrol.patrol_event.patrol_id)
    return (
        spec is None
        or allowed(patrol.patrol_event, patrol, owner, game, choices)
        and signature(outcome) in spec["branches"]
    )


def acquire(outcome, patrol, cat, name, *, lethal, potential_scars, choices, game):
    from scripts.cat.cats import Cat

    event = patrol.patrol_event
    spec = REVIEWED[event.patrol_id]
    group = _party(event, patrol, Cat, game, choices, working=False)
    newcomers = getattr(patrol, "new_cats", ())
    patient = False
    for block in outcome.injury:
        for role in block["cats"]:
            if role == "p_l" and cat is patrol.patrol_leader:
                patient = name in block["injuries"] or patient
            elif role in ("n_c:0", "n_c:1"):
                index = int(role[-1])
                if len(newcomers) > index and cat in newcomers[index]:
                    patient = name in block["injuries"] or patient
    if (
        group is None
        or not spec["branches"].get(signature(outcome))
        or not patient
        or name not in ("shivering", "claw-wound")
        or Cat.all_cats.get(str(cat.ID)) is not cat
        or cat.dead
        or cat.faded
        or current_group(cat, game.clan) != group
    ):
        raise ValueError("The injured cat no longer matches this border encounter.")
    before = cat.injuries.get(name)
    result = cat.get_injured(
        name, lethal=lethal, potential_scars=potential_scars, allow_additional=False
    )
    if name == "shivering":
        from .cold_recovery import record
        from .ground_conditions import snapshot

        record(
            cat,
            game,
            event.patrol_id,
            before,
            snapshot(game, group, patrol.patrol_leader),
        )
    return result


REVIEWED = {
    "gen_bord_twocats_leafbare": {
        "contract": "02505348733e2a4878bd262538fef716a3c8a6897959ee50bb8b8d08a9594a9f",
        "branches": {
            "7d9d472e55bd8682fcf36fdba16a52b232e59c370e2dd01d59ca37c6a559662d": True,
            "1e19624c8695c0604086ada0f71fe0cf7c6994cb0e9e39ce461a2f9785a37d9a": False,
            "e046f6cebe37db226ed3642402a00b0b4ecb6d911c51cd9b6c5ddc0911403278": False,
            "b277aaceb6d27160a114c7bb92aa6cc5cb21b17e956115750da24f03f7e1f229": False,
            "c8bb639c591eb736c6fd3db3eb2e60ff0a7394001f3177278689a526dc42bc48": False,
            "7c62f9ca505e2f91f28d99c6d49dcf2e469020a932dab546029c47dbabe6209b": False,
            "6616af2b75b9871d2fe1cb6affae23d85a3df0e0807d32752c3900ed04487822": True,
        },
    }
}

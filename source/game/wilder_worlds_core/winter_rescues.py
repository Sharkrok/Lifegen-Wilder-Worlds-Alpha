from hashlib import sha256
import json

from .hearing_jurisdiction import current_group, shunned
from .services import optional_callback, rank

WEEKLY_ABSENCE = "native.camp.absence.weekly_activities"


def _fit(cat, owner, game, group, *, bound=False):
    if (
        cat is None
        or owner.all_cats.get(str(cat.ID)) is not cat
        or cat.dead
        or cat.faded
        or cat.moons < 6
        or not cat.in_camp
        or current_group(cat, game.clan) != group
        or cat.not_working()
        or cat.status.is_lost(group)
        or cat.status.is_exiled(group)
        or shunned(cat, group)
    ):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    if not bound:
        return away is None or not away(cat)

    return not any(
        check(cat)
        for name, check in getattr(game, "_ww_optional_callbacks", {}).items()
        if name != WEEKLY_ABSENCE
        and (
            name == "native.camp.away_on_journey"
            or name.startswith("native.camp.absence.")
        )
    )


def signature(outcome):
    from .winter_patrols import herb_signature

    return sha256(
        json.dumps(
            [
                herb_signature(outcome),
                outcome.new_cat,
                outcome.outsider_rep,
                outcome.can_have_stat,
            ],
            sort_keys=True,
            ensure_ascii=True,
        ).encode()
    ).hexdigest()


def allowed(event, patrol, owner, game, choices):
    spec = REVIEWED.get(event.patrol_id)
    if spec is None:
        return True
    if (
        choices.contract(choices._authored_event(event)) != spec["contract"]
        or str(game.clan.current_season).casefold() != "leaf-bare"
    ):
        return False
    people = getattr(patrol, "patrol_cats", ())
    pupils = getattr(patrol, "patrol_apprentices", ())
    teacher = getattr(patrol, "patrol_leader", None)
    if (
        teacher is None
        or teacher not in people
        or not 2 <= len(people) <= 6
        or any(c is None for c in (*people, *pupils))
        or len({id(c) for c in people}) != len(people)
        or getattr(patrol, "random_cat", None) not in people
        or rank(teacher) not in ("warrior", "deputy", "leader")
        or teacher.moons < 12
        or not 1 <= len(pupils) <= 5
        or len(pupils) != len(people) - 1
        or {id(c) for c in pupils} != {id(c) for c in people if c is not teacher}
        or any(
            rank(c) != "apprentice" or str(c.mentor) != str(teacher.ID) for c in pupils
        )
    ):
        return False
    group = current_group(teacher, game.clan)
    if group is None:
        return False
    permission = optional_callback(game, "native.patrol.hunting-context")
    bound = permission is not None and permission(patrol) is True
    if (
        permission is not None
        and not bound
        or permission is None
        and "the-warriors-path"
        in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
    ):
        return False
    if any(not _fit(c, owner, game, group, bound=bound) for c in people):
        return False
    route = getattr(patrol, "_ww_territory_route", None)
    if route is not None and (
        route.get("category") != "clangen"
        or route.get("expedition")
        or route.get("residence", {}).get("group", group) != group
    ):
        return False
    from .clan_relations import groups
    from .wildlife_patrols import environment

    territory = groups(game.clan)[group]
    biome = getattr(territory, "override_biome", None) or getattr(
        territory, "biome", ""
    )
    view = environment(patrol, game, biome, getattr(territory, "camp_bg", ""))
    if view is None or view["biome"] != "mountainous":
        return False
    return True


def permits(patrol, outcome, owner, game, choices):
    spec = REVIEWED.get(patrol.patrol_event.patrol_id)
    return (
        spec is None
        or allowed(patrol.patrol_event, patrol, owner, game, choices)
        and signature(outcome) in spec["branches"]
    )


def acquire(outcome, patrol, cat, name, *, lethal, potential_scars, choices, game):
    from scripts.cat.cats import Cat
    from .cold_recovery import record
    from .ground_conditions import snapshot

    event = patrol.patrol_event
    newcomers = getattr(patrol, "new_cats", ())
    group = current_group(patrol.patrol_leader, game.clan)
    if (
        name != "shivering"
        or REVIEWED[event.patrol_id]["branches"].get(signature(outcome)) is not True
        or not allowed(event, patrol, Cat, game, choices)
        or not newcomers
        or cat not in newcomers[0]
        or cat in patrol.patrol_cats
        or Cat.all_cats.get(str(cat.ID)) is not cat
        or cat.dead
        or cat.faded
        or current_group(cat, game.clan) != group
        or outcome.injury != [{"cats": ["n_c:0"], "injuries": ["shivering"]}]
    ):
        raise ValueError("The rescued cat no longer matches this mentor-led search.")
    conditions = snapshot(game, group, patrol.patrol_leader)
    before = cat.injuries.get(name)
    result = cat.get_injured(
        name, lethal=lethal, potential_scars=potential_scars, allow_additional=False
    )
    record(cat, game, event.patrol_id, before, conditions)
    return result


REVIEWED = {
    "mnt_hunt_newcat_leaf-barecatcryneutral1": {
        "contract": "707f12d759d6b89d438a4d9e2b8f35850ee2bc72e5bafa8eb9ebded2e9870674",
        "branches": {
            "9646a36dac314f585843d33ad1204b8add352e77663c6de960a4f4df3b7a442c": True,
            "07cd22ba51dd39656b753d5cc771ccba874182212bf0df869149021dad8fda5e": True,
            "004f869f5358b8b1f0949735e9a8e805f8ff407c54aa6ce1e723c82083e1388d": True,
            "3e8def0225584362db4657049764c24be2a0e4a4acb160be536bc70374b83853": False,
            "7bcf4e1015762aee78bb5b8832b5fa0ae17bd2c8b4a71675aada1755878ff914": False,
            "16fa0f90a22a82102fb754c521fe22221f74ff81c1d694513c6a8ee3b2d32873": False,
            "c7799b13b1644cfee51a3c5439db0b75cb96f5fc009cd26ab36bedfd751f742d": False,
        },
    },
    "mnt_hunt_newcat_leaf-barecatcryhostile1": {
        "contract": "e036723af9eb21a34989f5d5afb99989af87e56aad64cef67207ce863007ddb6",
        "branches": {
            "13f05a854742a29f918da01da923a8f88d6601dcf09b481a7ccce7f1ade77813": True,
            "cfd77d1b3b7a1608076a7f5ef98841e0ce2ed0cf019d2cca904b9dfb2d1b4149": True,
            "4fe81de81f5b973b4e603f73a6b68588ec1e50f7bb1f6e5f47b3d742d8e6cb67": True,
            "3e8def0225584362db4657049764c24be2a0e4a4acb160be536bc70374b83853": False,
            "7bcf4e1015762aee78bb5b8832b5fa0ae17bd2c8b4a71675aada1755878ff914": False,
            "16fa0f90a22a82102fb754c521fe22221f74ff81c1d694513c6a8ee3b2d32873": False,
            "c7799b13b1644cfee51a3c5439db0b75cb96f5fc009cd26ab36bedfd751f742d": False,
        },
    },
    "mnt_hunt_newcat_leaf-barecatcrywelcoming1": {
        "contract": "28ffc6cc776afea81c1e83c8cc74c28ba2b1ae921acae384203743080a1dbfbc",
        "branches": {
            "47b927e3d9988917eef9f5b6b9766ab81d916e65c3cc03e34f456f43449ffbd4": True,
            "bbdb21253b4dfa385fe7d64739badc3f207353fefa58b8e2447513500561fe5e": True,
            "094bd9f4514bbd5a591b5a24754443d83d0287621ed5854388cda2f9fcc32596": True,
            "3e8def0225584362db4657049764c24be2a0e4a4acb160be536bc70374b83853": False,
            "7bcf4e1015762aee78bb5b8832b5fa0ae17bd2c8b4a71675aada1755878ff914": False,
            "16fa0f90a22a82102fb754c521fe22221f74ff81c1d694513c6a8ee3b2d32873": False,
            "c7799b13b1644cfee51a3c5439db0b75cb96f5fc009cd26ab36bedfd751f742d": False,
        },
    },
}

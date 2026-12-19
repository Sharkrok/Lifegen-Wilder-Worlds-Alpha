from copy import deepcopy
from dataclasses import dataclass
from . import mentorship, spirit_loss, encounters, vengeance_origin
from . import vengeance_clans as clans


def owned(villain, trial_key, owner, game):
    mentorship.require(
        owner.all_cats.get(getattr(villain, "ID", None)) is villain,
        "The vengeance villain identity changed",
    )
    row = vengeance_origin.registry(villain, game.clan.age)
    mentorship.require(
        row is not None and trial_key in row["campaigns"],
        "The vengeance story is unavailable",
    )
    state = row["campaigns"][trial_key]
    clans.home(state, game)
    return state


def battle_key(state, plan):
    return (
        str(state["trial_key"])
        + ":"
        + str(plan["moon"])
        + (":" + ("takeover" if plan["attacker_won"] else "defeat"))
    )


def validate(state, plan, owner, game):
    mentorship.require(
        isinstance(plan, dict)
        and type(plan.get("moon")) is int
        and plan["moon"] == game.clan.age
        and type(plan.get("attacker_won")) is bool
        and plan.get("villain_id") == state["villain_id"]
        and plan.get("home_group") == state["home_group"],
        "The saved vengeance assault plan needs review",
    )
    items = plan.get("casualties")
    mentorship.require(
        isinstance(items, list) and bool(items),
        "The vengeance assault participants need review",
    )
    seen = set()
    attackers = set()
    defenders = set()
    for item in items:
        mentorship.require(
            isinstance(item, dict)
            and isinstance(item.get("id"), str)
            and item["id"] not in seen
            and item.get("side") in ("attacker", "defender")
            and item.get("outcome") in ("fatal", "severe_injury", "unhurt"),
            "The vengeance casualty plan needs review",
        )
        seen.add(item["id"])
        cat = owner.fetch_cat(item["id"])
        mentorship.require(
            cat is not None
            and not cat.dead
            and not cat.faded
            and not spirit_loss.lost(cat),
            "A vengeance assault participant is unavailable",
        )
        if item["side"] == "attacker":
            mentorship.require(
                item["id"] in {state["villain_id"], *state["recruit_ids"]}
                and not clans.local(cat, state),
                "A vengeance attacker changed allegiance",
            )
            attackers.add(item["id"])
        else:
            mentorship.require(
                clans.local(cat, state), "A vengeance defender changed allegiance"
            )
            defenders.add(item["id"])
    mentorship.require(
        state["villain_id"] in attackers and bool(defenders),
        "The vengeance sides need review",
    )
    if plan["attacker_won"]:
        leader = owner.fetch_cat(plan.get("new_leader_id"))
        deputy = owner.fetch_cat(plan.get("new_deputy_id"))
        mentorship.require(
            leader is not None
            and deputy is not None
            and leader is not deputy
            and str(leader.ID) == state["villain_id"]
            and str(deputy.ID) in state["recruit_ids"]
            and leader.ID in attackers
            and deputy.ID in attackers
            and min(leader.moons, deputy.moons) >= 12,
            "The incoming vengeance officers need review",
        )
        mentorship.require(
            all(
                item["outcome"] != "fatal"
                for item in items
                if item["id"] in (leader.ID, deputy.ID)
            ),
            "A vengeance incoming officer cannot be a fatal casualty",
        )
        offices = {
            str(cat.ID) for cat in clans.offices(state, owner, game) if cat is not None
        }
        ousted = plan.get("ousted")
        mentorship.require(
            isinstance(ousted, list)
            and all(
                isinstance(item, dict)
                and isinstance(item.get("id"), str)
                and item.get("fate") in ("exile", "killed")
                for item in ousted
            ),
            "The vengeance office dispositions need review",
        )
        ids = [item["id"] for item in ousted]
        mentorship.require(
            len(ids) == len(set(ids)) and set(ids) == offices and not offices & seen,
            "The vengeance office dispositions changed",
        )
        for key in ids:
            cat = owner.fetch_cat(key)
            mentorship.require(
                cat is not None
                and not cat.dead
                and not cat.faded
                and clans.local(cat, state),
                "A former vengeance officer is unavailable",
            )


@dataclass(frozen=True)
class Request:
    context: tuple
    villain: object
    trial_key: str
    key: str
    state: dict
    plan: dict
    population: tuple
    stamps: tuple
    offices: tuple


def capture(villain, trial_key, owner, game):
    encounters.ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    state = owned(villain, trial_key, owner, game)
    plan = state.get("pending_battle")
    if plan is None:
        return None
    mentorship.require(
        state["stage"] == "assault_ready", "The vengeance assault is not ready"
    )
    validate(state, plan, owner, game)
    cats = mentorship.population(owner)
    return Request(
        spirit_loss.frame(game),
        villain,
        trial_key,
        battle_key(state, plan),
        deepcopy(state),
        deepcopy(plan),
        cats,
        tuple(encounters.actor_stamp(cat, game) for cat in cats),
        clans.stamp(state, owner, game),
    )


def resolve(request, owner, game, record=None):

    from wilder_worlds_core.life_events import brook_record_life
    from . import vengeance_assault_rules as rules

    mentorship.require(
        getattr(game, encounters.BUSY, False), "The vengeance assault is not resolving"
    )
    state = owned(request.villain, request.trial_key, owner, game)
    plan = state["pending_battle"]
    apply = (
        rules.brook_vengeance_takeover
        if plan["attacker_won"]
        else rules.brook_vengeance_failed_assault
    )
    from .vengeance_succession import story_history

    with story_history(request.villain):
        mentorship.require(
            apply(state, plan, owner, game, clans.publisher(state, game, record)),
            "The native vengeance assault did not finish",
        )
    mentorship.require(
        owned(request.villain, request.trial_key, owner, game) is state,
        "The vengeance story detached during native effects",
    )
    state.pop("pending_battle")
    state["last_moon"] = int(game.clan.age)
    return True


def commit(request, owner, game, *, record=None):
    from scripts.cat.cats import Cat
    from scripts.game_structure.game.switches import Switch, switch_set_value

    encounters.ensure(game)
    mentorship.require(
        owner is Cat and isinstance(request, Request),
        "Reopen the native vengeance assault",
    )
    mentorship.require(
        spirit_loss.frame(game) == request.context,
        "The vengeance assault context changed",
    )
    state = owned(request.villain, request.trial_key, owner, game)
    if request.key in state.get("applied_battles", []):
        return False
    current = capture(request.villain, request.trial_key, owner, game)
    mentorship.require(
        current is not None
        and current.state == request.state
        and current.plan == request.plan
        and current.offices == request.offices
        and current.stamps == request.stamps
        and len(current.population) == len(request.population)
        and all(a is b for a, b in zip(current.population, request.population)),
        "The vengeance assault changed; reopen its saved plan",
    )
    clan = game.clan
    setattr(game, encounters.BUSY, True)
    try:
        result = resolve(request, owner, game, record)
        mentorship.require(
            spirit_loss.frame(game) == request.context,
            "The vengeance assault context changed",
        )
        switch_set_value(Switch.saved_clan, False)
        return result
    except BaseException:
        setattr(game, encounters.FAILED, clan)
        raise
    finally:
        delattr(game, encounters.BUSY)

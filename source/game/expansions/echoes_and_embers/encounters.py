from copy import deepcopy
from dataclasses import dataclass
import random
from . import mentorship, spirit_loss
from . import encounter_rules as rules

BUSY = "_ww_embers_encounter_busy"
FAILED = "_ww_embers_encounter_failed_clan"


def ensure(game):
    clan = getattr(game, "clan", None)
    if clan is not None and getattr(game, FAILED, None) is clan:
        raise RuntimeError(
            "The Dark Forest encounter did not finish. Reload the last save before continuing."
        )
    if getattr(game, BUSY, False):
        raise RuntimeError("Wait for the Dark Forest encounter to finish.")


def actor_stamp(cat, game):
    if cat is None:
        return None
    from wilder_worlds_core.leader_lives import counter

    lives = (
        counter(cat, game).remaining if not cat.dead and cat.status.is_leader else None
    )
    return (
        id(cat),
        deepcopy(cat.status.get_status_dict()),
        cat.dead,
        cat.faded,
        cat.joined_df,
        cat.experience,
        deepcopy(cat.skills.get_skill_dict()),
        cat.personality.get_facet_string(),
        deepcopy(cat.injuries),
        deepcopy(cat.illnesses),
        deepcopy(cat.permanent_condition),
        deepcopy(cat.history.beginning),
        lives,
    )


@dataclass(frozen=True)
class Request:
    context: tuple
    plan: dict
    participants: tuple
    stamps: tuple


def capture(owner, game):
    ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    mentorship.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    player = game.clan.your_cat
    mentorship.require(
        owner.all_cats.get(player.ID) is player,
        "The encounter observer identity changed",
    )
    state = (player.history.beginning or {}).get("brook_df_encounter", {})
    mentorship.require(
        isinstance(state, dict), "The saved Dark Forest encounter needs review"
    )
    plan = state.get("pending")
    if plan is None:
        return None
    mentorship.require(
        isinstance(plan, dict)
        and type(plan.get("moon")) is int
        and 0 <= plan["moon"] <= game.clan.age
        and isinstance(plan.get("star"), str)
        and isinstance(plan.get("attackers"), list)
        and 1 <= len(plan["attackers"]) <= 2
        and all(isinstance(key, str) for key in plan["attackers"])
        and len(set(plan["attackers"])) == len(plan["attackers"])
        and plan["star"] not in plan["attackers"]
        and player.ID not in [plan["star"], *plan["attackers"]],
        "The saved Dark Forest encounter participants need review",
    )
    participants = (
        player,
        owner.fetch_cat(plan["star"]),
        *(owner.fetch_cat(key) for key in plan["attackers"]),
    )
    return Request(
        spirit_loss.frame(game),
        deepcopy(plan),
        participants,
        tuple(actor_stamp(cat, game) for cat in participants),
    )


def commit(request, choice, owner, game, rng=random):
    ensure(game)
    mentorship.require(
        isinstance(request, Request) and choice in ("proceed", "decline"),
        "Choose an encounter response again",
    )
    mentorship.require(
        spirit_loss.frame(game) == request.context,
        "The Dark Forest encounter context changed",
    )
    current = capture(owner, game)
    if current is None:
        return False
    mentorship.require(
        current.plan == request.plan
        and current.stamps == request.stamps
        and all(a is b for a, b in zip(current.participants, request.participants)),
        "The encounter changed; reopen the choice before continuing",
    )
    clan = game.clan
    setattr(game, BUSY, True)
    try:
        result = rules.dfr_resolve(game, owner, choice, rng)
        mentorship.require(
            spirit_loss.frame(game) == request.context,
            "The Dark Forest encounter context changed",
        )
        from scripts.game_structure.game.switches import Switch, switch_set_value

        switch_set_value(Switch.saved_clan, False)
        return result
    except BaseException:
        setattr(game, FAILED, clan)
        raise
    finally:
        delattr(game, BUSY)


def soul_loss(spirit, killer, owner, game, unknown_group, record):
    from scripts.cat.enums import CatGroup
    from wilder_worlds_core.life_events import brook_record_life

    mentorship.require(
        getattr(game, BUSY, False), "Spirit destruction requires the active encounter"
    )
    mentorship.require(
        spirit.dead
        and not spirit.faded
        and not spirit_loss.lost(spirit)
        and spirit.status.group in (CatGroup.DARK_FOREST, CatGroup.STARCLAN),
        "The battle spirit is unavailable",
    )
    mentorship.require(
        unknown_group == CatGroup.UNKNOWN_RESIDENCE_ID,
        "The native soul archive identity changed",
    )
    return spirit_loss.rules.brook_dw_soul_loss(
        spirit, killer, owner, game, unknown_group, brook_record_life
    )


def replace_guides(owner, game, dark_group, star_group, record):
    from wilder_worlds_core.life_events import brook_record_life

    mentorship.require(
        getattr(game, BUSY, False), "Guide repair requires the active encounter"
    )
    spirit_loss.replace_guides(owner, game, brook_record_life)


def living_loss(cat, killer, game):
    from wilder_worlds_core.leader_lives import counter

    mentorship.require(
        getattr(game, BUSY, False) and cat is not game.clan.your_cat,
        "The encounter player cannot receive a fatal outcome",
    )
    if cat.status.is_leader:
        lives = counter(cat, game)
        lives.remaining = max(0, lives.remaining - 1)
    survives = cat.status.is_leader and counter(cat, game).remaining > 0
    text = (
        str(cat.name)
        + " lost a life while fighting "
        + str(killer.name)
        + " in the Dark Forest."
        if survives
        else str(cat.name)
        + " was killed by "
        + str(killer.name)
        + " while fighting in the Dark Forest."
    )
    cat.history.add_death(text, other_cat=killer)
    cat.die()
    if cat.dead:
        return str(cat.name) + " is killed in the fight."
    return str(cat.name) + " loses a life in the fight and survives."

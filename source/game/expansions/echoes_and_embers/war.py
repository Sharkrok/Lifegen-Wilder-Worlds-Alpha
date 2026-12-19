import random
from . import mentorship, war_command, encounters, spirit_loss
from integration.quarter_moon.clock import Calendar


def kill(cat, killer, game, record, reason, murder=True):
    from wilder_worlds_core.leader_lives import counter
    from wilder_worlds_core.death_episodes import record_conflict

    mentorship.require(
        getattr(game, encounters.BUSY, False), "Dark Forest war is not resolving"
    )
    lives = counter(cat, game).remaining if cat.status.is_leader else 0
    if cat.status.is_leader:
        counter(cat, game).remaining = 0
    text = (
        f"{cat.name} was killed by {killer.name} during the Dark Forest battle. "
        + reason
    )
    if lives > 1:
        text += f" The attackers held {cat.name} down and struck again each time they revived, extinguishing all {lives} remaining lives before the Clan could reach them."
    cat.history.add_death(text, other_cat=killer)
    cat.die()
    mentorship.require(cat.dead, "Dark Forest war fatal outcome did not finish")
    record_conflict(cat)
    if murder:
        killer.history.add_murder(killer.ID, cat)
        killer.history.reveal_murder(cat, killer.ID, clan_reveal=True)
    record(
        [cat, killer],
        game.clan.age,
        game.clan.name,
        "dark_forest_battle_death",
        text,
        {"lives_lost": lives, "reason": reason, "public_murder": murder},
    )
    return text


def reviewed_state(owner, game):
    state = war_command.state(owner, game)
    plan = state.get("campaign")
    if plan is not None:
        mentorship.require(
            type(plan.get("start_moon")) is int
            and type(plan.get("battle_moon")) is int
            and 0 <= plan["start_moon"] <= game.clan.age
            and plan["battle_moon"] == plan["start_moon"] + 2,
            "The saved Dark Forest mobilization needs review",
        )
        mentorship.require(
            state.get("last_start") == plan["start_moon"],
            "The saved Dark Forest mobilization date conflicts",
        )
        mentorship.require(
            isinstance(plan.get("target_group", "1"), str)
            and bool(plan.get("target_group", "1")),
            "The saved Dark Forest target needs review",
        )
    for battle in state["battles"]:
        mentorship.require(
            isinstance(battle, dict)
            and type(battle.get("moon")) is int
            and 0 <= battle["moon"] <= game.clan.age,
            "The saved Dark Forest battle date needs review",
        )
    return state


def advance(owner, game, rng=random):
    from scripts.cat.enums import CatRank, CatGroup
    from scripts.game_structure.game.switches import Switch, switch_set_value
    from wilder_worlds_core.life_events import brook_record_life

    encounters.ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    mentorship.population(owner)
    state = reviewed_state(owner, game)
    if state.get("processed_moon") == game.clan.age:
        return False

    from wilder_worlds_core.leader_lives import counter

    for cat in owner.all_cats_list:
        if not cat.dead and cat.status.is_leader:
            counter(cat, game).remaining
    context = spirit_loss.frame(game)
    clan = game.clan

    war_command.advance(owner, game)
    setattr(game, encounters.BUSY, True)
    try:
        from . import war_rules as rules

        rules.brook_dark_war_month(
            owner,
            game,
            rng,
            CatRank,
            CatGroup.DARK_FOREST,
            brook_record_life,
            CatGroup.UNKNOWN_RESIDENCE_ID,
            CatGroup.STARCLAN,
        )
        mentorship.require(
            spirit_loss.frame(game) == context, "The Dark Forest war context changed"
        )
        switch_set_value(Switch.saved_clan, False)
        return True
    except BaseException:
        setattr(game, encounters.FAILED, clan)
        raise
    finally:
        delattr(game, encounters.BUSY)


def after_turn(game):
    if mentorship.OWNER not in game._wilder_worlds_runtime.selected:
        return
    mentorship.require(
        getattr(game, "_ww_weekly_turn_processing", False),
        "Dark Forest war requires the native weekly scheduler",
    )
    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    if clock.week != 0:
        return
    from scripts.cat.cats import Cat

    advance(Cat, game)

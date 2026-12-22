from copy import deepcopy
from . import mentorship, spirit_loss, encounters

KEY = "brook_vengeance_casualties"
OUTCOMES = ("fatal", "severe_injury", "unhurt")


def review(cat, outcome, killer, owner, game, action_id):
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    mentorship.population(owner)
    mentorship.require(
        owner.all_cats.get(getattr(cat, "ID", None)) is cat
        and owner.all_cats.get(getattr(killer, "ID", None)) is killer,
        "The vengeance casualty identities changed",
    )
    mentorship.require(
        outcome in OUTCOMES and isinstance(action_id, str) and bool(action_id),
        "The vengeance casualty action needs review",
    )
    mentorship.require(
        not cat.faded
        and not killer.faded
        and not spirit_loss.lost(cat)
        and not spirit_loss.lost(killer),
        "A vengeance participant is unavailable",
    )
    mentorship.require(
        outcome != "fatal" or cat is not killer,
        "A vengeance fatality needs an opposing participant",
    )
    beginning = cat.history.beginning
    mentorship.require(
        beginning is None or isinstance(beginning, dict),
        "The vengeance casualty history needs review",
    )
    ledger = {} if beginning is None else beginning.get(KEY, {})
    mentorship.require(
        isinstance(ledger, dict), "The vengeance casualty receipts need review"
    )
    if action_id not in ledger:
        return None
    row = ledger[action_id]
    mentorship.require(
        isinstance(row, dict)
        and type(row.get("schema")) is int
        and row["schema"] == 1
        and row.get("id") == str(cat.ID)
        and row.get("killer_id") == str(killer.ID)
        and row.get("requested_outcome") == outcome,
        "The vengeance casualty receipt conflicts with this action",
    )
    allowed = {"already_dead", outcome} | (
        {"life_lost"} if outcome == "fatal" else set()
    )
    mentorship.require(
        row.get("outcome") in allowed
        and type(row.get("moon")) is int
        and 0 <= row["moon"] <= game.clan.age
        and type(row.get("lives_lost")) is int
        and 0 <= row["lives_lost"] <= 1
        and isinstance(row.get("text"), str),
        "The saved vengeance casualty result needs review",
    )
    return deepcopy(row)


def apply(cat, outcome, killer, owner, game, action_id, record=None):

    from wilder_worlds_core.leader_lives import counter
    from wilder_worlds_core.life_events import brook_record_life

    mentorship.require(
        getattr(game, encounters.BUSY, False), "The vengeance battle is not resolving"
    )
    cached = review(cat, outcome, killer, owner, game, action_id)
    if cached is not None:
        return cached
    record = brook_record_life if record is None else record
    lives = 0
    actual = outcome
    if cat.dead:
        actual = "already_dead"
        text = ""
    elif outcome == "fatal":
        if cat.status.is_leader:
            authority = counter(cat, game)
            before = authority.remaining
            mentorship.require(
                type(before) is int and 0 <= before <= 9,
                "The vengeance leader life count needs review",
            )
            lives = min(1, before)
            authority.remaining = max(0, before - lives)
        survives = cat.status.is_leader and counter(cat, game).remaining > 0
        text = (
            f"{cat.name} loses a life to {killer.name} during the vengeance battle and revives, badly shaken."
            if survives
            else f"{cat.name} was killed by {killer.name} during the vengeance battle."
            + (" Their final life is gone." if lives else "")
        )
        cat.history.add_death(text, other_cat=killer)
        cat.die()
        mentorship.require(
            bool(cat.dead) == (not survives),
            "The vengeance native death did not complete as planned",
        )
        if survives:
            actual = "life_lost"
    elif outcome == "severe_injury":
        if "broken bone" not in cat.injuries:
            cat.get_injured(
                "broken bone", event_triggered=True, lethal=False, severity="severe"
            )
        text = f"{cat.name} suffered a severe broken bone during the vengeance battle."
    else:
        text = f"{cat.name} escaped the vengeance battle without injury."
    result = dict(
        schema=1,
        id=str(cat.ID),
        killer_id=str(killer.ID),
        requested_outcome=outcome,
        outcome=actual,
        lives_lost=lives,
        text=text,
        moon=int(game.clan.age),
    )

    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning.setdefault(KEY, {})[action_id] = deepcopy(result)
    if actual not in ("unhurt", "already_dead"):
        record(
            [cat, killer],
            game.clan.age,
            game.clan.name,
            "vengeance_battle",
            text,
            result,
        )
    return result


def commit(cat, outcome, killer, owner, game, action_id, *, record=None):
    from scripts.game_structure.game.switches import Switch, switch_set_value

    encounters.ensure(game)
    cached = review(cat, outcome, killer, owner, game, action_id)
    if cached is not None:
        return cached
    context = spirit_loss.frame(game)
    clan = game.clan
    setattr(game, encounters.BUSY, True)
    try:
        result = apply(cat, outcome, killer, owner, game, action_id, record)
        mentorship.require(
            spirit_loss.frame(game) == context, "The vengeance casualty context changed"
        )
        switch_set_value(Switch.saved_clan, False)
        return deepcopy(result)
    except BaseException:
        setattr(game, encounters.FAILED, clan)
        raise
    finally:
        delattr(game, encounters.BUSY)

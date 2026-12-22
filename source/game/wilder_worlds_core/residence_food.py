"""Once-only starting-food provenance inside the native prey save payload."""

from copy import deepcopy
from math import isfinite

from integration.quarter_moon.clock import Calendar

KEY = "wilder_worlds_food_initialization"


def validate(root):
    from .residence_resources import PREFIX, JOURNEY_PREFIX, check_prey

    if KEY not in root:
        return None
    ledger = root[KEY]
    if (
        not isinstance(ledger, dict)
        or type(ledger.get("version")) is not int
        or ledger["version"] != 1
        or not isinstance(ledger.get("groups"), dict)
    ):
        raise ValueError("Residence starting-food schema needs review.")
    check_prey(root)
    for identifier, row in ledger["groups"].items():
        if (
            not isinstance(identifier, str)
            or identifier != "player_clan"
            and not identifier.startswith((PREFIX, JOURNEY_PREFIX))
            or identifier not in root
            or not isinstance(root[identifier], dict)
            or not isinstance(row, dict)
            or row.get("source") not in ("existing_stock", "native_initial_grant")
            or type(row.get("amount")) is not int
            or row["amount"] < 0
        ):
            raise ValueError("Residence starting-food record needs review.")
        if identifier.startswith(JOURNEY_PREFIX) and row["source"] != "existing_stock":
            raise ValueError("Journey stock cannot claim a native starting-food grant.")
        need = row.get("monthly_need")
        if row["source"] == "existing_stock":
            if row["amount"] != 0 or need is not None:
                raise ValueError("Existing stock cannot claim a starting-food grant.")
        elif (
            type(need) not in (int, float)
            or not isfinite(need)
            or need < 0
            or row["amount"] != max(1, int(need * 2))
        ):
            raise ValueError(
                "Residence starting-food grant disagrees with native policy."
            )
        if row.get("moon") is None:
            if row.get("week") is not None or row["source"] != "existing_stock":
                raise ValueError("Residence starting-food date needs review.")
        else:
            Calendar(row["moon"], row.get("week"))
    return ledger


def plan(root, identifier, *, monthly_need=None, moon=None, week=None):
    ledger = validate(root)
    if ledger is not None and identifier in ledger["groups"]:
        return None
    adopted = identifier in root
    from .residence_resources import JOURNEY_PREFIX

    if identifier.startswith(JOURNEY_PREFIX) and not adopted:
        raise ValueError(
            "Journey food must be provisioned; no starting-food grant is allowed."
        )
    if not adopted and (
        type(monthly_need) not in (int, float)
        or not isfinite(monthly_need)
        or monthly_need < 0
    ):
        raise ValueError("Starting food requires the actual residence food need.")
    row = dict(
        source="existing_stock" if adopted else "native_initial_grant",
        amount=0 if adopted else max(1, int(monthly_need * 2)),
        monthly_need=None if adopted else monthly_need,
        moon=moon,
        week=week,
    )
    proposed = deepcopy(ledger) if ledger is not None else dict(version=1, groups={})
    proposed["groups"][identifier] = row
    stock = (
        None
        if adopted
        else dict(
            expires_in_4=row["amount"], expires_in_3=0, expires_in_2=0, expires_in_1=0
        )
    )
    check = dict(root)
    if stock is not None:
        check[identifier] = stock
    check[KEY] = proposed
    validate(check)
    return proposed, stock


def ensure(pile, identifier, game, saved_flag):
    ledger = validate(pile.pile)
    if ledger is not None and identifier in ledger["groups"]:
        return
    clan = getattr(game, "clan", None)
    clock = (
        Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
        if clan is not None
        else None
    )
    need = pile.amount_food_needed() if identifier not in pile.pile else None
    proposal = plan(
        pile.pile,
        identifier,
        monthly_need=need,
        moon=clock.moon if clock is not None else None,
        week=clock.week if clock is not None else None,
    )
    metadata, stock = proposal
    original = pile.pile.get(KEY)
    saved = saved_flag[0]() if clan is not None else None
    try:
        pile.pile[KEY] = metadata
        if stock is not None:
            pile.pile[identifier] = stock
        if clan is not None:
            saved_flag[1](False)
    except BaseException:
        if original is None:
            pile.pile.pop(KEY, None)
        else:
            pile.pile[KEY] = original
        if stock is not None:
            pile.pile.pop(identifier, None)
        if clan is not None:
            saved_flag[1](saved)
        raise

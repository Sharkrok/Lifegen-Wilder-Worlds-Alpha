from copy import deepcopy
from html import escape
import random

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import optional_callback
from . import courtship, cross_clan_records as records
from .courtship_controller import available as eligible, _apply, _opinions

KEY = "ww_weekly_meeting"


def private_pair(first, second):
    pair = records.find(first, second)
    return bool(
        (
            pair is not None
            and pair["stage"] in ("secret_meetings", "secret_mates")
            and not pair["revealed"]
        )
        or pair is None
        and second.ID in getattr(first, "mate", ())
        and first.ID in getattr(second, "mate", ())
    )


def tick(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick


def bond(first, second, game):
    if not courtship.valid(first, second):
        return None
    saved = records.find(first, second)
    pair = (
        deepcopy(saved)
        if saved is not None
        else courtship.new_acquaintance(first, second, game.clan.age)
    )
    if dict(zip(pair["cats"], pair["groups"])) != {
        cat.ID: str(cat.status.group_ID) for cat in (first, second)
    }:
        return None
    mates = second.ID in first.mate and first.ID in second.mate
    if mates and pair["stage"] == "friends":
        pair["stage"] = "secret_mates"
    if pair["stage"] not in ("friends", "secret_meetings", "secret_mates"):
        return None
    if pair["stage"] in ("secret_meetings", "secret_mates"):
        if min(first.moons, second.moons) < 14:
            return None
        established = mates and saved is not None and saved["stage"] == "secret_mates"
        if established:
            for cat, partner in ((first, second), (second, first)):
                dateable = getattr(cat, "is_dateable", None)
                if dateable is not None and not dateable(partner, ignore_no_mates=True):
                    return None
        elif not courtship.valid(first, second, romance=True):
            return None
    receipt = pair.get(KEY)
    if receipt is not None:
        if (
            not isinstance(receipt, dict)
            or type(receipt.get("tick")) is not int
            or receipt["tick"] > tick(game)
        ):
            raise ValueError("The saved private meeting record needs review.")
        if receipt["tick"] == tick(game):
            return None
    edges = [
        cat.relationships.get(other.ID)
        for cat, other in ((first, second), (second, first))
    ]
    if not mates and not all(
        edge is not None and max(edge.like, edge.trust) >= 20 for edge in edges
    ):
        return None
    pair["ww_meeting_kind"] = (
        "mates" if mates or pair["stage"] == "secret_mates" else "friend"
    )
    return pair


def fit(cat, game):
    return eligible(cat, game, social_visit=True)


def present(cat, owner, game):
    from wilder_worlds_core.sneaking import present as in_camp

    return fit(cat, game) and in_camp(cat, owner, game)


def options(owner, game):
    actor = game.clan.your_cat
    if actor is None or actor.moons < 6 or not present(actor, owner, game):
        return []
    result = []
    for other in owner.all_cats.values():
        if (
            other is actor
            or current_group(other, game.clan) is None
            or current_group(other, game.clan) == current_group(actor, game.clan)
            or not present(other, owner, game)
        ):
            continue
        pair = bond(actor, other, game)
        if pair is not None:
            result.append(
                dict(
                    partner=other.ID,
                    revision=pair.get("revision", 0),
                    periods=("dusk", "night"),
                )
            )
    return sorted(
        result,
        key=lambda row: (str(owner.all_cats[row["partner"]].name), row["partner"]),
    )


def available(owner, game, row):
    first, second = (owner.all_cats.get(row.get(key)) for key in ("leader", "partner"))
    if (
        first is not game.clan.your_cat
        or second is None
        or row["period"] not in ("dusk", "night")
        or row["tick"] != tick(game)
        or current_group(first, game.clan) != row["group"]
        or not present(first, owner, game)
        or not present(second, owner, game)
    ):
        return False
    from .joining_attendance import appointments

    if any(
        item["period"] == row["period"]
        for cat in (first, second)
        for item in appointments(cat, game)
    ):
        return False
    pair = bond(first, second, game)
    return pair is not None and pair.get("revision", 0) == row["bond_revision"]


def complete(owner, game, row, *, rng=random):

    from .meeting_sessions import start, step

    start(owner, game, row)
    step(owner, game, row, "quiet", rng=rng)
    if row["meeting_session"]["phase"] == "conversation":
        step(
            owner,
            game,
            row,
            ("wait" if row["meeting_session"]["scene"]["id"].startswith("family_")
             else "talk" if row["meeting_session"]["scene"]["id"] == "mates"
             else row["meeting_session"]["scene"]["replies"][0]["id"]),
            rng=rng,
        )
    return {
        key: deepcopy(row[key])
        for key in ("summary", "effects", "meeting", "relationship_changes", "attended")
        if key in row
    }

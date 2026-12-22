from copy import deepcopy
from dataclasses import dataclass

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.hearing_jurisdiction import current_group
from . import records
from .eligibility import SILVERPELT
from .journey_controller import run
from .journeys import medicine_training
from .availability import journey_group


class StaleAction(records.StateError):
    pass


class BusyAction(records.StateError):
    pass


@dataclass(frozen=True)
class Action:
    clan: object
    player: object
    player_group: str | None
    leader: object
    runtime: object
    selected: frozenset
    clock: object
    cats: tuple
    expected: dict
    action: str
    party_ids: object
    target_id: object
    mentor_id: str | None = None


def population(owner):
    cats = tuple(owner.all_cats_list)
    records.require(
        len({str(c.ID) for c in cats}) == len(cats) == len(owner.all_cats)
        and all(owner.all_cats.get(c.ID) is c for c in cats),
        "Action participant identities need review",
    )
    return cats


def capture(owner, game, action, *, party_ids=None, target_id=None):

    if getattr(game, "_ww_weekly_turn_processing", False):
        raise BusyAction("Wait for the weekly turn to finish.")
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    records.require(
        runtime is not None and SILVERPELT in runtime.selected,
        "Prophecies are not selected",
    )
    records.require(
        action
        in (
            "healer",
            "warrior",
            "decline",
            "accept",
            "cautious",
            "press",
            "careful",
            "return",
            "dream",
        ),
        "Unsupported prophecy action",
    )
    cats = population(owner)
    if party_ids is not None:
        records.require(
            isinstance(party_ids, (list, tuple))
            and all(isinstance(i, str) and i in owner.all_cats for i in party_ids)
            and len(party_ids) == len(set(party_ids)),
            "The selected party needs review",
        )
        party_ids = tuple(party_ids)
    records.require(
        target_id is None
        if action != "dream"
        else isinstance(target_id, str)
        and (target_id == "starclan" or target_id in owner.all_cats),
        "The selected dream target needs review",
    )
    records.require(
        action != "dream" or party_ids is None, "Dreams do not choose a journey party"
    )
    clan = game.clan
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    expected = records.read(cats, str(clan.name), clock.moon)
    mentor_id = None
    if action == "healer":
        active = expected.get("active")
        if not active or not active.get("role_choice"):
            raise StaleAction("This training choice is no longer pending.")
        mentor, why = medicine_training(
            owner.fetch_cat(active["receiver"]),
            owner,
            game,
            journey_group(clan, active),
        )
        if why:
            raise StaleAction(why)
        mentor_id = str(mentor.ID)
    return Action(
        clan,
        clan.your_cat,
        current_group(clan.your_cat, clan),
        getattr(clan, "leader", None),
        runtime,
        frozenset(runtime.selected),
        clock,
        cats,
        deepcopy(expected),
        action,
        party_ids,
        target_id,
        mentor_id,
    )


def apply(
    owner, game, request, rng, *, event_factory, get_saved, set_saved, inheritance=None
):
    if getattr(game, "_ww_weekly_turn_processing", False):
        raise BusyAction("Wait for the weekly turn to finish.")
    if not isinstance(request, Action):
        raise StaleAction("Choose the action again.")
    clan = game.clan
    if (
        clan is not request.clan
        or clan.your_cat is not request.player
        or current_group(clan.your_cat, clan) != request.player_group
        or getattr(clan, "leader", None) is not request.leader
        or getattr(game, "_wilder_worlds_runtime", None) is not request.runtime
        or request.runtime.selected != request.selected
    ):
        raise StaleAction("The game has changed. Reopen the prophecy controls.")
    if (
        Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
        != request.clock
    ):
        raise StaleAction("The week has changed. Review the current prophecy.")
    cats = population(owner)
    if len(cats) != len(request.cats) or any(
        a is not b for a, b in zip(cats, request.cats)
    ):
        raise StaleAction("The participants have changed. Choose the action again.")
    if records.read(cats, str(clan.name), request.clock.moon) != request.expected:
        raise StaleAction("The prophecy has changed. Review it before acting.")
    if request.action == "healer":
        active = request.expected["active"]
        mentor, why = medicine_training(
            owner.fetch_cat(active["receiver"]),
            owner,
            game,
            journey_group(clan, active),
        )
        if why:
            raise StaleAction(why)
        if str(mentor.ID) != request.mentor_id:
            raise StaleAction(
                "The available medicine teacher has changed. Review the training choice again."
            )
    return run(
        owner,
        game,
        request.expected,
        rng,
        selected=request.selected,
        event_factory=event_factory,
        get_saved=get_saved,
        set_saved=set_saved,
        action=request.action,
        party_ids=request.party_ids,
        target_id=request.target_id,
        inheritance=inheritance,
    )

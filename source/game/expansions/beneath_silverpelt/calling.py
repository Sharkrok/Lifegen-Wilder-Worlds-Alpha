from copy import deepcopy
from dataclasses import dataclass
import random
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.services import rank as pp_rank
from integration.quarter_moon.clock import Calendar
from .eligibility import (
    qualified as pp_qualified,
    available as pp_available,
    receiver_valid as pp_receiver_valid,
    candidates,
    SILVERPELT,
)
from .receivers import pp_receiver_weight
from . import records
from .availability import JOURNEY_CLAN


@dataclass(frozen=True)
class CallPlan:
    world: object
    clock: tuple
    selected: frozenset
    expected_revision: int
    state: dict
    notices: list
    rng_before: tuple
    rng_after: tuple
    origin: str = "call"
    request: tuple = ()
    player: object = None
    leader: object = None
    runtime: object = None


def _sign_at_home(quest, context, name):
    family = quest["family"]
    if family == "vengeance":
        return f"Someone with a grudge against {name} is stirring up trouble. How far will they go?"
    if family == "dark_war":
        return f"The Dark Forest is gathering strength. Who will stand with {name} if it comes to a fight?"
    if family == "diplomacy":
        return f"Somewhere along the border, the lives of two Clans are tangled together. Can {name} mend an old rift?"
    if family == "reunion":
        return f"A family in {name} is still waiting for someone to come home."
    return context["evidence"]


def _start(
    owner, game, state, receiver, quest, rng, threat=None, context=None, *, notice, save
):
    moon = int(game.clan.age)
    group = current_group(game.clan.your_cat, game.clan)
    if (
        state.get("active")
        or state.get("last_given") is not None
        and moon - int(state["last_given"]) < 24
    ):
        return False
    if group is None or not pp_receiver_valid(receiver, group):
        return False
    name = str(groups(game.clan)[group].name).removesuffix("Clan") + "Clan"
    if (
        quest["id"] in state.get("used_prophecies", [])
        and len(state.get("completed", [])) < 300
    ):
        return False
    if context is None:
        raise ValueError("An admitted prophecy context is required")
    if not context:
        return False
    threat = context.get("threat") or threat
    active = {
        "id": str(moon) + "|" + quest["id"],
        "quest": dict(quest),
        "receiver": str(receiver.ID),
        "started": moon,
        "stage": "calling",
        "party": [],
        "progress": 0,
        "last_action": None,
        "caution": 0,
        "setbacks": 0,
        "journal": [],
        "role_choice": pp_rank(receiver) == "apprentice" and pp_qualified(receiver),
        "gift": None,
        "threat": threat,
        "contact_blocked": False,
        "knowledge": [],
    }
    active["receivers"] = [str(receiver.ID)]
    active["original_receivers"] = [str(receiver.ID)]
    active["receiver_roles"] = {
        str(
            receiver.ID
        ): "Work out what the dream means and help the Clan decide what to do."
    }
    if quest["family"] == "spirit_rescue":
        pending = (game.clan.your_cat.history.beginning or {}).get(
            "brook_df_encounter", {}
        ).get("pending") or {}
        if pending.get("star"):
            active["rescue_target"] = str(pending["star"])
    active["context"] = dict(context)
    active[JOURNEY_CLAN] = group
    active["related_events"] = (
        [dict(context["source"])] if context.get("source") else []
    )
    if context.get("target"):
        active["rescue_target"] = context["target"]
    state["active"] = active
    state["last_given"] = moon
    if quest["id"] not in state.setdefault("used_prophecies", []):
        state["used_prophecies"].append(quest["id"])
    notice(
        owner,
        game,
        state,
        f'In sleep, {receiver.name} hears StarClan whisper, “{quest["omen"]}” '
        f'When they wake, they can still see {quest["destination"]}.',
        [receiver],
    )
    notice(
        owner,
        game,
        state,
        _sign_at_home(quest, context, name),
        [owner.fetch_cat(i) for i in context["ids"]],
    )
    if not member(receiver, group):
        local = next(
            (
                c
                for c in owner.all_cats_list
                if pp_available(c, group) and pp_rank(c) == "medicine cat"
            ),
            None,
        )
        if local:
            notice(
                owner,
                game,
                state,
                f'“{local.name}, I came as soon as I woke up.” {receiver.name} '
                f'describes the dream, pausing at the mention of {quest["destination"]}. '
                f'“Has anything like that happened in {name}?”',
                [receiver, local, *[owner.fetch_cat(i) for i in context["ids"]]],
                kind="prophecy_visit",
            )

    if rng.random() < 0.04:
        gift = rng.choice(["life_guard", "dreamwalking", "truthsense"])

        bearer = receiver
        active["gift_role"] = (
            "Look for signs of the dream and help the Clan follow them."
        )
        active["chosen"] = [str(bearer.ID)]
        active["gift"] = {
            "kind": gift,
            "cat": str(bearer.ID),
            "granted": moon,
            "used": {},
            "ended": None,
        }
        text = {
            "life_guard": "A second heartbeat stirs beneath their ribs. StarClan will guard their life until the prophecy ends.",
            "dreamwalking": "In sleep they can walk with the ancestors or slip into the dreams of cats they know.",
            "truthsense": "Sometimes a lie leaves a bitter taste on their tongue. They have to be there to hear it.",
        }[gift]
        notice(
            owner,
            game,
            state,
            str(bearer.name)
            + " wakes with a gift from StarClan. "
            + text,
            [receiver, bearer],
            kind="starclan_gift",
        )

    supporting = [
        owner.fetch_cat(i) for i in context["ids"] if str(i) != str(receiver.ID)
    ]
    supporting = [
        c for c in supporting if member(c, group) and pp_receiver_valid(c, group)
    ]
    if supporting and rng.random() < 0.01:
        second = rng.choices(
            supporting, weights=[pp_receiver_weight(c) for c in supporting], k=1
        )[0]
        active["receivers"].append(str(second.ID))
        active["original_receivers"].append(str(second.ID))
        active["receiver_roles"][str(second.ID)] = (
            "Look for the part of the dream you recognize from your own life."
        )
        notice(
            owner,
            game,
            state,
            f'“{receiver.name}, I know that dream,” '
            f'{second.name} says. “Only I think I saw a different part. '
            'Can we go over it together?”',
            [receiver, second],
            kind="shared_prophecy",
        )
    save(owner, game, state)
    return True


def plan(owner, game, state, receiver, quest_id, context_key, rng, *, selected):
    selected = frozenset(selected)
    if SILVERPELT not in selected:
        return None
    clan = game.clan
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    moon = clock.moon
    records.validate(state, str(clan.name), moon)
    if (
        state["active"]
        or state["last_given"] is not None
        and moon - state["last_given"] < 24
    ):
        return None
    group = current_group(clan.your_cat, clan)
    if group is None or not pp_receiver_valid(receiver, group):
        return None
    if owner.fetch_cat(receiver.ID) is not receiver:
        raise records.StateError("The prophecy receiver is no longer registered")
    admitted = [
        (q, c)
        for q, c in candidates(owner, game, state, selected=selected)
        if q["id"] == quest_id and c["key"] == context_key
    ]
    if not admitted:
        return None
    if len(admitted) != 1:
        raise records.StateError("The prophecy context is ambiguous")
    quest, context = admitted[0]
    updated = deepcopy(state)
    notices = []

    def notice(_owner, _game, current, text, cats=(), kind="prophecy"):
        cats = [cat for cat in cats if cat]
        row = dict(
            moon=moon,
            text=text,
            kind=kind,
            ids=[str(cat.ID) for cat in cats],
            names={str(cat.ID): str(cat.name) for cat in cats},
        )
        current["active"].setdefault("journal", []).append(row)
        for cat in cats:
            current["active"].setdefault("names", {}).setdefault(
                str(cat.ID), str(cat.name)
            )
        notices.append(deepcopy(row))

    before = rng.getstate()
    local = random.Random()
    local.setstate(before)
    changed = _start(
        owner,
        game,
        updated,
        receiver,
        quest,
        local,
        context=context,
        notice=notice,
        save=lambda *_args: None,
    )
    if not changed:
        return None
    updated["active"]["ww_started_tick"] = clock.tick
    records.validate(updated, str(clan.name), moon)
    return CallPlan(
        clan,
        (moon, deepcopy(getattr(clan, "_ww_weekly_clock", None))),
        selected,
        state["revision"],
        updated,
        notices,
        before,
        local.getstate(),
        request=(str(receiver.ID), quest_id, context_key),
        player=clan.your_cat,
        leader=getattr(clan, "leader", None),
        runtime=getattr(game, "_wilder_worlds_runtime", None),
    )

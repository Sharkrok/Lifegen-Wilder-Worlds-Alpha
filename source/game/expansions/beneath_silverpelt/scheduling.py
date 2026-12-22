from copy import deepcopy
from dataclasses import replace
import random

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.services import rank
from . import records
from .calling import CallPlan, plan
from .eligibility import SILVERPELT, receiver_valid, available, candidates
from .receivers import pp_receiver_weight


def monthly_offer(owner, game, state, rng, *, selected):
    selected = frozenset(selected)
    if SILVERPELT not in selected:
        return None
    clan = game.clan
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    records.validate(state, str(clan.name), clock.moon)
    if (
        not clock.moon_boundary
        or state["processed_moon"] == clock.moon
        or state["active"]
    ):
        return None
    updated = deepcopy(state)
    updated["processed_moon"] = clock.moon
    before = rng.getstate()
    local = random.Random()
    local.setstate(before)

    def skipped():
        return CallPlan(
            clan,
            (clock.moon, deepcopy(getattr(clan, "_ww_weekly_clock", None))),
            selected,
            state["revision"],
            updated,
            [],
            before,
            local.getstate(),
            origin="lunar-offer",
            player=clan.your_cat,
            leader=getattr(clan, "leader", None),
            runtime=getattr(game, "_wilder_worlds_runtime", None),
        )

    group = current_group(clan.your_cat, clan)
    if group is None or not getattr(groups(clan)[group], "followingsc", True):
        return skipped()
    if state["last_given"] is not None and clock.moon - state["last_given"] < 24:
        return skipped()
    if local.random() >= 1 / 80:
        return skipped()
    pool = [
        cat
        for cat in owner.all_cats_list
        if member(cat, group) and receiver_valid(cat, group)
    ]
    if not pool:
        return skipped()
    receiver = local.choices(
        pool, weights=[pp_receiver_weight(cat) for cat in pool], k=1
    )[0]
    admitted = candidates(owner, game, updated, selected=selected)
    if not admitted:
        return skipped()
    quest, context = local.choice(admitted)
    healers = [
        cat
        for cat in owner.all_cats_list
        if available(cat, group) and rank(cat) == "medicine cat"
    ]
    foreign = [
        cat
        for cat in owner.all_cats_list
        if current_group(cat, clan) not in (None, group)
        and receiver_valid(cat, group)
        and rank(cat) in ("medicine cat", "medicine cat apprentice")
    ]
    if healers and foreign and local.random() < 0.01:
        receiver = local.choices(
            foreign, weights=[pp_receiver_weight(cat) for cat in foreign], k=1
        )[0]
    result = plan(
        owner,
        game,
        updated,
        receiver,
        quest["id"],
        context["key"],
        local,
        selected=selected,
    )
    if result is None:
        raise records.StateError("The prophecy context changed during lunar planning")
    return replace(result, rng_before=before, origin="lunar-offer", request=())

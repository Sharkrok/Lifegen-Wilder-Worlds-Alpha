"""Retained native family escape planning/effects; provenance retained privately."""

from . import vengeance_clans as vclans
from .vengeance_rules import vengeance_companions


def brook_vengeance_escape_plan(cat, owner, game, rng, *, group=None):

    group = str(cat.status.group_ID) if group is None else group
    local = [
        c
        for c in owner.all_cats_list
        if vclans.member(c, group) and vclans.on_site(c, game)
    ]
    relatives = lambda method: [str(i) for i in getattr(cat, method)()]
    siblings = relatives("get_siblings")
    close = [i for i in siblings if getattr(cat.relationships.get(i), "like", 0) >= 60]
    family = {
        "moons": cat.moons,
        "group": group,
        "mate_ids": list(cat.mate),
        "close_sibling_ids": close,
        "parent_ids": relatives("get_parents"),
        "kit_ids": relatives("get_children"),
    }
    consents = {}
    eligible = set(
        family["mate_ids"]
        + family["close_sibling_ids"]
        + (family["parent_ids"] if 6 <= cat.moons < 12 else [])
    )
    leader = vclans.officer(dict(home_group=group), owner, game)
    for companion in local:
        if companion.ID not in eligible or companion is leader:
            continue
        rel = companion.relationships.get(cat.ID)
        affinity = max(getattr(rel, "like", 0), getattr(rel, "romance", 0))
        consents[str(companion.ID)] = affinity >= 40 and rng.random() < 0.8
    snapshots = [
        {"id": str(c.ID), "group": group, "dead": False, "moons": c.moons}
        for c in local
    ]
    plan = {
        "fugitive_id": str(cat.ID),
        "companion_ids": vengeance_companions(family, snapshots, consents),
        "moon": int(game.clan.age),
        "home_group": group,
    }
    from .vengeance_escape_care import extend

    return extend(plan, owner, game, rng)


def brook_vengeance_escape(state, plan, owner, game, record):
    key = f"escape:{plan['fugitive_id']}:{plan['moon']}"
    if key in state.setdefault("applied_escapes", []):
        return False
    ids = list(dict.fromkeys([plan["fugitive_id"], *plan["companion_ids"]]))
    cats = [owner.fetch_cat(i) for i in ids]
    if plan.get("home_group", state["home_group"]) != state["home_group"] or any(
        not vclans.local(c, state) for c in cats
    ):
        return False
    from .vengeance_escape_care import error

    if error(plan, ids, owner, game):
        return False

    if any(c is game.clan.your_cat for c in cats) and not plan.get("player_approved"):
        state.setdefault("pending_escape_choices", {})[key] = plan
        return False
    from scripts.cat.enums import CatSocial, CatRank

    for cat in cats:
        if cat is vclans.officer(state, owner, game, "deputy"):
            from scripts.cat.enums import CatRank

            cat.rank_change(CatRank.WARRIOR)
            if state["home_group"] == "1":
                game.clan.deputy = None
        if cat.status.rank == CatRank.MEDICINE_CAT and state["home_group"] == "1":
            game.clan.remove_med_cat(cat)
        cat.leave_clan(CatSocial.LONER)
    state["applied_escapes"].append(key)
    state.setdefault("escaped_families", []).append(dict(plan, ids=ids))
    names = ", ".join(str(c.name) for c in cats)
    record(
        cats,
        game.clan.age,
        vclans.name(state, game),
        "vengeance_escape",
        f"{names} flee the occupied Clan to live as loners, escaping the new ruler's threats.",
        {"participant_ids": ids, "campaign_trial": state["trial_key"]},
    )
    return True

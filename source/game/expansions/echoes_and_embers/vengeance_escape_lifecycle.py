from . import vengeance_clans as vclans
from copy import deepcopy
from . import mentorship, spirit_loss, encounters, vengeance_assault


def inspect(state, key, plan, owner, game):
    from .vengeance_rules import vengeance_companions

    mentorship.require(
        isinstance(plan, dict)
        and type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and isinstance(plan.get("fugitive_id"), str)
        and isinstance(plan.get("companion_ids"), list)
        and not plan.get("player_approved")
        and key == "escape:" + plan["fugitive_id"] + ":" + str(plan["moon"])
        and type(plan.get("revision", 0)) is int
        and plan.get("revision", 0) >= 0,
        "The saved family escape needs review",
    )
    ids = [plan["fugitive_id"], *plan["companion_ids"]]
    mentorship.require(
        all(isinstance(i, str) and i for i in ids)
        and len(ids) == len(set(ids))
        and state["villain_id"] not in ids
        and (plan.get("control_id") is None or plan["control_id"] in ids),
        "The saved escape identities need review",
    )
    if key in state.get("applied_escapes", []) or any(
        "escape:" + r.get("fugitive_id", "") + ":" + str(r.get("moon")) == key
        for r in state.get("escaped_families", [])
    ):
        setattr(game, encounters.FAILED, game.clan)
        raise RuntimeError(
            "The saved escape already has applied movement. Reload the last save before continuing."
        )
    leader = vclans.officer(state, owner, game)
    if (
        state["stage"] != "occupation"
        or leader is None
        or leader.ID != state["villain_id"]
    ):
        return None, "occupation_ended"
    mentorship.require(
        type(state.get("occupation_moon")) is int
        and state["started_moon"] <= state["occupation_moon"] <= plan["moon"],
        "The saved escape predates the occupation and needs review",
    )
    available = lambda c: (
        c is not None
        and not c.dead
        and not c.faded
        and not spirit_loss.lost(c)
        and vclans.local(c, state)
        and vclans.on_site(c, game)
        and c is not leader
    )
    fugitive = owner.all_cats.get(plan["fugitive_id"])
    if not available(fugitive):
        return None, "fugitive_unavailable"
    local = [c for c in owner.all_cats_list if available(c)]
    relatives = lambda method: [str(i) for i in getattr(fugitive, method)()]
    close = [
        i
        for i in relatives("get_siblings")
        if getattr(fugitive.relationships.get(i), "like", 0) >= 60
    ]
    family = dict(
        moons=fugitive.moons,
        group=state["home_group"],
        mate_ids=list(fugitive.mate),
        close_sibling_ids=close,
        parent_ids=relatives("get_parents"),
        kit_ids=relatives("get_children"),
    )
    roster = [
        dict(id=c.ID, group=state["home_group"], dead=False, moons=c.moons)
        for c in local
    ]
    wanted = set(
        vengeance_companions(family, roster, {i: True for i in plan["companion_ids"]})
    )
    care = plan.get("dependent_care")
    if care is not None:
        mentorship.require(
            isinstance(care, dict)
            and care.get("version") == 1
            and isinstance(care.get("dependents"), dict),
            "The saved escape dependent-care plan needs review",
        )
        staying = care.get("staying", [])
        mentorship.require(
            isinstance(staying, list)
            and all(isinstance(i, str) and i in care["dependents"] and i not in ids for i in staying),
            "A kit cannot be listed both at home and on the journey.",
        )
        wanted.difference_update(staying)
        carrying = {fugitive.ID, *wanted}
        for identifier, parents in care["dependents"].items():
            mentorship.require(
                isinstance(identifier, str)
                and isinstance(parents, list)
                and all(isinstance(i, str) for i in parents),
                "The saved escape dependent identities need review",
            )
            if (
                identifier in plan["companion_ids"]
                and set(parents) & carrying
                and identifier in {cat.ID for cat in local}
                and owner.all_cats[identifier].moons < 6
            ):
                wanted.add(identifier)

    if wanted - set(plan["companion_ids"]):
        return None, "new_dependent_needs_new_plan"
    companions = [i for i in plan["companion_ids"] if i in wanted]
    from .vengeance_escape_care import error as care_error

    if reason := care_error(plan, [fugitive.ID, *companions], owner, game):
        return None, reason
    control = (
        game.clan.your_cat.ID
        if game.clan.your_cat.ID in [plan["fugitive_id"], *companions]
        else None
    )
    return dict(plan, companion_ids=companions, control_id=control), None


def reconcile(state, villain, owner, game, record):
    from .vengeance_direct import emit

    pending = state.get("pending_escape_choices", {})
    mentorship.require(
        isinstance(pending, dict), "The pending family choices need review"
    )
    changed = False
    for key, plan in list(pending.items()):
        fresh, reason = inspect(state, key, plan, owner, game)
        if fresh == plan:
            continue
        state.setdefault("retired_escape_choices", []).append(
            dict(
                key=key,
                proposal=deepcopy(plan),
                reason=reason or "family_or_controller_changed",
                moon=game.clan.age,
            )
        )
        if fresh is None:
            del pending[key]
        else:
            fresh["revision"] = plan.get("revision", 0) + 1
            pending[key] = fresh
        recipients = (
            [game.clan.your_cat]
            if fresh is not None and fresh["control_id"] is not None
            else []
        )
        callback = vclans.publisher(state, game, record)
        callback(
            recipients,
            game.clan.age,
            vclans.name(state, game),
            "vengeance_escape_context_changed",
            "The circumstances of a proposed family escape changed.",
            dict(
                key=key,
                reason=reason or "family_or_controller_changed",
                private_to_conspirators=True,
            ),
        )
        changed = True
    return changed


def advance(villain, key, owner, game, *, record=None):
    from . import vengeance_escape as escape

    value = vengeance_assault.owned(villain, key, owner, game)
    if (
        value["stage"] != "occupation"
        or vclans.officer(value, owner, game) is not villain
        or villain.dead
    ):
        return False
    pending = value.get("pending_escape_choices", {})
    mentorship.require(
        isinstance(pending, dict), "The pending family choices need review"
    )
    for escape_key, plan in sorted(
        pending.items(), key=lambda item: (item[1]["moon"], item[0])
    ):
        fresh, reason = inspect(value, escape_key, plan, owner, game)
        mentorship.require(
            fresh == plan and reason is None,
            "The escape family changed; review it before movement",
        )
        if fresh["control_id"] is None:
            request = escape.capture(villain, key, escape_key, owner, game)
            if escape.commit(request, "leave", owner, game, record=record):
                return True
    return False

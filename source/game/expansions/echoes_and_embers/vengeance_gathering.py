from . import vengeance_clans as vclans
from html import escape
from . import mentorship, encounters, vengeance_origin
from .vengeance_rules import vengeance_gathering_reveal
from .vengeance_direct import emit


def reveal(identifier, owner, game, *, record=None):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    runtime = game._wilder_worlds_runtime
    if not {"echoes-and-embers", "echoes-of-the-clans"} <= runtime.selected:
        return False
    encounters.ensure(game)
    from expansions.echoes_of_the_clans.state import current
    from expansions.echoes_of_the_clans.transaction import changing

    report = current(game, identifier)
    mentorship.require(report is not None, "The Gathering report changed")
    if (
        report.get("flow_version") != 2
        or report.get("visit_version") != 1
        or report.get("selection_committed") is not True
    ):
        return False
    if report.get("phase") not in ("active", "farewell", "completed", "absent"):
        return False
    if report.get("phase") == "absent" and report.get("resolved") is not True:
        return False
    cats = mentorship.population(owner)
    pending = []
    for villain in cats:
        registry = vengeance_origin.registry(villain, game.clan.age)
        if (
            registry is None
            or villain.dead
            or villain.faded
            or villain.status.is_outsider
            or str(villain.status.rank) != "leader"
        ):
            continue
        group = str(villain.status.group_ID)
        foreign = vclans.clans(game).get(group)
        if foreign is None or villain.ID not in report["delegations"].get(group, []):
            continue
        roles = report.get("attendance", {}).get(group, [])
        if not any(
            row.get("id") == villain.ID and row.get("role") == "leader" for row in roles
        ):
            continue
        for state in registry["campaigns"].values():
            if state["stage"] != "foreign_leader" or state.get(
                "first_gathering_reported"
            ):
                continue
            since = state.get("foreign_leadership_moon")
            mentorship.require(
                type(since) is int and state["started_moon"] <= since <= game.clan.age,
                "The foreign leadership date needs review",
            )
            if report["moon"] < since:
                continue
            if state.get("foreign_group") != group or state["home_group"] == group:
                continue
            delegates = [
                owner.all_cats.get(key)
                for key in report["delegations"].get(state["home_group"], [])
            ]
            mentorship.require(
                all(cat is not None for cat in delegates),
                "The witnessing Gathering delegates changed",
            )
            delegates = [cat for cat in delegates if not cat.dead and not cat.faded]
            if not delegates:
                continue
            text = vengeance_gathering_reveal(
                state,
                str(villain.name),
                str(foreign.name) + "Clan",
                str(vclans.name(state, game)) + "Clan",
            )
            if text:
                pending.append((villain, state, foreign, delegates, text))
    if not pending:
        return False
    flag = switch_get_value(Switch.saved_clan)
    try:
        with changing(owner, game):
            for villain, state, foreign, delegates, text in pending:
                from wilder_worlds_core.clan_relations import change

                delta = change(
                    game, state["home_group"], vclans.group(foreign, game), -10
                )
                for observer in delegates:
                    rel = observer.create_one_relationship(villain)
                    rel.like -= 10
                    rel.trust -= 10
                details = dict(
                    gathering_id=identifier,
                    gathering_moon=report["moon"],
                    foreign_group=vclans.group(foreign, game),
                    witness_ids=[cat.ID for cat in delegates],
                    clan_relations_delta=delta,
                )
                vclans.publisher(state, game, record)(
                    [villain, *delegates],
                    report["moon"],
                    vclans.name(state, game),
                    "vengeance_gathering",
                    text,
                    details,
                )
                report["summary"] += "<br><br>" + escape(text)
                report.setdefault("vengeance_reveals", []).append(
                    dict(details, villain_id=villain.ID, trial_key=state["trial_key"])
                )
                state["first_gathering_reported"] = True
                state["first_gathering_report_id"] = identifier
            switch_set_value(Switch.saved_clan, False)
    except BaseException:
        switch_set_value(Switch.saved_clan, flag)
        raise
    return True

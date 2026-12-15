from html import escape

from wilder_worlds_core.clan_relations import groups, score, change
from wilder_worlds_core.hearing_jurisdiction import member
from wilder_worlds_core.services import rank
from .leaders import attending_officials
from .selection import _guard, _authority, tick
from .state import read, player_group
from .transaction import changing

KEY = "patrol_agendas"
KINDS = ("hunting", "border", "med")
LABELS = {"hunting": "Hunting report", "border": "Border report", "med": "Herb report"}
SEASONS = {
    "Newleaf": ("Newleaf hunting", "Newleaf patrol routes", "New growth"),
    "Greenleaf": ("Greenleaf hunting", "Summer patrol routes", "Summer herbs"),
    "Leaf-fall": (
        "Hunting before leaf-bare",
        "Autumn patrol routes",
        "Herbs before leaf-bare",
    ),
    "Leaf-bare": ("Leaf-bare hunting", "Winter patrol routes", "Leaf-bare herbs"),
}
TASKS = {
    "hunting": "bring a returning hunting patrol’s account of its outing and catch",
    "border": "bring a returning border patrol’s account of its route and encounters",
    "med": "ask the medicine cats for a returning herb-gathering patrol’s account of its search",
}


def _matches(plan, patrol):
    kinds = patrol.get("patrol_types", ())
    expected = ("med", "herb_gathering") if plan["kind"] == "med" else (plan["kind"],)
    return (
        patrol.get("public") is True
        and patrol.get("path") == "proceed"
        and bool(set(expected).intersection(kinds))
        and patrol.get("group") == plan["group"]
        and isinstance(patrol.get("source_journal"), str)
        and patrol.get("id") == "journal|" + patrol["source_journal"]
        and patrol["id"] not in plan["prior_patrols"]
        and type(patrol.get("week")) is int
        and patrol["moon"] * 4 + patrol["week"] >= plan["created_tick"]
    )


def _in_time(plan, patrol, meeting, reports):
    # A patrol can meet its deadline even if the Clans have to wait until
    # next season to trade news. Never reopen a request that already expired.
    due = plan["due_moon"]
    heard = meeting["moon"]
    return (
        patrol["moon"] <= min(due, heard)
        and not any(due <= row["moon"] < heard for row in reports)
    )


def review(state, moon):

    plans = state.get(KEY, [])
    reports = {row.get("id"): row for row in state.get("reports", [])}
    patrols = {row["id"]: row for row in state.get("patrol_reports", [])}

    def require(value):
        if not value:
            raise ValueError("Saved Gathering patrol requests need review")

    require(isinstance(plans, list))
    seen = set()
    for row in plans:
        require(
            isinstance(row, dict)
            and row.get("schema") == 1
            and type(row["schema"]) is int
        )
        require(
            all(
                isinstance(row.get(key), str) and row[key]
                for key in (
                    "id",
                    "gathering",
                    "group",
                    "partner",
                    "clan",
                    "partner_clan",
                    "title",
                    "task",
                    "context",
                    "season",
                )
            )
        )
        require(
            row["id"] not in seen
            and row.get("kind") in KINDS
            and row.get("status") in ("open", "received", "unconfirmed")
        )
        seen.add(row["id"])
        origin = reports.get(row["gathering"])
        require(
            origin is not None
            and row["group"] != row["partner"]
            and {row["group"], row["partner"]} <= set(origin["labels"])
        )
        require(
            type(row.get("created_tick")) is int
            and origin["moon"] * 4 <= row["created_tick"] < (origin["moon"] + 1) * 4
            and type(row.get("due_moon")) is int
            and row["due_moon"] == origin["moon"] + 2
        )
        prior = row.get("prior_patrols")
        require(
            isinstance(prior, list)
            and len(prior) == len(set(prior))
            and all(isinstance(key, str) and key in patrols for key in prior)
        )
        for key, group in (("official", row["group"]), ("requester", row["partner"])):
            cat = row.get(key)
            require(
                isinstance(cat, dict)
                and all(
                    isinstance(cat.get(k), str) and cat[k]
                    for k in ("id", "name", "role")
                )
                and cat["role"] in ("leader", "deputy")
                and any(
                    all(record.get(k) == cat[k] for k in ("id", "name", "role"))
                    for record in origin["attendance"].get(group, ())
                )
            )
        coordinator = row.get("coordinator")
        require(
            isinstance(coordinator, dict)
            and all(
                isinstance(coordinator.get(k), str) and coordinator[k]
                for k in ("id", "name", "role")
            )
            and coordinator["role"] in ("leader", "deputy")
        )
        receipt = row.get("receipt")
        if row["status"] == "received":
            require(isinstance(receipt, dict))
            patrol = patrols.get(receipt.get("patrol"))
            meeting = reports.get(receipt.get("gathering"))
            require(
                patrol is not None
                and meeting is not None
                and meeting["moon"] <= moon
                and meeting["moon"] > origin["moon"]
                and _matches(row, patrol)
                and _in_time(row, patrol, meeting, reports.values())
                and type(patrol.get("reported_at")) is int
                and patrol["reported_at"] <= meeting["moon"]
                and isinstance(receipt.get("text"), str)
                and isinstance(receipt.get("changes"), list)
                and type(receipt.get("clan_change")) is int
            )
            for key, group in (("speaker", row["group"]), ("listener", row["partner"])):
                require(
                    any(
                        cat["id"] == receipt.get(key)
                        for cat in attending_officials(meeting, group)
                    )
                )
        else:
            require(receipt is None)
        if row["status"] == "unconfirmed":
            last = reports.get(row.get("closed_at"))
            require(last is not None and row["due_moon"] <= last["moon"] <= moon)
        if "closed_reason" in row:
            require(
                row["status"] == "unconfirmed"
                and isinstance(row["closed_reason"], str)
                and bool(row["closed_reason"])
            )
    for report in reports.values():
        if "agenda_prepared" in report:
            require(type(report["agenda_prepared"]) is bool)
        updates = report.get("agenda_updates", [])
        require(isinstance(updates, list))
        for update in updates:
            require(
                isinstance(update, dict)
                and update.get("id") in seen
                and isinstance(update.get("text"), str)
                and update.get("status") in ("open", "received", "unconfirmed")
            )


def _official(owner, game, report, group):
    for row in attending_officials(report, group):
        cat = owner.all_cats.get(row["id"])
        if (
            cat is not None
            and member(cat, group)
            and not getattr(cat, "faded", False)
            and rank(cat) == row["role"]
        ):
            return cat, dict(id=row["id"], name=row["name"], role=row["role"])
    return None


def _choices(owner, game, report):
    home = player_group(report)
    official = _official(owner, game, report, home)
    if (
        official is None
        or report.get("moon") != game.clan.age
        or not report.get("selection_committed")
        or report.get("phase") not in ("active", "absent")
    ):
        return []
    state = read(game)
    if any(
        row["group"] == home
        and (row["status"] == "open" or row["gathering"] == report["id"])
        for row in state.get(KEY, ())
    ):
        return []
    partners = [
        (score(game.clan, home, group), group)
        for group in report["labels"]
        if group != home and _official(owner, game, report, group) is not None
    ]
    partners = sorted((value for value in partners if value[0] >= 10), reverse=True)
    season = str(game.clan.current_season)
    if not partners or season not in SEASONS:
        return []
    result = []
    for index, kind in enumerate(KINDS):
        if any(
            row["group"] == home
            and row["season"] == season
            and row["kind"] == kind
            and report["moon"] - row["created_tick"] // 4 < 12
            for row in state.get(KEY, ())
        ):
            continue
        if kind == "med" and not any(
            member(cat, home)
            and rank(cat) == "medicine cat"
            and not getattr(cat, "faded", False)
            for cat in owner.all_cats_list
        ):
            continue
        result.append((kind, SEASONS[season][index], partners[0][1]))
    return result


def options(owner, game, report):
    if report.get("phase") != "active" or str(game.clan.your_cat.ID) not in report.get(
        "selection", {}
    ).get(player_group(report), {}).get("authority", ()):
        return []
    return _choices(owner, game, report)


def _note(report, plan, text):
    report.setdefault("agenda_updates", []).append(
        dict(id=plan["id"], status=plan["status"], text=text)
    )
    report["summary"] += "<br><br><b>Plans and reports</b><br>" + escape(text)


def _create(owner, game, report, kind, *, actor=None):
    kind, title, partner = next(
        row for row in _choices(owner, game, report) if row[0] == kind
    )
    group = player_group(report)
    official, saved = _official(owner, game, report, group)
    if actor is not None:
        saved = next(
            dict(id=row["id"], name=row["name"], role=row["role"])
            for row in attending_officials(report, group)
            if row["id"] == str(actor.ID) and row["role"] == rank(actor)
        )
        official = actor
    partner_cat, requester = _official(owner, game, report, partner)
    deputy = next(
        (
            cat
            for row in attending_officials(report, group)
            if row["role"] == "deputy"
            and (cat := owner.all_cats.get(row["id"])) is not None
            and member(cat, group)
            and not getattr(cat, "faded", False)
            and rank(cat) == "deputy"
        ),
        official,
    )
    clan = groups(game.clan)[group]
    biome = str(
        getattr(clan, "override_biome", None) or getattr(clan, "biome", "")
    ).strip()
    context = (
        biome.capitalize() + " territory"
        if biome
        else report["labels"][group] + " territory"
    )
    state = read(game)
    plan = dict(
        schema=1,
        id=report["id"] + "|" + group,
        gathering=report["id"],
        created_tick=tick(game),
        due_moon=report["moon"] + 2,
        group=group,
        partner=partner,
        clan=report["labels"][group],
        partner_clan=report["labels"][partner],
        official=saved,
        requester=requester,
        coordinator=dict(id=str(deputy.ID), name=str(deputy.name), role=rank(deputy)),
        season=str(game.clan.current_season),
        context=context,
        kind=kind,
        title=title,
        task=TASKS[kind],
        prior_patrols=[
            row["id"]
            for row in state.get("patrol_reports", ())
            if type(row.get("week")) is int
            and row["moon"] * 4 + row["week"] >= tick(game)
        ],
        status="open",
    )
    state.setdefault(KEY, []).append(plan)
    from .social import relationship, log_exchange, effect_text

    changes = [
        relationship(official, partner_cat, {"respect": 1}),
        relationship(partner_cat, official, {"respect": 1}),
    ]
    plan["arrangement_changes"] = changes
    text = (
        f"{saved['name']} and {requester['name']} agree to compare patrol reports. "
        f"{plan['coordinator']['name']} will {plan['task']} from {context} to a later Gathering. "
        "Each Clan has two moons to send a patrol on its own territory. They’ll share the news when they next meet. "
        + effect_text([saved["name"], requester["name"]], changes)
    )
    log_exchange(official, partner_cat, text)
    report.setdefault("social", []).append(
        dict(ids=[str(official.ID), str(partner_cat.ID)], changes=changes, text=text)
    )
    _note(report, plan, text)
    return plan


def choose(owner, game, identifier, kind, *, expected_clan, expected_tick):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    _authority(report, game)
    if kind not in [row[0] for row in options(owner, game, report)]:
        raise ValueError("This Gathering patrol request is no longer available")
    with changing(owner, game):
        _create(owner, game, report, kind, actor=game.clan.your_cat)
        read(game)
    return report


def prepare(owner, game, report):

    if report.get("agenda_prepared") or report["moon"] != game.clan.age:
        return
    state = read(game)
    for plan in state.get(KEY, ()):
        if plan["status"] != "open" or plan["gathering"] == report["id"]:
            continue
        home = _official(owner, game, report, plan["group"])
        other = _official(owner, game, report, plan["partner"])
        if home is None or other is None:
            if report["moon"] >= plan["due_moon"]:
                missing = [
                    report["labels"][group]
                    for group, official in (
                        (plan["group"], home),
                        (plan["partner"], other),
                    )
                    if official is None
                ]
                text = (
                    f"The request about {plan['title'].lower()} ends without a confirmed exchange. "
                    f"There is no attending leader or deputy for {' and '.join(missing)} to complete the follow-up."
                )
                plan.update(
                    status="unconfirmed", closed_at=report["id"], closed_reason=text
                )
                _note(report, plan, text)
            continue
        candidates = [
            row
            for row in state.get("patrol_reports", ())
            if _matches(plan, row) and _in_time(plan, row, report, state["reports"])
        ]
        if candidates:
            from .social import relationship, log_exchange, effect_text

            patrol = min(
                candidates, key=lambda row: (row["moon"], row["week"], row["id"])
            )
            speaker, listener = home[0], other[0]
            changes = [
                relationship(speaker, listener, {"trust": 1, "respect": 1}),
                relationship(listener, speaker, {"trust": 1, "respect": 1}),
            ]
            clan_change = change(game, plan["group"], plan["partner"], 1)
            party = ", ".join(cat["name"] for cat in patrol["participants"])
            text = (
                f"{speaker.name} follows up on {plan['title'].lower()} with {listener.name}. "
                f"The patrol of {party} returned from {patrol['territory']} in moon {patrol['moon']}, "
                f"week {patrol['week'] + 1}: {patrol['outcome']}"
            )
            text += " " + effect_text([str(speaker.name), str(listener.name)], changes)
            if clan_change:
                text += " Relations between their Clans improve."
            if patrol.get("reported_at") is None:
                patrol["reported_at"] = report["moon"]
            plan.update(
                status="received",
                receipt=dict(
                    gathering=report["id"],
                    patrol=patrol["id"],
                    speaker=str(speaker.ID),
                    listener=str(listener.ID),
                    text=text,
                    changes=changes,
                    clan_change=clan_change,
                ),
            )
            log_exchange(speaker, listener, text)
            report.setdefault("social", []).append(
                dict(
                    ids=[str(speaker.ID), str(listener.ID)], changes=changes, text=text
                )
            )
        elif report["moon"] >= plan["due_moon"]:
            text = (
                f"{home[0].name} has no returning {LABELS[plan['kind']].lower()} to share with "
                f"{other[0].name}. Their request about {plan['title'].lower()} ends without a confirmed report."
            )
            plan.update(
                status="unconfirmed", closed_at=report["id"], closed_reason=text
            )
        else:
            text = (
                f"{home[0].name} has not yet brought the requested {LABELS[plan['kind']].lower()} "
                f"to {other[0].name}. They will ask again at the next Gathering."
            )
        _note(report, plan, text)
    report["agenda_prepared"] = True
    choices = _choices(owner, game, report)
    authority = (
        report.get("selection", {}).get(player_group(report), {}).get("authority", ())
    )
    if choices and str(game.clan.your_cat.ID) not in authority:
        preferred = (
            "hunting"
            if str(game.clan.current_season) == "Leaf-bare"
            else (
                "med"
                if any(
                    row.get("key", "").startswith("outbreak|")
                    and row.get("group") == player_group(report)
                    for row in report.get("facts", ())
                )
                else "border"
            )
        )
        _create(
            owner,
            game,
            report,
            next((kind for kind, _, _ in choices if kind == preferred), choices[0][0]),
        )
    read(game)


def briefing(game, row):

    if row.get("status") not in ("planned", "active"):
        return ""
    plans = [
        plan
        for plan in (read(game) or {}).get(KEY, ())
        if plan["status"] == "open"
        and game.clan.age <= plan["due_moon"]
        and plan["group"] == row.get("group")
        and plan["kind"] == row.get("kind")
    ]
    return " ".join(
        f"{plan['coordinator']['name']} has asked for this kind of patrol’s report "
        f"for a Gathering discussion with {plan['partner_clan']}."
        for plan in plans
    )

from wilder_worlds_core.clan_foundation import calendar_moon
from html import escape

from wilder_worlds_core.clan_relations import groups, score, change
from wilder_worlds_core.hearing_jurisdiction import member
from wilder_worlds_core.services import rank
from wilder_worlds_core.gathering_privacy import visible_facts
from wilder_worlds_core import border_accounts
from wilder_worlds_core.patrol_evidence import PRIVATE_VISITS
from .border_findings import OPEN as UNSETTLED, valid_boundary
from .leaders import attending_officials
from .selection import _guard, _authority, tick
from .state import read, player_group
from .transaction import changing
from .territorial import border_warnings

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
PATROLS = {"hunting": "hunting patrol", "border": "border patrol", "med": "herb patrol"}

# These are questions the Clans can ask before anyone has gone out.
# Only the patrol journal can tell us what the cats actually found.
QUESTIONS = {
    "Newleaf": (
        "Where is prey starting to return?",
        "How have the border paths held up since leaf-bare?",
        "Which herbs have started coming up?",
    ),
    "Greenleaf": (
        "Where are the best hunting spots this greenleaf?",
        "Which parts of the border need marking again?",
        "Which herbs can the medicine cats gather for leaf-bare?",
    ),
    "Leaf-fall": (
        "Where can the Clan still find prey before leaf-bare?",
        "Which border paths might be hard to use in leaf-bare?",
        "Which herbs can the medicine cats still find before the first frost?",
    ),
    "Leaf-bare": (
        "Where can the Clan find prey in leaf-bare?",
        "Which border paths can the patrols still use?",
        "Which herbs can the medicine cats still find in leaf-bare?",
    ),
}


TERRITORY_QUESTIONS = {
    "Forest": (
        "Where are the squirrels feeding this greenleaf?",
        "Can patrols still follow the forest border under the fallen leaves?",
        "Where are the first herbs coming up under the trees?",
    ),
    "Mountainous": (
        "Where can we hunt on the slopes in greenleaf?",
        "Which trails along the ridge can patrols use before the snow comes?",
        "Are any herbs coming up on the sunny slopes yet?",
    ),
    "Plains": (
        "Where can we find rabbits in the long grass?",
        "Where can a patrol take shelter on the moor before leaf-bare?",
        "Which herbs are coming up on the moor?",
    ),
    "Beach": (
        "What can a patrol catch along the shore in greenleaf?",
        "Which stretches of the border are safe to cross at high tide?",
        "Which herbs are growing above the tide line?",
    ),
}


def _outbreak(report):
    group = player_group(report)
    if any(
        row.get("kind") == "outbreak"
        and row.get("key") == f"outbreak|{group}|{report['moon']}"
        and row.get("decision") == "shared"
        for row in report.get("disclosures", ())
    ):
        return True
    return any(
        row.get("key", "").startswith("outbreak|") and row.get("group") == group
        for row in visible_facts(report)
    )


def _empty_pile(report):
    return any(
        row.get("key", "").startswith("prey|") and row.get("group") == player_group(report)
        for row in report.get("facts", ())
    )


def _missing_herbs(report):
    # Herb keys end in the missing plants and the moon. A neighboring
    # Clan also has its group ID in front of the plant names.
    for row in report.get("facts", ()):
        if row.get("group") != player_group(report):
            continue
        key = row.get("key", "")
        if key.startswith("herb|") and key.count("|") >= 2:
            return tuple(name for name in key.rsplit("|", 2)[1].split(",") if name)
    return ()


def _biome(game, group):
    clan = groups(game.clan)[group]
    return str(getattr(clan, "override_biome", None) or getattr(clan, "biome", "")).strip()


def _warning(state, report, partner=None):
    if not state.get("agreements"):
        return None
    home = player_group(report)
    used = {plan.get("warning") for plan in state.get(KEY, ())}
    for warning in border_warnings(state, home, report["moon"]):
        if warning["key"] in used:
            continue
        if partner is None or _heard_warning(state, warning, home, partner):
            return warning
    return None


def _heard_warning(state, warning, home, partner):
    return any(
        meeting.get("moon") == warning["since"]
        and all(meeting.get("attendance", {}).get(g) for g in (home, partner))
        for meeting in state["reports"]
    )


def _boundary(state, report, partners):
    # Keep the two sides of a dispute together. An agreement on another
    # stretch of the same border doesn't tell us where this line runs.
    home = player_group(report)
    latest = {}
    for row in state.get("patrol_reports", ()):
        other = row.get("border_group")
        if (
            row.get("boundary") not in (*UNSETTLED, "agreed")
            or row.get("group") != home or other not in partners
            or not valid_boundary(row)
            or row.get("reported_at") != report["moon"]
            or not row.get("public") or row.get("path") != "proceed"
            or not all(report["attendance"].get(g) for g in (home, other))
        ):
            continue
        site = (other, row["territory"])
        # The journal records weeks, so a tie can't prove the dispute ended.
        stamp = (row["moon"], row["week"], row["boundary"] in UNSETTLED)
        if site not in latest or stamp > latest[site][0]:
            latest[site] = stamp, row
    pending = (item for item in latest.values() if item[1]["boundary"] in UNSETTLED)
    return max(pending, key=lambda item: item[0], default=(None, None))[1]


def _scouting_source(row, kind):
    if (
        not row.get("border_site")
        or not isinstance(row.get("source_journal"), str) or not row["source_journal"]
        or row.get("id") != "journal|" + row["source_journal"]
        or type(row.get("week")) is not int or not 0 <= row["week"] < 4
    ):
        return False
    finding = border_accounts.far_border(row)
    if kind == "hunting":
        # Only the outer border can be picked on the hunting screen.
        return row.get("border_kind") == "outer" and finding in border_accounts.HUNTING_SIGNS
    return kind == "border" and finding in border_accounts.UNFINISHED


def _scouting(state, report, kind):
    if not state.get("patrol_reports") or "moon" not in report:
        return None
    home = player_group(report)
    used = {plan.get("scout_report") for plan in state.get(KEY, ())}
    rows = state.get("patrol_reports", ())
    candidates = []
    for row in rows:
        if (
            row.get("group") != home or row.get("reported_at") != report["moon"]
            or row["id"] in used or not _scouting_source(row, kind)
            or not 0 <= report["moon"] - row["moon"] <= 2
        ):
            continue
        # A second patrol might have finished the route before the Gathering.
        if kind == "border" and any(
            later.get("group") == home and later.get("border_site") == row["border_site"]
            and border_accounts.far_border(later) in border_accounts.COVERED
            and (later["moon"], later["week"]) > (row["moon"], row["week"])
            for later in rows
        ):
            continue
        candidates.append(row)
    return max(candidates, key=lambda r: (r["moon"], r["week"], r["id"]), default=None)


def _scouting_question(row, kind):
    site = row["territory"]
    if kind == "border":
        return f"Can another patrol check the rest of the route at {site}?"
    return {
        "seed": f"Has the seed brought any prey to {site}?",
        "fresh_grass": f"Is anything feeding on the new grass at {site}?",
        "birds": f"Are the birds still feeding at {site}?",
        "snow": f"Can your hunters pick up that prey scent again at {site}?",
    }[border_accounts.far_border(row)]


def question(game, report, kind, *, partner=None):
    if kind in ("border", "hunting"):
        state = read(game) or {}
    if kind == "border":
        warning = _warning(state, report, partner)
        if warning:
            animal = warning["species"]
            return f"Has anyone seen signs of {animal} activity around {warning['territory']}?"

        partners = report.get("labels", {}) if partner is None else (partner,)
        boundary = _boundary(state, report, partners)
        if boundary:
            site = boundary["territory"]
            if boundary["boundary"] == "unclear":
                return f"Can your patrol still make out the old scent line at {site}?"
            return f"Will you send a patrol to check the disputed marks at {site}?"
    if kind in ("hunting", "border"):
        scout = _scouting(state, report, kind)
        if scout:
            return _scouting_question(scout, kind)
    if kind == "med":
        if _outbreak(report):
            return "With so many cats ill, which herbs can the medicine cats still gather?"
        herbs = _missing_herbs(report)
        if herbs:
            if len(herbs) > 2:
                return "Which of the missing herbs can the medicine cats bring back?"
            names = " or ".join(name.replace("_", " ") for name in herbs)
            return f"Where can the medicine cats find more {names}?"
    if kind == "hunting" and _empty_pile(report):
        return "The fresh-kill pile is empty. Where can we still catch prey?"
    season = str(game.clan.current_season)
    index = KINDS.index(kind)
    local = TERRITORY_QUESTIONS.get(_biome(game, player_group(report)))
    if local and season == ("Greenleaf", "Leaf-fall", "Newleaf")[index]:
        return local[index]
    return QUESTIONS[season][index]


def deadline(plan, clan=None):
    route = ""
    if "boundary_report" in plan:
        route = f" to {plan['context']} on the border with {plan['partner_clan']}"
    elif "warning" in plan or "scout_report" in plan:
        route = f" to {plan['context']}"
    article = "an" if plan["kind"] == "med" else "a"
    due = calendar_moon(clan, plan["due_moon"])
    return f"Send {article} {PATROLS[plan['kind']]}{route} by moon {due}."


def _matches(plan, patrol):
    kinds = patrol.get("patrol_types", ())
    expected = ("med", "herb_gathering") if plan["kind"] == "med" else (plan["kind"],)
    return (
        patrol.get("public") is True
        and patrol.get("path") == "proceed"
        and patrol.get("patrol_id") not in PRIVATE_VISITS
        and ("warning" not in plan or patrol.get("territory") == plan["context"])
        and (
            "scout_report" not in plan
            or (
                patrol.get("border_site") == plan["site_id"]
                and patrol.get("id") != plan["scout_report"]
                and (plan["kind"] != "hunting" or patrol.get("border_kind") == "outer")
            )
        )
        and (
            "boundary_report" not in plan
            or (
                patrol.get("territory") == plan["context"]
                and patrol.get("border_group") == plan["partner"]
            )
        )
        and bool(set(expected).intersection(kinds))
        and patrol.get("group") == plan["group"]
        and isinstance(patrol.get("source_journal"), str)
        and bool(patrol["source_journal"])
        and patrol.get("id") == "journal|" + patrol["source_journal"]
        and patrol["id"] not in plan["prior_patrols"]
        and type(patrol.get("week")) is int
        and 0 <= patrol["week"] < 4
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
    used_warnings = set()
    used_boundaries = set()
    used_scouts = set()
    agreements = {item["key"]: item for item in state.get("agreements", ())}
    attendance = {
        meeting["moon"]: meeting.get("attendance", {})
        for meeting in reports.values() if "moon" in meeting
    }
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
        if "question" in row:
            require(isinstance(row["question"], str) and row["question"].strip())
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
        if "warning" in row:
            key = row["warning"]
            require(row["kind"] == "border" and isinstance(key, str) and key not in used_warnings)
            warning = agreements.get(key)
            source_id, _, animal = key.rpartition("|")
            source = patrols.get(source_id)
            require(
                warning is not None
                and source is not None
                and warning["since"] <= origin["moon"] <= warning["until"]
                and warning["territory"] == row["context"] == source["territory"]
                and warning["species"] == animal
                and source.get("group") == row["group"]
                and source.get("reported_at") == warning["since"]
                and source.get("public") is True
                and source.get("patrol_id") not in PRIVATE_VISITS
                and any(
                    t["species"] == animal and t["status"] != "confirmed eliminated"
                    for t in source["threats"]
                )
                and all(attendance.get(warning["since"], {}).get(g)
                        for g in (row["group"], row["partner"]))
            )
            used_warnings.add(key)
        if "boundary_report" in row:
            key = row["boundary_report"]
            require(isinstance(key, str) and key not in used_boundaries)
            source = patrols.get(key)
            require(
                source is not None and row["kind"] == "border" and "warning" not in row
                and source.get("boundary") in UNSETTLED
                and valid_boundary(source)
                and source.get("group") == row["group"]
                and source.get("border_group") == row["partner"]
                and source["territory"] == row["context"]
                and source.get("reported_at") == origin["moon"]
                and source.get("public") is True
                and source.get("path") == "proceed"
            )
            used_boundaries.add(key)
        if "scout_report" in row or "site_id" in row:
            key = row.get("scout_report")
            require(isinstance(key, str) and key not in used_scouts)
            source = patrols.get(key)
            require(
                source is not None and _scouting_source(source, row["kind"])
                and source["group"] == row["group"]
                and source["territory"] == row["context"]
                and source["border_site"] == row.get("site_id")
                and source.get("reported_at") == origin["moon"]
                and 0 <= origin["moon"] - source["moon"] <= 2
                and not {"warning", "boundary_report"}.intersection(row)
            )
            used_scouts.add(key)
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
        partner = partners[0][1]
        if kind == "border":
            warning = _warning(state, report)
            willing = {group for _, group in partners}
            boundary = _boundary(state, report, willing)
            if boundary:
                partner = boundary["border_group"]
            if warning:
                partner = next(
                    (group for _, group in partners if _heard_warning(state, warning, home, group)),
                    partner,
                )
        result.append((kind, SEASONS[season][index], partner))
    return result


def options(owner, game, report):
    if report.get("phase") != "active" or str(game.clan.your_cat.ID) not in report.get(
        "selection", {}
    ).get(player_group(report), {}).get("authority", ()):
        return []
    return _choices(owner, game, report)


def _note(report, plan, text, *, recap=None):
    report.setdefault("agenda_updates", []).append(
        dict(id=plan["id"], status=plan["status"], text=recap or text)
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
    biome = _biome(game, group)
    context = (
        biome.capitalize() + " territory"
        if biome
        else report["labels"][group] + " territory"
    )
    state = read(game)
    warning = _warning(state, report, partner) if kind == "border" else None
    boundary = None
    if kind == "border" and not warning:
        boundary = _boundary(state, report, (partner,))
    scout = None
    if kind in ("hunting", "border") and not warning and not boundary:
        scout = _scouting(state, report, kind)
        if scout:
            context = scout["territory"]
            title = "Check the hunting grounds" if kind == "hunting" else "Finish the border route"
    if boundary:
        context = boundary["territory"]
        title = "Check the boundary"
    if warning:
        context = warning["territory"]
        title = warning["species"].capitalize() + " watch"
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
        task=f"bring back a report from a {PATROLS[kind]}",
        question=question(game, report, kind, partner=partner),
        prior_patrols=[
            row["id"]
            for row in state.get("patrol_reports", ())
            if type(row.get("week")) is int
            and row["moon"] * 4 + row["week"] >= tick(game)
        ],
        status="open",
    )
    if scout:
        plan["scout_report"] = scout["id"]
        plan["site_id"] = scout["border_site"]
    if warning:
        plan["warning"] = warning["key"]
    if boundary:
        plan["boundary_report"] = boundary["id"]
    state.setdefault(KEY, []).append(plan)
    from .social import relationship, log_exchange, effect_text

    changes = [
        relationship(official, partner_cat, {"respect": 1}),
        relationship(partner_cat, official, {"respect": 1}),
    ]
    plan["arrangement_changes"] = changes
    question_text = f"{requester['name']} asks {saved['name']}, “{plan['question']}”"
    article = "an" if kind == "med" else "a"
    route = ""
    if (scout or warning or boundary) and context not in plan["question"]:
        route = f" from {context}"
    request = (
        f"{plan['coordinator']['name']} needs {article} {PATROLS[kind]} "
        f"to report back{route} by moon {calendar_moon(game.clan, plan['due_moon'])}."
    )
    effect = effect_text([saved["name"], requester["name"]], changes)
    text = f"{question_text} {request} {effect}"
    log_exchange(official, partner_cat, text)
    report.setdefault("social", []).append(
        dict(
            ids=[str(official.ID), str(partner_cat.ID)],
            changes=changes,
            text=f"{question_text} {effect}",
        )
    )
    _note(report, plan, text, recap=f"{plan['partner_clan']} asks, “{plan['question']}” {request}")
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


def _preferred(game, report, official):
    if _outbreak(report):
        return "med"
    if _empty_pile(report):
        return "hunting"
    if _missing_herbs(report):
        return "med"
    state = read(game) or {}
    if _warning(state, report) or _boundary(state, report, report.get("labels", ())):
        return "border"
    for kind in ("hunting", "border"):
        if _scouting(state, report, kind):
            return kind
    if str(game.clan.current_season) == "Leaf-bare":
        return "hunting"
    trait = str(getattr(getattr(official, "personality", None), "trait", "")).lower()
    if trait in ("compassionate", "caring", "empathetic"):
        return "med"
    if trait in ("responsible", "thoughtful", "patient"):
        return "hunting"
    return "border"


def _sighting(plan, patrol):
    species = plan["warning"].rsplit("|", 1)[1]
    return any(threat["species"] == species for threat in patrol["threats"])


def _answer(plan, candidates, reports):
    if plan["kind"] == "border":
        if "warning" in plan:
            # An unrelated patrol on this route can report back, but only
            # a matching encounter tells the Clans more about the animal.
            return max(
                candidates,
                key=lambda row: (_sighting(plan, row), row["moon"], row["week"]),
            )
        if "scout_report" in plan:
            return max(candidates, key=lambda row: (
                border_accounts.far_border(row) in border_accounts.COVERED,
                border_accounts.far_border(row) in border_accounts.UNFINISHED,
                row["moon"], row["week"],
            ))
        if "boundary_report" in plan:
            # A patrol may renew the scent after the two sides met.
            # Only their meeting tells us what they agreed to.
            return max(
                candidates,
                key=lambda row: (
                    row.get("boundary") in (*UNSETTLED, "agreed"),
                    "boundary" in row, row["moon"], row["week"],
                    row.get("boundary") in UNSETTLED,
                ),
            )
        return min(candidates, key=lambda row: (row["moon"], row["week"], row["id"]))

    origin = next(report for report in reports if report["id"] == plan["gathering"])
    wanted = set(_missing_herbs(origin)) if not _outbreak(origin) else set()

    def relevance(row):
        # A later outing can answer a question the first patrol couldn't.
        # If no one brought anything back, the last search still counts.
        found = row["effects"].get("gathered", {})
        if plan["kind"] == "hunting":
            match = int(bool(found.get("prey")))
        else:
            plants = found.get("herbs", {})
            match = len(wanted.intersection(plants)) if wanted else int(bool(plants))
        return match, row["moon"], row["week"]

    return max(candidates, key=relevance)


def prepare(owner, game, report, *, automatic=False):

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
                    report["labels"].get(group, plan["clan"] if group == plan["group"] else plan["partner_clan"])
                    for group, official in (
                        (plan["group"], home),
                        (plan["partner"], other),
                    )
                    if official is None
                ]
                text = (
                    f"The Clans couldn't share the {LABELS[plan['kind']].lower()}. "
                    f"No leader or deputy came from {' or '.join(missing)}."
                )
                plan.update(
                    status="unconfirmed", closed_at=report["id"], closed_reason=text
                )
                _note(report, plan, text)
            continue
        candidates = [
            row
            for row in state.get("patrol_reports", ())
            if not border_accounts.private(row)
            and _matches(plan, row)
            and _in_time(plan, row, report, state["reports"])
        ]
        recap = None
        if candidates:
            from .social import relationship, log_exchange, effect_text

            patrol = _answer(plan, candidates, state["reports"])
            speaker, listener = home[0], other[0]
            changes = [
                relationship(speaker, listener, {"trust": 1, "respect": 1}),
                relationship(listener, speaker, {"trust": 1, "respect": 1}),
            ]
            clan_change = change(game, plan["group"], plan["partner"], 1)
            from .territorial import patrol_account, published_patrols

            shared = (
                f"{speaker.name} shares the {LABELS[plan['kind']].lower()} "
                f"with {listener.name}."
            )
            if "warning" in plan and not _sighting(plan, patrol):
                animal = plan["warning"].rsplit("|", 1)[1]
                shared += f" The patrol had no news of {animal} activity around {plan['context']}."
            if "boundary_report" in plan:
                result = patrol.get("boundary")
                if result in ("renewed", "flood"):
                    shared += " The patrol renewed the marks without confirming the line with the other Clan."
                elif result is None:
                    shared += " The patrol brought back no word about the scent line."
            if "scout_report" in plan:
                if plan["kind"] == "hunting":
                    if not patrol["effects"].get("gathered", {}).get("prey"):
                        shared += f" The hunters didn't report adding any prey from {plan['context']} to the fresh-kill pile."
                elif border_accounts.far_border(patrol) not in border_accounts.COVERED:
                    shared += f" The patrol went to {plan['context']}. The rest of the route is still unconfirmed."
            effect = effect_text([str(speaker.name), str(listener.name)], changes)
            if clan_change:
                effect += " Relations between their Clans improve."
            # Keep the full account in Plans even when the same patrol has
            # already given a warning in Clan news.
            account = f"{speaker.name} reports {patrol_account(patrol, game.clan)}".rstrip()
            text = f"{shared} {account} {effect}"
            announced = patrol["id"] in published_patrols(game, report)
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
            recap = shared
            if clan_change:
                recap += f" Relations between {plan['clan']} and {plan['partner_clan']} improve."
            if announced:
                text = f"{shared} {effect}"
            report.setdefault("social", []).append(
                dict(
                    ids=[str(speaker.ID), str(listener.ID)], changes=changes,
                    text=f"{speaker.name} and {listener.name} discuss the {LABELS[plan['kind']].lower()}. {effect}"
                )
            )
        elif report["moon"] >= plan["due_moon"]:
            text = (
                f"{home[0].name} tells {other[0].name} that no {PATROLS[plan['kind']]} "
                f"brought back a report by moon {calendar_moon(game.clan, plan['due_moon'])}."
            )
            if "warning" in plan or "boundary_report" in plan or "scout_report" in plan:
                text = (
                    f"{home[0].name} tells {other[0].name} that no {PATROLS[plan['kind']]} "
                    f"reported back from {plan['context']} by moon {calendar_moon(game.clan, plan['due_moon'])}."
                )
            plan.update(
                status="unconfirmed", closed_at=report["id"], closed_reason=text
            )
        else:
            text = (
                f"{other[0].name} asks {home[0].name} about the {LABELS[plan['kind']].lower()}. "
                f"{plan['clan']} still has until moon {calendar_moon(game.clan, plan['due_moon'])} to send a patrol."
            )
        _note(report, plan, text, recap=recap)
    report["agenda_prepared"] = True
    choices = _choices(owner, game, report)
    authority = (
        report.get("selection", {}).get(player_group(report), {}).get("authority", ())
    )
    player_chooses = str(game.clan.your_cat.ID) in authority
    if choices and (automatic or not player_chooses):
        actor = game.clan.your_cat if player_chooses else None
        official = actor or _official(owner, game, report, player_group(report))[0]
        preferred = _preferred(game, report, official)
        _create(
            owner,
            game,
            report,
            next((kind for kind, _, _ in choices if kind == preferred), choices[0][0]),
            actor=actor,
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
        f"{plan['coordinator']['name']} asked for this report by moon {calendar_moon(game.clan, plan['due_moon'])} "
        f"to share with {plan['partner_clan']}. {plan.get('question', '')}".rstrip()
        for plan in plans
    )

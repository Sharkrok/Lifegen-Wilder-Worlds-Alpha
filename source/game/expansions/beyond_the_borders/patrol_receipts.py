import marshal

from wilder_worlds_core.read_queries import patrol_batch
from wilder_worlds_core.record_copy import copy_json_record as deepcopy

from integration.quarter_moon.clock import Calendar
from . import patrol_expeditions


KINDS = (
    "hunting",
    "border",
    "training",
    "med",
    "life",
    "date",
    "expedition",
    "gathering",
)
PATHS = ("proceed", "antag", "decline")


def text(value):
    return isinstance(value, str) and bool(value.strip())


def weekly_border_reports(state, clock, period=None):

    reports = {}
    for row in state.get("patrols", {}).get("records", {}).values():
        if (
            (
                row["kind"] == "border"
                or row["kind"] == "med"
                and row.get("neighbor") is not None
            )
            and row["status"] == "completed"
            and (period is None or row.get("period") in (None, period))
            and (row["moon"], row["week"]) == (clock.moon, clock.week)
        ):
            previous = reports.get(row["site"])
            if previous is None or row["sequence"] > previous["sequence"]:
                reports[row["site"]] = row
    return reports


def patrol_names(identifiers, outcome, journal_records, fetch_cat):

    actors = journal_records.get((outcome or {}).get("journal"), {}).get("actors", {})
    names = {}
    for identifier in identifiers:
        saved = actors.get(identifier, {}).get("name")
        cat = None if saved else fetch_cat(identifier)
        names[identifier] = saved or (
            str(cat.name) if cat is not None else f"Cat #{identifier}"
        )
    return names


def validate(state, current_tick=None):
    ledger = state.get("patrols")
    if ledger is None:
        if "patrols" in state:
            raise ValueError("Territory patrol ledger needs review")
        if any(
            "patrol" in visit
            for site in state["sites"].values()
            for visit in site["visits"]
        ):
            raise ValueError("Territory visit refers to an unknown patrol")
        return
    if (
        not isinstance(ledger, dict)
        or type(ledger.get("version")) is not int
        or ledger["version"] != 1
        or type(ledger.get("sequence")) is not int
        or ledger["sequence"] < 0
        or not isinstance(ledger.get("records"), dict)
    ):
        raise ValueError("Territory patrol ledger needs review")
    records = ledger["records"]
    indexed_visits = {}
    for site_id, site in state["sites"].items():
        for visit in site["visits"]:
            if "patrol" in visit:
                key = visit["patrol"]
                if not text(key) or key not in records:
                    raise ValueError("Territory visit refers to an unknown patrol")
                indexed_visits.setdefault(key, []).append((site_id, visit))
    if (
        sum(
            isinstance(row, dict) and row.get("status") == "pending"
            for row in records.values()
        )
        > 1
    ):
        raise ValueError("Multiple unfinished patrols need review")
    batch = patrol_batch()
    reviewed = batch.setdefault("ordinary_receipts", {}) if batch is not None else None
    sequences = set()
    expeditions = set()
    meetings = set()
    for key, row in records.items():
        if not isinstance(row, dict):
            raise ValueError("Territory patrol receipt needs review")
        sequence = row.get("sequence")
        if (
            type(sequence) is not int
            or sequence < 1
            or sequence > ledger["sequence"]
            or sequence in sequences
            or key != "patrol_" + str(sequence)
        ):
            raise ValueError("Territory patrol receipt identity needs review")
        sequences.add(sequence)
        # A new patrol changes the ledger, but the same old hunts appear in
        # every revision. Compare the full outcome and all corresponding visits.
        # Expeditions and commissions still need their cross-record checks.
        signature = None
        if (
            reviewed is not None
            and row.get("status") == "completed"
            and row.get("kind") not in ("gathering", "expedition")
            and isinstance(row.get("site"), str)
            and row["site"] in state["sites"]
        ):
            try:
                signature = marshal.dumps((row, indexed_visits.get(key)), 2)
            except (ValueError, TypeError):
                pass
            previous = reviewed.get(key)
            if previous and previous[0] == signature:
                if current_tick is not None and previous[1] > current_tick:
                    raise ValueError("Territory patrol is ahead of the saved world")
                continue
        if (
            type(row.get("moon")) is not int
            or row["moon"] < 0
            or "week" not in row
            or ("period" in row and row["period"] not in ("dawn", "daytime", "dusk", "night"))
            or not text(row.get("site"))
            or row["site"] not in state["sites"]
            or row.get("kind") not in KINDS
            or not text(row.get("event"))
            or row.get("status")
            not in ("departed", "pending", "completed", "declined", "reported")
            or (
                row.get("status") not in ("departed", "reported")
                and row.get("path") not in PATHS
            )
        ):
            raise ValueError("Territory patrol route/date needs review")
        tick = Calendar(row["moon"], row["week"]).tick
        if current_tick is not None and tick > current_tick:
            raise ValueError("Territory patrol is ahead of the saved world")
        actors = row.get("cats")
        if (
            not isinstance(actors, list)
            or not 1 <= len(actors) <= 6
            or any(not text(cat) for cat in actors)
            or len(set(actors)) != len(actors)
            or (row.get("neighbor") is not None and not text(row["neighbor"]))
        ):
            raise ValueError("Territory patrol participants need review")
        if row["kind"] == "gathering":
            meeting, site = row.get("meeting"), state["sites"][row["site"]]
            if (
                not text(meeting)
                or meeting in meetings
                or row.get("path") is not None
                or len(actors) != 2
                or indexed_visits.get(key)
                or not text(row.get("neighbor"))
                or site["category"] != "border"
                or site.get("kind") != "clan"
                or row["event"] not in patrol_expeditions.COMMISSION_REQUESTS
                or patrol_expeditions.source_kind(row) != row["event"]
                or set(row["outcome"]) != {"narrative", "expedition_report"}
                or not text(row["outcome"]["narrative"])
                or any(
                    field in row
                    for field in (
                        "expedition_source",
                        "expedition_leader",
                        "expedition_delegate",
                    )
                )
            ):
                raise ValueError(
                    "A Gathering commission needs one public meeting and its shared border"
                )
            meetings.add(meeting)
            continue
        if "meeting" in row or row["status"] == "reported":
            raise ValueError("Only a Gathering can record a commission")
        if row["kind"] == "expedition":
            source_key = row.get("expedition_source")
            source = records.get(source_key) if text(source_key) else None
            family = patrol_expeditions.source_kind(source)
            event = patrol_expeditions.FAMILIES[family]["event"] if family else None
            if (
                event is None
                or source.get("site") != row["site"]
                or source.get("neighbor") != row.get("neighbor")
                or type(source.get("moon")) is not int
                or type(source.get("week")) is not int
                or patrol_expeditions.dispatch_moon(source) != row["moon"]
                or (source["moon"], source["week"]) > (row["moon"], row["week"])
                or type(source.get("sequence")) is not int
                or source["sequence"] >= sequence
                or len(actors) < event["min_cats"]
                or row.get("expedition_leader") not in actors
                or row["event"] != event["patrol_id"]
                or row.get("path") == "antag"
            ):
                raise ValueError("Expedition does not match its patrol report")
            if family in patrol_expeditions.DIPLOMACY_FAMILIES:
                delegate = row.get("expedition_delegate")
                if not text(delegate) or delegate in actors:
                    raise ValueError(
                        "Border talks require their recorded neighboring Clan delegate"
                    )
            elif "expedition_delegate" in row:
                raise ValueError(
                    "Only border talks can bind a neighboring Clan delegate"
                )
            subject = (
                family,
                source_key
                if family in patrol_expeditions.SECOND_STAGES.values()
                else patrol_expeditions.issue(source),
            )
            if subject in expeditions:
                raise ValueError("A reported expedition was attempted more than once")
            expeditions.add(subject)
        elif any(
            field in row
            for field in (
                "expedition_source",
                "expedition_leader",
                "expedition_delegate",
            )
        ):
            raise ValueError("An ordinary patrol cannot claim an expedition report")
        visits = indexed_visits.get(key, [])
        if row["status"] == "departed":
            if (
                row["kind"] != "expedition"
                or row.get("path") is not None
                or "outcome" in row
                or visits
            ):
                raise ValueError(
                    "Expedition departure cannot claim a decision or an outcome"
                )
            continue
        if row["status"] == "pending":
            if "outcome" in row or visits:
                raise ValueError("Pending patrol cannot claim an outcome or visit")
            continue
        outcome = row.get("outcome")
        if (
            not isinstance(outcome, dict)
            or any(
                not isinstance(outcome.get(field), str)
                for field in ("narrative", "effects", "relationships")
            )
            or (
                outcome.get("success") is not None
                and type(outcome["success"]) is not bool
            )
            or (outcome.get("journal") is not None and not text(outcome["journal"]))
        ):
            raise ValueError("Territory patrol outcome needs review")
        if "expedition_report" in outcome and (
            row["status"] != "declined"
            or not text(outcome["narrative"])
            or outcome["expedition_report"] != patrol_expeditions.source_kind(row)
            or outcome["expedition_report"] is None
        ):
            raise ValueError("This patrol outcome cannot publish an expedition report")
        if outcome.get("expedition_report") == patrol_expeditions.BORDER_DISPUTE:
            site = state["sites"][row["site"]]
            if site["category"] != "border" or site.get("kind") != "clan":
                raise ValueError("A border dispute needs a neighboring Clan")
        if row["status"] == "declined":
            if row["path"] != "decline" or outcome["success"] is not None or visits:
                raise ValueError("Declined patrol cannot claim a completed visit")
        elif row["path"] == "decline":
            raise ValueError("Declined patrol has a conflicting completion")
        else:
            actual = [visit for site_id, visit in visits if site_id == row["site"]]
            counts = {}
            for visit in actual:
                actor = visit.get("cat")
                if (
                    isinstance(actor, str)
                    and visit.get("action") == "patrol"
                    and visit.get("moon") == row["moon"]
                    and visit.get("week") == row["week"]
                    and visit.get("patrol") == key
                ):
                    counts[actor] = counts.get(actor, 0) + 1
            if (
                len(visits) != len(actors)
                or len(actual) != len(actors)
                or any(counts.get(actor) != 1 for actor in actors)
            ):
                raise ValueError("Territory patrol visits disagree with their outcome")
            if signature is not None:
                reviewed[key] = signature, tick


def commission(
    state,
    *,
    site,
    neighbor,
    meeting,
    cats,
    narrative,
    clock,
    family=patrol_expeditions.BLOCKED_PATH,
):

    from .territory_records import validate as territory_validate

    territory_validate(state)
    if (
        not text(meeting)
        or not isinstance(cats, (list, tuple))
        or not text(family)
        or family not in patrol_expeditions.COMMISSION_REQUESTS
    ):
        raise ValueError("A commission needs a meeting and the two delegates.")
    location = state["sites"].get(site)
    if (
        location is None
        or not location["discovered"]
        or not location["available"]
        or location.get("neighbor") != neighbor
    ):
        raise ValueError("The shared border for this Gathering request is unavailable.")
    proposed = deepcopy(state)
    ledger = proposed.setdefault("patrols", dict(version=1, sequence=0, records={}))
    row = dict(
        status="reported",
        kind="gathering",
        site=site,
        neighbor=neighbor,
        path=None,
        event=family,
        meeting=meeting,
        cats=list(cats),
        moon=clock.moon,
        week=clock.week,
        outcome=dict(narrative=narrative, expedition_report=family),
    )
    for key, previous in ledger["records"].items():
        if previous.get("meeting") == meeting:
            if previous != dict(row, sequence=previous["sequence"]):
                raise ValueError(
                    "This Gathering already issued a different commission."
                )
            return state, key
    ledger["sequence"] += 1
    key = "patrol_" + str(ledger["sequence"])
    ledger["records"][key] = dict(row, sequence=ledger["sequence"])
    territory_validate(proposed, current_tick=clock.tick)
    return proposed, key


def begin(
    state,
    *,
    site,
    kind,
    cats,
    event,
    path,
    moon,
    week,
    neighbor=None,
    expedition=None,
    leader=None,
    delegate=None,
    period=None,
):

    from .territory_records import validate as territory_validate

    territory_validate(state)
    if kind == "gathering":
        raise ValueError("A Gathering commission is not a patrol departure")
    if not isinstance(cats, (tuple, list)):
        raise ValueError("Patrol intent requires an explicit participant list")
    location = state["sites"].get(site) if text(site) else None
    if (
        location is None
        or not location["discovered"]
        or not location["available"]
        or location.get("neighbor") != neighbor
    ):
        raise ValueError("Patrol intent requires its available discovered destination")
    clock = Calendar(moon, week)
    if (
        kind == "border" or kind == "med" and neighbor is not None
    ) and site in weekly_border_reports(state, clock, period):
        raise ValueError("This border has already been patrolled at that time.")
    if kind == "expedition" and (
        not text(expedition)
        or expedition not in patrol_expeditions.available(state, clock)
    ):
        raise ValueError("The expedition report has already been used or has expired.")
    if kind == "expedition" and path is not None:
        raise ValueError("Dispatch the expedition before choosing its outcome.")
    proposed = deepcopy(state)
    ledger = proposed.setdefault("patrols", dict(version=1, sequence=0, records={}))
    if any(row["status"] == "pending" for row in ledger["records"].values()):
        raise ValueError(
            "An unfinished patrol outcome needs review before another patrol"
        )
    ledger["sequence"] += 1
    key = "patrol_" + str(ledger["sequence"])
    status = "departed" if kind == "expedition" else "pending"
    ledger["records"][key] = dict(
        sequence=ledger["sequence"],
        status=status,
        site=site,
        kind=kind,
        cats=list(cats),
        event=event,
        path=path,
        moon=moon,
        week=week,
        neighbor=neighbor,
    )
    if period is not None:
        ledger["records"][key]["period"] = period
    if kind == "expedition":
        ledger["records"][key].update(
            expedition_source=expedition, expedition_leader=leader
        )
    if delegate is not None:
        ledger["records"][key]["expedition_delegate"] = delegate
    territory_validate(proposed, current_tick=clock.tick)
    return proposed, key


def expedition_decision(
    state, key, path, *, source, cats, leader, clock, delegate=None
):
    from .territory_records import validate as territory_validate

    territory_validate(state)
    row = state.get("patrols", {}).get("records", {}).get(key)
    if (
        row is None
        or row["kind"] != "expedition"
        or row["status"] != "departed"
        or row["expedition_source"] != source
        or row["expedition_leader"] != leader
        or row.get("expedition_delegate") != delegate
        or row["cats"] != list(cats)
        or (row["moon"], row["week"]) != (clock.moon, clock.week)
        or path not in ("proceed", "decline")
    ):
        raise ValueError(
            "The expedition departure no longer matches this patrol decision."
        )
    proposed = deepcopy(state)
    proposed["patrols"]["records"][key].update(status="pending", path=path)
    territory_validate(proposed, current_tick=clock.tick)
    return proposed


def complete(
    state,
    key,
    *,
    narrative,
    effects,
    relationships,
    success,
    journal=None,
    expedition_report=None,
):

    from .territory_records import validate as territory_validate

    territory_validate(state)
    proposed = deepcopy(state)
    if not text(key) or key not in proposed.get("patrols", {}).get("records", {}):
        raise ValueError("Patrol outcome has no saved intent")
    row = proposed["patrols"]["records"][key]
    outcome = dict(
        narrative=narrative,
        effects=effects,
        relationships=relationships,
        success=success,
        journal=journal,
    )
    if expedition_report is not None:
        outcome["expedition_report"] = expedition_report
    if row["status"] != "pending":
        if row["outcome"] != outcome:
            raise ValueError("Patrol outcome conflicts with its saved result")
        return proposed
    row["status"] = "declined" if row["path"] == "decline" else "completed"
    row["outcome"] = outcome
    if row["status"] == "completed":
        proposed["sites"][row["site"]]["visits"].extend(
            dict(
                cat=cat, action="patrol", moon=row["moon"], week=row["week"], patrol=key
            )
            for cat in row["cats"]
        )
    territory_validate(proposed)
    return proposed


def preserve(current, proposed):

    old = current.get("patrols")
    if old is None:
        return
    new = proposed.get("patrols")
    if new is None or new["sequence"] < old["sequence"]:
        raise ValueError("Territory proposal erases patrol history")
    for key, value in old.items():
        if key not in ("records", "sequence") and (key not in new or new[key] != value):
            raise ValueError("Territory proposal changes patrol ledger metadata")
    for key, row in old["records"].items():
        target = new["records"].get(key)
        mutable = ("status", "path") if row["status"] == "departed" else ("status",)
        if target is None or any(
            field not in target or target[field] != value
            for field, value in row.items()
            if field not in mutable
        ):
            raise ValueError("Territory proposal changes a saved patrol")
        if row["status"] == "departed" and target["status"] not in (
            "departed",
            "pending",
        ):
            raise ValueError(
                "Expedition departure needs a saved decision before any outcome"
            )
        if row["status"] not in ("departed", "pending") and target != row:
            raise ValueError("Territory proposal rewrites a completed patrol")

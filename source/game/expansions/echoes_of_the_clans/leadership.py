from html import escape
from math import isfinite
from wilder_worlds_core.hearings import (
    public_crimes as _public_crimes,
    read,
    _crime_key,
)
from wilder_worlds_core.hearing_progress import reopen
from wilder_worlds_core.hearing_jurisdiction import (
    FOUNDING_GROUP,
    case_group,
    member,
    official,
    shunned,
)


ABSENCES = "leadership_absences"
EXCHANGES = "leadership_absence_exchanges"


def saved_absences(state, moon):
    if ABSENCES in state:
        rows = state[ABSENCES]
    elif "absent_leadership" in state:
        rows = {FOUNDING_GROUP: state["absent_leadership"]}
    else:
        return {}
    if not isinstance(rows, dict) or any(
        not isinstance(group, str)
        or not group
        or not _valid_absence(row)
        or type(row.get("last_moon")) is not int
        or not 0 <= row["last_moon"] <= moon
        for group, row in rows.items()
    ):
        raise ValueError("The saved leadership absences need review")
    return rows


def _valid_absence(row):
    return (
        isinstance(row, dict)
        and isinstance(row.get("leader_id"), str)
        and bool(row["leader_id"])
        and type(row.get("count")) is int
        and row["count"] > 0
    )


def review_report(report):
    if ABSENCES not in report:
        return
    rows = report[ABSENCES]
    if not isinstance(rows, dict) or any(
        group not in report["delegations"]
        or not _valid_absence(row)
        or row["leader_id"] in report["delegations"][group]
        or "acting_speaker_id" not in row
        or (
            row["acting_speaker_id"] is not None
            and row["acting_speaker_id"] not in report["delegations"][group]
        )
        for group, row in rows.items()
    ):
        raise ValueError("The saved Gathering leadership report needs review")
    exchanges = report.get(EXCHANGES, [])
    if not isinstance(exchanges, list):
        raise ValueError("The saved leadership absence exchanges need review")
    seen = set()
    for exchange in exchanges:
        if not isinstance(exchange, dict) or exchange.get("group") not in rows:
            raise ValueError("The saved absence exchange Clan needs review")
        group = exchange["group"]
        ids, changes = exchange.get("ids"), exchange.get("changes")
        if (
            not isinstance(ids, list)
            or len(ids) != 2
            or any(not isinstance(key, str) for key in ids)
            or ids[0] == ids[1]
            or tuple(ids) in seen
            or ids[0] not in report["delegations"][group]
            or not any(
                row.get("id") == ids[1] and row.get("role") == "leader"
                for other, delegates in report.get("attendance", {}).items()
                if other != group
                for row in delegates
            )
            or exchange.get("count") != rows[group]["count"]
            or not isinstance(exchange.get("text"), str)
            or not exchange["text"]
            or not isinstance(changes, list)
            or len(changes) != 2
            or any(
                not isinstance(change, dict)
                or any(
                    field not in ("trust", "respect", "comfort")
                    or type(amount) not in (int, float)
                    or not isfinite(amount)
                    or not -200 <= amount <= 200
                    for field, amount in change.items()
                )
                for change in changes
            )
        ):
            raise ValueError(
                "The saved leadership absence participants or effects need review"
            )
        seen.add(tuple(ids))


def report_absence(report, group):
    if ABSENCES in report:
        return report[ABSENCES].get(group, {})
    if group == FOUNDING_GROUP:
        return dict(
            leader_id=report.get("absent_leader_id"), count=report.get("absence_count")
        )
    return {}


def _review_due(row, current):
    due = row.get("review_after")
    if type(due) is not int or due < row["opened_moon"]:
        raise ValueError("The saved hearing review date needs review")
    return current >= due


def trial_record(cat, game, *, owner=None, group=FOUNDING_GROUP):

    if not member(cat, group):
        return None
    key = _crime_key(cat, game.clan.age, group=group)
    if not key:
        return None
    row = read(cat, game.clan.age)
    if row is not None and case_group(row) != group:
        row = reopen(cat, game, "changed_council", key, group=group, owner=owner)
    elif row is None or row["crime_key"] != key:
        row = reopen(
            cat, game, "gathering_public_crimes", key, group=group, owner=owner
        )
    elif row["stage"] == "continued" and _review_due(row, game.clan.age):
        row = reopen(cat, game, "scheduled_review", key, group=group, owner=owner)
    return row


def record_absences(owner, game, state, report):
    if ABSENCES in report:
        review_report(report)
        return []
    report[ABSENCES] = {}
    report[EXCHANGES] = []
    moon = report["moon"]
    previous = saved_absences(state, moon)
    # Only a Gathering can break a run of missed Gatherings. The interval can
    # change after the player has already started a Clan.
    last_meeting = max(
        (row["moon"] for row in state.get("reports", ()) if row["moon"] < moon),
        default=moon - 1,
    )
    counters = {}
    news = []
    attendance = report["attendance"]
    for group, delegates in attendance.items():
        leader = official(owner, game.clan, group, "leader")
        if leader is None or not shunned(leader, group):
            continue
        ident = str(leader.ID)
        prior = previous.get(group, {})
        count = (
            prior["count"] + 1
            if prior.get("leader_id") == ident and prior.get("last_moon") == last_meeting
            else 1
        )
        counters[group] = dict(leader_id=ident, last_moon=moon, count=count)
        deputy = next(
            (
                row
                for row in delegates
                if row["role"] == "deputy" and _delegate(owner, group, row) is not None
            ),
            None,
        )
        report[ABSENCES][group] = dict(
            leader_id=ident,
            acting_speaker_id=deputy["id"] if deputy else None,
            count=count,
        )
        if count not in (1, 3, 5, 6):
            continue
        label = report["labels"][group]
        speaker = (
            _delegate(owner, group, deputy)
            if deputy
            else next(
                (
                    cat
                    for row in delegates
                    if (cat := _delegate(owner, group, row)) is not None
                ),
                None,
            )
        )
        visiting = [
            cat
            for other, rows in attendance.items()
            if other != group
            for row in rows
            if row["role"] == "leader"
            and (cat := _delegate(owner, other, row)) is not None
        ]
        case = (
            trial_record(leader, game, owner=owner, group=group) if count == 6 else None
        )
        hearing = case is not None and case["stage"] in ("pending", "heard")
        if hearing:
            case.update(urgent=True, demanded_at_gathering=report["id"])
        text = _absence_news(
            leader,
            label,
            str(speaker.name) if speaker else None,
            [str(cat.name) for cat in visiting],
            count,
            hearing,
        )
        if speaker is not None:
            text = _exchange(
                game,
                report,
                group,
                speaker,
                visiting,
                count,
                text,
                major_life_event=hearing,
            )
        news.append(escape(f"{label} leadership") + "<br>" + escape(text))
    state.pop("absent_leadership", None)
    if counters:
        state[ABSENCES] = counters
    else:
        state.pop(ABSENCES, None)
    return news


def _delegate(owner, group, row):
    cat = owner.all_cats.get(row.get("id"))
    return (
        cat
        if (
            cat is not None
            and member(cat, group)
            and not shunned(cat, group)
            and str(cat.status.rank) == row.get("role")
        )
        else None
    )


def _exchange(
    game, report, group, speaker, visiting, count, text, *, major_life_event=False
):
    from .social import effect_text, relationship, log_exchange

    exchanges = []
    for leader in visiting:
        toward_leader = {"respect": 1} if count < 5 else {"comfort": -1}
        toward_speaker = {"respect": 1} if count < 5 else {"trust": -1}
        actual = [
            relationship(speaker, leader, toward_leader),
            relationship(leader, speaker, toward_speaker),
        ]
        exchanges.append(
            dict(group=group, count=count, ids=[speaker.ID, leader.ID], changes=actual)
        )
    if visiting:
        text += " " + effect_text(
            [], [change for row in exchanges for change in row["changes"]]
        )
        for leader, row in zip(visiting, exchanges):
            log_exchange(speaker, leader, text)
            report[EXCHANGES].append(dict(row, text=text))
        from integration.quarter_moon.clock import Calendar
        from wilder_worlds_core.life_events import brook_record_life

        participants = [speaker, *visiting]
        brook_record_life(
            participants,
            report["moon"],
            report["labels"][group],
            "Gathering leadership exchange",
            text,
            dict(
                ww_tick=Calendar.load(
                    game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
                ).tick,
                clan_group=group,
                gathering_report=report["id"],
                major_life_event=major_life_event,
                relationship_changes=[
                    row for row in report[EXCHANGES] if row["group"] == group
                ],
            ),
            key=f"gathering|{report['id']}|leadership-absence|{group}",
            recipients=[cat.ID for cat in participants],
        )
    return text


def _absence_news(absent, label, speaker, visiting, count, hearing):
    if not visiting:
        return (
            f"{speaker} speaks for {label} while {absent.name} is shunned and does not attend."
            if speaker
            else f"{label} has sent no delegates. {absent.name} remains shunned and does not attend."
        )
    askers = (
        " and ".join((", ".join(visiting[:-1]), visiting[-1]))
        if len(visiting) > 1
        else visiting[0]
    )
    suffix = "s" if len(visiting) == 1 else ""
    if speaker is None:
        return f"{askers} note{suffix} that {absent.name} is absent. {label} has sent no delegates to explain the absence."
    if count == 1:
        return f"{askers} ask{suffix} why {absent.name} is absent. {speaker} explains that the leader is shunned and does not attend."
    if count == 3:
        return f"After three Gatherings without {absent.name}, {askers} ask{suffix} {speaker} for an update on {label}'s leadership."
    if count == 5:
        verb = "presses" if suffix else "press"
        return f"After five missed Gatherings, {askers} {verb} {speaker} for a decision about {label}'s leadership."
    if hearing:
        return f"After six missed Gatherings, {askers} demand{suffix} that {label} settle its leadership at a formal Clan hearing."
    return f"After six missed Gatherings, {askers} ask{suffix} who will speak for {label} while {absent.name} remains shunned."


def urgent(game, *, owner=None, group=FOUNDING_GROUP):

    cat = official(owner, game.clan, group, "leader") if group is not None else None
    if not _public_crimes(cat, group=group):
        return None
    row = read(cat, game.clan.age)
    if row is None or case_group(row) != group or not row.get("urgent"):
        return None
    needs_review = (
        row["crime_key"] != _crime_key(cat, game.clan.age, group=group)
        or row["stage"] in ("pending", "heard")
        or row["stage"] == "continued"
        and _review_due(row, game.clan.age)
    )
    return cat if needs_review else None


def verdict_note(owner, game, report):

    from .state import player_group

    group = player_group(report)
    accused = owner.all_cats.get(report_absence(report, group).get("leader_id"))
    row = read(accused, game.clan.age) if accused is not None else None
    if (
        row is None
        or case_group(row) != group
        or row.get("demanded_at_gathering") != report["id"]
        or row.get("stage") not in ("resolved", "continued")
        or row.get("decision_moon") != report["moon"]
    ):
        return None
    from wilder_worlds_core.hearing_view import LABELS

    label = LABELS.get(row.get("decision"))
    if label is not None:
        return f"Clan hearing for {accused.name} - {label}."
    return None

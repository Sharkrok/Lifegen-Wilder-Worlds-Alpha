from contextlib import contextmanager
from contextvars import ContextVar
from collections import Counter
from copy import deepcopy
from functools import wraps
from html import escape
import random
import logging

from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.leadership_journey import change, savepoint
from wilder_worlds_core.life_events import brook_record_life
from wilder_worlds_core.object_graph import Graph
from wilder_worlds_core.read_queries import weekly_patrols
from . import activities, time_slots

BOUND = "_ww_week_activity"
EXECUTING = ContextVar("ww_weekly_activity_execution", default=None)


def environment():
    from scripts.cat.cats import Cat
    from scripts.game_structure import game

    return Cat, game


def drills(game):
    return game._wilder_worlds_runtime.get("the-warriors-path.training-drills")()


def dirty():
    from scripts.game_structure.game.switches import Switch, switch_set_value

    switch_set_value(Switch.saved_clan, False)


def free_time(cat, period, game):
    group = current_group(cat, game.clan)
    return (
        group is not None
        and activities.fit(cat, group, game)
        and time_slots.occupant(cat, period, game) is None
    )


def origin_search_time(game, actor, *, identifier=None):

    owner, native_game = environment()
    if game is not native_game or actor is not game.clan.your_cat:
        return None, "This origin-search opportunity is no longer current."
    if any(row["status"] == "active" for row in time_slots.appointments(actor, game)):
        message = "Finish the current outing before beginning an origin search."
        if identifier is not None:
            raise activities.ActivityError(message)
        return None, message
    period = None
    reason = "There is no free outing time left this week."
    for candidate in ("night", "dusk", "daytime", "dawn"):
        blocked = free_outing_error(owner, game, [actor], "general", candidate)
        if not blocked:
            period = candidate
            break
        if candidate == "night":
            reason = blocked
    if period is None:
        if identifier is not None:
            raise activities.ActivityError(reason)
        return None, reason
    if identifier is not None:
        if not isinstance(identifier, str) or not identifier:
            raise activities.ActivityError("The origin-search departure has no source.")
        value = deepcopy(activities.current(game))
        key = "origin_search|" + identifier
        if any(row["id"] == key for row in value.get("personal_outings", ())):
            raise activities.ActivityError(
                "This origin-search departure has already used its time."
            )
        row = dict(
            id=key,
            receipt_version=1,
            source_id=key,
            tick=activities.tick(game),
            revision=0,
            group=str(actor.status.group_ID),
            leader=actor.ID,
            decided_by=actor.ID,
            participants=[actor.ID],
            mentors={},
            requests={},
            names={actor.ID: str(actor.name)},
            period=period,
            kind="lifegen",
            focus="beginning an origin search",
            status="completed",
            native_patrol=key,
            summary=str(actor.name)
            + " sets aside this free time to begin looking for clues about their origins.",
        )
        time_slots.check_personal(row, value["tick"])
        value.setdefault("personal_outings", []).append(row)
        time_slots.validate(value)
        activities._write(game, value)
    return period, ""


def departure_period(patrol):
    owner, game = environment()
    row = _bound(patrol, owner, game)
    return (
        row["period"]
        if row is not None
        else getattr(patrol, "_ww_activity_period", None) or "daytime"
    )


def clinic_time(
    game, people, *, identifier=None, expected=None, summary=None, reuse=False
):

    owner, native_game = environment()
    actor = game.clan.your_cat
    if (
        game is not native_game
        or actor not in people
        or not people
        or len({cat.ID for cat in people}) != len(people)
        or any(owner.all_cats.get(cat.ID) is not cat for cat in people)
    ):
        return None, "This medicine-den team is no longer current."
    value = activities.current(game)
    if value is None:
        return None, "Review This week before setting aside time for medicine-den work."
    group = current_group(actor, game.clan)
    if group is None or any(
        not activities.fit(cat, group, game, allow_duty=True) for cat in people
    ):
        return (
            None,
            "The healer and any apprentice must be present and fit for medicine-den work.",
        )
    if any(
        row["status"] == "active"
        for cat in people
        for row in time_slots.appointments(cat, game)
    ):
        return None, "Finish the current outing before beginning medicine-den work."

    sessions = []
    if reuse:
        for row in value["plans"] + value.get("personal_outings", []):
            source = row.get("clinic_source")
            if (
                source is None
                and row["id"].startswith("medicine-rounds|")
                and row.get("source_id") == row["id"]
                and row.get("native_patrol") == row["id"]
                and row.get("focus") == "patient rounds in the medicine den"
            ):
                source = row["id"]
            if (
                row["tick"] != activities.tick(game)
                or row["group"] != group
                or row["status"] != "completed"
                or row["kind"] != "camp"
                or not source
                or not {cat.ID for cat in people} <= set(row["participants"])
            ):
                continue
            sources = row.get("clinic_sources", [source])
            if (
                not isinstance(sources, list)
                or not sources
                or source not in sources
                or any(not isinstance(source, str) or not source for source in sources)
                or len(sources) != len(set(sources))
            ):
                raise activities.ActivityError(
                    "The completed clinic-session record needs review. Its original data was preserved."
                )
            sessions.append((row, sources))
    if sessions:
        session, sources = sessions[0]
        timing = dict(
            period=session["period"],
            assignment=None,
            session=session["id"],
            revision=session["revision"],
        )
        if identifier is None:
            return timing, ""
        if not isinstance(identifier, str) or not identifier or expected != timing:
            raise activities.ActivityError(
                "The clinic session changed. Review the available work again."
            )
        if identifier in sources:
            raise activities.ActivityError(
                "This clinic action has already been completed."
            )
        updated = deepcopy(value)
        row = next(
            row
            for row in updated["plans"] + updated.get("personal_outings", [])
            if row["id"] == session["id"]
        )
        row.update(
            revision=row["revision"] + 1,
            clinic_source=sources[0],
            clinic_sources=[*sources, identifier],
        )
        if summary and summary != row.get("summary"):
            row["summary"] = (row.get("summary", "") + " " + summary).strip()
        time_slots.validate(updated)
        activities._write(game, updated)
        return timing, ""
    crew = {cat.ID for cat in people}
    compatible = [
        row
        for row in value["plans"]
        if row["status"] == "planned"
        and row["kind"] == "camp"
        and not row.get("camp_watch")
        and not row.get("optional")
        and set(row["participants"]) == crew
        and row["leader"] in crew
        and activities.live(row, owner, game)
        and all(
            not time_slots.error(cat, row["period"], game, exclude=row["id"])
            for cat in people
        )
    ]
    assignment = compatible[0] if compatible else None
    if assignment is not None:
        timing = dict(
            period=assignment["period"],
            assignment=assignment["id"],
            revision=assignment["revision"],
        )
    else:
        required = [
            row
            for cat in people
            if activities.apprentice(cat)
            for row in time_slots.appointments(cat, game)
            if row["status"] == "planned" and row.get("mentors", {}).get(cat.ID) in crew
        ]
        if required:
            return (
                None,
                "Complete your mentor’s assigned outing first. Medicine-den work can also fulfil a shared camp-duty assignment.",
            )
        period = next(
            (
                period
                for period in ("daytime", "dusk", "dawn", "night")
                if all(
                    time_slots.occupant(cat, period, game) is None
                    and not time_slots.field_used(cat, period, game)
                    for cat in people
                )
            ),
            None,
        )
        if period is None:
            return (
                None,
                "The healer and apprentice have no shared free time left for medicine-den work this week.",
            )
        timing = dict(period=period, assignment=None)
    if identifier is None:
        return timing, ""
    if not isinstance(identifier, str) or not identifier or expected != timing:
        raise activities.ActivityError(
            "The clinic-session time changed. Review the available work again."
        )
    updated = deepcopy(value)
    if assignment is not None:
        row = next(row for row in updated["plans"] if row["id"] == assignment["id"])
        row.update(
            status="completed",
            revision=row["revision"] + 1,
            clinic_source=identifier,
            clinic_sources=[identifier],
            summary=summary,
            native_patrol=identifier,
        )
    else:
        if any(row["id"] == identifier for row in updated.get("personal_outings", [])):
            raise activities.ActivityError(
                "This clinic action has already used its time."
            )
        row = dict(
            id=identifier,
            receipt_version=1,
            source_id=identifier,
            tick=activities.tick(game),
            revision=0,
            group=group,
            leader=next(
                (cat.ID for cat in people if str(cat.status.rank) == "medicine cat"),
                actor.ID,
            ),
            decided_by=actor.ID,
            participants=[cat.ID for cat in people],
            requests={},
            mentors={
                cat.ID: str(cat.mentor) for cat in people if activities.apprentice(cat)
            },
            names={cat.ID: str(cat.name) for cat in people},
            period=timing["period"],
            kind="camp",
            focus="medicine-den work",
            status="completed",
            clinic_source=identifier,
            clinic_sources=[identifier],
            native_patrol=identifier,
            summary=summary,
        )
        time_slots.check_personal(row, updated["tick"])
        updated.setdefault("personal_outings", []).append(row)
    time_slots.validate(updated)
    activities._write(game, updated)
    return timing, ""


def field_spent(cat, period):
    _, game = environment()
    return time_slots.field_used(cat, period, game)


def territory_error(actor, period):
    owner, game = environment()
    value = activities.current(game)
    if value is None:
        return "Review This week before starting a territory outing."
    if any(row["status"] == "active" for row in time_slots.appointments(actor, game)):
        return "Finish the current outing before starting another activity."
    if reason := time_slots.error(actor, period, game):
        return reason
    if time_slots.field_used(actor, period, game):
        return "This cat has already spent this patrol time."
    from wilder_worlds_core.patrol_authority import command

    if (
        actor is game.clan.your_cat
        and command(owner, game) is None
        and current_group(actor, game.clan) is not None
    ):
        return free_outing_error(owner, game, [actor], "general", period)
    return ""


def record_territory(actor, receipt, event_key, text):

    owner, game = environment()
    if reason := territory_error(actor, receipt["period"]):
        raise activities.ActivityError(reason)
    if receipt.get("actor") != actor.ID or receipt["moon"] * 4 + receipt[
        "week"
    ] != activities.tick(game):
        raise activities.ActivityError(
            "The territory outing does not match its participant or week."
        )
    value = deepcopy(activities.current(game))
    row = dict(
        id="territory_activity|" + event_key,
        receipt_version=1,
        source_id=event_key,
        tick=activities.tick(game),
        revision=0,
        group=str(actor.status.group_ID),
        leader=actor.ID,
        decided_by=game.clan.your_cat.ID,
        participants=[actor.ID],
        mentors={},
        requests={},
        names={actor.ID: str(actor.name)},
        period=receipt["period"],
        kind="territory",
        focus={
            "observe": "territory survey",
            "scout": "route scouting",
            "forage": "herb gathering",
            "commune": "ancestral visit",
            "hunt": "hunting for prey",
            "travel": "regional travel",
            "greet_clan": "meeting a Clan patrol",
            "offer_prey": "sharing prey with a Clan",
            "assist_clan": "helping a Clan cat",
            "trespass": "crossing a Clan border",
            "request_join": "asking to join a Clan",
            "join_clan": "joining a Clan",
            "meet_faction": "meeting a City group",
            "join_faction": "asking to join a City group",
            "leave_faction": "leaving a City group",
            "raid_faction": "fighting over a City district",
            "peace_faction": "negotiating a City truce",
            "confront_faction": "confronting a personal rival",
            "revenge_faction": "taking revenge",
            "forgive_faction": "making peace with a personal rival",
        }[receipt["action"]],
        status="completed",
        native_patrol=event_key,
        summary=text,
        territory_receipt=deepcopy(receipt),
        report_recipients=[game.clan.your_cat.ID],
        destination=dict(id=receipt["site"], name=receipt["site_name"]),
    )
    time_slots.check_personal(row, value["tick"])
    value.setdefault("personal_outings", []).append(row)
    time_slots.validate(value)
    activities._write(game, value)


def start_allowed(row, game, *, owner=None):
    owner = owner if owner is not None else environment()[0]
    conflict = activities.departure_conflict(row, owner, game)
    if conflict:
        raise activities.ActivityError(conflict)
    if row["kind"] == "training" and row["focus"] == "Climbing":
        from .climbing import problem

        if blocked := problem(row, owner, game):
            raise activities.ActivityError(blocked)
    actor = game.clan.your_cat
    if actor.ID not in row["participants"]:
        return
    if any(
        item["status"] == "active" and item["id"] != row["id"]
        for item in time_slots.appointments(actor, game)
    ):
        raise activities.ActivityError(
            "Finish your current outing before beginning another activity."
        )
    conflict = time_slots.error(actor, row["period"], game, exclude=row["id"])
    if conflict:
        raise activities.ActivityError(conflict)


def meet(game, owner, identifier, revision):
    row = activities.plan(game, identifier, revision)
    actor = game.clan.your_cat
    start_allowed(row, game, owner=owner)
    if (
        row["kind"] != "meeting"
        or row["status"] != "planned"
        or row["requests"].get(actor.ID, {}).get("status") != "approved"
    ):
        raise activities.ActivityError(
            "Reserve this private meeting in your weekly plans first."
        )
    conflict = time_slots.error(actor, row["period"], game, exclude=row["id"])
    if conflict:
        raise activities.ActivityError(conflict)
    provider = activities.meeting_provider(game, "complete")
    if provider is None:
        raise activities.ActivityError(
            "Private meetings are unavailable with this selection."
        )
    with savepoint(owner, game, random):
        result = provider(owner, game, row)
        row.update(result, status="completed")
        activities.journal(game).dirty = True
        dirty()
    return True, row["summary"]


def meeting_action(
    game, owner, identifier, revision, choice=None, session_revision=None
):
    row = activities.plan(game, identifier, revision)
    start_allowed(row, game, owner=owner)
    if (
        row["kind"] != "meeting"
        or row["requests"].get(game.clan.your_cat.ID, {}).get("status") != "approved"
    ):
        raise activities.ActivityError(
            "Reserve this private visit in your weekly plans first."
        )
    required = [
        plan
        for plan in activities.current(game)["plans"]
        if plan["id"] != row["id"]
        and game.clan.your_cat.ID in plan["participants"]
        and not plan.get("optional")
        and plan["status"] not in ("completed", "cancelled")
        and time_slots.PERIODS.index(plan["period"])
        <= time_slots.PERIODS.index(row["period"])
    ]
    if required:
        raise activities.ActivityError(
            "Finish your assigned work before leaving for the private visit."
        )
    provider = activities.meeting_provider(game, "start" if choice is None else "step")
    from expansions.interwoven_fates.visit_evening import topic_participants
    scope = topic_participants(owner, row, choice)
    with savepoint(owner, game, random, participants=scope, history_participants=scope):
        result = (
            provider(owner, game, row)
            if choice is None
            else provider(
                owner, game, row, choice, revision=session_revision, rng=random
            )
        )
        activities.journal(game).dirty = True
        dirty()
        return result


def ensure(game=None, owner=None):
    if game is None:
        owner, game = environment()
    value, changed = activities.ensure(
        owner, game, [label for label, _ in drills(game)]
    )
    if changed:
        dirty()
    return value


def _effects(people):
    return {
        cat.ID: dict(
            experience=cat.experience,
            relationships={
                other.ID: {
                    field: getattr(cat.relationships[other.ID], field, 0)
                    for field in ("like", "romance", "respect", "trust", "comfort")
                }
                for other in people
                if other is not cat and other.ID in cat.relationships
            },
        )
        for cat in people
    }


def _changes(before, people):
    after = _effects(people)
    result = {}
    for identifier, row in after.items():
        old = before[identifier]
        result[identifier] = dict(
            experience=row["experience"] - old["experience"],
            relationships={
                other: {
                    field: value - old["relationships"].get(other, {}).get(field, 0)
                    for field, value in values.items()
                    if value != old["relationships"].get(other, {}).get(field, 0)
                }
                for other, values in row["relationships"].items()
            },
        )
    return result


def relationship_report(result):

    if not isinstance(result, dict):
        return {}
    rows = {}
    for cat, text in result.items():
        identifier = cat if isinstance(cat, str) else getattr(cat, "ID", None)
        if not isinstance(identifier, str) or not isinstance(text, str):
            raise activities.ActivityError(
                "The native relationship report could not be recorded. Reload your last save."
            )
        rows[identifier] = text
    return rows


def border_context(patrol, row, game):

    from wilder_worlds_core.clan_wars import target_group

    if row["kind"] != "border":
        return None
    neighbor = target_group(game.clan, getattr(patrol, "other_clan", None))
    if neighbor is None or neighbor == row["group"]:
        return None
    if (route := getattr(patrol, "_ww_territory_route", None)) is not None:
        site = route["site"]
        if (
            route["category"] != "clangen"
            or route["residence"]["group"] != row["group"]
            or site["category"] != "border"
            or site.get("kind") != "clan"
            or site.get("neighbor") != neighbor
            or target_group(game.clan, route["neighbor"]) != neighbor
        ):
            return None
    return dict(
        group=row["group"],
        target=neighbor,
        participants=list(row["participants"]),
        source=patrol.patrol_event.patrol_id,
    )


def field_site(patrol, row, game):

    route = getattr(patrol, "_ww_territory_route", None)
    if route is None:
        return None
    if route["category"] != "clangen" or route["residence"]["group"] != row["group"]:
        raise activities.ActivityError(
            "The field destination belongs to a different departure."
        )
    site = route["site"]
    clan = groups(game.clan)[row["group"]]
    biome = (
        route.get("biome")
        or site.get("biome")
        or getattr(clan, "override_biome", None)
        or clan.biome
    )
    return dict(
        schema=1,
        group=row["group"],
        id=site["id"],
        category=site["category"],
        biome=str(biome).casefold(),
        water_body=site.get("water_body"),
        significant_water=site.get("significant_water") is True,
    )


def departure_conditions(row, owner, game):

    from wilder_worlds_core.ground_conditions import snapshot, heat_evidence
    from wilder_worlds_core.field_conflict import capture

    subject = owner.all_cats[row["participants"][0]]
    result = dict(
        ground_conditions=snapshot(game, row["group"], subject),
        heat_conditions=heat_evidence(subject, game),
    )
    if row["kind"] in ("hunting", "border", "med"):
        result["conflict_context"] = capture(game, row["group"], row["tick"])
    return result


def lesson_details(row, owner, game):
    if row["kind"] != "training":
        return {}
    from .practice_requests import KEY, valid

    pairs = {}
    promises = []
    for entry in row.get("lessons", ()):
        pupil = owner.all_cats[entry["cat"]]
        teacher = row["mentors"].get(pupil.ID)
        if (teacher not in row["participants"] or pupil.ID not in row["participants"]
                or pupil.mentor != teacher or entry.get("temporary_herb_helper")):
            continue
        pairs[pupil.ID] = teacher
        request = (pupil.history.beginning or {}).get(KEY)
        if (valid(request) and request["answer"] in ("again", "instead")
                and request["world"] == str(game.clan.name) and request["group"] == row["group"]
                and request["mentor"] == teacher and request["pupil"] == pupil.ID
                and request["target"] == row["focus"] and request.get("completed") == row["id"]
                and request.get("completed_week") == row["tick"]):
            promises.append(pupil.ID)
    return dict(lesson_pairs=pairs, kept_promises=promises)


def dispatch_note(row, game, schedule=None):
    # A cat who saw the crew leave knows the assignment, even if no one
    # shares the outcome. Keep encounter details out of this account.
    actor = game.clan.your_cat
    if (
        not row.get("week_end_crew")
        or row.get("dispatch_viewer") != actor.ID
        or row["group"] != current_group(actor, game.clan)
        or row["kind"] not in ("hunting", "border")
        or row["status"] != "completed"
    ):
        return ""
    from .patrol_planning import occupied_times

    if schedule is None:
        schedule = activities.read(game)
    if schedule and (row["tick"], row["period"]) in occupied_times(schedule, actor):
        return ""
    roster = row.get("names")
    if not isinstance(roster, dict) or not all(
        isinstance(roster.get(cat), str) and roster[cat] for cat in row["participants"]
    ):
        return ""
    names = [roster[cat] for cat in row["participants"]]
    party = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    when = {"dawn": "at dawn", "daytime": "during the day",
            "dusk": "at dusk", "night": "after dark"}[row["period"]]
    task = "to hunt" if row["kind"] == "hunting" else "to check the border"
    return f"{party} left camp {when} {task}."


def hunt_recollection(row, viewer, *, recap=False):
    memory = row.get("hunt_memory")
    if (isinstance(memory, dict) and memory.get("viewer") == viewer.ID
            and viewer.ID in row["participants"] and isinstance(memory.get("text"), str)):
        thought = memory.get("thought") if recap else None
        return "<br><br>" + (thought + " " if isinstance(thought, str) else "") + memory["text"]
    return ""


def _publish(row, owner, game, text, *, effects=None, source=None, conditions=None):
    from scripts.event_class import Single_Event

    people = [owner.all_cats[i] for i in row["participants"]]
    conditions = (
        departure_conditions(row, owner, game) if conditions is None else conditions
    )
    if source is not None and row["kind"] == "training" and row.get("lessons"):
        from .mentor_outings import lesson_account

        text = lesson_account(row, owner, game, patrol_text=text)
    row.update(status="completed", summary=text, effects=deepcopy(effects or {}))
    row.update(deepcopy(conditions))
    from wilder_worlds_core.recovery_care import record_activity

    for cat in people:
        record_activity(game, cat, row)
    if source is not None:
        row["native_patrol"] = source
    brook_record_life(
        people,
        game.clan.age,
        groups(game.clan)[row["group"]].name,
        "Weekly activity",
        text,
        dict(
            ww_tick=row["tick"],
            activity=row["id"],
            leader=row["leader"],
            participants=row["participants"],
            kind=row["kind"],
            focus=row["focus"],
            changes=row["effects"],
            native_patrol=source,
            **lesson_details(row, owner, game),
        ),
        key=row["id"] + "|completed",
        recipients=row["participants"],
        observers=row["participants"],
    )
    if row.get("lesson_view"):
        from .mentor_outings import lesson_report

        text = lesson_report(row, game.clan.your_cat)
    if row.get("hunt_memory"):
        text += hunt_recollection(row, game.clan.your_cat, recap=True)
    if row.get("week_end_crew") and game.clan.your_cat.ID not in row["participants"]:
        from wilder_worlds_core.nursery_patrols import remember_departure

        text = escape(dispatch_note(row, game))
        if text:
            remember_departure(row, owner, game)
    event = Single_Event(text, ["misc", "relation"], list(row["participants"]))
    event._ww_event_unknown_fields = {"ww_weekly_activity": row["id"], "ww_outing_kind": row["kind"]}
    if text and (
        row["group"] == current_group(game.clan.your_cat, game.clan)
        or game.clan.your_cat.ID in row["participants"]
    ):
        game.cur_events_list.append(event)
    from .apprentice_search import after_lesson

    after_lesson(row, owner, game)
    journal = activities.journal(game)
    journal.dirty = True
    dirty()
    return event


def request(identifier, revision, *, owner=None, game=None):
    if game is None:
        owner, game = environment()
    with savepoint(owner, game, random):
        answer, changed = activities.request(owner, game, identifier, revision)
        if changed:
            row = activities.plan(game, identifier)
            player = game.clan.your_cat
            gains = {}
            if answer["status"] == "approved" and "changes" not in answer:
                for i in answer["authorities"]:
                    authority = owner.all_cats[i]
                    if authority is player:
                        continue
                    gains[i] = change(
                        authority,
                        player,
                        (("trust", 1), ("respect", 1)),
                        answer["text"],
                    )
            answer.setdefault("changes", gains)
            activities.journal(game).dirty = True
        return answer


@contextmanager
def _training_transaction(owner, game, people):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    graph = Graph()
    for cat in people:
        for skill in (cat.skills.primary, cat.skills.secondary):
            graph.object(skill)
    slots = list(switch_get_value(Switch.patrolled))
    with savepoint(
        owner,
        game,
        random,
        participants=people,
        history_participants=(),
        journal_readonly=("records", "snapshot", "backup"),
    ):
        try:
            yield
        except BaseException:
            graph.restore()
            switch_set_value(Switch.patrolled, slots)
            raise


def train(
    game, owner, identifier, revision, *, skill_factory=None, learn=False, learner=None
):
    row = activities.plan(game, identifier, revision)
    start_allowed(row, game, owner=owner)
    if (
        row["kind"] != "training"
        or row["status"] != "planned"
        or not activities.live(row, owner, game)
    ):
        raise activities.ActivityError(
            "This group is no longer training at the hollow."
        )
    focus = dict(drills(game)).get(row["focus"])
    if focus is None:
        raise activities.ActivityError("That planned exercise is unavailable.")
    if skill_factory is None:
        from scripts.cat.skills import Skill

        skill_factory = Skill
    factory = skill_factory
    people = [owner.all_cats[i] for i in row["participants"]]
    if game.clan.your_cat in people:
        answer = row["requests"].get(game.clan.your_cat.ID)
        if answer is None or answer["status"] != "approved":
            raise activities.ActivityError(
                "Confirm this outing in This week before joining the session."
            )
    with _training_transaction(
        owner,
        game,
        [
            *people,
            game.clan.your_cat,
            *(owner.all_cats[i] for i in row["mentors"].values()),
        ],
    ):
        before = _effects(people)
        lessons = []
        accounts = []
        from .mentor_outings import learners, completed_drill
        from .lesson_outcomes import prepare
        from .training import DRILL_SKILLS, lesson_reward
        from wilder_worlds_core.ground_conditions import snapshot
        from wilder_worlds_core.litter_news import joined_names

        ground = snapshot(game, row["group"], game.clan.your_cat)
        memory = ""
        for cat in learners(row, owner):
            pupil_mentor = owner.all_cats[row["mentors"][cat.ID]]
            from .practice_requests import planned, exercise

            promise = planned(cat, pupil_mentor, row, game)
            drill = exercise(promise) if promise else row["tick"] % 2
            preparation = prepare(cat, pupil_mentor, focus, ground)
            succeeded = random.random() < preparation["success_chance"]
            skill = next(
                (
                    s
                    for s in (cat.skills.primary, cat.skills.secondary)
                    if s and s.path == focus
                ),
                None,
            )
            if skill is None:
                slot = (
                    "primary"
                    if cat.skills.primary is None
                    else "secondary"
                    if cat.skills.secondary is None
                    else None
                )
                if slot is None and cat is learner and learn:
                    slot = "secondary"
                if slot is not None:
                    skill = factory(focus, 0, interest_only=True)
                    setattr(cat.skills, slot, skill)
            from .assessments import experience_target

            progress = lesson_reward(
                row["focus"],
                cat,
                pupil_mentor,
                skill,
                rng=random,
                path=focus,
                successful=succeeded,
            )
            progress.update(
                chance=preparation["success_chance"],
                exercise_success=succeeded,
                lesson_preparation=deepcopy(preparation),
            )
            account = completed_drill(pupil_mentor, cat, row["focus"], drill, succeeded)
            accounts.append(escape(account))
            for first, second in ((pupil_mentor, cat), (cat, pupil_mentor)):
                change(
                    first,
                    second,
                    (("like", 2), ("trust", 2)),
                    account,
                )
            record = dict((cat.history.beginning or {}).get("training_hollow", {}))
            record.update(
                moon=game.clan.age,
                week_tick=row["tick"],
                mentor=pupil_mentor.ID,
                exercise=drill,
                demonstration=False,
                focus=row["focus"],
                activity=row["id"],
                **progress,
                assessment_goal=experience_target(cat, pupil_mentor)
                if str(cat.status.rank) == "apprentice"
                else None,
            )
            if cat.history.beginning is None:
                cat.history.beginning = {}
            cat.history.beginning["training_hollow"] = record
            if cat is game.clan.your_cat:
                from .mentor_outings import remember_game

                memory = remember_game(cat, record, owner, game)
            from .training_checks import note_lesson

            note_lesson(cat, pupil_mentor, game)
            lessons.append(
                dict(cat=cat.ID, exercise=drill, **progress, assessment_goal=record["assessment_goal"])
            )
        row["lessons"] = lessons
        from .mentor_outings import lesson_account

        text = lesson_account(row, owner, game, memory=memory)
        event = _publish(row, owner, game, text, effects=_changes(before, people))
        return True, event.text


def camp_work(game, owner, identifier, revision):
    row = activities.plan(game, identifier, revision)
    if row.get("camp_watch"):
        from .camp_watch import finish

        return finish(game, owner, row)
    start_allowed(row, game, owner=owner)
    if (
        row["kind"] != "camp"
        or row["status"] != "planned"
        or not activities.live(row, owner, game)
    ):
        raise activities.ActivityError("These camp duties are no longer available.")
    people = [owner.all_cats[i] for i in row["participants"]]
    with savepoint(
        owner,
        game,
        random,
        participants=[*people, owner.all_cats[row["leader"]], game.clan.your_cat],
        history_participants=(),
        journal_readonly=("records", "snapshot", "backup"),
    ):
        leader = owner.all_cats[row["leader"]]
        before = _effects(people)
        for cat in people:
            if (
                cat is not leader
                and row["mentors"].get(cat.ID) == leader.ID
                and activities.fit(leader, row["group"], game)
            ):
                change(
                    cat,
                    leader,
                    (("trust", 1),),
                    f"{leader.name} supervised {cat.name} during camp duties.",
                )
                change(
                    leader,
                    cat,
                    (("respect", 1),),
                    f"{cat.name} helped with the assigned camp duties.",
                )
        if row.get("companions"):
            from .day_plans import finish

            text = finish(row, people, game, change)
            _publish(row, owner, game, text, effects=_changes(before, people))
            return True, text
        from integration.quarter_moon.event_groups import bedding_text

        text = bedding_text([escape(str(cat.name)) for cat in people])
        if row.get("mentor_cover"):
            from .mentor_cover import describe

            text = escape(describe(row)) + " " + text
        _publish(row, owner, game, text, effects=_changes(before, people))
        return True, text


def _bound(patrol, owner, game):
    binding = getattr(patrol, BOUND, None)
    if binding is None:
        return None
    if (
        binding["world"] is not game.clan
        or binding["player"] is not game.clan.your_cat
        or binding["tick"] != activities.tick(game)
    ):
        raise activities.ActivityError(
            "The planned outing changed. Review this week again."
        )
    row = activities.plan(game, binding["id"], binding["revision"])

    if (
        (
            row["status"] == "planned"
            and not activities.live(
                row, owner, game, check_field_time=EXECUTING.get() is not row
            )
        )
        or {cat.ID for cat in binding["people"]} != set(row["participants"])
        or any(owner.all_cats.get(cat.ID) is not cat for cat in binding["people"])
    ):
        raise activities.ActivityError(
            "A member of this outing is no longer available."
        )
    return row


def bind(patrol, identifier, revision, owner, game, *, automatic=False):
    row = activities.plan(game, identifier, revision)
    if (
        row["kind"] not in ("hunting", "border", "med", "training")
        or row["status"] != "planned"
    ):
        raise activities.ActivityError("This outing cannot depart now.")
    from .training_checks import FOCUS

    if row["kind"] == "hunting" and row["focus"] == FOCUS:
        raise activities.ActivityError(
            "Open the mentor’s training progress check from Clan activities."
        )
    if not automatic:
        player = game.clan.your_cat
        if (
            player.ID not in row["participants"]
            or row["requests"].get(player.ID, {}).get("status") != "approved"
        ):
            raise activities.ActivityError("Ask to join this group first.")
    people = tuple(owner.all_cats[i] for i in row["participants"])
    setattr(
        patrol,
        BOUND,
        dict(
            id=identifier,
            revision=revision,
            tick=row["tick"],
            world=game.clan,
            player=game.clan.your_cat,
            people=people,
            automatic=automatic,
        ),
    )
    _bound(patrol, owner, game)
    return people, row["kind"]


@contextmanager
def _report_transaction(patrol, row, owner, game):
    binding = getattr(patrol, BOUND)
    people = binding["people"]
    player = game.clan.your_cat
    if not binding["automatic"] or player.ID in row["participants"]:
        # A patrol you joined can also change your memories of other cats.
        with savepoint(
            owner,
            game,
            random,
            participants=[*people, player],
            history_participants=(),
            journal_readonly=("records", "snapshot", "backup"),
        ):
            yield
        return

    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    # The hunt has already happened. If its report fails, keep the catch
    # and the outcome so retrying can publish the same result exactly once.
    if (owner.all_cats.get(player.ID) is not player
            or any(owner.all_cats.get(cat.ID) is not cat for cat in people)
            or {cat.ID for cat in people} != set(row["participants"])):
        raise activities.ActivityError("The patrol changed before its report was ready.")
    graph = Graph()
    graph.shallow(row)
    graph.shallow(game.cur_events_list)
    graph.shallow(game._ww_active_activity_patrols)
    graph.shallow(vars(activities.journal(game)))
    for cat in people:
        graph.visit(cat.injuries)
        graph.visit(cat.illnesses)
        history = cat.history
        # A report appends one event and replaces the knowledge entry.
        # Earlier memories and maps in the same history stay untouched.
        graph.shallow(vars(history))
        graph.shallow(history.beginning)
        if history.beginning:
            graph.shallow(history.beginning.get("brook_life_events"))
    saved = switch_get_value(Switch.saved_clan)
    rng = random.getstate()
    try:
        yield
    except BaseException:
        graph.restore()
        random.setstate(rng)
        switch_set_value(Switch.saved_clan, saved)
        raise


@contextmanager
def _setup_transaction(patrol, owner, game, *, people=None):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    slots = list(switch_get_value(Switch.patrolled))
    graph = Graph()
    graph.object(patrol)
    graph.visit(type(patrol).used_patrols)
    participants = None if people is None else [*people, game.clan.your_cat]
    history_cats = (
        None
        if people is None
        else [
            cat
            for cat in owner.all_cats.values()
            if isinstance(cat.history.beginning, dict)
            and any(
                key in cat.history.beginning
                for key in ("brook_pois", "ww_residence_maps")
            )
        ]
    )
    with savepoint(
        owner,
        game,
        random,
        participants=participants,
        history_participants=history_cats,
        journal_readonly=() if people is None else ("records", "snapshot", "backup"),
    ):
        try:
            yield
        except BaseException:
            graph.restore()
            switch_set_value(Switch.patrolled, slots)
            raise


class OutingInterrupted(activities.ActivityError):
    pass


def _departure_markers(game):
    from scripts.game_structure.game.switches import Switch, switch_get_value

    return (game.patrolled, getattr(game, "dated_cats", []),
            switch_get_value(Switch.patrolled))


def _release_departure(patrol, game):
    from scripts.game_structure.game.switches import Switch, switch_set_value

    current = _departure_markers(game)
    for markers, added in zip(current, patrol._ww_departure_additions):
        for marker in added.elements():
            if marker in markers:
                markers.remove(marker)
    switch_set_value(Switch.patrolled, current[-1])


@contextmanager
def _outing_outcome(patrol, row, owner, game, *, personal=False):
    from scripts.game_structure.game.switches import Switch, switch_get_value, switch_set_value

    graph = Graph()
    graph.object(patrol)
    event = patrol.patrol_event
    graph.object(event)
    for field in ("success_outcomes", "fail_outcomes", "antag_success_outcomes", "antag_fail_outcomes"):
        for outcome in getattr(event, field, ()) or ():
            graph.object(outcome)
    graph.visit(type(patrol).used_patrols)
    herbs = getattr(game.clan, "herb_supply", None)
    for value in (herbs, getattr(game.clan, "freshkill_pile", None),
                  *game.clan.all_other_clans):
        graph.object(value)
    for store in getattr(herbs, "_storage_groups", {}).values():
        for entries in store.values():
            for entry in entries:
                graph.object(entry)
    slots = list(switch_get_value(Switch.patrolled))

    failure = None
    try:
        # Patrols append journal entries. Existing rows are an archive. Keep the
        # original index for rollback while still tracing every live cat and history.
        with savepoint(
            owner, game, random, graph=graph,
            journal_readonly=("records", "snapshot", "backup"),
        ):
            patrol._ww_outcome_graph = graph
            try:
                yield
            except Exception as error:
                failure = error
                raise
            finally:
                del patrol._ww_outcome_graph
    except Exception as error:
        if error is not failure:
            raise
        switch_set_value(Switch.patrolled, slots)
        _release_departure(patrol, game)
        message = "This outing could not be completed. You can return to camp and save your progress."
        if personal:
            activities.current(game)["personal_outings"].remove(row)
        else:
            row.update(status="cancelled", reason="The outing was interrupted.")
            game._ww_active_activity_patrols.pop(row["id"], None)
        activities.journal(game).dirty = True
        dirty()
        raise OutingInterrupted(message) from error


def _checked_outcome(result):
    if (not isinstance(result, (tuple, list)) or len(result) != 4
            or not all(isinstance(text, str) for text in result[:2])):
        raise activities.ActivityError("The patrol returned an incomplete result.")
    return result


def prepare_destination(patrol, row, people, game):

    if row.get("report_order") is not None:
        if getattr(patrol, "_ww_territory_route", None) is not None:
            return
        from wilder_worlds_core.services import optional_callback

        route = optional_callback(game, "native.leader.report-route")
        if route is None:
            raise activities.ActivityError(
                "The assigned report route is unavailable. This patrol cannot depart."
            )
        try:
            prepared = route(row["report_order"], people, row["leader"], row["period"])
        except ValueError as error:
            raise RuntimeError(str(error)) from error
        patrol._ww_territory_route = prepared
        row["field_site"] = field_site(patrol, row, game)
        return
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if (
        "beyond-the-borders.patrol-prepare" not in getattr(runtime, "capabilities", {})
        or getattr(patrol, "_ww_territory_route", None) is not None
    ):
        return
    runtime.get("beyond-the-borders.patrol-flush")()
    if row.get("expedition"):
        try:
            patrol._ww_territory_route = runtime.get("beyond-the-borders.patrol-prepare")(
                runtime.get("beyond-the-borders.team-read")(), row["destination"]["id"],
                people, "border", expedition=row["expedition"], leader=row["leader"], period=row["period"]
            )
        except ValueError as error:
            raise RuntimeError(str(error)) from error
        row["field_site"] = field_site(patrol, row, game)
        return
    sites = list(runtime.get("beyond-the-borders.patrol-sites")(row["kind"]))
    assigned = row.get("destination")
    if assigned is not None:
        sites = [site for site in sites if site["id"] == assigned["id"]]
    else:
        if row["kind"] in ("med", "border"):
            # Random routes must leave the promised border free for its own crew.
            reserved = {plan["destination"]["id"] for plan in (activities.current(game) or {}).get("plans", [])
                        if plan.get("destination") and plan["kind"] == "border"
                        and plan["period"] == row["period"] and plan["group"] == row["group"]
                        and plan["status"] == "planned" and time_slots.reserved(plan)}
            sites = [site for site in sites if site["id"] not in reserved]
        rng = activities._rng(game, row["id"] + "|destination", people)
        if row["kind"] == "med":
            from expansions.beyond_the_borders.medicine_routes import herb_routes

            sites = herb_routes(sites, rng)
        else:
            rng.shuffle(sites)
    for site in sites:
        snapshot = runtime.get("beyond-the-borders.team-read")()
        try:
            route = runtime.get("beyond-the-borders.patrol-prepare")(
                snapshot, site["id"], people, row["kind"], period=row["period"]
            )
        except ValueError:
            continue
        patrol._ww_territory_route = route
        row["destination"] = dict(id=site["id"], name=site.get("name", site["id"]))
        row["field_site"] = field_site(patrol, row, game)
        return
    if assigned is not None:
        raise RuntimeError(
            "The assigned route is no longer available. This outing cannot depart."
        )
    raise RuntimeError(
        "No discovered route is available for this group’s planned patrol."
    )


def needs_permission(cat, game):
    group = current_group(game.clan.your_cat, game.clan)
    return (
        group is not None
        and activities.apprentice(cat)
        and current_group(cat, game.clan) == group
    )


def participant_time_error(owner, game, people, period):

    if period not in time_slots.PERIODS:
        return "Choose a current activity time."
    for cat in people:
        if owner.all_cats.get(cat.ID) is not cat:
            return "The selected activity cats changed. Choose the group again."
        if reason := time_slots.error(cat, period, game):
            return str(cat.name) + ": " + reason
    return ""


def refuge_task_time(owner, game, people, period, *, purpose="task"):
    if purpose == "escape":
        # A family may leave without the player. Only the travellers' duties matter.
        for cat in people:
            for row in time_slots.appointments(cat, game):
                if row["status"] == "active" or row["period"] == period:
                    return f"{cat.name} is busy. Your family needs a free night to leave."
                if row["status"] != "completed" and row["kind"] != "rest" and not row.get("optional"):
                    return f"{cat.name} still has duties to finish before leaving."
            if time_slots.field_used(cat, period, game):
                return f"{cat.name} has already been out on patrol tonight."
        return ""
    action = (
        "moving to your new Clan"
        if purpose == "move"
        else "undertaking the receiving Clan task"
    )
    value = activities.current(game)
    if value is None:
        return "Review This week before " + action + "."
    actor = game.clan.your_cat
    required = [
        row
        for row in value["plans"]
        if actor.ID in row["participants"]
        and not row.get("optional")
        and row["status"] != "cancelled"
        and row["kind"] != "rest"
    ]
    if any(row["status"] != "completed" for row in required):
        return "Finish your assigned duties before " + action + "."
    if any(
        time_slots.PERIODS.index(row["period"]) >= time_slots.PERIODS.index(period)
        for row in required
    ):
        return "Choose a task time after your completed duties."
    if reason := participant_time_error(owner, game, people, period):
        return reason
    for cat in people:
        if any(
            row["status"] in ("active", "completed")
            and time_slots.PERIODS.index(row["period"])
            > time_slots.PERIODS.index(period)
            for row in time_slots.appointments(cat, game)
        ):
            return (
                "That time has already passed for "
                + str(cat.name)
                + ". Choose a later time."
            )
        if any(row["status"] == "active" for row in time_slots.appointments(cat, game)):
            return str(cat.name) + " must finish their current outing first."
        if time_slots.field_used(cat, period, game):
            return str(cat.name) + " has already used this patrol time."
    return ""


def free_outing_error(owner, game, people, kind, period):

    actor = game.clan.your_cat
    value = activities.current(game)
    if value is None:
        return "Review This week before arranging a free-time outing."
    from wilder_worlds_core.patrol_authority import work_limit

    if reason := work_limit(actor, value["plans"], period):
        return reason
    for cat in people:
        group = current_group(actor, game.clan)
        if not activities.fit(cat, group, game, allow_duty=kind == "med"):
            return "A selected cat has recovery or camp duties to attend to."
        if conflict := time_slots.error(cat, period, game):
            return str(cat.name) + ": " + conflict
        if time_slots.field_used(cat, period, game):
            return str(cat.name) + " has already spent this patrol time."
    return ""


def assigned_patrol_execution(patrol, owner, game, people, kind):

    row = _bound(patrol, owner, game)
    if row is None:
        return False
    if (
        EXECUTING.get() is not row
        or row["status"] != "planned"
        or row["kind"] != kind
        or {cat.ID for cat in people} != set(row["participants"])
    ):
        raise activities.ActivityError(
            "The assigned patrol must use its approved group and departure."
        )
    return True


def apprentice_cleared(cat, game, category, period):
    if category == "df" or not needs_permission(cat, game):
        return True
    if category == "clangen":
        if cat is not game.clan.your_cat:
            return False
        from wilder_worlds_core.patrol_authority import work_limit

        schedule = activities.current(game)
        return bool(schedule and not work_limit(cat, schedule["plans"], period))
    row = activities.assigned(cat, game)
    return category in ("lifegen", "df", "date") and row is not None and row["status"] == "completed"


def guard(cats, game, period=None):
    binding = EXECUTING.get()
    reserved = [cat for cat in cats if activities.busy(cat, game, period)]
    if binding is not None:
        if {cat.ID for cat in cats} != set(binding["participants"]):
            raise RuntimeError(
                "The planned patrol must keep its approved participants."
            )
        return
    if reserved:
        raise RuntimeError(
            "These cats already have weekly duties. Open This week to ask to join their group."
        )
    from scripts.game_structure.game.switches import Switch, switch_get_value

    category = switch_get_value(Switch.patrol_category)
    if any(not apprentice_cleared(cat, game, category, period) for cat in cats):
        raise RuntimeError("An apprentice’s mentor must approve their weekly outing.")


def selection(screen, game):
    if getattr(screen.patrol_obj, BOUND, None) is not None:
        return
    from .period_ui import selection as time_selection

    owner, _ = environment()
    time_selection(screen, owner, game)
    from scripts.game_structure.game.switches import Switch, switch_get_value

    category = switch_get_value(Switch.patrol_category)
    from wilder_worlds_core.patrol_authority import personal_limit

    actor = game.clan.your_cat
    period = screen.patrol_obj._ww_activity_period
    reserved = category == "clangen" and personal_limit(game, period)

    def free(cat):
        if reserved and cat is actor:
            return False
        if category == "clangen" and time_slots.departure_error(cat, period, game):
            return False
        return not activities.busy(cat, game, period) and apprentice_cleared(cat, game, category, period)

    screen.able_cats = [cat for cat in screen.able_cats if free(cat)]
    screen.current_patrol = [cat for cat in screen.current_patrol if free(cat)]
    if screen.selected_cat is not None and not free(screen.selected_cat):
        screen.selected_cat = None


def install_patrol(cls, owner, game):
    if cls.__dict__.get("_ww_weekly_activities_installed", False):
        return
    from .lesson_outcomes import install_influence

    install_influence()
    original_setup, original_proceed, original_add = (
        cls.setup_patrol,
        cls.proceed_patrol,
        cls.add_patrol_cats,
    )
    if hasattr(cls, "_companion_chance"):
        original_chance = cls._companion_chance

        @wraps(original_chance)
        def chance(patrol, *args, **kwargs):
            if getattr(patrol.patrol_event, "_ww_mentor_lesson", False):
                from .lesson_outcomes import native_chance

                return native_chance(patrol)
            result = original_chance(patrol, *args, **kwargs)
            if getattr(patrol, "_ww_crew_check", False):
                from .patrol_teamwork import challenge

                return challenge(patrol, *result, owner=owner, game=game)
            return result

        cls._companion_chance = chance
    if hasattr(cls, "get_possible_patrols"):
        original_pools = cls.get_possible_patrols

        @wraps(original_pools)
        def pools(patrol, current_season, biome, camp, patrol_type, *args, **kwargs):
            row = _bound(patrol, owner, game)
            if row is not None and row["kind"] in (
                "training",
                "hunting",
                "border",
                "med",
            ):
                from .mentor_outings import events

                authored = events(patrol, row, owner, game, current_season, biome, camp)
                if authored is not None:
                    return authored
            return original_pools(
                patrol, current_season, biome, camp, patrol_type, *args, **kwargs
            )

        cls.get_possible_patrols = pools
    if hasattr(cls, "calculate_success"):
        original_roll = cls.calculate_success

        @wraps(original_roll)
        def roll(patrol, *args, **kwargs):
            result = original_roll(patrol, *args, **kwargs)
            if getattr(patrol, "_ww_crew_check", False):
                patrol._ww_team_success = bool(result[1])
            if getattr(patrol.patrol_event, "_ww_mentor_lesson", False):
                patrol._ww_lesson_success = bool(result[1])
            return result

        cls.calculate_success = roll

    @wraps(original_add)
    def add(patrol, *args, **kwargs):
        result = original_add(patrol, *args, **kwargs)
        game.patrolled[:] = list(dict.fromkeys(game.patrolled))
        row = EXECUTING.get()
        if row is not None:
            patrol.patrol_leader = owner.all_cats[row["leader"]]
            patrol.patrol_leader_name = str(patrol.patrol_leader.name)
            if (
                patrol.random_cat is patrol.patrol_leader
                and len(patrol.patrol_cats) > 1
            ):
                patrol.random_cat = random.choice(
                    [
                        cat
                        for cat in patrol.patrol_cats
                        if cat is not patrol.patrol_leader
                    ]
                )
                patrol.random_cat_name = str(patrol.random_cat.name)
        return result

    @wraps(original_setup)
    def setup(patrol, people, kind):
        row = _bound(patrol, owner, game)
        departure = [Counter(markers) for markers in _departure_markers(game)]
        if row is None:
            from scripts.game_structure.game.switches import Switch, switch_get_value

            category_name = switch_get_value(Switch.patrol_category)
            dream = (
                category_name == "date"
                and getattr(patrol, "_ww_dream_date", None) is not None
            )
            period = (
                "night"
                if dream or category_name == "df"
                else getattr(patrol, "_ww_activity_period", None) or "daytime"
            )
            guard(people, game, period)
            if category_name == "clangen" and any(
                time_slots.field_used(cat, period, game) for cat in people
            ):
                raise activities.ActivityError(
                    "A selected cat has already spent this patrol time."
                )
            if game.clan.your_cat in people and any(
                item["status"] == "active"
                for item in time_slots.appointments(game.clan.your_cat, game)
            ):
                raise activities.ActivityError(
                    "Finish your current outing before beginning another activity."
                )
            for cat in people:
                conflict = time_slots.error(cat, period, game)
                if conflict:
                    raise activities.ActivityError(str(cat.name) + ": " + conflict)
            with _setup_transaction(
                patrol,
                owner,
                game,
                people=people if category_name == "clangen" else None,
            ):
                patrol._ww_activity_period = period
                before = _effects(people)
                text = original_setup(patrol, people, kind)
                time_slots.reserve(
                    patrol,
                    people,
                    category_name if category_name != "clangen" else kind,
                    game,
                )
                patrol._ww_personal_time_before = before
                patrol._ww_departure_additions = [
                    Counter(markers) - earlier
                    for markers, earlier in zip(_departure_markers(game), departure)
                ]
                return text
        start_allowed(row, game, owner=owner)
        conflict = (
            time_slots.error(game.clan.your_cat, row["period"], game, exclude=row["id"])
            if game.clan.your_cat in people
            else ""
        )
        if (
            row["status"] != "planned"
            or row["kind"] != kind
            or conflict
            or any(time_slots.field_used(cat, row["period"], game) for cat in people)
        ):
            raise RuntimeError("This planned patrol is no longer available.")
        with _setup_transaction(patrol, owner, game, people=people):
            token = EXECUTING.set(row)
            try:
                prepare_destination(patrol, row, people, game)
                before = _effects(people)
                conditions = departure_conditions(row, owner, game)
                text = original_setup(patrol, people, kind)
                row.update(
                    status="active", intro=text, source_id=patrol.patrol_event.patrol_id
                )
                getattr(patrol, BOUND)["before"] = before
                getattr(patrol, BOUND)["conditions"] = conditions
                game._ww_active_activity_patrols = {
                    **getattr(game, "_ww_active_activity_patrols", {}),
                    row["id"]: patrol,
                }
                activities.journal(game).dirty = True
                patrol._ww_departure_additions = [
                    Counter(markers) - earlier
                    for markers, earlier in zip(_departure_markers(game), departure)
                ]
                if memory := getattr(patrol.patrol_event, "_ww_hunt_memory", None):
                    return text + "<br><br>" + memory["thought"]
                return text
            finally:
                EXECUTING.reset(token)

    def resolve_patrol(patrol, response):
        from wilder_worlds_core.border_conflict import patrol_stakes

        with patrol_stakes(game.clan, getattr(patrol, "patrol_event", None)):
            return original_proceed(patrol, response)

    def resolve_crew(patrol, response, row):
        from .patrol_teamwork import account

        kind = row.get("kind")
        patrol._ww_crew_check = kind in ("border", "hunting") and response == "proceed"
        patrol._ww_pair_hunt = kind == "hunting" and (row.get("tick", 0) + sum(map(ord, str(row.get("id", ""))))) % 3 == 0
        patrol._ww_team_context = (game.clan.your_cat, row.get('tick', 0), kind)
        patrol._ww_truces = []
        patrol._ww_disagree = patrol._ww_team_success = patrol._ww_rift = None
        try:
            result = resolve_patrol(patrol, response)
            return account(patrol, result, change)
        finally:
            patrol._ww_crew_check = False
            patrol._ww_team_context = (None, 0, None)
            patrol._ww_truces = []
            patrol._ww_disagree = patrol._ww_rift = None

    @wraps(original_proceed)
    def proceed(patrol, response):
        row = _bound(patrol, owner, game)
        if row is None:
            if getattr(patrol, "_ww_personal_time_slot", None) is None:
                return resolve_patrol(patrol, response)
            row = time_slots.personal_row(patrol, game)
            binding = patrol._ww_personal_departure
            if any(owner.all_cats.get(cat.ID) is not cat for cat in binding["people"]):
                raise activities.ActivityError(
                    "This patrol no longer matches its actual cats."
                )
            receipt = getattr(patrol, "_ww_personal_execution", None)
            if receipt is not None and receipt["response"] != response:
                raise activities.ActivityError(
                    "This activity already has a submitted choice."
                )
            if receipt is not None and receipt["state"] == "failed":
                raise activities.ActivityError(
                    "This native outing was interrupted. Reload the last save before continuing."
                )
            if row["status"] == "completed" and receipt is not None:
                return receipt["result"]
            if receipt is None:
                receipt = dict(response=response, state="executing")
                patrol._ww_personal_execution = receipt
                try:
                    with _outing_outcome(patrol, row, owner, game, personal=True):
                        result = _checked_outcome(resolve_crew(patrol, response, row))
                    receipt.update(state="native_done", result=result)
                except OutingInterrupted:
                    raise
                except BaseException:
                    receipt["state"] = "failed"
                    row["error"] = (
                        "The native outing was interrupted; reload the last save."
                    )
                    dirty()
                    raise

            result = receipt["result"]
            if "effects" not in receipt:
                effects = _changes(patrol._ww_personal_time_before, binding["people"])
                relationships = (
                    relationship_report(result[2]) if len(result) > 2 else {}
                )
                receipt.update(effects=effects, relationships=relationships)
            patrol._ww_time_response = response
            time_slots.complete(
                patrol,
                result,
                game,
                effects=receipt["effects"],
                relationships=receipt["relationships"],
            )
            patrol._ww_personal_time_result = result
            dirty()
            return result
        if row["status"] == "completed" and row.get("response") == response:
            result = getattr(patrol, "_ww_activity_result", None)
            if result is None:
                raise activities.ActivityError(
                    "This outing is already recorded in This week."
                )
            return result
        if row["status"] != "active":
            raise activities.ActivityError("This outing already has a result.")
        receipt = getattr(patrol, "_ww_activity_execution", None)
        if receipt is not None and receipt["response"] != response:
            raise activities.ActivityError(
                "This outing already has a different submitted choice."
            )
        if receipt is not None and receipt["state"] == "failed":
            raise activities.ActivityError(
                "This native outing was interrupted. Reload the last save before continuing."
            )
        if receipt is None:
            if not activities.live(row, owner, game):
                raise activities.ActivityError(
                    "A participant can no longer continue this outing."
                )
            receipt = dict(
                response=response,
                state="executing",
                border_context=border_context(patrol, row, game),
            )
            patrol._ww_activity_execution = receipt
            token = EXECUTING.set(row)
            try:
                with _outing_outcome(patrol, row, owner, game):
                    result = _checked_outcome(resolve_crew(patrol, response, row))
                    from .mentor_outings import reward

                    result = _checked_outcome(reward(patrol, row, owner, game, result, response, rng=random))
                receipt.update(state="native_done", result=result)
            except OutingInterrupted:
                raise
            except BaseException:
                receipt["state"] = "failed"
                row["error"] = (
                    "The native outing was interrupted; reload the last save."
                )
                dirty()
                raise
            finally:
                EXECUTING.reset(token)

        with _report_transaction(patrol, row, owner, game):
            result = receipt["result"]
            row.update(
                response=response,
                outcome=[
                    part
                    if isinstance(part, (str, int, float, bool, type(None)))
                    else None
                    for part in result
                ],
                native_relationships=relationship_report(result[2])
                if len(result) > 2
                else {},
            )
            # Add the pupil’s recollection only after recording the patrol outcome.
            memory = row.pop("_lesson_memory", None)
            if memory and memory["viewer"] == game.clan.your_cat.ID:
                result = (result[0] + "<br>" + memory["text"], *result[1:])
            if receipt.get("border_context") is not None:
                row["border_context"] = deepcopy(receipt["border_context"])
            people = getattr(patrol, BOUND)["people"]
            row["journal_patrol_uid"] = getattr(patrol, "_ww_patrol_record", None)
            text = (
                f"{escape(str(owner.all_cats[row['leader']].name))} leads the "
                f"{escape(activities.outing_label(row))}. "
                + " ".join(
                    part for part in result[:3] if isinstance(part, str) and part
                )
            )
            if row["kind"] == "training" and row.get("lessons"):
                text = "<br>".join(part for part in result[:3] if isinstance(part, str) and part)
            if row.get("expedition"):
                issuer = escape(str(owner.all_cats[row["decided_by"]].name))
                crew = ", ".join(escape(str(cat.name)) for cat in people)
                text = (f"{issuer} sends {crew} to {escape(row['destination']['name'])}. "
                        + " ".join(part for part in result[:3] if isinstance(part, str) and part)
                        + " Open Patrols and choose Expeditions to review the report.")
            _publish(
                row,
                owner,
                game,
                text,
                effects=_changes(getattr(patrol, BOUND)["before"], people),
                source=patrol.patrol_event.patrol_id,
                conditions=getattr(patrol, BOUND)["conditions"],
            )
            game._ww_active_activity_patrols.pop(row["id"], None)
            if row.get("hunt_memory"):
                result = (result[0] + hunt_recollection(row, game.clan.your_cat), *result[1:])
            patrol._ww_activity_result = result
        from wilder_worlds_core.mission_heat import complete_planned_patrol

        complete_planned_patrol(patrol, row, owner, game)
        return result

    cls.setup_patrol, cls.proceed_patrol, cls.add_patrol_cats = setup, proceed, add
    cls._ww_weekly_activities_installed = True


@contextmanager
def category():
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    old = switch_get_value(Switch.patrol_category)
    switch_set_value(Switch.patrol_category, "clangen")
    try:
        yield
    finally:
        switch_set_value(Switch.patrol_category, old)


def _finish_patrol(patrol, response):
    receipt = getattr(patrol, "_ww_activity_execution", None)
    if receipt is not None and receipt["state"] == "native_done":
        response = receipt["response"]
    try:
        patrol.proceed_patrol(response)
    except OutingInterrupted:
        logging.exception("Weekly patrol outcome interrupted")


@weekly_patrols()
def finish_week():
    owner, game = environment()
    value = ensure(game, owner)
    if any(
        row["kind"] == "meeting" and row["status"] == "active" for row in value["plans"]
    ):
        raise activities.ActivityError(
            "Finish or end your private visit before advancing the week. Open Clan activities, then Private visits to continue."
        )
    if any(row["status"] == "active" for row in time_slots.personal(game)):
        if any(
            row["status"] == "active" and row["kind"] == "assessment"
            for row in time_slots.personal(game)
        ):
            raise activities.ActivityError(
                "Finish or end your active assessment or training check before advancing the week. Open Clan activities to continue."
            )
        raise activities.ActivityError(
            "Finish your current outing in Patrols before advancing the week."
        )
    from scripts.events_module.patrol.patrol import Patrol

    from .patrol_planning import fill_remaining

    if "beyond-the-borders.patrol-prepare" in getattr(getattr(game, "_wilder_worlds_runtime", None), "capabilities", {}):
        from expansions.beyond_the_borders.expedition_planning import dispatch

        dispatch(value, owner, game)
    value = fill_remaining(value, owner, game)
    with category():
        for identifier in [
            row["id"]
            for row in sorted(
                value["plans"], key=lambda row: time_slots.PERIODS.index(row["period"])
            )
        ]:
            row = activities.plan(game, identifier)
            if row["status"] in ("completed", "cancelled"):
                continue
            if row.get("arranged") and row["status"] == "planned":
                row.update(status="cancelled", reason="You didn’t go on this outing.")
                continue
            if row.get("optional") and not time_slots.reserved(row):
                row.update(
                    status="cancelled", reason="You did not reserve this optional plan."
                )
                continue
            if row["group"] != current_group(game.clan.your_cat, game.clan):
                row.update(
                    status="cancelled",
                    reason="The MC changed Clans. These duties continue through that Clan’s own reports.",
                )
                continue
            if not activities.live(row, owner, game):
                reason = (
                    activities.departure_conflict(row, owner, game)
                    or activities.activity_weather.departure_error(row, game)
                    or "A participant is no longer available for the planned activity."
                )
                if "assessment_transit" in row:
                    from . import activity_weather

                    weather = activity_weather.departure_error(row, game)
                    unfit = next(
                        (
                            owner.all_cats.get(identifier)
                            for identifier in row["participants"]
                            if not activities.fit(
                                owner.all_cats.get(identifier),
                                row["group"],
                                game,
                                allow_duty=True,
                            )
                        ),
                        None,
                    )
                    reason = (
                        "The herb group turns back: " + weather
                        if weather
                        else str(unfit.name)
                        + " can no longer continue the herb outing safely, so the group turns back."
                        if unfit is not None
                        else "The herb group turns back because its assigned supervision is no longer available."
                    )
                row.update(status="cancelled", reason=reason)
                continue
            if row["status"] == "active":
                patrol = getattr(game, "_ww_active_activity_patrols", {}).get(row["id"])
                if patrol is None:
                    row.update(
                        status="cancelled",
                        reason="The interrupted outing has no recorded outcome; no additional effects were applied.",
                    )
                else:
                    with category():
                        _finish_patrol(patrol, "decline")
                continue
            from .training_checks import FOCUS

            if row["kind"] == "hunting" and row["focus"] == FOCUS:
                if (
                    row.get("progress_review_order")
                    and game.clan.your_cat.ID not in row["participants"]
                ):
                    from .progress_orders import execute
                    from scripts.event_class import Single_Event

                    try:
                        execute(
                            owner,
                            game,
                            row["id"],
                            row["revision"],
                            rng=random,
                            event_factory=Single_Event,
                        )
                    except ValueError as error:
                        latest = activities.plan(game, row["id"])
                        latest.update(
                            status="cancelled",
                            reason="The requested progress review could not be held: "
                            + str(error),
                        )
                else:
                    row.update(
                        status="cancelled",
                        reason="The planned progress check was not taken this week. No assessment result or graduation approval was recorded.",
                    )
            elif row["kind"] == "meeting":
                if row["leader"] != game.clan.your_cat.ID:
                    row.update(
                        status="cancelled",
                        reason="This private plan belongs to the previous character.",
                    )
                else:
                    row.update(
                        status="cancelled",
                        reason="You advanced the week without leaving for this private visit.",
                    )
            elif row["kind"] == "training":
                player = game.clan.your_cat
                if (
                    player.ID in row["participants"]
                    and player.ID not in row["requests"]
                ):
                    request(row["id"], row["revision"], owner=owner, game=game)
                    row = activities.plan(game, row["id"])
                train(game, owner, row["id"], row["revision"])
            elif row["kind"] in ("camp", "rest"):
                if row["kind"] == "camp":
                    camp_work(game, owner, row["id"], row["revision"])
                    continue
                names = ", ".join(
                    escape(str(owner.all_cats[i].name)) for i in row["participants"]
                )
                with savepoint(
                    owner,
                    game,
                    random,
                    participants=[
                        game.clan.your_cat,
                        *(owner.all_cats[i] for i in row["participants"]),
                    ],
                    history_participants=(),
                    journal_readonly=("records", "snapshot", "backup"),
                ):
                    verb = " spends" if len(row["participants"]) == 1 else " spend"
                    text = (
                        names
                        + verb
                        + " the assigned time resting and recovering. Rest supports recovery at the next weekly health check; other work this week reduces its benefit."
                    )
                    _publish(row, owner, game, text)
            else:
                with category():
                    patrol = Patrol()
                    people, kind = bind(
                        patrol, row["id"], row["revision"], owner, game, automatic=True
                    )
                    try:
                        patrol.setup_patrol(list(people), kind)
                    except (RuntimeError, activities.ActivityError) as error:
                        row = activities.plan(game, row["id"])
                        row.update(
                            status="cancelled",
                            reason=str(error)
                            or "No suitable patrol encounter was available.",
                        )
                    else:
                        from wilder_worlds_core.coastal_patrols import automatic_choice

                        _finish_patrol(patrol, automatic_choice(patrol))
        identifiers = {row["id"] for row in activities.current(game)["plans"]}
        game._ww_completed_week_activity_events = [
            event
            for event in game.cur_events_list
            if getattr(event, "_ww_event_unknown_fields", {}).get("ww_weekly_activity")
            in identifiers
        ]
        activities.journal(game).dirty = True


def new_week():
    owner, game = environment()

    game._ww_completed_week_activity_events = []
    from wilder_worlds_core import hub_reports

    hub_reports.receive_returned(game, owner)
    # The same cats hear this batch of reports. Each crew still has to
    # decide whether it can share its own account.
    audiences = {}
    value = activities.read(game)
    if value:
        for row in value["plans"]:
            if row["status"] == "completed" and row["kind"] in (
                "hunting",
                "border",
                "med",
                "training",
            ):
                row["report_recipients"] = list(
                    dict.fromkeys(
                        row.get("report_recipients", [])
                        + returned_report_recipients(row, owner, game, audiences=audiences)
                    )
                )
                if row.get("expedition"):
                    from scripts.event_class import Single_Event
                    from wilder_worlds_core import patrol_evidence
                    from wilder_worlds_core.services import optional_callback

                    actor = game.clan.your_cat
                    away = optional_callback(game, "native.camp.away_on_journey")
                    record = activities.journal(game).records.get(row.get("journal_patrol_uid"), {})
                    public = record.get("patrol", {}).get("public_report")
                    if (actor.in_camp and not actor.dead and actor.moons >= 2 and not (away and away(actor))
                            and current_group(actor, game.clan) == row["group"]):
                        ids = list(dict.fromkeys([row["decided_by"], *row["participants"]]))
                        line = f"Your deputy sent a patrol to {escape(row['destination']['name'])}. "
                        if public and patrol_evidence.can_share(public):
                            line += escape(public.get("public_outcome") or public["outcome"]) + " "
                        else:
                            runtime = game._wilder_worlds_runtime
                            runtime.get("beyond-the-borders.patrol-flush")()
                            snapshot = runtime.get("beyond-the-borders.team-read")()
                            for entry in snapshot["patrols"]["records"].values():
                                if entry.get("expedition_source") == row["expedition"] and entry["status"] == "completed":
                                    line += escape(entry["outcome"]["narrative"]) + " "
                                    break
                        line += "Open Patrols and choose Expeditions to review the report."
                        game.cur_events_list.append(Single_Event(line, ["misc"], ids))
        if value["tick"] == activities.tick(game) - 1:
            from scripts.event_class import Single_Event
            from wilder_worlds_core.services import optional_callback
            from .day_plans import recap
            from .secret_company import follow_up

            actor = game.clan.your_cat
            away = optional_callback(game, "native.camp.away_on_journey")
            if actor and actor.in_camp and not actor.dead and actor.moons >= 2 and not (away and away(actor)):
                follow_up(owner, game, value)
                from wilder_worlds_core.warrior_code import keeps
                for text, categories, ids in recap(value, actor, current_group(actor, game.clan),
                                                   twice=keeps(game.clan, "border")):
                    event = Single_Event(text, categories, ids)
                    event._ww_alert_viewer = actor.ID
                    game.cur_events_list.append(event)
    ensure(game, owner)
    from .secret_company import offer

    offer(owner, game)
    if activities.meeting_provider(game, "options"):
        from .friend_circles import remind

        remind(owner, game)


def returned_report_recipients(row, owner, game, *, audiences=None):

    from wilder_worlds_core import hub_reports, patrol_evidence

    if row["kind"] != "training":
        record = activities.journal(game).records.get(row.get("journal_patrol_uid"), {})
        public = record.get("patrol", {}).get("public_report")

        if (
            not isinstance(public, dict)
            or not patrol_evidence.can_share(public)
            or public.get("group") != row["group"]
        ):
            return []
        patrol_evidence.review(public)
    group = row["group"]
    if audiences is None:
        return hub_reports.recipients(group, owner, game)
    if group not in audiences:
        audiences[group] = hub_reports.recipients(group, owner, game)
    return audiences[group]


def witnessed_departures(game):
    value = activities.read(game)
    if not value:
        return
    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    now = activities.tick(game)
    for row in value["plans"] + value.get("previous", []):
        if (row["group"] != group or row["kind"] not in ("hunting", "border", "med")
                or row["status"] != "completed" or not 0 <= now - row["tick"] <= 1):
            continue
        if actor.ID in row["participants"] or dispatch_note(row, game, value):
            yield {key: row[key] for key in ("kind", "period", "leader", "participants", "mentors")}


def hub_report_rows():
    owner, game = environment()
    value = activities.read(game)
    if value is None:
        return []
    viewer = str(game.clan.your_cat.ID)
    group = current_group(game.clan.your_cat, game.clan)
    reports = []
    territory = [
        row
        for row in value.get("personal_outings", [])
        + value.get("previous_personal", [])
        if row["kind"] == "territory"
    ]
    for row in [*value["plans"], *value.get("previous", []), *territory]:
        if (
            row["status"] != "completed"
            or row["kind"] not in ("hunting", "border", "med", "training", "territory")
            or row["group"] != group
        ):
            continue
        if viewer not in row["participants"]:
            if note := dispatch_note(row, game, value):
                reports.append(dict(
                    uid="departure|" + row["id"], activity=row["id"], tick=row["tick"],
                    title="Patrol sent out", text=note, cats=list(row["participants"]),
                    native_id=None, destination=None, sequence=0,
                ))
            continue
        text = row.get("summary", "")
        reports.append(
            dict(
                uid="weekly|" + row["id"],
                activity=row["id"],
                tick=row["tick"],
                title=row["focus"].capitalize() + " report",
                text=text,
                cats=list(row["participants"]),
                native_id=row.get("native_patrol"),
                destination=deepcopy(row.get("destination")),
                sequence=0,
            )
        )
    return reports


def meeting_guard(row):
    owner, game = environment()
    from .camp_watch import guard

    return guard(game, owner, row)


def dismiss_meeting_watch(row, actor, guard):
    owner, game = environment()
    from .camp_watch import dismiss

    return dismiss(game, owner, row, actor, guard)


def initialize(game=None):
    owner, native = environment()
    game = game or native
    if (
        getattr(game, "clan", None) is not None
        and getattr(game.clan, "_ww_journal", None) is not None
    ):
        from wilder_worlds_core.services import register_optional_callbacks
        from .den_work import read as den_work
        from .secret_outings import outing as secret_outing
        from . import secret_company
        from .report_orders import register as register_report_orders

        register_report_orders(game, owner)
        from .activity_conversation import register as register_activity_conversations

        register_activity_conversations(game, owner)
        register_optional_callbacks(
            game,
            {
                activities.OWN_ABSENCE: native_away,
                "weekly.activity.away-at-ceremony": activities.away_at_ceremony,
                "weekly.activity.on-patrol": out_on_patrol,
                "native.territory.work": den_work,
                "weekly.meeting.guard": meeting_guard,
                "weekly.meeting.dismiss-watch": dismiss_meeting_watch,
                "weekly.activity.free-time": free_time,
                "weekly.activity.departure-period": departure_period,
                "weekly.activity.field-spent": field_spent,
                "weekly.territory.error": territory_error,
                "weekly.territory.record": record_territory,
                "weekly.territory.secret": secret_outing,
                "weekly.territory.friends": secret_company.friends,
                "weekly.territory.invitation": secret_company.pending,
                "weekly.territory.reply": secret_company.reply,
                "native.patrol.training-context": training_context,
                "native.patrol.hunting-context": hunting_context,
                "native.patrol.outing-context": outing_context,
                "native.hub.patrol-reports": hub_report_rows,
                "native.witnessed.departures": witnessed_departures,
            },
        )
        ensure(game, owner)


def training_context(
    patrol, *, owner=None, game=None, kind="training", require_live=True
):

    if game is None:
        owner, game = environment()
    if "the-warriors-path" not in getattr(
        getattr(game, "_wilder_worlds_runtime", None), "selected", ()
    ):
        return False
    try:
        row = _bound(patrol, owner, game)
        if (
            row is None
            or row["kind"] != kind
            or row["status"] not in ("planned", "active")
            or require_live
            and not activities.live(row, owner, game)
            or {cat.ID for cat in patrol.patrol_cats} != set(row["participants"])
            or patrol.patrol_leader is not owner.all_cats.get(row["leader"])
        ):
            return False
        if (
            not getattr(patrol, BOUND).get("automatic")
            and game.clan.your_cat.ID not in row["participants"]
        ):
            return False
        if game.clan.your_cat.ID in row["participants"]:
            answer = row["requests"].get(game.clan.your_cat.ID, {})
            if (
                answer.get("status") != "approved"
                or answer.get("revision") != row["revision"]
                or row["leader"] not in answer.get("authorities", ())
            ):
                return False
        for cat in patrol.patrol_cats:
            if not activities.apprentice(cat):
                continue
            if cat.ID in row.get("mentor_cover", {}):
                from .mentor_cover import live_for

                source = row["mentor_cover"][cat.ID]
                answer = row["requests"].get(cat.ID, {})
                if (
                    require_live
                    and not live_for(row, cat, owner, game)
                    or row["mentors"].get(cat.ID) != source["supervisor"]
                    or source["supervisor"] not in row["participants"]
                    or answer.get("status") != "approved"
                    or answer.get("revision") != row["revision"]
                    or answer.get("mentor") != source["mentor"]
                    or not {source["supervisor"], source["issuer"]}
                    <= set(answer.get("authorities", ()))
                ):
                    return False
                continue
            mentor = owner.all_cats.get(cat.mentor)
            if (
                row["mentors"].get(cat.ID) != cat.mentor
                or (require_live or mentor not in patrol.patrol_cats)
                and not activities.fit(mentor, row["group"], game)
                or str(mentor.status.rank) not in activities.WARRIORS
            ):
                return False
            original = (
                cat.mentor == row["leader"] == row["decided_by"]
                and cat.mentor in row["participants"]
            )
            if cat is game.clan.your_cat or not original:
                answer = row["requests"].get(cat.ID, {})
                if (
                    answer.get("status") != "approved"
                    or answer.get("mentor") != cat.mentor
                    or answer.get("revision") != row["revision"]
                    or not {cat.mentor, row["leader"]}
                    <= set(answer.get("authorities", ()))
                ):
                    return False
        return True
    except (activities.ActivityError, KeyError, TypeError):
        return False


def hunting_context(patrol, *, owner=None, game=None):
    return training_context(patrol, owner=owner, game=game, kind="hunting")


def outing_context(patrol, kind, *, owner=None, game=None):

    if getattr(patrol, BOUND, None) is None:
        return None
    if kind not in ("hunting", "border"):
        return False
    return training_context(
        patrol, owner=owner, game=game, kind=kind, require_live=False
    )


def out_on_patrol(cat):
    _, game = environment()
    value = activities.current(game)
    return bool(value and any(
        row["status"] == "active" and row["kind"] in ("hunting", "border", "med")
        and cat.ID in row["participants"]
        for row in value["plans"] + value.get("personal_outings", [])
    ))


def native_away(cat):
    owner, game = environment()
    if "the-warriors-path" not in getattr(
        getattr(game, "_wilder_worlds_runtime", None), "selected", ()
    ):
        return False
    if (
        getattr(game, "clan", None) is None
        or getattr(game.clan, "_ww_journal", None) is None
    ):
        return False
    departed, row = activities.presence_assignment(cat, game)
    if departed:
        return True
    if row is not None and row["status"] == "planned" and "mentor_lesson" in row:
        return False
    return bool(
        row
        and row["status"] in ("planned", "active")
        and row["kind"] in ("training", "hunting", "border", "med")
        and activities.live(row, owner, game)
    )


def save_guard():
    owner, game = environment()
    value = activities.current(game)
    for pending in time_slots.personal(game):
        if pending["status"] != "active":
            continue
        if "assessment_contact" in pending:
            from .assessment_acquaintance import valid_booking, source
            from .assessment_choices import session

            binding = pending["assessment_contact"]
            learner = owner.all_cats.get(binding.get("source", {}).get("learner"))
            saved = session(learner) if learner is not None else None
            if (
                valid_booking(pending)
                and saved is not None
                and saved["status"] == "active"
                and saved["booking"] == binding["parent"]
                and source(saved) == binding["source"]
            ):
                continue
            raise activities.ActivityError(
                "The training encounter and its saved time reservation disagree. The original records were preserved."
            )
        if pending["kind"] == "assessment":
            from .assessment_choices import session
            from .training_cohort import pending as unfinished_group, reviews

            actor = owner.all_cats.get(pending.get("assessment_actor"))
            saved = session(actor) if actor is not None else None
            group_check = unfinished_group(saved)
            if group_check:
                reviews(saved)
            if (
                saved is not None
                and (saved["status"] == "active" or group_check)
                and saved["booking"] == pending["id"]
                and all(
                    saved["plan"].get(key) == pending.get(key)
                    for key in ("participants", "period", "group", "tick")
                )
            ):
                continue
            raise activities.ActivityError(
                "The active assessment and its saved time reservation disagree. The original records were preserved."
            )
        raise activities.ActivityError(
            pending.get("error")
            or "Finish the current outing in Patrols before saving."
        )
    for row in value["plans"] if value else ():
        if "assessment_transit" in row and row["status"] in ("planned", "active"):
            from .assessment_passing_party import read_state
            from .assessment_choices import session

            marker = row["assessment_transit"]
            learner = owner.all_cats.get(marker["learner"])
            saved = session(learner) if learner is not None else None
            state = read_state(saved) if saved is not None else None
            if (
                saved is None
                or saved["booking"] != marker["parent"]
                or state is None
                or state["crossing"] != marker
            ):
                raise activities.ActivityError(
                    "The travelling herb group and its witnessed route crossing disagree. Their original records were preserved."
                )
        if "mentor_lesson" in row and row["mentor_lesson"]["formation"] is None:
            raise activities.ActivityError(
                "Finish arranging the mentor outing before saving."
            )
        if row["status"] == "active":
            if (
                row["kind"] == "meeting"
                and activities.meeting_provider(game, "session") is not None
            ):
                saved = activities.meeting_provider(game, "session")(row)
                if saved is not None and saved["phase"] in ("approach", "conversation"):
                    continue
            raise activities.ActivityError(
                row.get("error")
                or "Finish the current planned patrol before saving. Open Patrols to return to its encounter."
            )


def _start_outing(screen, row):
    # A mentor field lesson has a separate formation step.
    if "mentor_lesson" in row or screen.patrol_stage != "choose_cats":
        return
    button = screen.elements.get("patrol_start")
    if button is None or not button.is_enabled:
        return
    import pygame
    import pygame_gui

    screen.handle_event(pygame.event.Event(
        pygame_gui.UI_BUTTON_START_PRESS, ui_element=button
    ))


def install_screen(cls, owner, game):
    if cls.__dict__.get("_ww_planned_patrol_ui", False):
        return
    original_open, original_update = cls.open_choose_cats_screen, cls.update_button
    original_handle, original_exit = cls.handle_event, cls.exit_screen

    if hasattr(cls, "run_patrol_proceed"):
        original_proceed = cls.run_patrol_proceed

        @wraps(original_proceed)
        def proceed_screen(screen, user_input):
            try:
                return original_proceed(screen, user_input)
            except OutingInterrupted as error:
                logging.exception("Patrol outcome interrupted")
                screen.display_text = str(error)
                screen.results_text = ""
                screen.rel_results = None
                screen.outcome_art = None

        cls.run_patrol_proceed = proceed_screen

    @wraps(original_open)
    def open_screen(screen):
        initialize(game)
        result = original_open(screen)
        pending = getattr(game, "_ww_activity_to_open", None)
        if pending is not None:
            game._ww_activity_to_open = None
            world, player, identifier, revision = pending
            if world is not game.clan or player is not game.clan.your_cat:
                raise activities.ActivityError(
                    "The planned outing belongs to a different viewpoint."
                )
            try:
                people, kind = bind(
                    screen.patrol_obj, identifier, revision, owner, game
                )
            except activities.ActivityError as error:
                from .period_ui import notice

                notice(screen, str(error))
                screen.elements["patrol_start"].disable()
            else:
                try:
                    prepare_destination(
                        screen.patrol_obj,
                        activities.plan(game, identifier, revision),
                        people,
                        game,
                    )
                except (activities.ActivityError, RuntimeError) as error:
                    from .period_ui import notice

                    notice(screen, str(error))
                    screen.elements["patrol_start"].disable()
                    return result
                screen.current_patrol = list(people)
                screen.patrol_type = kind
                screen.update_cat_images_buttons()
                screen.update_button()
                row = activities.plan(game, identifier, revision)
                if "mentor_lesson" in row:
                    from wilder_worlds_core.mentor_field_route import assign_screen

                    assign_screen(screen, game, row)
                activities.journal(game).dirty = True
                _start_outing(screen, row)
        return result

    @wraps(original_update)
    def update(screen):
        result = original_update(screen)
        from .period_ui import update as time_update, notice

        time_update(screen, owner, game)
        if (
            screen.patrol_stage != "choose_cats"
            or getattr(screen.patrol_obj, BOUND, None) is None
        ):
            return result
        for name in (
            "add_remove_cat",
            "add_one",
            "add_three",
            "add_six",
            "random",
            "remove_all",
            "cat_icon",
            "df_icon",
            "date_icon",
            "your_cat",
            "paw",
            "mouse",
            "claws",
            "herb",
        ):
            if name in screen.elements:
                screen.elements[name].disable()
        try:
            row = _bound(screen.patrol_obj, owner, game)
        except activities.ActivityError as error:
            screen.elements["patrol_start"].disable()
            notice(screen, str(error))
            return result
        destination = row.get("destination", {}).get("name")
        notice(
            screen,
            "Assigned outing: "
            + row["focus"]
            + (" at " + destination if destination else "")
            + ". The assigned group and route are already arranged.",
        )
        return result

    @wraps(original_handle)
    def handle(screen, event):
        import pygame_gui
        from .period_ui import TimeChoice

        window = getattr(screen, "_ww_time_window", None)
        if window is not None and window.window.alive():
            return window.handle(event)
        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and screen.patrol_stage == "choose_cats"
            and getattr(event, "ui_element", None) is screen.elements.get("ww_time")
            and screen.elements["ww_time"].is_enabled
        ):
            screen._ww_time_window = TimeChoice(screen, game, owner)
            return
        return original_handle(screen, event)

    @wraps(original_exit)
    def exit_screen(screen):
        window = getattr(screen, "_ww_time_window", None)
        if window is not None and window.window.alive():
            window.close()
        screen._ww_time_window = None
        return original_exit(screen)

    cls.open_choose_cats_screen, cls.update_button = open_screen, update
    cls.handle_event, cls.exit_screen = handle, exit_screen
    cls._ww_planned_patrol_ui = True

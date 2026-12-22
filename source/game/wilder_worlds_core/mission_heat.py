from copy import deepcopy
from hashlib import sha256
import json
import random

from integration.quarter_moon.clock import Calendar
from .clan_relations import groups
from .hearing_jurisdiction import current_group, member
from .services import rank
from . import clan_wars, ground_conditions


KEY = "ww_heat_missions"
ACTIVE = "_ww_active_heat_mission"
PENDING = "_ww_completed_heat_mission"
COMPLETED = "_ww_heat_mission_completed_plan"
PATROL_KIND = "_ww_heat_mission_patrol_kind"
SOURCES = {
    "war_border": "dst_injury_dehyrated_war_anyapprentice2",
    "raid": "dst_injury_war_clawwound_anymultitraitmultistatus1",
}


def tick(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick


def read(game):
    journal = getattr(game.clan, "_ww_journal", None)
    if (
        journal is None
        or getattr(journal, "error", "")
        or not isinstance(journal.extra, dict)
    ):
        return None
    value = journal.extra.get(KEY, dict(schema=1, episodes=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("episodes"), list)
    ):
        return None
    seen = set()
    registered = groups(game.clan)
    for row in value["episodes"]:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("id"), str)
            or row["id"] in seen
            or row.get("world") != str(game.clan.name)
            or row.get("group") not in registered
            or row.get("target") not in registered
            or row["group"] == row["target"]
            or row.get("kind") not in SOURCES
            or type(row.get("tick")) is not int
            or not 0 <= row["tick"] <= tick(game)
            or type(row.get("resolved")) is not bool
            or not isinstance(row.get("source"), str)
            or not isinstance(row.get("participants"), list)
            or len(row["participants"]) != len(set(row["participants"]))
            or any(not isinstance(i, str) for i in row["participants"])
            or not isinstance(row.get("mentors"), dict)
            or any(
                not isinstance(a, str)
                or not isinstance(m, str)
                or a not in row["participants"]
                or m not in row["participants"]
                for a, m in row["mentors"].items()
            )
            or row.get("period") not in ("dawn", "other")
            or ground_conditions.recorded_heat(
                row.get("heat_conditions"),
                game,
                row["target"] if row["kind"] == "raid" else row["group"],
                row["tick"],
            )
            is None
        ):
            return None
        seen.add(row["id"])
    return value


def _record(
    game, kind, group, target, participants, mentors, source, *, period="other"
):
    heat = ground_conditions.group_heat(game, target if kind == "raid" else group)
    value = read(game)
    if value is None or heat is None:
        return None
    data = dict(
        world=str(game.clan.name),
        kind=kind,
        group=group,
        target=target,
        tick=tick(game),
        participants=list(dict.fromkeys(participants)),
        mentors=dict(mentors),
        source=source,
        period="dawn" if period == "dawn" else "other",
        heat_conditions=heat,
        resolved=False,
    )
    data["id"] = (
        "heat_mission|"
        + sha256(
            json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
    )
    prior = next((r for r in value["episodes"] if r["id"] == data["id"]), None)
    if prior is not None:
        return prior["id"]
    proposed = deepcopy(value)
    proposed["episodes"].append(data)
    game.clan._ww_journal.extra[KEY] = proposed
    game.clan._ww_journal.dirty = True
    return data["id"]


def prepare_patrol(patrol, response, owner, game):
    if response != "proceed" or getattr(patrol, PATROL_KIND, None) != "border":
        return None
    people = list(getattr(patrol, "patrol_cats", ()))
    if not people or any(owner.all_cats.get(str(c.ID)) is not c for c in people):
        return None
    group = current_group(people[0], game.clan)
    if group is None or any(
        current_group(c, game.clan) != group or c.dead for c in people
    ):
        return None
    target = clan_wars.target_group(game.clan, getattr(patrol, "other_clan", None))
    if target is None or not clan_wars.at_war_with(game.clan, group, target):
        return None
    route = getattr(patrol, "_ww_territory_route", None)
    if route is not None and (
        route.get("category") != "clangen"
        or route.get("site", {}).get("category") != "border"
        or route["site"].get("kind") != "clan"
        or route["site"].get("neighbor") != target
    ):
        return None
    ids = [str(c.ID) for c in people]
    source = str(getattr(getattr(patrol, "patrol_event", None), "patrol_id", ""))
    if not source:
        return None
    mentors = {
        c.ID: str(c.mentor)
        for c in people
        if "apprentice" in rank(c) and str(getattr(c, "mentor", None)) in ids
    }
    return dict(
        group=group, target=target, participants=ids, mentors=mentors, source=source
    )


def finish_patrol(patrol, response, result, prepared, owner, game):
    if (
        prepared is None
        or response != "proceed"
        or not isinstance(result, tuple)
        or not any(isinstance(x, str) and x for x in result[:2])
    ):
        return None
    if not all(
        owner.all_cats.get(i) is not None
        and current_group(owner.all_cats[i], game.clan) == prepared["group"]
        for i in prepared["participants"]
    ):
        return None
    period = "other"
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    weekly = "the-warriors-path.weekly-activities" in getattr(
        runtime, "capabilities", ()
    )
    if weekly and getattr(patrol, "_ww_week_activity", None) is not None:
        setattr(patrol, PENDING, deepcopy(prepared))
        completed = getattr(patrol, COMPLETED, None)
        if completed is not None:
            return complete_planned_patrol(patrol, completed, owner, game)
        return None
    identifier = _record(game, "war_border", **prepared, period=period)
    if identifier is not None:
        resolve(identifier, owner, game)
    return identifier


def complete_planned_patrol(patrol, plan, owner, game):
    if plan.get("status") != "completed" or plan.get("response") != "proceed":
        return None

    setattr(
        patrol,
        COMPLETED,
        deepcopy(
            {
                k: plan.get(k)
                for k in ("status", "response", "kind", "participants", "period")
            }
        ),
    )
    prepared = getattr(patrol, PENDING, None)
    if prepared is None:
        return None
    delattr(patrol, PENDING)
    if plan.get("kind") != "border" or set(plan.get("participants", ())) != set(
        prepared["participants"]
    ):
        return None
    identifier = _record(game, "war_border", **prepared, period=plan.get("period"))
    if identifier is not None:
        resolve(identifier, owner, game)
    return identifier


def complete_raid(request, result, owner, game):
    if (
        not isinstance(result, dict)
        or any(result.get(k) != v for k, v in request.items())
        or len(request.get("patrol_ids", ())) < 3
        or request.get("clan_group") == request.get("opponent_group")
        or not any(
            (cat := owner.all_cats.get(i)) is not None and not cat.dead
            for i in request["patrol_ids"]
        )
    ):
        return None
    identifier = _record(
        game,
        "raid",
        request["clan_group"],
        request["opponent_group"],
        request["patrol_ids"],
        {},
        "evil_clan_raid",
    )
    if identifier is not None:
        resolve(identifier, owner, game)
    return identifier


def context(kind, actor, companion, owner, game):
    value = read(game)
    identifier = getattr(game, ACTIVE, None)
    row = (
        next((r for r in value["episodes"] if r["id"] == identifier), None)
        if value is not None
        else None
    )
    if (
        row is None
        or row["kind"] != kind
        or not row["resolved"]
        or row["tick"] != tick(game)
        or actor.ID not in row["participants"]
        or companion.ID not in row["participants"]
        or current_group(actor, game.clan) != row["group"]
        or current_group(companion, game.clan) != row["group"]
    ):
        return None
    if kind == "war_border" and (
        rank(actor) != "apprentice"
        or str(getattr(actor, "mentor", None)) != companion.ID
        or row["mentors"].get(actor.ID) != companion.ID
    ):
        return None
    return deepcopy(row)


def resolve(identifier, owner, game, *, rng=random, run=None):
    value = read(game)
    row = (
        next((r for r in value["episodes"] if r["id"] == identifier), None)
        if value is not None
        else None
    )
    if row is None or row["resolved"] or row["tick"] != tick(game):
        return False

    row["resolved"] = True
    game.clan._ww_journal.dirty = True
    from . import outdoor_incidents as outdoors

    previous = getattr(game, ACTIVE, None)
    setattr(game, ACTIVE, identifier)
    try:
        pairs = []
        for first in row["participants"]:
            actor = owner.all_cats.get(first)
            if actor is None:
                continue
            for second in row["participants"]:
                other = owner.all_cats.get(second)
                if other is None or actor is other:
                    continue
                scene = next(
                    s for s in outdoors.REVIEWED if s.get("mission_kind") == row["kind"]
                )
                if outdoors._pair(scene, actor, other, owner, game) is not None:
                    pairs.append((actor, other))
        if not pairs or rng.randrange(24 if row["period"] == "dawn" else 12):
            return False
        actor, other = rng.choice(pairs)
        if run is not None:
            return bool(run(row, actor, other))
        from scripts.events_module.short import short_event_generation as generation
        from .resident_injuries import Residence

        options = generation.generate_event_objects("injury", "desert", 4)
        matches = [e for e in options if e.event_id == SOURCES[row["kind"]]]
        if len(matches) != 1:
            return False
        event = deepcopy(matches[0], {id(cat): cat for cat in owner.all_cats.values()})
        target = groups(game.clan)[row["target"]]
        residence = (
            Residence(game, owner, row["group"], groups(game.clan))
            if row["group"] != "1"
            else None
        )
        if residence is not None:
            territory = groups(game.clan)[row["group"]]
            residence.biome = str(
                getattr(territory, "override_biome", None) or territory.biome
            ).casefold()
            residence.camp = str(territory.camp_bg)
        selected, helper = generation.filter_events(
            [event], actor, other, target, sub_types=[], injury_residence=residence
        )
        if selected is None:
            return False
        selected.main_cat = actor
        selected.random_cat = helper
        selected.victim_cat = None
        selected.types = ["health"]
        start = len(game.cur_events_list)
        selected.execute_event(target, injury_residence=residence)
        published = [
            n
            for n in game.cur_events_list[start:]
            if getattr(n, "_ww_event_unknown_fields", {})
            .get("ww_outdoor_incident", {})
            .get("outing", {})
            .get("id")
            == identifier
        ]
        if not published:
            return False
        from .life_events import brook_record_life

        brook_record_life(
            [actor, other],
            game.clan.age,
            groups(game.clan)[row["group"]].name,
            "Mission heat illness",
            published[-1].text,
            dict(mission=deepcopy(row), source=selected.event_id),
            key=identifier + "|heat",
            recipients=[actor.ID, other.ID],
            observers=[actor.ID, other.ID],
        )
        viewer = getattr(game.clan, "your_cat", None)
        if (
            viewer is not None
            and current_group(viewer, game.clan) != row["group"]
            and viewer.ID not in row["participants"]
        ):
            game.cur_events_list[:] = [
                n
                for n in game.cur_events_list
                if all(n is not hidden for hidden in published)
            ]
        return True
    except BaseException:
        game._ww_weekly_turn_failed = True
        raise
    finally:
        if previous is None:
            delattr(game, ACTIVE)
        else:
            setattr(game, ACTIVE, previous)

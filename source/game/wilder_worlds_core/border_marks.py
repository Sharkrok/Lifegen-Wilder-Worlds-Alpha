from copy import deepcopy
from functools import wraps
import re

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group
from .services import optional_callback


VISIT = "ww_border_mark"
DISCOVERY = "ww_border_trace"
DEPARTURE = "_ww_border_mark_departure"
PERIODS = ("dawn", "daytime", "dusk", "night")
SOURCES = {
    "gen_bord_balancing_markings": {
        "Upon closer inspection, it's just re-marking from a Clanmate.": "marks",
    },
    "gen_bord_balancing_scent": {
        "p_l detects the scent of a fellow Clanmate, possibly on a solo patrol of their own.": "scent",
    },
    "gen_bord_balancing_tracks": {
        "p_l identifies the tracks as belonging to a fellow Clanmate.": "tracks",
    },
}
UNBACKED_INTRUDER = (
    "gen_bord_balancing_markings",
    "Upon investigation, p_l finds that the disturbed markings were caused by a loner, though the intruder is long gone by now.",
)
DANGER = re.compile(
    r"\b(?:attack\w*|ambush\w*|flee\w*|retreat\w*|predator\w*|forced to|too dangerous)\b",
    re.I,
)


def clock(world):
    return Calendar.load(world.age, getattr(world, "_ww_weekly_clock", None)).tick


def party(patrol):
    return tuple(getattr(patrol, "patrol_cats", ()) or ())


def place(patrol, game):

    people = party(patrol)
    leader = getattr(patrol, "patrol_leader", None)
    if not people or leader not in people:
        return None
    group = current_group(leader, game.clan)
    if group is None or any(current_group(cat, game.clan) != group for cat in people):
        return None
    route = getattr(patrol, "_ww_territory_route", None)
    if route is not None:
        if (
            not isinstance(route, dict)
            or route.get("category") != "clangen"
            or route.get("expedition")
            or route.get("residence", {}).get("group") != group
        ):
            return None
        site = route.get("site", {})
        if (
            site.get("category") != "border"
            or not isinstance(site.get("id"), str)
            or not site["id"]
        ):
            return None
        return dict(
            group=group,
            site=site["id"],
            name=str(site.get("name") or site["id"]),
            neighbor=site.get("neighbor"),
        )
    from .clan_wars import target_group

    neighbor = target_group(game.clan, getattr(patrol, "other_clan", None))
    if neighbor is None or neighbor == group:
        return None
    return dict(
        group=group,
        site="native-border|" + neighbor,
        name="the border",
        neighbor=neighbor,
    )


def valid_visit(row):

    if not isinstance(row, dict) or not isinstance(row.get("patrol"), dict):
        return None
    value = row["patrol"].get(VISIT)
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or type(value.get("tick")) is not int
        or value["tick"] < 0
        or value.get("period") not in (*PERIODS, None)
        or type(row.get("interaction_sequence")) is not int
        or row["interaction_sequence"] < 1
        or not isinstance(row.get("uid"), str)
        or not row["uid"]
        or row["patrol"].get("path") not in ("proceed", "antag")
        or value.get("patrol_id") != row["patrol"].get("id")
        or not isinstance(row.get("actors"), dict)
        or any(
            not isinstance(value.get(key), str) or not value[key]
            for key in ("marker", "group", "site", "name")
        )
        or not isinstance(value.get("participants"), list)
        or not value["participants"]
        or any(
            not isinstance(key, str) or key not in row.get("actors", {})
            for key in value["participants"]
        )
        or len(value["participants"]) != len(set(value["participants"]))
        or value["marker"] not in value["participants"]
        or type(row.get("moon")) is not int
        or type(row.get("week")) is not int
        or not 0 <= row["week"] < 4
        or value["tick"] != row["moon"] * 4 + row["week"]
    ):
        return None
    return value


def capture(patrol, game, owner, kind):
    if kind != "border" or (location := place(patrol, game)) is None:
        return None
    people = party(patrol)
    if any(
        owner.all_cats.get(cat.ID) is not cat
        or cat.dead
        or getattr(cat, "faded", False)
        for cat in people
    ):
        return None
    state = getattr(game.clan, "_ww_journal", None)
    if state is None:
        from integration.core_features import journal

        journal.capture(game)
        state = getattr(game.clan, "_ww_journal", None)
    if state is None or getattr(state, "error", ""):
        return None
    period = optional_callback(game, "weekly.activity.departure-period")
    period = (
        period(patrol)
        if period is not None
        else getattr(patrol, "_ww_activity_period", None)
    )
    if period not in (*PERIODS, None):
        return None
    tick = clock(game.clan)
    prior = []
    for row in state.records.values():
        value = valid_visit(row)
        if value is not None and value["tick"] == tick:
            prior.append(
                dict(
                    uid=row["uid"],
                    sequence=row["interaction_sequence"],
                    visit=deepcopy(value),
                )
            )
    return dict(
        world=game.clan,
        people=people,
        tick=tick,
        period=period,
        **location,
        before_sequence=int(state.extra.get("interaction_sequence", 0)) + 1,
        patrol_id=str(patrol.patrol_event.patrol_id),
        prior=prior,
    )


def current(patrol, game):
    value = getattr(patrol, DEPARTURE, None)
    if (
        value is None
        or value["world"] is not game.clan
        or value["tick"] != clock(game.clan)
        or value["people"] != party(patrol)
        or value["patrol_id"] != patrol.patrol_event.patrol_id
        or {key: value[key] for key in ("group", "site", "name", "neighbor")}
        != place(patrol, game)
    ):
        return None
    return value


def marker_group(cat, visit, game):
    if not cat.dead:
        return current_group(cat, game.clan)
    from .death_episodes import saved

    previous = getattr(cat.status, "get_last_living_group", None)
    episode = saved(cat)
    if (
        not callable(previous)
        or episode is None
        or type(episode.get("tick")) is not int
        or not visit["tick"] <= episode["tick"] <= clock(game.clan)
    ):
        return None
    return str(previous())


def trace(patrol, game, owner, *, marker=None, participants=False, exclude=()):
    context = current(patrol, game)
    if context is None:
        return None
    state = getattr(game.clan, "_ww_journal", None)
    if state is None or getattr(state, "error", ""):
        return None
    excluded = (
        set(exclude) if participants else {str(cat.ID) for cat in context["people"]}
    )
    for source in sorted(
        context["prior"], key=lambda row: (row["sequence"], row["uid"]), reverse=True
    ):
        visit = source["visit"]
        if source["sequence"] >= context["before_sequence"] or any(
            visit.get(key) != context[key] for key in ("group", "site", "neighbor")
        ):
            continue
        if (
            visit["period"] is not None
            and context["period"] is not None
            and PERIODS.index(visit["period"]) > PERIODS.index(context["period"])
        ):
            continue
        row = state.records.get(source["uid"])
        if (
            valid_visit(row) != visit
            or row["interaction_sequence"] != source["sequence"]
        ):
            continue
        candidates = visit["participants"] if participants else [visit["marker"]]
        for identifier in candidates:
            cat = owner.all_cats.get(identifier)
            if (
                identifier in excluded
                or cat is None
                or getattr(cat, "faded", False)
                or marker is not None
                and cat is not marker
                or marker_group(cat, visit, game) != context["group"]
            ):
                continue
            return dict(source=source["uid"], marker=cat, visit=deepcopy(visit))
    return None


def source_kind(patrol, outcome):
    from .tracking_trace_sources import source

    return (
        "tracks"
        if source(patrol, outcome) is not None
        else SOURCES.get(patrol.patrol_event.patrol_id, {}).get(outcome.text)
    )


def trace_observer(patrol, outcome, game):
    from .tracking_trace_sources import source

    spec = source(patrol, outcome)
    if spec is not None:
        if spec[0] == "r_c":
            cat = getattr(patrol, "random_cat", None)
        else:
            pupils = getattr(patrol, "patrol_apprentices", ())
            cat = pupils[0] if pupils else None
        return cat if cat in party(patrol) else None
    return (
        game.clan.your_cat
        if game.clan.your_cat in party(patrol)
        else patrol.patrol_leader
    )


def source_trace(patrol, outcome, game, owner):
    from .tracking_trace_sources import source

    spec = source(patrol, outcome)
    if spec is None:
        return trace(patrol, game, owner)
    observer = trace_observer(patrol, outcome, game)
    if observer is None:
        return None
    return trace(
        patrol,
        game,
        owner,
        marker=observer if spec[1] else None,
        participants=True,
        exclude=() if spec[1] else (observer.ID,),
    )


def permits(patrol, outcome, game, owner):
    if (patrol.patrol_event.patrol_id, outcome.text) == UNBACKED_INTRUDER:
        return False
    return (
        source_kind(patrol, outcome) is None
        or source_trace(patrol, outcome, game, owner) is not None
    )


def familiar(observer, marker, game):
    if observer is marker or str(marker.ID) in {
        str(key) for key in getattr(observer, "mate", ())
    }:
        return True
    relationship = getattr(observer, "relationships", {}).get(marker.ID)
    if relationship is not None:
        values = [
            abs(getattr(relationship, key, 0))
            for key in ("like", "romance", "trust", "comfort")
        ]
        if max(values) >= 30 or len(getattr(relationship, "log", ()) or ()) >= 3:
            return True
    if marker.dead:
        from . import remembrance
        from .death_episodes import token

        saved = remembrance.book(observer)
        loss = saved["losses"].get(token(marker)) if saved is not None else None
        if remembrance.valid_loss(loss, clock(game.clan)):
            return True
    state = getattr(game.clan, "_ww_journal", None)
    if state is not None:
        for row in state.records.values():
            report = row.get("patrol", {}).get("public_report", {})
            ids = {
                item.get("id")
                for item in report.get("participants", ())
                if isinstance(item, dict)
            }
            if (
                str(observer.ID) in ids
                and str(marker.ID) in ids
                and row.get("patrol", {}).get("path") in ("proceed", "antag")
            ):
                return True
    return False


def outcome_result(native, game, owner):
    @wraps(native)
    def wrapped(outcome, patrol, *args, **kwargs):
        kind = source_kind(patrol, outcome)
        found = source_trace(patrol, outcome, game, owner) if kind else None
        if not permits(patrol, outcome, game, owner):
            raise ValueError(
                "This border trace no longer has its earlier patrol evidence. Choose a fresh outing."
            )
        result = native(outcome, patrol, *args, **kwargs)
        if kind is None:
            return result
        observer = trace_observer(patrol, outcome, game)
        known = familiar(observer, found["marker"], game)
        subject = (
            "You" if observer is game.clan.your_cat else outcome._profile_link(observer)
        )
        verb = "recognize" if observer is game.clan.your_cat else "recognizes"
        if observer is found["marker"]:
            text = (
                f"{subject} {verb} "
                + ("your" if observer is game.clan.your_cat else "their")
                + " own pawprints from the earlier border patrol."
            )
        elif known:
            text = f"{subject} {verb} {outcome._profile_link(found['marker'])}'s fresh scent"
            text += (
                " on the disturbed marks."
                if kind == "marks"
                else " along the tracks."
                if kind == "tracks"
                else "."
            )
        else:
            text = f"{subject} {verb} fresh Clan scent"
            text += (
                " on the disturbed marks"
                if kind == "marks"
                else " along the tracks"
                if kind == "tracks"
                else ""
            )
            text += ", but cannot tell which Clanmate left it."
        patrol._ww_border_trace_result = dict(
            schema=1,
            source=found["source"],
            marker=str(found["marker"].ID),
            identified=known,
            observer=str(observer.ID),
            kind=kind,
        )
        if known:
            patrol._ww_border_trace_result["name"] = str(found["marker"].name)
            if observer is game.clan.your_cat and found["marker"].dead:
                from . import remembrance

                departure = current(patrol, game)
                occurrence = f"scent|{departure['tick']}|{departure['before_sequence']}|{found['source']}"
                line = remembrance.scent_line(
                    observer,
                    found["marker"],
                    owner,
                    game,
                    found["visit"],
                    found["source"],
                    occurrence,
                )
                if line:
                    text += "\n\n" + line
                    patrol._ww_remembrance_private_lines = [
                        *getattr(patrol, "_ww_remembrance_private_lines", ()),
                        line,
                    ]
        return (text, *result[1:])

    return wrapped


def completed(patrol, game, owner, path, result):
    context = current(patrol, game)
    patrol._ww_border_mark_result = None
    outcome = getattr(patrol, "_ww_public_patrol_outcome", None)
    if (
        context is None
        or path != "proceed"
        or not isinstance(result, tuple)
        or len(result) != 4
        or outcome is None
        or not outcome.success
        or DANGER.search(outcome.text)
        or any(
            getattr(outcome, key, None)
            for key in ("dead_cats", "lost_cats", "injury", "murder", "new_cat")
        )
    ):
        return result
    from .clan_stories import SCENT_ROUND

    marked = context["patrol_id"] == SCENT_ROUND
    if not marked and not (
        outcome.text in SOURCES.get(context["patrol_id"], {})
        or (context["patrol_id"], outcome.text) in {
            ("gen_bord_balancing_scent", "p_l identifies the scent as prey. Nothing to be concerned over."),
            ("gen_bord_balancing_tracks", "p_l identifies the tracks as belonging to some prey."),
        }
    ):
        return result
    people = [
        cat
        for cat in context["people"]
        if owner.all_cats.get(cat.ID) is cat
        and not cat.dead
        and not getattr(cat, "faded", False)
        and current_group(cat, game.clan) == context["group"]
        and not cat.not_working()
        and not cat.status.is_lost(context["group"])
    ]
    if not people:
        return result
    marker = patrol.patrol_leader if patrol.patrol_leader in people else people[0]
    patrol._ww_border_mark_result = dict(
        schema=1,
        tick=context["tick"],
        period=context["period"],
        group=context["group"],
        site=context["site"],
        name=context["name"],
        neighbor=context["neighbor"],
        patrol_id=context["patrol_id"],
        participants=[str(cat.ID) for cat in context["people"]],
        marker=str(marker.ID),
    )
    if marked:
        return result
    text = (
        outcome._profile_link(marker)
        + " refreshes the border scent marks on the return journey."
    )
    return (result[0] + "\n\n" + text, *result[1:])


def attach(patrol, record):
    marking = getattr(patrol, "_ww_border_mark_result", None)
    if marking is not None:
        record["patrol"][VISIT] = deepcopy(marking)
    discovery = getattr(patrol, "_ww_border_trace_result", None)
    if discovery is not None:
        record["patrol"][DISCOVERY] = deepcopy(discovery)
        if discovery["identified"]:
            identifier = discovery["marker"]
            record["actors"][identifier] = dict(name=discovery["name"], pronouns={})
            record["cats"] = sorted(set(record["cats"]) | {identifier})


def install_patrol(cls, owner, game):
    if getattr(cls, "_ww_border_marks_installed", False):
        return
    native = cls.setup_patrol

    @wraps(native)
    def setup(patrol, people, kind):
        setattr(patrol, DEPARTURE, None)
        patrol._ww_border_trace_result = None
        patrol._ww_border_mark_result = None
        patrol._ww_remembrance_private_lines = []
        result = native(patrol, people, kind)
        setattr(patrol, DEPARTURE, capture(patrol, game, owner, kind))
        return result

    cls.setup_patrol = setup
    cls._ww_border_marks_installed = True

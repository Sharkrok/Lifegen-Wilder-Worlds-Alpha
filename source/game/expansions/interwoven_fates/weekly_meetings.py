from copy import deepcopy
from html import escape
import random

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import optional_callback
from . import courtship, cross_clan_records as records
from .courtship_controller import available as eligible, _apply, _opinions

KEY = "ww_weekly_meeting"
BORDER_INVITATION = "ww_border_visit_invitation"


def next_visit(pair):
    receipt = pair.get(KEY) or {}
    plans = [plan for plan in (receipt.get("next_visit"), pair.get(BORDER_INVITATION))
             if isinstance(plan, dict) and type(plan.get("due")) is int
             and plan["due"] >= 0 and plan.get("period") in ("dusk", "night")]
    return max(plans, key=lambda plan: plan["due"], default=None)


def invite_from_border(first, second, game, *, site=None, rng=None):
    from dialogue.voices import temperament

    pair = bond(first, second, game)
    if pair is None:
        return None
    now = tick(game)
    previous = next_visit(pair)
    if previous and previous["due"] >= now - 1:
        return None
    edges = [cat.relationships.get(other.ID) for cat, other in ((first, second), (second, first))]
    romantic = pair["ww_meeting_kind"] != "friend"
    if not romantic and not all(edge and edge.like >= 25 and edge.trust >= 15 for edge in edges):
        return None
    if any(edge is None or edge.trust < 0 for edge in edges):
        return None
    rng = rng or random.Random(f"{game.clan.name}:{now}:{first.ID}:{second.ID}:border invitation")
    if rng.random() >= (.75 if romantic else .50):
        return None
    period = "night" if romantic and not pair["revealed"] else "dusk"
    plan = dict(due=now + 1, period=period, invited=True)
    if isinstance(site, dict) and isinstance(site.get("id"), str) and isinstance(site.get("name"), str):
        plan.update(site=site["id"], location=site["name"])
    revision = pair.get("revision", 0)
    pair.pop("ww_meeting_kind", None)
    pair[BORDER_INVITATION] = plan
    records.store(pair, first, second, expected_revision=revision)
    location = "here" if "site" in plan else "near the border"
    style = temperament(second)
    if romantic:
        return f'{second.name} lowers their voice. “I miss having time to ourselves. Could you meet me {location} at {period} next week?”'
    if style == "wry":
        return f'{second.name} grins. “We never seem to get enough time to talk. Want to meet {location} at {period} next week?”'
    return f'Before leaving, {second.name} asks quietly, “Would you like to meet {location} at {period} next week, if you can?”'


def visit_menu(game):
    if "the-warriors-path" in game._wilder_worlds_runtime.selected:
        return "Clan activities, then Private visits"
    return "Private visits"


def free_period(owner, game, other, preferred):
    from . import private_visits

    periods = (preferred, "dusk" if preferred == "night" else "night")
    if private_visits.enabled(game):
        for period in periods:
            try:
                private_visits.reservation(owner, game, other.ID, period)
            except ValueError:
                continue
            return period
        return None

    from expansions.the_warriors_path import activities

    rows = (activities.current(game) or {}).get("plans", ())
    for period in periods:
        for row in rows:
            if (row["kind"] == "meeting" and row.get("partner") == other.ID
                    and row["period"] == period and row["status"] == "planned"
                    and game.clan.your_cat.ID not in row["requests"]
                    and not activities.request_error(owner, game, row)):
                return period
    return None


def remind(owner, game):
    from scripts.event_class import Single_Event

    actor = game.clan.your_cat
    for pair in records.mapping(actor).values():
        if (not isinstance(pair, dict) or not isinstance(pair.get("cats"), list)
                or pair.get("stage") not in ("friends", "secret_meetings", "secret_mates")):
            continue
        plan = next_visit(pair)
        if not plan or plan["due"] != tick(game):
            continue
        other = next((owner.all_cats.get(identifier) for identifier in pair["cats"] if identifier != actor.ID), None)
        if other is None or other.dead or not courtship.valid(actor, other):
            continue
        period = None
        if getattr(actor, "illnesses", None) or actor.not_working():
            words = f"You were hoping to see {other.name} this week. From your nest, you wonder how long it’ll be before you can go to the border again."
        else:
            period = free_period(owner, game, other, plan["period"])
            location = f" at {plan['location']}" if plan.get("location") else " near the border"
            if not period:
                words = f"You’d hoped to meet {other.name}{location}, but neither dusk nor night works for both of you this week."
            elif period != plan["period"]:
                words = f"You can’t meet {other.name}{location} at {plan['period']} as planned. Perhaps you could slip away at {period} instead."
            elif plan.get("invited"):
                words = f"You remember that {other.name} invited you to meet{location} at {period} this week."
            else:
                words = f"You remember your promise to see {other.name}{location} at {period} this week."
        event = Single_Event(escape(words), ["misc"], [actor.ID], {"y_c": actor})
        event._ww_event_unknown_fields = {"ww_private_thought": actor.ID}
        if period:
            from wilder_worlds_core.event_records import weekly_prompt

            event.text += f"<br><i>Open {visit_menu(game)} and choose {period.title()}.</i>"
            weekly_prompt(event, actor.ID, plan["due"], f"visit:{other.ID}",
                          f"You’d hoped to see {other.name} near the border that week.")
        game.cur_events_list.append(event)


def private_pair(first, second):
    pair = records.find(first, second)
    return bool(
        (
            pair is not None
            and pair["stage"] in ("secret_meetings", "secret_mates")
            and not pair["revealed"]
        )
        or pair is None
        and second.ID in getattr(first, "mate", ())
        and first.ID in getattr(second, "mate", ())
    )


def tick(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick


def bond(first, second, game):
    if not courtship.valid(first, second):
        return None
    saved = records.find(first, second)
    pair = (
        deepcopy(saved)
        if saved is not None
        else courtship.new_acquaintance(first, second, game.clan.age)
    )
    if dict(zip(pair["cats"], pair["groups"])) != {
        cat.ID: str(cat.status.group_ID) for cat in (first, second)
    }:
        return None
    mates = second.ID in first.mate and first.ID in second.mate
    if mates and pair["stage"] == "friends":
        pair["stage"] = "secret_mates"
    if pair["stage"] not in ("friends", "secret_meetings", "secret_mates"):
        return None
    if pair["stage"] in ("secret_meetings", "secret_mates"):
        if min(first.moons, second.moons) < 14:
            return None
        established = mates and saved is not None and saved["stage"] == "secret_mates"
        if established:
            # An existing couple can still meet when closed to new partners.
            for cat, partner in ((first, second), (second, first)):
                dateable = getattr(cat, "is_dateable", None)
                if dateable is not None and not dateable(partner, ignore_no_mates=True):
                    return None
        elif not courtship.valid(first, second, romance=True):
            return None
    receipt = pair.get(KEY)
    if receipt is not None:
        if (
            not isinstance(receipt, dict)
            or type(receipt.get("tick")) is not int
            or receipt["tick"] > tick(game)
        ):
            raise ValueError("The saved private meeting record needs review.")
        if receipt["tick"] == tick(game):
            return None
    edges = [
        cat.relationships.get(other.ID)
        for cat, other in ((first, second), (second, first))
    ]
    if not mates:
        from wilder_worlds_core.relationship_options import contact_ids

        minimum = -20 if pair.get("meetings", 0) else 8
        if not all(edge is not None and max(edge.like, edge.trust) >= minimum for edge in edges):
            return None
        if (saved is None and second.ID not in contact_ids(first, personal=True, family_identity=False)
                and not getattr(edges[0], "log", ())):
            return None
    pair["ww_meeting_kind"] = (
        "mates" if mates or pair["stage"] == "secret_mates"
        else "courtship" if pair["stage"] == "secret_meetings" else "friend"
    )
    return pair


def romance_open(first, second):
    from scripts.clan_package.settings import get_clan_setting
    from .courtship_progress import _permission

    return (min(first.moons, second.moons) >= 12 and courtship.valid(first, second, romance=True)
            and _permission(first, second, bool(get_clan_setting("affair"))))


def fit(cat, game):
    return eligible(cat, game, social_visit=True)


def present(cat, owner, game):
    from wilder_worlds_core.sneaking import present as in_camp

    return fit(cat, game) and in_camp(cat, owner, game)


def options(owner, game):
    actor = game.clan.your_cat
    if actor is None or actor.moons < 6 or not present(actor, owner, game):
        return []
    result = []
    for other in owner.all_cats.values():
        if (
            other is actor
            or current_group(other, game.clan) is None
            or current_group(other, game.clan) == current_group(actor, game.clan)
            or not present(other, owner, game)
        ):
            continue
        pair = bond(actor, other, game)
        if pair is not None:
            result.append(
                dict(
                    partner=other.ID,
                    revision=pair.get("revision", 0),
                    periods=("dusk", "night"),
                )
            )
    return sorted(
        result,
        key=lambda row: (str(owner.all_cats[row["partner"]].name), row["partner"]),
    )


def available(owner, game, row):
    first, second = (owner.all_cats.get(row.get(key)) for key in ("leader", "partner"))
    if (
        first is not game.clan.your_cat
        or second is None
        or row["period"] not in ("dusk", "night")
        or row["tick"] != tick(game)
        or current_group(first, game.clan) != row["group"]
        or not present(first, owner, game)
        or not present(second, owner, game)
    ):
        return False
    from .joining_attendance import appointments

    if any(
        item["period"] == row["period"]
        for cat in (first, second)
        for item in appointments(cat, game)
    ):
        return False
    pair = bond(first, second, game)
    return pair is not None and pair.get("revision", 0) == row["bond_revision"]


def complete(owner, game, row, *, rng=random):

    from .meeting_sessions import start, step

    start(owner, game, row)
    step(owner, game, row, "quiet", rng=rng)
    if row["meeting_session"]["phase"] == "conversation":
        page = row["meeting_session"]["scene"]
        if page["id"].startswith("family_") or page["id"] in ("mate_proposal", "mate_proposal_declined"):
            choice = "wait" if any(item["id"] == "wait" for item in page["replies"]) else "end"
        else:
            choice = "talk" if page["id"] == "mates" else page["replies"][0]["id"]
        step(owner, game, row, choice, rng=rng)
    return {
        key: deepcopy(row[key])
        for key in ("summary", "effects", "meeting", "relationship_changes", "attended")
        if key in row
    }

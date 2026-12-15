from copy import deepcopy
from contextlib import contextmanager
from hashlib import sha256
from math import isfinite
import random

from .clan_relations import groups
from .departure_rules import permitted, require
from .hearing_jurisdiction import current_group, member, official, shunned
from .services import history_beginning, optional_callback, rank
from .native_action_transaction import atomic

KEY = "ww_clan_allegiance"
CONTACTS = "ww_private_refuge_times"
RANKS = frozenset(("warrior", "deputy", "medicine cat", "mediator", "queen", "elder"))


def feature(game, name):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    return (
        runtime.get(name)
        if name in getattr(runtime, "capabilities", {})
        else optional_callback(game, name)
    )


def refuge_context(actor, destination, owner, game):
    callback = feature(game, "echoes-and-embers.refuge-context")
    value = callback(actor, destination) if callback is not None else None
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or set(value) != {"actor", "origin", "destination", "ruler", "occupation"}
        or any(not isinstance(v, str) or not v for v in value.values())
        or value["actor"] != actor.ID
        or value["origin"] != current_group(actor, game.clan)
        or value["destination"] != destination
        or value["origin"] == destination
        or owner.all_cats.get(actor.ID) is not actor
    ):
        raise ValueError(
            "The secret refuge circumstances changed. Review the request again."
        )
    return deepcopy(value)


def audience(actor, row, leader_id):
    people = [actor.ID, leader_id]
    if row.get("task") == "shelter":
        people.append(row["parent_escort"])
    return people


def refuge_error(actor, row, owner, game):
    current = refuge_context(actor, row["destination"], owner, game)
    if current is None or row.get("secret_refuge") != current:
        return "This application is not a current secret escape from the occupied Clan. Withdraw it and review your joining options."
    private = row.get("private_request")
    if row.get("task") == "shelter" and private is None and not row.get("family_admission"):
        # Choosing a destination in the nursery doesn't tell its leader anything.
        return ""
    if (
        not isinstance(private, dict)
        or private.get("id") != row["id"]
        or private.get("audience") != audience(actor, row, row["leader"])
        or private.get("public") is not False
    ):
        return "This earlier application has no recorded private audience. Withdraw it before making a new refuge request."
    return ""


def disclose_refuge(actor, leader, row, game):
    callback = feature(game, "echoes-and-embers.refuge-disclose")
    if callback is None:
        raise ValueError("The private refuge conversation is unavailable.")
    extra = {"escort_id": row["parent_escort"]} if row.get("task") == "shelter" else {}
    receipt = callback(actor, leader, deepcopy(row["secret_refuge"]), row["id"], **extra)
    if (
        not isinstance(receipt, dict)
        or receipt.get("id") != row["id"]
        or receipt.get("audience") != audience(actor, row, leader.ID)
        or receipt.get("public") is not False
    ):
        raise ValueError("The private refuge conversation returned an invalid account.")
    return deepcopy(receipt)


def contact_appointments(cat, game, *, previous=False):
    if isinstance(cat, str):
        owner = getattr(game, "cat_class", None)
        cat = (
            owner.all_cats.get(cat)
            if owner is not None
            else game.clan.your_cat
            if game.clan.your_cat.ID == cat
            else None
        )
    if cat is None:
        return []
    values = (getattr(getattr(cat, "history", None), "beginning", None) or {}).get(
        CONTACTS, []
    )
    if not isinstance(values, list):
        raise ValueError("The saved private refuge times need review.")
    for row in values:
        if (
            not isinstance(row, dict)
            or row.get("period") != "night"
            or row.get("status") != "completed"
            or not isinstance(row.get("id"), str)
            or not row["id"]
            or row.get("kind") != "camp"
            or type(row.get("tick")) is not int
            or not 0 <= row["tick"] <= tick(game)
            or row.get("focus") != "private refuge audience"
            or not isinstance(row.get("participants"), list)
            or len(row["participants"]) not in (2, 3)
            or any(not isinstance(i, str) or not i for i in row["participants"])
            or len(set(row["participants"])) != len(row["participants"])
            or cat.ID not in row["participants"]
        ):
            raise ValueError("The saved private refuge times need review.")
    return [
        deepcopy(row) for row in values if row["tick"] == tick(game) - int(previous)
    ]


def contact_error(actor, leader, owner, game):
    from .refuge_escort import party

    people = [
        actor,
        leader,
        *party(actor, current_group(leader, game.clan), owner, game),
    ]
    if any(cat.not_working() for cat in people):
        return "Recover before making the private night journey, and wait until the receiving leader is available."
    if any(contact_appointments(cat, game) for cat in people):
        return "Night has already been used for a private refuge audience. Wait for another week."
    check = feature(game, "the-warriors-path.participant-time-error")
    if check is not None:
        return check(owner, game, people, "night")
    from . import refuge_tasks, refuge_move, refuge_family

    trials = feature(game, "interwoven-fates.trial-appointments")
    for cat in people:
        rows = (
            refuge_tasks.appointments_for(cat, game)
            + refuge_move.appointments(cat, game)
            + refuge_family.appointments(cat, game)
        )
        if trials is not None:
            rows += trials(cat, game)
        if any(item["period"] == "night" for item in rows):
            return str(cat.name) + " already has a Night commitment."
    return ""


def _record_contact(actor, leader, row, text, changes, game, owner):
    from html import escape
    from .refuge_escort import party

    people = [actor, leader, *party(actor, row["destination"], owner, game)]
    entry = dict(
        id="refuge-contact|" + row["id"],
        tick=tick(game),
        period="night",
        status="completed",
        kind="camp",
        focus="private refuge audience",
        participants=[cat.ID for cat in people],
        leader=actor.ID,
        decided_by=actor.ID,
        recipient=leader.ID,
        revision=0,
        requests={},
        mentors={},
        private=True,
        refuge_contact=True,
        names={cat.ID: str(cat.name) for cat in people},
        summary=escape(text),
        effects={
            actor.ID: dict(relationships={leader.ID: deepcopy(changes[actor.ID])}),
            leader.ID: dict(relationships={actor.ID: deepcopy(changes[leader.ID])}),
        },
    )
    for cat in people:
        owned = dict(entry, group=current_group(cat, game.clan))
        history_beginning(cat).setdefault(CONTACTS, []).append(deepcopy(owned))
        if getattr(game, "_ww_weekly_loop_enabled", False):
            from .recovery_care import record_activity

            record_activity(game, cat, owned)


@contextmanager
def _request_transaction(game, people, *, rng=random):
    from .object_graph import Graph

    graph = Graph()
    graph.object(game.clan)
    graph.object(getattr(game.clan, "_ww_journal", None))
    for cat in people:
        graph.object(cat.history)
    try:
        with atomic(game, people, rng=rng):
            yield
    except BaseException:
        graph.restore()
        raise


def tick(game):
    from integration.quarter_moon.clock import Calendar

    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def read(actor):
    value = (actor.history.beginning or {}).get(KEY)
    if value is None:
        return dict(
            schema=1, revision=0, application=None, closed=[], last_attempt_tick=None
        )
    if (
        not isinstance(value, dict)
        or not {"schema", "revision", "application", "closed", "last_attempt_tick"}
        <= set(value)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or type(value.get("revision")) is not int
        or value["revision"] < 0
        or not isinstance(value.get("closed"), list)
        or value.get("last_attempt_tick") is not None
        and (
            type(value["last_attempt_tick"]) is not int
            or value["last_attempt_tick"] < 0
        )
    ):
        raise ValueError(
            "The saved allegiance application needs review. It has been preserved."
        )
    row = value.get("application")
    if row is not None:
        if (
            not isinstance(row, dict)
            or row.get("status") not in ("assigned", "failed", "passed", "family_review")
            or any(
                not isinstance(row.get(k), str) or not row[k]
                for k in ("id", "origin", "destination", "leader", "task")
            )
            or row["origin"] == row["destination"]
            or row["task"] not in ("prey", "boundary", "clinic", "shelter")
            or (row["task"] == "shelter") != (row["status"] == "family_review")
            or row["task"] == "shelter" and (
                not isinstance(row.get("parent_escort"), str)
                or not row["parent_escort"]
                or type(row.get("kit_moons")) is not int
                or not 1 <= row["kit_moons"] < 6
                or row.get("guide") is not None
                or row.get("attempts") != []
            )
            or type(row.get("requested_tick")) is not int
            or row["requested_tick"] < 0
            or not isinstance(row.get("attempts"), list)
            or row.get("guide") is not None
            and not isinstance(row["guide"], str)
        ):
            raise ValueError(
                "The saved receiving-Clan task needs review. It has been preserved."
            )
    return value


def _write(actor, value):
    value["revision"] += 1
    history_beginning(actor)[KEY] = value
    from scripts.game_structure.game.switches import Switch, switch_set_value

    switch_set_value(Switch.saved_clan, False)


def clan_label(world, group):
    clan = groups(world)[group]
    name = str(getattr(clan, "displayname", None) or clan.name)
    return name if name.endswith("Clan") else name + "Clan"


def _present(cat, group, owner, game):
    away = optional_callback(game, "native.camp.away_on_journey")
    return (
        member(cat, group)
        and owner.all_cats.get(cat.ID) is cat
        and not shunned(cat, group)
        and not cat.status.is_lost(group)
        and getattr(cat, "in_camp", True)
        and (away is None or not away(cat))
    )


def _mate_error(actor, destination, owner, game):
    if any(member(owner.all_cats.get(key), destination) for key in actor.mate):
        return "Joining your cross-Clan mate uses their three joining trials. Open your mate choices to continue."
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    callback = "interwoven-fates.allegiance-error"
    if runtime is not None and callback in runtime.capabilities:
        return runtime.get(callback)(actor, destination, owner)
    return ""


def eligibility(actor, destination, owner, game):
    world = game.clan
    origin = current_group(actor, world)
    if (
        actor is not world.your_cat
        or owner.all_cats.get(actor.ID) is not actor
        or origin is None
    ):
        return (
            "Only your living Clan character can request a change of allegiance here."
        )
    if rank(actor) == "leader":
        return "A Clan leader must give up their office before requesting another allegiance."
    from . import refuge_escort

    if rank(actor) not in RANKS and not refuge_escort.is_kit(actor) and not (
        refuge_escort.required(actor) and actor.moons >= 6
    ):
        return "Complete your apprenticeship before requesting another allegiance. Younger cats can be included in a family escape."
    if not _present(actor, origin, owner, game):
        return "Return to camp before requesting a change of allegiance."
    if destination not in groups(world) or destination == origin:
        return "Choose another living Clan."
    refuge = refuge_context(actor, destination, owner, game)
    if refuge_escort.required(actor):
        if refuge is None:
            return "Kits and apprentices can seek refuge with a parent only when escaping a known occupation."
        try:
            refuge_escort.party(actor, destination, owner, game)
        except ValueError as error:
            return str(error)
    if not permitted(actor, world) and refuge is None:
        return "You must await your Clan's judgment before leaving."
    leader = official(owner, world, destination, "leader")
    if (
        leader is None
        or rank(leader) != "leader"
        or not _present(leader, destination, owner, game)
    ):
        return "That Clan has no available leader to hear the request."
    if refuge is not None:
        return ""
    return (
        _mate_error(actor, destination, owner, game)
        or "Joining another Clan requires a mate there. Use Choose Mate for their joining trials. A separate secret refuge request is available only when escaping an occupied Clan."
    )


def _context(game, owner, expected_clan, expected_tick, expected_revision):
    actor = game.clan.your_cat
    if (
        game.clan is not expected_clan
        or type(expected_tick) is not int
        or tick(game) != expected_tick
        or type(expected_revision) is not int
        or read(actor)["revision"] != expected_revision
        or owner.all_cats.get(actor.ID) is not actor
    ):
        raise ValueError("The active game changed. Reopen the allegiance request.")
    return actor, deepcopy(read(actor))


def _tier(cat, path):
    return max(
        (
            skill.tier
            for skill in (cat.skills.primary, cat.skills.secondary)
            if skill is not None and skill.path.name == path
        ),
        default=0,
    )


def _busy(cat, game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path.weekly-activities"
    if runtime is None or key not in runtime.capabilities:
        return False
    schedule = runtime.get(key)(game)
    return bool(
        schedule
        and any(
            cat.ID in plan["participants"] and plan["status"] in ("planned", "active")
            for plan in schedule["plans"]
        )
    )


def _stock(game, destination):
    from .residence_resources import clan_store_key

    supply = game.clan.herb_supply
    key = supply.PLAYER_CLAN_KEY if destination == "1" else clan_store_key(destination)
    stored = supply._storage_groups.get(key, {})
    collected = supply._collected_groups.get(key, {})
    result = {
        name: sum(stored.get(name, [])) + collected.get(name, 0)
        for name in stored.keys() | collected.keys()
    }
    if any(
        not isinstance(name, str)
        or type(value) not in (int, float)
        or not isfinite(value)
        or value < 0
        for name, value in result.items()
    ):
        raise ValueError("The receiving medicine den stock needs review.")
    return dict(sorted(result.items()))


def _choose_task(actor, destination, leader, owner, game):
    if rank(actor) == "medicine cat":
        return dict(task="clinic", guide=None)
    guides = [
        cat
        for cat in owner.all_cats.values()
        if rank(cat) == "warrior"
        and _present(cat, destination, owner, game)
        and not cat.not_working()
        and not _busy(cat, game)
    ]
    guide = max(
        guides,
        key=lambda cat: (_tier(cat, "TRACKER"), cat.experience, cat.ID),
        default=None,
    )
    from .refuge_escort import required

    if required(actor):
        if guide is None:
            raise ValueError(
                "The receiving Clan needs an available warrior to guide the apprentice’s boundary task."
            )
        return dict(task="boundary", guide=guide.ID)
    pile = game.clan.freshkill_pile
    if pile is not None:
        from .residence_resources import clan_store_key

        stock = pile.pile.get(clan_store_key(destination), pile._empty_sub_pile())
        if any(
            type(value) not in (int, float) or not isfinite(value) or value < 0
            for value in stock.values()
        ):
            raise ValueError("The receiving fresh-kill store needs review.")
        if (
            sum(stock.values()) < 6
            or guide is None
            or _tier(actor, "HUNTER") >= _tier(actor, "TRACKER")
        ):
            return dict(task="prey", guide=None)
    if guide is not None:
        return dict(task="boundary", guide=guide.ID)
    raise ValueError("That Clan has no available warrior to guide a boundary task.")


def request(
    game, owner, destination, *, expected_clan, expected_tick, expected_revision
):
    actor, state = _context(
        game, owner, expected_clan, expected_tick, expected_revision
    )
    reason = eligibility(actor, destination, owner, game)
    if reason:
        raise ValueError(reason)
    if state["application"] is not None:
        if state["application"]["destination"] == destination:
            return state["application"]
        raise ValueError(
            "Finish or withdraw your current application before asking another Clan."
        )
    leader = official(owner, game.clan, destination, "leader")
    from .refuge_escort import is_kit, party

    shelter = is_kit(actor)
    if not shelter and (reason := contact_error(actor, leader, owner, game)):
        raise ValueError(reason)
    now = tick(game)
    task = (
        dict(task="shelter", guide=None, kit_moons=actor.moons)
        if shelter
        else _choose_task(actor, destination, leader, owner, game)
    )
    row = dict(
        id=sha256(
            f"{actor.ID}|{now}|{state['revision']}|{destination}".encode()
        ).hexdigest(),
        origin=current_group(actor, game.clan),
        destination=destination,
        leader=leader.ID,
        requested_tick=now,
        status="family_review" if shelter else "assigned",
        attempts=[],
        **task,
    )
    row["secret_refuge"] = refuge_context(actor, destination, owner, game)
    ruler = owner.all_cats.get(row["secret_refuge"]["ruler"])
    if ruler is None:
        raise ValueError("The recorded occupying ruler is unavailable.")
    escorts = party(actor, destination, owner, game)
    if escorts:
        row["parent_escort"] = escorts[0].ID
    if shelter:
        with atomic(game, [actor], rng=random):
            state["application"] = row
            _write(actor, state)
        return deepcopy(row)
    with _request_transaction(game, [actor, leader, ruler, *escorts]):
        row["private_request"] = disclose_refuge(actor, leader, row, game)
        text = (
            f"After dark, {actor.name} leaves camp and travels to {clan_label(game.clan, destination)} "
            f"to speak privately with {leader.name}. {actor.name} tells them about {ruler.name} taking over "
            f"{clan_label(game.clan, row['origin'])} and asks for refuge. "
            f"{leader.name} offers a joining task before {actor.name} decides whether to leave."
        )
        if escorts:
            text += (
                " "
                + str(escorts[0].name)
                + " accompanies the journey and waits nearby while the apprentice speaks with the receiving leader."
            )
        repeated = any(
            previous.get("secret_refuge") == row["secret_refuge"]
            and previous.get("leader") == leader.ID
            for previous in state["closed"]
        )
        if repeated:
            text += f" Remembering the withdrawn request, {leader.name} asks {actor.name} to follow through this time."
        changes = {
            actor.ID: _bond(
                actor, leader, text, {} if repeated else {"trust": 2, "respect": 1}
            ),
            leader.ID: _bond(
                leader, actor, text, {"respect": -1} if repeated else {"respect": 1}
            ),
        }
        for parent in escorts:
            _bond(parent, actor, text, {})
            _bond(actor, parent, text, {})
        _event(
            actor,
            leader,
            None,
            row,
            text,
            game,
            phase="requested",
            details=dict(
                request=deepcopy(row["private_request"]), relationship_changes=changes
            ),
            participants=[actor, leader, *escorts] if escorts else None,
        )
        _record_contact(actor, leader, row, text, changes, game, owner)
        state["application"] = row
        _write(actor, state)
    return row


def task_text(row, owner, game):
    destination = clan_label(game.clan, row["destination"])
    if row["task"] == "shelter":
        admission = row.get("family_admission")
        if admission:
            if admission.get("refused"):
                names = ", ".join(
                    str(owner.all_cats[i].name)
                    for i in admission["refused"] if i in owner.all_cats
                )
                return (
                    f"{destination} couldn't take in {names or 'everyone'}. "
                    "Your family will stay together for now."
                )
            proposed = set(admission.get("proposed", ()))
            if proposed and set(admission.get("accepted", ())) == proposed:
                return f"{destination} has offered your family shelter. You can leave together at night."
            return "Ask the leader to review your whole family before you leave."
        return (
            "Choose who will leave with you. At dusk, you and your parent can "
            f"ask {destination} to take you in together. You won't need to do a joining task."
        )
    if row["task"] == "prey":
        return f"Catch three pieces of fresh prey for {destination}. The catch goes to their fresh-kill store."
    if row["task"] == "boundary":
        guide = owner.all_cats.get(row["guide"])
        return f"Follow {guide.name if guide else 'the appointed guide'} along {destination} boundaries, then identify the route and scent markers."
    return f"Review the actual medicine-den stock in {destination} and prepare a list of supplies that need replenishing."


def attempt_error(actor, row, owner, game):
    if row.get("task") == "shelter":
        return "Ask the leader to hear your family's request at dusk."
    reason = eligibility(actor, row["destination"], owner, game)
    if reason:
        return reason
    if reason := refuge_error(actor, row, owner, game):
        return reason
    if current_group(actor, game.clan) != row["origin"]:
        return "Your home Clan changed. Withdraw this application before asking again."
    if row["status"] == "passed":
        return "The task is complete. You may choose whether to join."
    if tick(game) <= row["requested_tick"]:
        return "The private audience used Night. Return next week to undertake the receiving Clan task."
    if actor.not_working() or not _present(actor, row["origin"], owner, game):
        return "Recover and return to camp before attempting the task."
    if read(actor)["last_attempt_tick"] == tick(game):
        return "You have already attempted an allegiance task this week. You can try again next week."
    leader = official(owner, game.clan, row["destination"], "leader")
    if leader.ID != row["leader"]:
        return "The receiving leader changed. Withdraw this application and ask their successor."
    if row["task"] == "boundary":
        guide = owner.all_cats.get(row["guide"])
        if not _present(guide, row["destination"], owner, game) or guide.not_working():
            return "The appointed boundary guide is unavailable. The task can wait."
    if row["task"] != "clinic":
        from .ground_conditions import group_heat, snapshot

        ground = snapshot(game, row["destination"], leader)
        if (
            group_heat(game, row["destination"])
            or ground["snow"]
            or any(
                source["name"]
                in ("Hurricane", "Severe Thunderstorm", "Horrible Storms")
                for source in ground["sources"]
            )
        ):
            return "The receiving Clan is waiting for safer weather before sending you out."
    return ""


def _event(actor, leader, guide, row, text, game, *, phase, details, participants=None):
    from scripts.event_class import Single_Event
    from .life_events import brook_record_life

    people = list(
        {
            cat.ID: cat
            for cat in (
                participants if participants is not None else (actor, leader, guide)
            )
            if cat is not None
        }.values()
    )
    ids = [cat.ID for cat in people]
    details = dict(details, visibility="participants")

    if guide is None and participants is None:
        details["secret_refuge"] = deepcopy(row.get("secret_refuge"))
    brook_record_life(
        people,
        game.clan.age,
        clan_label(game.clan, row["destination"]),
        "Clan allegiance " + phase,
        text,
        details,
        key=row["id"] + "|" + phase,
        recipients=ids,
        observers=ids,
    )
    game.cur_events_list.append(
        Single_Event(text, ["other_clans", "relation", "misc"], ids)
    )


def _bond(one, two, text, deltas):
    if one is two:
        return
    relation = one.create_one_relationship(two)
    changes = {}
    for stat, amount in deltas.items():
        before = getattr(relation, stat)
        setattr(relation, stat, max(-100, min(100, before + amount)))
        changes[stat] = getattr(relation, stat) - before
    relation.log.append(text)
    return changes


def join_error(actor, row, owner, game):
    reason = eligibility(actor, row["destination"], owner, game)
    if reason:
        return reason
    if reason := refuge_error(actor, row, owner, game):
        return reason
    if row.get("task") == "shelter":
        if not row.get("private_request") or not row.get("family_admission"):
            return "You and your parent need to meet the receiving leader at dusk first."
        if actor.not_working():
            return "Wait until you are well enough to travel with your parent."
        return ""
    if (
        row["status"] != "passed"
        or not row["attempts"]
        or row["attempts"][-1].get("passed") is not True
        or current_group(actor, game.clan) != row["origin"]
    ):
        return "Complete the receiving Clan task before choosing to join."
    if actor.not_working():
        return "Recover before travelling to your new Clan. Your completed task has been kept."
    return ""


def attempt(
    game,
    owner,
    *,
    expected_clan,
    expected_tick,
    expected_revision,
    period,
    approach,
    expected_plan,
    rng=random,
):
    actor, state = _context(
        game, owner, expected_clan, expected_tick, expected_revision
    )
    row = state["application"]
    if row is None:
        raise ValueError("Ask a receiving Clan leader for a task first.")
    reason = attempt_error(actor, row, owner, game)
    if reason:
        raise ValueError(reason)
    leader = owner.all_cats[row["leader"]]
    guide = owner.all_cats.get(row["guide"])
    from . import refuge_tasks

    plan = refuge_tasks.prepare(
        actor, row, owner, game, period=period, approach=approach
    )
    if expected_plan != plan:
        raise ValueError(
            "The task, route, participants or conditions changed. Review the briefing again."
        )
    chance = plan["chance"]
    participants = [owner.all_cats[i] for i in plan["participants"]]
    with _request_transaction(game, participants, rng=rng):
        roll = rng.random()
        if type(roll) not in (int, float) or not 0 <= roll < 1:
            raise ValueError("The allegiance task draw needs review.")
        passed = roll < chance
        result = dict(
            tick=tick(game),
            chance=chance,
            roll=roll,
            passed=passed,
            departure=deepcopy(plan),
        )
        if row["task"] == "prey" and passed:
            from .residence_resources import clan_store_key

            pile = game.clan.freshkill_pile
            key = clan_store_key(row["destination"])
            stock = pile.pile.setdefault(key, pile._empty_sub_pile())
            stock["expires_in_4"] += 3
            result["prey_delivered"] = 3
            text = f"{actor.name} returns with three pieces of fresh prey for {clan_label(game.clan, row['destination'])}. {leader.name} accepts the catch and confirms that the joining task is complete."
        elif row["task"] == "boundary" and passed:
            text = f"{actor.name} walks the boundaries with {guide.name}, then correctly identifies the route and scent markers. {leader.name} confirms that the joining task is complete."
        elif row["task"] == "clinic" and passed:
            result["checked_stock"] = _stock(game, row["destination"])
            text = f"{actor.name} reviews the medicine-den stock in {clan_label(game.clan, row['destination'])} and prepares an accurate replenishment list. {leader.name} accepts the completed task."
        else:
            text = f"{actor.name} is unable to complete the task set by {leader.name}. They return to their own Clan and can prepare for another attempt next week."
        text = (
            plan["performed"]
            + " "
            + text
            + " The task took place at "
            + plan["location"]["name"]
            + " during "
            + plan["period"].replace("daytime", "the day")
            + "."
        )
        row["attempts"].append(result)
        row["status"] = "passed" if passed else "failed"
        state["last_attempt_tick"] = tick(game)
        people = [(actor, leader), (leader, actor)]
        if guide is not None:
            people.extend(((actor, guide), (guide, actor)))
        changes = {}
        for first, second in people:
            changes.setdefault(first.ID, dict(relationships={}))["relationships"][
                second.ID
            ] = _bond(
                first,
                second,
                text,
                {"trust": 3, "respect": 4} if passed else {"trust": -1},
            )
        escorts = [cat for cat in participants if cat.ID == row.get("parent_escort")]
        for parent in escorts:
            for first, second in (
                (actor, parent),
                (parent, actor),
                (parent, leader),
                (leader, parent),
            ):
                changes.setdefault(first.ID, dict(relationships={}))["relationships"][
                    second.ID
                ] = _bond(
                    first,
                    second,
                    text,
                    {"trust": 1, "respect": 1} if passed else {"trust": -1},
                )
        result["relationship_changes"] = deepcopy(changes)
        refuge_tasks.record(actor, participants, row, plan, text, changes, game)
        _event(
            actor,
            leader,
            guide,
            row,
            text,
            game,
            phase="task " + str(len(row["attempts"])),
            details=deepcopy(result),
            participants=participants if escorts else None,
        )
        _write(actor, state)
    return row


def decide(
    game,
    owner,
    *,
    join,
    expected_clan,
    expected_tick,
    expected_revision,
    expected_move=None,
    rng=random,
):
    actor, state = _context(
        game, owner, expected_clan, expected_tick, expected_revision
    )
    row = state["application"]
    if row is None or type(join) is not bool:
        raise ValueError("The allegiance application is unavailable.")
    if not join:
        with atomic(game, [actor], rng=rng):
            row.update(status="declined", closed_tick=tick(game))
            state["closed"].append(row)
            state["application"] = None
            _write(actor, state)
        return row
    reason = join_error(actor, row, owner, game)
    if reason:
        raise ValueError(reason)
    from . import refuge_move

    journey = refuge_move.prepare(actor, row, owner, game)
    if expected_move != journey:
        raise ValueError(
            "The receiving camp, journey time or circumstances changed. Review the move again."
        )
    if not row.get("secret_refuge"):
        require(actor, game.clan)
    leader = official(owner, game.clan, row["destination"], "leader")
    from scripts.cat.enums import CatRank, CatSocial

    participants = [owner.all_cats[i] for i in journey["participants"]]
    with refuge_move.transaction(game, owner, participants, rng=rng):
        travellers = [owner.all_cats[i] for i in journey["travellers"]]
        with refuge_move.defer_mentors(travellers):
            for traveller in sorted(
                travellers, key=lambda cat: (getattr(cat, "moons", 12) < 12, cat.ID)
            ):
                prior = rank(traveller)
                if prior == "deputy":
                    traveller.rank_change(CatRank.WARRIOR)
                    if rank(traveller) != "warrior":
                        raise ValueError(
                            refuge_move.waiting_message(row, "The deputy office was not relinquished.")
                        )
                    for observer in (
                        () if row.get("secret_refuge") else owner.all_cats.values()
                    ):
                        if (
                            observer is not traveller
                            and not observer.dead
                            and str(observer.status.group_ID)
                            in (row["origin"], row["destination"])
                        ):
                            relation = observer.create_one_relationship(traveller)
                            relation.respect = max(-100, relation.respect - 35)
                if prior == "medicine cat" and row["origin"] == "1":
                    game.clan.remove_med_cat(traveller)
                traveller.leave_clan(
                    CatSocial.LONER,
                    new_group_ID=row["destination"],
                    cat_age=traveller.age,
                )
                if (
                    current_group(traveller, game.clan) != row["destination"]
                    or traveller.status.is_outsider
                ):
                    raise ValueError(
                        refuge_move.waiting_message(row, "The move did not reach the receiving Clan.")
                    )
                if prior == "medicine cat" and rank(traveller) != prior:
                    traveller.rank_change(CatRank.MEDICINE_CAT)
                if prior == "medicine cat" and rank(traveller) != "medicine cat":
                    raise ValueError(
                        refuge_move.waiting_message(row, "The trained medicine role was not retained.")
                    )
                traveller.in_camp = True
                game.clan.add_cat(traveller)
                if row["destination"] == "1":
                    owner.outside_cats.pop(traveller.ID, None)
                    if (
                        rank(traveller) == "medicine cat"
                        and traveller.ID not in game.clan.med_cat_list
                    ):
                        game.clan.new_medicine_cat(traveller)
                else:
                    owner.outside_cats[traveller.ID] = traveller
                traveller.name.status = traveller.status.rank
                traveller.clan = str(groups(game.clan)[row["destination"]].name)
        row.update(
            status="joined",
            closed_tick=tick(game),
            admitting_leader=leader.ID,
            journey=deepcopy(journey),
        )
        state["closed"].append(row)
        state["application"] = None
        text = f"After dark, {actor.name} leaves {clan_label(game.clan, row['origin'])} and travels to {journey['location']['name']}. {leader.name} welcomes {actor.name} into {clan_label(game.clan, row['destination'])} after the completed joining task. {actor.name} accepts and changes their allegiance."
        if row["task"] == "shelter":
            text = (
                f"After dark, {actor.name} leaves {clan_label(game.clan, row['origin'])} "
                f"with {owner.all_cats[row['parent_escort']].name}. "
                f"{leader.name} welcomes the family to {journey['location']['name']}."
            )
        if len(travellers) > 1 and (row["task"] != "shelter" or len(travellers) > 2):
            text += (
                " Travelling with "
                + str(actor.name)
                + " are "
                + ", ".join(str(cat.name) for cat in travellers if cat is not actor)
                + "."
            )
        changes = {leader.ID: dict(relationships={})}
        for cat in travellers:
            changes[cat.ID] = dict(
                relationships={
                    leader.ID: _bond(cat, leader, text, {"trust": 2, "respect": 1})
                }
            )
            changes[leader.ID]["relationships"][cat.ID] = _bond(
                leader, cat, text, {"trust": 2, "respect": 1}
            )
        refuge_move.record(actor, participants, row, journey, text, changes, game)
        _event(
            actor,
            leader,
            None,
            row,
            text,
            game,
            phase="granted",
            details=dict(
                origin=row["origin"],
                destination=row["destination"],
                journey=deepcopy(journey),
                relationship_changes=changes,
            ),
            participants=participants,
        )
        _write(actor, state)
        if game.clan.freshkill_pile is not None:
            game.clan.freshkill_pile.update_total_amount()
            game.clan.freshkill_pile.amount_food_needed()
    game.last_list_forProfile = None
    return row

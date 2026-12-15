from copy import deepcopy
from html import escape
import random

from .hearing_jurisdiction import current_group, official
from .services import history_beginning, rank

ANSWERS = "ww_refuge_family_answers"
TIMES = "ww_refuge_family_times"


def parents(cat, viewer):
    from .parentage_visibility import display_blood

    return set(display_blood(cat, viewer)) | set(getattr(cat, "adoptive_parents", ()))


def options(actor, owner, game):

    own = parents(actor, actor)
    group = current_group(actor, game.clan)
    result = []
    for cat in owner.all_cats.values():
        if (
            cat is actor
            or current_group(cat, game.clan) != group
            or rank(cat) == "leader"
        ):
            continue
        raw = {
            i
            for i in (getattr(cat, "parent1", None), getattr(cat, "parent2", None))
            if i is not None
        }
        raw.update(getattr(cat, "adoptive_parents", ()))
        mate = cat.ID in actor.mate and actor.ID in cat.mate
        child = actor.ID in raw and actor.ID in parents(cat, actor)
        sibling = bool(own & raw and own & parents(cat, actor))
        if mate or child or sibling or cat.ID in own:
            result.append(
                dict(
                    id=cat.ID,
                    kind="dependent kit"
                    if cat.moons < 6
                    else "mate"
                    if mate
                    else "child"
                    if child
                    else "sibling"
                    if sibling
                    else "parent",
                )
            )
    relatives = {item["id"] for item in result if item["kind"] != "dependent kit"}
    included = {item["id"] for item in result}
    for cat in owner.all_cats.values():
        if (
            cat is actor
            or cat.ID in included
            or current_group(cat, game.clan) != group
            or cat.moons >= 6
        ):
            continue
        raw = {
            i
            for i in (getattr(cat, "parent1", None), getattr(cat, "parent2", None))
            if i is not None
        }
        raw.update(getattr(cat, "adoptive_parents", ()))
        if relatives & raw and relatives & parents(cat, actor):
            result.append(dict(id=cat.ID, kind="dependent kit"))
    return sorted(result, key=lambda row: (row["kind"] != "dependent kit", row["id"]))


def _answers(actor):
    value = history_beginning(actor).get(ANSWERS, {})
    if not isinstance(value, dict):
        raise ValueError("The saved family refuge answers need review.")
    return value


def answer_key(row, identifier, *, child=None):
    return (
        row["secret_refuge"]["occupation"]
        + "|"
        + row["destination"]
        + "|"
        + identifier
        + ("|child:" + child if child else "|leave")
    )


def reply(actor, other, row, rng, *, child=None):
    key = answer_key(row, other.ID, child=child)
    old = _answers(actor).get(key)
    if old is not None:
        if not isinstance(old, dict) or type(old.get("agreed")) is not bool:
            raise ValueError("The saved family answer needs review.")
        return deepcopy(old)
    relation = other.relationships.get(actor.ID)
    trust = getattr(relation, "trust", 0)
    affection = getattr(relation, "like", 0)
    ruler = other.relationships.get(row["secret_refuge"]["ruler"])
    loyalty = getattr(ruler, "trust", 0)
    chance = min(0.95, max(0.05, 0.35 + trust / 250 + affection / 300 - loyalty / 400))
    roll = rng.random()
    if type(roll) not in (int, float) or not 0 <= roll < 1:
        raise ValueError("The family reply draw needs review.")
    return dict(
        agreed=roll < chance,
        chance=chance,
        roll=roll,
        trust=trust,
        affection=affection,
        ruler_trust=loyalty,
    )


def selected_party(actor, row, owner, game):
    from .refuge_escort import party

    escorts = party(actor, row["destination"], owner, game)
    if escorts and row.get("parent_escort") != escorts[0].ID:
        raise ValueError("The agreed parent escort changed. Review the request.")
    family = row.get("family")
    if family is None:
        return [actor, *escorts]
    choices = {item["id"]: item for item in options(actor, owner, game)}
    if not isinstance(family, dict) or not isinstance(family.get("selected"), list):
        raise ValueError("The saved family escape choice needs review.")
    people = [actor, *escorts]
    for identifier in family["selected"]:
        if identifier not in choices:
            raise ValueError(
                "A selected relative is no longer available. Review your family choices."
            )
        if identifier in {cat.ID for cat in escorts}:
            continue
        if choices[identifier]["kind"] != "dependent kit" and not family["answers"].get(
            identifier, {}
        ).get("agreed"):
            continue
        people.append(owner.all_cats[identifier])
    return people


def care_error(actor, row, people, owner, game):
    travelling = {cat.ID for cat in people}
    family = row.get("family", {})
    permissions = family.get("permissions", {})
    possible = {
        item["id"]
        for item in options(actor, owner, game)
        if item["kind"] == "dependent kit"
    }
    for kit in owner.all_cats.values():
        if current_group(kit, game.clan) != row["origin"] or kit.moons >= 6:
            continue
        raw = {
            i
            for i in (getattr(kit, "parent1", None), getattr(kit, "parent2", None))
            if i is not None
        }
        raw.update(getattr(kit, "adoptive_parents", ()))
        departing = {
            i for i in raw & travelling if i in parents(kit, owner.all_cats[i])
        }
        if kit.ID in travelling and not any(
            owner.all_cats[i].moons >= 12 for i in departing
        ):
            return str(kit.name) + " needs a parent to travel with them."
        if not departing and kit.ID not in possible:
            continue
        visible = parents(kit, actor)

        informed = set(visible)
        for identifier in departing:
            informed.update(parents(kit, owner.all_cats[identifier]))
        others = [
            owner.all_cats[i]
            for i in informed - travelling
            if i in owner.all_cats
            and current_group(owner.all_cats[i], game.clan) == row["origin"]
            and owner.all_cats[i].moons >= 12
            and rank(owner.all_cats[i]) != "leader"
        ]
        if kit.ID not in travelling:
            carer = next(
                (
                    cat
                    for cat in others
                    if not cat.not_working()
                    and allegiance_present(cat, row["origin"], owner, game)
                ),
                None,
            )
            if carer is None:
                if not departing & visible:
                    return "A travelling relative must arrange care for their dependent kit before leaving."
                return (
                    str(kit.name)
                    + " needs to travel with family or have another known parent present to care for them."
                )
        else:
            for parent in others:
                if not permissions.get(kit.ID, {}).get(parent.ID, {}).get("agreed"):
                    if parent.ID not in visible:
                        return "Your family still needs to agree on care for the kits before leaving."
                    return (
                        "Ask "
                        + str(parent.name)
                        + " for agreement before taking "
                        + str(kit.name)
                        + " to another Clan."
                    )
    return ""


def allegiance_present(cat, group, owner, game):
    from .allegiance import _present

    return _present(cat, group, owner, game)


def time_error(actor, people, row, owner, game, period):
    from . import allegiance, refuge_tasks, refuge_move

    if row.get("task") != "shelter" and allegiance.tick(game) <= row["requested_tick"]:
        return (
            "The private audience used Night. Discuss the family plan in a later week."
        )
    for cat in people:
        if not allegiance._present(cat, current_group(cat, game.clan), owner, game):
            return str(cat.name) + " is unavailable for this private conversation."
    check = allegiance.feature(game, "the-warriors-path.participant-time-error")
    if check is not None:
        if reason := check(owner, game, people, period):
            return reason
        weekly = allegiance.feature(game, "the-warriors-path.weekly-activities")
        value = weekly(game) if weekly is not None else None
        if value and any(
            item["status"] == "active"
            and set(item["participants"]) & {cat.ID for cat in people}
            for item in value["plans"] + value.get("personal_outings", [])
        ):
            return "Finish the current outing before having this private conversation."
    periods = ("dawn", "daytime", "dusk", "night")
    weekly = allegiance.feature(game, "the-warriors-path.weekly-activities")
    value = weekly(game) if weekly is not None else None
    trials = allegiance.feature(game, "interwoven-fates.trial-appointments")
    for cat in people:
        rows = (
            allegiance.contact_appointments(cat, game)
            + refuge_tasks.appointments_for(cat, game)
            + refuge_move.appointments(cat, game)
            + appointments(cat, game)
        )
        if trials is not None:
            rows += trials(cat, game)
        if value:
            rows += [
                item
                for item in value["plans"] + value.get("personal_outings", [])
                if cat.ID in item["participants"]
            ]
        if any(
            item["status"] in ("active", "completed")
            and periods.index(item["period"]) > periods.index(period)
            for item in rows
        ):
            return (
                "That time has already passed for "
                + str(cat.name)
                + ". Wait until a later week."
            )
        if any(item["period"] == period for item in rows):
            return str(cat.name) + " already has a commitment at this time."
    return ""


def _book(actor, people, row, game, period, phase, text, changes):
    from .allegiance import tick

    entry = dict(
        id="refuge-family|" + row["id"] + "|" + phase + "|" + str(tick(game)),
        tick=tick(game),
        period=period,
        status="completed",
        kind="camp",
        focus="private family refuge " + phase,
        leader=actor.ID,
        decided_by=actor.ID,
        revision=0,
        requests={},
        mentors={},
        private=True,
        refuge_family=True,
        participants=[cat.ID for cat in people],
        names={cat.ID: str(cat.name) for cat in people},
        summary=escape(text),
        effects=deepcopy(changes),
    )
    for cat in people:
        owned = dict(entry, group=current_group(cat, game.clan))
        history_beginning(cat).setdefault(TIMES, []).append(deepcopy(owned))
        if getattr(game, "_ww_weekly_loop_enabled", False):
            from .recovery_care import record_activity

            record_activity(game, cat, owned)


def _event(actor, people, row, text, game, phase, details):
    from scripts.event_class import Single_Event
    from .life_events import brook_record_life

    ids = [cat.ID for cat in people]
    from .allegiance import clan_label

    location = details.get("admission", {}).get("location", {}).get(
        "name"
    ) or clan_label(game.clan, current_group(actor, game.clan))
    brook_record_life(
        people,
        game.clan.age,
        location,
        "Private refuge " + phase,
        text,
        details,
        key=row["id"] + "|" + phase + "|" + str(details["tick"]),
        recipients=ids,
        observers=ids,
    )
    game.cur_events_list.append(
        Single_Event(text, ["other_clans", "relation", "misc"], ids)
    )


def discuss(
    game,
    owner,
    selected,
    *,
    expected_clan,
    expected_tick,
    expected_revision,
    period="dawn",
    rng=random,
):
    from . import allegiance

    actor, state = allegiance._context(
        game, owner, expected_clan, expected_tick, expected_revision
    )
    row = state["application"]
    if row is None:
        raise ValueError("Make a private refuge request first.")
    if reason := allegiance.refuge_error(actor, row, owner, game):
        raise ValueError(reason)
    from .refuge_escort import party as escort_party

    escorts = escort_party(actor, row["destination"], owner, game)
    if escorts and escorts[0].ID != row.get("parent_escort"):
        raise ValueError("The accompanying parent changed. Review the family plan.")
    choices = {item["id"]: item for item in options(actor, owner, game)}
    if (
        not isinstance(selected, list)
        or len(set(selected)) != len(selected)
        or not set(selected) <= choices.keys()
    ):
        raise ValueError("Choose actual, known relatives who still live in your Clan.")
    if not selected and not escorts:
        row["family"] = dict(
            selected=[], answers={}, permissions={}, tick=allegiance.tick(game)
        )
        row.pop("family_admission", None)
        allegiance._write(actor, state)
        return deepcopy(row["family"])
    selected = sorted(set(selected) | {cat.ID for cat in escorts})
    # A kit asking to leave is already in the party. Other parents still
    # need to have their say even though the kit isn't on the invite list.
    dependents = [i for i in selected if choices[i]["kind"] == "dependent kit"]
    if actor.moons < 6:
        dependents.append(actor.ID)
    guardians = {
        i
        for identifier in dependents
        for i in parents(owner.all_cats[identifier], actor) - {actor.ID}
        if i in owner.all_cats
        and current_group(owner.all_cats[i], game.clan) == row["origin"]
        and rank(owner.all_cats[i]) != "leader"
    }
    adults = [
        owner.all_cats[i]
        for i in sorted(set(selected) | guardians)
        if owner.all_cats[i].moons >= 6
    ]
    kits = [owner.all_cats[i] for i in selected if owner.all_cats[i].moons < 6]
    people = [actor, *adults, *kits]
    if period not in ("dawn", "daytime", "dusk", "night"):
        raise ValueError("Choose a current time for the family discussion.")
    if reason := time_error(actor, people, row, owner, game, period):
        raise ValueError(reason)
    ruler = owner.all_cats[row["secret_refuge"]["ruler"]]
    inform = allegiance.feature(game, "echoes-and-embers.refuge-family-disclose")
    if adults and inform is None:
        raise ValueError("The private family conversation is unavailable.")
    with allegiance._request_transaction(game, [*people, ruler], rng=rng):
        if adults:
            receipt = inform(actor, adults, deepcopy(row["secret_refuge"]))
            if receipt != dict(
                speaker=actor.ID,
                listeners=[cat.ID for cat in adults],
                occupation=row["secret_refuge"]["occupation"],
            ):
                raise ValueError(
                    "The private family conversation returned an invalid account."
                )
        answers = {}
        permissions = {}
        lines = []
        changes = {actor.ID: dict(relationships={})}
        cache = history_beginning(actor).setdefault(ANSWERS, {})
        for identifier in selected:
            cat = owner.all_cats[identifier]
            if choices[identifier]["kind"] == "dependent kit":
                continue
            first = answer_key(row, identifier) not in cache
            answer = reply(actor, cat, row, rng)
            cache[answer_key(row, identifier)] = deepcopy(answer)
            answers[identifier] = answer
            line = str(cat.name) + (
                " agrees to leave with " + str(actor.name) + "."
                if answer["agreed"]
                else " chooses to remain in the Clan."
            )
            lines.append(line)
            deltas = {"trust": 1} if first and answer["agreed"] else {}
            changes[actor.ID]["relationships"][cat.ID] = allegiance._bond(
                actor, cat, line, deltas
            )
            changes[cat.ID] = dict(
                relationships={actor.ID: allegiance._bond(cat, actor, line, deltas)}
            )
        for identifier in dependents:
            for parent in parents(owner.all_cats[identifier], actor) - {actor.ID}:
                if parent not in guardians or answers.get(parent, {}).get("agreed"):
                    continue
                answer = reply(
                    actor, owner.all_cats[parent], row, rng, child=identifier
                )
                cache[answer_key(row, parent, child=identifier)] = deepcopy(answer)
                permissions.setdefault(identifier, {})[parent] = answer
                lines.append(
                    str(owner.all_cats[parent].name)
                    + (
                        " agrees to let "
                        if answer["agreed"]
                        else " does not agree to let "
                    )
                    + str(owner.all_cats[identifier].name)
                    + " travel with "
                    + str(escorts[0].name if identifier == actor.ID else actor.name)
                    + "."
                )
        row["family"] = dict(
            selected=sorted(selected),
            answers=answers,
            permissions=permissions,
            tick=allegiance.tick(game),
        )
        proposed = {cat.ID for cat in selected_party(actor, row, owner, game)}
        if set(row.get("family_admission", {}).get("proposed", ())) != proposed:
            row.pop("family_admission", None)
        when = period.replace("daytime", "day")
        text = (
            str(actor.name)
            + " speaks privately with family during "
            + when
            + " about seeking refuge. "
            if adults
            else str(actor.name)
            + " prepares the kits for a possible journey during "
            + when
            + ". "
        ) + " ".join(lines)
        if kits:
            text += (
                " Kits being considered for the journey: "
                + ", ".join(str(cat.name) for cat in kits)
                + "."
            )
        _book(actor, people, row, game, period, "discussion", text, changes)
        _event(
            actor,
            people,
            row,
            text,
            game,
            "family discussion",
            dict(tick=allegiance.tick(game), family=deepcopy(row["family"])),
        )
        allegiance._write(actor, state)
    return deepcopy(row["family"])


def review(game, owner, *, expected_clan, expected_tick, expected_revision, rng=random):
    from . import allegiance

    actor, state = allegiance._context(
        game, owner, expected_clan, expected_tick, expected_revision
    )
    row = state["application"]
    if row is None or row["status"] not in ("passed", "family_review"):
        raise ValueError(
            "Complete the receiving Clan task before asking for final group approval."
        )
    if reason := allegiance.eligibility(actor, row["destination"], owner, game):
        raise ValueError(reason)
    if reason := allegiance.refuge_error(actor, row, owner, game):
        raise ValueError(reason)
    party = selected_party(actor, row, owner, game)
    if reason := care_error(actor, row, party, owner, game):
        raise ValueError(reason)
    from .refuge_escort import party as escort_party

    leader = official(owner, game.clan, row["destination"], "leader")
    people = [actor, leader, *escort_party(actor, row["destination"], owner, game)]
    shelter = row["task"] == "shelter"
    if actor.not_working():
        if shelter:
            raise ValueError("Wait until you are well enough to travel with your parent.")
        raise ValueError(
            "Recover before travelling for this audience. Your completed task has been kept."
        )
    from .refuge_move import receiving_camp

    location, conditions = receiving_camp(row, leader, game)
    if leader.not_working():
        raise ValueError("Wait until the receiving leader can hear this request.")
    if reason := time_error(actor, people, row, owner, game, "dusk"):
        raise ValueError(reason)
    ruler = owner.all_cats[row["secret_refuge"]["ruler"]]
    with allegiance._request_transaction(game, [*people, ruler], rng=rng):
        row["leader"] = leader.ID
        row["private_request"] = allegiance.disclose_refuge(actor, leader, row, game)
        accepted = [actor.ID]
        refused = []
        for cat in party[1:]:
            relation = leader.relationships.get(cat.ID)
            (
                refused
                if min(getattr(relation, "trust", 0), getattr(relation, "like", 0))
                <= -40
                else accepted
            ).append(cat.ID)
        row["family_admission"] = dict(
            leader=leader.ID,
            occupation=row["secret_refuge"]["occupation"],
            proposed=[cat.ID for cat in party],
            accepted=accepted,
            refused=refused,
            tick=allegiance.tick(game),
            location=location,
            conditions=conditions,
        )
        text = (
            str(actor.name)
            + " travels to speak privately with "
            + str(leader.name)
            + " at dusk. "
        )
        if shelter:
            text = (
                f"At dusk, {actor.name} and {people[2].name} ask {leader.name} "
                "for shelter together. "
            )
            if refused:
                text += "The family stays together in their home Clan for now."
            else:
                text += f"{leader.name} offers the family a place in camp."
        else:
            text += (
                str(leader.name)
                + " honors the completed task and agrees to receive "
                + ", ".join(str(owner.all_cats[i].name) for i in accepted)
                + "."
            )
        if refused:
            text += (
                " "
                + str(leader.name)
                + " refuses to admit "
                + ", ".join(str(owner.all_cats[i].name) for i in refused)
                + "."
            )
        seen = (
            "admission|"
            + row["secret_refuge"]["occupation"]
            + "|"
            + row["destination"]
            + "|"
            + leader.ID
            + "|"
            + ",".join(sorted(accepted))
            + "|refused:"
            + ",".join(sorted(refused))
        )
        cache = history_beginning(actor).setdefault(ANSWERS, {})
        first = seen not in cache
        cache[seen] = dict(recorded=True)
        changes = {
            actor.ID: dict(
                relationships={
                    leader.ID: allegiance._bond(
                        actor,
                        leader,
                        text,
                        ({"trust": 1} if not refused else {"trust": -1})
                        if first
                        else {},
                    )
                }
            ),
            leader.ID: dict(
                relationships={
                    actor.ID: allegiance._bond(
                        leader, actor, text, {"respect": 1} if first else {}
                    )
                }
            ),
        }
        _book(actor, people, row, game, "dusk", "leader audience", text, changes)
        _event(
            actor,
            people,
            row,
            text,
            game,
            "family admission",
            dict(
                tick=allegiance.tick(game), admission=deepcopy(row["family_admission"])
            ),
        )
        allegiance._write(actor, state)
    return deepcopy(row["family_admission"])


def admitted_party(actor, row, owner, game):
    people = selected_party(actor, row, owner, game)
    if reason := care_error(actor, row, people, owner, game):
        raise ValueError(reason)
    admission = row.get("family_admission")
    if len(people) > 1:
        if (
            not isinstance(admission, dict)
            or admission.get("leader") != row["leader"]
            or admission.get("occupation") != row["secret_refuge"]["occupation"]
            or set(admission.get("proposed", ())) != {cat.ID for cat in people}
        ):
            raise ValueError(
                "Ask the receiving leader to approve this actual family group before leaving."
            )
        if (
            admission.get("refused") != []
            or admission.get("accepted") != [cat.ID for cat in people]
        ):
            raise ValueError(
                "The receiving leader has not accepted the whole family. Review the group before leaving."
            )
    return people


def appointments(cat, game, *, previous=False):
    from .allegiance import tick

    if isinstance(cat, str):
        owner = getattr(game, "cat_class", None)
        cat = owner.all_cats.get(cat) if owner is not None else None
    if cat is None:
        return []
    rows = (getattr(getattr(cat, "history", None), "beginning", None) or {}).get(
        TIMES, []
    )
    if not isinstance(rows, list):
        raise ValueError("The saved private family times need review.")
    for row in rows:
        if (
            not isinstance(row, dict)
            or row.get("refuge_family") is not True
            or row.get("period") not in ("dawn", "daytime", "dusk", "night")
            or row.get("status") != "completed"
            or type(row.get("tick")) is not int
            or not 0 <= row["tick"] <= tick(game)
            or not isinstance(row.get("participants"), list)
            or cat.ID not in row["participants"]
        ):
            raise ValueError("A saved private family conversation time needs review.")
    return [deepcopy(row) for row in rows if row["tick"] == tick(game) - int(previous)]

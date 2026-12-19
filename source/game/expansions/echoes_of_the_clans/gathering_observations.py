from copy import deepcopy
from hashlib import sha256
from wilder_worlds_core.services import history_beginning
from wilder_worlds_core.personal_knowledge import learn

KEY = "gathering_company_observations"


def witnesses(ids, player, game, identifiers, reports):

    result = {}
    for report in reports:
        if (
            not isinstance(report, dict)
            or not isinstance(report.get("id"), str)
            or report["id"] not in identifiers
            or report.get("flow_version") != 2
            or report.get("attended") is not True
            or report.get("mc_id") != player.ID
            or report.get("superseded")
            or report.get("phase") not in ("active", "farewell", "completed")
            or type(report.get("moon")) is not int
            or not 0 <= report["moon"] <= game.clan.age
        ):
            continue
        delegates = report.get("delegations", {})
        if not isinstance(delegates, dict):
            continue
        groups = {
            i: g
            for g, people in delegates.items()
            if isinstance(people, list)
            for i in people
            if isinstance(i, str)
        }
        if (
            player.ID not in groups
            or not all(i in groups for i in ids)
            or groups[ids[0]] == groups[ids[1]]
        ):
            continue
        notes = report.get("personal_observations", [])
        if not isinstance(notes, list) or not any(
            isinstance(note, dict)
            and note.get("observer") == player.ID
            and note.get("certainty") == "observed_company"
            and isinstance(note.get("ids"), list)
            and len(note["ids"]) == 2
            and all(isinstance(i, str) for i in note["ids"])
            and set(note["ids"]) == set(ids)
            for note in notes
        ):
            continue
        result[report["id"]] = report["moon"]
    return result


def perspective(actor, owner, groups):

    from wilder_worlds_core.parentage_visibility import display_blood

    parents = {}
    ancestors = {}

    def family(cat):
        if cat.ID not in parents:
            parents[cat.ID] = set(display_blood(cat, actor)) | set(
                getattr(cat, "adoptive_parents", ()) or ()
            )
        return parents[cat.ID]

    def older(cat):
        if cat.ID not in ancestors:
            ancestors[cat.ID] = {
                i
                for parent in family(cat)
                if parent in owner.all_cats
                for i in family(owner.all_cats[parent])
            }
        return ancestors[cat.ID]

    def known_family(cat):
        a, b = family(actor), family(cat)
        if actor.ID in b or cat.ID in a or a & b:
            return True
        ga, gb = older(actor), older(cat)
        return bool(actor.ID in gb or cat.ID in ga or a & gb or b & ga or ga & gb)

    def rank(cat):
        edge = actor.relationships.get(cat.ID)
        strength = max(
            (
                abs(getattr(edge, key, 0))
                for key in ("like", "trust", "respect", "comfort", "romance")
            ),
            default=0,
        )
        if cat.ID in actor.mate:
            tier = 0
        elif known_family(cat):
            tier = 1
        elif (
            str(actor.mentor) == cat.ID
            or str(cat.mentor) == actor.ID
            or cat.ID in (getattr(actor, "former_mentor", ()) or ())
            or actor.ID in (getattr(cat, "former_mentor", ()) or ())
        ):
            tier = 2
        elif strength >= 40:
            tier = 3
        elif groups.get(cat.ID) == groups.get(actor.ID):
            tier = 4
        elif edge is not None:
            tier = 5
        else:
            tier = 6
        return tier, -strength

    return rank


def noticed(owner, game, report, positions, memory, reports):
    actor = game.clan.your_cat
    groups = {
        row["id"]: group for group, rows in report["attendance"].items() for row in rows
    }
    importance = perspective(actor, owner, groups)
    ranks = {}
    candidates = []
    included = set()
    for ids in report.get("seating_connections", []):
        if (
            not isinstance(ids, list)
            or len(ids) != 2
            or any(not isinstance(i, str) for i in ids)
            or len(set(ids)) != 2
        ):
            continue
        key = "|".join(sorted(ids))
        people = [owner.all_cats.get(i) for i in ids]
        if (
            key in included
            or any(cat is None or cat is actor for cat in people)
            or any(i not in groups for i in ids)
            or groups[ids[0]] == groups[ids[1]]
        ):
            continue
        a, b = (positions.get(i) for i in ids)
        if a is None or b is None:
            continue
        distance = (a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2
        if distance > 32**2:
            continue
        included.add(key)
        for cat in people:
            if cat.ID not in ranks:
                ranks[cat.ID] = importance(cat)
        people.sort(key=lambda cat: (ranks[cat.ID], cat.ID))
        prior = witnesses(ids, actor, game, memory.get(key, []), reports)
        visits = len(
            {moon for identifier, moon in prior.items() if identifier != report["id"]}
        )
        tie = sha256((report["id"] + "|" + key).encode("utf-8")).digest()
        candidates.append(
            dict(
                ids=[cat.ID for cat in people],
                key=key,
                visits=len({*prior.values(), report["moon"]}),
                order=(
                    ranks[people[0].ID][0],
                    -visits,
                    ranks[people[0].ID][1],
                    distance,
                    tie,
                ),
            )
        )
    ordered = sorted(candidates, key=lambda row: row["order"])
    selected = []
    focal = set()
    for row in ordered:
        if row["ids"][0] in focal:
            continue
        selected.append(row)
        focal.add(row["ids"][0])
        if len(selected) == 3:
            break
    if len(selected) < 3:
        selected.extend(row for row in ordered if row not in selected)
    return selected[:3]


def keeps_distance(first, second, game, report):

    traits = {str(cat.personality.trait).lower() for cat in (first, second)}
    if traits & {"sneaky", "careful", "methodical", "disciplined"}:
        chance = 0.1
    elif traits & {"reserved", "cold", "strict", "insecure"}:
        chance = 0.3
    elif traits & {"oblivious", "flamboyant", "shameless", "spontaneous"}:
        chance = 0.8
    else:
        chance = 0.6
    ids = "|".join(sorted((first.ID, second.ID)))
    seed = f"{game.clan.name}|{report['id']}|{report['moon']}|{ids}|company"
    draw = int.from_bytes(sha256(seed.encode("utf-8")).digest()[:8], "big") / 2**64
    return draw >= chance


def connections(owner, game, report):
    lookup = getattr(owner, "all_cats", None) or {
        cat.ID: cat for cat in owner.all_cats_list
    }
    attending = {
        row["id"]: str(group)
        for group, rows in report["attendance"].items()
        for row in rows
    }
    people = {i: lookup[i] for i in attending if i in lookup}
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    hidden = (
        runtime.get("interwoven-fates.private-pair")
        if "interwoven-fates.private-pair" in getattr(runtime, "capabilities", {})
        else None
    )
    result = []

    for identifier, first in sorted(people.items()):
        for other in sorted(first.relationships.keys() & people.keys()):
            if (
                other <= identifier
                or other not in people
                or attending[identifier] == attending[other]
            ):
                continue
            edge = first.relationships[other]
            second = people[other]
            reverse = second.relationships.get(identifier)
            if not all(
                bond is not None
                and max(
                    bond.like,
                    bond.trust,
                    getattr(bond, "comfort", 0),
                    getattr(bond, "romance", 0),
                )
                >= 40
                for bond in (edge, reverse)
            ):
                continue
            if (
                hidden is not None
                and hidden(first, second)
                and keeps_distance(first, second, game, report)
            ):
                continue
            result.append([first.ID, second.ID])
    return result


def observe(owner, game, report):
    from integration.quarter_moon.acute_boundary import world_lock

    if getattr(game, "_ww_weekly_turn_processing", False):
        return []
    with world_lock(game):
        if getattr(game, "_ww_weekly_turn_processing", False):
            return []
        return _observe(owner, game, report)


def _observe(owner, game, report):
    actor = game.clan.your_cat
    if (
        not report.get("attended")
        or report.get("mc_id", actor.ID) != actor.ID
        or report.get("phase") not in ("active", "farewell", "completed")
        or actor.ID not in [i for ids in report["delegations"].values() for i in ids]
    ):
        return []
    if "personal_observations" in report:
        return report["personal_observations"]
    from wilder_worlds_core.object_graph import Graph
    import random

    graph = Graph()
    graph.object(actor.history)
    graph.visit(report)
    stream = random.getstate()
    try:
        return _record(owner, game, report, actor)
    except BaseException:
        graph.restore()
        random.setstate(stream)
        raise


def remember_conversations(actor, game, reports, current):

    from .feed_attendance import attendance
    from wilder_worlds_core import remembrance

    cue = remembrance.context("gathering", "interaction")
    for earlier in reports:
        if (
            earlier is current
            or not isinstance(earlier, dict)
            or earlier.get("flow_version") != 2
            or earlier.get("attended") is not True
            or earlier.get("mc_id") != actor.ID
            or earlier.get("selection_committed") is not True
            or earlier.get("resolved") is not True
            or earlier.get("phase") != "completed"
            or not isinstance(earlier.get("id"), str)
            or not earlier["id"]
            or type(earlier.get("created_tick")) is not int
            or not 0 <= earlier["created_tick"] < current["created_tick"]
            or type(earlier.get("moon")) is not int
            or earlier["created_tick"] // 4 != earlier["moon"]
        ):
            continue
        try:
            roster = attendance(earlier)
        except ValueError:
            continue
        names = {row["id"]: row["name"] for rows in roster.values() for row in rows}
        if actor.ID not in names:
            continue
        conversations = []
        ids = earlier.get("response_ids")
        if (
            earlier.get("response_action") in ("listen", "speak", "mediate")
            and isinstance(earlier.get("outcome"), str)
            and earlier["outcome"]
        ):
            conversations.append(("response", ids))
        social = earlier.get("social", ())
        if isinstance(social, list):
            for index, row in enumerate(social):
                if (
                    isinstance(row, dict)
                    and isinstance(row.get("text"), str)
                    and row["text"]
                    and isinstance(row.get("topic"), str)
                    and row["topic"]
                    and isinstance(row.get("changes"), list)
                    and len(row["changes"]) == 2
                    and all(isinstance(change, dict) for change in row["changes"])
                    and isinstance(row.get("ids"), list)
                    and len(row["ids"]) == 2
                ):
                    conversations.append(("social:" + str(index), row["ids"]))
        for label, ids in conversations:
            if (
                not isinstance(ids, list)
                or len(ids) < 2
                or actor.ID not in ids
                or any(not isinstance(i, str) or i not in names for i in ids)
                or len(set(ids)) != len(ids)
            ):
                continue
            state = remembrance.book(actor, True)
            if state is None:
                return
            memories = state["moments"].setdefault(cue, {})
            if not isinstance(memories, dict):
                continue
            source = "gathering-conversation|" + earlier["id"] + "|" + label
            if source not in memories:
                memories[source] = dict(
                    tick=earlier["created_tick"],
                    source=source,
                    companions={i: names[i] for i in ids if i != actor.ID},
                )


def remember_observed_company(owner, game, report, reports, notes):

    from wilder_worlds_core import remembrance

    actor = game.clan.your_cat
    if (
        not notes
        or report.get("mc_id") != actor.ID
        or report.get("selection_committed") is not True
        or type(report.get("created_tick")) is not int
        or report["created_tick"] != remembrance.tick(game)
    ):
        return
    note = notes[0]
    people = tuple(owner.all_cats[i] for i in note["ids"])
    remember_conversations(actor, game, reports, report)
    from html import unescape

    source = "gathering-observed-company|" + report["id"]
    line = remembrance.witnessed_moment(
        actor,
        owner,
        game,
        remembrance.context("gathering", "interaction"),
        source,
        people,
        observers=(actor,),
    )
    if line:
        note["remembrance"] = unescape(line)


def _record(owner, game, report, actor):
    from .island import layout

    positions = layout(report)["placements"]
    book = history_beginning(actor)
    memory = book.get(KEY, {})
    state = book.get("brook_gatherings", {})
    reports = state.get("reports", []) if isinstance(state, dict) else None
    if (
        not isinstance(memory, dict)
        or any(
            not isinstance(key, str)
            or not isinstance(ids, list)
            or any(not isinstance(i, str) for i in ids)
            for key, ids in memory.items()
        )
        or not isinstance(reports, list)
    ):
        raise ValueError(
            "Your Gathering company memories need review; the original records are preserved."
        )
    memory = deepcopy(memory)
    notes = []
    for candidate in noticed(owner, game, report, positions, memory, reports):
        ids = candidate["ids"]
        key = candidate["key"]
        first, second = (owner.all_cats.get(i) for i in ids)
        seen = memory.setdefault(key, [])
        if report["id"] not in seen:
            seen.append(report["id"])
        text = (
            f"{first.name} and {second.name} have chosen places near each other again. You wonder how well they know one another."
            if candidate["visits"] >= 2
            else f"{first.name} and {second.name} have settled near each other despite coming from different Clans."
        )
        notes.append(
            dict(
                ids=list(ids),
                text=text,
                certainty="observed_company",
                visits=candidate["visits"],
                observer=actor.ID,
            )
        )
        if candidate["visits"] >= 2:
            from wilder_worlds_core.personal_knowledge import KEY as KNOWLEDGE

            source = "gathering-company|" + report["id"] + "|" + key
            details = dict(
                text=text,
                ids=list(ids),
                observer=actor.ID,
                certainty="suspicion",
                knowledge_note=dict(schema=1, kind="significant_witness"),
            )
            changed = learn(
                actor, list(ids), report["moon"], source, details, preserve_history=True
            )
            if not changed:
                known = book.get(KNOWLEDGE, {})
                if (
                    not isinstance(known, dict)
                    or not isinstance(known.get("known"), dict)
                    or not all(
                        isinstance(known["known"].get(i), dict)
                        and isinstance(known["known"][i].get("sources"), dict)
                        and known["known"][i]["sources"].get(source) == details
                        for i in ids
                    )
                ):
                    raise ValueError(
                        "The witnessed company could not be remembered; your original records are preserved."
                    )
    book[KEY] = memory
    remember_observed_company(owner, game, report, reports, notes)
    report["personal_observations"] = notes
    return notes

from copy import deepcopy

from . import kit_care

KINDS = frozenset(("shared_care", "apprentice_plans"))


def names(value, identifiers):
    return (
        isinstance(value, dict)
        and set(value) == set(identifiers)
        and all(isinstance(label, str) and bool(label) for label in value.values())
    )


def valid(source):
    proof = source["proof"]
    people = source["companions"]
    actor = source["actor"]
    if source["kind"] == "shared_care":
        if (
            set(proof) != {"care", "others", "names"}
            or not 2 <= len(people) <= 3
            or not isinstance(proof["others"], dict)
            or set(proof["others"]) != set(people[1:])
            or not names(proof["names"], [actor, *people])
        ):
            return False
        for row in [proof["care"], *proof["others"].values()]:
            if (
                not isinstance(row, dict)
                or set(row) != {"tick", "age", "group", "carer", "kind"}
                or row.get("tick") != source["tick"]
                or row.get("group") != source["group"]
                or row.get("carer") != people[0]
                or row.get("kind") not in ("family", "nursery")
                or type(row.get("age")) is not int
                or not 0 <= row["age"] < 12
            ):
                return False
        return True
    if source["kind"] != "apprentice_plans":
        return False
    fields = {"assignment", "teacher", "learner", "names", "explanation", "voice"}
    if set(proof) not in (fields, fields | {"conversation"}):
        return False
    if "conversation" in proof:
        conversation = proof["conversation"]
        if (
            not isinstance(conversation, dict)
            or set(conversation) != {"purpose", "openness"}
            or conversation["purpose"] not in ("lesson", "progress_check")
            or conversation["openness"] not in ("guarded", "confiding")
        ):
            return False
    if (
        people != [proof["teacher"], proof["learner"]]
        or len(set(people)) != 2
        or not names(proof["names"], [actor, *people])
        or not isinstance(proof["explanation"], str)
        or not proof["explanation"]
        or proof["voice"] not in ("quiet", "eager", "matter_of_fact")
    ):
        return False
    row = proof["assignment"]
    return (
        isinstance(row, dict)
        and set(row)
        == {
            "id",
            "revision",
            "tick",
            "group",
            "kind",
            "focus",
            "period",
            "leader",
            "participants",
            "mentors",
            "status",
        }
        and isinstance(row["id"], str)
        and bool(row["id"])
        and type(row["revision"]) is int
        and row["revision"] >= 0
        and row["tick"] == source["tick"]
        and row["group"] == source["group"]
        and row["kind"] in ("hunting", "training")
        and row["period"] in ("dawn", "daytime", "dusk", "night")
        and isinstance(row["focus"], str)
        and bool(row["focus"])
        and row["status"] == "planned"
        and row["leader"] == proof["teacher"]
        and isinstance(row["participants"], list)
        and all(isinstance(i, str) and bool(i) for i in row["participants"])
        and len(row["participants"]) == len(set(row["participants"]))
        and set(people) <= set(row["participants"])
        and actor not in row["participants"]
        and isinstance(row["mentors"], dict)
        and row["mentors"].get(proof["learner"]) == proof["teacher"]
    )


def shared_care(base, owner, game):
    from .childhood import available, young
    from .childhood_context import proposal, family_for
    from .childhood_context_scenes import shared_care as scene

    actor = game.clan.your_cat
    if base["age"] >= 12 or base["group"] is None or actor.not_working():
        return None
    weeks = kit_care.read(actor)
    if not weeks or weeks[-1]["tick"] != base["tick"]:
        return None
    current = weeks[-1]
    _, carer = kit_care.feeding_carer(actor, list(owner.all_cats.values()), game=game, direct_only=True)
    if carer is None or not available(carer, actor, owner, game):
        return None
    family = family_for(actor)
    siblings = set(family[1]["members"]) if family is not None else set()
    other_care = {}
    for cat in sorted(owner.all_cats.values(), key=lambda cat: cat.ID):
        if (
            cat.ID in siblings
            or cat is actor
            or cat is carer
            or not young(cat)
            or not 0 <= kit_care.age(cat) < 12
            or cat.not_working()
            or not available(cat, actor, owner, game)
        ):
            continue
        rows = kit_care.read(cat)
        if not rows or rows[-1]["tick"] != base["tick"]:
            continue
        latest = rows[-1]
        if (
            latest["carer"] != carer.ID
            or latest["group"] != base["group"]
            or latest["age"] != kit_care.age(cat)
            or latest["kind"] not in ("family", "nursery")
        ):
            continue
        other_care[cat.ID] = deepcopy(latest)
        if len(other_care) == 2:
            break
    if not other_care:
        return None
    people = [carer, *[owner.all_cats[i] for i in other_care]]
    proof = dict(
        care=deepcopy(current),
        others=other_care,
        names={cat.ID: str(cat.name) for cat in [actor, *people]},
    )
    return proposal(
        base,
        scene(base["age"], str(carer.name), [str(cat.name) for cat in people[1:]]),
        people,
        proof,
        "shared_care",
        owner,
        game,
    )


def apprentice_plans(base, owner, game):
    from .childhood import available, require
    from .childhood_context import proposal
    from .childhood_context_scenes import apprentice_plans as scene

    actor = game.clan.your_cat
    if base["age"] < 12 or actor.not_working() or base["group"] is None:
        return None
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path.nursery-lessons"
    if key not in getattr(runtime, "capabilities", {}):
        return None
    try:
        options = runtime.get(key)(game)
    except ValueError:
        require(
            False,
            "The planned lessons changed. Reopen Nursery life for the current company.",
        )
    require(
        isinstance(options, list),
        "The nursery lesson invitations need review. Their original records were preserved.",
    )
    for proof in options:
        require(
            isinstance(proof, dict)
            and isinstance(proof.get("teacher"), str)
            and isinstance(proof.get("learner"), str),
            "A nursery lesson lost its named participants.",
        )
        teacher, pupil = (
            owner.all_cats.get(proof[key]) for key in ("teacher", "learner")
        )
        if (
            teacher is None
            or pupil is None
            or not available(teacher, actor, owner, game)
            or not available(pupil, actor, owner, game)
        ):
            continue
        proof = deepcopy(proof)
        proof["names"][actor.ID] = str(actor.name)
        require(
            valid(
                dict(
                    kind="apprentice_plans",
                    proof=proof,
                    companions=[teacher.ID, pupil.ID],
                    actor=actor.ID,
                    tick=base["tick"],
                    group=base["group"],
                )
            ),
            "The nursery lesson no longer matches its assigned group.",
        )
        return proposal(
            base, scene(proof), [teacher, pupil], proof, "apprentice_plans", owner, game
        )
    return None

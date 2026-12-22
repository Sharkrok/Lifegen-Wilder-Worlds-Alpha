from copy import deepcopy

from . import hunting_log

KIND = "returning_hunters"
TRAIL = "patrol_trail"


def valid(source):
    proof = source["proof"]
    trail_scene = source["kind"] == TRAIL
    fields = {"catch", "carer"} if trail_scene else {"catch", "speaker", "names"}
    if (
        not isinstance(source["group"], str)
        or not source["group"]
        or set(proof) != fields
        or source["companions"] != [proof["carer" if trail_scene else "speaker"]]
    ):
        return False
    row = proof["catch"]
    if not isinstance(row, dict):
        return False
    try:
        hunting_log.validate(
            dict(schema=1, sequence=row.get("id"), records=[row]), source["tick"]
        )
    except (ValueError, TypeError):
        return False
    if not 0 <= source["tick"] - row["tick"] <= 1 or source["actor"] in row["cats"]:
        return False
    if trail_scene:
        return True
    identifiers = [source["actor"], *row["cats"]]
    return (
        proof["speaker"] in row["cats"]
        and isinstance(proof["names"], dict)
        and set(proof["names"]) == set(identifiers)
        and all(isinstance(name, str) and name for name in proof["names"].values())
    )


def opportunity(base, owner, game):
    from dialogue.voices import disposition
    from .affectionate_gifts import public_parents
    from .childhood import available, present, read
    from .childhood_context import proposal
    from .childhood_context_scenes import returning_hunters
    from .hearing_jurisdiction import current_group
    from .services import rank

    actor = game.clan.your_cat
    if (
        not 12 <= base["age"] < 24
        or base["group"] is None
        or actor.not_working()
        or not present(actor, owner, game)
    ):
        return None
    store = hunting_log.key(game)
    rows = hunting_log.read(game.clan, base["tick"])["records"]
    parents = public_parents(actor)
    discussed = {
        entry["source"]["proof"]["catch"]["id"]
        for entry in read(actor)["moments"]
        if entry.get("source", {}).get("kind") == KIND
    }
    for row in reversed(rows):
        if (row["store"] != store or row["id"] in discussed or actor.ID in row["cats"]
                or not 0 <= base["tick"] - row["tick"] <= 1):
            continue

        party = [owner.all_cats.get(identifier) for identifier in row["cats"]]
        if any(
            cat is None or cat.faded or current_group(cat, game.clan) != base["group"]
            for cat in party
        ):
            continue
        speakers = [
            cat
            for cat in party
            if cat.moons >= 6
            and rank(cat) not in ("newborn", "kitten")
            and available(cat, actor, owner, game)
        ]
        speakers.sort(key=lambda cat: (
            disposition(cat, actor) in ("guarded", "hostile"),
            cat.ID not in parents,
            disposition(cat, actor) not in ("close", "devoted"),
            cat is not party[0], cat.ID,
        ))
        if not speakers:
            continue
        speaker = speakers[0]
        proof = dict(
            catch=deepcopy(row),
            speaker=speaker.ID,
            names={cat.ID: str(cat.name) for cat in [actor, *party]},
        )
        return proposal(
            base, returning_hunters(proof, speaker, actor, parent=speaker.ID in parents),
            [speaker], proof, KIND, owner, game
        )
    return None


def trail(base, returned, owner, game):
    from .childhood import available, read
    from .childhood_context import proposal
    from .childhood_context_scenes import patrol_trail
    from .kit_care import read as care_history

    actor = game.clan.your_cat
    if any(row["scene"] == TRAIL and base["tick"] - row["tick"] < 4
           for row in read(actor)["moments"]):
        return None
    # Older kits have weaned. Look up who actually cared for them, including
    # foster families, and check that the adult is still here this week.
    carers = [row["carer"] for row in reversed(care_history(actor))
              if row["carer"] and row["group"] == base["group"] and row["tick"] <= base["tick"]]
    for identifier in dict.fromkeys([*carers, *actor.get_parents()]):
        carer = owner.all_cats.get(identifier)
        if carer is None or carer.moons < 12 or not available(carer, actor, owner, game):
            continue
        proof = dict(catch=returned["source"]["proof"]["catch"], carer=identifier)
        return proposal(base, patrol_trail(str(carer.name)), [carer], proof, TRAIL, owner, game)
    return None

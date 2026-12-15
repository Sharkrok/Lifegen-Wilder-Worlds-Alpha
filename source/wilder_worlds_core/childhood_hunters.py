from copy import deepcopy

from . import hunting_log

KIND = "returning_hunters"


def valid(source):
    proof = source["proof"]
    if (
        not isinstance(source["group"], str)
        or not source["group"]
        or set(proof) != {"catch", "speaker", "names"}
        or source["companions"] != [proof["speaker"]]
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
    identifiers = [source["actor"], *row["cats"]]
    return (
        0 <= source["tick"] - row["tick"] <= 1
        and proof["speaker"] in row["cats"]
        and source["actor"] not in row["cats"]
        and isinstance(proof["names"], dict)
        and set(proof["names"]) == set(identifiers)
        and all(isinstance(name, str) and name for name in proof["names"].values())
    )


def opportunity(base, owner, game):
    from .childhood import available, present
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
    for row in reversed(rows):
        if row["store"] != store or not 0 <= base["tick"] - row["tick"] <= 1:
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
        speakers.sort(key=lambda cat: (cat is not party[0], cat.ID))
        if not speakers:
            continue
        speaker = speakers[0]
        proof = dict(
            catch=deepcopy(row),
            speaker=speaker.ID,
            names={cat.ID: str(cat.name) for cat in [actor, *party]},
        )
        return proposal(
            base, returning_hunters(proof), [speaker], proof, KIND, owner, game
        )
    return None

from copy import deepcopy
import logging
import random
from . import cross_clan_records as records, joining_requests, joining_trials
from .joining_transaction import atomic

KEY = "ww_npc_request"


def read(pair, moon):
    if type(moon) is not int or moon < 0:
        raise ValueError("Invalid NPC request moon")
    if KEY not in pair:
        return None
    saved = pair[KEY]
    if (
        not isinstance(saved, dict)
        or set(saved) != {"schema", "moon", "destination"}
        or type(saved["schema"]) is not int
        or saved["schema"] != 1
        or type(saved["moon"]) is not int
        or not 0 <= saved["moon"] <= moon
        or saved["destination"] is not None
        and (
            not isinstance(saved["destination"], str)
            or saved["destination"] not in pair["groups"]
        )
    ):
        raise ValueError("Saved NPC request decision needs review")
    return saved


def decision(pair, moon, groups, rng):

    saved = read(pair, moon)
    if saved is not None and saved["moon"] == moon:
        return deepcopy(saved)
    if (
        not isinstance(groups, list)
        or len(groups) != 2
        or any(not isinstance(group, str) for group in groups)
        or set(groups) != set(pair["groups"])
    ):
        raise ValueError("NPC request groups changed")
    destination = None
    if joining_trials._draw(rng) < 0.12:
        destination = rng.choice(groups)
        if destination not in groups:
            raise ValueError("Invalid NPC request destination draw")
    return dict(schema=1, moon=moon, destination=destination)


def eligible(pair, first, second, player):
    if (
        player is first
        or player is second
        or pair["stage"] != "secret_mates"
        or not pair["revealed"]
        or pair.get("stay_separate")
        or pair.get("trials") is not None
    ):
        return False
    if any(
        cat.dead
        or cat.faded
        or cat.status.is_outsider
        or cat.moons < 12
        or (cat.history.beginning or {}).get("brook_soul_lost")
        for cat in (first, second)
    ):
        return False
    if str(first.status.group_ID) == str(second.status.group_ID):
        return False
    return first.is_potential_mate(
        second, for_love_interest=True
    ) and second.is_potential_mate(first, for_love_interest=True)


def advance(game, *, rng=random):

    from scripts.cat.cats import Cat
    from .native import available, tick

    if not available(game):
        return []
    seen = set()
    results = []
    for holder in tuple(Cat.all_cats.values()):
        try:
            rows = tuple(records.mapping(holder).items())
        except ValueError as exc:
            logging.getLogger(__name__).warning("NPC request history retained: %s", exc)
            continue
        for key, row in rows:
            if key in seen:
                continue
            seen.add(key)
            try:
                if not isinstance(row, dict) or not isinstance(row.get("cats"), list):
                    raise ValueError("Unsupported NPC request participants")
                ids = row["cats"]
                if len(ids) != 2 or any(not isinstance(value, str) for value in ids):
                    raise ValueError("Unsupported NPC request identities")
                cats = [Cat.all_cats.get(value) for value in ids]
                if any(cat is None for cat in cats):
                    continue
                if records.pair_key(*cats) != key:
                    raise ValueError("NPC request pair key changed")
                pair = records.find(*cats)
                if not eligible(pair, *cats, game.clan.your_cat):
                    continue
                with atomic(game, cats, rng=rng):
                    chosen = decision(
                        pair,
                        game.clan.age,
                        [str(cat.status.group_ID) for cat in cats],
                        rng,
                    )
                    if pair.get(KEY) != chosen:
                        pair[KEY] = chosen
                        pair = records.store(
                            pair, *cats, expected_revision=pair.get("revision", 0)
                        )
                if chosen["destination"] is None:
                    continue
                result = joining_requests.request_npc(
                    game,
                    *cats,
                    chosen["destination"],
                    expected_clan=game.clan,
                    expected_tick=tick(game),
                    expected_revision=pair["revision"],
                    rng=rng,
                )
                results.append(
                    dict(
                        pair=key,
                        destination=chosen["destination"],
                        status=result["status"],
                    )
                )
            except (ValueError, TypeError, KeyError) as exc:
                logging.getLogger(__name__).warning(
                    "NPC joining request paused with decision retained: %s", exc
                )
    return results

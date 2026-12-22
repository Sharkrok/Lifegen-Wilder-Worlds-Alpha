import logging, random
from . import cross_clan_records as records
from .joining_trials import _draw

KEY = "ww_cross_births"
REQUEST_STATES = frozenset(
    ("skipped", "no_request", "pending", "requested", "unavailable")
)


def later_custody_needed(pair, receipt):

    from .birth_custody import already_checked

    return (
        pair["revealed"]
        and receipt.get("custody", {}).get("status") == "hidden"
        and "later_custody" not in receipt
        and not already_checked(pair, receipt.get("kit_ids", ()))
    )


def settle_later_custody(
    pair, mother, father, kits, groups, owner, game, rng, *, previous=None
):

    from .birth_custody import apply as custody

    young = [kit for kit in kits if not kit.dead and kit.moons < 6]
    if not young:
        return pair, dict(schema=1, status="no_young_kits", **groups)
    return custody(
        pair, mother, father, young, groups, owner, game, rng, previous=previous
    )


def review_request(value):
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "status", "destination"}
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or value["status"] not in REQUEST_STATES
    ):
        raise ValueError("Unsupported saved postbirth request")
    target = value["destination"]
    if value["status"] in ("pending", "requested", "unavailable"):
        if not isinstance(target, str) or not target:
            raise ValueError("Unsupported postbirth destination")
    elif target is not None:
        raise ValueError("An unchosen postbirth request has a destination")


def request_decision(pair, mother, father, kits, player, destination, rng):
    eligible = (
        any(not kit.dead for kit in kits)
        and player is not mother
        and player is not father
        and pair["stage"] == "secret_mates"
        and not pair.get("stay_separate")
        and pair.get("trials") is None
        and not any(
            cat.dead or cat.faded or cat.status.is_outsider for cat in (mother, father)
        )
        and str(mother.status.group_ID) != str(father.status.group_ID)
    )
    status = (
        ("pending" if _draw(rng) < 0.30 else "no_request") if eligible else "skipped"
    )
    return dict(
        schema=1,
        status=status,
        destination=destination if status == "pending" else None,
    )


def process(game, mother, father, key, owner, rng):

    from .cross_clan_births import review_receipts
    from .birth_custody import apply as custody, _leader
    from . import joining_requests
    from .native import tick

    if not getattr(game, "_ww_birth_transaction", False):
        raise ValueError("Postbirth work requires a family transaction")
    pair = records.find(mother, father)
    review_receipts(pair, game.clan.age, owner.all_cats.get)
    receipt = pair[KEY][key]
    reopen = later_custody_needed(pair, receipt)
    if receipt["followup"] == "complete" and not reopen:
        return dict(status="complete", pair=pair)
    if receipt.get("checked_moon") == game.clan.age:
        return dict(status="already_checked", pair=pair)
    if "custody" not in receipt:
        return dict(status="legacy_birth_needs_review", pair=pair)
    kits = [owner.all_cats.get(identifier) for identifier in receipt["kit_ids"]]
    if any(kit is None or kit.faded for kit in kits):
        return dict(status="family_unavailable", pair=pair)
    receipt["checked_moon"] = game.clan.age
    if reopen:
        receipt["followup"] = "pending"
        receipt.pop("resolved_moon", None)
    groups = {
        name: receipt["custody"][name] for name in ("mother_group", "father_group")
    }
    if receipt["custody"]["status"] == "awaiting_leaders":
        pair, receipt["custody"] = custody(
            pair,
            mother,
            father,
            kits,
            groups,
            owner,
            game,
            rng,
            previous=receipt["custody"],
        )
    if reopen:
        pair, receipt["later_custody"] = settle_later_custody(
            pair, mother, father, kits, groups, owner, game, rng
        )
        receipt["later_custody_moon"] = game.clan.age
    elif receipt.get("later_custody", {}).get("status") == "awaiting_leaders":
        pair, receipt["later_custody"] = settle_later_custody(
            pair,
            mother,
            father,
            kits,
            groups,
            owner,
            game,
            rng,
            previous=receipt["later_custody"],
        )
    if "request" not in receipt:
        receipt["request"] = request_decision(
            pair, mother, father, kits, game.clan.your_cat, groups["father_group"], rng
        )
    decision = receipt["request"]
    review_request(decision)
    pair = records.store(
        pair, mother, father, expected_revision=pair.get("revision", 0)
    )
    if decision["status"] == "pending":
        if (
            game.clan.your_cat is mother
            or game.clan.your_cat is father
            or pair.get("stay_separate")
            or pair.get("trials") is not None
            or mother.dead
            or father.dead
        ):
            decision["status"] = "unavailable"
        elif decision["destination"] not in joining_requests.destinations(
            pair, mother, father, game.clan.age
        ):
            decision["status"] = "unavailable"
        else:
            leader = _leader(decision["destination"], mother, owner, game, rng)
            if leader is not None:
                result = joining_requests.request_npc(
                    game,
                    mother,
                    father,
                    decision["destination"],
                    expected_clan=game.clan,
                    expected_tick=tick(game),
                    expected_revision=pair["revision"],
                    rng=rng,
                )
                if result["status"] == "requested":
                    decision["status"] = "requested"
                elif result["status"] != "leader_unavailable":
                    decision["status"] = "unavailable"
                pair = records.find(mother, father)

    receipt["request"] = decision
    pair[KEY][key] = receipt
    if (
        receipt["custody"]["status"] != "awaiting_leaders"
        and decision["status"] != "pending"
        and receipt.get("later_custody", {}).get("status") != "awaiting_leaders"
    ):
        receipt["followup"] = "complete"
        receipt["resolved_moon"] = game.clan.age
    pair = records.store(
        pair, mother, father, expected_revision=pair.get("revision", 0)
    )
    return dict(status=receipt["followup"], pair=pair)


def advance(game, *, rng=random):

    from scripts.cat.cats import Cat
    from scripts.events_module.relationship.pregnancy_events import Pregnancy_Events
    from .birth_transaction import birth
    from .native import available

    if not available(game):
        return []
    seen = set()
    results = []
    for holder in tuple(Cat.all_cats.values()):
        try:
            rows = tuple(records.mapping(holder).items())
        except (ValueError, TypeError):
            continue
        for pair_key, row in rows:
            if pair_key in seen:
                continue
            seen.add(pair_key)
            try:
                if not isinstance(row, dict) or not isinstance(row.get(KEY, {}), dict):
                    raise ValueError("Unsupported birth follow-up records")
                for key in tuple(row.get(KEY, {})):
                    ids = row.get("cats", [])
                    if not isinstance(ids, list) or len(ids) != 2:
                        raise ValueError("Unsupported birth family identities")
                    parents = [Cat.all_cats.get(identifier) for identifier in ids]
                    if any(parent is None or parent.faded for parent in parents):
                        continue
                    pair = records.find(*parents)
                    receipt = pair[KEY][key]
                    if receipt["followup"] == "complete" and not later_custody_needed(
                        pair, receipt
                    ):
                        continue
                    by_id = {parent.ID: parent for parent in parents}
                    with birth(Cat, game, Pregnancy_Events, rng):
                        result = process(
                            game,
                            by_id[receipt["mother_id"]],
                            by_id[receipt["father_id"]],
                            key,
                            Cat,
                            rng,
                        )
                    results.append(
                        dict(pair=pair_key, birth=key, status=result["status"])
                    )
            except (ValueError, TypeError, KeyError) as error:
                logging.getLogger(__name__).warning(
                    "Birth follow-up retained for review: %s", error
                )
    return results

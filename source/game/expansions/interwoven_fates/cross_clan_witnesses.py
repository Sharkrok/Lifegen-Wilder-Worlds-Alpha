from math import isfinite
from . import cross_clan_records as records

KEY = "brook_cross_witnesses"
BASE_KEYS = frozenset(
    ("moon", "witness_id", "chance", "trait_modifiers", "during_secret_meeting")
)
KNOWLEDGE_KEYS = BASE_KEYS | frozenset(
    (
        "cats",
        "pair_key",
        "relative_ids",
        "keep_secret_chance",
        "resolution",
        "decision_moon",
        "meeting_place",
    )
)


def risk(first, second):
    chance = 0.01
    modifiers = []
    for cat in (first, second):
        trait = str(cat.personality.trait).lower()
        extra = (
            0.025
            if trait == "oblivious"
            else 0.015
            if trait in ("spontaneous", "childish", "shameless", "flamboyant")
            else -0.0025
            if trait in ("careful", "methodical", "sneaky", "disciplined")
            else 0
        )
        chance += extra
        if extra:
            modifiers.append(dict(cat_id=cat.ID, trait=trait, risk_change=extra))
    return max(0.005, min(0.06, chance)), modifiers


def close_relative(first, second):
    for a, b in ((first, second), (second, first)):
        parents = {
            str(i)
            for i in (
                getattr(a, "parent1", None),
                getattr(a, "parent2", None),
                *getattr(a, "adoptive_parents", []),
            )
            if i not in (None, "")
        }
        other = {
            str(i)
            for i in (
                getattr(b, "parent1", None),
                getattr(b, "parent2", None),
                *getattr(b, "adoptive_parents", []),
            )
            if i not in (None, "")
        }
        if str(b.ID) in parents or parents & other:
            return True
        for method in ("is_parent", "is_sibling", "is_grandparent", "is_uncle_aunt"):
            if getattr(a, method, None) and getattr(a, method)(b):
                return True
    return False


def keep_chance(witness, first, second, relative_ids, relation):
    if relative_ids:
        return 0.95
    keep = (
        0.75
        if any(
            (bond := relation(witness, cat)) is not None and bond.like >= 60 and bond.trust >= 50
            for cat in (first, second)
        )
        else 0.35
    )
    if str(witness.personality.trait).lower() in ("strict", "righteous", "disciplined"):
        keep = min(keep, 0.20)
    return keep


def mapping(witness):
    beginning = witness.history.beginning
    if beginning is None:
        return {}
    if not isinstance(beginning, dict):
        raise ValueError("Saved witness history needs review")
    value = beginning.get(KEY, {})
    if not isinstance(value, dict):
        raise ValueError("Saved witness knowledge needs review")
    return value


def _number(value, low, high):
    if (
        type(value) not in (int, float)
        or not isfinite(value)
        or not low <= value <= high
    ):
        raise ValueError("Unsupported saved witness number")


def validate(knowledge, key, witness_id, moon):

    if not isinstance(knowledge, dict) or set(knowledge) - KNOWLEDGE_KEYS:
        raise ValueError("Unsupported witness knowledge schema")
    if (
        type(moon) is not int
        or moon < 0
        or not isinstance(key, str)
        or not isinstance(witness_id, str)
        or knowledge.get("pair_key") != key
        or knowledge.get("witness_id") != witness_id
    ):
        raise ValueError("Saved witness ownership changed")
    cats = knowledge.get("cats")
    if (
        not isinstance(cats, list)
        or len(cats) != 2
        or any(
            not isinstance(value, str) or not value or "|" in value for value in cats
        )
        or len(set(cats)) != 2
        or "|".join(sorted(cats)) != key
        or witness_id in cats
    ):
        raise ValueError("Unsupported witnessed pair identities")
    date = knowledge.get("moon")
    if (
        type(date) is not int
        or not 0 <= date <= moon
        or knowledge.get("during_secret_meeting") is not True
    ):
        raise ValueError("Unsupported saved discovery date")
    if "meeting_place" in knowledge:
        from wilder_worlds_core.hideaways import validate_meeting

        place = validate_meeting(knowledge["meeting_place"], cats)
        if place["moon"] != date:
            raise ValueError("The witnessed hideaway date changed")
    relatives = knowledge.get("relative_ids")
    if (
        not isinstance(relatives, list)
        or any(not isinstance(value, str) or value not in cats for value in relatives)
        or len(set(relatives)) != len(relatives)
    ):
        raise ValueError("Unsupported saved family loyalty")
    _number(knowledge.get("chance"), 0.005, 0.06)
    _number(knowledge.get("keep_secret_chance"), 0, 1)
    keep = knowledge["keep_secret_chance"]
    if keep not in ((0.95,) if relatives else (0.20, 0.35, 0.75)):
        raise ValueError("Unsupported saved witness choice chance")
    modifiers = knowledge.get("trait_modifiers")
    if not isinstance(modifiers, list) or len(modifiers) > 2:
        raise ValueError("Unsupported saved risk modifiers")
    seen = set()
    chance = 0.01
    for modifier in modifiers:
        if not isinstance(modifier, dict) or set(modifier) != {
            "cat_id",
            "trait",
            "risk_change",
        }:
            raise ValueError("Unsupported saved risk modifier")
        identifier = modifier["cat_id"]
        trait = modifier["trait"]
        if (
            not isinstance(identifier, str)
            or identifier not in cats
            or identifier in seen
            or not isinstance(trait, str)
        ):
            raise ValueError("Unsupported saved risk participant")
        expected = (
            0.025
            if trait == "oblivious"
            else 0.015
            if trait in ("spontaneous", "childish", "shameless", "flamboyant")
            else -0.0025
            if trait in ("careful", "methodical", "sneaky", "disciplined")
            else None
        )
        _number(modifier["risk_change"], -0.0025, 0.025)
        if modifier["risk_change"] != expected:
            raise ValueError("Unsupported saved trait risk")
        seen.add(identifier)
        chance += expected
    if knowledge["chance"] != max(0.005, min(0.06, chance)):
        raise ValueError("Saved discovery chance disagrees with modifiers")
    resolution = knowledge.get("resolution")
    if resolution not in ("pending", "exposed", "kept_secret"):
        raise ValueError("Unsupported witness resolution")
    if resolution == "pending":
        if "decision_moon" in knowledge:
            raise ValueError("Pending witness has a final decision date")
    elif (
        type(knowledge.get("decision_moon")) is not int
        or not date <= knowledge["decision_moon"] <= moon
    ):
        raise ValueError("Unsupported saved witness decision date")
    return knowledge


def review_pair(pair, moon, lookup, *, reciprocal=False):
    witnesses = pair.get("witnesses", {})
    if not isinstance(witnesses, dict):
        raise ValueError("Unsupported pair witness map")
    for identifier, knowledge in witnesses.items():
        validate(knowledge, pair["key"], identifier, moon)
        if set(knowledge["cats"]) != set(pair["cats"]):
            raise ValueError("Witness identities disagree with the pair")
        witness = lookup(identifier)
        if witness is None:
            raise ValueError("Missing retained witness")
        if knowledge["resolution"] == "exposed" and not pair["revealed"]:
            raise ValueError("Exposed witness disagrees with disclosure")
        if reciprocal and mapping(witness).get(pair["key"]) != knowledge:
            raise ValueError("Witness history disagrees with pair knowledge")
    if witnesses or "discovery" in pair:
        discovery = pair.get("discovery")
        if not isinstance(discovery, dict) or set(discovery) != BASE_KEYS:
            raise ValueError("Unsupported discovery snapshot")
        knowledge = witnesses.get(discovery.get("witness_id"))
        if knowledge is None or discovery != {key: knowledge[key] for key in BASE_KEYS}:
            raise ValueError("Discovery snapshot disagrees with witness knowledge")


def review_witness(witness, moon, lookup):
    for key, knowledge in mapping(witness).items():
        validate(knowledge, key, str(witness.ID), moon)
        cats = [lookup(identifier) for identifier in knowledge["cats"]]
        if any(cat is None for cat in cats):
            raise ValueError("Missing witnessed participant")
        pair = records.find(*cats)
        if (
            pair is None
            or not isinstance(pair.get("witnesses"), dict)
            or pair["witnesses"].get(str(witness.ID)) != knowledge
        ):
            raise ValueError("Witness knowledge has no matching pair record")


def last_decision(witness, lookup, moon):
    latest = None
    for key, knowledge in mapping(witness).items():
        validate(knowledge, key, witness.ID, moon)
        if knowledge["resolution"] == "pending":
            continue
        first, second = (lookup(identifier) for identifier in knowledge["cats"])
        if first is None or second is None or first.faded or second.faded:
            continue
        pair = records.find(first, second)
        if pair is None or pair.get("witnesses", {}).get(witness.ID) != knowledge:
            continue
        if latest is None or knowledge["decision_moon"] >= latest[0]:
            latest = knowledge["decision_moon"], knowledge["resolution"], first, second
    if latest is None:
        return None
    when, decision, first, second = latest
    if decision == "exposed":
        account = f"You told both Clans you saw {first.name} and {second.name} together."
    else:
        account = f"You kept quiet about seeing {first.name} and {second.name} together."
    return f"Moon {when} · {account}"


def pending(witness, target, lookup, moon):

    if witness.dead or witness.faded:
        return []
    choices = []
    for key, knowledge in mapping(witness).items():
        validate(knowledge, key, str(witness.ID), moon)
        if (
            knowledge["resolution"] != "pending"
            or str(target.ID) not in knowledge["cats"]
        ):
            continue
        cats = [lookup(identifier) for identifier in knowledge["cats"]]
        if any(cat is None for cat in cats):
            continue
        pair = records.find(*cats)
        if pair is None:
            continue
        if pair.get("witnesses", {}).get(witness.ID) != knowledge:
            raise ValueError("The witnessed bond needs review")
        if not pair["revealed"]:
            reaction = None
            for index, cat in enumerate(cats):
                own = pair.get("mate_reactions", {}).get(f"{cat.ID}|{witness.ID}")
                if own and own.get("moon") == knowledge["moon"]:
                    reaction = own["reaction"]
                    cats = [cat, cats[1 - index]]
                    break
            choices.append(dict(
                key=key, cats=cats, revision=pair.get("revision", 0),
                reaction=reaction, place=knowledge.get("meeting_place", {}).get("name"),
                relatives=knowledge["relative_ids"],
            ))
    return choices

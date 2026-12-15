from . import death_knowledge, remembrance
from .close_gifts import known_family


def ceremony_family(fact, speaker, player, owner):
    return (
        fact.get("kind") == "ceremony"
        and fact.get("firsthand")
        and fact.get("origin", {}).get("subject") == speaker.ID
        and fact.get("origin", {}).get("role")
        in ("apprentice", "warrior", "medicine cat", "mediator", "queen")
        and owner.all_cats.get(speaker.ID) is speaker
        and owner.all_cats.get(player.ID) is player
        and known_family(player, speaker)
    )


def grief_context(fact, speaker, player, owner, game):
    if not ceremony_family(fact, speaker, player, owner):
        return None
    relations = [
        cat.relationships.get(other.ID)
        for cat, other in ((speaker, player), (player, speaker))
    ]
    if any(row is None or row.like < 20 or row.trust < 10 for row in relations):
        return None
    state = remembrance.book(player)
    now = remembrance.tick(game)
    losses = []

    candidates = set(player.relationships)
    candidates.update(
        row.get("cause")
        for row in (state or {}).get("losses", {}).values()
        if isinstance(row, dict)
    )
    for identifier in sorted(i for i in candidates if isinstance(i, str)):
        cause = owner.all_cats.get(identifier)
        if (
            cause is None
            or not cause.dead
            or getattr(cause, "faded", False)
            or not known_family(player, cause)
            or not known_family(speaker, cause)
            or not death_knowledge.known(speaker, cause, game)
        ):
            continue
        saved = (state or {}).get("losses", {}).get(death_knowledge.episode(cause))
        loss = saved or remembrance.loss(cause, player, game)
        relation = speaker.relationships.get(cause.ID)
        if (
            loss is None
            or not remembrance.still_lost(loss, owner, game)
            or not death_knowledge.known(player, cause, game)
            or relation is None
            or max(relation.like, relation.comfort) < 20
        ):
            continue
        weight = remembrance.chance(loss, now)
        if weight > 0:
            losses.append((weight, cause.ID, loss))
    if not losses:
        return None
    _, identifier, loss = max(losses, key=lambda item: (item[0], item[1]))
    cause = owner.all_cats[identifier]
    text = (
        f"You tell {speaker.name} that you wish {cause.name} could share this moment too. "
        f"{speaker.name} stays beside you while you remember {cause.name}. "
        "You can be glad about the new responsibilities and still miss someone who cannot be here."
    )
    return dict(
        schema=1,
        kind="family_milestone",
        fact=fact["uid"],
        loss=loss["episode"],
        speaker=speaker.ID,
        listener=player.ID,
        reference=identifier,
        text=text,
    )


def absence_context(fact, speaker, player, owner, game):
    if not ceremony_family(fact, speaker, player, owner):
        return None
    from .ceremony_absences import account

    source = account(fact, speaker, owner, game)
    if source is None:
        return None
    relations = [
        cat.relationships.get(other.ID)
        for cat, other in ((speaker, player), (player, speaker))
    ]
    if any(row is None or row.like < 20 or row.trust < 10 for row in relations):
        return None
    candidates = []
    for item in source["absentees"]:
        cause = owner.all_cats.get(item["cat"])
        if cause is None or cause.dead:
            continue
        if cause is player:
            candidates.append((1000, cause.ID))
            continue
        if not known_family(player, cause) or not known_family(speaker, cause):
            continue
        bonds = [cat.relationships.get(cause.ID) for cat in (player, speaker)]
        if any(bond is None or max(bond.like, bond.comfort) < 20 for bond in bonds):
            continue
        candidates.append(
            (sum(max(bond.like, bond.comfort) for bond in bonds), cause.ID)
        )
    if not candidates:
        return None
    _, identifier = max(candidates, key=lambda value: (value[0], value[1]))
    cause = owner.all_cats[identifier]
    patient = cause is player
    text = (
        f"You tell {speaker.name} that you wish you could have been at the ceremony. "
        f"{speaker.name} says they missed having you there and are glad to tell you about it now. "
        "You share a quiet moment over the new name and responsibilities."
        if patient
        else f"You ask {speaker.name} how it felt not to have {cause.name} beside them at the ceremony. "
        f"{speaker.name} says that they missed {cause.name}, even while feeling proud of their new responsibilities. "
        "You listen. There is room to celebrate and still wish someone close could have been there."
    )
    return dict(
        schema=1,
        kind="family_milestone",
        moment="absence",
        fact=fact["uid"],
        ceremony_tick=source["tick"],
        absence_contract=source["contract"],
        speaker=speaker.ID,
        listener=player.ID,
        reference=identifier,
        perspective="patient" if patient else "family",
        text=text,
    )


def context(fact, speaker, player, owner, game):

    return grief_context(fact, speaker, player, owner, game) or absence_context(
        fact, speaker, player, owner, game
    )


def attach(block, fact, speaker, player, owner, game):
    value = context(fact, speaker, player, owner, game)
    if value is None:
        return
    from .social_news_ui import META, choice, effects

    absent = value.get("moment") == "absence"
    scene = "absent" if absent else "remember"
    name = str(owner.all_cats[value["reference"]].name)
    label = (
        (
            "I wish I could have been there."
            if value.get("perspective") == "patient"
            else "Ask about " + name + " missing the ceremony."
        )
        if absent
        else "Remember " + name + " together."
    )
    block["intro_choices"][scene] = choice(label, scene)
    block[scene] = [value["text"]]
    block[scene + "_scene_effects"] = effects("comfort", "trust", amount=2)
    block[META]["replies"].append(scene)
    block[META].setdefault("reply_contexts", {})[scene] = value
    block[META]["reference_actors"] = [value["reference"]]


def valid(value, fact, speaker, player, owner, game):
    return (
        isinstance(value, dict) and context(fact, speaker, player, owner, game) == value
    )

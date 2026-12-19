from copy import deepcopy
from html import unescape

from . import social_news as news, kit_care
from . import childhood_context_scenes as scenes
from . import childhood_routine as routine
from . import childhood_hunters as hunters

KINDS = frozenset(("litter", "care_change", "news", hunters.KIND, hunters.TRAIL)) | routine.KINDS


def family_for(cat):
    from .found_parentage import row_for

    row = row_for(cat)
    if row is not None:
        return "found", row
    from .conception_sources import BIRTH, valid_birth

    row = (news.history(cat) or {}).get(BIRTH)
    if valid_birth(row):
        source = row["conception"]["source"]
        if cat.ID in row["members"] and {cat.parent1, cat.parent2} == {
            source["mother"],
            source["other"],
        }:
            return "birth", row
    return None


def valid_source(source):
    if (
        not isinstance(source, dict)
        or set(source)
        != {
            "schema",
            "kind",
            "world",
            "tick",
            "actor",
            "group",
            "companions",
            "proof",
            "seal",
        }
        or type(source["schema"]) is not int
        or source["schema"] != 1
        or not isinstance(source["kind"], str)
        or source["kind"] not in KINDS
        or not isinstance(source["world"], str)
        or not source["world"]
        or type(source["tick"]) is not int
        or source["tick"] < 0
        or not isinstance(source["actor"], str)
        or not source["actor"]
        or source["group"] is not None
        and not isinstance(source["group"], str)
        or not isinstance(source["companions"], list)
        or not source["companions"]
        or any(not isinstance(i, str) or not i for i in source["companions"])
        or len(source["companions"]) != len(set(source["companions"]))
        or source["actor"] in source["companions"]
        or not isinstance(source["proof"], dict)
    ):
        return False
    proof = source["proof"]
    if source["kind"] == "litter":
        from .found_parentage import valid as found_valid
        from .conception_sources import valid_birth

        family = proof.get("family")
        model = proof.get("model")
        if set(proof) != {"model", "family"}:
            return False
        if model == "found" and found_valid(family):
            world, when = family["world"], family["created_tick"]
        elif model == "birth" and valid_birth(family):
            world, when = family["conception"]["source"]["world"], family["tick"]
        else:
            return False
        if (
            world != source["world"]
            or when > source["tick"]
            or not {source["actor"], *source["companions"]} <= set(family["members"])
        ):
            return False
    elif source["kind"] == "care_change":
        if set(proof) != {"previous", "current"}:
            return False
        previous, current = proof["previous"], proof["current"]
        if (
            not all(isinstance(row, dict) for row in (previous, current))
            or type(previous.get("tick")) is not int
            or not 0 <= previous["tick"] < source["tick"]
            or current.get("tick") != source["tick"]
            or previous.get("carer") == current.get("carer")
            or source["companions"] != [current.get("carer")]
            or current.get("group") != source["group"]
        ):
            return False
    elif source["kind"] in (hunters.KIND, hunters.TRAIL):
        if not hunters.valid(source):
            return False
    elif source["kind"] in routine.KINDS:
        if not routine.valid(source):
            return False
    else:
        fact = proof.get("fact")
        if (
            set(proof) != {"speaker", "fact"}
            or source["companions"] != [proof["speaker"]]
            or not isinstance(fact, dict)
            or fact.get("private") is not False
            or not isinstance(fact.get("origin"), dict)
            or fact.get("uid") != news.seal(fact["origin"])
            or fact.get("world") != source["world"]
            or type(fact.get("tick")) is not int
            or not 0 <= fact["tick"] <= source["tick"]
        ):
            return False
    return source["seal"] == news.seal(
        {key: value for key, value in source.items() if key != "seal"}
    )


def proposal(base, scene, people, proof, kind, owner, game):
    source = dict(
        schema=1,
        kind=kind,
        world=str(game.clan.name),
        tick=base["tick"],
        actor=base["actor"],
        group=base["group"],
        companions=[cat.ID for cat in people],
        proof=deepcopy(proof),
    )
    source["seal"] = news.seal(source)
    from .childhood import require

    require(
        valid_source(source),
        "The nursery opportunity has no valid source. Its original records have been preserved.",
    )
    result = deepcopy(base)
    result.pop("continuation_of", None)
    result.update(
        opportunity=kind + ":" + source["seal"],
        scene=scene.key,
        title=scene.title,
        partner=people[0].ID,
        partner_name=str(people[0].name),
        company=[cat.ID for cat in people],
        source=source,
        opening=scene.opening,
        choices=[
            dict(label=choice.label, text=choice.result, style=choice.style)
            for choice in scene.choices
        ],
    )
    from .childhood import read

    past = read(game.clan.your_cat)["moments"]
    last = next(
        (row for row in reversed(past) if row["partner"] in source["companions"]), None
    )
    result["remembered"] = (
        None
        if last is None
        else dict(title=last["title"], choice=last["choice"], tick=last["tick"])
    )
    return result


def litter(base, owner, game):
    from .childhood import available, young

    actor = game.clan.your_cat
    family = family_for(actor)

    if family is None or actor.not_working():
        return None
    model, family = family
    people = [
        owner.all_cats[i]
        for i in family["members"]
        if i != actor.ID
        and i in owner.all_cats
        and young(owner.all_cats[i])
        and kit_care.age(owner.all_cats[i]) == base["age"]
        and not owner.all_cats[i].not_working()
        and available(owner.all_cats[i], actor, owner, game)
        and family_for(owner.all_cats[i]) == (model, family)
    ]
    if not people:
        return None

    people = sorted(people, key=lambda cat: str(cat.ID))[:3]
    from .litter_news import joined_names

    scene = scenes.litter(base["age"], joined_names([str(cat.name) for cat in people]))
    return proposal(
        base, scene, people, dict(model=model, family=family), "litter", owner, game
    )


def care_change(base, owner, game):
    from .childhood import available, read

    actor = game.clan.your_cat
    if actor.not_working():
        return None
    weeks = kit_care.read(actor)
    if len(weeks) < 2 or weeks[-1]["tick"] != base["tick"]:
        return None
    current = weeks[-1]
    previous = next(
        (row for row in reversed(weeks[:-1]) if row["tick"] < current["tick"]), None
    )
    if (
        previous is None
        or not previous["carer"]
        or previous["carer"] == current["carer"]
    ):
        return None
    carer = owner.all_cats.get(current["carer"])
    if carer is None or carer.moons < 12 or not available(carer, actor, owner, game):
        return None
    if not any(row["partner"] == previous["carer"] for row in read(actor)["moments"]):
        return None
    return proposal(
        base,
        scenes.care_change(base["age"], str(carer.name)),
        [carer],
        dict(previous=previous, current=current),
        "care_change",
        owner,
        game,
    )


def conversation(base, owner, game):
    from .childhood import available, companion

    actor = game.clan.your_cat
    if actor.moons < 2:
        return None
    speaker = companion(actor, "care", owner, game)
    if (
        speaker is None
        or not available(speaker, actor, owner, game)
        or not news.eligible(speaker, actor, owner, game)
    ):
        return None
    pool = [
        fact
        for fact in [
            *news.received(speaker, owner, game),
            *news.public_facts(speaker, owner, game),
        ]
        if fact.get("private") is False
        and not news.knows(actor, fact["uid"])
        and actor.ID not in fact.get("chain", ())
    ]
    if not pool:
        return None
    ordered = sorted(
        {fact["uid"]: fact for fact in pool}.values(),
        key=lambda row: (
            row.get("topic") == "starting_family",
            -row["tick"],
            row["uid"],
        ),
    )
    fact = next(
        (
            fact
            for fact in ordered
            if news.resolve(speaker, actor, owner, game, fact) is not None
        ),
        None,
    )
    if fact is None:
        return None
    return proposal(
        base,
        scenes.news(str(speaker.name), fact, player=actor, speaker=speaker, owner=owner),
        [speaker],
        dict(speaker=speaker.ID, fact=fact),
        "news",
        owner,
        game,
    )


def opportunities(base, owner, game):
    result = []
    for producer in (
        care_change,
        litter,
        conversation,
        routine.shared_care,
        routine.apprentice_plans,
    ):
        row = producer(base, owner, game)
        if row is not None:
            result.append(row)
    returned = hunters.opportunity(base, owner, game)
    if returned is not None:
        result.append(returned)
        trail = hunters.trail(base, returned, owner, game)
        if trail is not None:
            result.append(trail)
    return result


def heard(proposal, choice, owner, game):
    source = proposal.get("source")
    if source is None or source["kind"] != "news" or choice not in (0, 2):
        return None
    from .childhood import require

    actor = game.clan.your_cat
    speaker = owner.all_cats[proposal["partner"]]
    fact = source["proof"]["fact"]
    require(
        news.heard(speaker, actor, owner, game, fact),
        "That news is no longer available. Reopen your nursery moment.",
    )
    asked = choice == (0 if fact.get("kind") == "ceremony" else 2)
    if asked:
        require(
            news.question(speaker, actor, game, fact, "source"),
            "Reopen the nursery conversation to ask another question.",
        )
    require(
        news.reply(speaker, actor, game, fact, "nursery_thanks"),
        "The nursery conversation could not retain your reply.",
    )
    return dict(
        uid=fact["uid"], speaker=speaker.ID, listener=actor.ID, reply="nursery_thanks"
    )


def cue(proposal):
    from .remembrance import context

    key = proposal["scene"]

    category = (
        "nursery_game"
        if key.startswith("litter_")
        and key != "litter_warmth"
        or proposal["choices"][0]["style"] == "play"
        else "quiet_nursery_company"
    )
    return context("childhood", category, proposal["group"])


def remember(proposal, people, owner, game):
    from . import remembrance

    actor = game.clan.your_cat
    occurrence = "childhood|" + actor.ID + "|" + str(proposal["tick"])
    source = cue(proposal)
    text = ""
    if proposal["age"] >= 8:
        from .childhood import read

        memories = read(actor)["moments"]
        previous = {row["partner"] for row in memories if row["partner"]}
        previous.update(i for row in memories for i in row.get("company", ()))
        for identifier in previous:
            cause = owner.all_cats.get(identifier)
            if cause is not None and cause.dead:
                remembrance.remember_loss(cause, actor, game)
        text = unescape(remembrance.respond(actor, owner, game, source, occurrence))
    remembrance.remember_moment(actor, game, source, occurrence, people)
    state = remembrance.book(actor)
    reaction = (state or {}).get("reactions", {}).get(occurrence, {})
    return text, deepcopy(reaction) if text else None

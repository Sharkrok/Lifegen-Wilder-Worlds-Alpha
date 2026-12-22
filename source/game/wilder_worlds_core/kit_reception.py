from copy import deepcopy
from html import escape

from .affectionate_gifts import public_parents
from .clan_relations import FOUNDING_GROUP, groups
from .hearing_jurisdiction import current_group, member, official
from .litter_news import named_event, record
from .pregnancy_announcements import reaction


NURSERY_FRIEND = "IG_rarequeen_imaginaryfriend_H1"
FOUND_KIT = ("age:kitten", "kittypet")
HEALER = ("age:has_kits", "status:medicine cat", "clancat", "backstory:medicine_cat")
HEALER_KITS = ("new_name", "parent:0", "backstory:outsider_roots2", "litter")


def healer_arrival(event, blocks):
    return getattr(event, "patrol_id", None) == NURSERY_FRIEND and blocks == [
        list(HEALER),
        list(HEALER_KITS),
    ]


def healer_origins(patrol, world):
    home = current_group(patrol.patrol_leader, world)
    return [(key, clan) for key, clan in groups(world).items() if home and key != home]


def healer_origin(patrol, world, index, attributes):
    if (
        index == 0
        and attributes == list(HEALER)
        and getattr(getattr(patrol, "patrol_event", None), "patrol_id", None)
        == NURSERY_FRIEND
    ):
        origin = getattr(patrol, "_ww_healer_arrival_origin", None)
        for key, clan in healer_origins(patrol, world):
            if clan is origin:
                return key
        raise ValueError("The healer arrival needs a registered former Clan.")
    return None


def settle_healer_arrival(text, patrol, game):
    healer = patrol.new_cats[0][0]
    if current_group(healer, game.clan) == FOUNDING_GROUP:
        game.clan.new_medicine_cat(healer)
    origin = patrol._ww_healer_arrival_origin
    origin_group = healer_origin(patrol, game.clan, 0, list(HEALER))
    record(
        patrol.new_cats[1],
        "arrival",
        game.clan.age,
        carers=(healer,),
        parents=(healer,),
        arrival_origin=origin_group,
    )
    name = str(origin.name).removesuffix("Clan") + "Clan"
    return text.replace("ww_arrival_clan", escape(name))


def resident(cat, group=None):
    if group is not None:
        return member(cat, group)
    return (
        cat is not None
        and not cat.dead
        and not cat.faded
        and cat.status.alive_in_player_clan
    )


def close_relation(observer, carer):
    from .clan_stories import willing_pair

    if not willing_pair(observer, carer):
        return None
    if observer.ID in carer.mate:
        return "mate"
    first, second = public_parents(observer), public_parents(carer)
    if observer.ID in second or carer.ID in first or first & second:
        return "family"
    rel = observer.relationships.get(carer.ID)
    if rel is not None and rel.like >= 30 and min(rel.trust, rel.comfort) >= 20:
        return "friend"
    return None


def leader_response(leader, carer, unexplained, young, choose):
    name, brought = escape(str(leader.name)), escape(str(carer.name))
    perceptive = any(
        skill is not None
        and skill.tier >= 3
        and str(skill.path).split(".")[-1].upper() in ("MATCHMAKER", "COMFORTER")
        for skill in (leader.skills.primary, leader.skills.secondary)
    )
    from dialogue.voices import disposition

    if disposition(leader, carer) in ("guarded", "hostile"):
        return f'“Get the {young} warm,” {name} calls. “{brought}, a word when you’re done.”', {}
    harsh = leader.personality.trait in ("bloodthirsty", "cold", "vengeful")
    settled = "is settled" if young == "kit" else "are settled"
    if unexplained and harsh and not perceptive:
        return choose(
            (
                f"{name} steps aside to let {brought} past. “I expect an explanation once the {young} {settled}.”",
                f"“Get the {young} inside,” {name} orders. “Then you and I need to talk, {brought}.”",
            )
        ), {"trust": -3}
    if unexplained and leader.personality.lawfulness >= 12 and not perceptive:
        return choose(
            (
                f"“Get the {young} settled first,” {name} tells {brought}. “Come see me after.”",
                f"“Get the {young} warm,” {name} tells {brought}. “We’ll talk at dawn.”",
            )
        ), {"respect": 1}
    return choose(
        (
            f"“Make room in the nursery!” {name} calls. “Go on in, {brought}.”",
            f"{name} stoops to sniff the {young}. “I’m glad you brought them home, {brought}.”",
        )
    ), {"trust": 2, "respect": 2}


def personal_response(observer, carer, relation, unexplained, young, choose):
    name, brought = escape(str(observer.name)), escape(str(carer.name))
    trust = getattr(observer.relationships.get(carer.ID), "trust", 0)
    if unexplained and (trust < 20 or observer.personality.aggression >= 10):
        words = {
            "mate": "You could’ve told me before the whole Clan found out.",
            "family": "How long have you been keeping this from us?",
            "friend": "I thought you trusted me.",
        }[relation]
        return choose(
            (
                f"{name} catches up to {brought}. “{words}”",
                f"{name} draws {brought} aside. “What happened out there?”",
            )
        ), {"trust": -3, "comfort": -2}
    if unexplained:
        return choose(
            (
                f"{name} helps {brought} make a nest. “What should I tell the others if they ask?”",
                f"“You can tell me when you’re ready,” {name} murmurs, pressing close to {brought}.",
            )
        ), {"comfort": 3}
    return choose(
        (
            f"“I’ll bring you something to eat, {brought},” {name} offers.",
            f"{name} brings {brought} a mouthful of fresh moss for the nest.",
        )
    ), {"like": 2, "comfort": 3}


def community_response(observers, kits, mood, unexplained):
    from .litter_news import joined_names

    names = joined_names([escape(str(cat.name)) for cat in observers])
    plural = len(observers) > 1
    young = "the kit" if len(kits) == 1 else "the kits"
    if mood == "welcoming":
        verb = "clear" if plural else "clears"
        return (
            f"{names} {verb} a warm spot for {young} beside the other nests.",
            {"like": 1, "trust": 1},
            {"trust": 1, "comfort": 1},
        )
    if mood == "hostile":
        if unexplained:
            verb = "mutter" if plural else "mutters"
            line = f"{names} {verb} that someone owes the Clan an explanation."
        else:
            verb = "grumble" if plural else "grumbles"
            mouths = "another mouth" if len(kits) == 1 else "more mouths"
            line = f"{names} {verb} about having {mouths} to feed."
        return line, {"trust": -2, "comfort": -1}, {"comfort": -1}
    verb = "hang" if plural else "hangs"
    concern = "where " + young + " came from" if unexplained else "how far the fresh-kill pile will stretch"
    return f"{names} {verb} back, whispering about {concern}.", {"trust": -1}, {}


def arrival_text(text, kits):
    from .litter_news import joined_names

    parents, found, ending = text.rpartition(" found a ")
    if kits and found and parents and ending.endswith((
        " and decide to adopt them.", " and decides to adopt them.",
        " and decide to adopt it.", " and decides to adopt it.",
    )):
        names = joined_names([escape(str(kit.name)) for kit in kits])
        if len(kits) == 1:
            return f"{parents} found and adopted a kit, {names}."
        numbers = ("", "", "two", "three", "four", "five", "six", "seven", "eight")
        count = numbers[len(kits)] if len(kits) < len(numbers) else str(len(kits))
        return f"{parents} found and adopted {count} kits, {names}."
    return named_event(text, kits)


def describe(text, kits, owner, game, choose, change, *, group=None, patrol=None):
    text = arrival_text(text, kits)
    if not kits:
        return text
    info = (kits[0].history.beginning or {}).get("ww_litter_news")
    if not info or info["kind"] not in ("arrival", "adoption"):
        return text
    if "reception" in info:
        return text + " " + info["reception"]["text"]
    members = [owner.all_cats.get(identifier) for identifier in info["carers"]]
    carers = [cat for cat in members if resident(cat, group)]
    if not carers or not all(resident(kit, group) for kit in kits):
        return text
    from .arrival_accounts import patrol_scene
    from .recovery_moments import present
    from .medical_care import patient_tab

    # A returning patrol can still be marked out of camp. A second parent
    # on an unrelated trip shouldn't get questioned or gain trust here.
    home = group or current_group(carers[0], game.clan)
    scene = patrol_scene(patrol, owner, game, home) if home else None
    party = scene["participants"] if scene else ()
    carers = [cat for cat in carers if cat.ID in party or present(cat, owner, game)]
    if not carers:
        return text
    carer = carers[0]

    residents = [cat for cat in owner.all_cats.values() if resident(cat, group)]
    roster = [
        cat
        for cat in residents
        if present(cat, owner, game) and patient_tab(cat) != "in_den"
    ]
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "interwoven-fates.public-mating-pairs"
    pairs = (
        runtime.get(capability)(residents, owner.all_cats)
        if runtime is not None and capability in runtime.capabilities
        else {}
    )
    mood = reaction(residents, len(pairs))
    unexplained = info.get("unexplained", False)
    young = "kit" if len(kits) == 1 else "kits"
    lines, changes, involved = [], [], [cat.ID for cat in carers]
    leader = (
        game.clan.leader
        if group is None
        else official(owner, game.clan, group, "leader")
    )
    if leader is not None and (
        not present(leader, owner, game) or leader.not_working()
    ):
        leader = None
    if resident(leader, group) and leader not in carers:
        line, effects = leader_response(leader, carer, unexplained, young, choose)
        lines.append(line)
        changes.append((leader, carer, effects, line))
        involved.append(leader.ID)
    elif resident(leader, group):
        lines.append(
            f"“A paw with the {young}, please!” {escape(str(leader.name))} calls."
        )
    priorities = {"mate": 0, "family": 1, "friend": 2}
    close = [
        (priorities[kind], observer, kind)
        for observer in roster
        if observer not in carers
        and observer is not leader
        and observer.moons >= 12
        and (kind := close_relation(observer, carer)) is not None
    ]
    if close:
        priority = min(row[0] for row in close)
        _, observer, kind = choose([row for row in close if row[0] == priority])
        line, effects = personal_response(
            observer, carer, kind, unexplained, young, choose
        )
        lines.append(line)
        changes.append((observer, carer, effects, line))
        involved.append(observer.ID)
    remaining = [
        cat
        for cat in roster
        if cat.moons >= 6
        and cat not in carers
        and cat not in kits
        and cat.ID not in involved
    ]
    community = []
    for _ in range(min(2, len(remaining))):
        matching = [cat for cat in remaining if reaction([cat], len(pairs)) == mood]
        observer = choose(matching or remaining)
        remaining.remove(observer)
        community.append(observer)
    if community:
        line, effects, answer = community_response(community, kits, mood, unexplained)
        lines.append(line)
        for observer in community:
            changes.append((observer, carer, effects, line))
            involved.append(observer.ID)
            if answer:
                changes.append((carer, observer, answer, line))
    else:
        mood = "quiet"
    outcome = {"text": " ".join(lines), "involved": involved, "changes": []}
    for observer, target, effects, line in changes:
        before = {
            key: getattr(observer.relationships.get(target.ID), key, 0)
            for key in effects
        }
        change([target], [observer], log=line, **effects)
        actual = {
            key: getattr(observer.relationships[target.ID], key) - before[key]
            for key in effects
        }
        outcome["changes"].append(
            dict(observer=observer.ID, target=target.ID, values=actual)
        )
    for kit in kits:
        kit.history.beginning["ww_litter_news"]["reception"] = deepcopy(outcome)
    from .arrival_accounts import capture

    capture(kits, carers, info, outcome, mood, owner, game, group, patrol=patrol)
    return text + " " + outcome["text"]


def new_groups(
    text,
    groups,
    attributes,
    finder,
    owner,
    game,
    choose,
    change,
    *,
    excluded=(),
    clan_group=None,
    patrol=None,
):
    arrivals = []
    for index, (cats, flags) in enumerate(zip(groups, attributes)):
        kits = [cat for cat in cats if resident(cat, clan_group) and 0 <= cat.moons < 6]
        if not kits or "unknown" in flags or f"n_c:{index}" in excluded:
            continue
        info = (kits[0].history.beginning or {}).get("ww_litter_news")
        if info is None:
            guardians = dict.fromkeys(
                identifier for kit in kits for identifier in kit.adoptive_parents
            )
            carers = [
                cat
                for identifier in guardians
                if resident(cat := owner.all_cats.get(identifier), clan_group)
            ]
            kind = "adoption" if carers else "arrival"
            if not carers:
                parents = {
                    identifier for kit in kits for identifier in public_parents(kit)
                }
                carers = [
                    cat
                    for number, (group, parent_flags) in enumerate(
                        zip(groups, attributes)
                    )
                    if "unknown" not in parent_flags and f"n_c:{number}" not in excluded
                    for cat in group
                    if cat.ID in parents and resident(cat, clan_group)
                ]
            if not carers and resident(finder, clan_group):
                carers = [finder]
            record(kits, kind, game.clan.age, carers=carers)
        text = describe(
            text, kits, owner, game, choose, change, group=clan_group, patrol=patrol
        )
        arrivals.append(kits)
    return text, involved(arrivals)


def involved(groups):
    participants = {}
    for cats in groups:
        for cat in cats:
            litter = (cat.history.beginning or {}).get("ww_litter_news", {})
            participants.update(
                dict.fromkeys(litter.get("reception", {}).get("involved", []))
            )
    return list(participants)

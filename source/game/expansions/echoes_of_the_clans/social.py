from wilder_worlds_core.services import rank


HUNTERS = frozenset(("leader", "deputy", "warrior", "elder", "apprentice"))
MEDICINE_RANKS = frozenset(("medicine cat", "medicine cat apprentice"))
APPRENTICES = frozenset(
    ("apprentice", "medicine cat apprentice", "mediator apprentice")
)
BORDER_QUARREL = "border_quarrel"


def distant(a, b):
    from dialogue.voices import disposition
    return any(disposition(cat, other) in ("guarded", "hostile")
               for cat, other in ((a, b), (b, a)))


def topics(a, b):
    choices = [
        (
            "ceremonies",
            "“Who calls out the new names loudest in your Clan?” {a} asks. “The new apprentices,” {b} says, whiskers twitching.",
            {"like": 2, "respect": 2},
        ),
        (
            "journey",
            "{a} picks a burr from {b}’s fur. “Caught that on the way here?” “I’ve been trying to reach it all night!”",
            {"like": 2, "comfort": 3},
        ),
        (
            "weather",
            "“Ever notice how quiet it gets before a storm?” {a} asks. {b} tips an ear toward the crowd. “Hard to tell here.”",
            {"trust": 2, "respect": 2},
        ),
    ]
    ranks = {rank(a), rank(b)}
    if ranks <= HUNTERS:
        choices.extend(
            (
                (
                    "hunting",
                    "By the time {a} gets to the part where the mouse ran between their paws, {b} is shaking with laughter.",
                    {"like": 4, "comfort": 2},
                ),
                (
                    "hunting",
                    "“I like hunting in long grass,” {a} says. “So do I,” {b} admits. “Until I have to find where I buried the prey.”",
                    {"respect": 3, "trust": 2},
                ),
            )
        )
    if ranks <= MEDICINE_RANKS:
        choices.append(
            (
                "herbs",
                "“Any luck finding fresh herbs?” {a} asks. “A little,” {b} says. “Try looking under the brambles.”",
                {"trust": 3, "respect": 3},
            )
        )
    if ranks == {"warrior"} and any(
        getattr(first.relationships.get(second.ID), "trust", 0) <= -10
        for first, second in ((a, b), (b, a))
    ):
        choices.append(
            (
                BORDER_QUARREL,
                "“Your patrols are straying,” {a} snaps. {b}’s tail lashes. “Then show me where you think the border is.”",
                {"like": -3, "trust": -2},
            )
        )
    if ranks <= APPRENTICES and all(
        getattr(cat, "mentor", None) and getattr(cat, "patrol_with_mentor", 0)
        for cat in (a, b)
    ):
        choices.append(
            (
                "mentor_routes",
                "{a} and {b} compare the lengths of their training patrols. “Wait. You go all that way before you eat?”",
                {"respect": 3, "like": 2},
            )
        )
    if any(
        getattr(cat.relationships.get(other.ID), "log", ())
        for cat, other in ((a, b), (b, a))
    ):
        choices.append(
            (
                "reunion",
                "{a} catches {b}’s eye. “I wondered if I’d see you here.”",
                {"like": 2, "comfort": 3},
            )
        )
    if distant(a, b):
        return [item for item in choices if item[0] == BORDER_QUARREL] + [
            ("distance", "“Is there room?” {a} asks. {b} shifts just enough to let another cat squeeze past. “Over there.”", {}),
            ("truce", "“We’re under truce,” {a} mutters. “I know,” says {b}. “That’s why I’m walking away.”", {}),
        ]
    return choices


ROMANTIC_TOPICS = (
    (
        "quiet",
        "{a} and {b} slip away to a quieter spot. Their tails brush, and neither pulls away.",
        {"like": 2, "comfort": 3, "romance": 2},
    ),
    (
        "goodbye",
        "“Just a little longer?” {a} asks. {b} settles back down, just as reluctant to say goodbye.",
        {"like": 2, "comfort": 3, "romance": 2},
    ),
)


PERSONAL = {
    "ceremonies": (
        "“Who calls out the new names loudest in your Clan?” you ask. “The new apprentices,” {other} says, whiskers twitching.",
        "“Who calls out the new names loudest in your Clan?” {other} asks. “The new apprentices,” you say."),
    "journey": (
        "You pick a burr out of {other}’s fur. “Caught that on the way here?” “I’ve been trying to reach it all night!”",
        "{other} tugs a burr free of your fur. “Caught that on the way here?” “I’ve been trying to reach it all night!”"),
    "weather": (
        "“Ever notice how quiet it gets before a storm?” you ask. {other} tips an ear toward the crowd. “Hard to tell here.”",
        "“Ever notice how quiet it gets before a storm?” {other} asks. “Hard to tell here,” you say over the din."),
    "mouse": (
        "By the time you get to the part where the mouse ran between your paws, {other} is shaking with laughter.",
        "You manage to keep a straight face until {other} gets to the part about the mouse running between their paws."),
    "hunting": (
        "“I like hunting in long grass,” you say. “So do I,” {other} admits. “Until I have to find where I buried the prey.”",
        "“I like hunting in long grass,” {other} says. “So do I,” you admit. “Until I have to find where I buried the prey.”"),
    "herbs": (
        "“Any luck finding fresh herbs?” you ask. “A little,” {other} says. “Try looking under the brambles.”",
        "“Any luck finding fresh herbs?” {other} asks. “A little,” you say. “Try looking under the brambles.”"),
    BORDER_QUARREL: (
        "“Your patrols are straying,” you snap. {other}’s tail lashes. “Then show me where you think the border is.”",
        "“Your patrols are straying,” {other} snaps. Your tail lashes. “Then show me where you think the border is.”"),
    "mentor_routes": (
        "You compare patrol routes with {other}. “Wait. You go all that way before you eat?”",
        "You compare patrol routes with {other}. “Wait. You go all that way before you eat?”"),
    "reunion": ("You catch {other}’s eye. “I wondered if I’d see you here.”",
                "{other} catches your eye. “I wondered if I’d see you here.”"),
    "distance": ("“Is there room?” you ask. {other} barely shifts. “Over there.”",
                 "“Is there room?” {other} asks. You shift just enough to let another cat squeeze past. “Over there.”"),
    "truce": ("“We’re under truce,” you mutter. “I know,” says {other}. “That’s why I’m walking away.”",
              "“We’re under truce,” {other} mutters. “I know,” you say. “That’s why I’m walking away.”"),
    "quiet": ("You slip away with {other}. Your tails brush. Neither of you pulls away.",
              "{other} leads you to a quieter spot. Your tails brush. Neither of you pulls away."),
    "goodbye": ("“Just a little longer?” you ask. {other} settles back down beside you.",
                "“Just a little longer?” {other} asks. You settle back down, flank against flank."),
}


def at_the_gathering(topic, scene, a, b, player):
    if player is not a and player is not b:
        return scene.format(a=a.name, b=b.name)
    variant = "mouse" if topic == "hunting" and "mouse" in scene else topic
    lines = PERSONAL.get(variant)
    if not lines:
        return scene.format(a=a.name, b=b.name)
    return lines[0].format(other=b.name) if player is a else lines[1].format(other=a.name)


def relationship(first, second, changes):
    if second.ID not in first.relationships:
        first.create_one_relationship(second)
    rel = first.relationships[second.ID]
    actual = {}
    for field, delta in changes.items():
        before = getattr(rel, field, 0)

        setattr(rel, field, before + delta)
        actual[field] = getattr(rel, field) - before
    return actual


def log_exchange(first, second, text):
    first.relationships[second.ID].log.append(text)
    second.relationships[first.ID].log.append(text)


def _effect_thresholds():
    from scripts.game_structure.constants import CONFIG

    return CONFIG["relationship"]["value_change_amount"]


def effect_text(names, changes):

    from wilder_worlds_core.relationship_effects import describe

    return describe(changes, _effect_thresholds())


def recent_topics(game, report, a, b):
    from .state import KEY

    player = game.clan.your_cat
    history = getattr(getattr(player, "history", None), "beginning", None) or {}
    saved = history.get(KEY) or {}
    recent = set()
    for earlier in reversed(saved.get("reports", [])):
        if earlier is report or not 0 < game.clan.age - earlier["moon"] <= 2:
            continue
        for exchange in earlier.get("social", ()):
            if set(exchange["ids"]) == {a.ID, b.ID}:
                recent.add(exchange.get("topic"))
    return recent


def social(owner, game, report, rng):
    cats = [
        cat
        for group, identifiers in report["delegations"].items()
        for identifier in identifiers
        if (cat := owner.fetch_cat(identifier)) is not None
        and not cat.dead
        and not getattr(cat, "faded", False)
        and cat.moons >= 6
        and str(cat.status.group_ID) == group
    ]
    pairs = [
        (a, b)
        for n, a in enumerate(cats)
        for b in cats[n + 1 :]
        if str(a.status.group_ID) != str(b.status.group_ID)
    ]
    if not pairs:
        return
    rng.shuffle(pairs)
    used_topics = set()
    for a, b in pairs[:2]:
        romantic = False
        rel = a.relationships.get(b.ID)
        if min(a.moons, b.moons) >= 14 and rel and (getattr(rel, "romance", 0) >= 15):
            romantic = a.is_potential_mate(
                b, for_love_interest=True
            ) and b.is_potential_mate(a, for_love_interest=True)
        if romantic and distant(a, b):
            romantic = False
        templates = ROMANTIC_TOPICS if romantic else topics(a, b)
        possible = [item for item in templates if item[0] not in used_topics]
        recent = recent_topics(game, report, a, b)
        topic, scene, changes = rng.choice([item for item in possible if item[0] not in recent] or possible)
        used_topics.add(topic)
        actual = [relationship(a, b, changes), relationship(b, a, changes)]
        text = scene.format(a=a.name, b=b.name)
        text += " " + effect_text([str(a.name), str(b.name)], actual)
        log_exchange(a, b, text)
        witnesses = []
        player = game.clan.your_cat
        if (topic == BORDER_QUARREL and player and report.get("attended")
                and player.ID in report["delegations"].get(str(player.status.group_ID), ())
                and player is not a and player is not b):
            witnesses.append(player.ID)
        report.setdefault("social", []).append(
            {
                "text": text,
                "ids": [str(a.ID), str(b.ID)],
                "changes": actual,
                "romantic": romantic,
                "witnesses": witnesses,
                "topic": topic,
                "heard": at_the_gathering(topic, scene, a, b, player),
            }
        )

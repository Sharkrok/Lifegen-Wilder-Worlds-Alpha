from wilder_worlds_core.services import rank


HUNTERS = frozenset(("leader", "deputy", "warrior", "elder", "apprentice"))
MEDICINE_RANKS = frozenset(("medicine cat", "medicine cat apprentice"))
APPRENTICES = frozenset(
    ("apprentice", "medicine cat apprentice", "mediator apprentice")
)
BORDER_QUARREL = "border_quarrel"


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
        templates = ROMANTIC_TOPICS if romantic else topics(a, b)
        topic, scene, changes = rng.choice(
            [item for item in templates if item[0] not in used_topics]
        )
        used_topics.add(topic)
        actual = [relationship(a, b, changes), relationship(b, a, changes)]
        text = scene.format(a=a.name, b=b.name)
        text += " " + effect_text([str(a.name), str(b.name)], actual)
        log_exchange(a, b, text)
        report.setdefault("social", []).append(
            {
                "text": text,
                "ids": [str(a.ID), str(b.ID)],
                "changes": actual,
                "romantic": romantic,
                "topic": topic,
            }
        )

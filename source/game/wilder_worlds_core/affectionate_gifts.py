from html import escape


SPECIAL_TEXT = "Your denmates watch enviously as r_c:0 brings you a special gift."
PEACE_TEXT = (
    "r_c:0 hesitates beside your nest, then sets down a small gift as a peace offering."
)
PREY_OPENING = "You leave some prey you caught in r_c:0's nest as a gift. "
NESTING_TEXT = (
    "It's time to clean out your nest! Fresh moss is great, but you will miss the bits of fluff and feathers. "
    "r_c:0 seems to notice your unhappiness and offers some of {PRONOUN/r_c:0/poss} supply for you!"
)
TRINKET_TEXT = "You find a carefully crafted trinket near your nest, only to realize that r_c:0 made it just for you."
FLOWER_TEXT = "One morning, you wake up to find a flower by your nest. r_c:0 shyly admits {PRONOUN/r_c:0/subject} thought it matched the color of your eyes."
KIT_FLOWER_TEXT = "You bring r_c:0 a flower that you found near the nursery. Perhaps it's an herb that will help {PRONOUN/r_c:0/object} cure sick cats."
SMALL_GIFTS_TEXT = "You leave little gifts like pretty feathers or smooth stones in your Clanmates' nests to brighten their day."
NAMED_SMALL_GIFT_TEXT = (
    "You leave a pretty feather in r_c:0's nest to brighten {PRONOUN/r_c:0/poss} day."
)
GIVER_RANKS = (
    "kitten",
    "apprentice",
    "queen's apprentice",
    "medicine cat apprentice",
    "mediator apprentice",
    "queen",
    "warrior",
    "medicine cat",
    "mediator",
    "deputy",
    "leader",
    "elder",
)


def event_roles(key, event):
    cats = event["cats"]
    if cats.get("r_c:0", {}).get("ww_affectionate_gift") == "honey":
        return "honey", cats
    if key == "cool66" and event["event"] == SPECIAL_TEXT:
        return "special", dict(
            cats,
            **{
                "r_c:0": dict(
                    cats["r_c:0"],
                    rank=list(GIVER_RANKS),
                    ww_affectionate_gift="special",
                )
            },
        )
    if key == "stable107" and event["event"].startswith(PREY_OPENING):
        return "prey", dict(
            cats, **{"r_c:0": dict(cats["r_c:0"], ww_affectionate_gift="prey")}
        )
    if key == "sweet109" and event["event"] == NAMED_SMALL_GIFT_TEXT:
        return "small_feather", dict(
            cats, **{"r_c:0": dict(cats["r_c:0"], ww_affectionate_gift="small_feather")}
        )
    for scene, identifier, text in (
        ("nesting", "general19", NESTING_TEXT),
        ("trinket", "crush117", TRINKET_TEXT),
        ("flower", "crush118", FLOWER_TEXT),
        ("kit_flower", "sweet108", KIT_FLOWER_TEXT),
    ):
        if key == identifier and event["event"] == text:
            return scene, dict(
                cats, **{"r_c:0": dict(cats["r_c:0"], ww_affectionate_gift=scene)}
            )
    return None, cats


def public_parents(cat):
    from .parentage_visibility import public_blood

    biological = set(public_blood(cat))
    return (biological | set(getattr(cat, "adoptive_parents", ()) or ())) - {None, ""}


def public_grandparents(cat, parents):
    return {
        grandparent
        for identifier in parents
        if (parent := cat.fetch_cat(identifier)) is not None
        for grandparent in public_parents(parent)
    }


def _scores(relationship):
    if relationship is None:
        return (0, 0, 0, 0)
    return (
        relationship.like,
        relationship.respect,
        relationship.trust,
        relationship.comfort,
    )


def eligible(cat, player, scene="special"):
    from .close_gifts import close_ties

    if (
        cat is player
        or cat.dead
        or player.dead
        or cat.faded
        or not cat.in_camp
        or not player.in_camp
        or cat.status.group_ID != player.status.group_ID
    ):
        return False
    if scene == "honey":
        from .kit_care import capable
        from .services import rank

        group = player.status.group_ID
        return (
            group is not None and not player.faded and 1 <= player.moons < 6
            and cat.moons >= 6 and not getattr(cat, "example", False)
            and capable(cat)
            and not cat.status.is_lost(group) and not cat.status.is_exiled(group)
            and not cat.status.is_shunned(group)
            and (rank(cat) == "warrior" or close_ties(cat, player))
        )
    if not close_ties(cat, player):
        return False
    if scene in ("trinket", "flower"):
        return player.ID in cat.mate and cat.ID in player.mate
    if scene == "kit_flower":
        return str(cat.status.rank) in ("medicine cat", "medicine cat apprentice")
    if scene == "small_feather":
        return True
    player_parents = public_parents(player)
    if scene == "prey":
        return cat.ID in player_parents
    return True


def is_peace_offering(giver, recipient):
    scores = _scores(giver.relationships.get(recipient.ID))
    return scores[0] < 0 or (min(scores) < 0 and max(scores) <= 0)


def apply(giver, recipient, scene="special"):
    giver_name, recipient_name = escape(str(giver.name)), escape(str(recipient.name))
    gains = ((3, 2), (5, 4))
    if scene == "honey":
        from .relationship_options import remember_conversation

        remember_conversation(giver, recipient, player=recipient)
        text = f"{giver_name} brought {recipient_name} a taste of honey."
        gains = ((2, 1), (3, 2))
    elif scene == "prey":
        text = f"{giver_name} left a gift of prey in {recipient_name}’s nest."
    elif scene == "peace":
        text = f"{giver_name} offered {recipient_name} a small gift to make peace."
        gains = ((2, 1), (3, 2))
    elif scene == "nesting":
        text = f"{giver_name} shared some soft nesting materials with {recipient_name}."
        gains = ((1, 1), (2, 3))
    elif scene == "trinket":
        text = f"{giver_name} made a trinket for {recipient_name}."
        gains = ((3, 2), (5, 3))
    elif scene in ("flower", "kit_flower"):
        text = f"{giver_name} brought {recipient_name} a flower."
        gains = ((2, 1), (3, 2))
    elif scene == "small_feather":
        text = f"{giver_name} left a feather in {recipient_name}’s nest."
        gains = ((2, 1), (3, 2))
    else:
        text = f"{giver_name} brought {recipient_name} a special gift."
    relationships = (
        giver.create_one_relationship(recipient),
        recipient.create_one_relationship(giver),
    )
    for relationship, (liking, comfort) in zip(relationships, gains):
        relationship.link_relationship()
        relationship.like = min(100, relationship.like + liking)
        relationship.comfort = min(100, relationship.comfort + comfort)
        relationship.log.append(text)

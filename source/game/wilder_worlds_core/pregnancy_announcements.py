from .hearing_jurisdiction import current_group, member
from .services import rank


REACTIONS = {
    "welcoming": (
        " The nursery cats offer to make room, and talk soon turns to who will help with the kits.",
        " The camp greets the news warmly. Before long, someone is already fetching fresh moss for the nursery.",
        " The nearest Clanmates offer congratulations before the announcement is even finished. The nursery cats begin discussing where to make room.",
    ),
    "wary": (
        " A few cats offer congratulations. Others trade glances and quietly wonder about the other parent.",
        " The nursery offers a place for the kits, though questions about their parentage ripple through camp.",
        " Some Clanmates congratulate the expectant parent. Others wait to see whether the leader will ask another question.",
    ),
    "hostile": (
        " The clearing falls quiet. A few cats ask sharply about the other parent, while others insist the kits should have a place here.",
        " Angry whispers follow the announcement. Some cats suspect a bond beyond the Clan, and the nursery cats remind them that no one has named another parent.",
    ),
}


def reaction(roster, public_bonds):
    kits = sum(rank(member) in ("kitten", "newborn") for member in roster)
    adults = [member.personality for member in roster if member.moons >= 12]
    outlook = sum(
        p.sociability - p.lawfulness - (p.aggression - 8) for p in adults
    ) / max(1, len(adults))
    familiarity = min(4, 2 * public_bonds)
    nursery = min(3, kits * 10 / max(1, len(roster)))
    score = outlook + familiarity + nursery
    if score >= 4:
        return "welcoming"
    if score <= -3:
        return "hostile"
    return "wary"


def public_partner(cat, registry, clan, pairs):
    group = current_group(cat, clan)
    if group is None:
        return False
    if any(cat.ID in pair and current for pair, current in pairs.items()):
        return True
    return any(
        (mate := registry.get(identifier)) is not None
        and not mate.dead
        and not getattr(mate, "faded", False)
        and cat.ID in mate.mate
        and current_group(mate, clan) == group
        for identifier in cat.mate
    )


def add_reaction(
    announcement,
    standard_reaction,
    cat,
    registry,
    choice,
    public_pairs=None,
    *,
    clan,
    defer=False,
):
    group = current_group(cat, clan)
    roster = [clanmate for clanmate in registry.values() if member(clanmate, group)]
    pairs = public_pairs(roster, registry) if public_pairs is not None else {}
    if group is None or public_partner(cat, registry, clan, pairs):
        return announcement + choice(standard_reaction)
    if defer:
        return announcement
    return announcement + choice(REACTIONS[reaction(roster, len(pairs))])


RECEPTION = "ww_pregnancy_reception"


def present(cat, group, game):
    from .services import optional_callback

    away = optional_callback(game, "native.camp.away_on_journey")
    presence = optional_callback(game, "native.camp.physical-presence")
    return (
        member(cat, group)
        and cat.in_camp
        and cat.moons >= 6
        and not cat.not_working()
        and not cat.status.is_lost(group)
        and (away is None or not away(cat))
        and (presence is None or presence()(cat))
    )


def disposition(observer, parent, mood, pairs):
    p = observer.personality
    score = p.sociability - p.lawfulness - (p.aggression - 8)
    score += {"welcoming": 2, "wary": 0, "hostile": -2}[mood]
    relation = observer.relationships.get(parent.ID)
    if relation is not None:
        if relation.trust >= 30 and relation.like >= 20:
            score += 4
        elif min(relation.trust, relation.like) <= -30:
            score -= 3
    if any(observer.ID in pair and current for pair, current in pairs.items()):
        score += 4
    return "welcoming" if score >= 3 else "hostile" if score <= -4 else "wary"


def reception_line(observer, parent, kind, leader, earlier):
    from html import escape

    name, who = escape(str(observer.name)), escape(str(parent.name))
    bond = observer.relationships.get(parent.ID)
    close = bond is not None and min(bond.like, bond.trust) >= 30
    trait = str(getattr(getattr(observer, "personality", None), "trait", ""))
    # Each cat hears the earlier replies in this announcement. No one needs
    # the private pregnancy record to respond to what was said in camp.
    if kind == "welcoming":
        if "welcoming" in earlier:
            if earlier.count(kind) == 2:
                return f"“Leave the moss to me,” {name} offers."
            return f"“And I’ll bring you something to eat,” {name} adds."
        if earlier:
            return f"“Give {who} some room.” {name} flicks a tail toward the nursery. “Want a paw with your nest?”"
        if close:
            return f"“Kits!” {name} presses cheek to cheek with {who}. “Can I help you pick out a nest?”"
        if observer is leader:
            return f"“Congratulations, {who}.” {name} purrs. “Let’s make some room in the nursery.”"
        if trait in ("playful", "childish", "charismatic"):
            return f"“I call first turn telling stories!” {name} announces, grinning at {who}."
        if trait in ("careful", "responsible", "thoughtful"):
            return f"{name} looks toward the nursery. “I'll make sure there’s space before you move in.”"
        return f"{name} brushes shoulders with {who}. “I know just where to find the softest moss.”"
    if kind == "hostile":
        if earlier.count(kind) == 2:
            return f"{name} stalks off without a word of congratulations."
        if "hostile" in earlier:
            return f"{name} gives {who} a long, cold look."
        if "wary" in earlier:
            return f"“Out with it, {who},” {name} snaps. “What aren’t you telling us?”"
        if observer is leader:
            return f"“And who’s the other parent, {who}?” {name} demands."
        if trait in ("quiet", "reserved", "lonesome"):
            return f"{name} steps back from the gathering and says nothing. Their tail is lashing."
        if trait in ("strict", "righteous", "responsible"):
            return f"“We need to know where we stand,” {name} insists. “This concerns the whole Clan.”"
        return f"{name} narrows their eyes at {who}. “Why the secrecy?”"
    if "hostile" in earlier or kind in earlier:
        if earlier.count(kind) == 2:
            return f"{name} opens their mouth, thinks better of it and looks away."
        if kind in earlier:
            return f"{name} glances from one face to the next, ears twitching."
        return f"{name} hesitates. “Well… congratulations, {who}.”"
    if close:
        return f"“I’m happy for you,” {name} murmurs to {who}. “Is there more you wanted to tell me?”"
    return f"{name} looks past {who}. “Is anyone else coming to share the news?”"


def publish(event, parent, owner, game, clan, *, rng):

    from copy import deepcopy
    from integration.quarter_moon.clock import Calendar
    from .hearing_jurisdiction import official
    from .leadership_journey import change
    from .object_graph import Graph
    from .services import history_beginning

    row = clan.pregnancy_data.get(parent.ID)
    if (
        clan is not game.clan
        or row is None
        or RECEPTION in row
        or getattr(event, "cat_dict", {}).get("m_c") is not parent
        or parent.ID not in event.cats_involved
        or "birth_death" not in event.types
        or any("private" in str(kind) for kind in event.types)
        or getattr(event, "_brook_private_news", False)
    ):
        return
    group = current_group(parent, clan)
    if group is None:
        return
    roster = [cat for cat in owner.all_cats.values() if member(cat, group)]
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "interwoven-fates.public-mating-pairs"
    pairs = (
        runtime.get(capability)(roster, owner.all_cats)
        if capability in getattr(runtime, "capabilities", ())
        else {}
    )
    if public_partner(parent, owner.all_cats, clan, pairs):
        event.text = announcement(event, parent, game)
        from .event_records import camp_announcement
        camp_announcement(event, game, group, public=True)
        return
    mood = reaction(roster, len(pairs))
    candidates = [
        cat for cat in roster if cat is not parent and present(cat, group, game)
    ]
    selected = []
    leader = official(owner, clan, group, "leader")
    if any(cat is leader for cat in candidates):
        selected.append(leader)
    close = [
        cat
        for cat in candidates
        if cat is not leader
        and (rel := cat.relationships.get(parent.ID)) is not None
        and rel.like >= 30
        and rel.trust >= 30
    ]

    graph = Graph()
    graph.visit(clan.pregnancy_data)
    graph.object(event)
    graph.object(parent.history)
    for cat in (parent, *candidates):
        graph.object(cat)
        for rel in cat.relationships.values():
            graph.object(rel)
    state = rng.getstate()
    try:
        event.text = announcement(event, parent, game)
        if close:
            selected.append(rng.choice(close))
        remaining = [
            cat for cat in candidates if all(cat is not picked for picked in selected)
        ]
        if remaining:
            represented = {disposition(cat, parent, mood, pairs) for cat in selected}
            contrasting = [
                cat
                for cat in remaining
                if disposition(cat, parent, mood, pairs) not in represented
            ]
            selected.append(rng.choice(contrasting or remaining))
        lines = []
        receipt = dict(
            schema=1,
            subject=parent.ID,
            group=group,
            tick=Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None)).tick,
            outlook=mood,
            reactions=[],
        )
        earlier = []
        for observer in selected:
            kind = disposition(observer, parent, mood, pairs)
            line = reception_line(observer, parent, kind, leader, earlier)
            earlier.append(kind)
            if kind == "welcoming":
                outward, inward = (
                    (("like", 1), ("comfort", 2)),
                    (("trust", 1), ("comfort", 2)),
                )
            elif kind == "hostile":
                outward, inward = (
                    (("trust", -3), ("respect", -2)),
                    (("like", -2), ("comfort", -3)),
                )
            else:
                outward, inward = (("trust", -1),), (("comfort", -1),)
            changes = change(observer, parent, outward, line)
            response = change(parent, observer, inward, line)
            lines.append(line)
            receipt["reactions"].append(
                dict(
                    observer=observer.ID,
                    reaction=kind,
                    text=line,
                    toward_parent=changes,
                    from_parent=response,
                )
            )
        row[RECEPTION] = deepcopy(receipt)
        history_beginning(parent).setdefault(RECEPTION, []).append(deepcopy(receipt))
        if lines:
            event.text += " " + " ".join(lines)
        event.cats_involved = list(
            dict.fromkeys([*event.cats_involved, *(cat.ID for cat in selected)])
        )
        from .event_records import camp_announcement
        camp_announcement(event, game, group, public=True)
    except BaseException:
        graph.restore()
        rng.setstate(state)
        raise


def announcement(event, parent, game):
    from html import escape

    if parent is not game.clan.your_cat:
        return f"{escape(str(parent.name))} tells the Clan they're expecting kits."
    return event.text


def install(pregnancy, owner, game):

    from functools import wraps
    import random

    if getattr(pregnancy, "_ww_public_reception_installed", False):
        raise ValueError("Pregnancy reception was already installed.")
    original = pregnancy.handle_zero_moon_pregnant

    @wraps(original)
    def conceive(cat, other_cat=None, clan=None):
        clan = game.clan if clan is None else clan
        before, start = set(clan.pregnancy_data), len(game.cur_events_list)
        result = original(cat, other_cat, clan)
        for identifier in set(clan.pregnancy_data) - before:
            parent = owner.all_cats[identifier]
            events = [
                event
                for event in game.cur_events_list[start:]
                if getattr(event, "cat_dict", {}).get("m_c") is parent
                and "birth_death" in event.types
            ]
            if len(events) == 1:
                publish(events[0], parent, owner, game, clan, rng=random)
        return result

    pregnancy.handle_zero_moon_pregnant = staticmethod(conceive)
    pregnancy._ww_public_reception_installed = True

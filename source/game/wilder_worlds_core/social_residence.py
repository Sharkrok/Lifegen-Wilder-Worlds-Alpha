from functools import wraps

from .hearing_jurisdiction import current_group


def local_pair(first, second, world):

    groups = [current_group(cat, world) for cat in (first, second)]
    if first.status.is_outsider and second.status.is_outsider:
        from .outsider_regions import location, same_region

        if location(first) is not None and location(second) is not None and not same_region(first, second):
            return False
    if (
        not first.dead
        and not second.dead
        and first.status.is_outsider != second.status.is_outsider
        and second.ID in first.mate
        and first.ID in second.mate
    ):
        return False
    return None in groups or groups[0] == groups[1]


def short_allowed(event, first, second, world):

    return second is None or local_pair(first, second, world)


def candidates(event, cats, first, world):
    return [cat for cat in cats if short_allowed(event, first, cat, world)]


def install_short(owner, game):

    if owner.__dict__.get("_ww_local_social_residence", False):
        return
    native = owner.execute_event

    @wraps(native)
    def execute(self, *args, **kwargs):
        if not short_allowed(self, self.main_cat, self.random_cat, game.clan):
            return None
        return native(self, *args, **kwargs)

    owner.execute_event = execute
    owner._ww_local_social_residence = True


def outsider_promise(first, second, game, *, private=False):
    if second.ID not in first.mate or first.ID not in second.mate:
        return False
    dates = []
    for cat, other in ((first, second), (second, first)):
        book = cat.history.beginning or {}
        rows = book.get("brook_outsider_mates") if isinstance(book, dict) else None
        row = rows.get(other.ID) if isinstance(rows, dict) else None
        if (
            not isinstance(row, dict)
            or type(row.get("since")) is not int
            or not 0 <= row["since"] <= game.clan.age
            or row.get("status", "active") != "active"
            or (private and row.get("revealed"))
        ):
            return False
        dates.append(row["since"])
    return dates[0] == dates[1]


MOVING_ON = "ww_moving_on"


def moving_on(cat, owner, game, rng, chance):
    known = border_service(game, "mate-known")
    for identifier in tuple(cat.mate):
        other = owner.all_cats.get(identifier)
        if other is None:
            cat.mate.remove(identifier)
            continue
        if other.no_mates or "grief stricken" in cat.illnesses:
            continue
        if other.dead:
            if other.dead_for < 4:
                continue
        elif not other.status.is_outsider or outsider_promise(cat, other, game):
            continue
        if rng.random() <= chance:
            yield other, known is None or known(cat, other, game.clan.your_cat, owner, game)


def home_mates(cat, owner, game=None):
    known = border_service(game, "mate-known")
    return [
        other for identifier in dict.fromkeys(cat.mate)
        if (other := owner.all_cats.get(identifier)) is not None
        and other.status.alive_in_player_clan
        and (known is None or known(cat, other, game.clan.your_cat, owner, game))
    ]


def mate_words(text, first, second, game, owner):
    for token, cat in (("m_c", first), ("r_c", second)):
        names_key, noun_key = f"[{token}_mates]", f"({token}_mate/mates)"
        if names_key not in text and noun_key not in text:
            continue
        names = [str(other.name) for other in home_mates(cat, owner, game)]
        if len(names) > 2:
            group = ", ".join(names[:-1]) + ", and " + names[-1]
        else:
            group = " and ".join(names) or "the others"
        text = text.replace(names_key, group).replace(noun_key, "mates" if len(names) > 1 else "mate")
    return text


def mate_text(key, poly, first, second, world, rng):

    groups = [current_group(cat, world) for cat in (first, second)]
    if (
        not first.dead
        and not second.dead
        and first.status.is_outsider != second.status.is_outsider
        and any(group is not None for group in groups)
    ):
        outcomes = {
            "rejected": "Away from camp, m_c asks r_c to become mates. r_c does not return those feelings, and they go their separate ways.",
            "makeup_fail": "m_c meets r_c away from camp and asks to be mates again. r_c refuses to renew their partnership.",
            "high_romantic_makeup": "Away from camp, m_c and r_c talk through their separation and choose to become mates again. They still have separate homes to return to.",
            "low_romantic_makeup": "m_c and r_c renew their promise after a quiet conversation away from camp. Each keeps their own home.",
            "like_to_romance": "Meeting away from camp, m_c and r_c admit their friendship has grown into love. They choose to be mates while keeping their separate lives.",
            "high_romantic": "m_c and r_c meet away from camp and promise themselves to each other. Their new partnership does not change where either cat lives.",
            "low_romantic": "Away from camp, m_c and r_c exchange a hesitant promise as mates before going their separate ways.",
        }
        if key not in outcomes:
            raise ValueError("This outsider mate decision has no contextual account.")
        return outcomes[key]
    if None in groups or groups[0] == groups[1]:
        return None
    if key == "rejected":
        options = (
            "At the border, m_c asks r_c to become mates, but r_c does not return those feelings. They leave for their separate Clans.",
            "m_c finds a quiet moment at the border to confess to r_c. The answer is no, and m_c heads home alone.",
        )
    elif key == "makeup_fail":
        options = (
            "m_c meets r_c at the border and asks to be mates again. r_c refuses; they return to their separate Clans without renewing their promise.",
            "At the border, m_c admits to missing their old relationship. r_c does not want to try again, and they part without reconciling.",
        )
    elif key in ("high_romantic_makeup", "low_romantic_makeup"):
        options = (
            "m_c and r_c meet at the border to talk through their separation. They choose to become mates again, although they still have different Clans to return to.",
            "“I still come to the border every night,” m_c admits. “I know,” r_c whispers. “So do I.” Before they part, they agree to be mates again.",
        )
    elif key == "like_to_romance":
        options = (
            "At the border, m_c and r_c admit that their friendship has grown into love. They choose each other as mates before returning to their separate Clans.",
            "m_c and r_c linger at the border, reluctant to end their conversation. This time they part as mates, with the distance between their Clans still ahead of them.",
        )
    elif key in ("high_romantic", "low_romantic"):
        cautious = any(
            str(cat.personality.trait).casefold()
            in ("careful", "nervous", "reserved", "responsible", "loyal")
            for cat in (first, second)
        )
        options = (
            (
                "At the border, m_c and r_c exchange a hesitant promise as mates. Neither can ignore the loyalties waiting in their separate Clans.",
            )
            if cautious
            else (
                "“Same place tomorrow?” m_c asks as they part at the border. “Of course,” r_c purrs. “We’re mates now, aren’t we?”",
                "“Will you be my mate?” m_c asks at the border. r_c leans across the scent line to touch noses. “I thought you’d never ask.”",
            )
        )
    else:
        raise ValueError("This cross-Clan mate decision has no contextual account.")
    return rng.choice(options)


def _relation(one, two):
    if two.ID not in one.relationships:
        one.create_one_relationship(two)
    return one.relationships[two.ID]


def _credit_exchange(first, second, text, first_changes, second_changes):
    changes = {}
    for cat, other, deltas in (
        (first, second, first_changes),
        (second, first, second_changes),
    ):
        relation = _relation(cat, other)
        actual = changes[cat.ID] = {}
        for stat, delta in deltas.items():
            before = getattr(relation, stat)
            target = max(0 if stat == "romance" else -100, min(100, before + delta))
            if target != before:
                setattr(relation, stat, target)
            actual[stat] = getattr(relation, stat) - before
        relation.log.append(text)
    return changes


def reaction_kind(mate, partner, new_partner):
    from scripts.game_structure import constants
    from scripts.events_module.relationship.romantic_events import RomanticEvents

    rel = _relation(mate, partner)
    config = constants.CONFIG["mates"]["poly"]
    conditions = (
        (mate, partner, "current_mate_condition"),
        (partner, mate, "current_mate_condition"),
        (mate, new_partner, "mates_to_each_other"),
        (new_partner, mate, "mates_to_each_other"),
    )
    allowed = all(
        (opinion := a.relationships.get(b.ID)) is not None
        and RomanticEvents.relationship_fulfill_condition(opinion, config[key])
        for a, b, key in conditions
    )
    trait = str(mate.personality.trait).lower()
    trust = rel.trust
    bond = (rel.like + rel.romance + rel.comfort) / 3
    unforgiving = trait in ("vengeful", "bloodthirsty", "strict", "cold", "jealous")
    if (
        trust < 25
        or bond < 30
        or (unforgiving and trust < 55)
    ):
        return "breakup"
    if allowed and trust >= 50 and bond >= 45 and not unforgiving:
        return "welcome"
    return "argument"


def _breakup(mate, partner, text):
    fields = ("romance", "like", "trust", "comfort")
    opinions = {
        cat.ID: _relation(cat, other)
        for cat, other in ((mate, partner), (partner, mate))
    }
    before = {
        identifier: {stat: getattr(rel, stat) for stat in fields}
        for identifier, rel in opinions.items()
    }
    mate.unset_mate(partner, breakup=True, fight=True)
    for rel in opinions.values():
        rel.log.append(text)
    return {
        identifier: {
            stat: getattr(rel, stat) - before[identifier][stat] for stat in fields
        }
        for identifier, rel in opinions.items()
    }


def _react(mate, partner, new_partner, kind, *, private=False, promised=True, alternate=False, together=False):
    if kind == "breakup":
        accusation = (
            f"“You called {new_partner.name} your mate while you were still sharing my nest,”"
            if promised
            else f"“So that’s where you went. To see {new_partner.name},”"
        )
        text = f'{accusation} {mate.name} tells {partner.name}. “Find somewhere else to sleep. We’re through.”'
        if alternate:
            text = (
                f'“Go on, then. Go back to {new_partner.name}.” '
                f'{mate.name} won’t look at {partner.name}. “You and I are done.”'
            )
        account = "The argument ended in a breakup." if private else text
        local = _breakup(mate, partner, account)
        outside = ({"trust": -6, "like": -4}, {"comfort": -4})
    elif kind == "welcome":
        text = (
            f'“I can see why you love {new_partner.name},” {mate.name} says at last. '
            f'“But why couldn’t you tell me, {partner.name}?” '
            f'When they settle down for the night, {mate.name} leaves room for two.'
        )
        if alternate:
            text = (
                f'{mate.name} leans against {partner.name}. '
                f'“I’m glad you’ve got {new_partner.name}. Just promise me I won’t '
                'be the last to know next time.”'
            )
        account = "It took a long talk to clear the air." if private else text
        local = _credit_exchange(
            mate, partner, account, {"trust": -6}, {"comfort": -2}
        )
        outside = ({"trust": -2}, {"comfort": -2})
    else:
        text = (
            f'“How many nights did I wait up for you while you were with {new_partner.name}?” '
            f'{mate.name} pulls away from {partner.name}. “I’m still your mate. '
            'That doesn’t mean I want you in my nest tonight.”'
        )
        if alternate:
            text = (
                f'“How long, {partner.name}?” {mate.name} flicks an ear impatiently. '
                f'“I know about {new_partner.name}. I want to know how long you’ve been lying to me.”'
            )
        if not promised:
            text = (
                f'“Did you think I wouldn’t hear about you and {new_partner.name}?” '
                f'{mate.name} pulls away from {partner.name}. “Don’t. I want to sleep alone tonight.”'
                if not alternate else
                f'{mate.name} cuts {partner.name} off. “I already know about {new_partner.name}. '
                'I want to hear you say it.”'
            )
        account = "A bitter argument left things strained." if private else text
        local = _credit_exchange(
            mate, partner, account, {"trust": -15, "comfort": -8}, {"comfort": -3}
        )
        outside = ({"trust": -5}, {"comfort": -3})
    foreign = _credit_exchange(mate, new_partner, account, *outside) if together else {}
    return text, {"existing_partners": local, "cross_clan": foreign}


def home_mate_reactions(
    first, second, cats, game, reactions, *, witness=None, promised=True
):
    home = current_group(first, game.clan)
    away = current_group(second, game.clan)
    if home is None or away is None or (promised and home == away):
        return
    for partner, other, group in ((first, second, home), (second, first, away)):
        for identifier in dict.fromkeys(partner.mate):
            mate = cats.get(identifier)
            key = f"{partner.ID}|{identifier}"
            if (
                key in reactions
                or mate is other
                or mate is partner
                or (witness is not None and mate is not witness)
                or current_group(mate, game.clan) != group
                or partner.ID not in mate.mate
            ):
                continue
            kind = reaction_kind(mate, partner, other)
            text, changes = _react(
                mate, partner, other, kind, private=promised or witness is not None, promised=promised,
                together=mate is witness,
                alternate=any(row["reaction"] == kind for row in reactions.values()),
            )
            reactions[key] = dict(moon=game.clan.age, reaction=kind)
            yield [mate, partner, other], text, dict(
                reaction=kind, affair=True, relationship_changes=changes
            )


def border_service(game, action):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    name = "interwoven-fates." + action
    return runtime.get(name) if name in getattr(runtime, "capabilities", ()) else None


def public_separation(first, second, game):
    if second.ID in first.mate or first.ID in second.mate:
        return
    for cat, former in ((first, second), (second, first)):
        edge = cat.relationships.get(former.ID)
        if edge is not None:
            edge.mate = False
    if first.dead or second.dead or not getattr(game, "clan", None):
        return
    close = border_service(game, "public-separation")
    if close:
        home, away = current_group(first, game.clan), current_group(second, game.clan)
        if home is not None and away is not None and home != away:
            close(first, second)


HOME_REACTION = "ww_home_mate_reaction"


def household_news(cats, text, details, game):
    from scripts.event_class import Single_Event
    from .clan_relations import groups
    from .event_records import camp_announcement, clan_notice
    from .life_events import brook_record_life

    mate, partner, other = cats
    home = current_group(partner, game.clan)
    here = groups(game.clan).get(home)
    ids = [mate.ID, partner.ID, other.ID]
    brook_record_life(
        cats, game.clan.age, getattr(here, "name", game.clan.name),
        "cross_clan_mate_reaction", text, details, recipients=ids[:2],
    )
    viewer = getattr(game.clan, "your_cat", None)
    if home is None or current_group(viewer, game.clan) != home:
        return
    tags = ["relation", "other_clans", "misc"]
    if viewer is mate or viewer is partner:
        tags.append(HOME_REACTION)
    else:
        ids = ids[:2]
        if details["reaction"] == "breakup":
            text = f"{mate.name} has moved out of the nest they shared with {partner.name}. They’re no longer mates."
        elif details["reaction"] == "argument":
            text = f"{partner.name} tries to sit beside {mate.name}. Without a word, {mate.name} gets up and moves away."
        else:
            text = f"{mate.name} lifts the edge of the nest to let {partner.name} curl up beside them."
    event = Single_Event(text, tags, ids)
    if viewer is not mate and viewer is not partner:
        camp_announcement(event, game, home)
    else:
        clan_notice(event, game, home)
    game.cur_events_list.append(event)


def mate_notice(event, first, second, game, group, *, reported=False):
    if (event is None or "relation" not in event.types
            or any("private" in kind for kind in event.types)
            or not {first.ID, second.ID} <= set(event.cats_involved)):
        return
    from html import escape
    from .event_records import camp_announcement

    viewer = game.clan.your_cat
    if viewer is not first and viewer is not second:
        names = f"{escape(str(first.name))} and {escape(str(second.name))}"
        event.text = (f"Word reaches camp that {names} have become mates."
                      if reported else f"{names} tell the Clan they've become mates.")
    camp_announcement(event, game, group, public=True)


def public_mates(first, second, owner, game):

    if second.ID not in first.mate or first.ID not in second.mate:
        return
    home, away = current_group(first, game.clan), current_group(second, game.clan)
    if home is None or away is None:
        return
    events = getattr(game, "cur_events_list", ())
    event = events[-1] if events else None
    if home == away:
        mate_notice(event, first, second, game, home)
        return
    announce = border_service(game, "public-mates")
    if announce and announce(first, second, owner, game):
        group = current_group(game.clan.your_cat, game.clan)
        if group in (home, away):
            mate_notice(event, first, second, game, group, reported=True)
        return
    for cats, text, details in home_mate_reactions(first, second, owner.all_cats, game, {}):
        household_news(cats, text, details, game)

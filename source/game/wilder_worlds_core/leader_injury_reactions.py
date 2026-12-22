import re

FIELDS = {"like": 15, "trust": 20, "respect": 15, "comfort": 10}
EXEMPT_TRAITS = {
    "bloodthirsty",
    "cold",
    "vengeful",
    "sneaky",
    "arrogant",
    "dark-minded",
}


def responsible(text, leader, aliases=()):
    names = [str(leader.name).lower(), *aliases]
    token = r"(?<!\w)(?:" + "|".join(re.escape(name) for name in names) + r")(?!\w)"
    text = str(text).lower()
    return bool(
        re.search(
            token
            + r"(?:'s)?[^.!?]{0,65}(?:harsh training|poor judg(?:e)?ment|reckless (?:orders|decision|training))",
            text,
        )
        or re.search(r"harsh training[^.!?]{0,65}" + token, text)
        or re.search(r"(?:ordered by|orders from|encouraged by)\s+" + token, text)
        or re.search(token + r"'s orders", text)
        or re.search(token + r"[^.!?]{0,65}encouraged[^.!?]{0,80}attack", text)
    )


def exempt(cat):
    personality = cat.personality
    return (
        str(personality.trait).lower() in EXEMPT_TRAITS
        or getattr(personality, "lawfulness", 8) <= 4
        and getattr(personality, "aggression", 8) >= 11
    )


def snapshot(cats):
    return {
        str(cat.ID): (
            set(cat.injuries),
            {
                str(ident): {field: getattr(relation, field) for field in FIELDS}
                for ident, relation in cat.relationships.items()
            },
        )
        for cat in cats
        if cat is not None
    }


def office(cat):
    if cat is None:
        return False
    rank = getattr(cat.status, "rank", None)
    return str(getattr(rank, "value", rank)) in ("leader", "deputy")


def apply(cats, before, text, mapping, *, source=None, accountable=None):
    reactions = []
    for leader in {
        str(cat.ID): cat
        for cat in mapping.values()
        if office(cat) or cat is not None and cat is accountable
    }.values():
        aliases = [key for key, cat in mapping.items() if cat is leader]
        if leader is not accountable and not responsible(text, leader, aliases):
            continue
        for cat in cats:
            if cat is None or cat is leader or cat.dead or str(cat.ID) not in before:
                continue
            old_injuries, old_relations = before[str(cat.ID)]
            added = sorted(set(cat.injuries) - old_injuries)
            if not added:
                continue
            from .murder_confessions import record_injury

            record_injury(cat, leader, added, text, source)
            prior = old_relations.get(str(leader.ID), dict.fromkeys(FIELDS, 0))
            if str(leader.ID) not in cat.relationships:
                cat.create_one_relationship(leader)
            relation = cat.relationships[str(leader.ID)]
            if exempt(cat):
                for field, value in prior.items():
                    setattr(relation, field, max(value, getattr(relation, field)))
                continue
            for field, amount in FIELDS.items():
                setattr(
                    relation,
                    field,
                    max(-100, min(getattr(relation, field), prior[field] - amount)),
                )
            message = (
                f"{cat.name} resents {leader.name} and feels less safe around them."
            )
            relation.log.append(message)
            if source is not None:
                if cat.history.beginning is None:
                    cat.history.beginning = {}
                cat.history.beginning.setdefault(
                    "ww_leader_injury_reactions", []
                ).append(
                    dict(
                        source=source,
                        responsible=str(leader.ID),
                        injuries=added,
                        text=message,
                        before=prior,
                        after={field: getattr(relation, field) for field in FIELDS},
                    )
                )
            reactions.append(dict(cat=cat, leader=leader, text=message))
    return reactions


def short(event, game, native, other_clan=None, *, injury_residence=None):
    cats = [cat for cat in (event.main_cat, event.random_cat) if cat is not None]
    before = snapshot(cats)
    previous_events = {id(row) for row in game.cur_events_list}
    result = native(other_clan, injury_residence=injury_residence)
    from integration.core_features.lesson_support import clock
    from .directed_training import accountable_actor

    reactions = apply(
        cats,
        before,
        event.text,
        {"m_c": event.main_cat, "r_c": event.random_cat},
        source=dict(kind="short_event", event=event.event_id, clock=list(clock(game))),
        accountable=accountable_actor(event),
    )
    if reactions:
        involved = {str(row[key].ID) for row in reactions for key in ("cat", "leader")}
        sources = [
            row
            for row in game.cur_events_list
            if id(row) not in previous_events
            and involved.issubset({str(ident) for ident in row.cats_involved})
        ]
        message = " ".join(row["text"] for row in reactions)
        if sources:
            source = sources[-1]
            source.text = source.text.rstrip() + " " + message
            source.types = list(dict.fromkeys([*source.types, "relation"]))
        else:
            from scripts.event_class import Single_Event

            game.cur_events_list.append(
                Single_Event(message, ["relation"], sorted(involved))
            )
    return result


def patrol_actor(outcome, patrol):

    event = patrol.patrol_event
    if (
        event.patrol_id in ("gen_train_fightingskill1", "gen_train_fightingskill2")
        and len(event.fail_outcomes) > 5
        and outcome is event.fail_outcomes[5]
    ):
        return outcome.stat_cat
    return None


def patrol(outcome, patrol, chosen_lifegen_cats, game, native):
    cats = list(patrol.patrol_cats)
    before = snapshot(cats)
    result = native(patrol, chosen_lifegen_cats)
    from integration.core_features.lesson_support import clock

    reactions = apply(
        cats,
        before,
        result[0],
        {
            "p_l": patrol.patrol_leader,
            "r_c": patrol.random_cat,
            "s_c": outcome.stat_cat,
        },
        source=dict(
            kind="patrol", event=patrol.patrol_event.patrol_id, clock=list(clock(game))
        ),
        accountable=patrol_actor(outcome, patrol),
    )
    reactions = [row for row in reactions if row["leader"] in cats and not row["leader"].dead]
    if not reactions:
        return result
    from dialogue.voices import disposition

    narrative, effects, details, art = result
    details = dict(details)
    actor = game.clan.your_cat
    for row in reactions:
        cat, leader = row["cat"], row["leader"]
        if actor is cat:
            row["text"] = f"You flinch at the sound of {leader.name}’s voice."
        elif actor is leader:
            row["text"] = f"{cat.name} draws back when you move closer."
        elif disposition(cat, leader) == "hostile":
            row["text"] = f"{cat.name} bares their teeth at {leader.name}."
        else:
            row["text"] = f"{cat.name} keeps a tail-length away from {leader.name}."
        prior_log = details.get(cat, "")
        details[cat] = (prior_log + "<br><br>" if prior_log else "") + row["text"]
    return (
        narrative.rstrip() + " " + " ".join(row["text"] for row in reactions),
        effects,
        details,
        art,
    )

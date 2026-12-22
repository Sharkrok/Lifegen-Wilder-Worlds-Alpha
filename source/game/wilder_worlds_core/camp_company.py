from hashlib import sha256

from . import social_news as news
from .hearing_jurisdiction import current_group
from .services import history_beginning, rank


KEY = "ww_camp_company"
EXPECTATIONS = "ww_family_expectations"
ACTIVITIES = {
    "nursery": ("Play with a moss ball", "[You roll a moss ball towards t_c, who bats it back. Before long you are both chasing it around the nursery.]", "[t_c nudges the moss ball back to you.] I want to play something else right now."),
    "family": ("Sit together", "[You settle close to t_c and spend a quiet moment together, watching camp go about its day.]", "I need a little time to myself today. Perhaps later?"),
    "mates": ("Spend some quiet time together", "[t_c makes room next to them, and you settle together for a little while.]", "I have quite a bit on my mind. Can we sit together another time?"),
    "grooming": ("Offer to groom their fur", "[t_c sits beside you as you smooth their fur. When you are done, they reach over to tidy a tuft of yours.]", "Thanks, but I'd rather do it myself today."),
    "stories": ("Talk about the old camp", "[You and t_c spend a while talking about life in camp long ago.]", "Another time, perhaps. I've had a rather long day."),
    "company": ("Help with bedding", "[You and t_c shake loose pieces of moss from the bedding and tuck the fresh clumps into place.]", "I think I've nearly finished on my own, but thank you for offering."),
}
RECORDS = {
    "nursery": "played with a moss ball",
    "family": "sat together near their den",
    "mates": "spent a quiet moment together",
    "grooming": "groomed each other",
    "stories": "talked about camp long ago",
    "company": "tidied their bedding together",
}
GROUP_ACTIVITIES = {
    "group_stories": ("Trade stories", "traded stories in the clearing",
                      "You take turns telling stories. By the end, even the most serious account has turned into something funny.", {"like": 3, "comfort": 2}),
    "group_game": ("Play a pebble game", "played a pebble game together",
                   "You scratch a line in the dirt and take turns flicking pebbles over it. Everyone has a different opinion about where the line ought to be.", {"like": 4, "respect": 1}),
    "group_bedding": ("Tidy bedding together", "tidied the camp bedding together",
                      "You carry loose moss out of the dens, finding time to chat between trips. The job goes much faster with three pairs of paws.", {"respect": 3, "trust": 2}),
}


def records(player, now):
    rows = (player.history.beginning or {}).get(KEY, [])
    if not isinstance(rows, list):
        return None
    valid = [row for row in rows if isinstance(row, dict) and type(row.get("tick")) is int
             and 0 <= now - row["tick"] <= 8 and isinstance(row.get("other"), str)
             and isinstance(row.get("group"), str)
             and isinstance(row.get("thread"), str) and type(row.get("stage")) is int
             and 0 <= row["stage"] <= 2 and isinstance(row.get("kind"), str)
             and row["kind"] in (*ACTIVITIES, *GROUP_ACTIVITIES) and type(row.get("warm")) is bool
             and (row["kind"] not in GROUP_ACTIVITIES or isinstance(row.get("third"), str))]
    return valid


def kind(player, speaker):
    from .close_gifts import known_family

    if max(player.moons, speaker.moons) < 6:
        return "nursery"
    if min(player.moons, speaker.moons) < 6:
        if known_family(player, speaker):
            return "family"
        if rank(speaker) == "elder" and player.moons >= 3:
            return "stories"
        return None
    if player.ID in speaker.mate and speaker.ID in player.mate:
        return "mates"
    if known_family(player, speaker):
        return "family"
    if "elder" in (rank(player), rank(speaker)):
        return "stories"
    bond = speaker.relationships.get(player.ID)
    if bond and bond.like >= 25 and bond.comfort >= 15:
        return "grooming"
    return "company"


def offer(speaker, player, owner, game):
    from .recovery_moments import present, contagious

    if not news.eligible(speaker, player, owner, game):
        return None
    group = current_group(player, game.clan)
    if not group or group != current_group(speaker, game.clan):
        return None
    if any(not present(cat, owner, game) or contagious(cat) or cat.not_working() for cat in (speaker, player)):
        return None
    now = news.tick(game)
    rows = records(player, now)
    if rows is None:
        return None
    today = [row for row in rows if row["tick"] == now]
    occupied = {identifier for row in today for identifier in (row["other"], row.get("third"))}
    if len(today) >= 5 or speaker.ID in occupied:
        return None
    activity = kind(player, speaker)
    if not activity:
        return None
    previous = next((row for row in reversed(rows) if row["other"] == speaker.ID and row["kind"] == activity
                     and row["group"] == group and now - row["tick"] <= 4), None)
    ticket = dict(label=ACTIVITIES[activity][0] + ".", tick=now, other=speaker.ID, group=group,
                  kind=activity, previous=previous)
    if min(player.moons, speaker.moons) >= 6 and player.ID in speaker.relationships and speaker.ID in player.relationships:
        from random import Random

        candidates = []
        for other in owner.all_cats.values():
            if (other in (player, speaker) or other.ID in occupied or other.moons < 6
                    or current_group(other, game.clan) != group or not news.eligible(other, player, owner, game)
                    or not present(other, owner, game) or contagious(other) or other.not_working()):
                continue
            edges = [cat.relationships.get(partner.ID) for cat, partner in
                     ((speaker, other), (other, speaker), (player, other), (other, player))]
            if all(edge is not None and edge.like >= 5 and edge.trust >= 0 for edge in edges):
                candidates.append(other)
        if candidates:
            previous_group = next((row for row in reversed(rows) if speaker.ID in (row["other"], row.get("third"))
                                   and row["kind"] in GROUP_ACTIVITIES and row["warm"] and row["group"] == group), None)
            familiar = next((other for other in candidates if previous_group and other.ID in
                             (previous_group["other"], previous_group.get("third"))), None)
            rng = Random(f"{player.ID}:{speaker.ID}:{now}:company")
            ticket["third"] = (familiar or rng.choice(sorted(candidates, key=lambda cat: cat.ID))).ID
    return ticket


def expectation(player, other, group):
    book = (player.history.beginning or {}).get(EXPECTATIONS, {})
    row = book.get(other) if isinstance(book, dict) else None
    if (isinstance(row, dict) and row.get("group") == group and type(row.get("tick")) is int
            and row.get("wish") in ("company", "space") and row.get("answer") in ("agree", "decline")):
        return row
    return None


def family_topic(speaker, player, ticket):
    from dialogue.voices import disposition, voice

    if ticket["kind"] not in ("mates", "family") or min(speaker.moons, player.moons) < 12:
        return None
    if not isinstance((player.history.beginning or {}).get(EXPECTATIONS, {}), dict):
        return None
    previous = expectation(player, speaker.ID, ticket["group"])
    if previous and ticket["tick"] - previous["tick"] < 3:
        return None
    bond = speaker.relationships.get(player.ID)
    if bond is None:
        return None
    stance = disposition(speaker, player)
    wants_space = stance in ("guarded", "hostile") or ("reserved" in voice(speaker.personality.trait) and bond.comfort < 20)
    if wants_space:
        return "space", "Sometimes I'd like to have a little time to myself. I hope you can understand that."
    if previous and previous["wish"] == "company" and previous["answer"] == "agree" and not previous.get("fulfilled"):
        return "company", "We talked about finding a quiet moment in camp. I'd still like to do that, if we can."
    if ticket["previous"] and ticket["previous"]["warm"]:
        return "company", "I liked the time we spent together the other day. Could we do that a little more often?"
    return "company", "I'd like a little more time together when we can manage it. Even just sitting and talking would be nice."


def conversation(speaker, player, owner, game, ticket):
    from .social_news_ui import META, choice

    if not ticket or ticket != offer(speaker, player, owner, game):
        return {META: {}, "intro": ["[You decide to find them another time.]"]}
    block = {META: {"camp_company": ticket}, "intro": ["[You have a little time before camp gets busy again.]"],
             "intro_choices": {"spend": choice(ticket["label"], "spend"), "leave": choice("Leave them to their day.", "leave")},
             "spend": ["[You decide to find them another time.]"], "leave": ["[You go about your day.]"]}
    if third := owner.all_cats.get(ticket.get("third")):
        block["intro_choices"]["group"] = choice(f"Invite {third.name} to join you.", "group")
        block["group"] = [f"[You spot {third.name} nearby. What would you like to do together?]"]
        block["group_choices"] = {key: choice(values[0] + ".", key) for key, values in GROUP_ACTIVITIES.items()}
        block["group_choices"]["leave"] = choice("Leave them to their day.", "leave")
        for key in GROUP_ACTIVITIES:
            block[key] = ["[You decide to find them another time.]"]
    topic = family_topic(speaker, player, ticket)
    if topic:
        wish, opening = topic
        agree = "Of course. I'll give you some space." if wish == "space" else "Let's make time for one another."
        decline = "I'd rather spend more time with you." if wish == "space" else "I have other things I need to do."
        block["intro_choices"]["expectations"] = choice("Ask how things have been.", "expectations")
        block["expectations"] = [opening]
        block["expectations_choices"] = {"agree": choice(agree, "agree"), "decline": choice(decline, "decline")}
        block["agree"] = ["Thank you for understanding."]
        block["decline"] = ["I hear you."]
    return block


def discuss(speaker, player, owner, game, ticket, answer):
    from random import Random
    from .leadership_journey import savepoint
    from .life_events import brook_record_life
    from integration.quarter_moon.rewards import apply

    if (answer not in ("agree", "decline") or not ticket or getattr(game, "_ww_weekly_turn_processing", False)
            or ticket != offer(speaker, player, owner, game)):
        return "Let's talk about it another time."
    topic = family_topic(speaker, player, ticket)
    if topic is None:
        return "Let's talk about it another time."
    wish, _ = topic
    now = ticket["tick"]
    with savepoint(owner, game, Random(now), participants=(player, speaker), history_participants=(player, speaker),
                   journal_readonly=("records", "snapshot", "backup")):
        row = dict(tick=now, group=ticket["group"], wish=wish, answer=answer)
        history_beginning(player).setdefault(EXPECTATIONS, {})[speaker.ID] = row
        text = f"{speaker.name} told {player.name} they would like {'more time together' if wish == 'company' else 'more time to themselves'}."
        text += f" {player.name} {'agreed to try' if answer == 'agree' else 'said they felt differently'}."
        bond = speaker.relationships[player.ID]
        apply(game, bond, "trust" if answer == "agree" else "comfort", 4 if answer == "agree" else -4)
        bond.log.append(text)
        brook_record_life([player, speaker], game.clan.age, game.clan.name, "Family conversation", text,
                          dict(ww_tick=now, **row), f"family-expectation:{player.ID}:{speaker.ID}:{now}", observers=[player.ID, speaker.ID])
    if wish == "space":
        return "Thank you. I'll come and find you when I'm ready." if answer == "agree" else "I understand, but I still need some quiet."
    return "I'm looking forward to it." if answer == "agree" else "All right. I suppose we'll find a chance when we can."


def spend(speaker, player, owner, game, ticket):
    from random import Random
    from dialogue.voices import voice
    from .camp_life import KIND
    from .life_events import brook_record_life
    from .leadership_journey import savepoint
    from .neighbor_life import Native
    from integration.quarter_moon.rewards import apply

    if not ticket or getattr(game, "_ww_weekly_turn_processing", False) or ticket != offer(speaker, player, owner, game):
        return "[You decide to find them another time.]"
    activity, previous, now = ticket["kind"], ticket["previous"], ticket["tick"]
    continuing = previous is not None and previous["stage"] < 2
    stage = previous["stage"] + 1 if continuing else 0
    thread = previous["thread"] if continuing else f"personal-camp:{player.ID}:{speaker.ID}:{now}"
    bond = speaker.relationships.get(player.ID)
    feeling = bond.like + bond.trust + bond.comfort if bond else 0
    traits = voice(speaker.personality.trait)
    chance = .70 + feeling / 400 + (.08 if traits & {"playful", "gentle", "compassionate"} else 0)
    chance -= .12 if traits & {"reserved", "abrasive"} else 0
    if continuing:
        chance += .08 if previous["warm"] else -.08
    rng = Random(sha256(thread.encode() + str(now).encode()).digest())
    warm = rng.random() < max(.15, min(.95, chance))
    agreement = expectation(player, speaker.ID, ticket["group"])
    active_agreement = agreement and 0 <= now - agreement["tick"] <= 4 and agreement["answer"] == "agree" and not agreement.get("fulfilled")
    needs_space = active_agreement and agreement["wish"] == "space" and now - agreement["tick"] < 2
    if needs_space:
        warm = False
    _, accepted, refused = ACTIVITIES[activity]
    line = accepted if warm else refused
    if continuing and warm and previous["warm"]:
        line += " [t_c seems pleased to be spending time with you again.]"
    if needs_space:
        line = "Remember what we talked about? I'd still like some time to myself."
    fulfilled = active_agreement and agreement["wish"] == "company" and warm
    if fulfilled:
        line += " I'm glad we found that time together, like we talked about."
    text = (f"{player.name} and {speaker.name} {RECORDS[activity]}."
            if warm else f"{player.name} offered to spend some time with {speaker.name}, who preferred to do something else.")
    with savepoint(owner, game, rng, participants=(player, speaker), history_participants=(player, speaker),
                   journal_readonly=("records", "snapshot", "backup")):
        relation = Native(game).relation(speaker, player)
        if warm:
            apply(game, relation, "like", 4)
            apply(game, relation, "comfort", 4)
        if fulfilled:
            agreement["fulfilled"] = now
            apply(game, relation, "trust", 4)
        elif needs_space:
            apply(game, relation, "comfort", -4)
        relation.log.append(text)
        row = dict(tick=now, other=speaker.ID, group=ticket["group"], thread=thread, stage=stage, kind=activity, warm=warm)
        history_beginning(player)[KEY] = records(player, now) + [row]
        brook_record_life([player, speaker], game.clan.age, game.clan.name, KIND, text,
                          dict(tick=now, ww_tick=now, thread=thread, topic=activity, stage=stage, warm=warm,
                               actors=[player.ID, speaker.ID]), thread + f":{stage}", observers=[player.ID, speaker.ID])
    return line


def spend_group(speaker, player, owner, game, ticket, activity):
    from random import Random
    from dialogue.voices import voice
    from integration.quarter_moon.rewards import apply
    from .camp_life import KIND
    from .leadership_journey import savepoint
    from .life_events import brook_record_life
    from .neighbor_life import Native

    if (activity not in GROUP_ACTIVITIES or not ticket or not ticket.get("third")
            or getattr(game, "_ww_weekly_turn_processing", False) or ticket != offer(speaker, player, owner, game)):
        return "[You decide to look for them another time.]"
    third = owner.all_cats[ticket["third"]]
    cats = (player, speaker, third)
    now = ticket["tick"]
    group = ticket["group"]
    previous = next((row for row in reversed(records(player, now)) if row["kind"] == activity
                     and {row["other"], row.get("third")} == {speaker.ID, third.ID} and row["group"] == group), None)
    rng = Random(f"{player.ID}:{speaker.ID}:{third.ID}:{now}:{activity}")
    reluctant = None
    for cat, companion in ((speaker, third), (third, speaker)):
        agreement = expectation(player, cat.ID, group)
        if agreement and agreement["wish"] == "space" and agreement["answer"] == "agree" and now - agreement["tick"] < 2:
            reluctant = cat
            break
        own, other = cat.relationships[player.ID], cat.relationships[companion.ID]
        chance = .65 + (own.like + own.trust + other.like + other.trust) / 550
        if activity == "group_game" and "playful" in voice(cat.personality.trait):
            chance += .12
        if rng.random() >= max(.20, min(.97, chance)):
            reluctant = cat
            break
    _, description, accepted, effects = GROUP_ACTIVITIES[activity]
    warm = reluctant is None
    thread = f"personal-camp-group:{player.ID}:{speaker.ID}:{third.ID}:{now}"
    if warm:
        text = f"{player.name}, {speaker.name} and {third.name} {description}."
        line = "[" + accepted + "]"
        if previous and previous["warm"]:
            if activity == "group_game":
                line = f"[{third.name} asks for a rematch, and {speaker.name} scratches a fresh line in the dirt. You play several rounds together.]"
            elif activity == "group_stories":
                line = f"[{speaker.name} asks if you remember where you left off last time. {third.name} insists on hearing the rest. You settle in together.]"
            else:
                line = f"[{third.name} brings extra moss for the same job you did together before. {speaker.name} jokes that you are becoming quite the team.]"
    else:
        text = f"{player.name} suggested spending time in a group, but {reluctant.name} preferred to do something else."
        line = f"[{reluctant.name} politely declines. Perhaps another time.]"
    with savepoint(owner, game, rng, participants=cats, history_participants=cats,
                   journal_readonly=("records", "snapshot", "backup")):
        native = Native(game)
        if warm:
            for cat in cats:
                for companion in cats:
                    if cat is companion:
                        continue
                    relation = native.relation(cat, companion)
                    for field, value in effects.items():
                        apply(game, relation, field, value)
                    relation.log.append(text)
        row = dict(tick=now, other=speaker.ID, third=third.ID, group=group, thread=thread, stage=0, kind=activity, warm=warm)
        history_beginning(player)[KEY] = records(player, now) + [row]
        audience = [cat.ID for cat in cats]
        brook_record_life(cats, game.clan.age, game.clan.name, KIND, text,
                          dict(ww_tick=now, thread=thread, topic=activity, stage=0, warm=warm, actors=audience),
                          thread, observers=audience)
    return line

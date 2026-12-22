from html import escape
from random import Random
import sys

from dialogue.voices import disposition, temperament, voice
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import history_beginning
from . import cross_clan_records as records
from .native import tick


KEY = "ww_private_sightings"
WAR_KEY = "ww_private_war_meeting"
TOPICS = {
    "friends": (
        "I know we're from different Clans, but I'm glad we're still friends.",
        "I've got so much to tell you. I wish we could talk more often.",
        "I was worried I'd never get the chance to catch up with you again.",
    ),
    "family": (
        "We're still family, even if we live on different sides of this border.",
        "Tell me how everyone in the family is getting on. I miss seeing them.",
        "I wish we could see each other without always having to find a quiet spot.",
    ),
    "romance": (
        "I've been thinking about you so much lately. I wish we had more time alone.",
        "I didn't expect to fall for a cat from another Clan.",
        "I keep wishing we could see each other without having to worry who might notice.",
    ),
    "mates": (
        "You're my mate. I hate having to leave you here every time we meet.",
        "I wish I could tell my Clanmates that you're my mate without worrying what they'd say.",
        "Come closer. I missed you. Being mates across a border isn't easy, is it?",
    ),
    "war": (
        "I keep wondering what will happen if our patrols meet in a fight.",
        "I won't tell you where our patrols are going. I just want to know you're safe.",
        "Every time the fighting starts again, I wonder who might get hurt next.",
    ),
    "strained": (
        "Please let me finish. We can't keep having the same argument.",
        "I nearly turned back before I got here. I wasn't sure you would want to see me.",
    ),
}
VOICED = {
    "friends": {
        "quiet": "It's nice having someone I can talk to without the rest of the Clan listening.",
        "blunt": "I don't see why our Clans should decide who I'm friends with.",
        "wry": "We should be experts at catching up in a few breaths by now, shouldn't we?",
    },
    "family": {
        "quiet": "Sometimes when I miss home, I think of our family. How have you all been?",
        "blunt": "You're my family. Crossing a scent mark doesn't change that.",
        "wry": "I wonder how the rest of the family would react if they knew how far we came just to gossip.",
    },
    "romance": {
        "quiet": "I get nervous every time we meet. I'm still glad I came.",
        "blunt": "I like you. It's getting harder to pretend that I don't.",
        "wry": "I'm running out of convincing reasons for that big smile I bring home.",
    },
    "mates": {
        "quiet": "I wish I could call you my mate somewhere other than a quiet corner of the border.",
        "blunt": "You're my mate. I'd rather be able to say that out loud back in camp.",
        "wry": "Fancy that. Two mates, separate territories, and just enough time to say hello and goodbye.",
    },
    "war": {
        "quiet": "Every time I hear news of another fight, I think about whether you're all right.",
        "blunt": "I won't discuss our patrol routes with you. I just want to know if you're safe.",
        "wry": "There used to be a lot less to worry about when we came here. I miss those days.",
    },
    "strained": {
        "quiet": "I thought maybe tonight would be easier. I don't know what to say anymore.",
        "blunt": "I'm tired of arguing every time we meet. Either hear me out or let me go home.",
        "wry": "Well, that went about as well as swallowing a burr. Can we start over?",
    },
}


def meeting_words(stage, family, war, strained, rng, speaker=None):
    if strained:
        topic = "strained"
    elif family:
        topic = "family"
    elif war and rng.random() < .65:
        topic = "war"
    else:
        topic = {"friends": "friends", "secret_meetings": "romance", "secret_mates": "mates"}[stage]
    choices = TOPICS[topic]
    if speaker is not None and (specific := VOICED[topic].get(temperament(speaker))):
        choices = (specific, specific, *choices)
    return topic, rng.choice(choices)


def book(player):
    value = (player.history.beginning or {}).get(KEY, {})
    return value if isinstance(value, dict) else {}


def record_war_meeting(game, cats, opponent, words, topic, period):
    now = tick(game)
    identifiers = sorted(cat.ID for cat in cats)
    row = dict(id=f"war:{'|'.join(identifiers)}:{now}", tick=now, group=current_group(cats[0], game.clan),
               cats=identifiers, opponent=opponent, words=words, topic=topic, period=period)
    for cat in cats:
        history_beginning(cat)[WAR_KEY] = dict(row)


def patrol_encounter(game, owner, patrol):
    player = game.clan.your_cat
    route = getattr(patrol, "_ww_territory_route", None) or {}
    if (list(getattr(patrol, "patrol_cats", ())) != [player]
            or route.get("expedition") or route.get("category") not in ("clangen", "lifegen")):
        return None
    period = route.get("activity_period") or getattr(patrol, "_ww_activity_period", None)
    return location_encounter(game, owner, player, route.get("site", {}), period)


def location_encounter(game, owner, actor, site, period):
    from .npc_weekly_contacts import KEY as VISIT
    from wilder_worlds_core.relationship_options import contact_ids

    player = game.clan.your_cat
    if (actor is not player or player is None or player.dead or player.faded or player.not_working()
            or site.get("category") != "border" or site.get("kind") != "clan"):
        return None
    home, neighbor = current_group(player, game.clan), site.get("neighbor")
    if home is None or neighbor not in groups(game.clan) or neighbor == home:
        return None
    now = tick(game)
    if any(isinstance(row, dict) and row.get("tick") == now and row.get("decision") == "pending"
           for row in book(player).values()):
        return None
    candidates = []
    seen_wars = set()
    for local in owner.all_cats.values():
        if local is player or current_group(local, game.clan) != home:
            continue
        plan = (local.history.beginning or {}).get(WAR_KEY)
        if (isinstance(plan, dict) and plan.get("tick") == now and plan.get("group") == home and plan.get("opponent") == neighbor
                and plan.get("topic") in ("planning", "plot") and isinstance(plan.get("words"), str)
                and (period is None or plan.get("period") == period) and plan.get("id") not in seen_wars
                and plan.get("id") not in book(player)):
            other = next((owner.all_cats.get(i) for i in plan.get("cats", ()) if i != local.ID), None)
            if (other is not None and other is not player and current_group(other, game.clan) == home
                    and (other.history.beginning or {}).get(WAR_KEY) == plan):
                candidates.append((plan["id"], local, other, plan))
                seen_wars.add(plan["id"])
        try:
            for key, row in records.mapping(local).items():
                receipt = row.get(VISIT, {})
                if (not isinstance(receipt, dict) or receipt.get("tick") != now or receipt.get("topic") not in TOPICS
                        or receipt.get("words") not in (*TOPICS[receipt["topic"]], *VOICED[receipt["topic"]].values())
                        or period is not None and receipt.get("period") != period):
                    continue
                other = next((owner.all_cats.get(i) for i in row["cats"] if i != local.ID), None)
                if other is None or current_group(other, game.clan) != neighbor:
                    continue
                pair = records.find(local, other)
                if pair is None or pair.get(VISIT) != receipt or set(pair["groups"]) != {home, neighbor}:
                    continue
                identifier = f"{key}:{now}"
                if identifier not in book(player):
                    candidates.append((identifier, local, other, receipt))
        except (ValueError, TypeError, KeyError, AttributeError):
            continue
    rng = Random(f"{game.clan.name}:{player.ID}:{now}:{site['id']}:{period}:private meeting")
    if not candidates or rng.random() >= .60:
        return None
    identifier, local, other, receipt = rng.choice(sorted(candidates, key=lambda item: item[0]))
    known = current_group(other, game.clan) == home or other.ID in contact_ids(player, personal=True)
    clan_name = str(groups(game.clan)[neighbor].name).removesuffix("Clan") + "Clan"
    second_name = str(other.name) if known else f"a cat from {clan_name}"
    row = dict(id=identifier, tick=now, group=home, cats=[local.ID, other.ID], known=[local.ID, other.ID] if known else [local.ID],
               names=[str(local.name), second_name], site=site["name"], topic=receipt["topic"], raw_words=receipt["words"],
               decision="pending", asked=[])
    beginning = history_beginning(player)
    if KEY in beginning and not isinstance(beginning[KEY], dict):
        return None
    beginning.setdefault(KEY, {})[identifier] = row
    return row


def pending(game, owner):
    player = game.clan.your_cat
    if player is None or player.dead:
        return None
    for row in book(player).values():
        if (not isinstance(row, dict) or row.get("decision") != "pending" or row.get("tick") != tick(game)
                or row.get("group") != current_group(player, game.clan)):
            continue
        cat = owner.all_cats.get(row["cats"][0])
        if cat is not None:
            return row, cat


def question(row, cat):
    first, second = row["names"]
    return f"Near {row['site']}, you catch sight of {first} and {second} tucked away from the path. They are speaking softly and haven't noticed you."


def button_labels(row):
    return "Leave them alone", "Hide and listen"


def refresh(screen, game, *, force=False):
    from wilder_worlds_core.twoleg_food_ui import refresh as popup

    return popup(screen, game, force=force, backend=sys.modules[__name__], attribute="private_sighting", question=question)


def answer(game, owner, *, clan, witness, identifier, report):
    current = pending(game, owner)
    if game.clan is not clan or witness is not clan.your_cat or current is None or current[0]["id"] != identifier:
        return False
    row, _ = current
    from scripts.event_class import Single_Event
    from scripts.game_structure.game.switches import Switch, switch_set_value
    from wilder_worlds_core.life_events import brook_record_life
    from .transfer_transaction import moving

    with moving(game, owner, rng=Random(identifier), participants=(witness,)):
        row = book(witness)[identifier]
        row["decision"] = "listened" if report else "left"
        first, second = row["names"]
        if report:
            row["heard"] = row["raw_words"]
            text = f"You duck out of sight near {row['site']}. As {first} speaks with {second}, you catch a quiet voice. “{row['heard']}” You slip away before either of them notices you."
        else:
            text = f"You spot {first} with {second} near {row['site']} and take a different path. You wonder what brought them there."
        row.pop("raw_words", None)
        brook_record_life([witness], clan.age, clan.name, "Private meeting sighting", text,
                          dict(ww_tick=row["tick"], private=True, observation=identifier), identifier + ":sighting",
                          recipients=[witness.ID], observers=[witness.ID])
        event = Single_Event(escape(text), ["misc", "relation"], [witness.ID, *row["known"]])
        event._ww_event_unknown_fields = {"ww_private_thought": witness.ID}
        game.cur_events_list.append(event)
        switch_set_value(Switch.saved_clan, False)
    return True


def offer(speaker, player, owner, game):
    from wilder_worlds_core.social_news import can_meet, IN_PERSON
    from wilder_worlds_core.sneaking import present

    in_person = IN_PERSON.get() == (game.clan, tick(game), speaker, player)
    same_camp = current_group(speaker, game.clan) == current_group(player, game.clan) and all(
        present(cat, owner, game) for cat in (speaker, player)
    )
    if not can_meet(speaker, player, owner, game) or not (in_person or same_camp):
        return None
    now = tick(game)
    for row in reversed(list(book(player).values())):
        if (not isinstance(row, dict) or row.get("decision") not in ("left", "listened")
                or speaker.ID not in row.get("known", ()) or speaker.ID in row.get("asked", ())
                or not 0 <= now - row["tick"] <= 16):
            continue
        edge = player.relationships.get(speaker.ID)
        return dict(id=row["id"], speaker=speaker.ID, close=bool(edge and edge.like >= 20 and edge.trust >= 15),
                    other=row["names"][1 if speaker.ID == row["cats"][0] else 0], site=row["site"], heard=row.get("heard"))


def conversation(ticket):
    from wilder_worlds_core.social_news_ui import META, choice

    choices = {"accuse": choice("Why were you sneaking around with another cat?", "accuse"),
               "leave": choice("Leave the matter alone.", "leave")}
    if ticket["close"]:
        choices["gentle"] = choice("Ask privately if everything is all right.", "gentle")
    if ticket["heard"]:
        choices["overheard"] = choice("Tell them you overheard part of their conversation.", "overheard")
    return {META: {"private_sighting": ticket}, "intro": [f"[You remember seeing them with {ticket['other']} near {ticket['site']}.]"],
            "intro_choices": choices, "accuse": ["[You wait for an answer.]"], "gentle": ["[You wait for an answer.]"],
            "overheard": ["[You wait for an answer.]"], "leave": ["[You decide not to bring it up.]"]}


def respond(speaker, player, owner, game, ticket, action):
    if offer(speaker, player, owner, game) != ticket or action not in conversation(ticket)["intro_choices"] or action == "leave":
        return "[You decide to talk about it another time.]"
    row = book(player)[ticket["id"]]
    traits = voice(speaker.personality.trait)
    tone = temperament(speaker)
    stance = disposition(speaker, player)
    edge = speaker.relationships.get(player.ID)
    close = bool(edge and edge.like >= 20 and edge.trust >= 15 and stance not in ("guarded", "hostile"))
    admitted = action == "gentle" and close or "honest" in traits and stance != "hostile" or action == "overheard" and close
    if admitted:
        words = {
            "friends": "We wanted to catch up. We're friends, even if we live in different Clans.",
            "family": "We're family. It's hard to see each other now that we're living in different Clans.",
            "romance": "I like them as more than a friend. I didn't want other cats talking about it.",
            "mates": "We're mates. Please let me decide when I tell the Clan.",
            "war": "We were talking about the fighting. I wasn't sharing any patrol plans. I wanted to know how they were doing.",
            "strained": "Things haven't been easy between us. We tried to talk about it, but I don't want to go into it.",
            "planning": "It was a discussion about our next steps in the war. We wanted to talk it over before taking it to the rest of the Clan.",
            "plot": "We were considering pushing into their territory without waiting for an order. Nothing has been decided yet.",
        }[row["topic"]]
        if tone == "quiet":
            words = "Please keep your voice down. " + words
        elif tone == "blunt":
            words = "Fine. I'll tell you. " + words
        effects = {"trust": 1} if action == "gentle" else {"comfort": -2}
    elif traits & {"dark_minded", "clever"} and action != "overheard" and row["topic"] in ("romance", "mates", "plot"):
        words = ("We were discussing the scent markers. There was nothing unusual about it." if row["topic"] == "plot"
                 else "We just exchanged a few words about the border. There was nothing else to it.")
        effects = {"trust": -2}
    else:
        if "loyal" in traits or "disciplined" in traits:
            words = "If there were something the whole Clan needed to know, I'd tell the leader first."
        elif "playful" in traits or tone == "wry":
            words = "Do you make a habit of keeping track of everybody who leaves camp?"
        elif "gentle" in traits or "compassionate" in traits:
            words = "I understand why you're curious. I hope you can respect that some conversations are private."
        else:
            words = ("That's my business. You don't need to know what every cat is doing." if tone == "blunt" or action == "accuse" else
                     "I'd rather not talk about what happened out there. Please leave it at that.")
        effects = {"trust": -3} if action == "accuse" else {"comfort": -2}
    from .transfer_transaction import moving
    from .joining_native import _credit_exchange
    from wilder_worlds_core.life_events import brook_record_life

    with moving(game, owner, rng=Random(ticket["id"] + speaker.ID), participants=(player, speaker)):
        row = book(player)[ticket["id"]]
        row["asked"].append(speaker.ID)
        row.setdefault("answers", {})[speaker.ID] = dict(action=action, words=words, tick=tick(game))
        text = f"{player.name} asked {speaker.name} about the meeting near {row['site']}. {speaker.name} answered, “{words}”"
        _credit_exchange(speaker, player, text, effects, {})
        brook_record_life([player, speaker], game.clan.age, game.clan.name, "Private conversation", text,
                          dict(ww_tick=tick(game), private=True, observation=ticket["id"]),
                          ticket["id"] + ":asked:" + speaker.ID, recipients=[player.ID, speaker.ID], observers=[player.ID, speaker.ID])
    return words

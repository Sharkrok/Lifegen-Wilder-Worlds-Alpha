from copy import deepcopy
import random

from . import social_news as news
from .hearing_jurisdiction import current_group
from .talk_replies import KEY


def can_offer_alongside(key, block, protected):
    if key in protected or str(key).startswith(("WW_", "ww_")) or "murder" in str(key).lower():
        return False
    if any(str(field).startswith(("_ww_", "_brook_")) for field in block):
        return False
    cats = block.get("cats")
    return (isinstance(cats, dict) and isinstance(block.get("intro"), list)
            and all(isinstance(spec, dict) and "saved_dialogue_sequence" not in spec
                    for spec in cats.values()))


def _events(cat):
    rows = (news.history(cat) or {}).get("brook_life_events")
    return rows if isinstance(rows, list) else []


def _memory(cat, other):
    book = (news.history(cat) or {}).get(KEY, {"schema": 1, "pairs": {}})
    if not isinstance(book, dict) or book.get("schema") != 1 or not isinstance(book.get("pairs"), dict):
        return None
    recent = book["pairs"].get(other.ID + ":talk", [])
    if isinstance(recent, list) and all(isinstance(value, str) for value in recent):
        return recent


def _incident(row, participants, age):
    if not isinstance(row, dict) or row.get("kind") not in ("cross_clan_mate_reaction", "private_mate_reaction"):
        return None
    ids, moon, details = row.get("involved"), row.get("moon"), row.get("details")
    if (not isinstance(ids, list) or len(ids) != 3 or not all(isinstance(i, str) and i for i in ids)
            or set(ids[:2]) != participants or ids[2] in participants
            or type(moon) is not int or not 0 <= age - moon <= 3
            or not isinstance(details, dict) or details.get("affair") is not True
            or details.get("reaction") not in ("argument", "breakup", "welcome")):
        return None
    if "knowledge_witnesses" in row:
        audience = ids if row["kind"] == "private_mate_reaction" else ids[:2]
        if row["knowledge_witnesses"] != dict(schema=1, ids=audience):
            return None
    return ids, moon, details["reaction"]


def offer(speaker, player, owner, game):
    from dialogue.voices import disposition, temperament, upbringing

    if speaker is player or player is not getattr(game.clan, "your_cat", None):
        return None
    mine = _events(player)
    if not mine:
        return None
    participants = {speaker.ID, player.ID}
    age = game.clan.age
    incident = next((item for row in reversed(mine) if (item := _incident(row, participants, age))), None)
    if not incident:
        return None
    ids, moon, reaction = incident
    group = current_group(player, game.clan)
    other = owner.all_cats.get(ids[2])
    if (not group or current_group(speaker, game.clan) != group or other is None
            or other.dead or getattr(other, "faded", False)
            or any(owner.all_cats.get(cat.ID) is not cat or cat.moons < 12 or cat.status.is_lost(group)
                   for cat in (speaker, player))
            or not any(_incident(row, participants, age) == incident for row in _events(speaker))):
        return None
    together = reaction != "breakup"
    marker = "household." + news.seal(incident) + "."
    for cat, partner in ((speaker, player), (player, speaker)):
        if (partner.ID in cat.mate) != together or partner.ID not in cat.relationships:
            return None
        recent = _memory(cat, partner)
        if recent is None or any(value.startswith(marker) for value in recent):
            return None
    return dict(
        marker=marker, reaction=reaction, hurt=ids[0] == speaker.ID,
        speaker=speaker.ID, player=player.ID, other=other.ID, name=str(other.name),
        stance=disposition(speaker, player), voice=temperament(speaker),
        origin=upbringing(speaker), confides=news.confides(speaker, player),
        label="About our nest…" if together else "About how we parted…",
    )


def approach(speaker, ticket):
    name = speaker.name
    if ticket["stance"] == "hostile":
        return f"[{name} flattens both ears at the sound of your paws.]"
    if ticket["reaction"] == "breakup":
        return f"[You nearly brush pelts out of habit. {name} takes a step to one side.]"
    if ticket["stance"] == "guarded":
        return f"[{name} waits for you to speak, tail tucked tight around their paws.]"
    if ticket["reaction"] == "welcome":
        return f"[{name} makes room for you. Your whiskers touch.]"
    return f"[{name} starts to lean against you, then draws back.]"


def change_subject(ticket, week):
    if not ticket or (ticket["stance"] not in ("hostile", "guarded") and ticket["reaction"] == "welcome"):
        return None
    tone, style = ticket["stance"], ticket["voice"]
    if tone == "hostile":
        choices = [
            "I can see the sky from here. You don’t need to tell me what the weather’s doing.",
            "Go find someone else to swap stories with.",
            "If it’s Clan business, get on with it. Otherwise, move.",
            "I was enjoying the quiet.",
        ]
    elif ticket["reaction"] == "breakup":
        choices = [
            "I’m eating over here today. You can have the sunny spot.",
            "There’s a bit of moss behind your ear. The other one.",
            "I can still tell when you’re about to sneeze. Your whiskers go all crooked.",
            "You always did know where to find the best patch of shade.",
        ]
    else:
        choices = [
            "Is there something caught in my fur? I can feel it every time I turn my head.",
            "I brought too much moss. Take some if you like.",
            "I can’t sleep with all that snoring in the den. How do you stand it?",
            "Come round this side. There’s room for both of us.",
        ]
    if tone != "hostile":
        if tone == "guarded" or not ticket["confides"]:
            choices[2:] = [
                "How was my day? Fine. Yours?",
                "If you’re waiting for me to start talking, we’ll be here a moon."
                if style == "wry" else "You can sit there. I’m not much for company just now.",
            ]
        if ticket["origin"] == "kittypet":
            choices.append("I’d give half my whiskers for a dry towel to sleep on.")
        elif ticket["origin"] in ("loner", "rogue"):
            choices.append("Know what I miss? Being able to turn over without kicking somebody.")
        elif style == "blunt":
            choices.append("I’m hungry. Are you coming to eat or aren’t you?")
        elif style == "quiet":
            choices.append("Could we just sit for a bit? I’m tired of talking.")
        else:
            choices.append("Have you ever tried to pull a burr out with your tongue? Don’t.")
    return choices[(week + int(ticket["marker"].split(".")[1][:4], 16)) % len(choices)]


def lines(ticket):
    name = ticket["name"]
    kind, style = ticket["reaction"], ticket["voice"]
    angry = ticket["stance"] == "hostile"
    distant = angry or ticket["stance"] == "guarded"
    close = ticket["confides"] and not distant
    if ticket["hurt"]:
        if kind == "breakup":
            opening = (
                "If you’re here to ask me back, save your breath." if angry else
                "I still wake up on my half of the nest. Silly, isn’t it? All that room." if close else
                "You’ve got my ear. That’s all." if style == "blunt" else
                "I’d ask if you’ve come for your moss, but I’ve already thrown it out." if style == "wry" else
                "Go on. I can listen without changing my mind."
            )
            return opening, [
                ("sorry", "I hurt you. I’m sorry.", "Then leave me be." if distant else
                 "I wanted to hear you say that. I still want my own nest.", "respect", 1),
                ("space", "I’ll give you some space.", "Good. And don’t send anyone else after me." if angry else
                 "Thank you. I’ll come to you if I want to talk.", "comfort", 1),
                ("blame", "You drove me away.", f"I didn’t put your paws on the path to {name}.", "trust", -4),
            ]
        if kind == "welcome" and not distant:
            opening = (
                f"I like {name}. I don’t like being the last to hear about it."
                if style == "blunt" else
                f"You know what I’d have liked? For you to come home and tell me what made you fall for {name}."
            )
            return opening, [
                ("share", "Ask me anything.", "All right. When did you know? Was it like it was with us?" if close else
                 "Start with the first time you met. I’ll listen.", "trust", 2),
                ("care", "I still want a nest with you.", "Then help me line it. You always find the softest moss.", "comfort", 2),
                ("hush", "I’d rather keep that private.", "Even the bits that change things for me?", "trust", -2),
            ]
        opening = (
            f"Don’t tell me it meant nothing. You chose {name}." if angry else
            "Let me finish before you say anything else." if style == "blunt" else
            "I can’t do this with every ear in camp turned our way. Come over here." if style == "quiet" else
            f"Do you know what I keep wondering? When you were with {name}, did you ever think of me?"
        )
        listen = (
            "I said I’d talk. I never said I’d forgive you." if distant else
            "I used to sit by the cat flap listening for my humans. Now I sit by the den listening for you."
            if close and ticket["origin"] == "kittypet" else
            "When I lived alone I slept with one ear cocked. I’d forgotten how tiring that was."
            if close and ticket["origin"] in ("loner", "rogue") else
            "I kept your place warm. That’s the part I can’t bear to tell anyone else." if close else
            "If you’re going to be away, tell me. I’m tired of waiting up."
        )
        return opening, [
            ("sorry", "I should’ve told you. I’m sorry.", "Yes. You should have." if distant else
             "I’m glad you said it. Give me a little time.", "trust", 1),
            ("listen", "Tell me what it’s been like.", listen, "comfort", 1),
            ("dismiss", "Can’t we be done with this?", "You might be. I’m not.", "trust", -4),
        ]

    if kind == "breakup":
        opening = (
            "You ended it. What else is there to say?" if distant else
            "I almost brought you something to eat. Then I remembered." if close else
            "I know we’re through. I’ll listen."
        )
        return opening, [
            ("space", "Don’t come looking for me.", "Fine by me." if angry else
             "I won’t. I’ll wait for you to come to me.", "respect", 1),
            ("hurt", "I miss you. We’re still through.", "Then let’s leave it there." if distant else
             "I miss you too. I know that doesn’t mend it.", "comfort", 1),
            ("blame", "I wish I’d never met you.", "You can have the last word. I’m going.", "like", -3),
        ]
    opening = (
        f"You said you could live with me loving {name}. Is that still true?" if kind == "welcome" else
        "I’m listening. Say your piece." if distant else
        "I’ve been trying to find the words. I’m sorry I hurt you." if close else
        "I almost asked if you’d slept well. Mouse-brained thing to ask, after all that."
    )
    return opening, [
        ("ask", "What were you afraid of?", "A fight. And here we are." if distant else
         "That you’d look at me the way you’re looking at me now."
         if style == "quiet" else "That you’d ask me to choose. I wanted you both.", "respect", 1),
        ("space", "I want to sleep alone tonight.", "I heard you." if distant else
         "All right. I’ll make my nest somewhere else.", "comfort", 1),
        ("honesty", "I need to know where I stand.", f"You’re my mate. My feelings for {name} don’t change that."
         if distant or style == "blunt" else "I still want to wake up beside you. Do you want that, too?", "trust", 1),
    ]


def conversation(speaker, player, owner, game, ticket):
    from .social_news_ui import META, choice

    if not ticket or offer(speaker, player, owner, game) != ticket:
        return {META: {}, "intro": ["I can’t talk about this just now."]}
    opening, responses = lines(ticket)
    options = {}
    block = {META: dict(household=ticket), "intro": [opening], "intro_choices": options}
    for key, prompt, reply, stat, delta in responses:
        options[key] = choice(prompt, key)
        block[key] = [reply]
        block[key + "_scene_effects"] = {
            "relationships": [dict(cats_from=["t_c"], cats_to=["y_c"], values=[stat], amount=delta)]
        }
    options["later"] = choice("Can we talk another time?", "later")
    block["later"] = ["Another time, then."]
    return block


def answer(dialogue, scene, block, cast, native_effects, owner, game):
    from .social_news_ui import META
    from .leadership_journey import savepoint
    from scripts.game_structure.game.switches import Switch, switch_set_value

    speaker, player = dialogue.cat, dialogue.you
    meta = block[META]
    ticket = meta["household"]
    if scene == "later" or meta.get("answered") or scene not in block.get("intro_choices", {}):
        return
    if (cast.get("t_c") is not speaker or cast.get("y_c") is not player
            or offer(speaker, player, owner, game) != ticket):
        block[scene] = ["I can’t talk about this just now."]
        return
    with savepoint(owner, game, random, participants=(speaker, player), history_participants=(speaker, player)):
        native_effects(dialogue, scene, block, cast)
        for cat, partner in ((speaker, player), (player, speaker)):
            book = deepcopy(cat.history.beginning.get(KEY, {"schema": 1, "pairs": {}}))
            recent = _memory(cat, partner)
            book["pairs"][partner.ID + ":talk"] = (recent + [ticket["marker"] + scene])[-32:]
            cat.history.beginning[KEY] = book
        switch_set_value(Switch.saved_clan, False)
    meta["answered"] = True

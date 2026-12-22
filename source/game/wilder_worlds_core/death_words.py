"""What a cat can tell you about a loss, and how they tell you."""
from html import escape

from dialogue.voices import disposition, temperament, upbringing
from .conversation_deaths import subject


def messenger(speaker, player, lost):
    """The bearer knew the bond. That doesn't make them a witness to the death."""
    name = escape(str(speaker.name))
    who = escape(str(lost.name))
    manner = temperament(speaker)
    feeling = disposition(speaker, player)
    if feeling in ("hostile", "guarded"):
        return (f"{name} waits until you’re alone. “I came for {who}’s sake. "
                f"You should hear this from someone who knew them. {who} died.”")
    if manner == "blunt":
        return (f"{name} catches your eye and draws you aside. “It’s {who}. "
                "They’re dead.” For a moment neither of you moves. “I’m sorry.”")
    if feeling in ("devoted", "close"):
        if upbringing(speaker) == "kittypet":
            return (f"Once you’re alone, {name} whispers, “{who} died. I keep thinking "
                    "it’s like when my housefolk went out. Any moment now I’ll hear the door.”")
        if manner == "quiet":
            return (f"{name} leads you out of earshot. “{who} died.” You have to lean in "
                    "to catch the rest. “I wanted to be with someone who misses them too.”")
        if disposition(player, speaker) in ("hostile", "guarded"):
            return (f"You hang back as {name} draws near. “I’ll go in a moment. "
                    f"I wanted to tell you myself. {who} died. I’m so sorry.”")
        return (f"{name} waits until the two of you are alone. “{who} died. "
                "I tried to work out how to tell you the whole way here.” "
                "Their voice gives out. “Can I sit with you?”")
    return (f"{name} takes you aside. “I’m sorry. {who} died. "
            "I couldn’t let you find out in the middle of a Gathering.”")


def account(fact, speaker, player, owner):
    """Use the announcement and the actual chain of tellers, never the death history."""
    death = subject(fact)
    if not death or not speaker or not player or not owner or not fact.get("announcement"):
        return None
    who = owner.all_cats.get(death["subject"])
    voice = fact.get("announced_by")
    if who is None or not voice or who is player or who is speaker:
        return None
    chain = fact.get("chain", ())
    official = speaker.ID == fact.get("announcer")
    if chain:
        first, last = (owner.all_cats.get(i) for i in (chain[0], chain[-1]))
        if not first or not last:
            return None
        if first.ID == fact.get("announcer"):
            route = f"{first.name} spoke for the Clan."
        else:
            route = f"{first.name} heard {voice} say it at the Gathering."
        if len(chain) == 1:
            route = (f"{last.name} told me after speaking for the Clan."
                     if first.ID == fact.get("announcer") else
                     f"{last.name} told me. They heard it from {voice} at the Gathering.")
        else:
            route = f"{last.name} told me. " + route
    elif fact.get("firsthand"):
        route = ("I told the Clans at the Gathering." if official
                 else f"I heard {voice} say it at the Gathering.")
    else:
        return None

    name = str(who.name)
    young = getattr(player, "moons", 12) < 6
    stance = disposition(speaker, player)
    warm = stance in ("close", "devoted")
    wary = stance in ("guarded", "hostile")
    manner = temperament(speaker)
    origin = upbringing(speaker)
    hurt = disposition(player, who) in ("devoted", "close")
    grieving = disposition(speaker, who) in ("devoted", "close")
    guarded = disposition(player, speaker) in ("guarded", "hostile")
    clan = fact.get("announcing_clan")
    full = f"{name} of {clan}" if clan else name
    # Never make a messenger claim to have seen a death, even if they spoke for the Clan.
    if young:
        intro = f"Do you want to sit by me, little one? {name} died." if warm else f"I’m sorry, little one. {name} died."
        question = "Will they come back?"
        answer = "No, little one. We won’t see them in camp again. But we can still talk about them."
        if origin == "kittypet":
            answer = "No, little one. It’s hard to stop watching the door, isn’t it?"
    else:
        if stance == "hostile":
            intro = f"I thought you ought to know. {full} died. That’s all I came to say."
        elif wary:
            intro = f"I won’t keep you. {full} died."
        elif warm and manner == "quiet":
            intro = (f"I thought if I waited long enough, I’d find a way to say it. {full} died."
                     if grieving else f"Could you sit down a moment? I’m sorry. {full} died.")
        elif warm and manner == "wry":
            intro = f"I’ve got nothing clever to say this time. {full} died."
        elif manner == "blunt":
            intro = f"{full} is dead. I’m sorry."
        elif warm:
            intro = f"Come sit with me. I’ve been dreading telling you this. {full} died."
        elif origin == "loner":
            intro = f"Word travels fast along the borders. {full} died. I’m sorry."
        else:
            intro = f"I’m sorry. {full} died."
        cause = fact.get("public_cause")
        if cause:
            question = "How did it happen?"
            reason = cause.removesuffix(".").partition(" died from ")[2]
            if reason and chain:
                if len(chain) == 1:
                    heard = ("They spoke for their Clan at the Gathering." if first.ID == fact.get("announcer")
                             else f"They heard it from {voice} at the Gathering.")
                elif first.ID == fact.get("announcer"):
                    heard = f"{first.name} broke the news at the Gathering."
                else:
                    heard = f"{first.name} heard {voice} say so at the Gathering."
                answer = f"{last.name} told me it was {reason}. {heard}"
            elif reason and not official:
                answer = f"At the Gathering I heard {voice} say it was {reason}."
            else:
                answer = f"{route} {cause}"
        elif chain:
            question = "Who did you hear that from?"
            answer = route
        elif official:
            question = "Did you tell the other Clans?"
            answer = route
        else:
            question = "How do you know?"
            answer = route

    if guarded:
        stay = ("I heard you.", "All right. I’ll go.")
    elif warm:
        stay = ("Please stay with me." if hurt or young else "Can we sit together?",
                "As long as you like. I’m right here." if manner != "blunt" else "I’m staying. You don’t have to ask.")
    elif wary:
        stay = ("Thanks for telling me.", "You ought to know." if stance != "hostile" else "I’ve said my piece.")
    else:
        stay = ("I’m sorry to hear that.", "So am I." if not grieving else "I keep hoping I heard wrong.")
    leave = ("I want to be alone.", "I’ll be close by if you need me." if warm and not guarded else "I’ll go.")
    extra = None
    if not young and not wary and not guarded:
        if grieving:
            if warm:
                memory = ("I keep listening for the flap. There isn’t even a door here, "
                          "but that’s the sound I think of when I want someone to come home."
                          if origin == "kittypet" else
                          "I keep turning to tell them things. Just little things. Then I remember."
                          if manner != "blunt" else "I miss them. There. I’ve said it. I miss them.")
                extra = ("How are you holding up?", memory)
            else:
                extra = ("Were you close?", "Yes. I don’t think I can talk about them yet.")
        elif hurt:
            extra = ("I’m going to miss them.", "If you ever want to talk about them, I’ll listen." if warm
                     else "I’m sorry. I didn’t realize how much they meant to you.")
    share = None
    if extra and warm and grieving:
        share = ("Can I stay with you a while?", "Please. Right here, where I can feel you breathing."
                 if manner == "quiet" else "I was hoping you’d ask. Come here.")
    return dict(intro=intro, source=(question, answer), thanks=stay, think=leave, loss=extra, sit=share)


def attach(block, exchange):
    from .social_news_ui import META, choice

    block["intro"] = [exchange["intro"]]
    for key in ("source", "thanks", "think", "loss"):
        if exchange[key] is not None:
            label, words = exchange[key]
            block["intro_choices"][key] = choice(label, key)
            block[key] = [words]
    if exchange["sit"]:
        from .social_news_ui import effects

        block[META]["questions"].append("loss")
        block[META]["replies"].extend(("sit", "space"))
        block["loss_choices"] = {
            "sit": choice(exchange["sit"][0], "sit"),
            "space": choice("I can’t talk any more right now.", "space"),
        }
        block["sit"] = [exchange["sit"][1]]
        block["sit_scene_effects"] = effects("trust", "comfort")
        block["space"] = ["All right. We can talk another day."]
    elif exchange["loss"]:
        block[META]["replies"].append("loss")


def can_repeat_cause(item, source, speaker, owner, game):
    """A cat can pass on the cause only if each teller actually explained it."""
    from . import social_news as news

    if (not subject(item) or not source.get("source_explained")
            or not isinstance(item.get("public_cause"), str)):
        return False
    chain = item["chain"]
    listener = speaker
    for cid in reversed(chain):
        record = (news.book(listener) or {}).get("known", {}).get("news:" + item["uid"], {})
        key = "conversation:" + cid + ":" + item["uid"]
        heard = record.get("sources", {}).get(key)
        if not heard or not heard.get("source_explained"):
            return False
        identity = f"{heard['heard_tick']}|{cid}|{listener.ID}|{item['uid']}"
        teller = owner.all_cats[cid]
        rows = [news.memory(cat, identity) for cat in (teller, listener)]
        if any(not row or row.get("young_listener") is not False
               or "source" not in row.get("questions", ())
               or row["fact"].get("public_cause") != item["public_cause"]
               or not isinstance(row.get("spoken_source"), list)
               or len(row["spoken_source"]) != 2 for row in rows):
            return False
        if rows[0]["spoken_source"] != rows[1]["spoken_source"]:
            return False
        listener = teller
    # Changing MC can retire the original Gathering report. Both cats' matching
    # memories above still establish what was said, including the actual answer.
    from .death_knowledge import reports

    if not any(r.get("id") == item["origin"]["gathering"] for r in reports(game)):
        return True
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "echoes-of-the-clans.conversation-news"
    if not runtime or capability not in runtime.capabilities:
        return False
    return any(original["uid"] == item["uid"] and original.get("public_cause") == item["public_cause"]
               for original in runtime.get(capability)(listener))

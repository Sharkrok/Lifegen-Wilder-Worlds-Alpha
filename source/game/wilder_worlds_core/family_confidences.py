import random

from dialogue.voices import disposition, temperament
from . import social_news as news
from .camp_whispers import together, trusted
from .hearing_jurisdiction import current_group


def parent_words(speaker, listener, other, members, owner):
    from .litter_news import joined_names
    from .parent_encounters import book
    from .parentage_visibility import display_blood

    if listener.ID in members:
        known = display_blood(listener, listener)
        if speaker.ID not in known or other.ID in known:
            return None
        meetings = book(listener)
        if meetings:
            story = meetings["cats"].get(speaker.ID)
            if isinstance(story, dict) and story.get("recognized") and not story.get("reconciled"):
                return None
        siblings = [str(owner.all_cats[uid].name) for uid in members if uid != listener.ID]
        if siblings:
            litter = joined_names([*siblings, "you"])
            words = f"Your other parent is {other.name}. {litter} are our kits."
        else:
            words = f"I should have told you sooner. You’re {other.name}’s kit as much as you’re mine."
        return words, "I wanted you to hear it from me. You deserve to know where you came from."
    young = joined_names([str(owner.all_cats[uid].name) for uid in members])
    if listener is other:
        words = f"{young} {'is your kit' if len(members) == 1 else 'are your kits'}, too."
    else:
        kin = "is my kit" if len(members) == 1 else "are my kits"
        words = f"{young} {kin}. {other.name} is the other parent. I’m trusting you to keep that between us."
    return words, "It’s my family. I wanted to tell you myself."


def origin(child, pid, world, story):
    clues = story["clues"]
    weeks = {key: clue["week"] for key, clue in clues.items()
             if isinstance(clue, dict) and type(clue.get("week")) is int}
    return dict(kind="family_meeting", world=world, child=child.ID, parent=pid,
                recognized=story.get("recognized_at", max(weeks.values())), clues=weeks)


def heard_from_child(child, listener, pid, world, story):
    shares = story.get("told")
    if not isinstance(shares, dict) or not isinstance(shares.get(listener.ID), str):
        return False
    identity = shares[listener.ID]
    talk = news.memory(listener, identity)
    if not talk or talk.get("speaker") != child.ID or talk.get("listener") != listener.ID:
        return False
    source = origin(child, pid, world, story)
    uid = news.seal(source)
    fact = talk.get("fact")
    receipt = news.heard_source(listener, talk)
    return (receipt is not None and receipt.get("pledged") is True
            and talk.get("chain") == [child.ID] and talk.get("pledged") is True
            and isinstance(fact, dict) and fact.get("origin") == source and fact.get("uid") == uid
            and fact.get("actors") == [child.ID, pid] and fact.get("private") is True
            and fact.get("topic") == "family_meeting" and fact.get("world") == world
            and fact.get("tick") == source["recognized"] and talk.get("heard_words") == fact.get("statement"))


def offer(listener, child, owner, game):
    from .parent_encounters import book, confirmed
    from .parentage_visibility import display_blood

    if "ww_family_meetings" not in (news.history(child) or {}):
        return None
    data = book(child)
    if (not data or data.get("world") != str(game.clan.name)
            or not together(listener, child, owner, game)
            or not trusted(child, listener)):
        return None
    known = display_blood(child, listener)
    now = news.tick(game)
    choices = {}
    for pid in confirmed(child, child):
        parent = owner.all_cats.get(pid)
        story = data["cats"][pid]
        if (not parent or parent is listener or parent.faded or pid in known
                or not isinstance(story.get("told", {}), dict)
                or listener.ID in story.get("told", {})):
            continue
        source = origin(child, pid, data["world"], story)
        if (type(source["recognized"]) is not int or not 0 <= source["recognized"] <= now
                or any(not 0 <= n <= source["recognized"] for n in source["clues"].values())
                or news.knows(listener, news.seal(source))):
            continue
        choices[pid] = dict(source=source, name=str(parent.name), alive=not parent.dead,
                            reconciled=bool(story.get("reconciled")),
                            same_clan=current_group(parent, game.clan) == current_group(child, game.clan))
    if choices:
        return dict(child=child.ID, listener=listener.ID, tick=now, group=current_group(child, game.clan),
                    raised=listener.ID in child.adoptive_parents, parents=choices)


def conversation(listener, child, owner, game, ticket):
    from .social_news_ui import META, choice

    if not ticket or offer(listener, child, owner, game) != ticket:
        return {META: {}, "intro": ["[You decide to wait for a quieter moment.]"]}
    actions = {}
    options = {}
    block = {META: {"family_confidence": ticket, "answers": actions},
             "intro": [f"[You draw {listener.name} aside. How much do you want to say?]"],
             "intro_choices": options, "leave": ["[You decide to keep it to yourself for now.]"]}
    back = choice("I’m not ready yet.", "leave")
    for i, (pid, record) in enumerate(ticket["parents"].items()):
        name = record["name"]
        pick = f"parent_{i}"
        options[pick] = choice(f"About {name}…", pick)
        block[pick] = [f"[You remember the moment {name} told you that you were their kit.]"]
        keep, support = f"private_{i}", f"support_{i}"
        actions[keep] = (pid, False)
        actions[support] = (pid, True)
        block[pick + "_choices"] = {
            keep: choice("Tell them in confidence.", keep),
            support: choice("Tell them and ask for comfort.", support),
            "leave": back,
        }
    options["leave"] = back
    return block


def exchange(listener, child, parent, record, comfort):
    name = str(parent.name)
    admission = f"I asked {name} if I was their kit. They said yes."
    if comfort:
        if not record["alive"]:
            words = "I wish we’d had more time."
        elif listener.ID in child.adoptive_parents:
            words = "I was afraid you’d think I didn’t need you anymore."
        elif record["same_clan"]:
            words = "We’re in the same camp now and I still don’t know what to say."
        elif record["reconciled"]:
            words = "Every time we part I wonder if I’ll see them again."
        else:
            words = "I thought I’d feel better once I knew. Could you stay a while?"
    else:
        words = "Please let me be the one to tell anyone else."
    style = temperament(listener)
    if listener.ID in child.adoptive_parents:
        reply = ("You’re still my kit. Come here. You haven’t outgrown a wash behind the ears, have you?"
                 if comfort else "I’m glad you told me. I won’t say a word. You can always come to me about this.")
    elif disposition(listener, parent) in ("guarded", "hostile"):
        reply = (f"{name} and I have had our differences. That doesn’t change how I feel about you."
                 if comfort else f"I don’t get along with {name}, but this is yours to tell. I’ll keep quiet.")
    elif comfort:
        reply = {
            "quiet": "Come sit with me. We don’t have to talk.",
            "blunt": "You don’t have to figure it all out tonight. Move over. I’m staying.",
            "wry": "You can borrow my shoulder. Mind the burr behind my ear.",
        }.get(style, "Of course. Lean on me for as long as you want.")
    else:
        reply = {
            "quiet": "I won’t tell. Thank you for trusting me.",
            "blunt": "No one will hear it from me. You have my word.",
            "wry": "If anyone asks, we were talking about ticks. I promise.",
        }.get(style, "I’ll keep it between us. How are you feeling about it?")
    if comfort:
        reply += " And I won’t tell anyone."
    return f"{admission} {words}", reply


def tell(listener, child, owner, game, block, action):
    from .leadership_journey import savepoint
    from .parent_encounters import book
    from .social_news_ui import META
    from .twoleg_food import _change

    meta = block[META]
    details = meta["answers"].get(action)
    if not details or meta.get("told"):
        return False
    ticket = meta["family_confidence"]
    if not ticket or offer(listener, child, owner, game) != ticket:
        block[action] = ["[The moment passes. You keep it to yourself.]"]
        return False
    pid, comfort = details
    parent = owner.all_cats[pid]
    record = ticket["parents"][pid]
    source = record["source"]
    words, response = exchange(listener, child, parent, record, comfort)
    fact = dict(schema=1, kind="confidence", topic="family_meeting", private=True, origin=source,
                world=source["world"], uid=news.seal(source), tick=source["recognized"],
                title="A parent found", actors=[child.ID, pid], chain=[], firsthand=True,
                statement=words, source_text=f"{parent.name} told me directly.")
    pair = (child, listener)
    with savepoint(owner, game, random, participants=pair, history_participants=pair):
        if not news.record_heard(child, listener, owner, game, fact, pledged=True):
            block[action] = ["[You’ve already told them.]"]
            return False
        news.remember_words(child, listener, game, fact, "intro", words, owner=owner)
        story = book(child)["cats"][pid]
        story.setdefault("told", {})[listener.ID] = news.conversation_id(child, listener, game, fact)
        note = f"{child.name} and {listener.name} shared a quiet moment together."
        _change(child, listener, (("comfort", 3 if comfort else 1),), note)
        _change(listener, child, (("trust", 2),), note)
    block[action] = [f'[You tell {listener.name}, “{words}”]', response]
    meta["told"] = pid
    return True

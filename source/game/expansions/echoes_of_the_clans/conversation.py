from wilder_worlds_core.services import optional_callback
from .selection import _guard
from .social import effect_text, log_exchange, relationship
from .transaction import changing


def available(report, first, second, action):
    ids = {
        identifier for group in report["delegations"].values() for identifier in group
    }
    if (
        report.get("phase") != "active"
        or not first
        or not second
        or first is second
        or first.dead
        or second.dead
        or str(first.ID) not in ids
        or str(second.ID) not in ids
        or getattr(first, "faded", False)
        or getattr(second, "faded", False)
        or action not in ("talk", "flirt", "insult", "moment")
    ):
        return False
    if action == "moment":
        return not any(row.get("action") == "moment" and row.get("ids") == [str(first.ID), str(second.ID)]
                       for row in report.get("social", ()))
    if action == "flirt" and not (
        first.is_dateable(second) and second.is_dateable(first)
    ):
        return False
    return not any(
        row.get("action") == action
        and row.get("ids") == [str(first.ID), str(second.ID)]
        for row in report.get("player_interactions", [])
    )


def shared_fight(owner, game, first, second):
    from wilder_worlds_core.hostile_border_injuries import IDENTIFIER, TORN_EAR, RECEIPTS
    from .selection import tick

    if first is not game.clan.your_cat:
        return None
    now = tick(game)
    homes = {first.ID: str(first.status.group_ID), second.ID: str(second.status.group_ID)}
    seen = (first.history.beginning or {}).get("ww_discussed_border", {})
    if not isinstance(seen, dict):
        return None
    latest = None
    for actor in owner.all_cats.values():
        if actor is not first and actor is not second and str(actor.status.group_ID) not in homes.values():
            continue
        records = (getattr(getattr(actor, "history", None), "beginning", None) or {}).get(RECEIPTS)
        if not isinstance(records, list):
            continue
        for row in reversed(records):
            if not isinstance(row, dict) or row.get("private") or row.get("actor") != actor.ID:
                continue
            when = row.get("reported_tick")
            if type(when) is not int or when < 0 or not 0 <= now - when <= 8:
                continue
            if row.get("source") not in (IDENTIFIER, TORN_EAR):
                continue
            place, witnesses = row.get("place"), row.get("witnesses")
            if (not isinstance(place, dict) or place.get("kind") != "border"
                    or not isinstance(place.get("label"), str) or not place["label"].strip()
                    or not isinstance(witnesses, list)):
                continue
            foe = row.get("opponent")
            if foe not in (first.ID, second.ID) or actor.ID == foe:
                continue
            local = first.ID if foe == second.ID else second.ID
            if (local != actor.ID and local not in witnesses
                    or homes[foe] != row.get("target") or homes[local] != row.get("group")):
                continue
            key = [actor.ID, foe, when, row.get("episode")]
            if latest is None or when > latest[0][2]:
                latest = key, row
    if latest and seen.get(second.ID) != latest[0]:
        return latest
    return None


def dispute_options(first, second, incident):
    from wilder_worlds_core.hostile_border_injuries import TORN_EAR

    key, row = incident
    options = {"fight.ask": "Ask about the border fight"}
    if first.ID == key[0]:
        options["fight.own"] = ("Apologize for crossing" if row["source"] == TORN_EAR
                                else "Admit you struck first")
    elif first.ID == key[1]:
        options["fight.own"] = "Apologize for hurting them" if second.ID == key[0] else "Admit you hurt their Clanmate"
    else:
        options["fight.own"] = "Ask for a truce"
    options["fight.defend"] = "Defend your side"
    return options


def discuss_fight(first, second, topic, incident):
    from dialogue.voices import disposition, temperament, upbringing
    from wilder_worlds_core.hostile_border_injuries import TORN_EAR
    from wilder_worlds_core.services import history_beginning

    key, row = incident
    crossing = row["source"] == TORN_EAR
    local = first.ID != key[1]
    witness = first.ID not in key[:2] or second.ID not in key[:2]
    feeling = disposition(second, first)
    wary = feeling in ("hostile", "guarded")
    close = feeling in ("close", "devoted")
    opening = f'You catch {second.name} away from the crowd. “About that fight at the {row["place"]["label"]}…”'
    if topic == "fight.ask":
        if wary:
            reply = "You were there. Go on, tell it however you like."
        elif local and crossing:
            reply = "All I saw was another Clan’s scent on our side. I thought a whole patrol was coming through."
        elif local:
            reply = "I opened my big mouth. I know. I didn’t think it’d come to claws."
        elif crossing:
            reply = ("We crossed a scent line. Did you have to draw blood?" if witness else
                     "I didn’t even know I’d crossed until I felt your claws in my ear.")
        else:
            reply = ("I heard what you called my Clanmate. What did you think would happen?" if witness else
                     "You kept jeering. I was so angry I could hardly see straight.")
        if close:
            reply += " I wish we’d talked about it sooner."
        mine, theirs = ({"respect": 1}, {"trust": 2}) if not wary else ({}, {})
    elif topic == "fight.own":
        if first.ID == key[0]:
            words = "I should’ve watched where I put my paws. I’m sorry." if crossing else "I struck first. I’m sorry."
        elif first.ID == key[1]:
            words = "I’m sorry I hurt your Clanmate." if witness else "I’m sorry I hurt you."
        else:
            words = "I saw enough blood that day. Can we leave it there?"
        opening += f' You take a breath. “{words}”'
        if wary:
            reply = "We’ll see what you do next time."
        elif close:
            reply = "I’ve been going over it every night. Come sit with me for a bit?"
        elif temperament(second) == "blunt":
            reply = "Fine. Next time, use your voice first."
        elif upbringing(second) == "kittypet":
            reply = "Where I grew up, a fence was a fence. I’m still getting used to all this."
        else:
            reply = "All right. I don’t want to go home with blood on my paws either."
        mine, theirs = ({"comfort": 1}, {"respect": 1}) if wary else ({"comfort": 2}, {"trust": 4, "like": 1})
    else:
        opening += (" “You could’ve warned us.”" if local and crossing else
                    " “You started it with that jeering.”" if local else
                    " “That was our side of the border.”" if crossing else
                    " “Words are one thing. Claws are another.”")
        reply = ("You, of all cats. I thought you’d at least hear me out." if close else
                 "Save it for your leader. I was there.")
        mine, theirs = {"comfort": -1}, {"trust": -3, "like": -2}
    history_beginning(first).setdefault("ww_discussed_border", {})[second.ID] = key
    return mine, theirs, f"{opening}\n\n{second.name} flicks an ear. “{reply}”"


def introduction_target(report, first, second, owner):
    from wilder_worlds_core.relationship_options import contact_ids

    known = contact_ids(first, personal=True, family_identity=False)
    friend = second.relationships.get(first.ID)
    if friend is None or friend.like < 25 or friend.trust < 15:
        return None
    if second.ID not in known and not getattr(friend, "log", ()):
        return None
    choices = []
    for identifier in report["delegations"].get(str(second.status.group_ID), ()):
        other = owner.all_cats.get(identifier)
        if (other is None or other in (first, second) or identifier in known or other.dead
                or getattr(other, "faded", False) or other.status.is_outsider or other.moons < 6
                or str(other.status.group_ID) != str(second.status.group_ID)):
            continue
        prior = first.relationships.get(identifier)
        bond = second.relationships.get(identifier)
        reverse = other.relationships.get(second.ID)
        if getattr(prior, "log", ()) or not bond or not reverse:
            continue
        first_impressions = (prior, other.relationships.get(first.ID))
        if any(edge and min(edge.like, edge.trust) < -10 for edge in first_impressions):
            continue
        if min(bond.like, reverse.like) < 15 or min(bond.trust, reverse.trust) < 0:
            continue
        choices.append((bond.like + bond.trust + reverse.like + reverse.trust, other))
    return max(choices, key=lambda item: (item[0], item[1].ID), default=(0, None))[1]


def introduce(report, first, second, other, week):
    from dialogue.voices import temperament
    from wilder_worlds_core.border_greeting import CONTACTS
    from wilder_worlds_core.relationship_options import remember_conversation
    from wilder_worlds_core.services import history_beginning

    line = (f'{second.name} beckons a Clanmate over. “{other.name}, this is {first.name}. I thought you two might like to meet.” ')
    style = temperament(other)
    if style == "quiet":
        line += f'{other.name} dips their head shyly. “Hello. I hope you’re enjoying the Gathering.”'
    elif style == "wry":
        line += f'{other.name} grins. “If you’ve heard any embarrassing stories about me, I deny everything.”'
    else:
        line += f'{other.name} flicks their tail in greeting. “Good to meet you. Come sit with us.”'
    actual = [relationship(first, other, {"like": 6, "trust": 3}),
              relationship(other, first, {"like": 6, "trust": 3})]
    log_exchange(first, other, line)
    remember_conversation(first, other, player=first)
    history_beginning(first).setdefault(CONTACTS, {})[other.ID] = dict(
        home=str(first.status.group_ID), neighbor=str(other.status.group_ID), week=week, topic="introduction")
    report.setdefault("social", []).append(dict(ids=[first.ID, other.ID], topic="introduction",
                                                changes=actual, text=line))
    return {"like": 2, "trust": 2}, line


def topics(report, first, second, *, owner=None, game=None):
    """Only offer a visitor a conversation while both cats are at the Gathering."""
    from wilder_worlds_core.border_greeting import contact
    from wilder_worlds_core.services import rank

    if (not available(report, first, second, "talk")
            or first.status.group_ID == second.status.group_ID):
        return {}
    options = {"trail": "Compare hunting tricks", "company": "Sit together"}
    previous = contact(first, second) or {}
    from dialogue.voices import disposition
    wary = disposition(second, first) in ("guarded", "hostile")
    if previous.get("response") == "ignored" or wary:
        options["repair"] = "Try to clear the air"
    elif (first.moons >= 12 and rank(first) in ("warrior", "deputy", "leader")
          and rank(second) == "warrior" and second.moons >= 14):
        options["signal"] = "Suggest a border signal"
    edge = second.relationships.get(first.ID)
    if not wary and (second.ID in getattr(first, "mate", ()) or (
            getattr(first.relationships.get(second.ID), "romance", 0) >= 12
            and first.is_dateable(second) and second.is_dateable(first))):
        options["company"] = "Sit close together"
    if not wary and edge and edge.like >= 20:
        options["catch_up"] = "Catch up with them"
        if edge.trust >= 20:
            options["gathering_pact"] = "Arrange to look for each other at the next Gathering"
    if game is not None and owner is not None:
        incident = shared_fight(owner, game, first, second)
        if incident:
            options = {**dispute_options(first, second, incident), **options}
        from . import herb_visits

        options.update(herb_visits.options(owner, game, first, second))
        invite = optional_callback(game, "native.social.border.invite")
        if invite and (label := invite(first, second, game)):
            options["visit"] = label
        if not wary and introduction_target(report, first, second, owner):
            options["introduce"] = "Ask to meet one of their Clanmates"
        if not wary and "interwoven-fates" in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ()):
            from expansions.interwoven_fates import cross_clan_records, weekly_meetings

            pair = cross_clan_records.find(first, second)
            mates = second.ID in first.mate and first.ID in second.mate
            if mates or pair and pair["stage"] == "secret_meetings" and weekly_meetings.romance_open(first, second):
                options["bond_time"] = "Find a quieter moment together"
    return options


def signal_offer(first, second, world):
    from dialogue.voices import disposition, temperament
    from wilder_worlds_core.border_recruit import border_customs

    custom = border_customs(world, second.status.group_ID)
    bond = disposition(second, first)
    if bond in ("guarded", "hostile"):
        return False, "“A signal? I’d rather you kept your distance.”"
    if custom == "cautious" and bond not in ("friendly", "close", "devoted"):
        return False, "“You want me to signal a cat across the border? What am I supposed to tell my patrol?”"
    if custom == "formal":
        return True, "“Two flicks of the tail, then. We still make our reports and we still mark the border. Agreed?”"
    if temperament(second) == "wry":
        return True, "“Two flicks means hello. Three means I’ve got fleas. Think you can remember that?”"
    if custom == "welcoming" or bond in ("close", "devoted"):
        return True, "“Two little flicks of the tail. I’ll be looking for you.”"
    return True, "You agree to flick your tails twice if you meet on the border. “Just a hello. We both stay on our own side.”"


def exchange(first, second, topic, week, world=None):
    from wilder_worlds_core.border_greeting import CONTACTS, contact
    from wilder_worlds_core.services import history_beginning, rank

    previous = contact(first, second) or {}
    from dialogue.voices import disposition
    wary = disposition(second, first) in ("guarded", "hostile")
    turn = week // 4 + sum(map(ord, str(second.ID)))
    reply = previous.get("response")
    note = dict(home=str(first.status.group_ID), neighbor=str(second.status.group_ID),
                topic=topic, week=week)
    if wary:
        opening = "“What is it this time?”"
    elif reply == "answered":
        opening = "“I saw your tail before I saw you!”"
    elif reply == "ignored":
        opening = "“I called to you at the border. Did you hear me?”"
    elif previous.get("topic") == "trail":
        opening = "“Have you tried that hunting trick yet?”"
    elif previous.get("topic") == "company":
        opening = "“I saved you a spot.”"
    elif previous.get("topic") == "introduction":
        opening = "“Oh, hello again!”"
    elif previous.get("topic") == "gathering_pact" and 0 < week - previous.get("week", week) <= 16:
        opening = "“You found me! I remembered what we said last time.”"
    elif previous:
        opening = (
            "“There you are! I wondered if you’d come.”",
            "“Over here! Can you squeeze in?”",
            "“I’ve been looking for you.”",
            "“It’s good to see you again.”",
        )[turn % 4]
    else:
        opening = "“Mind if I join you?”"

    if wary and topic != "repair":
        if topic == "trail":
            words = "“I’m not giving you tips on catching our prey.”"
        else:
            words = "“There’s room over there.” A tail sweeps across the spot beside them."
        return {}, f"{second.name} draws back. {words}"
    if topic == "repair":
        detail = ("You explain why you kept walking. “I wish you’d told me then.”"
                  if reply == "ignored" else "You ask if you can start over. “Give me time.”")
        changes = {"trust": 2}
    elif topic == "signal":
        agreed, detail = signal_offer(first, second, world)
        if agreed:
            note["signal"] = week
        else:
            note["topic"] = "declined_signal"
        changes = {"trust": 3, "like": 2} if agreed else {}
    elif topic == "trail":
        if previous.get("topic") == "trail":
            detail = "You try the crouch together. “Better! This time I barely heard you.”"
        elif "apprentice" in rank(second):
            detail = "“My mentor says I stalk like a badger. Watch my paws. Am I really that loud?”"
        else:
            detail = "“See how the grass bends? I wait for the wind to rustle it before I move.”"
        changes = {"respect": 2, "like": 1}
    elif topic == "company" and not wary and (
            second.ID in getattr(first, "mate", ()) or (
                getattr(first.relationships.get(second.ID), "romance", 0) >= 12
                and getattr(second.relationships.get(first.ID), "romance", 0) >= 12
                and first.is_dateable(second) and second.is_dateable(first))):
        from .gathering_evening import previous_touch

        opening = previous_touch(first, second, week) or opening
        detail = (
            "You sit so close your whiskers brush. “Don’t look at me like that. I’m trying to keep a straight face.”",
            "A tail curls over your paws, hidden from the rest of the clearing. “I missed you.”",
            "You lean into the warmth of their flank. For once, you hope every leader has a long speech ready.",
            "“When we leave, let me go first. Last time I watched you walk away I nearly followed you.”",
            "You leave a careful whisker of space between you. Little by little it disappears.",
            "You feel a familiar paw press against yours. “I had so much to tell you. Now you’re here and I can’t think of a word.”",
            "You sit facing the leaders, tails just touching. “A whole moon,” comes a whisper by your ear. “And now it’ll be over in a heartbeat.”",
        )[turn % 7]
        changes = {"comfort": 3, "like": 2}
    elif topic == "gathering_pact":
        detail = (
            "You make plans for the next Gathering. “Even if we only have time to touch noses, come and find me.”",
            "You agree to meet here next moon. “And if I’m late, save me a place. I’ll do the same for you.”",
            "You pick out a spot where you can find each other next time. “I’ll be easy to spot. I’ll be the one looking for you.”",
        )[turn % 3]
        changes = {"trust": 4, "comfort": 2}
    elif topic == "catch_up":
        from dialogue.voices import temperament

        style = temperament(second)
        if previous.get("rank") and previous["rank"] != rank(second):
            detail = "You ask how things have changed. " + {
                "deputy": "“I used to complain about dawn patrol. Now I’m awake even earlier, trying to decide who to send.”",
                "leader": "“When someone asks for the leader, I still look over my shoulder. Then I remember they mean me.”",
                "elder": "“I thought I’d enjoy sleeping in. Turns out I miss hearing who’s going on patrol.”",
                "warrior": "“Nobody checked my crouch this morning. I caught myself looking over my shoulder twice.”",
                "medicine cat": "“The first time someone came running for me, I nearly went to fetch my mentor.”",
            }.get(rank(second), "“I’m getting used to it. It’s strange how differently cats look at you from one day to the next.”")
        else:
            prompt = (
                "You ask how the past moon’s been. ",
                "You settle beside them to trade news. ",
                "You tell them a little about home, then ask how they’ve been. ",
                "You ask what’s kept them busy since you last spoke. ",
            )[turn // 3 % 4]
            detail = prompt + {
                "wry": (
                    "“I’ve found a way to make sure someone comes looking for me. All I have to do is lie down.”",
                    "“A kit asked if I was alive when the first Clans formed. Go on, laugh. I’ve been waiting to tell you.”",
                    "“I made the softest nest in camp. I know because I keep finding other cats asleep in it.”"),
                "quiet": (
                    "“I had a whole story ready for you on the way here.” You wait. At last, the words come tumbling out.",
                    "“I’ve been sleeping badly. It’s easier to say that here. At home everyone wants to know why.” You sit a little closer.",
                    "“I’ve missed this.” An ear brushes yours. “Talking to someone who lets me finish.”"),
                "blunt": (
                    "“Better since I stopped trying to settle every quarrel in camp. Have you ever tried letting two fools wear each other out?”",
                    "“Long. I’ve had the same cat stepping on my tail every night. Tonight I’m moving my nest.”",
                    "“I had a row with a friend. I was wrong.” You wait for the rest. “Yes, I told them so. Eventually.”"),
                "plain": (
                    "“A little lonely, if I’m honest. Everyone goes straight to their nests after they eat. What’s it like in your camp?”",
                    "“I’ve been teaching a kit to whistle through a blade of grass. I wish you could’ve seen those ears prick up when it worked.”",
                    "“I kept wondering how you were getting on. I almost asked a patrol about you.” You trade news until the clearing falls quiet."),
            }[style][turn % 3]
        changes = {"like": 3, "comfort": 3, "trust": 2}
    else:
        if previous.get("topic") == "company":
            detail = "You settle shoulder to shoulder. This time the silence feels easy."
        else:
            detail = "You find a quiet spot away from the crowd. “I can hear myself think again.”"
        changes = {"comfort": 3, "like": 2}
    if topic != "signal" and not wary and "signal" not in note and type(previous.get("signal")) is int and not reply:
        if 0 <= week - previous["signal"] <= 12:
            note["signal"] = previous["signal"]
    note["rank"] = rank(second)
    book = history_beginning(first).setdefault(CONTACTS, {})
    if not isinstance(book, dict):
        raise ValueError("Your Gathering memories need review.")
    book[str(second.ID)] = note
    if detail.startswith("“"):
        detail = {
            "trail": "You ask for a hunting tip. ",
            "signal": "You suggest a way to greet each other on patrol. ",
            "company": "You settle close enough to hear a whisper. ",
        }.get(topic, "") + detail
    greeting = (
        f"{second.name} turns to you.", f"You catch {second.name}’s eye.",
        f"{second.name} raises their voice above the chatter.",
    )[turn % 3]
    return changes, f"{greeting} {opening} {detail}"


def flirt(first, second):
    from dialogue.voices import disposition, temperament

    feeling = disposition(second, first)
    if feeling == "hostile":
        return {}, {"comfort": -1}, f"You draw closer. {second.name} steps away. “Don’t. Find someone else to charm.”"
    if feeling == "guarded":
        return {}, {}, f"You ask {second.name} to slip away with you. “I’d rather stay here with my Clan.”"
    if feeling in ("devoted", "close"):
        return None, None, f"You brush your cheek against {second.name}’s. For a heartbeat you stay like that, whiskers tangled."
    if temperament(second) == "quiet":
        return None, None, f"You lean close to {second.name} so the others won’t hear your compliment. An ear tips toward you."
    return None, None, f"“I was hoping I’d see you tonight.” You make room for {second.name} beside you."


def small_talk(first, second, week):
    edge = second.relationships.get(first.ID)
    # Vary the question for both monthly and seasonal Gatherings.
    turn = week // 4 + sum(map(ord, str(second.ID)))
    opening = f"As you approach, {second.name} looks up."
    from dialogue.voices import disposition
    if disposition(second, first) in ("hostile", "guarded"):
        opening = f"{second.name} gives you a wary glance."
        line = (
            "I can spare a moment. What did you want to ask?",
            "Keep your voice down. I’m trying to listen.",
        )[turn % 2]
    elif getattr(edge, "comfort", 0) >= 40 or getattr(edge, "like", 0) >= 40:
        opening = (
            f"{second.name} waves you over with a flick of the tail."
            if turn % 2 else f"{second.name} brightens at the sight of you."
        )
        line = (
            "There you are! Come sit with me. I want to hear how you’ve been.",
            "I hoped I’d see you tonight. Tell me what I’ve missed.",
            "I saved you a spot. Quick, before someone else squeezes in!",
            "I was beginning to think I’d have to wait until next time to see you.",
        )[turn % 4]
    elif first.status.group_ID == second.status.group_ID:
        line = (
            "Can you see past all those ears? I picked the worst spot in the clearing.",
            "If I miss anything, will you tell me on the way home?",
        )[turn % 2]
    else:
        line = (
            "What’s the walk here like from your camp?",
            "You can always tell who’s here for the first time. Look at those wide eyes!",
            "Do your apprentices practice what they’ll say at their first Gathering, too?",
            "Can you hear the cheering from your camp, or is it too far away?",
        )[turn % 4]
    return f"{opening} “{line}”"


def converse(owner, game, identifier, target, action, *, expected_clan, expected_tick):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    first = game.clan.your_cat
    second = owner.all_cats.get(target)
    topic = None
    if isinstance(action, str) and action.startswith("talk:"):
        topic = action[5:]
        if topic not in topics(report, first, second, owner=owner, game=game):
            return None
        action = "talk"
    from . import clearing

    moment = None
    if isinstance(action, str) and action.startswith("moment|"):
        parts = action.split("|")
        if (len(parts) != 3 or parts[2] not in ("a", "b")
                or parts[1] not in clearing.moments(report, first, second)):
            return None
        moment, action = action, "moment"
    elif action == "moment":
        return None
    if not available(report, first, second, action):
        return None
    for cat in (first, second):
        groups = [
            group for group, ids in report["delegations"].items() if str(cat.ID) in ids
        ]
        if (
            len(groups) != 1
            or str(cat.status.group_ID) != groups[0]
            or cat.status.is_outsider
        ):
            raise ValueError("The Gathering conversation participant changed Clans")
    with changing(owner, game):
        changes = (
            {"like": 3, "trust": 2, "comfort": 2}
            if action == "talk"
            else {"like": -4, "trust": -2, "comfort": -2}
            if action == "insult"
            else {"romance": 3, "like": 2, "comfort": 1}
        )
        response = None
        if moment:
            dialogue, changes = clearing.play(report, first, second, moment)
        elif topic and topic.startswith("fight."):
            incident = shared_fight(owner, game, first, second)
            if incident is None:
                return None
            changes, response, dialogue = discuss_fight(first, second, topic, incident)
        elif topic and topic.startswith("herbs."):
            from . import herb_visits

            changes, dialogue = herb_visits.exchange(owner, game, first, second, topic)
        elif topic == "visit":
            invite = optional_callback(game, "native.social.border.invite")
            changes, dialogue = invite(first, second, game, accept=True)
        elif topic == "introduce":
            other = introduction_target(report, first, second, owner)
            if other is None:
                return None
            changes, dialogue = introduce(report, first, second, other, expected_tick)
        elif topic == "bond_time":
            from dialogue.voices import temperament

            style = temperament(second)
            dialogue = (f"You and {second.name} settle a little away from the other cats, where you can speak softly. "
                        + ("“I thought I'd have to spend the whole night pretending I wasn't looking for you.”" if style == "wry" else
                           "“I'm glad you came. I always wish we had more time together.”" if style == "quiet" else
                           "“I was hoping to get a moment with you before we have to go home.”"))
            changes = {"romance": 4, "comfort": 3, "trust": 2}
        elif topic:
            changes, dialogue = exchange(first, second, topic, expected_tick, game.clan)
        if not topic and not moment:
            if action == "talk":
                dialogue = small_talk(first, second, expected_tick)
            elif action == "flirt":
                attempt, response, dialogue = flirt(first, second)
                if attempt is not None:
                    changes = attempt
            else:
                dialogue = (
                    f"You take a jab at {second.name} just as the crowd falls quiet. "
                    "Several heads turn."
                )
        actual = [
            relationship(first, second, changes),
            relationship(second, first, changes if response is None else response),
        ]
        row = dict(
            ids=[str(first.ID), str(second.ID)],
            action=action,
            changes=actual,
            text=dialogue + " " + effect_text([str(first.name), str(second.name)], actual),
        )
        if topic == "visit":
            row["friend_visit"] = True
        log_exchange(first, second, row["text"])
        if topic in ("company", "bond_time") and changes:
            row["aside"] = clearing.remember_seat(report, owner, first, second, expected_tick)
        if moment:
            row["topic"] = moment
        else:
            report.setdefault("player_interactions", []).append(row)
        report.setdefault("social", []).append(row)
    return row

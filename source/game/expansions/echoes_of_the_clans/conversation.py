from wilder_worlds_core.services import optional_callback
from .selection import _guard
from .social import effect_text, log_exchange, relationship
from .transaction import changing

def available(report, first, second, action):
    ids = {identifier for group in report['delegations'].values() for identifier in group}
    if report.get('phase') != 'active' or not first or (not second) or (first is second) or first.dead or second.dead or (str(first.ID) not in ids) or (str(second.ID) not in ids) or getattr(first, 'faded', False) or getattr(second, 'faded', False) or (action not in ('talk', 'flirt', 'insult')):
        return False
    if action == 'flirt' and (not (first.is_dateable(second) and second.is_dateable(first))):
        return False
    return not any((row.get('action') == action and row.get('ids') == [str(first.ID), str(second.ID)] for row in report.get('player_interactions', [])))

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


def topics(report, first, second, *, owner=None, game=None):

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
    if game is not None and owner is not None:
        incident = shared_fight(owner, game, first, second)
        if incident:
            options = {**dispute_options(first, second, incident), **options}
        from . import herb_visits

        options.update(herb_visits.options(owner, game, first, second))
        invite = optional_callback(game, "native.social.border.invite")
        if invite and (label := invite(first, second, game)):
            options["visit"] = label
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
    elif previous:
        opening = "“There you are! I wondered if you’d come.”"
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
    else:
        if previous.get("topic") == "company":
            detail = "You settle shoulder to shoulder. This time the silence feels easy."
        else:
            detail = "You find a quiet spot away from the crowd. “I can hear myself think again.”"
        changes = {"comfort": 3, "like": 2}
    if topic != "signal" and not wary and "signal" not in note and type(previous.get("signal")) is int and not reply:
        if 0 <= week - previous["signal"] <= 12:
            note["signal"] = previous["signal"]
    book = history_beginning(first).setdefault(CONTACTS, {})
    if not isinstance(book, dict):
        raise ValueError("Your Gathering memories need review.")
    book[str(second.ID)] = note
    return changes, f"{second.name} turns to you. {opening} {detail}"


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
    if isinstance(action, str) and action.startswith('talk:'):
        topic = action[5:]
        if topic not in topics(report, first, second, owner=owner, game=game):
            return None
        action = 'talk'
    if not available(report, first, second, action):
        return None
    for cat in (first, second):
        groups = [group for group, ids in report['delegations'].items() if str(cat.ID) in ids]
        if len(groups) != 1 or str(cat.status.group_ID) != groups[0] or cat.status.is_outsider:
            raise ValueError('The Gathering conversation participant changed Clans')
    with changing(owner, game):
        changes = {'like': 3, 'trust': 2, 'comfort': 2} if action == 'talk' else {'like': -4, 'trust': -2, 'comfort': -2} if action == 'insult' else {'romance': 3, 'like': 2, 'comfort': 1}
        response = None
        if topic and topic.startswith("fight."):
            incident = shared_fight(owner, game, first, second)
            if incident is None:
                return None
            changes, response, dialogue = discuss_fight(first, second, topic, incident)
        elif topic and topic.startswith('herbs.'):
            from . import herb_visits
            changes, dialogue = herb_visits.exchange(owner, game, first, second, topic)
        elif topic == 'visit':
            invite = optional_callback(game, 'native.social.border.invite')
            changes, dialogue = invite(first, second, game, accept=True)
        elif topic:
            changes, dialogue = exchange(first, second, topic, expected_tick, game.clan)
        if not topic:
            if action == 'talk':
                dialogue = small_talk(first, second, expected_tick)
            elif action == 'flirt':
                attempt, response, dialogue = flirt(first, second)
                if attempt is not None:
                    changes = attempt
            else:
                dialogue = f'You take a jab at {second.name} just as the crowd falls quiet. Several heads turn.'
        actual = [relationship(first, second, changes), relationship(second, first, changes if response is None else response)]
        row = dict(ids=[str(first.ID), str(second.ID)], action=action, changes=actual, text=dialogue + ' ' + effect_text([str(first.name), str(second.name)], actual))
        if topic == 'visit':
            row['friend_visit'] = True
        from .conversation_replies import reply as _ww_gathering_reply
        _ww_reply = _ww_gathering_reply(owner, game, report, first, second, action)
        if _ww_reply is not None:
            row['dialogue_id'], _ww_line = _ww_reply
            row['text'] += '\n\n' + str(second.name) + ': ' + _ww_line
        log_exchange(first, second, row['text'])
        report.setdefault('player_interactions', []).append(row)
        report.setdefault('social', []).append(row)
    return row

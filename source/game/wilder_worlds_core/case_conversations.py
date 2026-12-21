import random

from . import hearings, social_news
from .hearing_jurisdiction import case_group, current_group, disclosure_groups, official, shunned
from .services import history_beginning, skill_paths
from .sneaking import present


TOPIC = "before_council"
ARCHIVE = "brook_murder_trial_archive"


def _scope(accused, group, game):
    past = (accused.history.beginning or {}).get(ARCHIVE, [])
    if not isinstance(past, list):
        return None
    key = hearings._crime_key(accused, game.clan.age, group=group)
    if not key:
        return None
    row = hearings.read(accused, game.clan.age)
    if row and (case_group(row) != group or row["stage"] != "pending" or row["crime_key"] != key):
        return None
    return group, accused.ID, key, len(past)


def _exchange(voter, scope, owner, game):
    for row in reversed((social_news.ledger(voter) or {}).get("talks", ())):
        fact = row.get("fact")
        if not isinstance(fact, dict) or fact.get("topic") != TOPIC or row.get("speaker") != voter.ID:
            continue
        origin = fact.get("origin")
        if not isinstance(origin, dict) or origin.get("case") != list(scope):
            continue
        listener = row.get("listener")
        advocate = owner.all_cats.get(listener) if isinstance(listener, str) else None
        if (advocate is None or advocate is voter or origin.get("voter") != voter.ID
                or origin.get("player") != advocate.ID or origin.get("kind") != TOPIC
                or origin.get("world") != str(game.clan.name)
                or type(origin.get("week")) is not int or origin["week"] != fact.get("tick")
                or type(origin.get("moon")) is not int or not isinstance(origin.get("victim"), str)
                or fact.get("actors") != [scope[1], origin["victim"]]
                or origin.get("stance") not in ("mercy", "exile", "shun", "rumor", "withdraw")
                or row.get("pledged") is not True or not fact.get("private") or row.get("chain") != [voter.ID]
                or not social_news.valid(fact, game, owner, historical=True)
                or row.get("tick") != fact["tick"] or row.get("heard_words") != fact["statement"]
                or row.get("id") != f"{fact['tick']}|{voter.ID}|{advocate.ID}|{fact['uid']}"
                or social_news.memory(advocate, row["id"]) != row):
            return None
        known = (social_news.book(advocate) or {}).get("known", {}).get("news:" + fact["uid"])
        sources = known.get("sources") if isinstance(known, dict) else None
        if not isinstance(sources, dict):
            return None
        source = sources.get(f"conversation:{voter.ID}:{fact['uid']}")
        if (isinstance(source, dict) and source.get("fact") == fact and source.get("pledged") is True
                and source.get("chain") == [voter.ID] and source.get("heard_tick") == fact["tick"]
                and source.get("speaker") == voter.ID and source.get("listener") == advocate.ID):
            return origin
        return None
    return None


def _deaths(accused, group, owner, game, *, in_hearings):
    from .clan_cases import facts

    actor = game.clan.your_cat
    for entry in hearings.public_crimes(accused, group=group):
        victim = owner.all_cats.get(entry["victim"])
        if not victim or not victim.dead or victim.faded:
            continue
        deaths = getattr(victim.history, "died_by", None)
        if not deaths or not isinstance(deaths[-1], dict) or deaths[-1].get("moon") != entry["moon"]:
            continue
        killer, known = facts(victim, owner)
        if killer is not accused or group not in disclosure_groups(known):
            continue
        if not (in_hearings or actor is accused or actor.ID in known.get("aware_individuals", ())
                or actor.ID in entry["revealed"].get("aware_individuals", ())):
            continue
        yield victim, entry["moon"]


def listeners(accused, owner, game, *, in_hearings=False):
    from .relationship_options import have_met

    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    if (not group or actor.moons < 6 or current_group(accused, game.clan) != group
            or not shunned(accused, group) or not present(actor, owner, game)
            or owner.all_cats.get(accused.ID) is not accused
            or getattr(game, "_ww_weekly_turn_processing", False)
            or social_news.ledger(actor) is None or social_news.book(actor) is None):
        return
    week = social_news.tick(game)
    if (actor.history.beginning or {}).get("ww_gossip_turn") == week:
        return
    scope = _scope(accused, group, game)
    if scope is None:
        return
    deaths = list(_deaths(accused, group, owner, game, in_hearings=in_hearings))
    if not deaths:
        return
    for voter in owner.all_cats.values():
        if (voter is actor or voter is accused or voter.moons < 12
                or current_group(voter, game.clan) != group or shunned(voter, group)
                or actor.ID not in voter.relationships or not present(voter, owner, game)
                or not have_met(voter, actor) or social_news.ledger(voter) is None):
            continue
        previous = _exchange(voter, scope, owner, game)
        for victim, moon in deaths:
            if previous and (previous["player"] != actor.ID or previous.get("stance") != "rumor"
                             or previous.get("victim") != victim.ID):
                continue
            key = (scope, week, actor.ID, voter.ID, victim.ID, moon, bool(previous))
            yield key, str(voter.name), f"Take back what you said about {victim.name}." if previous else (
                f"Talk about {victim.name}’s death.")


def participants(ticket, owner):
    scope, week, actor, voter, victim, moon, retract = ticket
    return tuple(owner.all_cats[key] for key in dict.fromkeys((actor, voter, scope[1], victim))
                 if key in owner.all_cats)


def options(ticket, owner):
    scope, week, actor, voter, victim, moon, retract = ticket
    name = str(owner.all_cats[scope[1]].name)
    lost = str(owner.all_cats[victim].name)
    if retract:
        yield "withdraw", "Take it back", f"I said {name} planned to kill {lost}. I didn’t know that. I shouldn’t have said it."
    elif actor == scope[1]:
        yield "mercy", "Ask for a chance", f"I can’t bring {lost} back. Let me hunt with an escort. I’ll take the first watch, too."
        yield "shun", "Ask to stay", "I know why you won’t share prey with me. Just don’t send me away."
    else:
        yield "mercy", "Ask for mercy", f"We’ve lost {lost}. Can’t we give {name} a chance to make amends?"
        yield "shun", "Keep the shunning", f"I wouldn’t drive {name} out. I wouldn’t share a nest with them yet, either."
        yield "exile", "Call for exile", f"After what happened to {lost}, I can’t sleep with {name} in camp."
        yield "rumor", "Start a rumor", f"What if {name} planned to kill {lost} all along?"


def prompt(ticket, owner):
    scope, week, actor, voter, victim, moon, retract = ticket
    companion = owner.all_cats[voter].name
    if retract:
        return f"“You wanted to tell me something?” {companion} asks."
    subject = "your hearing" if scope[1] == actor else f"{owner.all_cats[scope[1]].name}’s hearing"
    return f"You take {companion} aside to talk about {subject}. “Is this about {owner.all_cats[victim].name}?”"


def _answer(voter, actor, accused, victim, stance, rng):
    from dialogue.voices import temperament

    voice = temperament(voter)
    ally = voter.relationships[actor.ID]
    bond = voter.relationships.get(accused.ID)
    grief = voter.relationships.get(victim.ID)
    loyal = max(getattr(bond, "like", 0), getattr(bond, "romance", 0)) >= 45
    grieving = max(getattr(grief, "like", 0), getattr(grief, "romance", 0)) >= 45
    if stance == "withdraw":
        return False, f"I wish you’d said that sooner. I kept thinking about {victim.name} out there."
    if ally.trust < 0:
        return False, "You’ve given me precious little reason to take your word for anything."
    if grieving and stance == "mercy":
        return False, f"I still turn to tell {victim.name} every time I catch something. Don’t ask me to forgive so soon."
    if loyal and stance in ("exile", "rumor"):
        return False, f"I care about {accused.name}. Don’t ask me to turn my back on them."
    odds = 38 + ally.trust // 2 + getattr(ally, "respect", 0) // 5 + 10 * ("SPEAKER" in skill_paths(actor))
    if stance == "rumor":
        odds -= 25
        if str(voter.personality.trait).lower() in ("honest", "righteous", "careful"):
            return False, f"Unless you saw {accused.name} lying in wait, that’s just a guess."
    if rng.randrange(100) >= min(90, max(5, odds)):
        if stance == "rumor":
            return False, "Were you there? A guess like that could get a cat driven out."
        return False, ("I’ll make up my own mind, thanks." if voice == "blunt" else
                       f"I keep thinking about {victim.name}. I wish I could agree with you.")
    if stance == "mercy":
        return True, ("I’ll walk beside you on that first hunt." if actor is accused else
                      f"All right. If {accused.name} needs an escort, I’ll go.")
    if stance == "shun":
        return True, "Let’s give it another few moons. I can live with that."
    if stance == "exile":
        return True, f"I’ll speak up. I don’t want to share the clearing with {accused.name} either."
    return True, f"You think {accused.name} meant to do it? I hadn’t thought of that. What if you’re right?"


def speak(accused, ticket, stance, owner, game, *, in_hearings=False, rng=random):
    from .clan_customs import witness
    from .leadership_journey import savepoint
    from .relationship_options import remember_conversation

    if not any(key == ticket for key, _, _ in listeners(accused, owner, game, in_hearings=in_hearings)):
        raise ValueError("It’s too late for that conversation.")
    words = next((text for key, _, text in options(ticket, owner) if stance == key), None)
    if not words:
        raise ValueError("Choose what you want to say first.")
    scope, week, actor_id, voter_id, victim_id, moon, retract = ticket
    actor, voter, victim = (owner.all_cats[key] for key in (actor_id, voter_id, victim_id))
    with savepoint(owner, game, rng, participants=(actor, voter), history_participants=(actor, voter)):
        moved, reply = _answer(voter, actor, accused, victim, stance, rng)
        origin = dict(kind=TOPIC, world=str(game.clan.name), case=list(scope), victim=victim_id,
                      moon=moon, player=actor_id, voter=voter_id, stance=stance, persuaded=moved,
                      week=week, leader=official(owner, game.clan, scope[0], "leader") is accused)
        fact = dict(schema=1, kind="confidence", topic=TOPIC, private=True, firsthand=True,
                    world=origin["world"], origin=origin, uid=social_news.seal(origin), tick=week,
                    actors=[accused.ID, victim_id], chain=[], title="Before the hearing",
                    source_text=words, statement=reply)
        if not social_news.record_heard(voter, actor, owner, game, fact, pledged=True):
            raise ValueError("You’ve already spoken about this.")
        social_news.remember_words(voter, actor, game, fact, "intro", reply, words, owner=owner)
        remember_conversation(actor, voter, player=actor)
        history_beginning(actor)["ww_gossip_turn"] = week
        if stance == "rumor":
            if not moved:
                voter.relationships[actor.ID].trust -= 4
            witness(game, voter, "gossip", subject=accused, words=reply)
        elif retract:
            voter.relationships[actor.ID].trust -= 2
    return f'You say, “{words}”\n\n{voter.name} replies, “{reply}”'


def influence(voter, accused, group, owner, game, *, challenge=False, score=0):
    if not (social_news.ledger(voter) or {}).get("talks"):
        return 0
    key = hearings._crime_key(accused, game.clan.age, group=group, require_shunned=not challenge)
    past = (accused.history.beginning or {}).get(ARCHIVE, [])
    if not key or not isinstance(past, list):
        return 0
    talk = _exchange(voter, (group, accused.ID, key, len(past)), owner, game)
    if (not talk or talk.get("persuaded") is not True
            or f"{talk.get('victim')}:{talk.get('moon')}" not in key.split("|")):
        return 0
    if challenge:
        if talk.get("leader") is not True or not 0 <= social_news.tick(game) - talk["week"] <= 12:
            return 0
        return {"mercy": -1, "exile": 1, "rumor": 0.5}.get(talk["stance"], 0)
    if talk["stance"] == "shun":
        return min(12, max(-12, -10 - score))
    return {"mercy": 14, "exile": -14, "rumor": -7}.get(talk["stance"], 0)

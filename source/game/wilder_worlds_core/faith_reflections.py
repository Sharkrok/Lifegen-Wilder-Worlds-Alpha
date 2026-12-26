from random import Random

from dialogue.voices import disposition, temperament
from . import death_episodes, death_knowledge, omen_observations, social_news as news
from .hearing_jurisdiction import current_group
from .faith_development import shift
from .services import history_beginning, rank


KEY = "ww_faith_reflections"
THOUGHT = "ww_faith_reflection_thought"


def experience(player, owner, game, *, listener=None):
    grief = getattr(player, "illnesses", {}).get("grief stricken", {})
    cause = owner.all_cats.get(grief.get("grief_cat")) if isinstance(grief, dict) else None
    if (cause is not None and cause.dead and death_episodes.matches(player, cause)
            and death_knowledge.known_episode(player, cause, death_episodes.token(cause), game)
            and (listener is None or death_knowledge.known_episode(listener, cause, death_episodes.token(cause), game))):
        return dict(kind="loss", key=death_episodes.token(cause), cat=cause.ID)
    try:
        observed = omen_observations.recent(player, owner, game, weeks=4)
    except ValueError:
        observed = []
    if observed:
        row = max(observed, key=lambda item: item["tick"])
        readings = (player.history.beginning or {}).get(READINGS, [])
        if listener is not None and isinstance(readings, list) and any(
                isinstance(item, dict) and item.get("source") == row["uid"]
                and item.get("wait") == news.tick(game) for item in readings):
            return None
        return dict(kind="sign", key=row["uid"], description=row["description"])
    if listener is not None:
        waking = (player.history.beginning or {}).get("ww_waking")
        if (isinstance(waking, dict) and waking.get("listener") == listener.ID and waking.get("cat") == player.ID
                and waking.get("world") == str(game.clan.name) and waking.get("answer") in ("listen", "practice")
                and type(waking.get("week")) is int and 0 <= news.tick(game) - waking["week"] <= 4):
            return dict(kind="dream", key=f"dream:{waking['week']}:{listener.ID}")
    return None


def records(player):
    value = (player.history.beginning or {}).get(KEY, [])
    return value if isinstance(value, list) and all(isinstance(row, dict) and type(row.get("tick")) is int for row in value) else None


def offer(speaker, player, owner, game):
    from .camp_life import available

    if min(speaker.moons, player.moons) < 6 or not news.eligible(speaker, player, owner, game):
        return None
    group = current_group(player, game.clan)
    if group is None or not all(available(cat, owner, game, group) for cat in (speaker, player)):
        return None
    relationship = speaker.relationships.get(player.ID)
    if (disposition(speaker, player) not in ("friendly", "close", "devoted", "respectful")
            and (rank(speaker) not in ("elder", "medicine cat") and speaker.ID != player.mentor
                 or relationship is not None and relationship.trust < 0)):
        return None
    now, saved = news.tick(game), records(player)
    if saved is None or saved and now - saved[-1]["tick"] < 4:
        return None
    source = experience(player, owner, game, listener=speaker)
    if source is not None and any(row.get("source", {}).get("key") == source["key"] for row in saved if isinstance(row.get("source"), dict)):
        source = None
    if source is None:
        source = dict(kind="belief", key=f"belief:{now}")
    return dict(tick=now, speaker=speaker.ID, group=group, source=source)


READINGS = "ww_sign_readings"


def reading(speaker, player, owner, game):
    """Only a firsthand observation can prompt this question. No scheme data travels with it."""
    data = news.history(player) or {}
    if omen_observations.KEY not in data or rank(speaker) not in ("medicine cat", "leader"):
        return None
    from .staged_omens import VISIBLE_SIGN

    try:
        recent = omen_observations.recent(player, owner, game, weeks=4)
    except ValueError:
        return None
    group = current_group(player, game.clan)
    rows = data.get(READINGS, [])
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        return None
    now = news.tick(game)
    for sign in reversed(recent):
        if sign["group"] != group or sign["description"] != VISIBLE_SIGN:
            continue
        previous = [r for r in rows if r.get("source") == sign["uid"]]
        if any(r.get("listener") == speaker.ID or r.get("wait") == now for r in previous):
            return None
        return dict(kind="reading", speaker=speaker.ID, player=player.ID, tick=now, source=sign["uid"],
                    leader=rank(speaker) == "leader", second=any(r.get("opinion") for r in previous))
    return None


def read_sign(speaker, player, ticket, reply):
    rows = history_beginning(player).setdefault(READINGS, [])
    row = dict(source=ticket["source"], tick=ticket["tick"])
    if reply == "leave":
        row["wait"] = ticket["tick"]
        words = "[You decide to wait. You can still picture the blue wings against the earth.]"
    else:
        row["listener"] = speaker.ID
        row["observation"] = "A torn blue butterfly lay in the clearing."
        row["opinion"] = reply == "ask"
        if reply != "ask":
            words = ("I’ll bear that in mind. Until we know more, I don’t want any names put to this."
                     if ticket["leader"] else "I’m glad you told me exactly what you saw. Let me think on it.")
        elif speaker.no_faith or speaker.get_effective_faith() < 1:
            words = "Have you ever seen a kit chasing a butterfly? I’d want more to go on before I called it a warning."
        elif temperament(speaker) == "quiet":
            words = "[t_c lowers their voice.] I wonder if we’ve been careless with something precious. That’s only my guess."
        else:
            words = "Perhaps StarClan wants us to pay attention. I couldn’t tell you what to look for yet."
        if row["opinion"]:
            row["interpretation"] = words
    history_beginning(player)[READINGS] = (rows + [row])[-16:]
    return words


def dark_discussion(speaker, player):
    if getattr(player, "joined_df", False) or player.get_effective_faith() < 0:
        return True
    relation = speaker.relationships.get(player.ID)
    return (not speaker.no_faith and speaker.get_effective_faith() <= -2
            and relation is not None and relation.trust >= 35)


def viewpoint(speaker, source, player=None):
    faith = speaker.get_effective_faith()
    if faith <= -3 and not speaker.no_faith and player is not None and dark_discussion(speaker, player):
        if source["kind"] == "loss":
            return "Clanmates speak as though the stars decide everything. But the cats in the dark woods have their own stories of loss, too."
        if source["kind"] == "sign":
            return "Everyone says strange dreams and signs belong to StarClan. I wonder how often we mistake the voices that reach us."
        if source["kind"] == "dream":
            return "If a cat in your dream offers to teach you something, listen carefully. Think about what they want from you in return."
        return "The elders tell us to fear the Place of No Stars. I've wondered what the cats who live there would say about that."
    if source["kind"] == "loss":
        if faith >= 3:
            return "I like to think the stars hold a place for those we've lost. It helps me get through the nights."
        if faith <= -3 or speaker.no_faith:
            return "I don't know what comes after death. I do know the memories we have of them are real."
        return "I wish I knew what happens to us after we're gone. Sometimes the uncertainty is the hardest part."
    if source["kind"] == "sign":
        if faith >= 3:
            return "Perhaps StarClan wanted you to notice it. I can't say for certain what it means. Remember what you actually saw."
        if faith <= -3 or speaker.no_faith:
            return "The territory changes all the time. I'd wait for more evidence before looking for meaning in it."
        return "It may mean something, or it may have happened by chance. Keep it in mind either way."
    if source["kind"] == "dream":
        return "Dreams can leave us with a lot of questions. You don't have to decide what it meant before you're ready."
    if faith >= 3:
        return "I've always felt better knowing I can look to StarClan when I'm going through a difficult time."
    if faith <= -3 or speaker.no_faith:
        return "I don't always look to StarClan for guidance. I think we have to make many of our own choices."
    return "Some nights I find it easier to believe than others. I suppose I'm still figuring it out."


def conversation(speaker, player, owner, game, ticket):
    from .social_news_ui import META, choice

    if not ticket or ticket != offer(speaker, player, owner, game):
        return {META: {}, "intro": ["Let's talk another time."]}
    source = ticket["source"]
    if source["kind"] == "loss":
        lost = owner.all_cats[source["cat"]]
        intro = f"[You ask {speaker.name} whether {lost.name} can still hear you.]"
    elif source["kind"] == "sign":
        intro = f"[You tell {speaker.name} what you saw. {source['description']}]"
    elif source["kind"] == "dream":
        intro = "[You bring up the dream you spoke about before.]"
    else:
        intro = f"[You ask {speaker.name} what it’s like to walk among the stars.]"
    choices = {"stars": choice("I still want to believe StarClan is listening.", "stars")}
    if dark_discussion(speaker, player):
        choices["dark"] = choice("Perhaps the cats of the Dark Forest have something to teach us.", "dark")
    choices["uncertain"] = choice("I need more time to decide what I believe.", "uncertain")
    if "dark" not in choices:
        choices["own"] = choice("I want to make my own choices.", "own")
    choices["leave"] = choice("Leave the subject there.", "leave")
    return {META: {"faith_reflection": ticket}, "intro": [intro, viewpoint(speaker, source, player)],
            "intro_choices": choices,
            "stars": ["I hope that brings you comfort."], "dark": ["Be careful whose voice you follow."],
            "uncertain": ["Take your time."], "own": ["It's your life to live."],
            "leave": ["[You sit quietly for a moment.]"]}


def change_faith(player, answer):
    before = player.get_effective_faith()
    if player.no_faith or answer == "own":
        return before, before
    if answer == "stars":
        amount = 1
    elif answer == "dark":
        amount = -1
    else:
        amount = -max(-1, min(1, before))
    return before, shift(player, amount)



def answer(speaker, player, owner, game, ticket, selected):
    from .leadership_journey import savepoint
    from .life_events import brook_record_life
    from .neighbor_life import Native
    from integration.quarter_moon.rewards import apply

    if (selected not in ("stars", "dark", "uncertain", "own")
            or not ticket or getattr(game, "_ww_weekly_turn_processing", False)
            or ticket != offer(speaker, player, owner, game)
            or selected == "dark" and not dark_discussion(speaker, player)):
        return "Let's talk about it another time."
    source, now = ticket["source"], ticket["tick"]
    rng = Random(now)
    with savepoint(owner, game, rng, participants=(player, speaker), history_participants=(player, speaker),
                   journal_readonly=("records", "snapshot", "backup")):
        before, after = change_faith(player, selected)
        record = dict(ticket, answer=selected, before=before, after=after)
        history_beginning(player)[KEY] = records(player) + [record]
        bond = Native(game).relation(speaker, player)
        apply(game, bond, "trust", 4)
        text = f"{player.name} and {speaker.name} talked about their beliefs."
        people = [player, speaker]
        if source["kind"] == "loss":
            cause = owner.all_cats[source["cat"]]
            text = f"{player.name} and {speaker.name} talked about what happens after death while remembering {cause.name}."
            people.append(cause)
        elif source["kind"] == "sign":
            text = f"{player.name} told {speaker.name} about an unusual sign they had observed."
        elif source["kind"] == "dream":
            text = f"{player.name} and {speaker.name} revisited a dream they had discussed before."
        bond.log.append(text)
        brook_record_life(people, game.clan.age, game.clan.name, "Reflection on faith", text,
                          dict(ww_tick=now, source=source, answer=selected, private=True),
                          f"faith-reflection:{player.ID}:{now}", recipients=[player.ID, speaker.ID], observers=[player.ID, speaker.ID])
    if selected == "dark":
        if speaker.get_effective_faith() <= -2 and not speaker.no_faith:
            reply = "There are things the dead can teach us. But be sure you know what a lesson will cost."
        else:
            reply = "I hope you'll be careful. I know why those stories can be tempting."
    elif temperament(speaker) == "blunt":
        reply = {"stars": "Then hold on to that, if it helps.", "uncertain": "Fair enough. You don't have to make up your mind today.",
                 "own": "Well, they're your paws. You'll have to decide where they take you."}[selected]
    else:
        reply = {"stars": "I hope they hear you. I like to think they do.", "uncertain": "There's no hurry. You can think it over for as long as you need.",
                 "own": "I respect that. I can listen whenever you'd like to talk."}[selected]
    if after != before:
        reply += (" [Your faith shifts a little towards StarClan.]" if selected == "stars"
                  else " [Your faith shifts a little towards the Dark Forest.]" if selected == "dark"
                  else " [You feel a little less certain about your spiritual beliefs.]")
    return reply


def advance(owner, game, now):
    from .camp_life import available
    from scripts.event_class import Single_Event

    player = game.clan.your_cat
    group = current_group(player, game.clan)
    if group is None or player.moons < 6 or not available(player, owner, game, group):
        return
    source = experience(player, owner, game)
    old = (player.history.beginning or {}).get(THOUGHT)
    seen = old.get("seen", [old.get("source")]) if isinstance(old, dict) else []
    if not isinstance(seen, list):
        seen = []
    if source is None or source["key"] in seen or isinstance(old, dict) and type(old.get("tick")) is int and now - old["tick"] < 4:
        return
    faith = player.get_effective_faith()
    people = [player.ID]
    if source["kind"] == "loss":
        cause = owner.all_cats[source["cat"]]
        people.append(cause.ID)
        text = (f"You look up at the stars and think of {cause.name}. You wonder if they can still see the clearing."
                if faith >= 3 else f"You find yourself thinking about {cause.name} and wondering how much the living really know about what happens after death.")
    else:
        text = "You keep thinking about what you saw: " + source["description"] + " "
        text += "Could it have been a message from StarClan?" if faith >= 3 else "You wonder if it meant anything at all."
    history_beginning(player)[THOUGHT] = dict(seen=(seen + [source["key"]])[-12:], tick=now)
    event = Single_Event(text, ["misc"], people)
    event._ww_event_unknown_fields = {"ww_faith_viewer": player.ID}
    game.cur_events_list.append(event)

"""A familiar face across the border, and what a friend can tell someone at home."""

from copy import deepcopy

from wilder_worlds_core import border_greeting as greeting
from wilder_worlds_core.clan_cases import trusted
from wilder_worlds_core.hearing_jurisdiction import current_group, shunned
from wilder_worlds_core.services import history_beginning
from wilder_worlds_core.twoleg_food import tick

from . import meeting_scenes as scenes
from . import weekly_meetings as meetings

VISITS = "ww_border_friend_visits"
CONFIDENCES = "ww_border_friend_confidences"


def friends(first, second, game):
    pair = meetings.bond(first, second, game)
    return bool(pair and pair["stage"] == "friends" and not pair.get("trials")
                and pair["ww_meeting_kind"] == "friend"
                and first.ID not in second.mate and second.ID not in first.mate)


def invitation(first, second, game, *, accept=False):
    home, neighbor = (current_group(cat, game.clan) for cat in (first, second))
    if (first is not game.clan.your_cat or not home or not neighbor or home == neighbor
            or shunned(first, home) or shunned(second, neighbor)
            or not isinstance((first.history.beginning or {}).get(greeting.CONTACTS, {}), dict)
            or not friends(first, second, game)):
        return None
    prior = greeting.contact(first, second) or {}
    if prior.get("response") == "ignored":
        return None
    if not accept:
        return "Ask to meet again"
    note = dict(home=home, neighbor=neighbor, week=tick(game), topic="visit")
    if prior.get("response") in ("answered", "greeted"):
        note["border"] = True
    history_beginning(first).setdefault(greeting.CONTACTS, {})[second.ID] = note
    line = ("“This time let's pick a night when neither of us has to hunt.”"
            if note.get("border") else "“Somewhere quieter next time? I can hardly hear you!”")
    return {"trust": 2, "like": 2}, f"{second.name} nods. {line}"


def _scene(key, prompt, *replies):
    return dict(id=key, prompt=prompt, replies=list(replies), requires=[])


def reunion(first, second, game):
    note = greeting.contact(first, second)
    if (not note or type(note.get("week")) is not int or not 0 <= tick(game) - note["week"] <= 12
            or note.get("topic") not in ("visit", "border", "company", "signal", "trail", "repair")
            or not friends(first, second, game)):
        return None
    for cat, other in ((first, second), (second, first)):
        entries = (cat.history.beginning or {}).get(VISITS, {})
        if not isinstance(entries, dict):
            return None
        last = entries.get(other.ID)
        if last is not None and (not isinstance(last, dict) or type(last.get("week")) is not int
                                 or last["week"] >= note["week"]):
            return None
    reply = note.get("response")
    if reply == "ignored":
        return _scene(
            "border_apology", "“You heard me call, didn't you?” {partner} looks down at their paws.",
            scenes.reply("sorry", "Apologize for walking past",
                         "“I did. I'm sorry.” {partner} sighs. “Next time, even a nod would do.”", trust=3),
            scenes.reply("space", "Ask for space on patrol",
                         "“I need to keep moving when I'm hunting.” {partner} nods. “I'll wait until we're both free.”", respect=2),
        )
    if reply == "answered":
        opening = "{partner} flicks their tail twice. “Still remember what that means?”"
    elif reply == "greeted" or note.get("border"):
        opening = "“No hunting today?” {partner} grins. “Good. I was hoping we could talk.”"
    elif note["topic"] == "trail":
        opening = "{partner} creeps up on a dry leaf. “How was that? Any quieter than last time?”"
    else:
        opening = "“There you are!” {partner} makes room beside them. “I can finally hear myself think.”"
    return _scene(
        "border_friend", opening,
        scenes.reply("quiet", "Keep this between you",
                     "You settle beside {partner}. Neither of you wants to answer questions back in camp.", comfort=3),
        scenes.reply("tell", "Ask if you can tell a friend",
                     "“One friend,” {partner} agrees. “You can say we're friends. Just don't tell them where we meet.”",
                     trust=3),
    )


def remember(first, second, game, scene, answer):
    note = greeting.contact(first, second)
    row = dict(actor=first.ID, partner=second.ID, home=note["home"], neighbor=note["neighbor"],
               week=tick(game), share=scene == "border_friend" and answer == "tell")
    for cat, other in ((first, second), (second, first)):
        history_beginning(cat).setdefault(VISITS, {})[other.ID] = deepcopy(row)
    if scene == "border_apology":
        note["week"] = tick(game)
        note["response"] = "repaired" if answer == "sorry" else "space"


def conversations(actor, listener, owner, game):
    home = current_group(actor, game.clan)
    if (not home or shunned(actor, home) or shunned(listener, home)
            or not trusted(actor, listener) or not trusted(listener, actor)):
        return
    entries = (actor.history.beginning or {}).get(VISITS, {})
    heard = (listener.history.beginning or {}).get(CONFIDENCES, {})
    if not isinstance(entries, dict) or not isinstance(heard, dict):
        return
    for identifier, record in entries.items():
        if (not isinstance(record, dict) or record.get("actor") != actor.ID
                or record.get("partner") != identifier or record.get("home") != home
                or record.get("share") is not True or type(record.get("week")) is not int
                or not 0 <= tick(game) - record["week"] <= 12):
            continue
        other = owner.all_cats.get(identifier)
        if (not other or current_group(other, game.clan) != record.get("neighbor")
                or record.get("neighbor") in (home, None)):
            continue
        partner = (other.history.beginning or {}).get(VISITS, {})
        original = {k: v for k, v in record.items() if k not in ("listener", "told", "asked")}
        if not isinstance(partner, dict) or partner.get(actor.ID) != original:
            continue
        key = f"{actor.ID}|{identifier}"
        if "listener" not in record and key not in heard:
            yield ("confide", (identifier, record["week"])), "Tell a friend", (
                f"Tell {listener.name} you're friends with {other.name}. Keep the meeting place private.")
        elif record.get("listener") == listener.ID and heard.get(key) == record and "asked" not in record:
            if type(record.get("told")) is int and record["week"] <= record["told"] < tick(game):
                yield ("check_in", (identifier, record["week"])), "Talk about your friend", (
                    f"{listener.name} remembers what you said about {other.name}.")


def confide(actor, listener, owner, game, action):
    mode, (identifier, _) = action
    other = owner.all_cats[identifier]
    record = history_beginning(actor)[VISITS][identifier]
    if mode == "confide":
        record.update(listener=listener.ID, told=tick(game))
        text = f'You tell {listener.name} about your friendship with {other.name}. “I can keep a secret.”'
    else:
        record["asked"] = tick(game)
        text = f'{listener.name} lowers their voice. “How’s {other.name}? I hope you two still get to see each other.”'
    history_beginning(listener).setdefault(CONFIDENCES, {})[f"{actor.ID}|{identifier}"] = deepcopy(record)
    history_beginning(actor)["ww_last_conversation"] = tick(game)
    return text

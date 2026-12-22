from copy import deepcopy
import random

from dialogue.voices import disposition, temperament, upbringing
from . import social_news as news
from .hearing_jurisdiction import current_group
from .services import optional_callback


def together(other, player, owner, game):
    if not news.can_meet(other, player, owner, game) or min(other.moons, player.moons) < 6:
        return False
    group = current_group(player, game.clan)
    if not group or current_group(other, game.clan) != group or news.book(other) is None:
        return False
    if any(not getattr(cat, "in_camp", True) or getattr(cat.status, "is_exiled", lambda _: False)(group)
           for cat in (player, other)):
        return False
    presence = optional_callback(game, "native.camp.physical-presence")
    if presence is not None:
        here = presence()
        return here(player) and here(other)
    away = optional_callback(game, "native.camp.away_on_journey")
    return not away or not (away(player) or away(other))


def trusted(speaker, listener):
    return news.confides(speaker, listener) and disposition(listener, speaker) not in ("hostile", "guarded")


def reports(player, other, owner, game):
    if disposition(other, player) == "hostile":
        return
    for item in news.received(player, owner, game):
        if (item["origin"].get("kind") != "patrol" or not item.get("account")
                or item.get("private") or item.get("nursery_story")
                or item["origin"].get("group") != current_group(other, game.clan)
                or other.ID in item["chain"] or other.ID in item.get("witnesses", ())
                or news.knows(other, item["uid"]) or news.already_present(item, other, owner, game)):
            continue
        yield item


def sightings(witness, listener, owner, game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if "interwoven-fates" not in getattr(runtime, "selected", ()) or not trusted(witness, listener):
        return
    from expansions.interwoven_fates import cross_clan_records as records, cross_clan_witnesses as rules

    active = witness is game.clan.your_cat
    try:
        known = rules.mapping(witness)
    except ValueError:
        return
    for key, sight in known.items():
        try:
            rules.validate(sight, key, witness.ID, game.clan.age)
            if (sight["resolution"] != ("pending" if active else "kept_secret")
                    or game.clan.age - sight["moon"] > 3):
                continue
            first, second = [owner.all_cats.get(uid) for uid in sight["cats"]]
            if any(cat is None or cat.dead or getattr(cat, "faded", False) for cat in (first, second)):
                continue
            pair = records.find(first, second)
        except (ValueError, records.PairError):
            continue
        if (not pair or pair["revealed"] or pair["stage"] not in ("secret_meetings", "secret_mates")
                or pair.get("witnesses", {}).get(witness.ID) != sight
                or listener.ID in pair.get("witnesses", {})):
            continue
        involved = listener.ID in sight["cats"]
        partner = next((cat for cat in (first, second) if listener.ID in getattr(cat, "mate", ())
                        and cat.ID in getattr(listener, "mate", ())), None)
        if not active and not involved and partner is None:
            continue
        origin = dict(kind="quiet_warning", world=str(game.clan.name), witness=witness.ID,
                      pair=key, moon=sight["moon"])
        uid = news.seal(origin)
        if news.knows(listener, uid) or any(
            row.get("speaker") == witness.ID and (row.get("fact") or {}).get("uid") == uid
            for row in news.ledger(witness)["talks"]
        ):
            continue
        if involved:
            companion = second if listener is first else first
            words = f"I saw you with {companion.name}. I kept my mouth shut, but what if someone else sees you next time?"
        elif partner:
            companion = second if partner is first else first
            words = (f"I saw {partner.name} and {companion.name} together. I didn’t hear what they said. "
                     "I thought you’d want to ask about it yourself.")
        else:
            words = f"I saw {first.name} and {second.name} meet. I haven’t told anyone else. What would you do?"
        yield dict(schema=1, origin=origin, uid=uid, private=True, kind="confidence",
                   world=origin["world"], tick=news.tick(game), topic="quiet_warning",
                   actors=list(sight["cats"]), title="Between the two of us", chain=[],
                   firsthand=True, statement=words, source_text="I saw them myself.",
                   involved=involved, partner=bool(partner))


def support(player, other, owner, game):
    now = news.tick(game)
    for row in reversed(news.ledger(player)["talks"]):
        fact = row.get("fact")
        if (row.get("listener") != player.ID or not isinstance(fact, dict)
                or fact.get("sentiment") != "uneasy" or not fact.get("private")
                or type(row.get("tick")) is not int or not 0 <= now - row["tick"] <= 12
                or not news.valid(fact, game, owner) or not news.knows(player, fact["uid"])):
            continue
        origin = fact["origin"]
        speaker = owner.all_cats.get(row.get("speaker"))
        subject = owner.all_cats.get(origin.get("subject"))
        if (speaker is None or subject is None or subject is other or subject.dead
                or origin.get("speaker") != speaker.ID or origin.get("sentiment") != "uneasy"
                or row.get("chain") != [speaker.ID] or not trusted(speaker, player)
                or news.memory(speaker, row.get("id")) != row
                or not together(speaker, player, owner, game)):
            continue
        edge = speaker.relationships.get(subject.ID)
        if not edge or edge.trust > -25 or edge.comfort > -20:
            continue
        permission = row.get("support_permission")
        if permission is None and speaker is other:
            helpers = [cat for uid in player.relationships if uid not in (player.ID, speaker.ID, subject.ID)
                       and (cat := owner.all_cats.get(uid)) is not None
                       and disposition(player, cat) in ("friendly", "close", "devoted")
                       and disposition(cat, speaker) in ("friendly", "close", "devoted")
                       and together(cat, player, owner, game)]
            if helpers:
                helper = max(helpers, key=lambda cat: getattr(player.relationships[cat.ID], "trust", 0))
                return "ask", dict(id=row["id"], speaker=speaker.ID, helper=helper.ID, actors=[helper.ID], chain=[])
        if (isinstance(permission, dict) and permission.get("helper") == other.ID
                and permission.get("agreed") is True and "delivered" not in permission
                and type(permission.get("tick")) is int and row["tick"] <= permission["tick"] <= now
                and trusted(speaker, other) and disposition(other, speaker) in ("friendly", "close", "devoted")
                and disposition(other, player) not in ("hostile", "guarded")):
            origin = dict(kind="support_request", speaker=speaker.ID, helper=other.ID,
                          world=str(game.clan.name), request=fact["uid"])
            return "help", dict(id=row["id"], speaker=speaker.ID, uid=news.seal(origin), origin=origin,
                                actors=[speaker.ID], chain=[speaker.ID], schema=1, private=True,
                                title="A little company", kind="confidence", tick=now, world=origin["world"],
                                statement=f"{speaker.name} would like some company. Could you sit together for a while?",
                                source_text=f"{speaker.name} asked me to tell you.", firsthand=False)


def ask_permission(speaker, player, request, owner, game):
    helper = owner.all_cats[request["helper"]]
    agreed = trusted(speaker, helper)
    for cat in (speaker, player):
        news.memory(cat, request["id"])["support_permission"] = dict(
            helper=helper.ID, agreed=agreed, tick=news.tick(game)
        )
    if not agreed:
        return ["No, please. I know you trust each other. I’m not ready for that."]
    if temperament(speaker) == "quiet":
        return [f"All right. Could you ask {helper.name} to come sit with me? Don’t say why."]
    return [f"Yes. Tell {helper.name} I’d like some company. The rest stays between us."]


def offer(other, player, owner, game):
    if not together(other, player, owner, game):
        return {}
    result = {}
    for key, sender, recipient in (("listen", other, player), ("confide", player, other)):
        sight = max(sightings(sender, recipient, owner, game),
                    key=lambda item: item["origin"]["moon"], default=None)
        if sight:
            result[key] = sight
    if request := support(player, other, owner, game):
        result[request[0]] = request[1]
    account = max(reports(player, other, owner, game), key=lambda item: item["tick"], default=None) if len(result) < 3 else None
    if account:
        result["pass"] = account
    if not result:
        return {}
    return dict(sender=player.ID, other=other.ID, week=news.tick(game), clan=str(game.clan.name), options=result)


def open_topic(other, player, owner, game, ticket):
    from .social_news_ui import META, choice

    if not ticket or offer(other, player, owner, game) != ticket:
        return {META: {}, "intro": ["Maybe another time."]}
    choices = {}
    topics = ticket["options"]
    if "listen" in topics:
        choices["listen"] = choice("I promise. What happened?", "listen")
    if "confide" in topics:
        label = "Tell them you saw them." if topics["confide"]["involved"] else "Tell them who you saw."
        choices["confide"] = choice(label, "confide")
    if "pass" in topics:
        choices["pass"] = choice("Pass on the patrol news.", "pass")
    if "ask" in topics:
        helper = owner.all_cats[topics["ask"]["helper"]]
        choices["ask"] = choice(f"Can I ask {helper.name} to sit with you?", "ask")
    if "help" in topics:
        speaker = owner.all_cats[topics["help"]["speaker"]]
        choices["help"] = choice(f"Ask them to sit with {speaker.name}.", "help")
    choices["leave"] = choice("Leave it for now.", "leave")
    prompt = []
    if "ask" in topics:
        prompt.append(f"[You remember what {other.name} told you in confidence.]")
    if "help" in topics:
        prompt.append(f"[{speaker.name} said you could ask for company, as long as you didn’t say why.]")
    if "listen" in topics:
        prompt.append("There’s something I think you ought to know. Can you keep it to yourself?")
    if "confide" in topics:
        a, b = (owner.all_cats[uid] for uid in topics["confide"]["actors"])
        prompt.append(f"[You could tell {other.name} about seeing {a.name} and {b.name}.]")
    if "pass" in topics:
        story = topics["pass"]
        cat = owner.all_cats[story["chain"][-1]]
        prompt.append(f"[{cat.name} told you about the patrol. {story['account']}]")
    return {META: {"whisper": deepcopy(ticket)}, "intro": prompt, "intro_choices": choices,
            "leave": ["[You let the moment pass.]"]}


def answer(other, player, topic, owner):
    if topic.get("topic") == "quiet_warning":
        if topic["involved"]:
            return "You saw us? …How close were you?"
        if topic["partner"]:
            return "I’ll ask. Just… let me find the words first."
        if any(disposition(other, owner.all_cats[uid]) in ("close", "devoted") for uid in topic["actors"]):
            return "I know them. Please, give them a chance to explain before you tell anyone else."
        if temperament(other) == "blunt":
            return "You saw two cats talking. That’s all you know. Ask them."
        return "I’d wait. If you’re wrong, you can’t take it back."
    if disposition(other, player) == "guarded":
        return "I’ll ask the patrol myself."
    if upbringing(other) == "kittypet":
        return "My housefolk used to pass stories up and down the fence like that. Who told you first?"
    if temperament(other) == "quiet":
        return "Can we finish this somewhere quieter? Half the camp’s listening."
    if disposition(other, player) in ("close", "devoted"):
        return "I’m glad you came to me. I’d have been waiting all night to hear how they got on."
    return "Thanks. I missed them coming in."


def share(other, player, owner, game, ticket, action):
    from .leadership_journey import savepoint

    if action not in ("listen", "confide", "pass", "ask", "help") or not ticket:
        return None
    live = offer(other, player, owner, game)
    if not live or live != ticket or action not in live["options"]:
        return None
    topic = live["options"][action]
    sender, recipient = (other, player) if action == "listen" else (player, other)
    if action == "pass":
        from .camp_news import spoken
        words = spoken(topic, player, other, owner)
    else:
        words = topic.get("statement")
    people = [sender, recipient]
    if action == "help":
        people.append(owner.all_cats[topic["speaker"]])
    with savepoint(owner, game, random, participants=people, history_participants=people):
        if action == "ask":
            return ask_permission(other, player, topic, owner, game)
        if not news.record_heard(sender, recipient, owner, game, topic, pledged=topic["private"]):
            return None
        news.remember_words(sender, recipient, game, topic, "intro", words, owner=owner)
        if action == "help":
            for cat in (player, people[-1]):
                news.memory(cat, topic["id"])["support_permission"]["delivered"] = news.tick(game)
            return [f"[You tell {other.name}, “{words}”]", "Of course. I’ll take a mouse over and see if there’s room beside them."]
        if sender is other:
            return [words]
        return [f"[You tell {other.name}, “{words}”]", answer(other, player, topic, owner)]

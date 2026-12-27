"""Personal conversations, reputations and choices for a Dark Forest mentor."""
import random
from .clan_cases import trusted
from .clan_customs import witness
from .hearing_jurisdiction import current_group
from .patrol_authority import command
from .services import history_beginning, optional_callback, rank, skill_paths
from .sneaking import present
from .twoleg_food import tick


def fit_to_talk(cat):
    """Whether a living cat is well enough to join a conversation."""
    if cat is None or cat.dead or getattr(cat, "faded", False):
        return False
    unavailable = getattr(cat, "not_working", None)
    return not (callable(unavailable) and unavailable())


def safe_return(patrol, *, hunt=False):
    """A completed outing can lead to quiet conversation if everyone returned safely."""
    outcome = getattr(patrol, "_ww_public_patrol_outcome", None)
    if outcome is None or getattr(outcome, "antagonize", False):
        return False
    if any(getattr(outcome, field, None)
           for field in ("dead_cats", "lost_cats", "injury", "murder", "new_cat")):
        return False
    if hunt and "hunting" not in (getattr(patrol.patrol_event, "types", None) or ()):
        return False
    cats = getattr(patrol, "patrol_cats", ())
    return bool(cats) and all(fit_to_talk(cat) for cat in cats)


def willing_pair(first, second):
    """A cat with a strained bond can still agree to ordinary company."""
    if first is second or first.dead or second.dead:
        return False
    for source, target in ((first, second), (second, first)):
        edge = getattr(source, "relationships", {}).get(target.ID)
        if edge is not None and (any(getattr(edge, field, 0) < -10 for field in ("like", "trust", "comfort"))):
            return False
    return True


def insult(actor, cat, rng=random):
    if (actor.dead or cat.dead or cat.moons < 6 or
            actor.status.group_ID != cat.status.group_ID):
        return None
    if cat.mentor == actor.ID:
        if rng.random() < .65:
            return False, rng.choice((
                "I know I missed. You could show me where my paws should’ve gone.",
                "Is that what you tell the other warriors about me?",
                "You’re my mentor. I thought you’d be on my side.",
            ))
    elif actor.moons < 6 and rng.random() < .55:
        return True, rng.choice(("Did you hear that? I think the moss just hissed at me.",
                                  "Oh, terrifying. Should I go and fetch the leader?"))
    elif rank(actor) == "apprentice" and rank(cat) == "warrior" and rng.random() < .2:
        return True, "I’m meant to tell you off for that. Give me a moment to stop laughing."
    elif trusted(cat, actor) and rng.random() < .25:
        return True, "Oh, is that how it is? See if I save you the warm spot tomorrow."
    return None


HURT = "ww_hurt_words"


def _hurt(actor, cat):
    records = (cat.history.beginning or {}).get(HURT)
    row = records.get(actor.ID) if isinstance(records, dict) else None
    if isinstance(row, dict) and type(row.get("week")) is int and "group" in row:
        return row


def _conversation(actor, cat, game):
    if (actor is cat or actor.dead or cat.dead or cat.moons < 6
            or actor.moons < 6 or not current_group(actor, game.clan)
            or current_group(cat, game.clan) != current_group(actor, game.clan)):
        return False
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    return "interwoven-fates" in getattr(runtime, "selected", ())


def _reply(actor, cat, game, rng):
    prior = _hurt(actor, cat)
    if prior and prior["group"] == current_group(actor, game.clan) and (
            not prior.get("answered") or tick(game) <= prior["week"] + 1):
        if prior.get("answered") == "apology":
            return False, "You just said you were sorry. Did you even mean it?"
        return False, "I heard you the first time. Leave me alone."

    trait = str(cat.personality.trait)
    if cat.mentor == actor.ID:
        lesson = (cat.history.beginning or {}).get("training_hollow") or {}
        week = lesson.get("week_tick")
        if (lesson.get("mentor") == actor.ID and type(week) is int
                and 0 <= tick(game) - week <= 1):
            if lesson.get("exercise_success") is False:
                return False, "I know I got it wrong. I thought we were going to try again."
            if lesson.get("exercise_success") is True:
                return False, "But I finally got it right. I thought you’d be proud of me."
        if trait in ("insecure", "nervous", "anxious", "timid", "shy"):
            return False, "Do you wish you’d been given a different apprentice?"
        if trait in ("bold", "fierce", "rebellious"):
            return False, "Try showing me how it’s done instead."

    bond = cat.relationships.get(actor.ID)
    if bond and (bond.trust < 0 or bond.like < 0):
        if cat.is_littermate(actor):
            return False, "We shared a nest. You know exactly where to stick your claws."
        if cat.is_sibling(actor):
            return False, "You’re still my kin. That’s why it hurts when you say things like that."
        return False, "You’ve made it clear how you feel about me."
    if (cat.mentor != actor.ID and trusted(cat, actor)
            and trait in ("playful", "childish", "charismatic", "daring")
            and rng.random() < .4):
        return True, "That’s rich coming from you. Scoot over, you’re taking up all the sun."
    return insult(actor, cat, rng)


def delivered_insult(actor, cat, game, rng=random):
    personal = _conversation(actor, cat, game)
    reaction = _reply(actor, cat, game, rng) if personal else insult(actor, cat, rng)
    if reaction and reaction[0]:
        return reaction
    mentor = cat.mentor == actor.ID
    if mentor:
        witness(game, cat, "mentor")
    if personal:
        from .clan_customs import active

        history_beginning(cat).setdefault(HURT, {})[actor.ID] = dict(
            week=tick(game), group=current_group(actor, game.clan),
            mentor=mentor, code=mentor and "mentor" in active(game),
        )
    return reaction


def rival_insult(actor, cat, game, story):
    """Link an opening quarrel to last week's words, never to a later insult."""
    if story.get("kind") != "rivalry":
        return
    week = story.get("insult_week")
    if week is None and story.get("stage") == 0 and type(story.get("last_tick")) is int:
        week = story["last_tick"] - 1
    row = _hurt(actor, cat)
    if (row and row["week"] == week and not row.get("mentor") and not row.get("code")
            and row["group"] == current_group(actor, game.clan) == current_group(cat, game.clan)):
        return row


def _apology(actor, cat, game):
    row = _hurt(actor, cat)
    if (not row or row.get("answered") or row["group"] != current_group(actor, game.clan)
            or row["week"] >= tick(game) or actor.ID not in cat.relationships):
        return
    if row.get("code"):
        # A single incident has one reply, even if both menus lead to it.
        from .clan_customs import recent, _key

        for entry in recent(game):
            if (entry["rule"] == "mentor" and entry["witness"] == cat.ID
                    and entry["week"] == row["week"]):
                if "reply" not in entry:
                    yield ("sorry", _key(game, entry)), "Apologize", "Talk about what you said to your apprentice."
                return
    yield ("sorry", row["week"]), "Apologize", "Say you’re sorry for what you said."


def _make_amends(actor, cat, owner, game, incident):
    from . import camp_social_invites as invites

    row = _hurt(actor, cat)
    if invites.KEY in (actor.history.beginning or {}):
        request = invites.pending(actor, cat, game)
        if (request and "story_rival_apology" in invites.choices(request)
                and rival_insult(actor, cat, game, request["story"]) is row):
            invites.resolve(actor, cat, game, True, "story_rival_apology")
            return row["reply"]
    if isinstance(incident, tuple):
        from .clan_customs import answer, recent, _key

        answer(owner, game, ("answer", incident, "apology"))
        entry = next(r for r in recent(game) if _key(game, r) == incident)
        words = entry["reply"]["words"]
    elif not trusted(cat, actor):
        words = "I’m glad you said that. I still want a little space."
    elif row.get("mentor"):
        words = "All right. Could we go over it together next time?"
    elif cat.is_sibling(actor):
        words = "I missed sharing prey with you. Want to split something?"
    else:
        words = "It stung, you know. But I’m glad you came to find me."
    row.update(answered="apology", reply=words, apology_week=tick(game))
    history_beginning(actor)["ww_last_conversation"] = tick(game)
    return f'{cat.name} says, “{words}”'


def patrol_memory(patrol, game, success, category, result):
    actor = game.clan.your_cat
    if (not isinstance(result, tuple) or not result or not isinstance(result[0], str)
            or actor not in patrol.patrol_cats or actor.dead
            or not getattr(patrol, "patrol_event", None)):
        return result
    if category != "df":
        from .border_greeting import authored, recognize
        if authored(patrol.patrol_event):
            return recognize(patrol, game, result)
        if "border" not in (patrol.patrol_event.types or ()):
            return result
    for cat in patrol.patrol_cats:
        if cat is actor or cat.dead or cat.faded:
            continue
        from dialogue.voices import disposition, upbringing

        past = str(cat.backstory)
        home = upbringing(cat)
        stance = disposition(cat, actor)
        familiar = stance in ("close", "devoted")
        wary = stance in ("guarded", "hostile")
        key = "ww_first_dream_memory" if category == "df" else "ww_first_border_memory"
        if key in (cat.history.beginning or {}):
            continue
        if category == "df" and (home != "clan" or past.startswith("outsider")):
            if not familiar:
                continue
            words = "whispers, “Before I joined the Clan, I never dreamed of this forest. Where did I go then?”"
        elif home == "kittypet":
            if wary:
                words = "stops by a garden gate. You look back. “What? Keep walking.”"
            elif familiar:
                words = ("nudges you at a garden gate. “See that window? I used to sit there and wonder "
                         "what was out here.” Their whiskers brush yours. “Come on. Let’s go home.”" if success else
                         "stares through a garden gate. “If my housefolk called me now… would you wait for me?”")
            else:
                words = "glances through a garden fence. “Mind the gap under the gate. Dogs fit through there.”"
        elif home in ("loner", "rogue"):
            if wary:
                words = "takes the long way around a bramble patch. “You go first.”"
            elif familiar:
                words = ("hesitates at a bend in the trail. “Walk with me a bit, will you?” "
                         "The two of you walk the next stretch shoulder to shoulder." if success else
                         "stops short. “I spent a bad night here once. Can we go round?”")
            else:
                words = "skips a stretch of loose stones. “Quieter up here.”"
        else:
            continue
        history_beginning(cat)[key] = tick(game)
        if success and not wary:
            cat.create_one_relationship(actor).comfort += 2
        return (result[0] + f" {cat.name} {words}", *result[1:])
    return result


def memories(actor, cat, owner, game):
    from dialogue.voices import disposition, temperament, upbringing

    if not trusted(cat, actor):
        return
    stance = disposition(cat, actor)
    if stance == "guarded":
        return
    voice = temperament(cat)
    bond = cat.relationships[actor.ID]
    intimate = bond.trust >= (55 if voice == "quiet" else 40) and bond.comfort >= 10
    prior = str(cat.backstory)
    seen = (cat.history.beginning or {}).get("ww_shared_stories", {}).get(actor.ID, [])
    items = []
    if intimate and prior.startswith(("abandoned", "orphaned")):
        items.append(("nest", "“I used to wake up and check every nest to see who’d gone. I slept right through last night.”"))
    if intimate and prior.startswith(("halfclan", "outsider_roots")):
        items.append(("roots", "“Sometimes I catch a cat studying my face. I wonder if they can tell where my kin came from.”"))
    if cat.history.scar_events:
        items.append(("scar", "“If the kits ask, tell them it took three foxes to give me that scar.” A whisker twitches. “Maybe four.”"))
    if prior.startswith("otherclan") and any(
            rank(kit) == "kitten" and kit.status.group_ID == cat.status.group_ID
            and present(kit, owner, game) for kit in owner.all_cats.values()):
        items.append(("old", "“In my old Clan we told stories till the last kit fell asleep. I’d love to tell one here.”"))
    if intimate and upbringing(cat) == "kittypet":
        memory = {
            "quiet": "I miss the sound of my housefolk moving about downstairs. I haven’t told anyone here.",
            "blunt": "I miss my housefolk. There, I said it. Doesn’t mean I want to leave.",
            "wry": "I used to think my housefolk opened the door for fun. In, out, in, out… I’d give a lot to hear that latch again.",
            "plain": "My housefolk used to leave the window open just wide enough for me. I still wonder if they do.",
        }[voice]
        items.append(("garden", f"“{memory}”"))
    for key, text in items:
        if key not in seen:
            yield key, text


def social_choices(cat, owner, game):
    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    if (not group or actor is cat or not present(actor, owner, game)
            or not present(cat, owner, game) or current_group(cat, game.clan) != group):
        return
    record = actor.history.beginning or {}
    from .twoleg_vet import can_suggest

    if can_suggest(actor, cat, game):
        yield ("twoleg_care", cat.ID), "Suggest Twoleg care", "Ask the Clan to seek emergency help from Twolegs for this cat."
    if record.get("ww_last_conversation") != tick(game) and cat.moons >= 6:
        if _conversation(actor, cat, game):
            yield from _apology(actor, cat, game)
            familiar = optional_callback(game, "native.social.familiar.choices")
            if familiar:
                yield from familiar(actor, cat, game)
            border = optional_callback(game, "native.social.border.choices")
            if border:
                yield from border(actor, cat, owner, game)
        for key, text in memories(actor, cat, owner, game):
            if key == "old" and command(owner, game) == "leader":
                yield ("tell", key), "Invite them to tell it", text
                yield ("decline", key), "Maybe another night", text
            else:
                yield ("hear", key), "Listen", text
    if (record.get("ww_gossip_turn") != tick(game) and actor.moons >= 6 and cat.moons >= 6):
        for target in listeners(actor, cat, owner, game):
            yield ("defend", target.ID), f"Talk to {target.name}", f"Vouch for {cat.name}. If you push too hard, {target.name} may trust you less."
            yield ("gossip", target.ID), f"Gossip with {target.name}", f"Suggest {cat.name} can’t keep a secret. {target.name} might turn on you instead."


def listeners(actor, cat, owner, game):
    for listener in owner.all_cats.values():
        if (listener not in (actor, cat) and listener.moons >= 6
                and listener.status.group_ID == actor.status.group_ID and present(listener, owner, game)
                and actor.ID in listener.relationships and cat.ID in listener.relationships):
            yield listener


def _word_in_private(cat, mode, convinced, close, loyal):
    name = cat.name
    if mode == "defend":
        opening = f"“I’d trust {name} with a secret,” you say."
        if convinced:
            answer = (f"If you trust {name}, that’s good enough for me." if close else
                      f"I suppose I could give {name} a chance.")
        else:
            answer = ("I already like them. That doesn’t mean you get to decide what I tell them." if loyal else
                      f"Why are you so set on getting me to trust {name}?")
    else:
        opening = f"“If you want something kept quiet, I wouldn’t tell {name},” you murmur."
        if convinced:
            answer = (f"I trust you. I’ll watch what I say around {name}." if close else
                      "Then I’ll keep my secrets to myself for now.")
        else:
            answer = (f"I trust {name}. Right now I’m wondering if I can trust you." if loyal else
                      f"Funny. You’re the one whispering behind {name}’s back.")
    return opening, answer


def converse(cat, action, owner, game, rng=random):
    if not any(key == action for key, _, _ in social_choices(cat, owner, game)):
        raise ValueError("That conversation is no longer available.")
    actor = game.clan.your_cat
    mode, ident = action
    if mode == "twoleg_care":
        from .twoleg_vet import suggest

        return suggest(actor, cat, owner, game)
    if mode == "sorry":
        return _make_amends(actor, cat, owner, game, ident)
    if mode in ("confide", "check_in"):
        return optional_callback(game, "native.social.border.tell")(actor, cat, owner, game, action)
    if mode in ("peace", "friends", "rivals"):
        return optional_callback(game, "native.social.familiar.respond")(actor, cat, game, mode)
    if mode in ("defend", "gossip"):
        listener = owner.all_cats[ident]
        source, subject = listener.relationships[actor.ID], listener.relationships[cat.ID]
        odds = 45 + (source.trust - subject.trust) // 2 + 12 * ("SPEAKER" in skill_paths(actor))
        convinced = rng.randrange(100) < max(5, min(90, odds))
        opening, line = _word_in_private(
            cat, mode, convinced, trusted(listener, actor), trusted(listener, cat))
        if convinced:
            subject.trust += 4 if mode == "defend" else -4
        else:
            source.trust -= 4
        witness(game, listener, "gossip", kept=mode == "defend", subject=cat, words=line)
        history_beginning(actor)["ww_gossip_turn"] = tick(game)
        return f"{opening}\n\n{listener.name} replies, “{line}”"
    notes = history_beginning(cat).setdefault("ww_shared_stories", {})
    notes.setdefault(actor.ID, []).append(ident)
    history_beginning(actor)["ww_last_conversation"] = tick(game)
    cat.create_one_relationship(actor).comfort += -1 if mode == "decline" else 3
    if mode == "tell":
        witness(game, cat, "stories", kept=True)
        return f"{cat.name} gathers the kits close. By the end, they’re begging for another story."
    if mode == "decline":
        return f"{cat.name} nods. “I’ll save it for a rainy night.”"
    endings = {
        "nest": "“I might even sleep through the dawn patrol getting up tomorrow.”",
        "roots": "“Most days I hardly think about it. Then I get that look again.”",
        "scar": "“You’ll have to keep a straight face when I tell them, though.”",
        "old": "“I can still do all the voices. Even the badger.”",
        "garden": "“Do you think they still watch for me?” A sigh. “I hope they’re all right.”",
    }
    return f"{cat.name} goes on, {endings[ident]}"


def dream_choices(cat, owner, game):
    actor = game.clan.your_cat
    if not actor.dead or "echoes-and-embers" not in game._wilder_worlds_runtime.selected:
        return
    from scripts.cat.enums import CatGroup
    if (actor.status.group != CatGroup.DARK_FOREST or cat.dead or cat.faded
            or cat.moons < 6 or not cat.joined_df or cat.graduated_df
            or (actor.history.beginning or {}).get("brook_soul_lost")
            or (cat.history.beginning or {}).get("brook_soul_lost")
            or (actor.history.beginning or {}).get("ww_last_dream") == tick(game)):
        return
    if cat.df_mentor != actor.ID:
        if actor not in game._wilder_worlds_runtime.get("echoes-and-embers.mentor-options")(cat):
            return
        yield ("invite", cat.ID), "Offer to train", f"Ask {cat.name} to become your Dark Forest apprentice."
        return
    if cat.ID not in actor.df_apprentices:
        return
    yield ("practice", cat.ID), "Practice together", "Help your apprentice gain experience."
    for target in owner.all_cats.values():
        rel = cat.relationships.get(target.ID)
        if (target is not cat and target.moons >= 12 and rel and rel.like <= -30
                and present(cat, owner, game) and present(target, owner, game)
                and target.status.group_ID == cat.status.group_ID and target.status.alive_in_player_clan):
            yield ("demand", target.ID), f"Target {target.name}", "Demand a Clanmate’s death. Your apprentice may refuse or leave."


def dream(cat, action, owner, game, rng=random):
    if not any(key == action for key, _, _ in dream_choices(cat, owner, game)):
        raise ValueError("The dream has ended.")
    actor = game.clan.your_cat
    mode, cid = action
    if mode == "invite":
        request = game._wilder_worlds_runtime.get("echoes-and-embers.mentor-plan")(cat, actor)
        if rng.random() < .65:
            game._wilder_worlds_runtime.get("echoes-and-embers.mentor-commit")(request)
            line = f"{cat.name} touches noses with you. “When do we start?”"
        else:
            line = "“I already have a path through these woods.”"
    elif mode == "practice":
        cat.experience += 2
        cat.create_one_relationship(actor).trust += 2
        waking = optional_callback(game, "native.dark_forest.waking")
        if waking:
            waking().remember(cat, game, "lesson")
        line = f"{cat.name} tries the move again. This time you hit the ground first."
    elif not trusted(cat, actor) or rng.random() < .5:
        cat.leave_df()
        line = f"“I came here to train.” {cat.name} turns away and the forest fades."
        waking = optional_callback(game, "native.dark_forest.waking")
        if waking:
            waking().remember(cat, game, "refusal")
    else:
        from scripts.events import create_short_event
        target = owner.all_cats[cid]
        create_short_event(event_type="birth_death", main_cat=target, random_cat=cat, sub_type=["murder"])
        line = (f"{target.name} dies before dawn." if target.dead else
                f"{cat.name} returns before dawn. The demand went unfulfilled.")
    history_beginning(actor)["ww_last_dream"] = tick(game)
    history_beginning(cat)["ww_dream_lesson"] = dict(mentor=actor.ID, week=tick(game), action=mode)
    return line

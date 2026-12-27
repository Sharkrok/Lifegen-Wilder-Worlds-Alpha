"""A conversation belongs to one pair and, once expecting, one litter."""
from copy import deepcopy
from html import escape

from dialogue.voices import temperament, disposition, upbringing
from wilder_worlds_core import clan_wars
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import history_beginning
from . import cross_clan_records as records
from .cross_clan_pregnancy import VISIT
from .meeting_scenes import scene, reply
from .parentage_records import tick

BOOK = "ww_family_talks"


def book(actor, *, write=False):
    if write:
        return history_beginning(actor).setdefault(BOOK, {})
    return (actor.history.beginning or {}).get(BOOK, {})


def couple(actor, mate, game):
    if not actor or not mate or actor is not getattr(game.clan, "your_cat", None) or actor is mate:
        return False
    if any(cat.dead or cat.faded or cat.status.is_outsider for cat in (actor, mate)):
        return False
    a, b = (current_group(cat, game.clan) for cat in (actor, mate))
    if not a or not b or a == b:
        return False
    if mate.ID in actor.mate and actor.ID in mate.mate:
        return True
    pair = records.find(actor, mate)
    return bool(pair and pair["stage"] == "secret_mates")


def courting_pair(actor, mate, game):
    """An established cross-border romance can discuss kits without a mate promise."""
    if (not actor or not mate or actor is not getattr(game.clan, "your_cat", None)
            or actor is mate or min(actor.moons, mate.moons) < 14
            or {actor.gender, mate.gender} != {"male", "female"}):
        return False
    from .weekly_meetings import romance_open

    pair = records.find(actor, mate)
    if not pair or pair["stage"] != "secret_meetings" or not romance_open(actor, mate):
        return False
    for cat, other in ((actor, mate), (mate, actor)):
        tier = getattr(cat.relationships.get(other.ID), "romance_tier", None)
        if str(getattr(tier, "name", tier)).upper() not in ("FANCIES", "ADORES", "LOVES"):
            return False
    return True


def pending(actor, mate, game):
    for row in getattr(game.clan, "pregnancy_data", {}).values():
        story = row.get(VISIT)
        info = row.get("brook_cross_birth")
        if (story and info and story.get("actor") == actor.ID and story.get("partner") == mate.ID
                and story["mother"] == info["mother_id"]
                and {actor.ID, mate.ID} == {info["mother_id"], info["father_id"]}):
            return story, info["known_to_clans"]
    return None, False


def request(actor, mate, game, *, commit=False):
    """None leaves the ordinary in-camp invitation in charge."""
    if not (couple(actor, mate, game) or courting_pair(actor, mate, game)):
        return None
    queue = book(actor).get("requests", {})
    story, _ = pending(actor, mate, game)
    if mate.ID in queue:
        return "You’re already planning to ask when you meet."
    if story:
        # Don't tell an unsuspecting parent why the usual conversation is changing.
        if actor.ID == story["mother"] or story.get("shared"):
            return "You can talk about this litter when you meet."
    if min(actor.moons, mate.moons) < 14 or any(getattr(c, "no_kits", False) for c in (actor, mate)):
        return "You can’t plan for kits together right now."
    if commit:
        book(actor, write=True).setdefault("requests", {})[mate.ID] = tick(game)
    return ""


def outlook(actor, mate, game, *, one=False):
    edge = mate.relationships.get(actor.ID)
    trust = getattr(edge, "trust", 0)
    stance = disposition(mate, actor)
    close = stance in ("close", "devoted")
    voice = temperament(mate)
    trait = str(getattr(getattr(mate, "personality", None), "trait", ""))
    war = clan_wars.at_war_with(game.clan, str(actor.status.group_ID), str(mate.status.group_ID))
    duty = str(mate.status.rank) in ("medicine cat", "leader", "deputy")
    if war:
        reason = ("Our Clanmates are fighting. What if they ask our kit to choose a side?" if one else
                  "Our Clanmates are fighting. What if they start asking the kits whose side they’re on?")
    elif stance == "hostile":
        reason = "You’ll tell your Clan whatever you like. Where does that leave me?"
    elif stance == "guarded":
        reason = "I need to know you won’t change your mind as soon as you’re back in camp."
    elif duty:
        reason = "Every time I leave camp, some cat wants to know where I’ve been. How long could we keep this up?"
    elif trait in ("honest", "loyal", "righteous", "responsible"):
        reason = ("I won’t have our kit growing up ashamed of us." if one else
                  "I won’t have our kits thinking there’s something shameful about who they are.")
    elif voice == "quiet":
        reason = "I keep thinking of the whole Clan staring into the nursery. I don’t want that."
    elif upbringing(mate) == "kittypet":
        reason = ("Housefolk take kits away from their mothers. What if the Clans do that to our kit?" if one else
                  "What if they split the litter up? Housefolk do that. I couldn’t bear it.")
    elif voice == "blunt":
        reason = ("I want a say in where our kit grows up." if one else
                  "I won’t let them split the litter.")
    elif voice == "wry" and close:
        reason = "One little scrap with your ears and my tail and half the Clan will work it out anyway."
    else:
        reason = "I want them to know us both. I don’t want them crossing a border just to see us."
    private = war or stance in ("hostile", "guarded") or trust < 10 or voice == "quiet" or (not close and not duty)
    return ("quiet" if private else "tell"), reason, trust, war


def current(actor, mate, game):
    story, public = pending(actor, mate, game)
    if story is not None:
        return story, public
    past = book(actor).get("litters", {}).get(mate.ID)
    if past and (past.get("reunion") or not past.get("settled")
                 or "broken" in past and not past.get("confronted")):
        return past, bool((records.find(actor, mate) or {}).get("revealed"))
    return None, False


def archive(story, mother, father, game, known, kits):
    if not story or not any(not kit.dead for kit in kits):
        return
    actor = mother if story["actor"] == mother.ID else father
    saved = deepcopy(story)
    saved.update(born=tick(game), kits=[k.ID for k in kits], settled=known,
                 reunion=bool(known or story.get("shared")))
    saved.pop("contact", None)
    if not saved.get("shared"):
        # A question asked during pregnancy cannot establish the other parent’s knowledge.
        saved.pop("prompt", None)
        saved.pop("asker", None)
    litters = book(actor, write=True).setdefault("litters", {})
    past = litters.get(story["partner"])
    if (actor is father and isinstance(past, dict) and past.get("actor") == father.ID
            and past.get("partner") == past.get("mother") == mother.ID
            and past.get("shared") is True and past.get("reunion") is False
            and type(past.get("born")) is int and past["born"] >= 0):
        confirm_litter(past, father, mother)
    litters[story["partner"]] = saved


def confirm_litter(story, actor, mate):
    if "born" not in story or not story.get("kits") or story.get("settled"):
        return
    if story["actor"] != actor.ID or story["partner"] != mate.ID:
        raise ValueError("This litter belongs to a different conversation.")
    father = mate if actor.ID == story["mother"] else actor
    known = book(father, write=True).setdefault("confirmed_litters", {})
    kits = list(story["kits"])
    record = dict(mother=story["mother"], father=father.ID, kits=kits)
    if known.setdefault(kits[0], record) != record:
        raise ValueError("The birth record for this litter has changed.")


def litter_words(story, actor, *, confirmed=False):
    """Keep a distant parent’s first account grounded in the actual litter."""
    from wilder_worlds_core.litter_news import joined_names

    if "born" not in story:
        return "I’m expecting kits. They’re ours." if actor.ID == story["mother"] else "I’m expecting kits. Yours."
    cats = getattr(actor, "all_cats", {})
    kits = [cats.get(key) for key in story["kits"]]
    living = [k for k in kits if k and not k.dead and not k.faded]
    if not living or len(living) != len(kits):
        return "I wanted to talk to you about our litter." if confirmed else "I had our kits."
    # Names are inserted before the dialogue renderer substitutes the partner.
    names = joined_names([str(k.name).replace("{", "{{").replace("}", "}}") for k in living])
    if len(living) == 1:
        return f"We have a kit. I named them {names}." if not confirmed else f"Our kit’s name is {names}."
    return f"I had our kits. Their names are {names}." if not confirmed else f"Our kits’ names are {names}."


def placement_talk(story, actor, mate, now=None):
    from wilder_worlds_core.litter_news import joined_names

    cats = getattr(actor, "all_cats", {})
    litter = [cats.get(key) for key in story["kits"]]
    if any(k is None for k in litter):
        return None
    young = [k for k in litter if not k.dead and not k.faded and k.moons < 6]
    if not young or any(str(k.status.group_ID) != story["placed"] for k in young):
        return None
    names = joined_names([str(k.name).replace("{", "{{").replace("}", "}}") for k in young])
    stance = disposition(mate, actor)
    close = stance in ("close", "devoted")
    wary = stance in ("hostile", "guarded")
    fresh = now is not None and story.get("placement_tick", story.get("born")) == now
    leaders = story.get("deciding_leaders")
    decided = actor.ID in leaders if leaders else getattr(actor.status, 'is_leader', False)
    agreed = mate.ID in leaders if leaders else getattr(mate.status, 'is_leader', False)
    if str(actor.status.group_ID) == story["placed"]:
        if wary:
            question = "I’m only here to ask one thing."
        elif agreed:
            question = "I agreed to it. But when the time came, I nearly took it all back."
        elif decided:
            question = "I heard what you decided. I wanted to hear it from you."
        elif upbringing(mate) == "kittypet":
            question = "I used to think only housefolk could take a kit away."
        elif close:
            question = "I keep wanting to follow you home."
        else:
            question = "I’ve been waiting to ask you."
        if fresh:
            question += f" Have {names} settled in?" if len(young) > 1 else f" Has {names} settled in?"
            news = reply("news", "Describe the nest", "“It’s tucked right at the back. You can hardly feel a draft there.” {partner} nods.", comfort=3)
        else:
            question += f" How did {names} sleep?"
            news = reply("news", "Tell them about last night", "“There was a bit of fuss over the bedding. Fresh moss did the trick.” {partner} lets out a shaky breath.", comfort=3)
        if decided:
            defend = reply("defend", "I thought I was doing the right thing.",
                           "“I know what you told the Clans. I wanted to know what you’d say to me.”", comfort=-1)
        elif agreed:
            defend = reply("defend", "Do you regret agreeing to it?",
                           "“Every time I walk past the nursery.” {partner} looks away.", comfort=-1)
        else:
            defend = reply("defend", "I didn’t get to choose either.", "“I know. I just wanted to hear how they’re doing.”", comfort=-1)
        miss = (reply("miss", "I wish you were there too.", "“Then why am I hearing about it out here?” {partner} backs away.", comfort=-1)
                if wary else reply("miss", "I wish you were there too.", "“So do I.” {partner} leans closer." if close else "“I’d like that.”", trust=2))
        return scene("family_reunion", "{partner} stops a tail-length away. “" + question + "”", news, miss, defend)
    if fresh:
        offer = f"Do you want to know how {names} got on in the nursery?"
        answer = "“I wish you could see the nest. There’s so much moss in it I can barely see over the edge.”"
    else:
        offer = f"Do you want to hear how {names} slept?"
        answer = "“The softest moss in camp, and guess where the best spot was? Right under my chin.” You can almost picture it."
    if wary:
        lead = "{partner} keeps their distance. One ear turns toward camp."
        response = "“I know. I can’t talk about that right now.”"
        answer = "“The nest is warm. There’s always someone to keep watch.” {partner} says nothing more."
    else:
        lead = ("“I thought it’d be easier once we’d decided.” {partner} hesitates."
                if agreed else "“I thought I’d find you here.” {partner} hesitates.")
        response = ("“I know.” {partner} sits down beside you. This time neither of you makes a move to leave."
                    if close else "“I know. I wish you could’ve been there.”")
    return scene("family_reunion", lead + " “" + offer + "”",
                 reply("news", "Please. Even the little things.", answer, comfort=3),
                 reply("hurt", "I wanted to be there.", response, trust=0 if wary else 1),
                 reply("wait", "I can’t. Not yet.", "“All right. I’ll save it for another time.”"))


def reunion(story, actor, mate, now):
    if story.get("placed"):
        page = placement_talk(story, actor, mate, now)
        if page:
            return page
    words = litter_words(story, actor, confirmed=True)
    if actor.ID == story["mother"]:
        opening = "“" + words + "” You wait for {partner} to say something."
        prompt = ("“Say it again. Slowly. I want to remember every sound.”"
                  if disposition(mate, actor) in ("close", "devoted") else
                  "“I wish I could’ve been there.” {partner} scuffs the earth.")
        return scene("family_reunion", opening + "\n\n" + prompt,
                     reply("closer", "Sit close and talk about the birth", "For a while you sit flank to flank, telling {partner} what it was like.", comfort=2),
                     reply("lonely", "I needed you there.", "“I kept looking at the den entrance.” {partner} bows their head. “I’m sorry.”", trust=1),
                     reply("wait", "Stay quiet together", "You rest your chin on {partner}’s shoulder."))
    prompt = ("“I kept saying your name under my breath. I wanted you there so badly.”"
              if disposition(mate, actor) in ("close", "devoted") else
              "“I wasn’t sure I’d find you here tonight.”")
    return scene("family_reunion", "“" + words + "” {partner} watches your face. " + prompt,
                 reply("listen", "Tell me everything.", "You settle beside {partner}. “Start at the beginning. I’ve got time.”", comfort=2),
                 reply("care", "And you? Are you all right?", "“Tired.” {partner} leans against you. “I could sleep right here.”", trust=2),
                 reply("wait", "Sit beside them", "You touch noses and sit together in the quiet."))


def invitation(mate, actor):
    if disposition(mate, actor) in ("hostile", "guarded"):
        line = "“Leave your Clanmates here. I need a word with you.”"
    elif temperament(mate) == "quiet":
        line = "“Could you come over here a moment? I don’t want anyone else to hear.”"
    else:
        line = "“Come with me a little way. There’s something I need to tell you.”"
    return scene("family_invitation", "{partner} catches your eye. " + line,
                 reply("listen", "Follow and listen", ""),
                 reply("wait", "Another time. We’re being watched.", "“Another time. We’re being watched.”"))


def opening(actor, mate, game, *, private=True):
    story, public = current(actor, mate, game)
    if not (couple(actor, mate, game) or (private and (story or courting_pair(actor, mate, game)))):
        return None
    queued = book(actor).get("requests", {}).get(mate.ID)
    if story and "born" in story and not story.get("reunion") and (
            "broken" not in story or story.get("confronted")) and (
            public or story.get("shared") and story.get("decision")):
        # A private family remains in history for a later disclosure, but the
        # parents have finished this discussion and can plan another litter.
        story = None
    if story is None:
        if queued is None:
            return None
        if min(actor.moons, mate.moons) < 14 or any(getattr(c, "no_kits", False) for c in (actor, mate)):
            book(actor, write=True)["requests"].pop(mate.ID)
            return None
        if isinstance(queued, dict) and queued.get("private"):
            if not private:
                return None
            return scene("family_future", "Now that it’s just the two of you, {partner} settles close. “About what you asked me…”",
                         reply("ask_kits", "I still want to talk about kits.", ""),
                         reply("wait", "Let’s leave it for tonight.", "You let the question wait."))
        return scene("family_future", "You’ve been turning the question over in your head. Now {partner} is here, close enough to hear a whisper.",
                     reply("ask_kits", "Have you ever thought about us having kits?", ""),
                     reply("wait", "Save it for another night", "You let the question wait."))
    if tick(game) <= story["onset"] and actor.ID != story["mother"]:
        return None
    if "born" not in story:
        book(actor, write=True).get("requests", {}).pop(mate.ID, None)
    if story.get("broken") is not None and not story.get("confronted"):
        if not private:
            return invitation(mate, actor)
        story["confronted"] = True
        if story["decision"] == "tell":
            line = ("You gave me your word! Why did you tell them?" if temperament(mate) == "blunt"
                    else "You told them. I asked you for one thing, and you told them.")
        else:
            line = "I waited for you. You promised we’d tell them together. What happened?"
        if temperament(mate) == "quiet":
            line = "I keep going over what you promised me. Did you mean it, even then?"
        return scene("family_hurt", "{partner} won’t meet your eyes. “" + line + "”",
                     reply("sorry", "I was scared. I should’ve come to you.", "“I was scared. I should’ve come to you.”\n“Yes. You should have.”", comfort=1),
                     reply("defend", "I did what I thought was best.", "“For the kits? Or for you?” {partner} turns away.", trust=-3),
                     reply("wait", "Give them space", "This time you let {partner} leave first."))
    if story.get("reunion") and "born" in story:
        if not public and not private:
            return invitation(mate, actor)
        if not public:
            confirm_litter(story, actor, mate)
        page = reunion(story, actor, mate, tick(game))
        page["kit_ids"] = list(story["kits"])
        return page
    if public and story.get("shared"):
        if story.get("discussed"):
            return None
        return nursery_plans(actor, mate, game)
    if story.get("shared") or story.get("prompt") and actor.ID != story["mother"]:
        story["shared"] = True
        if public:
            return None
        if story.get("promise") and story.get("decision"):
            return None
        return discuss(actor, mate, game, story)
    born = "born" in story
    if actor.ID == story["mother"]:
        line = litter_words(story, actor)
        stance = disposition(mate, actor)
        if stance == "hostile":
            lead = "“Well?” {partner} stays a tail-length away. “Say what you came to say.”"
        elif stance == "guarded":
            lead = "“You’ve hardly said a word.” {partner} glances back at the border. “Have I done something?”"
        elif stance in ("close", "devoted"):
            lead = "{partner} brushes your cheek. “You’ve got that look again. What is it?”"
        else:
            lead = "“You wanted to see me?” {partner} settles beside you."
        return scene("family_tell", lead,
                     reply("tell_mate", line, f"“{line}”"),
                     reply("wait", "I can’t tell you yet.", "“I thought I could say it. I can’t. Not yet.”"))
    plan, reason, trust, war = outlook(actor, mate, game)
    now = tick(game)
    if story.get("last_seen") != now:
        story.update(last_seen=now, visits=story.get("visits", 0) + 1)
    noticed = story.get("visits", 1) >= 2 or now - story["onset"] >= 4
    stance = disposition(mate, actor)
    willing = stance not in ("hostile", "guarded") and (
        (trust >= 35 and not war and plan == "tell")
        or (trust >= 15 and story["visits"] >= (3 if war or plan == "quiet" else 2)))
    if story.get("heard"):
        if story.get("heard_kind") == "rumor":
            line = "You keep hearing that question. What if the gossip about {partner} is true?"
            challenge = reply("gentle", "I heard a rumor. Are you all right?", "“Cats are talking. I wanted to hear it from you.”")
        else:
            line = ("You try to picture {partner} curled around a nestful of kits. When did she last come to see you?"
                    if story.get("heard_kind") == "birth" else
                    "You thought you’d hear it from {partner} first. Now that she’s here, you hardly know how to ask.")
            challenge = reply("hurt", "Why didn’t you tell me?", "“Why did I have to hear it from someone else?”")
        return scene("family_signs", line,
                     reply("ask_truth", "Are they mine?", "“Is it true about the kits? Are they mine?”"),
                     challenge,
                     reply("wait", "Leave it for now", "You’re not ready to ask."))
    if willing:
        if not private:
            return invitation(mate, actor)
        story["shared"] = True
        confirm_litter(story, actor, mate)
        words = litter_words(story, actor)
        if temperament(mate) == "quiet":
            intro = f"“Let me get this out before I lose my nerve. {words}”"
        elif story.get("withheld"):
            intro = f"“I meant to tell you sooner. {words}”"
        else:
            intro = "“Come closer.” {partner} tucks her nose against your ear. “" + words + "”"
        if public:
            return nursery_plans(actor, mate, game, intro)
        return discuss(actor, mate, game, story, intro)
    story["withheld"] = True
    if not noticed and queued is None:
        return None
    if not noticed:
        return scene("family_signs", "“Have you ever thought about kits?” you ask. {partner} goes very still.",
                     reply("gentle", "Did I say something wrong?", "“Did I say something wrong?”"),
                     reply("wait", "Don’t press her", "You settle beside her and let the silence stretch."))
    story["suspicious"] = True
    line = ("There’s a milky scent in {partner}’s fur. You know it from the nursery." if born else
            "Halfway up the slope, {partner} stops for breath again. When you lean close, she shifts her belly away.")
    return scene("family_signs", line + " You count back the nights since you last curled up together. Could it be…?",
                 reply("ask_truth", "Are you hiding something from me?", "“Is there something you’re afraid to tell me?”"),
                 reply("gentle", "Whatever it is, I’ll listen.", "“I’m listening. Take your time.”"),
                 reply("wait", "Wait for her to bring it up", "You walk a little slower beside her."))


def nursery_plans(actor, mate, game, intro=""):
    stance = disposition(mate, actor)
    voice = temperament(mate)
    war = clan_wars.at_war_with(game.clan, str(actor.status.group_ID), str(mate.status.group_ID))
    if stance in ("hostile", "guarded"):
        worry = "If your Clan wants the kits, will you even ask me what I want?"
        together = "“Then let me finish before you say anything.” {partner} keeps a tail-length between you."
        wish = "“I want to hear you tell your leader the same thing you tell me here.”"
    else:
        if war:
            worry = "How do we get to each other if our patrols are fighting at the border?"
            wish = "“A truce. Just long enough for us to see them together, even if it’s only once.”"
        elif upbringing(mate) == "kittypet":
            worry = "Housefolk sometimes find a different home for each kit. Will our leaders split them up too?"
            wish = "“One nest. I don’t care whose camp it’s in as long as they stay together.”"
        elif voice == "quiet":
            worry = "Do you think they’ll even ask us where the kits should live?"
            wish = "“I want them to know both our voices. Even before their eyes open.”"
        elif voice == "blunt":
            worry = "What if both Clans lay claim to the litter?"
            wish = "“Keep the litter together. If a leader wants to argue about it, they can argue with me.”"
        elif stance in ("close", "devoted"):
            worry = "I want us to share a nest when they come. Do you think our leaders would let us?"
            wish = "“I want you there when they open their eyes. I want to see which of us they climb over first.”"
        else:
            worry = "What if our leaders each want the whole litter?"
            wish = "“I want them to grow up together. And to know both of us.”"
        together = ("“Right beside me?” {partner} presses close. “I’d like that.”"
                    if stance in ("close", "devoted") else
                    "“All right. I’ll do most of the talking if you like.” {partner} gives a small nod.")
    propose = "Let’s speak to our leaders together."
    if getattr(actor.status, "is_leader", False) or getattr(mate.status, "is_leader", False):
        propose = "Let’s decide what we want first."
        if stance in ("hostile", "guarded"):
            wish = "“I want to hear you say the same thing in front of both Clans.”"
        elif getattr(mate.status, "is_leader", False):
            worry = ("My warriors will expect me to put the Clan first. What if that means fighting yours?"
                     if war else "How do I speak for my Clan when all I can think about is our kits?")
            wish = "“A little time to be their parent before anyone asks me to be their leader.”"
        else:
            worry = "When your warriors ask where the kits belong, will you let me stand beside you?"
            wish = "“I want to hear our kits call for both of us.”"
    lead = intro or "“I’ve been thinking about what you said.” {partner} glances toward camp."
    return scene("family_known", lead + f"\n\n“{worry}”",
                 reply("together", propose, "“" + propose + "”\n" + together, trust=2),
                 reply("listen", "What do you want?", "“What do you want?”\n" + wish, comfort=2),
                 reply("wait", "I need a little time.", "“I need to think. Can we talk about this next time?”"))


def discuss(actor, mate, game, story, intro=""):
    plan, reason, _, _ = outlook(actor, mate, game, one=len(story.get("kits", ())) == 1)
    if plan == "tell" and temperament(mate) == "blunt":
        wish = "Will you stand with me and tell both Clans?"
    elif plan == "quiet":
        wish = "Don’t tell anyone. Not yet."
    else:
        wish = "Let’s tell both Clans before someone else does."
    return scene("family_plan", (intro or "{partner} glances around before speaking.") + f"\n\n“{reason} {wish}”",
                 reply("quiet", "Let’s keep it between us.", ""),
                 reply("tell", "Let’s tell both Clans.", ""),
                 reply("wait", "I need time to think.", "“I need to think.”\n“Then we’ll talk again.”"))

def future_reply(prompt, *, ask_about_border=False):
    replies = [
        reply("together", "I want us to try.", "“I want that too.” You curl up together, nose to nose.", trust=2, comfort=2),
        reply("wait", "Let’s take our time.", "“There’s no hurry.” A tail settles over yours."),
    ]
    if ask_about_border:
        replies.append(reply("border", "Which Clan would they grow up in?", ""))
    return scene("family_future_reply", prompt, *replies)


def advance(actor, mate, game, scene_id, answer, *, private=True):
    """Return a further choice or leave the selected reply ready for the visit log."""
    action = answer["id"]
    story, public = current(actor, mate, game)
    if scene_id == "family_invitation":
        if action == "wait":
            return None
        follow = opening(actor, mate, game) if story else None
        if not follow:
            raise ValueError("That moment has passed.")
        return follow
    if scene_id == "family_reunion":
        if not story or not story.get("reunion"):
            raise ValueError("That moment has passed. Talk again when you meet.")
        if action in ("defend", "miss", "hurt", "care") or answer.get("label") in (
            "Please. Even the little things.", "I can’t. Not yet."
        ):
            line = answer["label"]
            spoken = f"“{line}” you ask." if line.endswith("?") else f'“{line.rstrip(".")},” you say.'
            answer["text"] = f'{spoken}\n\n{answer["text"]}'
        if action == "wait" and story.get("placed") and placement_talk(story, actor, mate):
            return None
        if not public:
            confirm_litter(story, actor, mate)
        story.update(reunion=False, shared=True, discussed=True)
        if not public and not story.get("decision") and action != "wait":
            return discuss(actor, mate, game, story, answer["text"])
        return None
    if scene_id == "family_known":
        if not story or not public or not story.get("shared"):
            raise ValueError("Things have changed. Talk it over when you meet again.")
        if action != "wait":
            story["discussed"] = True
        return None
    if action == "wait" or scene_id == "family_hurt":
        return None
    if scene_id == "family_future":
        queued = book(actor).get("requests", {})
        if mate.ID not in queued or (story and "born" not in story):
            raise ValueError("Things have changed. End this visit and meet again.")
        resuming = isinstance(queued.pop(mate.ID), dict)
        _, reason, trust, war = outlook(actor, mate, game)
        stance = disposition(mate, actor)
        if stance in ("hostile", "guarded"):
            answer.update(text=("“Kits? With you? I can barely stand being here tonight.”"
                                if stance == "hostile" else
                                "“I don’t know where I stand with you half the time. Let’s sort that out first.”"))
            return None
        if war or trust < 20 or any(getattr(c, "no_kits", False) for c in (actor, mate)):
            answer.update(text=("“I’ve thought about it. Not while we’re at war. " + reason + "”"
                                if war else "“Slow down. I’m still getting used to the idea of us.”"))
            return None
        voice = temperament(mate)
        if resuming:
            prompt = "“I tried to sleep after we talked. I kept thinking about our kits.” {partner} tucks a paw over yours."
        else:
            if stance not in ("close", "devoted"):
                words = "Sometimes. I didn’t know if you’d want that too."
            elif upbringing(mate) == "kittypet":
                words = "I picture them all piled up on a blanket. Silly, isn’t it? Where would we find a blanket?"
            else:
                words = {
                    "blunt": "Every time I have to say goodbye to you, I wonder what it’d be like to go home together. To them.",
                    "quiet": "I have a name picked out. I’ve never said it out loud.",
                    "wry": "One with your ears and my sense of mischief? We’d never get a wink of sleep.",
                    "plain": "Sometimes, when I wake up, I can almost feel them squirming between us.",
                }[voice]
            prompt = "“Have you ever thought about us having kits?”\n\n{partner} leans against you. “" + words + "”"
        if not private:
            answer.update(text=prompt + "\n\nYou touch noses. “Let’s find somewhere quiet next time.”", effects={"comfort": 2})
            queued[mate.ID] = dict(private=True, tick=tick(game))
            return None
        if {actor.gender, mate.gender} != {"male", "female"}:
            answer.update(text=prompt + " “I’d love to raise kits with you one day.”", effects={"comfort": 2})
            return None
        return future_reply(prompt, ask_about_border=True)
    if scene_id == "family_future_reply":
        if action == "border":
            _, reason, _, _ = outlook(actor, mate, game)
            return future_reply("“And when we have to take them home? Which side of the border?”\n\n"
                                "{partner} looks away. “" + reason + "”")
        return None
    if story is None or (public and scene_id not in ("family_signs", "family_tell")):
        raise ValueError("Your family’s circumstances have changed. Meet again to talk it over.")
    if scene_id in ("family_signs", "family_tell"):
        _, reason, trust, war = outlook(actor, mate, game)
        if scene_id == "family_signs":
            stance = disposition(mate, actor)
            if stance == "hostile" or (stance == "guarded" and action != "gentle"):
                words = ("Who put you up to this?" if story.get("heard") else
                         "I came to see you. I didn’t come to be questioned.")
                if action == "gentle":
                    words = "You’ll listen, will you? You never did before."
                answer.update(text=answer["text"] + " {partner} turns away. “" + words + "”")
                return None
            if action == "hurt":
                edge = actor.relationships.get(mate.ID)
                if edge:
                    edge.trust = max(-100, edge.trust - 5)
            if war:
                why = "Our Clanmates are tearing each other’s ears off. I was afraid yours would come for them."
            elif stance == "guarded":
                why = "I didn’t know if I could trust you to keep quiet."
            elif upbringing(mate) == "kittypet":
                why = "When I lived with my housefolk, kits went to different homes. I keep thinking about that."
            elif temperament(mate) == "quiet":
                why = "I got as far as the border twice. Both times I turned back."
            elif stance in ("close", "devoted"):
                why = "I wanted to see your face when I told you. Then I got scared of what I’d see."
            else:
                why = "I thought you’d ask me to leave my Clan."
            words = litter_words(story, actor)
            intro = answer["text"] + " {partner} looks down. “" + words + " " + why + "”"
        else:
            stance = disposition(mate, actor)
            if stance == "hostile":
                response = "And now you want me to stand beside you in front of both Clans?"
            elif stance == "guarded":
                response = "Who else have you told?"
            elif stance in ("close", "devoted"):
                response = "Ours? Oh, come here!"
            else:
                response = "Kits? Give me a heartbeat."
            intro = answer["text"] + f"\n“{response}”"
        story["shared"] = True
        confirm_litter(story, actor, mate)
        if public:
            return nursery_plans(actor, mate, game, intro)
        return discuss(actor, mate, game, story, intro)
    preferred, _, trust, war = outlook(actor, mate, game)
    stance = disposition(mate, actor)
    strained = stance in ("hostile", "guarded")
    proposal = "“" + answer["label"] + "”"
    if preferred != action and (strained or trust < 40 or war or temperament(mate) == "blunt"):
        return scene("family_counter", proposal + "\n{partner} draws back. “That isn’t what I want. Can you promise me we’ll "
                     + ("keep this quiet?”" if preferred == "quiet" else "tell them together?”"),
                     reply(preferred, "All right. I promise.", ""),
                     reply("wait", "I can’t promise that.", "“I can’t promise you that.” Neither of you speaks for a while."))
    story.update(promise=action, promised_at=tick(game), answer="", decision="")
    story.pop("prompt", None)
    if strained:
        response = ("{partner} nods once. “I’ll hold you to that.”" if action == "tell" else
                    "{partner} studies you for a long moment. “You’d better mean that.”")
    elif preferred != action:
        response = ("{partner} digs a claw into the earth. “Only if you’re beside me when I tell my Clan.”"
                    if action == "tell" else
                    "“I’d sooner they heard it from us.” {partner} hesitates. “But I can wait until you’re ready.”")
    elif stance in ("devoted", "close"):
        response = ("{partner} presses close. “Together. I promise.”" if action == "tell" else
                    "“Just us, then.” {partner} rests their chin on your shoulder. “I’m trusting you.”")
    else:
        response = ("“You can do the talking. I’ll be right beside you.”" if action == "tell" else
                    "{partner} lets out a breath. “Good. I haven’t said a word to anyone.”")
    answer.update(text=proposal + "\n" + response, effects={"trust": 1 if strained else 2})
    return None


def finish(actor, mate, game):
    story, public = current(actor, mate, game)
    if not story or public or not story.get("shared") or story.get("answer") or story.get("prompt"):
        return
    story["prompt"] = f"You and {mate.name} have spoken about the kits. " + {
        "tell": "You promised to tell both Clans.",
        "quiet": "You promised to keep their parentage secret.",
    }.get(story.get("promise"), "You haven’t agreed on what to tell the Clans.")
    story["prompt"] += " What will you do?"
    notify(game, actor, ("To decide what to tell your Clan, open Relations on your own profile "
                         "and choose Family secrets under Bonds & family."), story, "decide")


def consequence(story, actor, mate, choice, game):
    if story.get("decision"):
        return ""
    story["decision"] = choice
    plan = story.get("promise")
    if not plan:
        return ""
    broken = (choice == "tell") != (plan == "tell")
    edge = mate.relationships.get(actor.ID)
    if edge is None:
        return ""
    if not broken:
        edge.trust = min(100, edge.trust + 3)
        return f" You’ve kept your promise to {mate.name}."
    story["broken"] = tick(game)
    blunt = temperament(mate) == "blunt"
    close = disposition(mate, actor) in ("close", "devoted")
    edge.trust = max(-100, edge.trust - (18 if blunt or close else 12))
    edge.comfort = max(-100, edge.comfort - 6)
    line = (f" You remember how {mate.name} pressed close when you gave your word."
            if close else f" How are you going to explain this to {mate.name}?")
    edge.log.append(f"{actor.name} broke a promise about the kits.")
    return line


def notify(game, actor, text, story, action):
    from .joining_native import _event
    _event(game, [actor], "private_family_question", escape(text), dict(private=True),
           key=f"family|{actor.ID}|{story['partner']}|{story['onset']}|{action}|{tick(game)}")


def overhear(actor, visitor, game, owner):
    """A Clanmate can mention a litter without knowing the other parent's identity."""
    from .parentage_records import present

    if visitor.dead or visitor.faded or visitor is actor:
        return ""
    for mate_id in dict.fromkeys([
        *getattr(game.clan, "pregnancy_data", {}),
        *book(actor).get("litters", {}),
    ]):
        mother = owner.all_cats.get(mate_id)
        if not mother or mother is visitor or not couple(actor, mother, game):
            continue
        story, public = current(actor, mother, game)
        if (not story or (public and "born" in story) or story.get("shared") or story.get("heard") or story.get("prompt")
                or story["mother"] != mother.ID or not present(mother, owner, game)
                or current_group(mother, game.clan) != current_group(visitor, game.clan)
                or tick(game) - story["onset"] < 4 or not getattr(mother, "in_camp", False)):
            continue
        # Only a nursery witness or a confidant the mother trusts can be the source.
        if "born" in story:
            if not any(present(owner.all_cats.get(k), owner, game)
                       and getattr(owner.all_cats[k], "in_camp", False)
                       and current_group(owner.all_cats[k], game.clan) == current_group(visitor, game.clan)
                       for k in story["kits"]):
                continue
            kind = "birth"
            news = f"{mother.name} had her kits."
        elif getattr(mother.relationships.get(visitor.ID), "trust", 0) >= 45:
            from wilder_worlds_core.pregnancy_announcements import RECEPTION

            receipt = game.clan.pregnancy_data[mother.ID].get(RECEPTION)
            if receipt is not None:
                if (receipt.get("subject") != mother.ID or receipt.get("tick") != story["onset"]
                        or not any(r.get("observer") == visitor.ID for r in receipt.get("reactions", []))):
                    continue
                kind = "announcement"
                news = f"{mother.name} is expecting kits. I was there when she told the Clan."
            else:
                kind = "rumor"
                news = f"Do you think {mother.name} might be expecting kits?"
        else:
            continue
        story.update(heard=visitor.ID, heard_kind=kind, suspicious=True)
        line = f"You catch a few words as {visitor.name} passes. “{news}” You count back the nights. Could they be yours? Why hasn’t she said anything?"
        notify(game, actor, line, story, "heard")
        return line

def external(actor, mate, game, owner, venue):
    """Offer a quiet aside after a real encounter. No private text in a public log."""
    if not actor or not mate or actor is not game.clan.your_cat:
        return False
    if not getattr(game.clan, "pregnancy_data", {}) and not book(actor):
        return False
    if not couple(actor, mate, game):
        if venue == "Gathering":
            overhear(actor, mate, game, owner)
        return False
    now = tick(game)
    old = book(actor).get("aside")
    if old and old["week"] == now:
        return False
    page = opening(actor, mate, game, private=False)
    if not page:
        return False
    book(actor, write=True)["aside"] = dict(week=now, partner=mate.ID, page=page, venue=venue,
                                           context=aside_context(actor, mate, game))
    if venue == "Gathering":
        note = f"You found a moment alone with {mate.name} at the Gathering."
    else:
        note = (f"You have a moment alone with {mate.name}. Before the week ends, open Relations "
                "on your own profile and choose Family secrets under Bonds & family.")
    notify(game, actor, note, dict(partner=mate.ID, onset=now), venue)
    return True


def aside_context(actor, mate, game):
    story, public = current(actor, mate, game)
    if not story:
        return None
    return [public, *(story.get(k) for k in ("mother", "onset", "born", "shared", "discussed",
                                           "decision", "promise", "confronted", "reunion", "heard"))]


def aside(actor, owner, game):
    saved = book(actor).get("aside")
    if not saved or saved["week"] != tick(game):
        return None
    mate = owner.all_cats.get(saved["partner"])
    if not couple(actor, mate, game):
        return None
    if "context" in saved and saved["context"] != aside_context(actor, mate, game):
        return None
    return saved


def gathering_aside(actor, partner, owner, game):
    saved = aside(actor, owner, game)
    if saved and saved["venue"] == "Gathering" and owner.all_cats.get(saved["partner"]) is partner:
        return saved
    return None


def respond(actor, owner, game, expected, choice):
    saved = aside(actor, owner, game)
    if not saved or saved != expected:
        raise ValueError("That moment has passed.")
    mate = owner.all_cats[saved["partner"]]
    page = saved["page"]
    answer = next((a for a in page["replies"] if a["id"] == choice), None)
    if answer is None:
        raise ValueError("Pick one of the replies shown.")
    follow = advance(actor, mate, game, page["id"], answer, private=False)
    if follow:
        saved["page"] = follow
        saved["context"] = aside_context(actor, mate, game)
        return ""
    from .joining_native import _credit_exchange
    text = answer["text"].format(partner=str(mate.name))
    _credit_exchange(actor, mate, "You spoke in private.", answer["effects"], answer["effects"])
    del book(actor, write=True)["aside"]
    if page["id"] != "family_invitation":
        finish(actor, mate, game)
    return text


def install_patrol(cls, game):
    from functools import wraps
    from wilder_worlds_core.border_patrol_cast import SECRET_MATES

    if getattr(cls, "_ww_family_contact", False):
        return
    original = cls.proceed_patrol

    @wraps(original)
    def proceed(patrol, *args, **kwargs):
        from scripts.cat.cats import Cat
        event = patrol.patrol_event
        result = original(patrol, *args, **kwargs)
        if (getattr(event, "patrol_id", None) == SECRET_MATES
                and kwargs.get("path", args[0] if args else "proceed") == "proceed"
                and patrol.patrol_leader is game.clan.your_cat and len(event.chosen_lifegen_cats) == 1):
            external(game.clan.your_cat, event.chosen_lifegen_cats[0], game, Cat, "border")
        return result

    cls.proceed_patrol = proceed
    cls._ww_family_contact = True

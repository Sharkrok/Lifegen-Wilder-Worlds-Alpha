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
    if not couple(actor, mate, game):
        return None
    queue = book(actor).get("requests", {})
    story, _ = pending(actor, mate, game)
    if mate.ID in queue:
        return "You’re already planning to ask when you meet."
    if story:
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
    close = disposition(mate, actor) in ("close", "devoted")
    voice = temperament(mate)
    trait = str(getattr(getattr(mate, "personality", None), "trait", ""))
    war = clan_wars.at_war_with(game.clan, str(actor.status.group_ID), str(mate.status.group_ID))
    duty = str(mate.status.rank) in ("medicine cat", "leader", "deputy")
    if war:
        reason = ("Our Clanmates are fighting. What if they ask our kit to choose a side?" if one else
                  "Our Clanmates are fighting. What if they start asking the kits whose side they’re on?")
    elif trust < 0 or disposition(mate, actor) == "hostile":
        reason = "How do I know you won’t say something different the moment you get home?"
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
        reason = ("I won’t let two leaders decide where our kit belongs without us." if one else
                  "I won’t let them split the litter.")
    elif voice == "wry" and close:
        reason = "One little scrap with your ears and my tail and half the Clan will work it out anyway."
    else:
        reason = "I want them to know us both. I don’t want them crossing a border just to see us."
    private = war or trust < 10 or voice == "quiet" or (not close and not duty)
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
        saved.pop("prompt", None)
        saved.pop("asker", None)
    book(actor, write=True).setdefault("litters", {})[story["partner"]] = saved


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
    names = joined_names([str(k.name).replace("{", "{{").replace("}", "}}") for k in living])
    if len(living) == 1:
        return f"We have a kit. I named them {names}." if not confirmed else f"Our kit’s name is {names}."
    return f"I had our kits. Their names are {names}." if not confirmed else f"Our kits’ names are {names}."


def placement_talk(story, actor, mate):
    from wilder_worlds_core.litter_news import joined_names

    cats = getattr(actor, "all_cats", {})
    young = [cats.get(key) for key in story["kits"]]
    if not all(k and not k.dead and not k.faded and k.moons < 6
               and str(k.status.group_ID) == story["placed"] for k in young):
        return None
    names = joined_names([str(k.name).replace("{", "{{").replace("}", "}}") for k in young])
    close = disposition(mate, actor) in ("close", "devoted")
    if str(actor.status.group_ID) == story["placed"]:
        question = ("I keep waking up and reaching for a nest that isn’t there." if close
                    else "You got what your Clan wanted. I hope you know what that cost me.")
        return scene("family_reunion", "{partner} stops a tail-length away. “" + question
                     + f" How did {names} sleep?”",
                     reply("news", "Tell them about the first night", "“There was a bit of fuss over the bedding. Fresh moss did the trick.” {partner} lets out a shaky breath.", comfort=3),
                     reply("miss", "I wish you were there too.", "“So do I.” For a moment you can feel {partner}’s whiskers against yours.", trust=2),
                     reply("defend", "I didn’t get to choose either.", "“I know. I just wanted to hear how last night went.”", comfort=-1))
    return scene("family_reunion", "“I thought I’d find you here.” {partner} hesitates. “Do you want to hear how "
                 + names + " slept?”",
                 reply("news", "Please. Even the little things.", "“The softest moss in camp, and guess where the best spot was? Right under my chin.” You can almost picture it.", comfort=3),
                 reply("hurt", "I wanted to be there.", "“I know.” {partner} sits down beside you. This time neither of you makes a move to leave.", trust=1),
                 reply("wait", "I can’t. Not yet.", "“All right. I’ll save it for another time.”"))


def reunion(story, actor, mate):
    if story.get("placed"):
        page = placement_talk(story, actor, mate)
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


def opening(actor, mate, game, *, private=True):
    if not couple(actor, mate, game):
        return None
    story, public = current(actor, mate, game)
    queued = book(actor).get("requests", {}).get(mate.ID)
    if story and "born" in story and not story.get("reunion") and (
            "broken" not in story or story.get("confronted")) and (
            public or story.get("shared") and story.get("decision")):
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
        return reunion(story, actor, mate)
    if public and not story.get("discussed"):
        line = ("“I’m expecting kits. Ours.” You watch {partner}’s face." if actor.ID == story["mother"]
                else "“I’m expecting kits,” {partner} murmurs. “Ours.”")
        if story.get("shared"):
            line = "{partner} comes straight to the point this time."
        story["shared"] = True
        return scene("family_known", line + "\n\n“Both Clans know about us. What if our leaders each want the whole litter?”",
                     reply("together", "We’ll face them together.", "“I’ll stand beside you.” {partner} leans into you.", trust=2),
                     reply("listen", "What do you want?", "“I want them to grow up together. And to know both of us.”", comfort=2),
                     reply("wait", "I need a little time.", "You sit quietly together."))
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
        return scene("family_tell", "{partner} brushes your cheek. “You’ve got that look again. What is it?”",
                     reply("tell_mate", line, f"“{line}”"),
                     reply("wait", "I can’t tell you yet.", "“Can we just sit here for a bit?” You press closer."))
    plan, reason, trust, war = outlook(actor, mate, game)
    now = tick(game)
    if story.get("last_seen") != now:
        story.update(last_seen=now, visits=story.get("visits", 0) + 1)
    noticed = story.get("visits", 1) >= 2 or now - story["onset"] >= 4
    willing = (trust >= 35 and not war and plan == "tell") or (
        trust >= 15 and story["visits"] >= (3 if war or plan == "quiet" else 2))
    if story.get("heard"):
        return scene("family_signs", "You can’t get the words out of your head. Why did you have to hear it from another cat?",
                     reply("ask_truth", "Are they mine?", "“Are they mine?”"),
                     reply("hurt", "Why didn’t you tell me?", "“Why did I have to hear it from someone else?”"),
                     reply("wait", "Leave it for now", "You’re not ready to ask."))
    if willing:
        story["shared"] = True
        words = litter_words(story, actor)
        return discuss(actor, mate, game, story, "“I’ve been trying to find the words.” {partner} takes a breath. “" + words + "”")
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
    if scene_id == "family_reunion":
        if not story or not story.get("reunion"):
            raise ValueError("That moment has passed. Talk again when you meet.")
        story.update(reunion=False, shared=True, discussed=True)
        if not public and not story.get("decision") and action != "wait":
            return discuss(actor, mate, game, story, answer["text"])
        return None
    if story and scene_id == "family_known":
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
    if story is None or public:
        raise ValueError("Your family’s circumstances have changed. Meet again to talk it over.")
    if scene_id in ("family_signs", "family_tell"):
        _, reason, trust, war = outlook(actor, mate, game)
        if scene_id == "family_signs":
            if trust < 0 and not story.get("heard") and action != "gentle" and not story.get("born"):
                answer.update(text="“Not tonight. Please.” She looks away before you can ask again.")
                return None
            if action == "hurt":
                edge = actor.relationships[mate.ID]
                edge.trust = max(-100, edge.trust - 5)
            why = ("I was scared they’d take them from me." if war else
                   "Every time I tried, I could hear you asking which Clan I’d choose.")
            intro = answer["text"] + " {partner} looks down. “Yes. They’re yours. " + why + "”"
        else:
            response = ("Ours? Oh, come here!" if disposition(mate, actor) in ("close", "devoted")
                        else "Kits? Give me a heartbeat.")
            intro = answer["text"] + f"\n“{response}”"
        story["shared"] = True
        return discuss(actor, mate, game, story, intro)
    preferred, _, trust, war = outlook(actor, mate, game)
    if preferred != action and (trust < 40 or war or temperament(mate) == "blunt"):
        return scene("family_counter", "“I heard you.” {partner} draws back. “But that isn’t what I want. Can you promise me we’ll "
                     + ("keep this quiet?”" if preferred == "quiet" else "tell them together?”"),
                     reply(preferred, "All right. I promise.", ""),
                     reply("wait", "I can’t promise that.", "“I can’t promise you that.” Neither of you speaks for a while."))
    story.update(promise=action, promised_at=tick(game), answer="", decision="")
    story.pop("prompt", None)
    answer.update(text=("“We’ll tell them together. I promise.” {partner} lets out a breath and presses against you." if action == "tell"
                        else "“Just between us.” {partner} presses close. “I’m trusting you.”"), effects={"trust": 2})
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
    notify(game, actor, "You can decide what to tell your Clan in Family secrets.", story, "decide")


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
        if (not story or public or story.get("shared") or story.get("heard") or story.get("prompt")
                or story["mother"] != mother.ID or not present(mother, owner, game)
                or current_group(mother, game.clan) != current_group(visitor, game.clan)
                or tick(game) - story["onset"] < 4 or not getattr(mother, "in_camp", False)):
            continue
        if "born" in story:
            if not any(present(owner.all_cats.get(k), owner, game)
                       and getattr(owner.all_cats[k], "in_camp", False)
                       and current_group(owner.all_cats[k], game.clan) == current_group(visitor, game.clan)
                       for k in story["kits"]):
                continue
            news = f"{mother.name} had her kits."
        elif getattr(mother.relationships.get(visitor.ID), "trust", 0) >= 45:
            from wilder_worlds_core.pregnancy_announcements import RECEPTION

            receipt = game.clan.pregnancy_data[mother.ID].get(RECEPTION)
            if receipt is not None:
                if (receipt.get("subject") != mother.ID or receipt.get("tick") != story["onset"]
                        or not any(r.get("observer") == visitor.ID for r in receipt.get("reactions", []))):
                    continue
                news = f"{mother.name} is expecting kits. I was there when she told the Clan."
            else:
                news = f"Do you think {mother.name} might be expecting kits?"
        else:
            continue
        story.update(heard=visitor.ID, suspicious=True)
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
    book(actor, write=True)["aside"] = dict(week=now, partner=mate.ID, page=page, venue=venue)
    notify(game, actor, f"You have a moment alone with {mate.name}. Open Family secrets on your profile before the week ends.",
           dict(partner=mate.ID, onset=now), venue)
    return True


def aside(actor, owner, game):
    saved = book(actor).get("aside")
    if saved and saved["week"] == tick(game) and couple(actor, owner.all_cats.get(saved["partner"]), game):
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
        return ""
    from .joining_native import _credit_exchange
    text = answer["text"].format(partner=str(mate.name))
    _credit_exchange(actor, mate, "You spoke in private.", answer["effects"], answer["effects"])
    del book(actor, write=True)["aside"]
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

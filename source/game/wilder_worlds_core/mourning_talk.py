"""Conversations about loss, after the normal cast and knowledge checks."""

from functools import wraps

from dialogue.mourning import MOURNING, COMFORT, VISITS, KITS, KIT_REPLIES, SPECIAL
from dialogue.mourning import KEEPSAKES, REMEMBERING
from dialogue.voices import confiding, disposition, temperament, upbringing
from . import death_episodes, death_knowledge
from .social_news import tick
from .talk_replies import exchange

MEMORY = "ww_grief_conversation"
OPENINGS = {**MOURNING, **COMFORT, **VISITS, **KITS, **SPECIAL}
NESTS = ("brooding_nestAJ", "brooding_nest_loveAJ")
QUALIFIED = {
    "general_no_kit__campgrieving_avix3": "campgrieving_avix3",
    "general_no_kit__campsgrieving_avix6": "campsgrieving_avix6",
    "general_no_newborn__campgrieving_avix4": "campgrieving_avix4",
}


def losses(block, cast):
    """Keep the bereaved cat and the dead cat in the right order on both kinds of edge."""
    result = {}
    for rule in block.get("relationships", ()):
        for first, second, tag in (("cats_from", "cats_to", "dead/grieving"),
                                   ("cats_to", "cats_from", "grieving/dead")):
            if tag not in rule.get("relationship", ()):
                continue
            source, target = rule.get(first), rule.get(second)
            if not source or not target or len(source) != 1 or len(target) != 1:
                return {}
            mourner, lost = cast.get(target[0]), cast.get(source[0])
            if not mourner or not lost or not death_episodes.matches(mourner, lost):
                return {}
            result[target[0]] = source[0]
    return result


def visit(line, key, speaker, player, cold):
    if key == "gen_grievingthem_H1":
        return dict(intro=["[t_c lifts a paw and slowly signs your name.]",
                           "[You sign it back. For an instant, t_c’s whiskers tremble.]"])
    if (line.startswith("[") or key in ("mcgrievingonly_generaldf_H2", "revived_murderedyou_J2")
            or str(player.status.rank) == "newborn"):
        return dict(intro=[line])
    if cold:
        return dict(intro=["I heard you. That doesn’t mean I’m ready to talk."])
    if player.moons < 6 or speaker.moons < 6:
        return exchange([line],
                        ("Stay a little longer?", "Just a little. We can count to ten very slowly.", "comfort", 1),
                        ("I’m scared.", "I know. I’ll keep talking so you know I’m here.", "trust", 1))
    if speaker.dead and not player.dead:
        return exchange([line],
                        ("Can you stay?", "I don’t know how long I’ve got. I’m here now.", "comfort", 1),
                        ("I can’t do this yet.", "All right. I’ll let you go.", "", 0))
    if player.dead and not speaker.dead:
        return exchange([line],
                        ("I can hear you.", "Good. I’ve been trying to get the words right.", "trust", 1),
                        ("Wait with them", "[For a while all you hear is t_c breathing.]", "comfort", 1))
    return dict(intro=[line])


def nursery(key, line, speaker, player, grieving, cold):
    if speaker.moons < 6:
        if cold:
            return dict(intro=["I want somebody else. Please."])
        if not grieving:
            if key in ("sweet_kitten_yougrieving_rad1", "mcgrievingonly_kitten_H1"):
                return exchange([line],
                                ("Will you sit here with me?", "Yes. [t_c wriggles in beside you.] Is this close enough?", "comfort", 1),
                                ("Thank you. I need to be alone.", "All right. I’ll leave it here for you.", "", 0))
            return exchange([line],
                            ("Come sit with me.", "Can I put my paws on yours? They’re cold.", "comfort", 1),
                            ("I need a little quiet.", "I’ll go play over there, then.", "", 0))
        if key in KIT_REPLIES:
            first, answer, second, other = KIT_REPLIES[key]
            return exchange([line], (first, answer, "trust", 1), (second, other, "comfort", 1))
        if key == "theygrief_14_2":
            return exchange([line],
                            ("Of course you can play.", "Good. I was starting to feel a little bit bouncy.", "like", 1),
                            ("Want to play with me?", "I’ll get the moss-ball!", "comfort", 2))
        if player.moons < 6:
            return exchange([line],
                            ("I’ll stay with you.", "[t_c shuffles closer.] Can we share your nest tonight?", "trust", 1),
                            ("Shall we ask a grown-up?", "Can you do the asking? I get a lump in my throat.", "comfort", 1))
        if key in ("kit_grief", "kit_grief2", "assertivekitten_deadclose", "assertivekitten_deadclose_3",
                   "theygrief_1_2", "neurotic_theygrieving_SQ8"):
            if key == "neurotic_theygrieving_SQ8":
                return exchange([line],
                                ("You didn’t cause this.", "Even when I was cross yesterday?", "trust", 1),
                                ("What made you think it was your fault?", ("I thought if I did everything right, r_c:0 could stay.",
                                 "[You tell t_c that no kit could have changed what happened.]"), "comfort", 2))
            data = exchange([line],
                            ("Explain what dying means", ("|y_c|When a cat dies, their body stops working. They can’t walk back to us, even if we call.",
                                                           "Oh. Can I still say good night?"), "trust", 2),
                            ("I wish they could come back.", "Me too. I’d share my whole nest.", "comfort", 1))
            data["reply1_choices"] = {
                "choice1": dict(text="Let’s say it together.", next_scene="together"),
                "choice2": dict(text="I’ll give you a moment.", next_scene="alone"),
            }
            data["together"] = ["[You lower your head beside t_c’s.]", "Good night. I’ll tell you about my day tomorrow."]
            data["alone"] = ["[You move a few pawsteps away. Behind you, t_c whispers good night.]"]
            # Native Talk applies effects only when the last line has no more choices.
            effect = data.pop("reply1_scene_effects")
            data["together_scene_effects"] = data["alone_scene_effects"] = effect
            return data
        if key == "theygrief_1_1_2":
            return exchange([line],
                            ("I’ll sit on this side.", "You can come a bit closer. Just leave that hollow there.", "trust", 2),
                            ("Who are you saving it for?", "[t_c smooths the dip in the moss.] You know who.", "comfort", 1))
        if key in ("kit_grief3", "sweetgrieving_6_2", "theygrief_8_2"):
            return exchange([line],
                            ("We can keep a little.", "Here. This bit. Can you tuck it into my nest?", "trust", 2),
                            ("I won’t touch it.", "Promise?", "comfort", 1))
        return exchange([line],
                        ("Do you want a cuddle?", "[t_c slips under your chin and tucks in all four paws.]", "comfort", 2),
                        ("What do you miss most?", "I liked it when we were together. Even when we didn’t do anything.", "trust", 1))
    if grieving:
        return exchange([line],
                        ("Can I help?", "Come and sit by me. That would help a lot.", "comfort", 1),
                        ("Are you going to cry?", "I might. It’s all right to cry when you miss someone.", "trust", 1))
    return exchange([line],
                    ("Can I still talk to them?", "Of course. You can tell them about your day. I do that sometimes.", "comfort", 1),
                    ("Will I forget them?", "Some bits get fuzzy. We can tell each other stories to help remember.", "trust", 1),
                    ("Stay with me?", "Here. Tuck your nose under my chin.", "comfort", 2))


def distant(grieving, hostile, voice):
    if hostile:
        if grieving:
            line = {"quiet": "Please. Anyone but you today.",
                    "blunt": "Get away from me before I say something I’ll regret.",
                    "wry": "You’ve come to cheer me up? Try leaving.",
                    "plain": "I don’t want to hear that name from you."}[voice]
        else:
            line = {"quiet": "I’ll get out of your way.",
                    "blunt": "I’m still angry with you. I can leave you alone for one day.",
                    "wry": "I doubt I’m the face you wanted to see. I’ll go.",
                    "plain": "I’m sorry you’re hurting. That’s all I came to say."}[voice]
        return dict(intro=[line])
    if grieving:
        line = ("I don’t want everyone talking about me tomorrow." if voice == "quiet" else
                "One more question and I’m going to start hissing." if voice == "blunt" else
                "I can manage. I’d rather do this on my own.")
        return exchange([line],
                        ("Give them space", "[You step back. t_c’s shoulders ease a little.]", "trust", 1),
                        ("What won’t you tell me?", "I said I wanted to be alone.", "trust", -1))
    return dict(intro=["I can ask someone to sit with you. I know you and I haven’t been getting on."])


def nest(block, line, cold):
    # Preserve the original branches and the other warrior already cast for this scene.
    result = dict(block, intro=[line, "Please leave me be." if cold else "I can’t sleep in there. It’s too warm."],
                  other=["[You catch r_c:1’s eye and make room.]", "One at a time. Please."],
                  leave=["[You step away. Grass rustles behind you as t_c settles back down.]"])
    if "help" in block:
        result["help"] = (["I asked you to leave."] if cold else
                          ["[You lie down close enough for your pelts to touch.]", "Could you stay till I fall asleep?"])
    return result


def comfort(key, line, voice, close):
    if key == "brooding_yougrief1":
        return exchange([line],
                        ("I’ll ask for myself.", "Do you want me to walk over with you?", "trust", 1),
                        ("I’d rather keep busy.", "I understand. Sometimes that’s easier.", "comfort", 1))
    if key == "warrior_4324":
        return exchange([line],
                        ("Show me again?", "Here. Just watch my paws this time.", "trust", 1),
                        ("Can we take a break?", "Of course. There’s a good spot in the shade.", "comfort", 1))
    if key == "neurotic_skillsong_SQ7":
        return exchange([line],
                        ("Sing it for me.", "[The first note wavers. On the second, t_c finds the tune.]", "comfort", 2),
                        ("Can we sit quietly?", "We can. I’ll save it for another time.", "trust", 1))
    if key == "sillygrief_yougrief1":
        return exchange([line],
                        ("Make me laugh.", "I tried to sneak up on my tail this morning. You’ll never guess who won.", "like", 1),
                        ("Quiet sounds good.", "[t_c mimes closing a mouth with both paws.]", "comfort", 1))
    if not close:
        if key in ("stable_mate_9", "stable_11", "sweetgrief_yougrief2", "assertive_yougrief2",
                   "retag_assertive_grieving_H1", "sweetgrief_yougrief6", "no_kit_brooding_SQ1"):
            line = "Is this a bad time? I can come back." if voice == "quiet" else "Want some company?"
        return exchange([line],
                        ("A little company is fine.", "I’ve got time. We can sit here.", "comfort", 1),
                        ("I’d rather be alone.", "All right. I’ll leave you to it.", "", 0))
    reply = {"quiet": "Of course. And if you run out of words I’ll sit with you anyway.",
             "wry": "I can keep my mouth shut. I know, I know. Just watch.",
             "blunt": "Go on. Nobody’s going to interrupt you while I’m here.",
             "plain": "Take your time. I’d like to hear whatever you want to tell me."}[voice]
    data = exchange([line],
                    ("Can I talk for a bit?", reply, "trust", 2),
                    ("Stay close, please.", {
                        "quiet": "[t_c edges closer. For a while, the only sound is the two of you breathing.]",
                        "wry": "My paws are freezing. [Two cold paws slip under yours.] I did warn you.",
                        "blunt": "You’ll have to shove me away when you’ve had enough. [t_c sits down beside you.]",
                        "plain": "[A warm flank settles against yours.]",
                    }[voice], "comfort", 2),
                    ("I need a little space.", "I’ll go. You can come and find me later, even if I’m asleep.", "", 0))
    data["_answers"] = {"reply1": "talked", "reply2": "close", "reply3": "space"}
    return data


def speak(key, line, voice, origin, private, close):
    if key in ("theygrief_1_1", "theygrief_4", "theygrief_13", "theygrief_14_1", "neurotic_theygrieving_SQ1",
               "stable_15", "theygrief_11", "neurotic_theygrieving_SQ3"):
        if origin == "kittypet":
            line = ("At home my housefolk would leave a little light on. I wish I could ask them to do that tonight."
                    if private else "I’d give a lot for a blanket and a warm windowsill today.")
        elif origin in ("loner", "rogue"):
            line = ("Out there I learned to sleep with one ear open. Now I lie awake listening for one cat I know I won’t hear."
                    if private else "I’ve slept in ditches softer than this nest.")
    if key in ("neurotic_theygrieving_SQ2", "neurotic_theygrieving_SQ11", "Grief_gen_H2",
               "Grief_medicine_H1", "cool_grieving4", "dc_ashamed", "stable_mate_10",
               "neurotic_skillomen_SQ2", "Grief_medicine_H2", "neurotic_theygrieving_SQ6"):
        if not private:
            return dict(intro=[{"quiet": "I was thinking about something. It can wait.",
                                "blunt": "I’m busy. Find someone else.",
                                "wry": "I’m fresh out of stories today.",
                                "plain": "I’d rather keep that to myself today."}[voice]])
        if key == "neurotic_theygrieving_SQ11":
            return exchange([line],
                            ("It’s all right to cry.", "I could say that to r_c:0 too, couldn’t I?", "trust", 2),
                            ("I could sit with you.", "Would you? It might be easier to find the words.", "comfort", 2))
        if key == "cool_grieving4":
            return exchange([line],
                            ("You’re allowed to laugh.", "I know. It’s just the first time I’ve done it without r_c:0.", "comfort", 2),
                            ("What made you happy?", "A beetle. It fell off the end of a leaf, flew in a circle and landed right back where it started.", "trust", 1))
    if key in REMEMBERING and line == OPENINGS[key]:
        light = key in ("cool_grief", "cool_grief3_AJ", "cool_grieving3", "grief_assertive01", "silly_dc_flower")
        if close or not light:
            first, answer, second, other = REMEMBERING[key]
            return exchange([line], (first, answer, "like" if light else "trust", 1),
                            (second, other, "comfort", 2 if light else 1))
    if key == "neurotic_theygrieving_SQ4":
        return exchange([line],
                        ("If I do, I’ll tell you.", "Thank you. I know it might be a long wait.", "trust", 1),
                        ("I can’t promise a sign.", "I know. I just had to ask.", "", 0))
    if key in KEEPSAKES:
        first, answer, second, other = KEEPSAKES[key]
        return exchange([line], (first, answer if close else "Thanks. I think I can manage.", "like", 1),
                        (second, other, "comfort", 1))
    if not close and not private:
        return dict(intro=[line])
    if voice == "blunt":
        response = "Good. You can keep the next cat who asks how I’m feeling out of here."
    elif voice == "quiet":
        response = "A little closer? I don’t want to have to speak up."
    elif voice == "wry":
        response = "Stay, then. You can take the first watch in case my sense of humor comes back."
    else:
        response = "I hoped you would. I didn’t know how to ask."
    question, memory = {
        "Grief_gen_H1": ("What were you doing just before that?", "Watching two kits try to carry the same stick. Oh. That was it."),
        "Grief_gen_H3": ("What do you miss hearing?", "The yawning. Right in the middle of someone else’s story, every time."),
        "Grief_strange_H1": ("Want me to leave the moss here?", "Just a little longer. I know the scent’s fading."),
        "brooding_theygrief_AJ": ("Shall I tell the others to leave it?", "Yes. I’m tired of having to ask."),
        "grief_brooding": ("What did you do?", "Yowled at it. [t_c glances at you.] I thought you might’ve heard."),
        "theygrief_2": ("Shall we sit there?", "Yes. Maybe we can wear it bare again."),
        "theygrief_9": ("Who’s winning?", "Oh, r_c:0. I know exactly what the answer to every one of my complaints would be."),
        "upstanding_they_grief2": ("Can you eat it?", "I’ll try. It’s hard to swallow with this lump in my throat."),
        "neurotic_skillstory_SQ2": ("How does it start?", "With a frog who wanted to fly. I do remember it didn’t end well for the frog."),
        "neurotic_skillomen_SQ2": ("Did you keep it?", "[t_c lifts a paw. The feather lies curled beneath it.]"),
        "neurotic_theygrieving_SQ5": ("Hold it out for me?", "[You feel a faint tremor where your paws touch.] There. Did you feel that too?"),
        "stable_mate_10": ("What did r_c:0 call you?", "[t_c whispers a name you’ve never heard before.] Oh. For a moment I could hear it."),
    }.get(key, ("Want to tell me more?", {
        "quiet": "Sometimes I think of something I want to say. By the time I find someone to tell, I can’t get it out.",
        "blunt": "I hate waking up. There’s a heartbeat when everything’s fine. Then I remember.",
        "wry": "Yesterday I went looking for a place to cry. Found two other cats there with the same idea.",
        "plain": "I keep thinking I ought to be used to it by now. Then a little thing catches me.",
    }[voice]))
    if not private:
        question, memory = "Do you want to talk?", "Maybe another time. I’m glad you asked."
    rebuff = {"quiet": "[t_c folds both ears flat. You hear a small, tight voice.] Please go.",
              "blunt": "You don’t get to tell me when to stop missing someone.",
              "wry": "Right. I’ll be sure to let my heart know. [t_c walks away.]",
              "plain": "You can go now, y_c."}[voice]
    data = exchange([line],
                    ("I can stay a while.", response, "comfort", 2),
                    (question, memory, "trust", 1),
                    ("You should be over it.", rebuff, "trust", -2))
    data["_answers"] = {"reply1": "stayed", "reply2": "listened", "reply3": "hurried"}
    return data


def remember_when_answered(data, who, role, cat, player, lost, game, actions):
    # A preview, an interrupted line or a return to the profile isn't an answer.
    data[MEMORY] = dict(world=str(game.clan.name), speaker=cat.ID, player=player.ID,
                        loss=death_episodes.token(lost), role=role, who=who, actions=actions)
    return data


def install(owner, game):
    if not hasattr(owner, "handle_scene_effects") or owner.__dict__.get("_ww_mourning_effects"):
        return
    prior = owner.handle_scene_effects

    @wraps(prior)
    def effects(dialogue, current_scene, dialogue_object, cat_dict):
        result = prior(dialogue, current_scene, dialogue_object, cat_dict)
        event = dialogue_object.get(MEMORY)
        if not event or current_scene not in event["actions"]:
            return result
        speaker, player = dialogue.cat, dialogue.you
        lost = cat_dict.get(event["role"])
        if (speaker is not cat_dict.get("t_c") or player is not cat_dict.get("y_c")
                or speaker.ID != event["speaker"] or player.ID != event["player"]
                or game.clan.your_cat is not player or str(game.clan.name) != event["world"]
                or lost is None or not death_episodes.matches(cat_dict[event["who"]], lost)
                or event["loss"] != death_episodes.token(lost)):
            return result
        from .services import history_beginning
        row = {key: value for key, value in event.items() if key not in ("role", "actions")}
        row.update(week=tick(game), answer=event["actions"][current_scene])
        history_beginning(speaker)[MEMORY] = row
        dialogue_object.pop(MEMORY)
        return result

    owner.handle_scene_effects = effects
    owner._ww_mourning_effects = True


def recall(speaker, player, who, lost, game, cold):
    memory = (speaker.history.beginning or {}).get(MEMORY)
    if (not isinstance(memory, dict) or memory.get("speaker") != speaker.ID
            or memory.get("player") != player.ID or memory.get("world") != str(game.clan.name)
            or memory.get("who") != who or memory.get("loss") != death_episodes.token(lost)
            or type(memory.get("week")) is not int or not 1 <= tick(game) - memory["week"] <= 4):
        return None
    answer = memory.get("answer")
    voice = temperament(speaker)
    if answer == "hurried":
        apology = {
            "quiet": "[For a long moment t_c says nothing.] I thought you were tired of listening to me.",
            "blunt": "You were. I’ll take the apology. Don’t say it again.",
            "wry": "I had a perfectly good retort ready. [t_c sighs.] I’m glad I didn’t need it.",
            "plain": "I needed to hear that. I’m still hurt.",
        }[voice]
        return exchange(["Last time you told me I ought to be over it. I can still hear you saying it."],
                        ("I was wrong. I’m sorry.", apology, "trust", 1),
                        ("I meant it.", "Then we’re done talking.", "trust", -2))
    if cold:
        return None
    if answer == "listened":
        memory = {
            "quiet": "Some days I can remember every whisker. Other days I can’t even picture a face.",
            "blunt": "I want to hear the name out loud. Everyone keeps talking around it. Even me.",
            "wry": "I laughed at something today, then I felt awful about it. I miss having someone to laugh with.",
            "plain": "I had a good morning. Then I felt guilty because I’d had a good morning. Does that make any sense?",
        }[voice]
        return exchange(["I’ve been thinking about our talk. Have you got a moment?"],
                        ("I’m listening.", memory, "trust", 1),
                        ("Maybe another time.", "All right. I’m glad I asked, anyway.", "", 0))
    if answer == "close":
        return exchange(["Would you like me to sit with you again?"],
                        ("Please.", "[This time t_c leaves just enough room for your head under a warm chin.]", "comfort", 1),
                        ("I’m all right today.", "I’m glad. I’ll see you later.", "", 0))
    if answer == "talked":
        return exchange(["I’ve been wondering how you’ve been since we talked."],
                        ("A little better.", "Good. I hoped it helped to have someone listen.", "comfort", 1),
                        ("I’m still hurting.", "I’m here. You can tell me as many times as you need to.", "trust", 1))
    if answer == "stayed":
        return exchange(["I’m glad you stayed with me the other day. I didn’t want to be alone."],
                        ("Want company again?", "Yes. There’s room beside me.", "comfort", 1),
                        ("I can’t stay today.", "That’s all right. I’m glad I caught you.", "", 0))
    if answer == "space":
        return exchange(["You wanted some space last time. Would you like me to go?"],
                        ("Stay this time.", "I’m glad you asked.", "comfort", 1),
                        ("I still need some quiet.", "All right. I’ll let you come to me.", "", 0))
    return None


def shared_loss(roles, cast, game):
    # A cat can be grieving a friend across the border before the news arrives.
    # The listener cannot identify them from a narrator's aside or an offered reply.
    for mourner, role in roles.items():
        if not role.startswith("r_c:"):
            continue
        other = cast["y_c" if mourner == "t_c" else "t_c"]
        lost = cast[role]
        if death_episodes.matches(other, lost):
            continue
        if not death_knowledge.known_episode(other, lost, death_episodes.token(lost), game):
            return False
    return True


def shared_habit(mourner, lost):
    """Only recall a tradition the pair actually repeated, never a proposed outing."""
    from .personal_friend_stories import KEY, read

    if not all(isinstance((cat.history.beginning or {}).get(KEY), dict) for cat in (mourner, lost)):
        return None
    for first, second in ((mourner, lost), (lost, mourner)):
        row = read(first, second)
        if (row and row.get("kind") == "friendship" and row.get("partner") == second.ID
                and row.get("tradition") == row.get("promise")
                and row == (second.history.beginning or {}).get(KEY, {}).get(first.ID)):
            return row.get("tradition")
    return None


def vigil_reply(data, speaker, player, lost, role):
    record = (lost.history.beginning or {}).get("ww_death_vigils")
    if not isinstance(record, dict) or not data.get("intro_choices"):
        return
    for vigil in record.get("vigils", []):
        if vigil.get("episode") != death_episodes.token(lost) or vigil.get("state") != "completed":
            continue
        mourners = vigil.get("mourners", [])
        if not vigil.get("body") or speaker.ID not in mourners or player.ID in mourners:
            return
        data["intro_choices"]["vigil"] = dict(text="Who sat vigil for " + role + "?", next_scene="vigil")
        prefix = "I did. " if len(mourners) == 1 else "I was one of them. "
        detail = {
            "quiet": "I kept watching the tips of those ears. Every time the wind stirred the fur, I thought…",
            "blunt": "My legs were stiff by dawn. I still didn’t want to get up.",
            "wry": "I told every awful joke I knew. I’d have given anything for one little groan.",
            "plain": "I talked until my throat hurt. It felt wrong to sit there without saying good night.",
        }[temperament(speaker)]
        data["vigil"] = [prefix + detail]
        return


def scene(key, block, speaker, player, cast, game):
    key = QUALIFIED.get(key, key)
    if key not in OPENINGS or not cast or any(k.endswith("_scene_effects") for k in block):
        return None
    if cast.get("t_c") is not speaker or cast.get("y_c") is not player:
        return None
    roles = losses(block, cast)
    if not roles:
        return None
    line = OPENINGS[key]
    stance = disposition(speaker, player)
    cold = stance in ("guarded", "hostile")
    close = stance in ("close", "devoted")
    if key in NESTS:
        if not shared_loss(roles, cast, game):
            line = "[You find t_c curled on a patch of flattened grass, well away from the dens.]"
        return nest(block, line, cold)
    if key in ("stable_warriortoNEWBORN_FROMParent10", "mcgrievingonly_general_H2"):
        return dict(block, intro=[line])
    if not shared_loss(roles, cast, game):
        if str(player.status.rank) == "newborn" or str(speaker.status.rank) == "newborn":
            return dict(block, intro=["[A small paw stirs in the moss.]"])
        if cold:
            return dict(block, intro=["I’d like a moment alone."])
        if "t_c" in roles:
            line = ("I’m missing someone today. Can I sit by you?" if min(player.moons, speaker.moons) < 6
                    else "I’ve had some bad news. I’m not ready to talk about it yet.")
        else:
            line = "You’ve gone quiet. Do you want me to stay?"
        return dict(block, **exchange([line],
                       ("Sit together", "[A tail curls around your paws.]", "comfort", 1),
                       ("Give it a little time", "All right.", "", 0)))
    if key in VISITS:
        return dict(block, **visit(line, key, speaker, player, cold))
    if str(player.status.rank) == "newborn":
        return dict(block, intro=["[A familiar scent. The rise and fall of a flank against yours.]"])
    grieving = "t_c" in roles
    if min(speaker.moons, player.moons) < 6:
        if key not in KITS and key not in ("sweetgrieving_5", "Grief_kitten_H1", "assertive_yougrief1"):
            if speaker.moons < 6:
                line = "Can I stay here for a little bit?"
            elif grieving:
                line = "I miss someone very much today. You can sit beside me if you like."
            else:
                line = "Some days it hurts a lot to miss someone, doesn’t it?"
        return dict(block, **nursery(key, line, speaker, player, grieving, cold))
    voice = temperament(speaker)
    if len(roles) > 1:
        if cold:
            return dict(block, intro=["I’ve got enough to grieve over myself."])
        return dict(block, **exchange([line],
                    ("We could sit together.", "[The quiet feels different with two sets of ears listening.]", "comfort", 1),
                    ("I’d rather be alone.", "I understand. Some days I feel that way too.", "", 0)))
    who, role = next(iter(roles.items()))
    lost = cast[role]
    old = recall(speaker, player, who, lost, game, cold)
    if old is not None:
        # Replace the old thread only once the MC has answered the follow-up.
        actions = {"reply1": "answered", "reply2": "answered"}
        return dict(block, **remember_when_answered(old, who, role, speaker, player, lost, game, actions))
    if cold:
        data = distant(grieving, stance == "hostile", voice)
    elif grieving:
        data = speak(key, line, voice, upbringing(speaker), player.moons >= 12 and confiding(speaker, player), close)
    else:
        data = comfort(key, line, voice, close)
    if not cold and (not grieving or confiding(speaker, player)):
        vigil_reply(data, speaker, player, lost, role)
        habit = shared_habit(cast[who], lost)
        if habit == "quick_joke":
            data["intro"].insert(0, "I heard something funny today. Got halfway across camp before I remembered I couldn’t tell " + role + "."
                                 if grieving else "[You’ve been saving a ridiculous story for " + role + ". You still know exactly where the first snort of laughter would come.]")
        elif habit == "quick_company":
            data["intro"].insert(0, "I still leave room beside me for " + role + ". We used to sit together and watch the whole camp go by."
                                 if grieving else "[You tuck your tail in to make room beside you, the way you always did for " + role + ".]")
    actions = data.pop("_answers", None)
    if actions:
        remember_when_answered(data, who, role, speaker, player, lost, game, actions)
    return dict(block, **data)

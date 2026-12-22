"""What a shunned cat hears, and what a Clanmate remembers of the answer."""

from functools import wraps

from dialogue.voices import disposition, temperament, upbringing
from .social_news import tick
from .talk_replies import exchange

MEMORY = "ww_shunning_talk"


def previous(observer, player, game, case):
    rows = (observer.history.beginning or {}).get(MEMORY)
    if isinstance(rows, list):
        for row in reversed(rows):
            if (isinstance(row, dict) and row.get("case") == case
                    and row.get("speaker") == observer.ID and row.get("player") == player.ID
                    and row.get("world") == str(game.clan.name)
                    and type(row.get("week")) is int and row["week"] <= tick(game)):
                return row
    return {}


def select_case(eligible, observer, player, game, severity):
    """History can defer an already verified case. It can never supply a case."""
    if any(str(cat.status.rank) == "newborn" for cat in (observer, player)):
        return None
    now = tick(game)
    options = []
    for record, case in eligible:
        old = previous(observer, player, game, [case.killer, case.victim, case.moon, case.occurrence])
        if old.get("week") == now:
            continue
        priority = (-old.get("week", -1), severity[record["reaction"]], record["learned_moon"])
        options.append((priority, (record, case)))
    if options:
        return max(options, key=lambda item: item[0])[1]


def install(owner, game):
    if not hasattr(owner, "handle_scene_effects") or owner.__dict__.get("_ww_shunning_answers"):
        return
    prior = owner.handle_scene_effects

    @wraps(prior)
    def effects(dialogue, current_scene, dialogue_object, cat_dict):
        result = prior(dialogue, current_scene, dialogue_object, cat_dict)
        event = dialogue_object.get(MEMORY)
        if not event or current_scene not in event["answers"]:
            return result
        speaker, player = dialogue.cat, dialogue.you
        if (speaker is not cat_dict.get("t_c") or player is not cat_dict.get("y_c")
                or speaker.ID != event["speaker"] or player.ID != event["player"]
                or game.clan.your_cat is not player or str(game.clan.name) != event["world"]
                or case_identity(dialogue, cat_dict, game) != event["case"]):
            return result
        from .services import history_beginning

        history = history_beginning(speaker)
        rows = history.get(MEMORY)
        past = [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []
        row = {key: value for key, value in event.items() if key != "answers"}
        row.update(week=tick(game), answer=event["answers"][current_scene])
        history[MEMORY] = past[-7:] + [row]
        dialogue_object.pop(MEMORY)
        return result

    owner.handle_scene_effects = effects
    owner._ww_shunning_answers = True


def case_identity(dialogue, cast, game):
    binding = getattr(dialogue, "_ww_shun_binding", None)
    victim = cast.get("r_c:0")
    if not binding or victim is None or victim is not binding.get("cat"):
        return None
    case = binding.get("case")
    occurrence = binding.get("occurrence")
    if (binding.get("clan") == str(game.clan.name) and isinstance(case, (tuple, list))
            and len(case) == 3 and list(case[:2]) == [str(dialogue.you.ID), str(victim.ID)]
            and type(case[2]) is int and 0 <= case[2] <= game.clan.age
            and type(occurrence) is int and occurrence >= 1):
        return [*case, occurrence]


def follow_up(answer, cold):
    if answer == "space":
        return exchange(["You left when I asked you to.",
                         "I can manage a few words today." if cold else "Could you stay a little longer this time?"],
                        ("I’ll listen.", "Some days I still look for r_c:0 in the crowd.", "respect", 1),
                        ("I need a little time.", "Then I’ll leave you be.", "", 0))
    if answer == "dismissed":
        return exchange(["Last time you told me to get over it.",
                         "Go on, then. Tell me how. Where do I put it all?"],
                        ("That was cruel of me.", "It was. I’m glad you said so.", "trust", 1),
                        ("Walk away", "[You feel t_c watching you go.]", "", 0))
    if answer == "sorry":
        return exchange(["I’ve been thinking about what you said. About being sorry.",
                         "I still don’t trust you." if cold else "Some mornings I believe you. Today’s a hard one."],
                        ("I know it takes time.", "Give me that much, then.", "", 0),
                        ("Do you forgive me?", "I can’t promise you that.", "", 0))


def small_paws(speaker, cold):
    if speaker.moons < 6:
        if cold:
            return exchange(["I don’t want you near my nest."],
                            ("I’ll move away.", "[t_c peeks out from under a tail.]", "", 0),
                            ("Sit farther off", "[Two little ears stay trained on you.]", "", 0))
        return exchange(["If I forget what r_c:0 sounds like, will I forget everything else too?"],
                        ("What do you remember?", "How big those paws were next to mine.", "comfort", 1),
                        ("I don’t know.", "[t_c presses a paw into the moss and studies the little dent.]", "", 0))
    return exchange(["I’m still very sad about r_c:0. I need to be by myself for a little while."],
                    ("Are you angry with me?", "I am. You can still go and find someone to sit with you.", "", 0),
                    ("Give them room", "[You pad away, counting your steps.]", "", 0))


def confrontation(speaker, player, reaction, old):
    mood = disposition(speaker, player)
    cold = mood in ("guarded", "hostile")
    close = mood in ("devoted", "close")
    if min(speaker.moons, player.moons) < 6:
        return small_paws(speaker, cold), ("kit", "kit")
    if old and (reply := follow_up(old.get("answer"), cold)):
        return reply, ("heard", "heard")
    voice = temperament(speaker)
    origin = upbringing(speaker)
    if reaction == "grieving":
        intro = ["I keep turning to tell r_c:0 things. Stupid little things. A thrush with a white tail feather.",
                 "Then I see you and I remember why I can’t."]
        if cold:
            intro = ["Don’t say that name. You don’t get to say it.", "[One claw catches in the moss.]",
                     "I want r_c:0 back. What can you possibly say to that?"]
        elif close:
            intro.append("And you’re the one I want to curl up beside. How can I still want that?")
    elif reaction == "condemning" or mood == "hostile":
        intro = [{"quiet": "I had a whole speech ready. Now I can hardly look at you.",
                  "blunt": "You killed r_c:0. I won’t let you make excuses for it.",
                  "wry": "Funny. I used to think I’d know a killer by the look of them.",
                  "plain": "I keep thinking about the last thing r_c:0 saw. Your face."}[voice]]
        if close:
            intro.append("I care about you. I wish that made this easier.")
    elif reaction in ("loyal", "conflicted") and not cold:
        intro = [{"kittypet": "My housefolk used to shut me out when I’d done something wrong. I’d wait at the door for hours.",
                  "loner": "I used to sleep alone. Some nights the sound of my own breathing kept me awake.",
                  "rogue": "Where I grew up, sitting beside you would mean I was taking your side.",
                  "clan": "I left a space for you beside me. Every cat in camp saw me do it."}[origin],
                 "Come sit down, y_c." if reaction == "loyal" else "I want you here. I’m still angry about r_c:0."]
        return exchange(intro,
                        ("Sit down beside them", "Easy. I’m staying." if close else "[t_c shifts to make room.]", "comfort", 1),
                        ("I’m sorry.", "I needed to hear you say it. I don’t know yet if that’s enough.", "", 0),
                        ("I’d rather be alone.", "All right. I’ll be over there.", "", 0)), ("sat", "sorry", "alone")
    elif reaction == "relieved" and close:
        intro = ["You know what scares me? When I heard r_c:0 was dead, I was glad.",
                 "I’ve been trying to swallow that ever since."]
    else:
        intro = ["Stay where I can see your paws." if cold else "Could you take a step back?",
                 "I keep thinking of r_c:0. I’d rather you didn’t come any closer."]
    return exchange(intro,
                    ("I’m sorry.", "Keep it. I wanted r_c:0 alive." if cold else "I wish that could bring r_c:0 back.", "", 0),
                    ("Give them space", "[You back away. Slowly, t_c’s fur settles.]", "", 0),
                    ("Get over it.", "You can go now, y_c.", "trust", -2)), ("sorry", "space", "dismissed")


# These casts establish shunning alone. No one has identified a killer here.
UNPROVEN = {
    "about_neurotic_SQ2": "I keep thinking about r_c:0 eating alone. Has anyone actually asked what happened?",
    "neurotic_aboutshunned_SQ1": "Every time r_c:0 walks by, I stop talking. I hate that I do that.",
    "neurotic_aboutshunned_SQ6": "I was going to sit with r_c:0. Then everybody looked up at once. I lost my nerve.",
    "shunned_deaf_J2": "[t_c signs a greeting. It’s been so long since anyone bothered that you nearly miss it.]",
    "shunned_deaf_J3": "[A pale paw brushes yours. You lift your own in greeting and it passes straight through.]",
    "they_deaf_shunned_J1": "[The little kit signs a question. Is it all right to come closer?]",
    "shunnedblind_to_dead_SAM1": "Listen to my paws. Think you can follow me? Your Clan can’t tell us what to do here.",
    "they_df_sh_app_R2": "Do they still turn their backs on you when you wake up? You can train with me here.",
    "stable_shunned_you_Apprentice_Queen_01": "Wait outside the nursery. The kits have enough questions as it is.",
    "stable_shunned_you_Apprentice_MedicineCat_02": "Leave the herbs here. I’ll take them in. I’m still deciding if I can trust you.",
    "stable_shunned_you_Apprentice_MedicineCat_03": "Go on, sort the leaves. Tomorrow we’ll see about the rest.",
    "stable_shunned_you_MedicineCat_01": "I sat outside your den till the sun went down. I couldn’t make myself go in.",
    "dead_youshunned5": "Did you spend all day waiting for them to talk to you? At least here you get an answer.",
    "dead_youshunned6": "How about a lesson while you sleep? I doubt your mentor will think to look for you here.",
    "dead_youshunned8": "You can always tell who’s lonely. They come looking for company all the way out here.",
    "shunned_unlawful_Guy1": "I could walk straight past you like a good little Clanmate. Where’s the fun in that?",
    "mediator_theyshunned_H3": "I used to coax cats into talking things out. Now I can’t even get a good morning.",
    "frommate_pos_shunned_H7": "What if they drive you out? I keep waking up with my nose pressed to your fur, just checking.",
    "fromkit_neg_shunned_H5": "I’m tired of finding out what’s happening to my own family from the way cats look at me.",
    "accomplice_J1": "Oh, now you want my company? Keep walking, y_c.",
    "kitten_sh_J17": "I waited till r_c:0 fell asleep. Can I ask you something? Do you still get cold sleeping by yourself?",
    "they_df_sh_kit_R2": "Do they make you play by yourself too?",
    "df_shunnedkit_J1": "Come out, little scrap. Who’s going to tell on you here?",
    "df_shunnedkit_J3": "Bet I can jump that puddle. Come on, you go first!",
    "df_shunnedkit_J4": "If I follow you when you wake up, will I wake up too?",
    "queen_youshunned_kit_pos_rad3": "If you can’t play with us, can you still watch? I can catch a moss-ball with one paw now!",
    "queenapp_youshunned_kit_pos_rad1": "They said I couldn’t talk to you. Does whispering count?",
    "unabashed_murder1": "Don’t sit here. Surely I’ve made that clear by now.",
    "stable_shunned_you_Kit_03": "I said you could have the moss. I didn’t say you could stay.",
    "stable_shunned_you_Kit_04": "[You wake to find fresh moss tucked around you. By the entrance, t_c is already turning away.]",
    "strange_sh_H3": "If I talk to myself and you happen to be listening, have I broken any rules?",
    "strange_sh_H9": "You know, little one, a tail sticking out from under a leaf is rather a giveaway.",
    "shunned_sc_leader_H2": "You still have a leader’s name. How will you get your Clan to listen again?",
}


def scene(key, block, dialogue, game):
    if key == "fromkit_neg_shunned_H4":
        return dict(block, intro=["I was going to ask r_c:0 why everyone’s avoiding you.",
                                  "Then I thought, you’re my {PRONOUN/y_c/parent}. Why can’t I ask you?"],
                    tell_truth=["[You tell t_c what happened. Twice you have to stop and start again.]",
                                "I need a bit. Please don’t follow me."],
                    deny_claims=["Then why won’t anyone sit with you? I can’t be the only one who’s noticed."],
                    remain_silent=["I wanted to hear it from you."],
                    nolikey_answer=["Maybe I won’t. I still wanted you to trust me."],
                    continue_silence=["[You watch t_c turn away, tail trailing in the dust.]"])
    if key in UNPROVEN:
        return dict(block, intro=[UNPROVEN[key]])
    if key != "brook_individual_shunning":
        return None
    cast = getattr(dialogue, "cat_dict", None) or {}
    speaker, player = dialogue.cat, dialogue.you
    case = case_identity(dialogue, cast, game)
    if (not case or cast.get("t_c") is not speaker or cast.get("y_c") is not player
            or game.clan.your_cat is not player):
        return dict(block, intro=["[t_c steps back. You leave a little space between you.]"])
    old = previous(speaker, player, game, case)
    if old and tick(game) - old["week"] not in range(1, 5):
        old = {}
    data, answers = confrontation(speaker, player, dialogue._ww_shun_binding["reaction"], old)
    data[MEMORY] = dict(world=str(game.clan.name), player=player.ID, speaker=speaker.ID,
                        case=case, answers={f"reply{i}": a for i, a in enumerate(answers, 1)})
    return dict(block, **data)

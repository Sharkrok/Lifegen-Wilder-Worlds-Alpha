"""Direct Talk between the two cats in a recorded death."""

from functools import wraps

from dialogue.voices import disposition, temperament, upbringing
from . import death_disclosure
from .talk_replies import exchange

MEMORY = "ww_private_admission"


def roles(block):
    if block.get("cats", {}).get("t_c", {}).get("recent_case_role") == "victim":
        return "y_c", "t_c"
    for rule in block.get("relationships") or ():
        if (not isinstance(rule, dict) or rule.get("cats_from") != ["t_c"]
                or rule.get("cats_to") != ["y_c"]):
            continue
        tags = rule.get("relationship") or ()
        if "victim/murderer" in tags:
            return "y_c", "t_c"
        if "murderer/victim" in tags:
            return "t_c", "y_c"


def incident(killer, victim, game):
    from scripts.cat.cats import Cat
    from integration.core_features.dialogue_completed_murder import supported_cases

    registry = Cat.all_cats
    if (killer is victim or any(c is None or c.faded or registry.get(str(c.ID)) is not c
                                for c in (killer, victim))):
        return None
    return max((case for case in supported_cases(killer, game.clan, registry)
                if case.victim == str(victim.ID)), default=None,
               key=lambda row: (row.moon, row.occurrence))


def install(owner, game):
    if not hasattr(owner, "handle_scene_effects") or owner.__dict__.get("_ww_admission_effects"):
        return
    prior = owner.handle_scene_effects

    @wraps(prior)
    def effects(dialogue, current_scene, dialogue_object, cat_dict):
        result = prior(dialogue, current_scene, dialogue_object, cat_dict)
        event = dialogue_object.get(MEMORY)
        if not event or current_scene != event["scene"]:
            return result
        pair = roles(dialogue_object)
        if (not pair or cat_dict.get("y_c") is not dialogue.you or cat_dict.get("t_c") is not dialogue.cat
                or game.clan.your_cat is not dialogue.you or str(game.clan.name) != event["world"]):
            return result
        killer, victim = (cat_dict[role] for role in pair)
        case = incident(killer, victim, game)
        if not case or (case.killer, case.victim, case.moon, case.occurrence) != event["identity"]:
            return result
        if death_disclosure.disclose(killer.history, victim, killer.ID, game.clan,
                                     witnesses=[victim.ID], moon=case.moon, occurrence=case.occurrence):
            from scripts.game_structure.game.switches import Switch, switch_set_value

            dialogue_object.pop(MEMORY)
            switch_set_value(Switch.saved_clan, False)
        return result

    owner.handle_scene_effects = effects
    owner._ww_admission_effects = True


def secret(speaker, player, player_did_it, close, cold):
    """A victim who hasn't been told can ask, but cannot accuse."""
    small = min(speaker.moons, player.moons) < 6
    if player_did_it:
        if speaker.moons < 6:
            intro = ["Do you know why I couldn’t go home?"]
            answer = "|y_c|I hurt you. That’s why you died. It wasn’t your fault."
        elif player.moons < 6:
            intro = ["Easy, little one. What did you want to tell me?"]
            answer = "|y_c|It was me. I hurt you."
        else:
            intro = ["I can remember the taste of earth. Then it all goes dark.",
                     "Were you there, y_c?" if close else "What do you remember?"]
            if cold:
                intro = ["Why do you keep coming back? If you know something, out with it."]
            answer = "|y_c|It was me. I killed you."
        return exchange(intro,
                        ("Tell them it was you", answer, "", 0),
                        ("I can’t talk about it.", "All right." if small else "Then I’ll keep wondering.", "", 0),
                        ("Leave", "[You turn away.]", "", 0)), "reply1"

    # The player hasn't learned who killed them. Even the choice labels must
    # make sense if the speaker had nothing to do with it.
    if cold:
        return exchange(["Don’t follow me."],
                        ("Wait. I have a question.", "Ask somebody else.", "", 0),
                        ("Let them go", "[Soon you’re alone again.]", "", 0)), None
    if speaker.moons < 6:
        return exchange(["I’ve been trying to tell you something. I keep getting a lump right here.",
                         "[t_c tips a chin toward you.]"],
                        ("You can tell me.", "I’m the one who hurt you. I thought you’d get up again.", "", 0),
                        ("Maybe later.", "[t_c nods, eyes fixed on the ground.]", "", 0)), "reply1"
    if player.moons < 6:
        return exchange(["You look like you’ve got a question, little one."],
                        ("Why did I die?", "I hurt you, y_c. You didn’t do anything wrong. I’m sorry.", "", 0),
                        ("I want to go.", "I won’t stop you.", "", 0)), "reply1"
    if not close:
        return exchange(["What is it, y_c?"],
                        ("How did I die?", "[t_c turns away without answering.]", "", 0),
                        ("Nothing.", "[You let the silence stretch between you.]", "", 0)), None
    line = {"blunt": "It was me, y_c. I killed you. I won’t make you drag it out of me.",
            "quiet": "I’ve tried to say this so many times. I... I killed you.",
            "wry": "I had a dozen clever ways to put it. None of them will do. I killed you.",
            "plain": "I killed you, y_c. I’m sorry."}[temperament(speaker)]
    opening = {"kittypet": "I used to sleep through anything. Dogs barking, doors banging. These days I hear every little rustle.",
               "loner": "I used to like the quiet. I don’t think I could stand another night on my own.",
               "rogue": "Funny how I can sleep with strangers at my back, but here with you I can’t close my eyes.",
               "clan": "I wish we could just lie here a little longer. I’ve missed this."}[upbringing(speaker)]
    return exchange([opening],
                    ("What happened to me?", line, "", 0),
                    ("Stay a little longer", "[For a while, neither of you speaks.]", "", 0)), "reply1"


def young(key, speaker, player, player_did_it, cold):
    if player_did_it:
        if speaker.moons < 6:
            if key == "murderedthemkit_J10":
                return exchange(["You got so big. Does r_c:0 still talk about me?"],
                                ("I still think of you.", "Do you remember how small we were?", "", 0),
                                ("I don’t know.", "I wish I could ask.", "", 0))
            if key in ("murderedthemkit_J7", "murderedthemkit_J9"):
                line = "I thought when we got big we’d have our nests right next to each other."
            else:
                line = "Don’t come any closer." if cold else "Was it something I did?"
            return exchange([line],
                            ("It wasn’t your fault.", "I still wish it hadn’t happened.", "", 0),
                            ("Give them room", "[t_c tucks four little paws out of sight.]", "", 0))
        return exchange(["Stop there, kit. That’s close enough." if cold else
                         "You’re so little. How can I still be scared of you?"],
                        ("I’m sorry.", "I heard you, kit. I need to be alone now.", "", 0),
                        ("Back away", "[You take a few small steps backwards.]", "", 0))
    if speaker.moons < 6:
        return exchange(["Are you still scared of me?"],
                        ("Yes.", "I’ll stay over here, then.", "", 0),
                        ("I don’t know.", "I wish we could go back to before.", "", 0))
    if cold:
        return exchange(["I said stay back, kit."],
                        ("I’m going.", "[You turn and hurry away.]", "", 0),
                        ("You can’t scare me.", "[You hold still until t_c looks away.]", "", 0))
    return exchange(["I keep wondering what your warrior name would’ve been."],
                    ("Was I bad?", "No, little one. I hurt you. That was my fault.", "", 0),
                    ("I wanted to grow up.", "I know. I took that away from you.", "", 0),
                    ("Go find someone else", "[You slip away.]", "", 0))


def face_to_face(key, intro, speaker, player, player_did_it, close, cold):
    if min(speaker.moons, player.moons) < 6:
        return young(key, speaker, player, player_did_it, cold)
    if key in ("murderer_shunned_H8", "murderer_shunned_H4", "they_forgiven_J5", "they_forgiven_J6"):
        return exchange(intro,
                        ("Wait quietly", "[For a heartbeat, t_c holds still. Then the distance between you grows.]", "", 0),
                        ("Turn away", "[You go without looking back.]", "", 0))
    if player_did_it:
        if cold:
            return exchange(["I know what you did, y_c. Don’t come any closer."],
                            ("I won’t.", "[t_c waits until you’ve moved away.]", "", 0),
                            ("I came to apologize.", "Then you’ve done it. Go.", "", 0))
        if key in ("murderer_shunned_H1", "murderer_shunned_H6"):
            return exchange(intro,
                            ("I was angry.", "And when the anger passed? What then?", "", 0),
                            ("I’d planned it.", "Even when you looked me in the eye?", "", 0),
                            ("I can’t explain it.", "You’ve had time to try.", "", 0))
        if close:
            intro = ["I know it was you. I still forget sometimes, when I hear your pawsteps.",
                     "For half a heartbeat I’m glad you’re here."]
        return exchange(intro,
                        ("I’m sorry.", "I wanted to hear that. It still hurts." if close else
                         "I can hear you. Don’t ask for more than that.", "", 0),
                        ("Leave them in peace", "[This time you let t_c go first.]", "", 0))
    if cold:
        return exchange(["You know it was me. What else do you want?"],
                        ("Did you ever regret it?", "I regret that we’re having this conversation.", "", 0),
                        ("Walk away", "[You leave before t_c can say another word.]", "", 0))
    if close:
        intro = [{"kittypet": "I keep dreaming I’m back on the windowsill. You’re outside, and I can’t get the window open.",
                  "rogue": "I used to say you did what you had to and kept walking. I never got past you.",
                  "loner": "I’ve walked whole nights trying to find the words to tell you I’m sorry.",
                  "clan": "I still turn to make room for you beside me. Then I remember what I did."}[upbringing(speaker)]]
    elif key in ("murderedyou_J3", "murderedyou_J4"):
        intro = ["You can ask me what happened. I can’t promise you’ll like the answer."]
    return exchange(intro,
                    ("Do you regret it?", "Every day. I wish I’d walked away." if close else "Some days I do.", "", 0),
                    ("I’m still angry.", "You’ve every right to be.", "", 0),
                    ("I don’t want to hear it.", "[t_c steps aside.]", "", 0))


def scene(key, block, dialogue, game):
    pair = roles(block)
    if not pair or set(block) - {"cats", "frequency", "intro", "relationships", "recent_murder"}:
        return None
    cast = getattr(dialogue, "cat_dict", None) or {}
    if (cast.get("t_c") is not dialogue.cat or cast.get("y_c") is not dialogue.you
            or game.clan.your_cat is not dialogue.you):
        return dict(block, intro=["[The moment slips away.]"])
    killer, victim = (cast[role] for role in pair)
    speaker, player = dialogue.cat, dialogue.you
    if any(str(cat.status.rank) == "newborn" for cat in (speaker, player)):
        return dict(block, intro=["[A tiny paw twitches in sleep.]"])
    case = incident(killer, victim, game)
    if not case:
        return dict(block, intro=["[t_c pauses, then turns away.]"])
    from integration.core_features.dialogue_shunning_binding import known

    stance = disposition(speaker, player)
    close, cold = stance in ("devoted", "close"), stance in ("hostile", "guarded")
    if known(victim, case, game.clan):
        if key == "new_shunned_J11":
            return block
        if key in ("mcgrievingonly_generaldf_H2", "revived_murderedyou_J2"):
            return None
        return dict(block, **face_to_face(key, block["intro"], speaker, player, killer is player, close, cold))
    data, answer = secret(speaker, player, killer is player, close, cold)
    if answer:
        data[MEMORY] = dict(scene=answer, world=str(game.clan.name),
                            identity=(case.killer, case.victim, case.moon, case.occurrence))
    return dict(block, **data)

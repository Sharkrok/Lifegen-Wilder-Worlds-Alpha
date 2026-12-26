from copy import deepcopy
from functools import wraps
from hashlib import sha256
import json, random

from .talk_facts import facts

KEY = "ww_action_dialogue"
STATES = frozenset({"sick", "grieving", "shunned", "injured"})


TALK_TOPICS = {
    "general": "Just talk",
    "clan": "Clan life & duties",
    "family": "Family & friends",
    "faith": "Faith & omens",
    "recent": "Recent events",
    "outside": "Life outside the Clans",
}
TOPIC_WORDS = {
    "clan": ("patrol", "hunt", "hunting", "prey", "territory", "camp", "mentor", "apprentice",
             "training", "duties", "warrior", "deputy", "ceremony", "herbs", "medicine cat"),
    "family": ("parent", "parents", "mother", "father", "sibling", "siblings", "brother", "sister",
               "littermate", "littermates", "kits", "family", "friends", "friend", "mate"),
    "faith": ("starclan", "dark forest", "silverpelt", "omen", "prophecy", "moonpool",
              "moonstone", "faith", "ancestors", "stars", "dream"),
    "recent": ("recent", "last moon", "this week", "yesterday", "today", "gathering",
               "battle", "war", "ceremony", "murder", "grief", "death", "illness", "outbreak"),
    "outside": ("kittypet", "loner", "rogue", "outsider", "twoleg", "housefolk", "twolegs",
                "fence", "housecat", "barn", "farm", "city"),
}


def stage_topic(game, player, target, topic):
    """Carry a single chosen topic into the normal Talk screen."""
    game._ww_talk_topic = (game.clan, player, target, topic) if topic in TOPIC_WORDS else None


def take_topic(game, speaker, listener):
    if game is None:
        return None
    request = getattr(game, "_ww_talk_topic", None)
    game._ww_talk_topic = None
    if (request and request[0] is game.clan and request[1] is listener
            and request[2] is speaker):
        return request[3]
    return None


def prefer_topic(candidates, topic):
    """Prefer matching openings; native cast, season and relationship checks still apply."""
    import re

    words = TOPIC_WORDS.get(topic)
    if not words:
        return candidates
    pattern = re.compile(r"\b(?:" + "|".join(re.escape(word) for word in words) + r")\b", re.I)

    def matches(entry):
        key, block = entry
        if key == "WW_warrior_vigil":
            return -1
        intro = block.get("intro", ())
        opening = " ".join(str(line) for line in intro) if isinstance(intro, list) else str(intro)
        text = str(key).replace("_", " ") + " " + opening
        return 0 if pattern.search(text) else 1

    return sorted(candidates, key=matches)


def conversation_order(shuffled, history, speaker=None, listener=None, *, game=None):
    """Try fresh openings first. Keep every candidate for the cast checks."""
    from dialogue.voices import disposition

    stance = disposition(speaker, listener)
    topic = take_topic(game, speaker, listener)
    if len(shuffled) < 2 or (not history and stance == "neutral"):
        return prefer_topic(shuffled, topic)

    # Several scenes share the same speech but apply to different cats.
    # Compare the actual lines as well as the keys available in this bank.
    latest = {
        key: index
        for index, key in enumerate(history[-32:])
        if isinstance(key, str)
    }

    def opening(block):
        lines = block.get("intro")
        if not isinstance(lines, list) or not lines or not all(isinstance(line, str) for line in lines):
            return None
        return tuple(lines)

    heard = {}
    for key, block in shuffled:
        if key in latest and (words := opening(block)):
            heard[words] = max(heard.get(words, -1), latest[key])

    def priority(item):
        key, block = item
        if key == "WW_warrior_vigil":
            return -2, 0, -1
        last = latest.get(key, -1)
        recent = heard.get(opening(block), last)
        # Resolve the cast in the usual way. Only the speaker's own conditions
        # can make a line more specific to this listener.
        for rule in block.get("relationships") or ():
            if (not isinstance(rule, dict) or rule.get("cats_from") != ["t_c"]
                    or rule.get("cats_to") != ["y_c"]):
                continue
            needs = rule.get("relationship") or ()
            if any(isinstance(test, str) and test in preferred for test in needs):
                return recent, 0, last
        return recent, 1, last

    preferred = {
        "hostile": {"max_like_-50", "max_like_-30", "max_like_-20", "max_like_-10"},
        "guarded": {"max_trust_-20", "max_trust_-30", "max_trust_-50"},
        "devoted": {"min_like_50", "min_comfort_50", "min_trust_50"},
        "close": {"min_like_30", "min_like_40", "min_trust_30", "min_comfort_30"},
        "respectful": {"min_respect_50"},
    }.get(stance, ())

    # A stable sort keeps the original shuffle for ties and uses no more draws.
    return prefer_topic(sorted(shuffled, key=priority), topic)


def plain(key, block, protected):
    if (
        key in protected
        or str(key).startswith(("WW_", "ww_"))
        or not isinstance(block, dict)
    ):
        return False
    if "murder" in str(key).lower():
        return False
    if block.get("insult_withheld"):
        return False
    if any(str(k).startswith(("_ww_", "_brook_")) for k in block):
        return False
    if any(block.get(k) for k in ("camp", "biome", "season", "relationships")):
        return False
    cats = block.get("cats")
    if not isinstance(cats, dict) or set(cats) - {"y_c", "t_c"}:
        return False
    demographic = {
        "rank",
        "age",
        "moons",
        "trait",
        "cluster",
        "gender",
        "sex",
        "group",
        "group_ID",
        "gender_align",
    }

    sensory = {
        "blind:any:false",
        "blind:false:false",
        "deaf:any:false",
        "deaf:false:false",
    }
    for spec in cats.values():
        if not isinstance(spec, dict) or set(spec) - demographic - {"condition"}:
            return False
        conditions = spec.get("condition", [])
        if not isinstance(conditions, list) or any(
            c not in sensory for c in conditions
        ):
            return False
    if (
        not isinstance(block.get("intro"), list)
        or len(block["intro"]) != 1
        or not isinstance(block["intro"][0], str)
    ):
        return False
    metadata = {"tags", "season", "biome", "camp", "relationships"}
    scenes = {
        k
        for k, v in block.items()
        if k == "intro"
        or k.startswith(("scene", "choice"))
        or k.endswith("_choices")
        or isinstance(v, list)
        and k not in metadata
    }
    if scenes != {"intro"}:
        return False
    return not any(
        v
        for k, v in block.items()
        if k == "effects" or k.endswith("_effects") or k.endswith("_scene_effects")
    )


def response(cat, you, game, pools):
    verified = facts(cat, you, game)
    if not verified:
        return None
    beginning = you.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        return None
    old = (beginning or {}).get(KEY, {"schema": 1, "pairs": {}})
    if (
        not isinstance(old, dict)
        or type(old.get("schema")) is not int
        or old["schema"] != 1
        or not isinstance(old.get("pairs"), dict)
    ):
        return None
    key = str(cat.ID) + ":talk"
    recent = old["pairs"].get(key, [])
    if not isinstance(recent, list) or any(not isinstance(i, str) for i in recent):
        return None
    enabled = getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
    eligible = [
        p
        for p in pools
        if (p["expansion"] is None or p["expansion"] in enabled)
        and set(p["all"]) <= verified
        and not set(p["none"]) & verified
        and (
            "target_adult" in verified
            or set(p["all"]) & {"target_kit", "target_adolescent"}
        )
    ]

    options = [
        (p, variant)
        for p in eligible
        for variant in p["variants"]
        if set(variant[2]) <= verified
    ]
    coverage = max((len(set(p["all"]) & STATES) for p, v in options), default=-1)
    options = [(p, v) for p, v in options if len(set(p["all"]) & STATES) == coverage]
    if not options:
        return None
    from dialogue.voices import disposition, prefer_bond

    stance = disposition(cat, you)
    options = prefer_bond(options, stance)
    if ("target_adult" in verified and coverage == 0
            and not verified.intersection(STATES | {"player_grieving", "player_sick", "player_injured"})):
        personal = familiar_words(cat, verified, stance)
        if stance in ("hostile", "guarded", "devoted"):
            # Don't let a generic rank greeting override a very strong feeling.
            options = personal
        else:
            options.extend(personal)
    if (coverage == 0
            and not verified.intersection(STATES | {"player_" + key for key in STATES})):
        from .remembered_talk import follow_up

        memory = None if "target_kit" in verified else follow_up(cat, you, game, stance, recent)
        if memory:
            options = [({"all": ()}, memory)]
        elif stance in ("friendly", "close", "devoted", "respectful") and "omen_shared_knowledge" not in verified:
            from .accessory_talk import hints

            options.extend(({"all": ("accessory_preference",)}, hint) for hint in hints(cat, recent))
    unused = [row for row in options if row[1][0] not in recent]
    if unused:
        options = unused
    else:
        last = {value: i for i, value in enumerate(recent)}
        oldest = min(last[v[0]] for p, v in options)
        options = [row for row in options if last[row[1][0]] == oldest]
    seed = sha256(
        json.dumps(
            [str(game.clan.name), game.clan.age, str(you.ID), key, recent]
        ).encode()
    ).digest()
    chosen = random.Random(seed).choices(
        options, weights=[1 + 3 * len(p["all"]) for p, v in options], k=1
    )[0][1]
    updated = deepcopy(old)
    updated["pairs"][key] = (recent + [chosen[0]])[-32:]
    if you.history.beginning is None:
        you.history.beginning = {}
    you.history.beginning[KEY] = updated
    text = chosen[1]
    if "omen_shared_knowledge" in verified:
        from dialogue.talk_responses import KNOWLEDGE_REPLIES

        role = (
            "observer"
            if "knowledge_reported_by_speaker" in verified
            else "listener"
            if "knowledge_reported_by_player" in verified
            else None
        )
        text = KNOWLEDGE_REPLIES.get(chosen[0], {}).get(role, text)
    return chosen[0], text


# Keep choice labels short enough to read in the ordinary Talk menu. Only
# the speaker's opinion changes. The MC's reply belongs to the player.
def exchange(intro, *choices):
    result = {"intro": list(intro), "intro_choices": {}}
    for index, (label, text, field, amount) in enumerate(choices, 1):
        key = f"reply{index}"
        result["intro_choices"][f"choice{index}"] = dict(text=label, next_scene=key)
        result[key] = [text] if isinstance(text, str) else list(text)
        if amount:
            result[key + "_scene_effects"] = dict(relationships=[dict(
                cats_from=["t_c"], cats_to=["y_c"], values=[field], amount=amount, mutual=False
            )])
    return result


def camp_memory_replies(cat, you, game, selected):
    from dialogue.voices import disposition
    from .remembered_talk import camp_memories
    from .social_news import tick

    key, opening = selected
    if not key.startswith("remember.camp."):
        return None
    stance = disposition(cat, you)
    if stance in ("hostile", "guarded"):
        return None
    for memory in camp_memories(cat, you, tick(game)):
        expected = f"remember.camp.{memory['thread']}.{memory['stage']}.{memory['tick']}"
        if key != expected:
            continue
        if memory["topic"] == "competition" and memory["stage"] == 2 and memory["warm"]:
            contest = memory.get("competition", {})
            if isinstance(contest, dict) and "scores" in contest:
                winner = contest.get("winner")
                reaction = ("We both got something out of it. I didn't mind tying." if winner is None else
                            "It felt good to see my practice pay off." if winner == cat.ID else
                            "I've been thinking about trying a different approach next time.")
                return exchange([opening],
                    ("Did you enjoy the challenge?", reaction, "comfort", 2),
                    ("You were both impressive.", "Thanks. It can be good to have someone else to practise with.", "like", 2),
                    ("Leave them to their duties.", "I ought to be getting on, too.", "like", 0))
        if memory["warm"]:
            return exchange([opening],
                ("I'm glad it went well.", "So am I. It was good to have a little time together.", "comfort", 2),
                ("Would you like to tell me more?", "Another time, perhaps. I don't want to keep you from your day.", "trust", 1),
                ("Let them get back to their day.", "[t_c gives you a small nod and heads off.]", "like", 0))
        return exchange([opening],
            ("I'm here if you want to talk.", "Thank you. I might take you up on that once I've had a chance to think.", "trust", 2),
            ("Give them some space.", "I appreciate that, y_c. I'll be all right.", "comfort", 1),
            ("Change the subject.", "[t_c turns their attention to the rest of camp.]", "like", 0))
    return None


def clinic_memory_replies(cat, you, game, selected):
    from dialogue.voices import disposition
    from .remembered_talk import clinic_memories
    from .social_news import tick
    from .recovery_moments import conditions

    key, opening = selected
    if not key.startswith("remember.clinic.") or disposition(cat, you) in ("hostile", "guarded"):
        return None
    for row in clinic_memories(cat, you, game, tick(game)):
        if key != f"remember.clinic.{row['key']}.{row['ww_tick']}":
            continue
        if row["patient"] == cat.ID:
            prior = {item.get("name") for item in row["followups"] if isinstance(item, dict) and isinstance(item.get("name"), str)}
            symptoms = [item["name"] for item in conditions(cat) if item["name"] in prior]
            result = ("I'm still having trouble with " + ", ".join(symptoms) + ". Could you keep an eye on me?"
                      if symptoms else "None of those symptoms are bothering me today. I'm glad of that.")
            return exchange([opening], ("How have you been feeling?", result, "trust", 2),
                            ("I'm glad I could help.", "I appreciate it, y_c.", "comfort", 1),
                            ("Let them return to their day.", "[t_c dips their head.]", "like", 0))
        return exchange([opening], ("What should I watch for?", "If your symptoms change or come back, let me know so we can check on you.", "trust", 2),
                        ("Thanks for checking on me.", "Of course. Come find me if you need anything.", "comfort", 1),
                        ("Talk another time.", "[t_c nods.]", "like", 0))
    return None


def vigil_opening(cat, you, game):
    from .talk_facts import beginning
    from .warrior_vigils import KEY as vigil_key
    from .remembered_talk import follow_up
    from dialogue.voices import disposition

    row = beginning(you).get(vigil_key)
    if not isinstance(row, dict) or row.get("state") != "completed" or row.get("discussed_with"):
        return None
    stance = disposition(cat, you)
    if stance not in ("close", "devoted"):
        return None
    memory = follow_up(cat, you, game, stance, (), include_vigil=True)
    if not memory or not memory[0].startswith("remember.vigil."):
        return None
    verified = facts(cat, you, game)
    if ("target_adult" not in verified or "omen_shared_knowledge" in verified
            or verified.intersection(STATES | {"player_" + key for key in STATES})):
        return None
    return dict(vigil_replies(cat, you, game, memory[1]), frequency=1,
                cats={"t_c": {}, "y_c": {}}, _ww_supplemental_response_id=memory[0])


def vigil_replies(cat, you, game, opening):
    from dialogue.voices import disposition, temperament
    from .services import optional_callback

    dedication = optional_callback(game, "native.remembrance.dedication")
    enabled = getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
    name = dedication(you) if dedication and "a-thousand-moons" in enabled else None
    choices = []
    if name and all(c.isalpha() or c in " ’'-" for c in name):
        choices.append(("Tell them who it’s for.", [
            f"[You tell t_c how you chose your name so you’d hear a little of {name} every time someone called you.]",
            "I’d like to hear a story about the two of you sometime. If you feel up to it."
            if temperament(cat) == "quiet" else
            f"Then I’m glad you told me. Next time I call you, I’ll think of {name} too.",
        ], "trust", 2))
    choices.extend([
        ("I kept trying my name out.",
         "Go on, say it out loud. I’ll cheer loud enough for the whole Clan."
         if temperament(cat) == "wry" else
         "Say it again. I want to hear how it sounds when you say it.", "like", 1),
        ("I still feel like an apprentice.",
         "Well, I’d trust you to guard my nest. Even if you did spend half the night wondering who put you in charge."
         if temperament(cat) == "blunt" else
         "I’d sleep soundly with you on watch, y_c. I mean it.", "comfort", 1),
        ("Can we just sit a while?",
         "[t_c settles beside you, tail curled over your paws.]"
         if disposition(cat, you) == "devoted" else "[t_c makes room beside you.]", "trust", 0),
    ])
    return exchange([opening], *choices)


def install(owner, game):
    if owner.__dict__.get("_ww_supplemental_talk", False):
        return
    from . import mourning_talk, shunning_talk, last_encounter

    mourning_talk.install(owner, game)
    shunning_talk.install(owner, game)
    last_encounter.install(owner, game)
    native = owner.choose_dialogue

    @wraps(native)
    def choose(self, possible_dialogue, flirt=False):
        import i18n
        from scripts.game_structure.game.switches import Switch, switch_get_value

        if (
            not flirt and not getattr(self, "debug", False)
            and i18n.config.get("locale") == "en"
            and switch_get_value(Switch.talk_category) == "talk"
        ):
            from .crush_talk import prepare

            possible_dialogue = prepare(possible_dialogue, self.cat, self.you, game)
            vigil = vigil_opening(self.cat, self.you, game)
            if vigil:
                possible_dialogue = dict(possible_dialogue, WW_warrior_vigil=vigil)

        key, block = native(self, possible_dialogue, flirt)
        if key == "WW_warrior_vigil":
            from .warrior_vigils import read, store

            row = read(self.you, game)
            row["discussed_with"] = str(self.cat.ID)
            store(self.you, game, row)
            return key, block
        if key == "general":
            import logging

            logging.getLogger(__name__).debug("No matching dialogue scene. Using the quiet fallback.")
        if (
            flirt
            or getattr(self, "debug", False)
            or i18n.config.get("locale") != "en"
            or switch_get_value(Switch.talk_category) in ("flirt", "insult")
        ):
            return key, block
        from dialogue.talk_responses import POOLS, PROTECTED_KEYS

        if isinstance(block, dict):
            from .accessory_talk import revise as accessory_scene

            revised = accessory_scene(key, block, self.cat)
            if revised is not None:
                return key, revised
            from .expecting_talk import scene as expecting_scene

            revised = expecting_scene(key, block, self.cat, self.you, game)
            if revised is not None:
                return key, revised
            revised = last_encounter.scene(key, block, self, game)
            if revised is not None:
                return key, revised
            revised = mourning_talk.scene(key, block, self.cat, self.you, getattr(self, "cat_dict", None), game)
            if revised is not None:
                return key, revised
            revised = shunning_talk.scene(key, block, self, game)
            if revised is not None:
                return key, revised
            lines = camp_scene(key, self.cat, self.you, block)
            if lines is not None:
                return key, dict(block, intro=lines)
        if not plain(key, block, PROTECTED_KEYS):
            return key, block
        selected = response(self.cat, self.you, game, POOLS)
        if selected is None:
            return key, block
        revised = deepcopy(block)
        revised["intro"] = [selected[1]]
        replies = camp_memory_replies(self.cat, self.you, game, selected) or clinic_memory_replies(self.cat, self.you, game, selected)
        if replies:
            revised.update(replies)
        revised["_ww_supplemental_response_id"] = selected[0]
        self._ww_response_id = selected[0]
        return key, revised

    owner.choose_dialogue = choose
    owner._ww_supplemental_talk = True


def familiar_words(cat, verified, stance):
    """Everyday conversation only. A special scene or medical update has its own words."""
    from dialogue.voices import upbringing, temperament

    home = upbringing(cat)
    manner = temperament(cat)
    # A sharp tongue doesn't disappear around a friend. What changes is where
    # the joke lands, who gets to stay and how much the speaker lets slip.
    voices = {
        "hostile": {
            "quiet": "I waited for you to leave. You didn’t. So I will.",
            "blunt": "Get your tail out of my face. The rest of you can go with it.",
            "wry": "Oh good, it’s you. I was beginning to enjoy myself.",
            "plain": "Find somebody else. I’ve had enough of you.",
        },
        "guarded": {
            "quiet": "I was going to say… Never mind. It can wait.",
            "blunt": "If you want to know where I’ve been, ask me straight.",
            "wry": "That’s the funny bit. The rest I’m keeping to myself.",
            "plain": "You can ask. I don’t have to tell you.",
        },
        "friendly": {
            "quiet": "You can stay. I’m no good at starting a conversation, though.",
            "blunt": "Finally, someone who’ll give me a straight answer. Do I snore?",
            "wry": "Settle a bet for me. How many mice could you fit in your mouth?",
            "plain": "I was going to stretch my legs. Coming?",
        },
        "close": {
            "quiet": "I like sitting with you. You never make me fill up the quiet.",
            "blunt": "Sit down, mouse-brain. Of course I saved you a spot.",
            "wry": "Tell me something dreadful so I can stop thinking about my own stupid day.",
            "plain": "I nearly came looking for you. I wanted a friendly face.",
        },
        "devoted": {
            "quiet": "Stay till I fall asleep? I sleep better with your breathing beside me.",
            "blunt": "Fine. I missed you. Now come here before I have to say it twice.",
            "wry": "I’ve been saving the best bit of my day to tell you. Now you’re here I think this might be it.",
            "plain": "There you are. I keep turning to tell you things, even when you’re nowhere near me.",
        },
        "respectful": {
            "quiet": "Could I ask you something? I’ve been trying to work up the nerve.",
            "blunt": "You’ve got good judgment. Tell me when you think I’m wrong.",
            "wry": "Can I borrow your good sense? Mine’s wandered off.",
            "plain": "I’d like to know what you’d do in my place.",
        },
        "neutral": {
            "quiet": "Sorry. I didn’t know if you wanted company.",
            "blunt": "Well? You came all this way. Out with it.",
            "wry": "Is that a leaf on my head? I meant to put it there.",
            "plain": "Have you eaten yet?",
        },
    }
    lines = [voices[stance][manner]]
    if stance == "devoted":
        lines.extend(("I saved the warm side for you. Come on, before it goes cold.",
                      "I can’t remember what I was cross about. You’ve got that effect on me."))
    if stance == "hostile":
        lines.extend(("Keep walking.", "You want my opinion? You won’t like it."))
        if "mentor_of_player" in verified:
            lines.append("I’ll teach you. That’s what I promised. I never promised to like you.")
        if "sibling_of_player" in verified:
            lines.append("Go on, tell me we’re kin. As if I could forget.")
    if stance in ("close", "devoted"):
        if "sibling_of_player" in verified:
            lines.append("You’ve got that look again. What are we getting away with this time?")
        if "parent_of_player" in verified:
            lines.append("Hold still. One lick and I’ll get that tuft to lie flat. Just one.")
        if "mentor_of_player" in verified:
            lines.append("Do you know what I like about teaching you? You make me think about why I do things.")
        if "mate" in verified and stance == "devoted":
            lines.append("Every time I make my nest, I leave room for you first.")
    personal = stance in ("close", "devoted")
    cold = stance in ("hostile", "guarded")
    if home == "kittypet":
        if cold:
            lines.append("I’d rather have a bath. With soap." if stance == "hostile"
                         else "My housefolk? I’d rather leave them out of this.")
        elif personal:
            lines.append("I wish you knew what a blanket was. You’d understand why I knead the moss so long.")
            lines.append("My housefolk would’ve adored you. You’d have had the whole sofa by sundown.")
        else:
            lines.append("Do you call everything a nest? Even a house? What do you call the bed inside it?")
    elif home in ("loner", "rogue"):
        if cold:
            lines.append("You take that path. I’ll take any other." if stance == "hostile"
                         else "A good hiding place stays good if you keep your mouth shut.")
        elif personal:
            lines.append("You know the best bit about sleeping near you? I don’t wake at every snapped twig.")
        else:
            lines.append("A dry ditch makes a fine bed. Till it rains, anyway.")
    elif home == "clan":
        if cold:
            lines.append("I’d sooner share fresh-kill with a fox." if stance == "hostile"
                         else "The whole Clan doesn’t need to hear my business.")
        elif personal:
            lines.append("If you’re up before dawn, give me a nudge. I’ll watch the sun come up with you.")
        else:
            lines.append("Do you reckon StarClan ever gets tired of looking down at the tops of our heads?")
    return [
        ({"all": ("target_adult",)}, (f"camp.{stance}.{home}.{manner}.{index}", line, ()))
        for index, line in enumerate(lines)
    ]


def camp_scene(key, speaker, listener, block):
    """Keep the original cast, conditions and scene keys. Only change spoken text."""
    if key not in {
        "warrior_14", "warrior_15", "warrior_16", "warrior_17", "warrior_18", "warrior_19",
        "brooding_like_6", "brooding_nice_tokit01", "brooding_kitten6", "brooding_kitten8",
        "cool_you_kit_5", "you_kitten_brooding3", "unlawful_tokit1",
    } or set(block) - {"frequency", "cats", "relationships", "intro"}:
        return None
    from dialogue.voices import disposition, temperament, upbringing

    mood = disposition(speaker, listener)
    warm = mood in ("devoted", "close")
    cold = mood in ("guarded", "hostile")
    house = upbringing(speaker) == "kittypet"
    if key.startswith("warrior_"):
        if mood != "hostile":
            return None
        if listener.moons < 6:
            line = {
                "warrior_14": "[t_c turns away before you can get a word out.]",
                "warrior_15": "Go and find someone else to bother, y_c.",
                "warrior_16": "Get out from under my paws. Now.",
                "warrior_17": "Back to the nursery with you.",
                "warrior_18": "Whatever it is, the answer’s no.",
                "warrior_19": "You again? Where’s the cat who’s meant to be watching you?",
            }[key]
        elif key == "warrior_14":
            line = {"blunt": "What do you want?", "wry": "Oh, look. My day just got worse.",
                    "quiet": "[t_c gets up and moves to the other side of the clearing.]",
                    "plain": "I’ve got nothing to say to you."}[temperament(speaker)]
        elif key == "warrior_16":
            line = "I’d rather be shut in a carrier with a dog." if house else "I’d sooner spend the night in a fox’s den."
        else:
            return None
        return [line]
    if key == "brooding_like_6":
        return [
            "You’re going to laugh. I spent half a day hunting a bird once.",
            "Every time I crouched, down it came. Every time I jumped, up it went.",
            "[You ask which of them was hunting the other.]",
            "[For a moment, t_c says nothing.]",
            "Mouse-brain." if warm else "I walked right into that one.",
            "[A purr gives t_c away.]",
        ]
    if key == "brooding_nice_tokit01":
        return ["[You push a little flower toward t_c.]", "For me?",
                "You thought of me? Thank you, y_c." if warm else "Oh. Thank you, y_c.",
                "[t_c takes care not to crush a single petal.]"]
    if key == "brooding_kitten6":
        if cold:
            return ["Not now, y_c. And don’t follow me."]
        if warm:
            return ["My head’s pounding. Come curl up beside me?",
                    "If anyone asks, we’re both asleep."]
        return ["Could you play a little farther off? My head’s splitting."]
    if key == "brooding_kitten8":
        if cold:
            return ["I’m not playing. Take your moss-ball with you."]
        return ["I’m much too old for that.", "[The moss-ball rolls past. One paw shoots out.]",
                "Best of three?" if warm else "One game. Then I’ve got things to do."]
    if key == "cool_you_kit_5":
        if cold:
            return ["Hunting lessons? Ask your mentor when you get one."]
        if warm:
            return ["Show me that crouch again.", "Belly low. Good. Now what’s that tail doing?",
                    "I’m the mouse, remember. Don’t wave at me."]
        return ["Hunting already? Try creeping up on a leaf. Pick a slow one."]
    if key == "unlawful_tokit1":
        if cold:
            return ["Questions about the code? Go ask an elder."]
        return ["Suppose there’s a hungry kit across the border. Where would you put a mouse?",
                "Right under their nose, I hope." if warm else "Think about it."]
    if cold:
        return ["What do I think of the code? That’s my business."]
    if house:
        return ["My housefolk had a rule about the kitchen table.",
                "They also left fish on it. What would you have done?"]
    if warm:
        return ["Come closer. I’ll tell you a secret about rules.",
                "Even the cats who teach them have broken a few."]
    return ["Next time someone tells you there’s a rule, ask them why."]

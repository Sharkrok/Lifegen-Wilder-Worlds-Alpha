from collections import Counter
from copy import deepcopy
from functools import wraps
from hashlib import sha256
from html import escape

from dialogue.voices import confiding, disposition, upbringing, voice as traits

KEY = "ww_social_replies"
ACCEPTED = frozenset(
    {"accept_like", "accept_favourite", "accept_dislike", "accept_neutral"}
)
POSITIVE = frozenset({"accept_like", "accept_favourite"})
GRIEF = frozenset({"grief stricken", "heartbroken"})


GIFTS = (
    (
        "gift_liked:0",
        "How did you know? I keep stopping to look at these.",
        POSITIVE,
        {"thoughtful", "guarded", "forthright"},
        set(),
        0,
    ),
    (
        "gift_liked:1",
        "Here, help me tuck it in. A little higher. There!",
        POSITIVE,
        {"gentle", "bold"},
        {"not_wearing"},
        0,
    ),
    (
        "gift_liked:2",
        "Oh! I’ve wanted one of these for ages.",
        POSITIVE,
        {"hesitant", "bold", "gentle"},
        set(),
        0,
    ),
    (
        "gift_disliked:0",
        "I’ll keep it. You might have to tell me what you see in it, though.",
        {"accept_dislike"},
        {"gentle", "forthright"},
        set(),
        0,
    ),
    (
        "gift_disliked:1",
        "Hm. Give me a few days. Maybe it’ll grow on me.",
        {"accept_dislike"},
        {"thoughtful", "guarded"},
        set(),
        0,
    ),
    (
        "gift_disliked:2",
        "It’s a bit… well, could I come with you next time you go looking?",
        {"accept_dislike"},
        {"hesitant", "gentle"},
        {"not_hostile"},
        0,
    ),
    (
        "gift_duplicate:0",
        "Look, we match! Keep yours.",
        {"already_have"},
        {"bold", "gentle"},
        set(),
        0,
    ),
    (
        "gift_duplicate:1",
        "Good eye. I’ve got one just like it already.",
        {"already_have"},
        {"thoughtful", "guarded"},
        {"likes_item"},
        0,
    ),
    (
        "gift_duplicate:2",
        "I’ve got one. Here, take yours back before I get them muddled.",
        {"already_have"},
        {"hesitant", "forthright", "guarded", "thoughtful"},
        set(),
        0,
    ),
    (
        "gift_neutral:0",
        "Thanks. I know a good place to keep this.",
        {"accept_neutral"},
        {"gentle", "forthright"},
        set(),
        0,
    ),
    (
        "gift_neutral:1",
        "For me? Put it here where I can get a good look.",
        {"accept_neutral"},
        {"bold"},
        {"not_wearing"},
        0,
    ),
    (
        "gift_neutral:2",
        "Oh! Sorry, I was miles away. Thank you.",
        {"accept_neutral"},
        {"thoughtful", "guarded", "hesitant"},
        set(),
        0,
    ),
    (
        "gift_sick:0",
        "Just there by my nose, please. I can barely lift my head.",
        ACCEPTED,
        set(),
        {"sick", "resting", "not_wearing"},
        2,
    ),
    (
        "gift_sick:1",
        "Would you stay a little? It gets awfully quiet in here.",
        ACCEPTED,
        {"gentle", "hesitant", "bold"},
        {"sick"},
        2,
    ),
    (
        "gift_sick:2",
        "Let me sleep a bit. I’ll have a better look when I wake up.",
        ACCEPTED,
        set(),
        {"sick", "resting", "not_wearing"},
        2,
    ),
    (
        "gift_grieving:0",
        "I nearly turned around to show… Oh. Thank you.",
        ACCEPTED,
        {"gentle", "hesitant", "thoughtful"},
        {"grieving"},
        3,
    ),
    (
        "gift_grieving:1",
        "Could you leave it here? I’d like something to look at when I wake up.",
        ACCEPTED,
        set(),
        {"grieving", "not_wearing"},
        3,
    ),
    (
        "gift_grieving:2",
        "Will you sit with me? We don’t have to talk.",
        ACCEPTED,
        set(),
        {"grieving"},
        3,
    ),
    (
        "gift_shunned:0",
        "Are you sure? Look how they’re staring at us.",
        ACCEPTED,
        {"hesitant", "thoughtful", "gentle"},
        {"shunned"},
        3,
    ),
    (
        "gift_shunned:1",
        "Leave it there. Quick, before they start on you too.",
        ACCEPTED,
        {"guarded", "forthright"},
        {"shunned", "not_wearing"},
        3,
    ),
    (
        "gift_shunned:2",
        "You came all the way over here for me?",
        ACCEPTED,
        set(),
        {"shunned"},
        3,
    ),
    (
        "gift_injured:0",
        "Easy! That still hurts if you brush against it.",
        ACCEPTED,
        set(),
        {"sore_wound"},
        2,
    ),
    (
        "gift_injured:1",
        "A little closer, please. I can’t quite reach.",
        ACCEPTED,
        set(),
        {"injured", "resting", "not_wearing"},
        2,
    ),
    (
        "gift_injured:2",
        "Tell me where you got it. I’m sick of hearing about my own injuries.",
        ACCEPTED,
        set(),
        {"injured", "resting"},
        2,
    ),
    (
        "gift_target_kit:0",
        "Quick, help me hide it! I want to be the first one to show it off.",
        POSITIVE | {"accept_neutral"},
        set(),
        {"kit", "not_wearing"},
        1,
    ),
    (
        "gift_target_kit:1",
        "Let me see! Let me see! Where’d you find it?",
        POSITIVE,
        set(),
        {"kit"},
        1,
    ),
    (
        "gift_target_kit:2",
        "Can I keep it forever? Even when I’m a warrior?",
        POSITIVE | {"accept_neutral"},
        set(),
        {"kit"},
        1,
    ),
    (
        "gift_target_adolescent:0",
        "You remembered? I only said I liked it once.",
        POSITIVE | {"accept_neutral"},
        {"guarded", "hesitant", "thoughtful"},
        {"adolescent"},
        1,
    ),
    (
        "gift_target_adolescent:1",
        "I’ll try it on later. I’d hate to lose it in the brambles.",
        POSITIVE | {"accept_neutral"},
        set(),
        {"adolescent", "not_wearing"},
        1,
    ),
    (
        "gift_target_adolescent:2",
        "Wait till the others see what you brought me!",
        POSITIVE | {"accept_neutral"},
        {"thoughtful", "gentle", "hesitant"},
        {"adolescent"},
        1,
    ),
    (
        "gift_kit_duplicate:0",
        "I’ve got one too! You keep that one and we’ll match!",
        {"already_have"},
        set(),
        {"kit"},
        2,
    ),
    (
        "gift_kit_duplicate:1",
        "I’ve already got one. See? Where’s yours going to go?",
        {"already_have"},
        set(),
        {"kit"},
        2,
    ),
    (
        "gift_kit_duplicate:2",
        "That’s my favorite! I’ve got one too. Can we wear them together?",
        {"already_have"},
        set(),
        {"kit", "likes_item"},
        2,
    ),
    (
        "gift_adolescent_duplicate:0",
        "I’ve got one. Hang on, let me show you.",
        {"already_have"},
        set(),
        {"adolescent"},
        2,
    ),
    (
        "gift_adolescent_duplicate:1",
        "I like yours, but I’m keeping mine. You keep yours.",
        {"already_have"},
        set(),
        {"adolescent", "likes_item"},
        2,
    ),
    (
        "gift_adolescent_duplicate:2",
        "We’ve got the same taste. Look, I’ve got one too!",
        {"already_have"},
        set(),
        {"adolescent", "likes_item"},
        2,
    ),
)

BREAKUPS = {
    "gentle": {
        "peaceful": ("You’ve got a bit of moss on your ear. Sorry. Habit.", "Can I sit with you a little longer? Just until it gets dark."),
        "hard": ("Please don’t follow me. I don’t want you to see me cry.", "I’d still come running if you called. I wish I wouldn’t."),
    },
    "guarded": {
        "peaceful": ("I’d rather tell the others myself.", "If anyone asks why, let them ask me."),
        "hard": ("Don’t touch me.", "You can stop looking at me like that. I’m going."),
    },
    "bold": {
        "peaceful": ("Well, one of us had to say it.", "I thought I’d be the one to bolt. Look at me, still here."),
        "hard": ("Go on, then! What are you waiting for?", "You can tell the whole forest for all I care!"),
    },
    "thoughtful": {
        "peaceful": ("Funny. I thought saying it would be the hard part.", "When did we start running out of things to say?"),
        "hard": ("I had a whole speech ready. I can’t remember a word of it.", "I keep wondering when you knew. How long ago was it?"),
    },
    "hesitant": {
        "peaceful": ("Do we… do we say goodbye now?", "I’m going to miss you. Is it all right to say that?"),
        "hard": ("I can’t look at you yet. Please, just go.", "I thought… Never mind what I thought."),
    },
    "forthright": {
        "peaceful": ("It was good for a while, wasn’t it?", "I’m glad we talked. I’d have hated to hear it from another cat."),
        "hard": ("That’s enough. I’m going.", "Move. I want to go home."),
    },
}
BREAKUP_STORIES = {
    "chill_breakup": "{one} and {two} decide to stop being mates. They sit together a little longer before saying goodbye.",
    "lost_feelings": "{one} and {two} agree to stop being mates. That night they make separate nests.",
    "decided_to_be_friends": "{one} and {two} decide they’d rather be friends than mates.",
    "had_fight": "{one} and {two} have a blazing row. By the time they fall silent, they’re no longer mates.",
    "bad_breakup": "{one} and {two} are no longer mates. Neither can quite meet the other’s eyes.",
}
BORDER_STORIES = {
    "chill_breakup": "{one} and {two} touch noses at the border for the last time as mates.",
    "lost_feelings": "{one} and {two} agree to stop meeting as mates. They part at the border without setting a day to come back.",
    "decided_to_be_friends": "{one} and {two} part at the border as friends. They won’t be meeting as mates again.",
    "had_fight": "The quarrel between {one} and {two} can be heard on both sides of the border. They leave for their own camps, no longer mates.",
    "bad_breakup": "{one} and {two} meet at the border to end their mateship. This time neither looks back.",
}


def parting_words(one, two, reason, border):
    stance = disposition(one, two)
    style = voice(one)
    hard = reason in ("had_fight", "bad_breakup")
    origin = upbringing(one)
    if stance in ("hostile", "guarded"):
        if border:
            return ("boundary", ("Stay on your side. I’ll stay on mine.", "Don’t come looking for me at the border again."))
        if stance == "hostile":
            return ("hostile", ("Good. Now get out of my way.", "You can keep your nose out of my business from now on."))
        return ("guarded", ("I’ll tell the others what I want them to know.", "This stays between us. Agreed?"))
    if set(visible(one.illnesses)) & GRIEF:
        return ("grief", ("I’m so tired of saying goodbye.", "I thought I was done crying for a while."))
    if stance in ("close", "devoted") and confiding(one, two):
        if hard and getattr(one.relationships[two.ID], "romance", 0) >= 40:
            return ("hurt", ("I wish I could stop loving you as easily as that.", "I’m so angry with you. Why do I still want to bury my nose in your fur?"))
        if hard:
            return style + ":hard", BREAKUPS[style]["hard"]
        if border:
            return ("border", ("If I see you at a Gathering, can I still come and sit with you?", "I’ll miss that little chirp you make when you spot me."))
        if origin == "kittypet":
            return ("housefolk", ("I used to think I’d miss my Housefolk forever. Does this get easier too?", "When I left my house, I could still go and sit on the fence. Where do I go now?"))
        if origin in ("loner", "rogue"):
            return ("alone", ("I used to sleep anywhere I liked. Now I can’t think of one good spot without you.", "You’d think I’d be used to sleeping alone, wouldn’t you?"))
        if reason == "decided_to_be_friends":
            return ("friends", ("Save me a spot at the next Clan meeting?", "You’re still the first cat I want to tell when something funny happens."))
    mood = "hard" if hard else "peaceful"
    return style + ":" + mood, BREAKUPS[style][mood]


def voice(cat):
    tags = traits(str(cat.personality.trait))
    for name, wanted in (
        ("hesitant", {"shy", "insecure"}),
        ("gentle", {"gentle", "compassionate"}),
        ("guarded", {"reserved", "gloomy", "dark_minded"}),
        ("thoughtful", {"clever", "wise"}),
        ("bold", {"bold", "playful", "sociable"}),
    ):
        if tags & wanted:
            return name
    return "forthright"


def visible(rows):
    return {
        name: row
        for name, row in (rows or {}).items()
        if isinstance(row, dict) and row.get("revealed", True) is True
    }


def context(cat, giver, item, preferences, clusters):
    illnesses = visible(cat.illnesses)
    injuries = visible(cat.injuries)
    injuries = {
        n: r
        for n, r in injuries.items()
        if n not in {"pregnant", "recovering from birth"}
    }
    facts = set()
    if set(illnesses) & GRIEF:
        facts.add("grieving")
    if set(illnesses) - GRIEF:
        facts.add("sick")
    if injuries:
        facts.add("injured")
    if any("wound" in name or "bite" in name or "burn" in name for name in injuries):
        facts.add("sore_wound")
    if cat.not_working():
        facts.add("resting")
    if cat.status.is_shunned():
        facts.add("shunned")
    if cat.moons < 6:
        facts.add("kit")
    elif cat.moons < 12:
        facts.add("adolescent")
    if item not in cat.pelt.accessory:
        facts.add("not_wearing")
    relation = cat.relationships.get(giver.ID)
    if relation is None or relation.like > -30:
        facts.add("not_hostile")
    from .accessory_talk import preference

    if preference(str(cat.personality.trait), item, preferences, clusters) in ("like", "favourite"):
        facts.add("likes_item")
    return facts


def available(one, two):
    return one is not two and all(
        type(cat).all_cats.get(cat.ID) is cat
        and not cat.dead
        and not cat.faded
        and cat.moons >= 1
        for cat in (one, two)
    )


def choose(owner, other, action, options, game):

    beginning = owner.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        return None
    old = (beginning or {}).get(KEY, {"schema": 1, "pairs": {}})
    if (
        not isinstance(old, dict)
        or set(old) != {"schema", "pairs"}
        or type(old["schema"]) is not int
        or old["schema"] != 1
        or not isinstance(old["pairs"], dict)
    ):
        return None
    key = str(other.ID) + ":" + action
    recent = old["pairs"].get(key, [])
    if not isinstance(recent, list) or any(not isinstance(i, str) for i in recent):
        return None
    if not options:
        return None
    unused = [row for row in options if row[0] not in recent]
    if not unused:
        last = {identifier: i for i, identifier in enumerate(recent)}
        oldest = min(last[identifier] for identifier, _ in options)
        unused = [row for row in options if last[row[0]] == oldest]
    seed = repr((owner.ID, other.ID, action, game.clan.age, recent)).encode()
    result = unused[int.from_bytes(sha256(seed).digest()[:4], "big") % len(unused)]
    updated = deepcopy(old)
    updated["pairs"][key] = (recent + [result[0]])[-32:]
    if owner.history.beginning is None:
        owner.history.beginning = {}
    owner.history.beginning[KEY] = updated
    return result[1]


def personal_gift(receiver, giver, reaction, facts):
    stance = disposition(receiver, giver)
    if stance in ("hostile", "guarded"):
        if reaction == "already_have":
            return "wary_duplicate", ("I’ve got one. Keep it.", "Take it back. I’ve got my own.")
        if "kit" in facts:
            return "kit_wary", ("I’ll keep it. Don’t come any closer.", "It’s mine now. You can go.")
        if stance == "hostile":
            if reaction in POSITIVE:
                return "hostile_liked", ("I like it. I’m still angry with you.", "Fine, it’s pretty. You can go now.")
            return "hostile", ("I’ll take it. Now leave me alone.", "What do you want in return? Out with it.")
        if "not_wearing" in facts:
            return "wary", ("You can leave it there. What’s this about?", "All right. What do I owe you?")
        return "wary_liked", ("Well? Does it suit me?", "I’ll keep it. Thanks, I suppose.")
    if reaction not in POSITIVE or facts & {"kit", "sick", "injured", "grieving", "shunned"}:
        return None
    if stance not in ("close", "devoted"):
        return None
    origin = upbringing(receiver)
    if origin == "kittypet":
        return "housefolk", ("My Housefolk always picked things for me. You’re much better at it.", "My people used to bring me presents. Nothing that smelled this good, though.")
    if origin in ("rogue", "loner"):
        return "roamer", ("I used to keep little finds like this hidden. I’ll show you where.", "I’d have walked a long way for one of these. How far did you go?")
    if voice(receiver) in ("guarded", "hesitant"):
        return "quiet", ("You remembered. I didn’t think you’d heard me.", "Come closer. I’d rather thank you without the whole Clan watching.")
    return "fond", ("You know me too well. I love it!", "You knew I’d like it, didn’t you? Look at that grin.")


def install_gifts(owner, game, unique, preferences, clusters):
    if owner.__dict__.get("_ww_social_gifts", False):
        return
    from .accessory_talk import resolve_preferences

    resolve_preferences(preferences)
    native = owner.gift_acc

    @wraps(native)
    def gift(screen, *args, **kwargs):
        giver, receiver, item = (
            game.clan.your_cat,
            screen.selected_cat,
            screen.selected_accessory,
        )
        before = Counter(giver.pelt.inventory), Counter(receiver.pelt.inventory)
        result = native(screen, *args, **kwargs)
        import i18n

        if (
            i18n.config.get("locale") != "en"
            or not isinstance(result, tuple)
            or len(result) != 3
            or not available(giver, receiver)
        ):
            return result
        text, reaction, accessory = result
        if accessory != item or reaction in unique.get(item, {}):
            return result
        after = Counter(giver.pelt.inventory), Counter(receiver.pelt.inventory)
        transferred = (
            before[0][item] - after[0][item] == 1
            and after[1][item] - before[1][item] == 1
        )
        duplicate = (
            reaction == "already_have"
            and before[0][item] > 0
            and before[1][item] > 0
            and before == after
        )
        if not ((reaction in ACCEPTED and transferred) or duplicate):
            return result
        facts = context(receiver, giver, item, preferences, clusters)
        style = voice(receiver)
        eligible = [
            (identifier, line, priority)
            for identifier, line, reactions, styles, required, priority in GIFTS
            if reaction in reactions
            and (not styles or style in styles)
            and required <= facts
        ]
        priority = max((row[2] for row in eligible), default=-1)
        options = [(i, t) for i, t, p in eligible if p == priority]
        personal = personal_gift(receiver, giver, reaction, facts)
        if personal:
            key, lines = personal
            options = [(f"gift_{key}:{i}", t) for i, t in enumerate(lines)]
        line = choose(giver, receiver, "gift", options, game)
        return (escape(line), reaction, accessory) if line is not None else result

    owner.gift_acc = gift
    owner._ww_social_gifts = True


def breakup(game, one, two, reason, native_text):
    import i18n
    from .hearing_jurisdiction import current_group

    if (
        i18n.config.get("locale") != "en"
        or not available(one, two)
        or two.ID in one.mate
        or one.ID in two.mate
        or reason not in BREAKUP_STORIES
    ):
        return native_text
    home, away = current_group(one, game.clan), current_group(two, game.clan)
    border = home is not None and away is not None and home != away
    group, words = parting_words(one, two, reason, border)
    options = [(f"breakup:{group}:{i}", line) for i, line in enumerate(words)]
    line = choose(one, two, "breakup", options, game)
    story = (BORDER_STORIES if border else BREAKUP_STORIES)[reason]
    action = story.format(one=escape(str(one.name)), two=escape(str(two.name)))
    if line is None:
        return action
    verb = "snaps" if line.endswith("!") or group == "hostile" else "says"
    return f'{action}<br><br>{escape(str(one.name))} {verb}, “{escape(line)}”'

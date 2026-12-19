from collections import Counter
from copy import deepcopy
from functools import wraps
from hashlib import sha256
from html import escape

from dialogue.voices import voice as traits

KEY = "ww_social_replies"
ACCEPTED = frozenset(
    {"accept_like", "accept_favourite", "accept_dislike", "accept_neutral"}
)
POSITIVE = frozenset({"accept_like", "accept_favourite"})
GRIEF = frozenset({"grief stricken", "heartbroken"})


GIFTS = (
    (
        "gift_liked:0",
        "You chose something I like. That's a lovely gift.",
        POSITIVE,
        {"thoughtful", "guarded", "forthright"},
        set(),
        0,
    ),
    (
        "gift_liked:1",
        "This is lovely! Help me decide where to tuck it.",
        POSITIVE,
        {"gentle", "bold"},
        {"not_wearing"},
        0,
    ),
    (
        "gift_liked:2",
        "I wasn't expecting a gift. Now you've got me smiling.",
        POSITIVE,
        {"hesitant", "bold", "gentle"},
        set(),
        0,
    ),
    (
        "gift_disliked:0",
        "I'll keep it. We don't have to like exactly the same things.",
        {"accept_dislike"},
        {"gentle", "forthright"},
        set(),
        0,
    ),
    (
        "gift_disliked:1",
        "It isn't what I'd have chosen, but I'll find somewhere safe for it.",
        {"accept_dislike"},
        {"thoughtful", "guarded"},
        set(),
        0,
    ),
    (
        "gift_disliked:2",
        "Thank you. Perhaps next time we could look for something together.",
        {"accept_dislike"},
        {"hesitant", "gentle"},
        {"not_hostile"},
        0,
    ),
    (
        "gift_duplicate:0",
        "I already have one! Keep yours. We can each have one to wear.",
        {"already_have"},
        {"bold", "gentle"},
        set(),
        0,
    ),
    (
        "gift_duplicate:1",
        "I have one just like it. It's a good choice, but you should keep yours.",
        {"already_have"},
        {"thoughtful", "guarded"},
        {"likes_item"},
        0,
    ),
    (
        "gift_duplicate:2",
        "I already have one. Don't be embarrassed; you can keep yours.",
        {"already_have"},
        {"hesitant", "forthright", "guarded", "thoughtful"},
        set(),
        0,
    ),
    (
        "gift_neutral:0",
        "That's kind of you. I'll keep it somewhere it won't get trampled.",
        {"accept_neutral"},
        {"gentle", "forthright"},
        set(),
        0,
    ),
    (
        "gift_neutral:1",
        "For me? Set it here beside my paws. What made you choose it?",
        {"accept_neutral"},
        {"bold"},
        {"not_wearing"},
        0,
    ),
    (
        "gift_neutral:2",
        "Thank you. My thoughts wandered; give me a moment to appreciate this.",
        {"accept_neutral"},
        {"thoughtful", "guarded", "hesitant"},
        set(),
        0,
    ),
    (
        "gift_sick:0",
        "Could you set it beside my nest? I haven't much energy to fuss with it.",
        ACCEPTED,
        set(),
        {"sick", "resting", "not_wearing"},
        2,
    ),
    (
        "gift_sick:1",
        "Stay a little, if you're allowed. It's good to have some company.",
        ACCEPTED,
        {"gentle", "hesitant", "bold"},
        {"sick"},
        2,
    ),
    (
        "gift_sick:2",
        "I'll keep this safe until I'm well enough to wear it outside.",
        ACCEPTED,
        set(),
        {"sick", "resting", "not_wearing"},
        2,
    ),
    (
        "gift_grieving:0",
        "That was kind of you. I hadn't known how to ask for anything.",
        ACCEPTED,
        {"gentle", "hesitant", "thoughtful"},
        {"grieving"},
        3,
    ),
    (
        "gift_grieving:1",
        "Leave it here, please. I'm not cheerful, but I'd like to keep it.",
        ACCEPTED,
        set(),
        {"grieving", "not_wearing"},
        3,
    ),
    (
        "gift_grieving:2",
        "I keep thinking about who isn't here. Will you sit with me?",
        ACCEPTED,
        set(),
        {"grieving"},
        3,
    ),
    (
        "gift_shunned:0",
        "Are you sure you want the others to see? It matters that you came over.",
        ACCEPTED,
        {"hesitant", "thoughtful", "gentle"},
        {"shunned"},
        3,
    ),
    (
        "gift_shunned:1",
        "You can set it here. It's good to be approached without an accusation.",
        ACCEPTED,
        {"guarded", "forthright"},
        {"shunned", "not_wearing"},
        3,
    ),
    (
        "gift_shunned:2",
        "I won't make a grand show of thanks. You thought of me, and that matters.",
        ACCEPTED,
        set(),
        {"shunned"},
        3,
    ),
    (
        "gift_injured:0",
        "Mind that sore patch when you come close. I don't want to yelp in your ear.",
        ACCEPTED,
        set(),
        {"sore_wound"},
        2,
    ),
    (
        "gift_injured:1",
        "Could you set it within reach? I'd rather not strain anything.",
        ACCEPTED,
        set(),
        {"injured", "resting", "not_wearing"},
        2,
    ),
    (
        "gift_injured:2",
        "You've made resting less dull. Tell me where you found it.",
        ACCEPTED,
        set(),
        {"injured", "resting"},
        2,
    ),
    (
        "gift_target_kit:0",
        "For me? I'll keep it safe before someone tries to play with it!",
        POSITIVE | {"accept_neutral"},
        set(),
        {"kit", "not_wearing"},
        1,
    ),
    (
        "gift_target_kit:1",
        "Let me look! I like it from this side. Where did you find it?",
        POSITIVE,
        set(),
        {"kit"},
        1,
    ),
    (
        "gift_target_kit:2",
        "A gift for me! I'll think of something nice to show you in return.",
        POSITIVE | {"accept_neutral"},
        set(),
        {"kit"},
        1,
    ),
    (
        "gift_target_adolescent:0",
        "Thank you. I noticed you chose it for me, even if I don't show it.",
        POSITIVE | {"accept_neutral"},
        {"guarded", "hesitant", "thoughtful"},
        {"adolescent"},
        1,
    ),
    (
        "gift_target_adolescent:1",
        "I'll keep it safe until I decide where to wear it.",
        POSITIVE | {"accept_neutral"},
        set(),
        {"adolescent", "not_wearing"},
        1,
    ),
    (
        "gift_target_adolescent:2",
        "That was thoughtful. I've been so busy thinking about what comes next.",
        POSITIVE | {"accept_neutral"},
        {"thoughtful", "gentle", "hesitant"},
        {"adolescent"},
        1,
    ),
    (
        "gift_kit_duplicate:0",
        "Look! I have one just like it. Keep yours, and we can both have one!",
        {"already_have"},
        set(),
        {"kit"},
        2,
    ),
    (
        "gift_kit_duplicate:1",
        "I've got one already. Don't put yours away; you should keep it!",
        {"already_have"},
        set(),
        {"kit"},
        2,
    ),
    (
        "gift_kit_duplicate:2",
        "We chose the same thing! I like mine, so you should keep yours.",
        {"already_have"},
        set(),
        {"kit", "likes_item"},
        2,
    ),
    (
        "gift_adolescent_duplicate:0",
        "I have one already. Keep yours; we can both have one.",
        {"already_have"},
        set(),
        {"adolescent"},
        2,
    ),
    (
        "gift_adolescent_duplicate:1",
        "I have one too. Yours is nice, but I don't need to take it from you.",
        {"already_have"},
        set(),
        {"adolescent", "likes_item"},
        2,
    ),
    (
        "gift_adolescent_duplicate:2",
        "That's the sort of thing I like, but I have one already. Keep yours.",
        {"already_have"},
        set(),
        {"adolescent", "likes_item"},
        2,
    ),
)

BREAKUPS = {
    "gentle": {
        "peaceful": (
            "I don't want to pretend this doesn't hurt. I hope we can be kind to each other.",
            "What we call each other has changed. We can give ourselves time with that.",
        ),
        "hard": (
            "I don't want to say something cruel. I need some quiet before we speak again.",
            "We're no longer mates. I'd like a little time to catch my breath.",
        ),
    },
    "guarded": {
        "peaceful": (
            "We're agreed, then. Give me some space while I get used to it.",
            "We don't need an audience for this. I'd rather leave it here.",
        ),
        "hard": (
            "I've heard enough for now. Leave me some space.",
            "We're no longer mates. I don't want to discuss this any more today.",
        ),
    },
    "bold": {
        "peaceful": (
            "All right. We're no longer mates. Let's give each other room to start again.",
            "We've said it aloud. I need time to get used to how that feels.",
        ),
        "hard": (
            "Enough. I don't want to keep arguing after it's over.",
            "We're done talking for now. I'm too worked up to say anything useful.",
        ),
    },
    "thoughtful": {
        "peaceful": (
            "Calling ourselves mates won't change what's happened. I need time to think.",
            "We can let this end without pretending it never mattered.",
        ),
        "hard": (
            "Another argument won't help me understand this. I need time on my own.",
            "There's more I want to say, but I should think before I say it.",
        ),
    },
    "hesitant": {
        "peaceful": (
            "I heard you. I think I need a quiet moment before I say anything else.",
            "I don't quite know what to do now. Could I have some time?",
        ),
        "hard": (
            "I... can't keep talking about this right now. Please give me some space.",
            "This is hard enough. I don't want us to have another argument.",
        ),
    },
    "forthright": {
        "peaceful": (
            "We're no longer mates. I want to be clear, even though it's hard to say.",
            "That's where we stand. We can give each other some room now.",
        ),
        "hard": (
            "I'm not going to keep arguing. Leave it there for now.",
            "We're no longer mates. I need some space before we talk again.",
        ),
    },
}
GRIEVING_BREAKUPS = (
    "I've been carrying a lot. I need time with this ending too.",
    "This is another kind of loss. Please don't ask me to turn it into an argument.",
    "We can let this end without pretending it meant nothing.",
)
ARGUMENT_LINES = frozenset(
    {("bold", 0), ("thoughtful", 0), ("hesitant", 1), ("forthright", 0)}
)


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
    if item in preferences.get("favourites", {}).get(
        str(cat.personality.trait), ()
    ) or any(
        item in preferences.get(c, {}).get("like", ())
        for c in clusters(str(cat.personality.trait))
        if c
    ):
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


def install_gifts(owner, game, unique, preferences, clusters):
    if owner.__dict__.get("_ww_social_gifts", False):
        return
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
        line = choose(
            giver,
            receiver,
            "gift",
            [(i, t) for i, t, p in eligible if p == priority],
            game,
        )
        return (escape(line), reaction, accessory) if line is not None else result

    owner.gift_acc = gift
    owner._ww_social_gifts = True


def breakup(game, one, two, reason, native_text):
    import i18n

    if (
        i18n.config.get("locale") != "en"
        or not available(one, two)
        or two.ID in one.mate
        or one.ID in two.mate
        or reason
        not in {
            "chill_breakup",
            "lost_feelings",
            "decided_to_be_friends",
            "had_fight",
            "bad_breakup",
        }
    ):
        return native_text
    style = voice(one)
    mood = "hard" if reason in {"had_fight", "bad_breakup"} else "peaceful"
    options = [
        (f"breakup:{style}:{mood}:{i}", text)
        for i, text in enumerate(BREAKUPS[style][mood])
        if mood != "hard" or reason == "had_fight" or (style, i) not in ARGUMENT_LINES
    ]
    if set(visible(one.illnesses)) & GRIEF:
        options = [
            (f"breakup_grieving:{i}", text) for i, text in enumerate(GRIEVING_BREAKUPS)
        ]
    line = choose(one, two, "breakup", options, game)
    return (
        native_text + "<br><br>" + escape(str(one.name)) + ": " + escape(line)
        if line is not None
        else native_text
    )

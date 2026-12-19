from copy import deepcopy
from contextvars import ContextVar
from functools import wraps
from hashlib import sha256
from html import escape

from .hearing_jurisdiction import current_group

KEY = "ww_mediation_replies"
FIELDS = ("like", "trust", "comfort", "respect", "romance")
_effects = ContextVar("ww_native_mediation_replies", default=None)
REPLIES = {
    "gentle": {
        "improved": (
            "I'm glad we had the chance to talk. I want us to get along.",
            "It feels good to hear each other out. Thank you for helping us talk.",
        ),
        "worsened": (
            "That left me feeling worse. I need a quiet moment before we try again.",
            "I don't want to say something hurtful. Can we leave this for a while?",
        ),
        "mixed": (
            "Some of that helped. I still need to think about the rest.",
            "I'm glad we talked, though some of it was hard to hear.",
        ),
        "unchanged": (
            "Thank you for making room for both of us to speak.",
            "I'd like a little time to think about what we said.",
        ),
    },
    "guarded": {
        "improved": (
            "I can listen to that. Give me a little time to think it over.",
            "That helped me understand them a little better. I'll think on it.",
        ),
        "worsened": (
            "I've heard enough for now. Let me decide what to do with it.",
            "That has given me more reason to be careful. I'd rather stop here.",
        ),
        "mixed": (
            "I see a little more of their side. I'm keeping some doubts to myself.",
            "Some of that was useful. I still have my reservations.",
        ),
        "unchanged": (
            "I'll keep my own counsel for now.",
            "I've listened. I need some space to think.",
        ),
    },
    "bold": {
        "improved": (
            "Good. Let's keep talking to each other like that.",
            "That was worth saying! I feel better about this now.",
        ),
        "worsened": (
            "That didn't help. I need a break from this conversation.",
            "Enough for now. I'm getting more worked up, and I know it.",
        ),
        "mixed": (
            "We made some progress. There are still things I want to say.",
            "Some of that helped. The rest will have to wait until I've thought it over.",
        ),
        "unchanged": (
            "We've had our say. Let's leave it there for now.",
            "All right, I've listened. I want some time to think before we try again.",
        ),
    },
    "thoughtful": {
        "improved": (
            "I can see their point more clearly now. That was useful.",
            "I understand a little more than I did before we talked.",
        ),
        "worsened": (
            "I have more doubts now. I'd like some time to sort them out.",
            "That has made this harder for me. I want to consider why.",
        ),
        "mixed": (
            "I understand some parts better now. Others have given me more to consider.",
            "There was something useful in that. I need time to work through the rest.",
        ),
        "unchanged": (
            "I want to think about what I heard before I add anything else.",
            "I'll consider what we said. I don't have more to add just yet.",
        ),
    },
    "hesitant": {
        "improved": (
            "I think that helped. It was easier once I started speaking.",
            "I'm glad I said something. I feel a little better now.",
        ),
        "worsened": (
            "I don't feel any better about this. Can we stop for a while?",
            "I think I need a moment on my own. That was harder than I expected.",
        ),
        "mixed": (
            "I'm glad we talked, though I'm still uncertain about some of it.",
            "Some of that made sense to me. I need to think about the rest.",
        ),
        "unchanged": (
            "Could I have a little time to think? I don't have another answer yet.",
            "I heard what was said. I'd like a moment before I say anything else.",
        ),
    },
    "forthright": {
        "improved": (
            "That helped. I can be clearer with them from here.",
            "I'm glad we said it aloud. I feel better about where we stand.",
        ),
        "worsened": (
            "I'm less willing to hear them out right now. Leave it there.",
            "That has made things worse for me. I want to stop here.",
        ),
        "mixed": (
            "Some of that helped, and some of it didn't. I need time to think.",
            "I understand more of their side now. I still have things to work out.",
        ),
        "unchanged": (
            "I've said what I wanted to say. That's enough for now.",
            "I've heard them out. I'll decide what to do with it in my own time.",
        ),
    },
}


def voice(cat):
    from dialogue.voices import voice as traits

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


def feelings(cat, other):
    relation = cat.relationships.get(other.ID)
    return (
        tuple(getattr(relation, field) for field in FIELDS)
        if relation is not None
        else None
    )


def observe(actor, field):

    context = _effects.get()
    if context is None or field not in FIELDS:
        return
    pair = (
        getattr(getattr(actor, "cat_from", None), "ID", None),
        getattr(getattr(actor, "cat_to", None), "ID", None),
    )
    if pair in context["pairs"] and pair not in context["before"]:
        context["before"][pair] = tuple(getattr(actor, name) for name in FIELDS)


def outcome(before, after):
    if before is None or after is None:
        return "unchanged"
    changes = [new - old for old, new in zip(before, after, strict=True)]
    positive, negative = (
        any(value > 0 for value in changes),
        any(value < 0 for value in changes),
    )
    return (
        "mixed"
        if positive and negative
        else "improved"
        if positive
        else "worsened"
        if negative
        else "unchanged"
    )


def reply(cat, other, action, result, game):

    beginning = cat.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        return None
    state = (beginning or {}).get(KEY, {"schema": 1, "pairs": {}})
    if (
        not isinstance(state, dict)
        or set(state) != {"schema", "pairs"}
        or type(state["schema"]) is not int
        or state["schema"] != 1
        or not isinstance(state["pairs"], dict)
    ):
        return None
    pair = other.ID + ":" + action
    recent = state["pairs"].get(pair, [])
    if not isinstance(recent, list) or any(
        not isinstance(item, str) for item in recent
    ):
        return None
    style = voice(cat)
    options = [
        (style + ":" + result + ":" + str(i), text)
        for i, text in enumerate(REPLIES[style][result])
    ]
    unused = [item for item in options if item[0] not in recent]
    if not unused:
        last = {identifier: i for i, identifier in enumerate(recent)}
        oldest = min(last[identifier] for identifier, _ in options)
        unused = [item for item in options if last[item[0]] == oldest]
    seed = repr((cat.ID, other.ID, action, result, game.clan.age, recent)).encode()
    chosen = unused[int.from_bytes(sha256(seed).digest()[:4], "big") % len(unused)]
    updated = deepcopy(state)
    updated["pairs"][pair] = (recent + [chosen[0]])[-32:]
    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[KEY] = updated
    return chosen[1]


def install(owner, game):
    if owner.__dict__.get("_ww_mediation_replies", False):
        return
    native = owner.mediate_relationship

    @wraps(native)
    def mediate(mediator, one, two, allow_romantic, sabotage=False):
        before = (feelings(one, two), feelings(two, one))
        observed = {"pairs": {(one.ID, two.ID), (two.ID, one.ID)}, "before": {}}
        token = _effects.set(observed)
        try:
            result = native(mediator, one, two, allow_romantic, sabotage)
        finally:
            _effects.reset(token)
        if not isinstance(result, str) or not result.strip():
            return result
        import i18n

        if i18n.config.get("locale") != "en":
            return result
        group = current_group(game.clan.your_cat, game.clan)
        people = mediator, one, two
        if (
            group is None
            or len({cat.ID for cat in people}) != 3
            or any(
                owner.all_cats.get(cat.ID) is not cat
                or cat.moons < 6
                or current_group(cat, game.clan) != group
                for cat in people
            )
        ):
            return result

        action = "sabotage" if sabotage else "mediation"
        lines = []
        for index, (cat, other) in enumerate(((one, two), (two, one))):
            start = observed["before"].get((cat.ID, other.ID), before[index])
            line = reply(cat, other, action, outcome(start, feelings(cat, other)), game)
            if line is not None:
                lines.append(escape(str(cat.name)) + ": " + escape(line))
        return result + ("<br><br>" + "<br>".join(lines) if lines else "")

    owner.mediate_relationship = staticmethod(mediate)
    owner._ww_mediation_replies = True

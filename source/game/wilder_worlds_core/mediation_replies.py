from copy import deepcopy
from contextvars import ContextVar
from functools import wraps
from hashlib import sha256
from html import escape

from .hearing_jurisdiction import current_group

KEY = "ww_mediation_replies"
FIELDS = ("like", "trust", "comfort", "respect", "romance")
_effects = ContextVar("ww_native_mediation_replies", default=None)
REPLIES = {'gentle': {'improved': ('Will you stay a little longer? There’s room beside me.',
                         'I’m glad you came. I wasn’t sure you would.'),
            'worsened': ('Please. If we go on like this, one of us is going to say something awful.',
                         'I think I’d better go before my claws come out.'),
            'mixed': ('You meant well. I wish you’d asked me first.',
                      'That part I understand. The rest still stings.'),
            'unchanged': ('Could we sit quietly for a bit?', 'I’ve heard you. Let me sleep on it.')},
 'guarded': {'improved': ('I didn’t think you’d listen. You did.',
                          'All right. I can meet you halfway.'),
             'worsened': ('Out of my way.', 'I’ve heard quite enough.'),
             'mixed': ('I believe you. I’m still angry.', 'You can sit there. Give me a little room.'),
             'unchanged': ('I said I’d listen. I listened.', 'Are we done?')},
 'bold': {'improved': ('Come on, then. Race you to the fresh-kill pile!',
                       'There! Why couldn’t we have said that in the first place?'),
          'worsened': ('You can finish that thought without me!',
                       'One more word and I’ll forget we’re meant to be making peace.'),
          'mixed': ('Fine, you’ve got a point. One.',
                    'All right, I laughed. I’m still cross with you.'),
          'unchanged': ('Well? I’ve got nothing else to say.', 'My paws are itching. I need a walk.')},
 'thoughtful': {'improved': ('Oh. I hadn’t thought of it that way.',
                             'I should’ve asked you myself. I’m glad I did.'),
                'worsened': ('Every time I ask, the story changes.',
                             'I think I liked it better when I didn’t know.'),
                'mixed': ('I can see why you did it. Would you do it again?',
                          'That explains a lot. I wish it explained all of it.'),
                'unchanged': ('Give me until morning. I want to think.',
                              'Wait. Let me go over that again.')},
 'hesitant': {'improved': ('I… think I’d like that.', 'Would you mind if I sat a little closer?'),
              'worsened': ('I want to go back to my nest.', 'I can’t do this. Please let me past.'),
              'mixed': ('I’m glad you said it. I just… need a little time.',
                        'I thought I’d feel better once I knew.'),
              'unchanged': ('I don’t know what to say yet.', 'Can we try again when it’s quieter?')},
 'forthright': {'improved': ('Good. Now look me in the eye and tell me the rest.',
                             'I can live with that. Can you?'),
                'worsened': ('We’re done here.', 'I’d sooner share a nest with a fox.'),
                'mixed': ('Fair enough. I still don’t like it.',
                          'I heard you. That doesn’t make it all right.'),
                'unchanged': ('My answer’s the same.', 'I’ve said my piece. Your turn.')}}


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


def willingness(cat, other, mediator):
    from dialogue.voices import disposition

    guide = disposition(cat, mediator)
    bond = disposition(cat, other)
    if guide == "hostile":
        return False, "You? You’re the last cat I’d tell."
    if guide == "guarded":
        return False, "How do I know the whole camp won’t hear about it by sunhigh?"
    if bond == "hostile" and guide not in ("close", "devoted", "respectful"):
        return False, f"I won’t sit down with {other.name}. Don’t ask me again."
    if bond == "guarded" and guide == "neutral" and voice(cat) in ("hesitant", "guarded"):
        return False, "I don’t know you well enough to talk about this."
    if bond in ("guarded", "hostile"):
        return True, "For your sake, I’ll listen. That’s all I can promise."
    if bond in ("devoted", "close"):
        return True, f"Of course. I’d hate to lose {other.name} over this."
    return True, "All right. I can stay a little while."


def invitation(mediator, one, two):
    answers = [(cat, *willingness(cat, other, mediator)) for cat, other in ((one, two), (two, one))]
    if all(ready for _, ready, _ in answers):
        return None
    return "<br>".join(
        f"{escape(str(cat.name))} {'nods' if ready else 'turns away'}. “{escape(words)}”"
        for cat, ready, words in answers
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
    from dialogue.voices import disposition, upbringing

    bond = disposition(cat, other)
    if bond in ("hostile", "guarded"):
        lines = {
            "improved": ("I’ll hear you out. From over here.", "Fine. A truce until morning."),
            "worsened": ("Keep your claws and your stories to yourself.", "Don’t follow me."),
            "mixed": ("Maybe you meant it. I’m still keeping my distance.", "A truce? I’ll think about it."),
            "unchanged": ("I’m going. Stay where you are.", "I’m no fonder of you than I was before."),
        }
        options = [("wary:" + result + str(n), line) for n, line in enumerate(lines[result])]
    elif bond in ("close", "devoted") and result in ("worsened", "mixed"):
        options = [("hurt:0", "I’d have let it go if it’d been anyone else. But you?"),
                   ("hurt:1", "I still want you beside me. Just… give me a little while.")]
    elif upbringing(cat) == "kittypet" and result == "improved":
        options.insert(0, ("house:0", "My housefolk used to put our bowls side by side after a scrap. Share a mouse?"))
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
        player = getattr(game.clan, "your_cat", None)
        present = any(player is cat for cat in (mediator, one, two))
        if not present:
            return native(mediator, one, two, allow_romantic, sabotage)
        import i18n

        if i18n.config.get("locale") != "en":
            return native(mediator, one, two, allow_romantic, sabotage)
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
            return native(mediator, one, two, allow_romantic, sabotage)

        if mediator is player and not sabotage:
            if declined := invitation(mediator, one, two):
                return declined
        before = (feelings(one, two), feelings(two, one))
        observed = {"pairs": {(one.ID, two.ID), (two.ID, one.ID)}, "before": {}}
        token = _effects.set(observed)
        try:
            result = native(mediator, one, two, allow_romantic, sabotage)
        finally:
            _effects.reset(token)
        if not isinstance(result, str) or not result.strip():
            return result

        action = "sabotage" if sabotage else "mediation"
        lines = []
        for index, (cat, other) in enumerate(((one, two), (two, one))):
            if player is cat:
                continue
            start = observed["before"].get((cat.ID, other.ID), before[index])
            line = reply(cat, other, action, outcome(start, feelings(cat, other)), game)
            if line is not None:
                lines.append(escape(str(cat.name)) + ": " + escape(line))
        return result + ("<br><br>" + "<br>".join(lines) if lines else "")

    owner.mediate_relationship = staticmethod(mediate)
    owner._ww_mediation_replies = True

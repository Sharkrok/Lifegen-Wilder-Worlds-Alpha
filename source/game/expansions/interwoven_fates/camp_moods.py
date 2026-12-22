"""Short, private check-ins during ordinary camp conversations."""

from hashlib import sha256

from wilder_worlds_core import death_episodes, death_knowledge
from wilder_worlds_core.affectionate_gifts import public_parents
from wilder_worlds_core.clan_cases import trusted
from wilder_worlds_core.clan_stories import _hurt
from wilder_worlds_core.hearing_jurisdiction import current_group, shunned
from wilder_worlds_core.recovery_moments import contagious, present
from wilder_worlds_core.remembrance import tick
from wilder_worlds_core.services import history_beginning, register_optional_callbacks
from wilder_worlds_core.social_news_ui import META, choice
from wilder_worlds_core.talk_facts import GRIEF, visible

KEY = "ww_camp_check_in"
LATER = "Could we talk another time?"
REPLIES = {
    "grief": (
        "I still turn to tell them things. This morning I did it twice. "
        "I'm glad you came to sit with me.",
        "I miss them. Some days I can talk about it. Today I'd rather just sit here with you.",
    ),
    "worry": (
        "I keep going back to the nursery to check on my little one. "
        "Think you could sit with me for a bit?",
        "It's my kit. I know I ought to let them rest, but every time I leave the nest "
        "I want to go right back.",
    ),
    "lonely": (
        "It's the silence at mealtimes. I hadn't realized how much I'd miss the chatter.",
        "I saved you a spot beside me. I wasn't sure you'd want it.",
    ),
    "discouraged": (
        "I know what I should've done in training. It came to me the moment we finished.",
        "Do you ever get something wrong in practice and spend the whole walk home "
        "wishing you could try again?",
    ),
    "proud": (
        "I got it right in training! I've been waiting to tell you.",
        "I keep thinking about training. If we went back out now, I bet I could do it again!",
    ),
}


def reason(cat, player, owner, game, now, group):
    grief = visible(cat.illnesses).get("grief stricken")
    if grief is not None:
        ident = grief.get("grief_cat")
        loss = owner.all_cats.get(ident) if isinstance(ident, str) else None
        if loss is not None and death_episodes.matches(cat, loss):
            episode = death_episodes.token(loss)
            if all(death_knowledge.known_episode(c, loss, episode, game) for c in (cat, player)):
                return "grief", episode
        return None

    # Use only the existing family index. Building one here would walk the roster.
    for ident in getattr(getattr(cat, "inheritance", None), "kits", {}) or ():
        kit = owner.all_cats.get(ident)
        if (kit is not None and 0 <= kit.moons < 6 and present(kit, owner, game)
                and current_group(kit, game.clan) == group and cat.ID in public_parents(kit)
                and (set(visible(kit.illnesses)) - GRIEF
                     or set(visible(kit.injuries)) - {"pregnant", "recovering from birth"})):
            return "worry", kit.ID

    if shunned(cat, group):
        return "lonely", group

    lesson = (cat.history.beginning or {}).get("training_hollow")
    if isinstance(lesson, dict):
        when = lesson.get("week_tick")
        passed = lesson.get("exercise_success")
        if (type(when) is int and 0 <= when <= now <= when + 1
                and type(passed) is bool and cat.mentor and cat.mentor == lesson.get("mentor")):
            return ("proud" if passed else "discouraged"), (when, cat.mentor)
    return None


def moment(cat, player, owner, game):
    if player is not game.clan.your_cat or cat is player or min(cat.moons, player.moons) < 6:
        return None
    group = current_group(player, game.clan)
    if group is None or current_group(cat, game.clan) != group:
        return None
    if any(not present(c, owner, game) or (c.illnesses and contagious(c)) for c in (cat, player)):
        return None
    now = tick(game)
    hurt = _hurt(player, cat)
    if hurt and hurt["group"] == group and not hurt.get("answered"):
        return None
    previous = (cat.history.beginning or {}).get(KEY)
    if previous is not None:
        if not isinstance(previous, dict) or type(previous.get("week")) is not int:
            return None
        if previous["week"] >= now:
            return None
    source = reason(cat, player, owner, game, now, group)
    if not source:
        return None
    fingerprint = sha256(repr((group, cat.ID, source)).encode()).hexdigest()
    if previous and previous.get("source") == fingerprint and now - previous["week"] < 4:
        return None
    ticket = sha256(repr((fingerprint, player.ID, now)).encode()).hexdigest()
    return source[0], fingerprint, ticket, now


def offer(cat, player, owner, game):
    current = moment(cat, player, owner, game)
    if current:
        return current[2]


def open_topic(cat, player, owner, game, expected):
    current = moment(cat, player, owner, game)
    if not current or current[2] != expected:
        return dict(block={META: {}, "intro": [LATER]}, actors=[])
    cue = (
        "[There's a spring in every step. A purr slips out mid-greeting.]"
        if current[0] == "proud" else
        "[A greeting trails off. One paw draws a little circle in the dirt.]"
    )
    return dict(block={
        META: {"mood": expected},
        "intro": [cue],
        "intro_choices": {
            "ask": choice("What's on your mind?", "ask"),
            "space": choice("Give them some space.", "space"),
        },
        "ask": [LATER],
        "space": [LATER],
    }, actors=[])


def answer(cat, player, owner, game, expected, action):
    current = moment(cat, player, owner, game)
    if not current or current[2] != expected or action not in ("ask", "space"):
        return None
    mood, source, ticket, now = current
    close = trusted(cat, player)
    shared = action == "ask" and close
    if shared:
        line = REPLIES[mood][int(ticket[-1], 16) % 2]
    elif action == "space":
        line = "[You brush shoulders in passing and carry on.]" if close else "[You leave them to it.]"
    elif mood == "proud":
        line = "Oh, just a good day. See you around!"
    else:
        line = "I'd rather keep it to myself for now."

    row = dict(week=now, listener=player.ID, source=source, action=action, shared=shared)
    if shared:
        from wilder_worlds_core.leadership_journey import change

        row["effect"] = change(cat, player, (("comfort", 1),), f"{player.name} stopped to listen.")
    history_beginning(cat)[KEY] = row
    return line


def register(game):
    register_optional_callbacks(game, {
        "native.social.mood.offer": lambda cat, player: offer(cat, player, type(cat), game),
        "native.social.mood.open": lambda cat, player, ticket: open_topic(
            cat, player, type(cat), game, ticket
        ),
        "native.social.mood.act": lambda cat, player, ticket, action: answer(
            cat, player, type(cat), game, ticket, action
        ),
    })

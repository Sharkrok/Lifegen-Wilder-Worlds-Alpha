from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from functools import wraps

_DRAW = ContextVar("ww_mentor_menu_read", default=None)
PRACTICE = (
    "demo",
    "attempt",
    "trust_waited_retry",
    "trust_advice",
    "trust_own_way",
    "trust_lost_scent",
    "climb",
    "trail",
    "worry",
    "worry_demo",
)
DISCUSSION = (
    "apology",
    "forgive",
    "hear_only",
    "not_ready",
    "trust_why",
    "trust_confidence",
    "trust_privacy",
    "trust_sharing",
    "den_talk",
    "boundary",
    "break",
    "leave",
)
PAUSE = (
    "apology",
    "trust_morning_reset",
    "boundary",
    "break",
    "leave",
    "return",
    "den_talk",
)
TEACHER = {
    "attempt": "Let your apprentice try",
    "demo": "Demonstrate the turn",
    "trust_waited_retry": "Let the learner finish their turn",
    "trust_own_error": "Acknowledge your demonstration error",
    "trust_morning_reset": "Arrange a later conversation",
}
PUPIL = {
    "trust_why": "Ask why the turn matters",
    "trust_lost_scent": "Practise following a scent",
    "hunt_plan": "Ask to hunt with your mentor",
    "patrol_audience": "Ask to train with other cats",
    "trust_dusk_walk": "Walk back with your mentor",
    "trust_morning_reset": "Ask to talk about this later",
}


def _same(frame, host, game):
    return frame["host"] is host and frame["game"] is game


def _current(frame):
    host, game = frame["host"], frame["game"]
    if (
        game.clan is not frame["clan"]
        or game.clan.your_cat is not frame["player"]
        or tuple(host.social.clock(game)) != frame["clock"]
        or host.social.state(game) is not frame["journal"]
        or frame["journal"].extra.get(host.KEY) is not frame["source"]
    ):
        raise ValueError(
            "The lesson changed while its choices were being shown. Reopen the conversation."
        )


@contextmanager
def rendering(host, game):

    outer = _DRAW.get()
    if outer is not None and _same(outer, host, game):
        _current(outer)
        yield
        return
    journal = host.social.state(game)
    source = journal.extra.get(host.KEY)
    frame = dict(
        host=host,
        game=game,
        clan=game.clan,
        player=game.clan.your_cat,
        journal=journal,
        source=source,
        before=deepcopy(source),
        clock=tuple(host.social.clock(game)),
        value=host._ww_menu_original_data(game),
    )
    token = _DRAW.set(frame)
    try:
        yield
        _current(frame)
        if journal.extra.get(host.KEY) != frame["before"]:
            raise ValueError(
                "The lesson changed while its choices were being shown. Reopen the conversation."
            )
    finally:
        _DRAW.reset(token)


def install(host):
    if hasattr(host, "_ww_menu_original_data"):
        return
    original = host.data

    @wraps(original)
    def data(game):
        frame = _DRAW.get()
        if frame is not None and _same(frame, host, game):
            _current(frame)
            return frame["value"]
        return original(game)

    host._ww_menu_original_data = original
    host.data = data


def choices(host, game, teacher, pupil, session, offered):

    if session.get("phase") == "awaiting_reply":
        order = host.REPLIES
    elif session.get("ww_discussion_only"):
        order = DISCUSSION
    elif session.get("phase") in ("boundary", "leaving", "heard"):
        order = PAUSE
    else:
        order = PRACTICE
    priority = {key: index for index, key in enumerate(order)}
    labels = TEACHER if game.clan.your_cat is teacher else PUPIL
    available = []
    for index, (command, label) in enumerate(offered):
        if host.action_reason(game, teacher, pupil, session, command):
            continue
        available.append(
            (
                priority.get(command, len(priority)),
                index,
                command,
                labels.get(command, label),
            )
        )
    available.sort(key=lambda row: row[:2])
    return [(command, label) for _, _, command, label in available]


def hint(session):
    if session.get("ww_discussion_only"):
        return "Discuss the earlier lesson. Arrange physical practice separately."
    if session.get("phase") == "awaiting_reply":
        return "Choose a response to the apology. Forgiveness is optional."
    if session.get("phase") in ("boundary", "leaving", "heard"):
        return "Further practice is paused. Discuss what happened or end the lesson."
    if session.get("attempts", 0) >= 3:
        return "Three turns are finished. You can talk or end the lesson."
    if not session.get("demos"):
        return "Watch or give a demonstration before attempting the turn."
    return "Choices follow this lesson’s events. End it to receive practice progress."

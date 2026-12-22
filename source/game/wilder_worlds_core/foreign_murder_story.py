from contextvars import ContextVar
from copy import deepcopy
from functools import wraps
from html import escape, unescape

from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .leader_lives import counter

_CURRENT = ContextVar("ww_foreign_murder_story", default=None)
LEDGER = "ww_foreign_murder_accounts"


def label(cat, game):
    group = current_group(cat, game.clan)
    clan = groups(game.clan).get(group)
    if clan is None:
        return None
    name = str(clan.name)
    return name if name.endswith("Clan") else name + "Clan"


def health(cat):
    return set(cat.injuries) | set(cat.illnesses)


def capture(screen, actor, victim, helper, agreed, game, failed):
    home, destination = (
        current_group(actor, game.clan),
        current_group(victim, game.clan),
    )
    if home is None or destination is None or home == destination:
        return None
    frame = dict(
        screen=screen,
        actor=actor,
        victim=victim,
        helper=helper,
        agreed=bool(agreed),
        game=game,
        actor_group=home,
        victim_group=destination,
        victim_clan=label(victim, game),
        helper_group=current_group(helper, game.clan),
        helper_clan=label(helper, game) if helper else None,
        actor_lives=counter(actor, game).remaining,
        victim_lives=counter(victim, game).remaining,
        health={
            cat.ID: health(cat) for cat in (actor, victim, helper) if cat is not None
        },
        method=screen.method,
        location=screen.location,
        time=screen.time,
        failed=failed,
        observed=False,
        prevented=False,
        event=None,
        prefix="",
    )
    frame["key"] = next_key(actor)
    remember_refusal(frame)
    return frame


def next_key(actor):
    if actor.history.beginning is None:
        actor.history.beginning = {}
    beginning = actor.history.beginning
    if not isinstance(beginning, dict):
        return None
    ledger = beginning.get(LEDGER, dict(schema=1, sequence=0))
    if (
        not isinstance(ledger, dict)
        or type(ledger.get("schema")) is not int
        or ledger["schema"] != 1
        or type(ledger.get("sequence")) is not int
        or ledger["sequence"] < 0
    ):
        return None
    value = deepcopy(ledger)
    value["sequence"] += 1
    beginning[LEDGER] = value
    return f"foreign-murder|{actor.ID}|{value['sequence']}"


def invitation(frame):
    actor, victim, helper = (frame[key] for key in ("actor", "victim", "helper"))
    return (
        f"{actor.name} asked {helper.name} to help kill {victim.name} of {frame['victim_clan']}. "
        f"{helper.name} refused to take part."
    )


def remember_refusal(frame):

    helper = frame["helper"]
    if (
        frame["key"] is None
        or helper is None
        or frame["agreed"]
        or not isinstance(helper.history.beginning, (dict, type(None)))
    ):
        return
    from .life_events import brook_record_life
    from integration.quarter_moon.clock import Calendar

    actor, victim, game = (frame[key] for key in ("actor", "victim", "game"))
    now = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    brook_record_life(
        [actor, victim, helper],
        now.moon,
        frame["victim_clan"],
        "Refused a murder plot",
        invitation(frame),
        dict(
            ww_tick=now.tick,
            actor=actor.ID,
            victim=victim.ID,
            epistemic_status="proposal",
            private=True,
        ),
        key=frame["key"] + "|refusal",
        recipients=[helper.ID],
    )


def opening(frame, *, player=True):
    actor, victim, helper = frame["actor"], frame["victim"], frame["helper"]
    who = "you" if player else escape(str(actor.name))
    target = escape(str(victim.name)) + " of " + escape(frame["victim_clan"])
    place = {
        "camp": "near " + escape(frame["victim_clan"]) + "'s camp",
        "territory": "inside " + escape(frame["victim_clan"]) + "'s territory",
        "border": "at the edge of " + escape(frame["victim_clan"]) + "'s territory",
    }[frame["location"]]
    when = {"dawn": "At dawn", "day": "During the day", "night": "After nightfall"}[
        frame["time"]
    ]
    actions = {
        "attack": (
            "try to catch",
            "tries to catch",
            " alone, waiting for a chance to strike",
        ),
        "poison": (
            "leave poisoned food for",
            "leaves poisoned food for",
            ", keeping its contents hidden",
        ),
        "accident": (
            "lure",
            "lures",
            " into a carefully arranged mishap, hoping it will look accidental",
        ),
        "predator": (
            "draw a predator toward",
            "draws a predator toward",
            " and try to cut off an escape",
        ),
    }
    verb, third, ending = actions[frame["method"]]
    if not player and frame["method"] == "predator":
        ending = " and tries to cut off an escape"
    text = f"{when}, {who} {verb if player else third} {target} {place}{ending}."
    if helper is not None:
        name = escape(str(helper.name)) + " of " + escape(frame["helper_clan"])
        text += (
            " " + name + " helps put the plan in motion."
            if frame["agreed"]
            else " "
            + name
            + " refused to join the plot, leaving "
            + ("you" if player else escape(str(actor.name)))
            + " to act alone."
        )
    return text


def replace_opening(original):
    frame = _CURRENT.get()
    if frame is None:
        return original
    frame["prefix"] = opening(frame)
    return frame["prefix"]


def track(event, *, observed=False):
    frame = _CURRENT.get()
    if frame is not None:
        frame["event"], frame["observed"] = event, observed


def prevented(discovered=False):
    frame = _CURRENT.get()
    if frame is not None:
        frame["prevented"] = True
        frame["observed"] = bool(discovered)


def observe_failed_attempt(actor, victim, helper, agreed):

    if _CURRENT.get() is None:
        return
    for subject in [actor, *([helper] if helper is not None and agreed else [])]:
        if subject.ID not in victim.relationships:
            victim.create_one_relationship(subject)


def outcome(frame, *, player=True):
    victim, actor = frame["victim"], frame["actor"]
    name = escape(str(victim.name))
    if frame["failed"]:
        if frame["observed"]:
            return (
                name
                + " survives and watches "
                + ("you" if player else escape(str(actor.name)))
                + " warily afterward."
            )
        return (
            name
            + " survives without realizing that the danger was deliberately arranged."
        )
    if frame["prevented"]:
        return ""
    if victim.dead:
        return name + " dies from the attempt."
    if frame["victim_lives"] > counter(victim, frame["game"]).remaining:
        return (
            name
            + " collapses, then draws another breath. The attack has taken a life, but the leader survives."
        )
    return name + " survives the attempt."


def complications(frame, *, player=True):
    lines = []
    for role in ("actor", "victim", "helper"):
        cat = frame[role]
        if cat is None:
            continue
        name = "You" if role == "actor" and player else escape(str(cat.name))
        if cat.dead:
            if role != "victim":
                lines.append(
                    name
                    + (
                        " do not survive the attempt."
                        if name == "You"
                        else " does not survive the attempt."
                    )
                )
            continue
        if (
            role == "actor"
            and frame["actor_lives"] > counter(cat, frame["game"]).remaining
        ):
            lines.append(
                "The attempt also costs "
                + ("you" if player else escape(str(cat.name)))
                + " a life."
            )
        fresh = health(cat) - frame["health"][cat.ID]
        if fresh - {"guilt", "grief", "shock", "heartbroken"}:
            lines.append(
                name
                + (
                    " are hurt during the attempt."
                    if name == "You"
                    else " is hurt during the attempt."
                )
            )
        if "guilt" in fresh:
            lines.append(
                "Afterward, guilt weighs on "
                + ("you" if role == "actor" and player else escape(str(cat.name)))
                + "."
            )
    return " ".join(lines)


def helper_changes(frame):
    actor, helper = frame["actor"], frame["helper"]
    if helper is None or frame["helper_group"] == frame["actor_group"]:
        return {}
    changes = {}
    for first, second in ((actor, helper), (helper, actor)):
        relation = first.relationships.get(second.ID) or first.create_one_relationship(
            second
        )
        values = (
            dict(trust=3, respect=2) if frame["agreed"] else dict(trust=-4, comfort=-3)
        )
        actual = {}
        for field, amount in values.items():
            before = getattr(relation, field)
            setattr(relation, field, before + amount)
            actual[field] = getattr(relation, field) - before
        changes[first.ID] = actual
    return changes


def remember(frame, account, changes):
    from .life_events import brook_record_life
    from integration.quarter_moon.clock import Calendar

    actor, victim, helper, game = (
        frame[key] for key in ("actor", "victim", "helper", "game")
    )
    if frame["key"] is None:
        return
    now = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    key = frame["key"]
    cats = [cat for cat in (actor, victim, helper) if cat is not None]
    recipients = [actor.ID] + (
        [helper.ID] if helper is not None and frame["agreed"] else []
    )
    recipients = [
        identifier
        for identifier in recipients
        if next(cat for cat in cats if cat.ID == identifier).history.beginning is None
        or isinstance(
            next(cat for cat in cats if cat.ID == identifier).history.beginning, dict
        )
    ]
    details = dict(
        ww_tick=now.tick,
        actor=actor.ID,
        victim=victim.ID,
        helper=helper.ID if helper else None,
        helped=frame["agreed"],
        method=frame["method"],
        actor_group=frame["actor_group"],
        victim_group=frame["victim_group"],
        failed=frame["failed"],
        prevented=frame["prevented"],
        relationship_changes=changes,
        private=True,
    )
    brook_record_life(
        cats,
        now.moon,
        frame["victim_clan"],
        "Foreign murder attempt",
        account,
        details,
        key=key,
        recipients=recipients,
    )
    if (
        (frame["failed"] or frame["prevented"])
        and frame["observed"]
        and isinstance(victim.history.beginning, (dict, type(None)))
    ):
        suspicion = (
            f"{victim.name} is wary after an alarming encounter with {actor.name}."
        )
        if helper is not None and frame["agreed"]:
            suspicion = suspicion[:-1] + f" and {helper.name}."
        kind, knowledge = "Suspicious encounter", "suspicion"
        if frame["prevented"]:
            kind, knowledge = "Survived an attack", "known attempt"
            suspicion = f"{victim.name} survived a discovered attack by {actor.name}."
            if helper is not None and frame["agreed"]:
                suspicion = suspicion[:-1] + f" with help from {helper.name}."
        brook_record_life(
            cats,
            now.moon,
            frame["victim_clan"],
            kind,
            suspicion,
            dict(
                ww_tick=now.tick,
                suspects=[actor.ID]
                + ([helper.ID] if helper and frame["agreed"] else []),
                epistemic_status=knowledge,
                proof=False,
                private=True,
            ),
            key=key + "|suspicion",
            recipients=[victim.ID],
        )


def finish(frame):
    event = frame["event"]
    if event is None:
        return

    suffix = (
        event.text[len(frame["prefix"]) :]
        if not frame["failed"] and event.text.startswith(frame["prefix"])
        else ""
    )
    result, medical = outcome(frame), complications(frame)
    event.text = " ".join(
        part for part in (opening(frame), result, medical, suffix.strip()) if part
    )
    changes = helper_changes(frame)
    account = " ".join(
        part
        for part in (
            opening(frame, player=False),
            outcome(frame, player=False),
            complications(frame, player=False),
            suffix.strip(),
        )
        if part
    )
    log = (
        unescape(account)
        if frame["agreed"]
        else invitation(frame)
        if frame["helper"]
        else unescape(account)
    )
    for first, second in (
        (frame["actor"], frame["helper"]),
        (frame["helper"], frame["actor"]),
    ):
        if first is not None and second is not None and first.ID in changes:
            first.relationships[second.ID].log.append(log)
    if (frame["failed"] or frame["prevented"]) and frame["observed"]:
        for subject in [
            frame["actor"],
            *([frame["helper"]] if frame["helper"] and frame["agreed"] else []),
        ]:
            frame["victim"].relationships[subject.ID].log.append(
                f"{frame['victim'].name} is wary after an alarming encounter with {subject.name}."
            )
    remember(frame, unescape(account), changes)


def install(cls, game):
    if cls.__dict__.get("_ww_foreign_murder_story", False):
        return

    def wrap(native, failed):
        @wraps(native)
        def resolve(screen, you, cat_to_murder, accomplice, accompliced):
            frame = capture(
                screen, you, cat_to_murder, accomplice, accompliced, game, failed
            )
            token = _CURRENT.set(frame)
            try:
                result = native(screen, you, cat_to_murder, accomplice, accompliced)
                if frame is not None:
                    finish(frame)
                return result
            finally:
                _CURRENT.reset(token)

        return resolve

    cls.choose_murder_text = wrap(cls.choose_murder_text, False)
    cls.handle_murder_fail = wrap(cls.handle_murder_fail, True)
    cls._ww_foreign_murder_story = True

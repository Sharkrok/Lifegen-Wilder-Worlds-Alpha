from contextvars import ContextVar
from copy import deepcopy
import sys

from . import social_news as news
from .hearing_jurisdiction import current_group
from .services import history_beginning, rank

KEY = "ww_origin_search_choice"
AUTHORIZING = ContextVar("ww_origin_search_authorization", default=None)


def valid(row):
    if (
        not isinstance(row, dict)
        or set(row) != {"id", "source", "status", "finished"}
        or not isinstance(row["source"], dict)
    ):
        return False
    source = row["source"]
    from .origin_departures import EVENTS

    return (
        set(source) == {"schema", "world", "actor", "group", "tick", "event"}
        and type(source["schema"]) is int
        and source["schema"] == 1
        and isinstance(source["event"], str)
        and source["event"] in EVENTS
        and all(
            isinstance(source[key], str) and source[key]
            for key in ("world", "actor", "group")
        )
        and type(source["tick"]) is int
        and source["tick"] >= 0
        and row["id"] == news.seal(source)
        and row["status"] in ("pending", "stayed", "began")
        and (
            row["finished"] is None
            if row["status"] == "pending"
            else type(row["finished"]) is int and row["finished"] >= source["tick"]
        )
    )


def read(cat):
    row = (news.history(cat) or {}).get(KEY)
    if row is not None and not valid(row):
        raise ValueError(
            "The saved origin-search decision needs review; its original data has been preserved."
        )
    return row


def offer(cat, event, owner, game):
    if read(cat) is not None:
        return False
    from .origin_search import changing
    import random

    with changing(owner, game, random):
        source = dict(
            schema=1,
            world=str(game.clan.name),
            actor=cat.ID,
            group=current_group(cat, game.clan),
            tick=news.tick(game),
            event=event,
        )
        row = dict(id=news.seal(source), source=source, status="pending", finished=None)
        if not valid(row):
            raise ValueError("This origin-search choice has no actual Clan context.")
        history_beginning(cat)[KEY] = row
        from scripts.event_class import Single_Event

        game.cur_events_list.append(
            Single_Event(
                "You wonder whether looking beyond camp could help answer questions about your origins.",
                "misc",
                [cat.ID],
            )
        )
    return True


def pending(game, owner):
    cat = game.clan.your_cat
    row = read(cat)
    from .sneaking import present

    if (
        row is None
        or row["status"] != "pending"
        or row["source"]["world"] != str(game.clan.name)
        or row["source"]["actor"] != cat.ID
        or not row["source"]["tick"] <= news.tick(game)
        or current_group(cat, game.clan) != row["source"]["group"]
        or not present(cat, owner, game)
    ):
        return None
    return row, cat


def time_provider(game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "the-warriors-path.origin-search-time"
    return (
        runtime.get(capability)
        if runtime is not None and capability in runtime.capabilities
        else None
    )


def reason(game, owner):
    cat = game.clan.your_cat
    if cat.not_working():
        return "Recover before setting out on a search."
    if cat.moons < 12 or "apprentice" in rank(cat):
        return "Your apprenticeship comes first. You can seek family information through conversations in camp while you continue training."
    provider = time_provider(game)
    return provider(game, cat)[1] if provider is not None else ""


def button_labels(row):
    from .origin_departures import LEADER

    return (
        "Stay with the Clan",
        "Look nearby" if row["source"]["event"] == LEADER else "Begin the search",
    )


def choice_availability(row, actor, owner, game):
    return ("", reason(game, owner))


def question(row, actor):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    from .origin_departures import LEADER

    text = (
        "You can look for clues nearby, then return to your responsibilities."
        if row["source"]["event"] == LEADER
        else "Searching farther afield could keep you away from your Clan for many moons. The Clan will notice your absence, and your responsibilities cannot wait for you indefinitely."
    )
    blocked = reason(game, Cat)
    return (
        "You are thinking about your origins.\n\n"
        + text
        + (
            "\n\n" + blocked
            if blocked
            else "\n\nWill you begin the search or stay with the Clan?"
        )
    )


def authorized(cat, identifier, game):
    row = read(cat)
    return (
        AUTHORIZING.get() == (id(game.clan), cat.ID, identifier)
        and row is not None
        and row["id"] == identifier
        and row["status"] == "pending"
    )


def answer(game, owner, *, clan, witness, identifier, report):
    current = pending(game, owner)
    if (
        clan is not game.clan
        or witness is not game.clan.your_cat
        or current is None
        or current[0]["id"] != identifier
    ):
        return False
    if report and reason(game, owner):
        return False
    from .origin_search import changing, start
    from .life_events import brook_record_life
    from scripts.event_class import Single_Event
    import random

    with changing(owner, game, random):
        row = read(witness)
        if report:
            provider = time_provider(game)
            if provider is not None:
                provider(game, witness, identifier=identifier)
            token = AUTHORIZING.set((id(game.clan), witness.ID, identifier))
            try:
                start(
                    witness,
                    row["source"]["event"],
                    owner,
                    game,
                    random,
                    decision=identifier,
                )
            finally:
                AUTHORIZING.reset(token)
        else:
            text = "You decide to stay with the Clan. Questions about your origins can wait; you can still look for information in conversations."
            game.cur_events_list.append(Single_Event(text, "misc", [witness.ID]))
            brook_record_life(
                [witness],
                news.tick(game) // 4,
                clan.name,
                "Origin-search decision",
                text,
                dict(ww_tick=news.tick(game), decision=identifier, outcome="stayed"),
                key="origin_choice|" + identifier,
                recipients=[witness.ID],
                observers=[witness.ID],
            )
        updated = deepcopy(read(witness))
        if (
            updated is None
            or updated["id"] != identifier
            or updated["status"] != "pending"
        ):
            raise ValueError("The origin-search decision changed during its outcome.")
        updated.update(status="began" if report else "stayed", finished=news.tick(game))
        if not valid(updated):
            raise ValueError("The origin-search decision could not be retained.")
        history_beginning(witness)[KEY] = updated
    return True


def refresh(screen, game, *, force=False):
    from .twoleg_food_ui import refresh as show
    from . import twoleg_vet, kittypet_search

    opened = show(
        screen,
        game,
        force=force,
        backend=sys.modules[__name__],
        attribute="origin",
        question=question,
    ) or twoleg_vet.refresh(screen, game, force=force) or kittypet_search.refresh(screen, game, force=force)
    if not opened and "interwoven-fates" in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ()):
        from expansions.interwoven_fates import private_sightings

        return private_sightings.refresh(screen, game, force=force)
    return opened

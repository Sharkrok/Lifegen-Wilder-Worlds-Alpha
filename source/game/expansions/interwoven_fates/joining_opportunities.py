from copy import deepcopy
from dataclasses import dataclass
import logging
from . import (
    cross_clan_records as records,
    joining_state,
    joining_sources,
    joining_trials,
)


@dataclass
class Turn:
    clan: object
    started_tick: int
    events: object
    weekly: bool
    consumed: bool = False


def begin_turn(game):

    from .native import available, tick

    if not available(game) or not getattr(game, "clan", None):
        return None
    return Turn(
        game.clan,
        tick(game),
        game.cur_events_list,
        getattr(game, "_ww_weekly_turn_processing", False) is True,
    )


def fresh_events(game, turn, current_tick):

    if (
        not isinstance(turn, Turn)
        or turn.consumed
        or game.clan is not turn.clan
        or type(current_tick) is not int
        or turn.weekly
        and current_tick % 4 != 0
        or current_tick != turn.started_tick + (0 if turn.weekly else 4)
        or game.cur_events_list is turn.events
    ):
        raise ValueError(
            "Joining opportunities require a fresh native lunar event batch"
        )
    turn.consumed = True
    return tuple(game.cur_events_list)


def resolved_sources(owner):

    found = set()
    for cat in owner.all_cats.values():
        try:
            pairs = records.mapping(cat).values()
        except records.PairError:
            continue
        for pair in pairs:
            if not isinstance(pair, dict) or not isinstance(pair.get("trials"), dict):
                continue
            tasks = pair["trials"].get("tasks")
            if not isinstance(tasks, list):
                continue
            for task in tasks:
                if not isinstance(task, dict):
                    continue
                fact = task.get("opportunity")
                if (
                    task.get("attempted")
                    and task.get("passed")
                    and task.get("id") in ("fox", "tracking")
                    and isinstance(fact, dict)
                    and isinstance(fact.get("key"), str)
                ):
                    found.add(fact["key"])
    return found


def current(game, pair, *, events=None, resolved=None):
    trial = joining_state._trial(pair, game.clan.age)
    if trial.get("complete") or trial.get("approved") or trial["next"] == 3:
        return None
    task = trial["tasks"][trial["next"]]
    if task["id"] not in joining_trials.OPPORTUNITIES:
        return None
    if resolved is None:
        from scripts.cat.cats import Cat

        resolved = resolved_sources(Cat)
    return joining_sources.current(
        game,
        task["id"],
        trial["destination"],
        task.get("opportunity"),
        events=game.cur_events_list if events is None else events,
        resolved=resolved,
    )


def admission(game, pair, beginning, *, manual, auto_enabled):
    trial = joining_state._trial(pair, game.clan.age)
    pending = not (trial.get("complete") or trial.get("approved") or trial["next"] == 3)
    needed = (
        pending and trial["tasks"][trial["next"]]["id"] in joining_trials.OPPORTUNITIES
    )
    return joining_trials.admission(
        pair,
        beginning,
        game.clan.age,
        manual=manual,
        auto_enabled=auto_enabled,
        opportunity_current=current(game, pair) is not None if needed else None,
    )


def upcoming(game, pair):

    from .native import tick

    trial = joining_state._trial(pair, game.clan.age)
    if trial.get("complete") or trial.get("approved") or trial["next"] == 3:
        return None
    task = trial["tasks"][trial["next"]]
    if task["id"] != "night_watch":
        return None
    now = tick(game)
    fact = joining_sources.ongoing(
        game, "night_watch", trial["destination"], now, forecast=True
    )
    if fact is None:
        return None
    saved = task.get("opportunity")
    if saved is not None:
        joining_sources.review(saved, "night_watch", trial["destination"], now)
    return deepcopy(
        saved if saved is not None and saved["key"] == fact["key"] else fact
    )


def announcement(incoming, task, fact, moon, *, preparing, auto_enabled):
    if preparing:
        text = (
            str(incoming.name)
            + " can prepare for the joining trial: "
            + task["title"]
            + ". "
            + fact["text"]
            + " "
        )
    else:
        text = (
            str(incoming.name)
            + " can now attempt the joining trial: "
            + task["title"]
            + ". "
        )
    if not auto_enabled:
        return text + (
            "Auto-trial is off; a manual attempt can begin when the storm arrives."
            if preparing
            else "Auto-trial is off; the trial will wait for a manual attempt."
        )
    if preparing:
        return (
            text + "Auto-trial will wait for the storm to arrive and a later moon skip."
        )
    if task.get("available_moon", moon) < moon:
        return (
            text
            + "Auto-trial can check this on the current moon skip if the applicant and receiving Clan are ready."
        )
    return (
        text
        + "Auto-trial will check on a later moon skip, after you have had a chance to act, if a suitable opportunity is still present."
    )


def propose(pair, moon, fact):

    if pair.get("stage") == "ended":
        return None
    trial = joining_state._trial(pair, moon)
    if trial.get("complete") or trial.get("approved") or trial["next"] == 3:
        return None
    task = trial["tasks"][trial["next"]]
    if task.get("available_moon") is not None:
        value = task["available_moon"]
        if type(value) is not int or not trial["started"] <= value <= moon:
            raise ValueError("Saved trial opportunity date needs review")
    if task["id"] not in joining_trials.OPPORTUNITIES:
        return None
    updated = deepcopy(pair)
    task = updated["trials"]["tasks"][trial["next"]]
    if fact is None:
        task.pop("opportunity", None)
    else:
        joining_sources.review(fact, task["id"], trial["destination"], moon * 4 + 3)

        if "opportunity_first_tick" not in task:
            task.update(
                available_moon=moon, opportunity_first_tick=fact["observed_tick"]
            )
        task.update(opportunity=deepcopy(fact), opportunity_evidence=fact["text"])
    return updated if updated != pair else None


def publish(game, turn):

    from .native import available, tick

    if not available(game) or not getattr(game, "clan", None):
        return 0
    return _publish(game, fresh_events(game, turn, tick(game)))


def refresh(game):

    from .native import available

    return _publish(game, tuple(game.cur_events_list)) if available(game) else 0


def _publish(game, batch):
    from scripts.cat.cats import Cat
    from scripts.event_class import Single_Event
    from scripts.clan_package.settings import get_clan_setting
    from .joining_transaction import atomic
    import random

    resolved = resolved_sources(Cat)
    seen = set()
    published = 0
    for holder in tuple(Cat.all_cats.values()):
        try:
            saved_rows = tuple(records.mapping(holder).items())
        except ValueError as exc:
            logging.getLogger(__name__).warning(
                "Trial opportunities paused for retained history: %s", exc
            )
            continue
        for key, saved in saved_rows:
            if key in seen:
                continue
            seen.add(key)
            try:
                if (
                    not isinstance(saved, dict)
                    or not isinstance(saved.get("cats"), list)
                    or len(saved["cats"]) != 2
                ):
                    raise ValueError("Saved trial participant records need review")
                cats = [
                    Cat.all_cats.get(identifier)
                    for identifier in saved["cats"]
                    if isinstance(identifier, str)
                ]
                if len(cats) != 2 or any(cat is None or cat.dead for cat in cats):
                    continue
                if records.pair_key(*cats) != key or saved.get("key") != key:
                    raise ValueError("Saved trial identity needs review")
                pair = records.find(*cats)
                if pair is None:
                    raise ValueError("Trial pair has no reciprocal participant record")
                if pair["stage"] == "ended" or pair.get("trials") is None:
                    continue
                fact = current(game, pair, events=batch, resolved=resolved)
                preparing = False
                if fact is None:
                    fact = upcoming(game, pair)
                    preparing = fact is not None
                updated = propose(pair, game.clan.age, fact)
                if updated is None:
                    continue
                trial = updated["trials"]
                incoming = Cat.all_cats.get(trial["incoming_id"])
                if incoming is None or incoming.dead:
                    continue
                if incoming not in cats:
                    raise ValueError(
                        "Trial applicant is not a member of the saved pair"
                    )
                task = trial["tasks"][trial["next"]]
                previous = pair["trials"]["tasks"][trial["next"]].get("opportunity")
                announce = fact is not None and (
                    previous is None or previous["key"] != fact["key"]
                )
                text = announcement(
                    incoming,
                    task,
                    fact,
                    game.clan.age,
                    preparing=preparing,
                    auto_enabled=get_clan_setting("auto trial", default=True),
                )
                with atomic(game, cats, rng=random):
                    records.store(
                        updated, *cats, expected_revision=pair.get("revision", 0)
                    )
                    if announce:
                        game.cur_events_list.append(
                            Single_Event(
                                text, ["relation", "other_clans"], [incoming.ID]
                            )
                        )
                published += int(announce)
            except (ValueError, TypeError, KeyError) as exc:
                logging.getLogger(__name__).warning(
                    "Trial opportunity retained without changes: %s", exc
                )
    return published

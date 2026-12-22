import logging
import random
from . import cross_clan_records as records, joining_state, joining_trials
from . import (
    joining_opportunities as opportunities,
    joining_native,
    joining_transfer,
    npc_consent,
)
from .joining_transaction import atomic

KEY = "ww_trial_auto_moon"
PAUSE = "ww_trial_auto_pause"
PENDING = "_ww_joining_pending_turn"
PAUSE_REASONS = {
    "applicant_unavailable": "the applicant was unable to take part",
    "participants_unavailable": "the joining cats were unavailable",
    "leader_unavailable": "the receiving Clan had no available leader",
    "medicine_request_unavailable": "the trial needed an available medicine cat and suitable growing herbs",
    "trial_team_unavailable": "the applicant and receiving Clan could not arrange a free time with suitable companions",
    "trial_location_unavailable": "the receiving Clan had no suitable known route for the current task",
}


def pause_notice(trial, moon):
    if trial.get(KEY) != moon or trial.get("last_attempt") == moon:
        return None
    status = trial.get(PAUSE)
    reason = PAUSE_REASONS.get(status) if isinstance(status, str) else None
    if reason is None:
        return None
    return (
        f"Auto-trial paused this moon because {reason}. "
        "It will check again next moon if Auto-trial stays on."
    )


def _record_pause(game, cats, incoming, status, rng):
    from scripts.event_class import Single_Event

    pair = records.find(*cats)
    trial = pair["trials"]
    trial[PAUSE] = status
    text = pause_notice(trial, game.clan.age)
    if text is None:
        return
    with atomic(game, cats, rng=rng):
        records.store(pair, *cats, expected_revision=pair["revision"])
        game.cur_events_list.append(
            Single_Event(
                f"{incoming.name} — {text}",
                ["relation", "other_clans"],
                [cat.ID for cat in cats],
            )
        )


def action(pair, beginning, moon, *, player_pair, trait, rng, opportunity_current=None):

    if pair.get("stage") == "ended":
        return "none"
    trial = joining_state._trial(pair, moon)
    checked = trial.get(KEY)
    if KEY in trial and (
        type(checked) is not int or not trial["started"] <= checked <= moon
    ):
        raise ValueError("Saved automatic trial date needs review")
    if checked == moon or trial.get("complete"):
        return "none"
    if trial.get("approved"):
        if npc_consent.KEY in trial:
            npc_consent.choice(pair, moon, rng)
        return "none" if player_pair else "finish_npc"
    ready = joining_trials.admission(
        pair,
        beginning,
        moon,
        manual=False,
        auto_enabled=True,
        opportunity_current=opportunity_current,
    )
    if not player_pair and joining_trials._draw(rng) < 0.55:
        if trial["next"] == 3:
            return "judge"
        if trial["next"] == 2 and all(task["passed"] for task in trial["tasks"][:2]):
            cautious = str(trait).lower() in ("cowardly", "careful", "meek", "nervous")
            if joining_trials._draw(rng) < (0.60 if cautious else 0.20):
                return "skip_third"
    return "attempt" if ready == "ready" else "none"


def _advance(game, *, rng):
    from scripts.cat.cats import Cat
    from scripts.clan_package.settings import get_clan_setting
    from .native import tick

    if get_clan_setting("auto trial", default=True) is not True:
        return []
    found = {}
    log = logging.getLogger(__name__)
    for cat in tuple(Cat.all_cats.values()):
        try:
            saved_pairs = records.mapping(cat)
        except records.PairError as exc:
            log.warning(
                "Automatic trial history for cat %s retained for review: %s",
                cat.ID,
                exc,
            )
            continue
        for key, pair in saved_pairs.items():
            if not isinstance(pair, dict):
                log.warning("Automatic trial pair %s retained for review", key)
                continue
            if pair.get("trials") is not None:
                found.setdefault(key, pair)
    keys = list(found)
    rng.shuffle(keys)
    results = []
    for key in keys:
        try:
            saved = found[key]
            ids = saved.get("cats")
            if (
                not isinstance(ids, list)
                or len(ids) != 2
                or any(not isinstance(value, str) for value in ids)
            ):
                raise ValueError("Saved automatic trial participants need review")
            cats = [Cat.all_cats.get(value) for value in ids]
            if any(cat is None or cat.dead or cat.faded for cat in cats):
                continue
            if records.pair_key(*cats) != key:
                raise ValueError("Saved automatic pair identity changed")
            pair = records.find(*cats)
            if pair is None or pair["stage"] == "ended":
                continue
            trial = joining_state._trial(pair, game.clan.age)
            incoming = Cat.all_cats.get(trial["incoming_id"])
            if incoming not in cats:
                raise ValueError("Automatic applicant is not a member of the pair")
            if trial.get("complete") or trial.get(KEY) == game.clan.age:
                continue
            player_pair = game.clan.your_cat in cats
            with atomic(game, cats, rng=rng):
                needed = (
                    not trial.get("approved")
                    and trial["next"] < 3
                    and trial["tasks"][trial["next"]]["id"]
                    in joining_trials.OPPORTUNITIES
                )
                selected = action(
                    pair,
                    incoming.history.beginning,
                    game.clan.age,
                    player_pair=player_pair,
                    trait=incoming.personality.trait,
                    rng=rng,
                    opportunity_current=opportunities.current(game, pair) is not None
                    if needed
                    else None,
                )
                trial[KEY] = game.clan.age
                trial.pop(PAUSE, None)
                pair = records.store(
                    pair, *cats, expected_revision=pair.get("revision", 0)
                )
            if selected == "none":
                continue
            context = dict(
                expected_clan=game.clan,
                expected_tick=tick(game),
                expected_revision=pair["revision"],
                rng=rng,
            )
            if selected == "finish_npc":
                result = joining_transfer.finish_npc(game, *cats, **context)
            else:
                result = joining_native.act(
                    game, *cats, selected, manual=False, **context
                )
                if (
                    player_pair
                    and selected == "attempt"
                    and result["status"] in PAUSE_REASONS
                ):
                    _record_pause(game, cats, incoming, result["status"], rng)
                current = records.find(*cats)
                if (
                    not player_pair
                    and current["trials"].get("approved")
                    and not current["trials"].get("complete")
                ):
                    context["expected_revision"] = current["revision"]
                    joining_transfer.finish_npc(game, *cats, **context)
            results.append(dict(pair=key, action=selected, status=result["status"]))
        except (ValueError, TypeError, KeyError) as exc:
            log.warning("Automatic joining trial paused with records retained: %s", exc)
    return results


def after_turn(game, turn, *, rng=random):
    from .native import available

    if not available(game):
        return None
    count = opportunities.publish(game, turn)
    actions = _advance(game, rng=rng)
    from .parentage_covers import after_turn as prepare_parentage_covers

    prepare_parentage_covers(game, rng=rng)
    from .outsider_mates import after_turn as outsider_meetings

    outsider_meetings(game, rng=rng)
    from .birth_followup import advance as birth_followups

    births = birth_followups(game, rng=rng)
    from .npc_requests import advance as request_npc_homes

    requests = request_npc_homes(game, rng=rng)
    from .courtship_controller import advance as courtship

    return dict(
        opportunities=count,
        actions=actions,
        births=births,
        requests=requests,
        courtship=courtship(game, rng=rng),
    )


def complete_month(game, turn):

    if turn is None:
        return None
    if turn.weekly:
        previous = getattr(game, PENDING, None)
        if previous is not None and previous.clan is game.clan:
            raise ValueError("A lunar joining-trial batch is already pending")
        setattr(game, PENDING, turn)
        return None
    result = after_turn(game, turn)
    from .flirt_runtime import advance as advance_flirting

    advance_flirting(game)
    return result


def after_week(game, following):
    from .native import available

    if not available(game):
        return None
    result = None
    if following.week == 0:
        turn = getattr(game, PENDING, None)
        if turn is None:
            raise ValueError("The lunar joining-trial batch was not captured")
        delattr(game, PENDING)
        result = after_turn(game, turn)
    else:
        opportunities.refresh(game)
        from .npc_weekly_contacts import advance as advance_contacts

        advance_contacts(game)
    from .flirt_runtime import advance as advance_flirting

    advance_flirting(game)
    return result

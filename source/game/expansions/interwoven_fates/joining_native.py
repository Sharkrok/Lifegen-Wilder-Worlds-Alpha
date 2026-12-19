from copy import deepcopy
import random
from . import cross_clan_records as records, joining_state as transitions
from . import joining_trials as rules, joining_narrative as narrative
from .event_visibility import audience, private_tag
from .joining_transaction import atomic
from . import joining_attendance as attendance


def _relation(one, two):
    if two.ID not in one.relationships:
        one.create_one_relationship(two)
    return one.relationships[two.ID]


def _exempt(cat):
    personality = cat.personality
    return (
        str(personality.trait).lower()
        in ("bloodthirsty", "cold", "vengeful", "sneaky", "arrogant", "dark-minded")
        or bool(
            getattr(cat, "joined_df", False)
            or getattr(cat, "df_mentor", None)
            or getattr(cat, "df_apprentices", [])
        )
        or (
            getattr(personality, "lawfulness", 8) <= 4
            and getattr(personality, "aggression", 8) >= 11
        )
    )


def receiving_leader(game, destination, owner):
    if destination == "1":
        return game.clan.leader
    candidates = [
        cat
        for cat in owner.all_cats.values()
        if not cat.dead
        and not cat.faded
        and str(cat.status.group_ID) == destination
        and cat.status.is_leader
    ]
    if len(candidates) > 1:
        raise ValueError("The receiving Clan has conflicting leader records")
    return candidates[0] if candidates else None


def _event(game, cats, kind, text, details, *, clan_group=None, key=None):
    from scripts.event_class import Single_Event
    from wilder_worlds_core.life_events import brook_record_life

    cats = list({cat.ID: cat for cat in cats if cat is not None}.values())
    ids = [cat.ID for cat in cats]
    tag = private_tag(kind, details)
    recipients = audience(tag, ids) if tag else None
    location = game.clan.name
    if clan_group is not None:
        from wilder_worlds_core.clan_relations import groups

        if clan_group not in groups(game.clan):
            raise ValueError("The trial result Clan changed.")
        location = groups(game.clan)[clan_group].name
    brook_record_life(
        cats,
        game.clan.age,
        location,
        kind,
        text,
        details,
        key=key,
        recipients=recipients,
    )
    if recipients is None or getattr(game.clan.your_cat, "ID", None) in recipients:
        types = ["relation", "other_clans", "misc"]
        if tag:
            types.append(tag)
        game.cur_events_list.append(Single_Event(text, types, ids))


def _credit_exchange(first, second, text, first_changes, second_changes):
    changes = {}
    for cat, other, deltas in (
        (first, second, first_changes),
        (second, first, second_changes),
    ):
        relation = _relation(cat, other)
        actual = changes[cat.ID] = {}
        for stat, delta in deltas.items():
            before = getattr(relation, stat)
            target = max(0 if stat == "romance" else -100, min(100, before + delta))
            if target != before:
                setattr(relation, stat, target)
            actual[stat] = getattr(relation, stat) - before
        relation.log.append(text)
    return changes


def _credit_medicine_trial(incoming, medics, grade, text):
    respect, trust = {
        "exceptional": (6, 4),
        "steady": (4, 3),
        "barely": (2, 1),
        "narrow_failure": (1, 0),
        "failure": (0, -2),
    }[grade]
    return {
        medic.ID: _credit_exchange(
            incoming,
            medic,
            text,
            {"respect": 4, "trust": 3},
            {"respect": respect, "trust": trust},
        )
        for medic in medics
    }


def _credit_companions(incoming, crew, leader, task, text):

    respect, trust = {
        "exceptional": (5, 4),
        "steady": (3, 2),
        "barely": (2, 1),
        "narrow_failure": (1, 0),
        "failure": (-1, -2),
    }[task["performance"]]
    return {
        cat.ID: _credit_exchange(
            incoming,
            cat,
            text,
            {"trust": 2, "respect": 2},
            {"respect": respect, "trust": trust},
        )
        for cat in crew
        if cat is not leader
    }


def _deliver_prey(task, trial, game):

    if task["id"] != "prey" or not task["passed"]:
        return
    from wilder_worlds_core.clan_relations import groups
    from wilder_worlds_core.residence_resources import clan_store_key, resource_scope
    from math import isfinite

    destination = trial["destination"]
    if destination not in groups(game.clan):
        raise ValueError("The receiving Clan food store is unavailable.")
    if "prey_delivered" in task or "prey_delivery_group" in task:
        if (
            type(task.get("prey_delivered")) is not int
            or task["prey_delivered"] != 3
            or task.get("prey_delivery_group") != destination
        ):
            raise ValueError("The saved trial catch needs review.")
        return
    pile = game.clan.freshkill_pile
    if pile is None:
        return
    identifier = clan_store_key(destination)
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if "beyond-the-borders.residence-read" in getattr(runtime, "capabilities", ()):
        context = dict(
            category="clangen",
            residence=dict(
                kind="home" if destination == "1" else "foreign",
                group=destination,
                group_type="player_clan" if destination == "1" else "other_clan",
            ),
        )

        with resource_scope(game, context):
            if pile.active_pile_key != identifier:
                raise ValueError("The receiving Clan food store changed.")
            pile.add_freshkill(3, apply_outsider_yield=False)
    elif pile.active_pile_key == identifier:
        pile.add_freshkill(3, apply_outsider_yield=False)
    else:
        stock = pile.pile.get(identifier, pile._empty_sub_pile())
        if (
            not isinstance(stock, dict)
            or set(stock) != set(pile._empty_sub_pile())
            or any(
                type(value) not in (int, float) or not isfinite(value) or value < 0
                for value in stock.values()
            )
        ):
            raise ValueError("The receiving Clan fresh-kill inventory needs review.")
        if identifier not in pile.pile:
            pile.pile[identifier] = stock
        stock["expires_in_4"] += 3
    task.update(prey_delivered=3, prey_delivery_group=destination)


def _credit_trial(incoming, leader, task, text):
    respect, response = {
        "exceptional": (5, {"trust": 3, "respect": 2}),
        "steady": (3, {"trust": 2, "respect": 1}),
        "barely": (1, {"trust": 1}),
        "narrow_failure": (1, {"comfort": -1}),
        "failure": (-3, {"trust": -2, "comfort": -2}),
    }[task["performance"]]
    leader_changes = {"respect": respect}
    if task["passed"]:
        leader_changes.update(like=5, trust=6)
    resents_injury = task["injured"] and not _exempt(incoming)
    if resents_injury:
        response = {"like": -15, "trust": -20, "respect": -10}
    changes = _credit_exchange(incoming, leader, text, response, leader_changes)
    return changes, changes[incoming.ID] if resents_injury else {}


def _verdict(leader, incoming, trial):
    passes = trial["passes"]
    if passes == 3:
        words = "Three trials, three passes. You’ve earned a place here. Will you take it?"
    elif trial["approved"]:
        words = ("I’ve seen enough. You passed both trials you took. There’s a place for you here if you want it."
                 if trial.get("skipped_third") else
                 "You passed two trials. I’m willing to give you a chance. Will you join us?")
    elif passes == 2:
        words = ("You did well twice, but I needed to see how you’d handle that last trial. My answer is no."
                 if trial.get("skipped_third") else
                 "You passed two trials. I’m still not ready to trust you with my Clan.")
    elif passes == 1:
        words = "One trial out of three isn’t enough. I can’t give you a place here."
    else:
        words = "You didn’t pass any of the trials. I can’t let you join us."
    if not trial["approved"]:
        words += " You can ask again in twelve moons."
    return f'{leader.name} turns to {incoming.name}. “{words}”'


def _judge(game, pair, first, second, incoming, leader, rng, *, skip_third):
    opinion = _relation(leader, incoming)
    result = transitions.judge(
        pair,
        game.clan.age,
        like=opinion.like,
        trust=opinion.trust,
        rng=rng,
        skip_third=skip_third,
    )
    if result["status"] != "judged":
        return result
    updated = result["pair"]
    trial = updated["trials"]
    if skip_third:
        text = (
            f'“I’ve passed two trials,” {incoming.name} says. “Can you decide now?” '
            f'{leader.name} narrows their eyes. “I’d hoped you’d see this through.”'
        )
        changes = _credit_exchange(
            incoming,
            leader,
            text,
            {"comfort": 2},
            {"respect": result["leader_respect_delta"]},
        )
        _event(
            game,
            [first, second, leader],
            "cross_clan_third_trial_forgone",
            text,
            dict(
                safe_choice=True,
                slightly_cowardly=True,
                leader_respect_change=changes[leader.ID]["respect"],
                leader_relationship_changes=changes,
                skipped_task=deepcopy(trial["tasks"][2]),
            ),
        )
    approved, passes = trial["approved"], trial["passes"]
    text = _verdict(leader, incoming, trial)
    applicant_changes, leader_changes = (
        ({"trust": 4, "comfort": 4}, {"like": 3, "respect": 3})
        if approved
        else ({"trust": -4, "comfort": -3}, {"comfort": -2})
    )
    changes = _credit_exchange(
        incoming, leader, text, applicant_changes, leader_changes
    )
    _event(
        game,
        [first, second, leader],
        "cross_clan_final_judgement",
        text,
        dict(
            passes=passes,
            approved=approved,
            judgement_chance=trial["judgement_chance"],
            cooldown_until=game.clan.age + 12 if not approved else None,
            trials=deepcopy(trial["tasks"]),
            leader_relationship_changes=changes,
        ),
    )
    return result


def act(
    game,
    first,
    second,
    action,
    *,
    expected_clan,
    expected_tick,
    expected_revision,
    manual=True,
    rng=random,
    expected_departure=None,
):

    from scripts.cat.cats import Cat
    from scripts.clan_package.settings import get_clan_setting
    from .native import available, tick

    if not available(game):
        raise ValueError("Interwoven Fates is not selected")
    if (
        game.clan is not expected_clan
        or tick(game) != expected_tick
        or type(expected_tick) is not int
        or type(expected_revision) is not int
        or type(manual) is not bool
    ):
        raise ValueError("The active game changed. Reopen the joining-trial choice.")
    if first is second or any(
        Cat.all_cats.get(str(cat.ID)) is not cat for cat in (first, second)
    ):
        raise ValueError("The joining-trial participants changed")
    if manual and game.clan.your_cat is not first and game.clan.your_cat is not second:
        raise ValueError("This entry point requires the player's own pair")
    if not manual and get_clan_setting("auto trial", default=True) is not True:
        return dict(status="automatic_trials_disabled")
    if action not in ("preview", "attempt", "judge", "skip_third"):
        raise ValueError("Unknown joining-trial action")
    attempting = action in ("preview", "attempt")
    pair = records.find(first, second)
    if pair is None or pair.get("revision", 0) != expected_revision:
        raise ValueError("The saved pair changed. Reopen the joining-trial choice.")
    trial = transitions._trial(pair, game.clan.age)
    if trial.get("complete") or trial.get("approved"):
        return dict(status="complete")
    incoming = Cat.all_cats.get(trial["incoming_id"])
    if incoming is not first and incoming is not second:
        raise ValueError("The joining cat is not a member of this pair")
    destination = trial["destination"]
    groups = {str(cat.status.group_ID) for cat in (first, second)}
    if (
        destination not in groups
        or destination == str(incoming.status.group_ID)
        or len(groups) != 2
    ):
        raise ValueError("The saved trial destination no longer matches this pair")
    if any(cat.dead or cat.faded or cat.status.is_outsider for cat in (first, second)):
        return dict(status="participants_unavailable")
    if attempting and incoming.not_working():
        return dict(status="applicant_unavailable")
    leader = receiving_leader(game, destination, Cat)
    if (
        leader is None
        or leader.dead
        or leader.faded
        or not leader.status.is_leader
        or Cat.all_cats.get(str(leader.ID)) is not leader
        or str(leader.status.group_ID) != destination
        or leader is incoming
    ):
        return dict(status="leader_unavailable")
    if attempting:
        from . import joining_opportunities as opportunities

        reason = opportunities.admission(
            game,
            pair,
            incoming.history.beginning,
            manual=manual,
            auto_enabled=get_clan_setting("auto trial", default=True) is True,
        )
        if reason != "ready":
            return dict(status=reason)
    elif action == "judge" and trial["next"] != 3:
        return dict(status="trials_pending")
    elif action == "skip_third" and not (
        trial["next"] == 2 and all(t["passed"] for t in trial["tasks"][:2])
    ):
        return dict(status="third_trial_cannot_be_skipped")

    herb_trial = attempting and trial["tasks"][trial["next"]]["id"] == "herbs"
    receipt = None
    crew = []
    medics = []
    plan = None
    if attempting:
        from .joining_briefing import prepare

        prepared = prepare(
            pair, incoming, second if incoming is first else first, leader, Cat, game
        )
        if prepared["status"] != "trial_prepared":
            return dict(status=prepared["status"])
        plan = prepared["plan"]
        receipt = plan["attendance"]
        crew = prepared["crew"]
        medics = prepared["medics"]
        if action == "preview":
            return dict(status="trial_prepared", plan=deepcopy(plan))
        if expected_departure is not None and expected_departure != plan:
            return dict(status="trial_plan_changed")
    participants = list(
        {cat.ID: cat for cat in [first, second, leader, *medics, *crew]}.values()
    )
    with atomic(game, participants, rng=rng):
        pair = deepcopy(pair)
        trial = pair["trials"]
        if action == "attempt":
            trial["tasks"][trial["next"]] = deepcopy(plan["task"])
        previous_leader = trial["leader_id"]
        trial["leader_id"] = leader.ID
        if previous_leader != leader.ID:
            text = f'“I’ll oversee your trials from here,” {leader.name} tells {incoming.name}. “You won’t have to start over.”'
            changes = _credit_exchange(
                incoming, leader, text, {"trust": 2}, {"respect": 1}
            )
            _event(
                game,
                [first, second, leader],
                "cross_clan_trial_leader_changed",
                text,
                dict(
                    previous_leader_id=previous_leader,
                    leader_id=leader.ID,
                    completed_trials=trial["next"],
                    leader_relationship_changes=changes,
                ),
            )
        if action != "attempt":
            result = _judge(
                game,
                pair,
                first,
                second,
                incoming,
                leader,
                rng,
                skip_third=action == "skip_third",
            )
            updated = result["pair"]
        else:
            index = trial["next"]
            pending_task = deepcopy(trial["tasks"][index])
            result = transitions.attempt(
                pair,
                incoming.history.beginning,
                game.clan.age,
                manual=manual,
                auto_enabled=True,
                experience=incoming.experience,
                rng=rng,
                adjustment=plan["preparation"]["adjustment"],
            )
            updated = result["pair"]
            trial = updated["trials"]
            task = trial["tasks"][index]

            incoming.history.beginning = result["beginning"]
            attendance.commit(receipt, [incoming, *crew, *medics], game)
            task["attendance"] = deepcopy(receipt)
            task["location"] = deepcopy(plan["location"])
            task["conditions"] = deepcopy(plan["conditions"])
            task["preparation"] = deepcopy(plan["preparation"])
            if index == 2 and all(t["passed"] for t in trial["tasks"][:2]):
                _event(
                    game,
                    [first, second, leader],
                    "cross_clan_third_trial_chosen",
                    f"“I’ve passed two,” {incoming.name} says. “Give me a chance to pass the third.”",
                    dict(task=pending_task, safer_judgment_alternative_declined=True),
                )
            if task["injured"]:
                from .joining_injuries import apply as apply_injury

                apply_injury(task, incoming, leader, trial, game)

            from wilder_worlds_core.recovery_care import record_activity
            from wilder_worlds_core.hearing_jurisdiction import current_group

            for cat in [incoming, *crew, *medics]:
                record_activity(
                    game,
                    cat,
                    dict(
                        id=receipt["id"],
                        tick=receipt["source"]["tick"],
                        status="completed",
                        kind="joining_trial",
                        group=current_group(cat, game.clan),
                        participants=receipt["source"]["participants"],
                    ),
                )
            _deliver_prey(task, trial, game)
            text = narrative.story(task, incoming, leader, trial, Cat, game, rng)
            if task.get("prey_delivered"):
                from wilder_worlds_core.clan_relations import groups

                label = str(groups(game.clan)[destination].name)
                if not label.endswith("Clan"):
                    label += "Clan"
                text += f" The catch is added to {label}’s fresh-kill pile."
            changes, resentment = _credit_trial(incoming, leader, task, text)
            task["result_text"] = text
            details = dict(
                task=deepcopy(task),
                clan_group=destination,
                success_chance=task["success_chance"],
                injured=task["injured"],
                attempt_moon=game.clan.age,
                resentment_toward_leader=resentment,
                leader_relationship_changes=changes,
            )
            if herb_trial:
                details["medicine_relationship_changes"] = _credit_medicine_trial(
                    incoming, medics, task["performance"], text
                )
            details["companion_relationship_changes"] = _credit_companions(
                incoming, crew, leader, task, text
            )
            if task.get("injury_event"):
                details["injury_help_relationship_changes"] = {
                    cat.ID: _credit_exchange(
                        incoming, cat, text, {"trust": 3, "comfort": 2}, {"comfort": 1}
                    )
                    for cat in crew
                }
            details["field_participants"] = list(receipt["source"]["participants"])
            details["judge_received_result"] = leader.ID
            _event(
                game,
                [incoming, leader, *crew, *medics],
                "cross_clan_trial_result",
                text,
                details,
                clan_group=destination,
            )
            if result["bond_reward_due"]:
                trial["three_pass_reward"] = True
                text = (
                    f"With all three trials behind them, {incoming.name} can finally imagine "
                    f"waking up in the same camp as {second.name if incoming is first else first.name}."
                )
                reward = {
                    "romance": 30,
                    "like": 25,
                    "trust": 25,
                    "comfort": 20,
                    "respect": 20,
                }
                changes = _credit_exchange(first, second, text, reward, reward)
                _event(
                    game,
                    [first, second],
                    "cross_clan_three_trial_bond_reward",
                    text,
                    dict(relationship_changes=changes, trials=deepcopy(trial["tasks"])),
                )
            if result["judgment_due"]:
                judged = _judge(
                    game,
                    updated,
                    first,
                    second,
                    incoming,
                    leader,
                    rng,
                    skip_third=False,
                )
                updated = judged["pair"]
        saved = records.store(
            updated, first, second, expected_revision=expected_revision
        )
        return dict(
            status="attempted" if action == "attempt" else "judged",
            pair=saved,
            final_consent_required=saved["trials"].get("approved") is True,
            message=(_verdict(leader, incoming, saved["trials"])
                     if saved["trials"]["next"] == 3 else ""),
        )

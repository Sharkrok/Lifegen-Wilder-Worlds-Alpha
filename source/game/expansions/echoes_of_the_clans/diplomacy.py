from wilder_worlds_core.services import rank
from .leaders import attending_officials
from .news import _groups
from .social import effect_text, log_exchange, relationship
from .selection import _guard, _authority, selected
from .transaction import changing
from .settings import ACTIONS, QUEUE, gathering_choice
from .state import read, player_group
from .clan_relations import change as change_clan_relations


def defer_native_choice(game, value):
    queued = gathering_choice(value)
    if queued is None:
        return False

    if not {"cat_ID", "player_clan_temper", "success"} <= queued.keys():
        return True
    group = next(
        (
            group
            for group, clan in _groups(game)
            if str(clan.name) == queued["other_clan"]
        ),
        None,
    )
    if group is None:
        return False
    for report in (read(game) or {}).get("reports", []):
        if (
            report.get("flow_version") == 2
            and report.get("phase") == "completed"
            and player_group(report) == "1"
            and report.get("diplomacy_committed")
            and not report.get("delivered")
            and report["delivery_moon"] <= game.clan.age
        ):
            return not attending_officials(report, "1") or not attending_officials(
                report, group
            )
    return False


def _choices(report, game):
    value = report.get("diplomacy", {})
    groups = dict(_groups(game))
    if not isinstance(value, dict) or any(
        group == player_group(report)
        or group not in groups
        or not isinstance(action, str)
        or action not in ACTIONS
        for group, action in value.items()
    ):
        raise ValueError("The saved Gathering diplomatic choices need review")
    return value, groups


def choose(owner, game, identifier, group, action, *, expected_clan, expected_tick):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    _choices(report, game)
    selected(report)
    _authority(report, game)
    if (
        report.get("phase") != "active"
        or not report.get("selection_committed")
        or report.get("diplomacy_committed")
    ):
        raise ValueError("Diplomatic choices are closed for this Gathering")
    if (
        not isinstance(group, str)
        or not isinstance(action, str)
        or action not in ACTIONS
        or group == player_group(report)
        or group not in dict(_groups(game))
        or group not in report.get("attendance", {})
    ):
        raise ValueError("This Gathering diplomatic choice is unavailable")
    if not attending_officials(report, player_group(report)) or not attending_officials(
        report, group
    ):
        raise ValueError("Both Clans need a leader or deputy at the Gathering")
    with changing(owner, game):
        report.setdefault("diplomacy", {})[group] = action
    return report


def _official(rows, group, owner):
    for row in rows:
        cat = owner.all_cats.get(row.get("id"))
        if (
            cat is not None
            and not cat.dead
            and not getattr(cat, "faded", False)
            and not cat.status.is_outsider
            and str(cat.status.group_ID) == group
            and rank(cat) in ("leader", "deputy")
        ):
            return cat
    return None


def _exchange(speaker, target, delta, turn):
    if delta > 0:
        if turn % 3 == 2:
            offer = "There's room beside us tonight. Will you join us?"
            reply = "Gladly. I was hoping for a chance to talk." if delta == 2 else "For a little while, perhaps."
        elif turn % 3 == 1:
            offer = "I'd rather meet your patrols with a greeting than a growl."
            reply = "So would I. I'll tell my Clan." if delta == 2 else "Let's start with a nod and see how that goes."
        else:
            offer = "If trouble comes our way, I'd like us to warn each other."
            reply = "You have my word. We'll look out for you." if delta == 2 else "I'll hear you out. That's all I can promise."
    elif turn % 3 == 2:
        offer = "Does your Clan always let you do all the talking?"
        reply = "They know I won't let you talk over them!" if delta == -3 else "Only when I have something to say."
    elif turn % 3 == 1:
        offer = "Do your patrols need someone to show them where the border is?"
        reply = "Say that again when the truce is over!" if delta == -3 else "We know our side. Mind yours."
    else:
        offer = "You sound awfully bold with the whole Gathering behind you."
        reply = "Come a little closer and see how bold I am!" if delta == -3 else "And you sound tired. Long walk?"
    return f'{speaker.name} turns to {target.name}. “{offer}” {target.name} replies, “{reply}”'


def _apply(game, report, plans):
    report["diplomatic_outcomes"] = []
    for group, clan, speaker, target, action in plans:
        rel = target.relationships.get(speaker.ID)
        opinion = sum(getattr(rel, key, 0) for key in ("like", "trust", "respect")) / 3
        social = getattr(speaker.personality, "sociability", 8)
        aggression = getattr(target.personality, "aggression", 8)
        if action == "befriend":
            delta = 2 if opinion + social - aggression >= 0 else 1
            changes = {
                "like": 4 if delta == 2 else 2,
                "trust": 3 if delta == 2 else 1,
                "respect": 2,
            }
        else:
            delta = -3 if aggression >= 10 or opinion < 0 else -2
            changes = {"like": -5, "trust": -3, "respect": -2}
        turn = report["moon"] + len(report["diplomatic_outcomes"])
        exchange = _exchange(speaker, target, delta, turn)
        changed = change_clan_relations(game, player_group(report), group, delta)
        actual = [
            relationship(speaker, target, changes),
            relationship(target, speaker, changes),
        ]
        row = {
            "ids": [str(speaker.ID), str(target.ID)],
            "changes": actual,
            "text": exchange
            + " "
            + report["labels"][group]
            + " relations "
            + (
                "improve"
                if changed > 0
                else "worsen"
                if changed < 0
                else "remain at their limit"
            )
            + ". "
            + effect_text([str(speaker.name), str(target.name)], actual),
        }
        log_exchange(speaker, target, row["text"])
        report["diplomatic_outcomes"].append(row)
        report.setdefault("social", []).append(row)


def commit(owner, game, identifier, *, expected_clan, expected_tick, settings):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    if report.get("diplomacy_committed"):
        return report
    if report.get("phase") not in ("active", "farewell") or not report.get(
        "selection_committed"
    ):
        raise ValueError("This Gathering is not ready to conclude diplomacy")
    if type(settings) is not dict:
        raise ValueError("Native Gathering settings need an owned dictionary")
    choices, groups = _choices(report, game)
    plans = []
    if report.get("diplomatic_outcomes"):
        raise ValueError("Uncommitted diplomatic outcomes need review before retry")
    resident = player_group(report)
    home_rows = attending_officials(report, resident)
    speaker = _official(home_rows, resident, owner)
    for group, action in choices.items():
        target_rows = attending_officials(report, group)
        if not home_rows or not target_rows:
            continue
        target = _official(target_rows, group, owner)
        if (
            speaker is None
            or target is None
            or not isinstance(report.get("labels", {}).get(group), str)
        ):
            raise ValueError("A Gathering diplomatic representative is unavailable")
        plans.append((group, groups[group], speaker, target, action))
    with changing(owner, game, owned=(settings,)):
        _apply(game, report, plans)
        if (
            resident == "1"
            and (queued := gathering_choice(settings.get(QUEUE))) is not None
        ):
            matching = any(
                queued.get("interaction_type") == action
                and queued.get("other_clan") == str(clan.name)
                for group, clan, speaker, target, action in plans
            )
            if matching:
                settings[QUEUE] = {}
        elif resident != "1":
            from wilder_worlds_core.foreign_leader_den import acknowledge

            for group, clan, speaker, target, action in plans:
                acknowledge(game.clan, resident, group, action)
        report["diplomacy_committed"] = True
    return report

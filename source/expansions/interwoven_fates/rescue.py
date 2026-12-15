from copy import deepcopy
from . import courtship, cross_clan_records as records
from wilder_worlds_core.rescue_rewards import LASTING_GAIN

ENEMY_CHECKS = "brook_enemy_rescue_romance"


def enemies(first, second, game):
    from wilder_worlds_core import clan_relations, clan_wars
    from wilder_worlds_core.hearing_jurisdiction import current_group

    first_group, second_group = (
        current_group(cat, game.clan) for cat in (first, second)
    )
    return (
        first_group is not None
        and second_group is not None
        and first_group != second_group
        and (
            clan_wars.at_war_with(game.clan, first_group, second_group)
            or clan_relations.score(game.clan, first_group, second_group) < 7
        )
    )


def enemy_reward(first, second, game, rng, *, lasting=False):

    from scripts.clan_package.settings import get_clan_setting
    from wilder_worlds_core.rescue_rewards import BUSY
    from .courtship_progress import _affection_gains
    from .event_visibility import courtship_log_line
    from .joining_native import _event
    from .joining_trials import _draw

    if not getattr(game, BUSY, False):
        raise ValueError(
            "Enemy rescue attraction requires the completed rescue transaction"
        )
    if not courtship.valid(first, second, romance=True):
        return ""
    pair = records.find(first, second)
    if pair is not None and pair["stage"] == "ended":
        return ""
    permitted = (
        (not first.mate and not second.mate)
        or second.ID in first.mate
        and first.ID in second.mate
        or get_clan_setting("affair")
    )
    if not permitted:
        return ""
    beginning = first.history.beginning or {}
    seen = beginning.get(ENEMY_CHECKS, [])
    if not isinstance(seen, list) or any(not isinstance(value, str) for value in seen):
        raise ValueError("The saved enemy rescue opportunities need review")
    marker = records.pair_key(first, second) + "|" + str(game.clan.age)
    if marker in seen:
        return ""
    beginning = deepcopy(beginning)
    beginning.setdefault(ENEMY_CHECKS, []).append(marker)
    first.history.beginning = beginning
    chance = (
        0.12
        if first.gender == second.gender
        and (pair is None or pair["stage"] == "friends")
        else 0.35
    )
    if _draw(rng) >= chance:
        return ""
    pair = (
        deepcopy(pair)
        if pair is not None
        else courtship.new_acquaintance(first, second, game.clan.age)
    )
    if pair["stage"] == "friends":
        pair["stage"] = "secret_meetings"
    pair.setdefault("rescue_started_moon", game.clan.age)
    pair = records.store(pair, first, second, expected_revision=pair.get("revision", 0))
    private = not pair["revealed"]
    if private:
        kind = "enemy_rescue_secret_romance"
        text = (
            f"After {first.name} rescues {second.name}, affection grows across enemy Clan boundaries. "
            "They find themselves wanting to meet again in private."
        )
    else:
        kind = "cross_clan_rescue_affection"
        text = f"After {first.name} rescues {second.name}, their already known cross-Clan bond deepens."
    changes = {}
    for (actor, other), romance in zip(
        ((first, second), (second, first)), _affection_gains(rng, True)
    ):
        if lasting:
            romance = max(LASTING_GAIN, romance)
        relation = actor.relationships[other.ID]
        actual = changes[actor.ID] = {}
        for field, amount in dict(
            like=18, trust=12, comfort=12, romance=romance
        ).items():
            before = getattr(relation, field)
            setattr(relation, field, min(100, before + amount))
            actual[field] = getattr(relation, field) - before
        relation.log.append(courtship_log_line(text, actual))
    _event(
        game,
        [first, second],
        kind,
        text,
        dict(
            pair_key=pair["key"],
            chance=chance,
            rescuer=first.ID,
            rescued=second.ID,
            known_to_clans=not private,
            relationship_changes=changes,
        ),
    )

    return ""


def reward(first, second, game, lasting, rng):
    from scripts.clan_package.settings import get_clan_setting

    if not courtship.valid(first, second):
        return ""
    if enemies(first, second, game):
        return enemy_reward(first, second, game, rng, lasting=lasting)
    if rng.random() >= 0.35:
        return ""
    pair = records.find(first, second)
    if pair is None:
        cats = sorted((first, second), key=lambda c: c.ID)
        pair = dict(
            key=records.pair_key(first, second),
            cats=[c.ID for c in cats],
            groups=[str(c.status.group_ID) for c in cats],
            since=game.clan.age,
            stage="friends",
            revealed=False,
            meetings=0,
            revision=0,
            kit_ids=[],
        )
    permitted = (
        (not first.mate and not second.mate)
        or second.ID in first.mate
        or get_clan_setting("affair")
    )
    if permitted and courtship.valid(first, second, romance=True):
        for actor, other in ((first, second), (second, first)):
            rel = actor.relationships[other.ID]
            rel.romance = min(100, rel.romance + (LASTING_GAIN if lasting else 15))
        if pair["stage"] == "friends":
            pair["stage"] = "secret_meetings"
        text = " An unexpected attraction follows them back to their separate Clans."
    else:
        text = " A cross-Clan friendship begins with their shared ordeal."
    records.store(pair, first, second, expected_revision=pair.get("revision", 0))
    return text

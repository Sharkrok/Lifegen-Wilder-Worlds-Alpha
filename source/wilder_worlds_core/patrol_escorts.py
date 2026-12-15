from dataclasses import dataclass
from hashlib import sha256
from html import escape
import random
import re

from . import clan_relations
from .foreign_population import valid, established
from .hearing_jurisdiction import current_group, shunned
from .life_events import brook_record_life
from .rescue_rewards import available


_SOLO = "gen_bord_scent2"
_AUTHORED = {
    "gen_bord_scent1": "b761ad7f2276a89662211dc3f68616b8d76f4234120934386ad023d2063becbf",
    _SOLO: "8128fd62901d377f77a492458bfb21d5e3a02bfe23319bca8e48a3642079e6d1",
}
_LINK = "WWESCORTPROFILE"
_NAME = "WWESCORTNAME"
_HISTORY = "Foreign warrior escort"
_DOG_ATTACK = (
    "m_c died of injuries inflicted by a dog.",
    "m_c was scarred after being attacked by a dog.",
)
_TRACKS_SCAR = "m_c followed the scent of a trespassing cat and was scarred by a dog."
_DOG_WOUND_CAUSES = {
    _DOG_ATTACK,
    (
        "m_c died of an injury inflicted by a dog.",
        "m_c was scarred after a dog nipped {PRONOUN/m_c/poss} ear.",
    ),
    (
        _DOG_ATTACK[0],
        "m_c followed the scent of a trespassing cat and {VERB/m_c/were/was} scarred by a dog.",
    ),
    ("m_c died from injuries inflicted by a dog.", _TRACKS_SCAR),
    ("m_c died of injuries sustained in a fight with a dog.", _TRACKS_SCAR),
    (_DOG_ATTACK[0], _TRACKS_SCAR),
    (
        "m_c died of injuries inflicted by a big dog.",
        "m_c was scarred defending the Clan against a dog.",
    ),
    (_DOG_ATTACK[0], "m_c was scarred defending the Clan against a dog."),
    (
        "m_c died of injuries inflicted by a small dog.",
        "m_c got a scar from a fight with a small dog, but {PRONOUN/m_c/subject} always {VERB/m_c/say/says} it was a huge dog.",
    ),
    (
        "m_c died of injuries inflicted by a large dog.",
        "m_c was scarred while defending the Clan against a dog.",
    ),
}


@dataclass(frozen=True)
class Escort:
    outcome: object
    cat: object
    patrol_group: str
    source_group: str
    condition: str
    episode: str
    created: bool
    cause: str = "dog"


def authored(patrol, outcome):
    expected = _AUTHORED.get(patrol.patrol_event.patrol_id)
    return bool(
        expected
        and outcome.success
        and not outcome.antagonize
        and sha256(outcome.text.encode()).hexdigest() == expected
    )


def _border_pair(patrol, actor, world, owner):
    home = current_group(actor, world)
    if (
        home is None
        or not any(member is actor for member in patrol.patrol_cats)
        or any(
            owner.all_cats.get(member.ID) is not member
            or not available(member)
            or current_group(member, world) != home
            for member in patrol.patrol_cats
        )
    ):
        return None
    neighbor = patrol.other_clan
    group = next(
        (key for key, clan in clan_relations.groups(world).items() if clan is neighbor),
        None,
    )
    if group is None or group == home:
        return None
    route = getattr(patrol, "_ww_territory_route", None)
    if route is not None:
        site = route["site"]
        if (
            site["category"] != "border"
            or site.get("kind") != "clan"
            or site.get("neighbor") != group
            or route["residence"]["group"] != home
            or route["neighbor"] is not neighbor
        ):
            return None
    return home, group


def allowed(patrol, outcome, game, owner):
    if not authored(patrol, outcome):
        return True
    pair = _border_pair(patrol, outcome.stat_cat, game.clan, owner)
    if pair is None:
        return False
    group = pair[1]
    if not established(game.clan, group):
        return True
    return any(
        _active_wound(cat, game) is not None or new_wound_allowed(cat)
        for cat in residents(outcome.stat_cat, group, game, owner)
    )


def residents(actor, group, game, owner):
    return [
        cat
        for cat in owner.all_cats.values()
        if valid(cat, actor, group, "warrior")
        and available(cat)
        and not cat.example
        and not cat.status.is_lost(group)
        and not shunned(cat, group)
    ]


def new_wound_allowed(cat):
    return not cat.not_working() and "bite-wound" not in cat.injuries


def _active_wound(cat, game):
    from integration.core_features.journal import digest

    if not cat.not_working():
        return None
    for condition, injury in cat.injuries.items():
        if (
            injury.get("severity") != "severe"
            or injury.get("moon_start") != game.clan.age
        ):
            continue
        history = cat.history.get_possible_history(condition)
        if history is None or history.get("other_cat") is not None:
            continue
        cause = history.get("death_text"), history.get("scar_text")
        if cause not in _DOG_WOUND_CAUSES:
            continue
        episode = digest([str(cat.ID), condition, injury["moon_start"], *cause])
        if any(
            row.get("kind") == _HISTORY
            and row.get("details", {}).get("injury_episode") == episode
            for row in (cat.history.beginning or {}).get("brook_life_events", ())
        ):
            continue
        return condition, episode
    return None


def _introduce(actor, group, game, owner):
    from .foreign_population_native import introduce
    from .population_transaction import creating

    def injure(cat):
        cat.get_injured(
            "bite-wound",
            severity="severe",
            event_triggered=True,
            allow_additional=False,
        )
        cat.history.add_possible_history(
            "bite-wound", death_text=_DOG_ATTACK[0], scar_text=_DOG_ATTACK[1]
        )
        wound = _active_wound(cat, game)
        if wound is None:
            raise ValueError("The border participant lacks the dog wound.")
        return cat, wound

    if not established(game.clan, group):
        with creating(owner, game, random):
            return injure(introduce(actor, group, "warrior", owner, game))

    candidates = [
        cat for cat in residents(actor, group, game, owner) if new_wound_allowed(cat)
    ]
    if not candidates:
        raise ValueError(
            "No saved neighboring warrior is available for the dog encounter"
        )
    from .object_graph import Graph

    graph = Graph()
    stream = random.getstate()
    pending_exists = hasattr(game, "_ww_pending_acute")
    pending = getattr(game, "_ww_pending_acute", None)
    graph.visit(pending)
    try:
        cat = random.choice(candidates)
        graph.object(cat)
        graph.object(cat.history)
        return injure(cat)
    except BaseException:
        graph.restore()
        random.setstate(stream)
        if pending_exists:
            game._ww_pending_acute = pending
        elif hasattr(game, "_ww_pending_acute"):
            delattr(game, "_ww_pending_acute")
        raise


def _saved_injury(patrol, outcome, game, owner):

    from . import border_patrol_cast as casting
    from .services import optional_callback
    from json import dumps
    from integration.quarter_moon.native_health import KEY as health_key

    pair = _border_pair(patrol, outcome.stat_cat, game.clan, owner)
    selected = patrol.chosen_lifegen_cats
    away = optional_callback(game, "native.camp.away_on_journey")
    if (
        pair is None
        or len(selected) != 1
        or not casting.valid_role("wounded", selected, pair[1], owner, game.clan, away)
    ):
        raise ValueError("The selected injured border cat is no longer available")
    cat = selected[0]
    condition, row = next(
        (name, row)
        for name, row in cat.injuries.items()
        if row.get("severity") in ("major", "severe")
    )
    onset = row.get(health_key, {}).get("recovery", {}).get("onset")
    episode = sha256(
        dumps(
            [cat.ID, condition, row["moon_start"], onset],
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    prior = getattr(patrol, "_ww_foreign_escort", None)
    if prior is not None and prior.outcome is outcome:
        if prior.cat is not cat or prior.episode != episode:
            raise ValueError("The selected border injury changed")
        return prior
    result = Escort(outcome, cat, *pair, condition, episode, False, "existing injury")
    patrol._ww_foreign_escort = result
    return result


def prepare(patrol, outcome, game, owner):
    from . import border_patrol_cast as casting

    if (
        outcome.success
        and not outcome.antagonize
        and casting.authored(patrol.patrol_event)
        and patrol.patrol_event.patrol_id in casting.SCENT_TRAILS
        and casting.outcome_role(outcome) == "wounded"
    ):
        text = re.sub(r"(?<![\w/])r_c:0(?![\w/])", _LINK, outcome.text)
        return text, _saved_injury(patrol, outcome, game, owner)
    if not authored(patrol, outcome):
        return outcome.text, None
    actor = outcome.stat_cat
    pair = _border_pair(patrol, actor, game.clan, owner)
    if pair is None:
        raise ValueError("The wounded warrior has no registered neighboring Clan.")
    home, group = pair
    prior = getattr(patrol, "_ww_foreign_escort", None)
    if prior is not None and prior.outcome is outcome:
        if (
            (prior.patrol_group, prior.source_group) != pair
            or owner.all_cats.get(prior.cat.ID) is not prior.cat
            or not available(prior.cat)
            or current_group(prior.cat, game.clan) != group
        ):
            raise ValueError("The wounded warrior is no longer at this border.")
        escort = prior
    else:
        candidates = []
        for cat in residents(actor, group, game, owner):
            if (wound := _active_wound(cat, game)) is not None:
                candidates.append((cat, wound))
        cat, (condition, episode) = (
            random.choice(candidates)
            if candidates
            else _introduce(actor, group, game, owner)
        )
        escort = Escort(outcome, cat, home, group, condition, episode, not candidates)
        patrol._ww_foreign_escort = escort

    opening = (
        "s_c follows"
        if patrol.patrol_event.patrol_id == _SOLO
        else "The patrol follows"
    )
    closing = (
        f"s_c helps {_NAME} back across the border."
        if patrol.patrol_event.patrol_id == _SOLO
        else f"s_c insists on helping, and the patrol escorts {_NAME} back to the border."
    )
    text = (
        f"{opening} the scent and finds {_LINK}, a wounded warrior from o_c_n. "
        "A dog chased them into c_n territory. The dog is gone, but they cannot make it back alone. "
        f"{closing}"
    )
    return text, escort


def render(text, escort, profile_link):
    if escort is None:
        return text
    return text.replace(_LINK, profile_link(escort.cat)).replace(
        _NAME, escape(str(escort.cat.name))
    )


def diplomacy(patrol, escort, game, apply):
    if escort is None:
        return apply(patrol)
    clan = game.clan
    pair = escort.patrol_group, escort.source_group
    before = clan_relations.score(clan, *pair)
    result = apply(patrol)
    if clan_relations.score(clan, *pair) != before:
        return result
    if before == 30:
        return ""
    neighbor = str(patrol.other_clan.name).removesuffix("Clan")
    return f"The escort earns goodwill with {neighbor}Clan."


def finish(patrol, escort, game):
    if escort is None:
        return
    cat = escort.cat
    party = [member for member in patrol.patrol_cats if available(member)]
    patrol.chosen_lifegen_cats = list(dict.fromkeys([*patrol.chosen_lifegen_cats, cat]))
    patrol._ww_patrol_rescue_pairs = [(member.ID, cat.ID) for member in party]
    clan = game.clan
    location = clan_relations.groups(clan)[escort.patrol_group].name
    details = dict(
        condition=escort.condition,
        injury_episode=escort.episode,
        cause=escort.cause,
        patrol_clan_id=escort.patrol_group,
        other_clan_id=escort.source_group,
        event_id=patrol.patrol_event.patrol_id,
        created_here=escort.created,
    )
    if escort.created:
        brook_record_life(
            [cat],
            clan.age,
            location,
            "Dog attack before border encounter",
            f"{cat.name} was injured by a dog before the patrol found them.",
            details,
            key="patrol-dog-wound:" + escort.episode,
        )
    names = " and ".join(str(member.name) for member in party)
    brook_record_life(
        [*party, cat],
        clan.age,
        location,
        _HISTORY,
        f"{names} helped {cat.name} back to the border.",
        details,
        key="patrol-escort:" + escort.episode,
    )

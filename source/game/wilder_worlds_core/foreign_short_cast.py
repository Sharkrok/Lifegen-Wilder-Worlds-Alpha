from dataclasses import dataclass
from copy import deepcopy
from itertools import groupby
from functools import wraps

from . import foreign_population as population
from . import hostile_border_injuries as border_injuries
from . import foreign_herb_aid as herb_aid
from . import omen_consultations
from .clan_relations import groups
from .clan_wars import target_group
from .hearing_jurisdiction import current_group, member, shunned
from .life_events import brook_record_life
from .services import optional_callback, rank


@dataclass(frozen=True)
class Scene:
    role: str
    text: str
    outgoing: tuple = (("like", 3), ("trust", 3))
    incoming: tuple = (("like", 3), ("trust", 3))
    representative: bool = False
    graduate: bool = False
    existing_only: bool = True


RIVAL = "gen_misc_any_scandalous_other_clan3"
TEMPORARY_APPRENTICE = "gen_misc_any_nothostile_otherclanapp1"
CONVERSATIONS = frozenset(
    ("gen_misc_any_scandalous_other_clan4", "gen_misc_any_scandalous_other_clan5")
)
SHARED = (("like", 3), ("trust", 4), ("respect", 4))
REFUSED = (("like", -3), ("trust", -3))
SCENES = {
    TEMPORARY_APPRENTICE: Scene(
        "apprentice",
        "n_c:0, an apprentice of o_c_n, asks n_c:1 to join c_n. "
        "n_c:0 stays for only a few days before sheepishly requesting to return home.",
        (("like", 1), ("trust", 1)),
        (("like", 1), ("comfort", 1)),
        representative=True,
    ),
    RIVAL: Scene(
        "rival",
        "m_c races along the border with {PRONOUN/m_c/poss} rival, n_c:0 of o_c_n.",
        (("like", 2), ("respect", 3)),
        (("like", 2), ("respect", 3)),
    ),
    "gen_misc_any_scandalous_other_clan4": Scene(
        "cat",
        "m_c argues with n_c:0 of o_c_n. Both cats bristle, and their exchange nearly becomes a fight.",
        (("like", -6), ("trust", -5), ("comfort", -3)),
        (("like", -6), ("trust", -5), ("comfort", -3)),
        existing_only=True,
    ),
    "gen_misc_any_scandalous_other_clan5": Scene(
        "cat",
        "m_c speaks calmly with n_c:0 of o_c_n at the border. They listen to each other before parting.",
        (("like", 3), ("trust", 3), ("comfort", 2)),
        (("like", 3), ("trust", 3), ("comfort", 2)),
        existing_only=True,
    ),
    "gen_misc_any_medicinecatotherclan2": Scene(
        "medicine cat",
        "m_c visits o_c_n to compare an account with n_c:0, a medicine cat there.",
        (("trust", 3), ("respect", 3)),
        (("trust", 3), ("respect", 3)),
    ),
    "gen_misc_any_medicinecatotherclan3": Scene(
        "medicine cat",
        "m_c visits o_c_n to congratulate n_c:0 on becoming a full medicine cat.",
        SHARED,
        SHARED,
        graduate=True,
    ),
    "gen_misc_any_medicinecatscandolous1": Scene(
        "medicine cat",
        "m_c loudly bickers with n_c:0, a medicine cat of o_c_n.",
        REFUSED,
        REFUSED,
    ),
    "gen_misc_herb_anyallyrequest1": Scene(
        "medicine cat",
        "n_c:0, a medicine cat of o_c_n, asks n_c:1 whether c_n has given_herb to spare. n_c:1 explains that the Clan has too little to share.",
        (("trust", 1),),
        (("trust", 1),),
        True,
    ),
    "gen_misc_herb_anyallyrequest2": Scene(
        "medicine cat",
        "n_c:0, a medicine cat of o_c_n, asks n_c:1 for given_herb to treat illness back in o_c_n. n_c:1 turns n_c:0 away, saying c_n has too little to spare.",
        (("respect", -1),),
        REFUSED,
        True,
    ),
    "gen_misc_herb_anyallyrequest3": Scene(
        "medicine cat",
        "n_c:0, a medicine cat of o_c_n, asks n_c:1 for given_herb. n_c:1 agrees, sharing some of c_n’s supplies with their allies.",
        SHARED,
        SHARED,
        True,
    ),
    "gen_misc_herb_anyallyrequest4": Scene(
        "medicine cat apprentice",
        "n_c:0, a medicine cat apprentice of o_c_n, asks n_c:1 for given_herb. n_c:0 will not say why their Clan needs it, but n_c:1 still agrees to share.",
        (("trust", -1), ("respect", 1)),
        SHARED,
        True,
    ),
    "gen_misc_herb_anyallyrequest5": Scene(
        "medicine cat",
        "n_c:0, a medicine cat of o_c_n, asks n_c:1 for given_herb. c_n has barely enough for its own cats, and n_c:1 declines to share.",
        (("comfort", -1),),
        (("trust", -2),),
        True,
    ),
    "gen_misc_herb_anyallyrequest6": Scene(
        "medicine cat apprentice",
        "n_c:0, a medicine cat apprentice of o_c_n, asks n_c:1 for given_herb without explaining why it is needed. n_c:1 refuses to share c_n’s scarce supplies.",
        (("trust", -2),),
        REFUSED,
        True,
    ),
    "gen_misc_herb_anyallyrequeslungwort1": Scene(
        "medicine cat apprentice",
        "n_c:0, a medicine cat apprentice of o_c_n, comes to c_n’s camp pleading for lungwort to help with yellowcough. n_c:1 shares some of the Clan’s extra lungwort.",
        SHARED,
        SHARED,
        True,
    ),
    "gen_misc_herb_anyallyrequeslungwort2": Scene(
        "medicine cat",
        "n_c:0, a medicine cat of o_c_n, asks n_c:1 for lungwort to treat yellowcough. n_c:1 agrees to share c_n’s extra supplies.",
        SHARED,
        SHARED,
        True,
    ),
    "gen_misc_herb_anyallyrequeslungwort3": Scene(
        "medicine cat apprentice",
        "n_c:0, a medicine cat apprentice of o_c_n, comes to c_n’s camp pleading for lungwort to help with yellowcough. n_c:1 has none that c_n is willing to share.",
        (("comfort", -1),),
        REFUSED,
        True,
    ),
    "gen_misc_herb_anyallyrequeslungwort4": Scene(
        "medicine cat",
        "n_c:0, a medicine cat of o_c_n, asks n_c:1 for lungwort to treat yellowcough. With too little to spare, n_c:1 declines to share.",
        (("comfort", -1),),
        REFUSED,
        True,
    ),
    "gen_misc_herb_anyallyaid1": Scene(
        "medicine cat",
        "With c_n’s herb stores running low, m_c asks n_c:0, a medicine cat of o_c_n, for aid. n_c:0 shares some of the allied Clan’s excess herbs, and m_c brings them home.",
        SHARED,
        SHARED,
    ),
    "gen_misc_herb_anyallyaid2": Scene(
        "medicine cat",
        "lead_name hears from med_name that c_n is low on herbs. m_c is sent to bargain with n_c:0, a medicine cat of o_c_n, who agrees to spare some supplies. m_c brings the herbs back to c_n.",
    ),
    "gen_misc_herb_anyallyaid3": Scene(
        "medicine cat",
        "lead_name hears from med_name that c_n is low on herbs. m_c is sent to bargain with n_c:0, a medicine cat of o_c_n, who agrees to spare some supplies. m_c brings the herbs back to c_n.",
    ),
    "gen_misc_herb_anyallyaid4": Scene(
        "leader",
        "At the last Gathering, m_c asked n_c:0, the leader of o_c_n, for herbs. n_c:0 agreed to help. Now m_c collects the herbs and brings them back to c_n.",
        SHARED,
        SHARED,
    ),
    "gen_misc_herb_anyallyaid5": Scene(
        "medicine cat",
        "At the last Gathering, m_c told n_c:0, a medicine cat of o_c_n, about c_n’s dwindling herb stores. Now n_c:0 brings extra herbs to c_n.",
        SHARED,
        SHARED,
    ),
}


HISTORY_PLACES = {
    border_injuries.IDENTIFIER: "border",
    border_injuries.TORN_EAR: "border",
    border_injuries.COASTAL: "home_coast",
    TEMPORARY_APPRENTICE: "home_visit",
    RIVAL: "border",
    "gen_misc_any_scandalous_other_clan4": "meeting",
    "gen_misc_any_scandalous_other_clan5": "border",
    "gen_misc_any_medicinecatotherclan2": "foreign_visit",
    "gen_misc_any_medicinecatotherclan3": "foreign_visit",
    "gen_misc_any_medicinecatscandolous1": "meeting",
    **{
        name: "home_visit"
        for name in (
            *(f"gen_misc_herb_anyallyrequest{i}" for i in range(1, 7)),
            *(f"gen_misc_herb_anyallyrequeslungwort{i}" for i in range(1, 5)),
        )
    },
    **{f"gen_misc_herb_anyallyaid{i}": "return_home" for i in range(1, 5)},
    "gen_misc_herb_anyallyaid5": "home_delivery",
}


def history_place(identifier, local, visitor, game):
    clans = groups(game.clan)
    home, other = (current_group(cat, game.clan) for cat in (local, visitor))
    if home is None or other is None or home == other:
        return None
    kind = HISTORY_PLACES[identifier]
    names = {group: str(clans[group].name) for group in (home, other)}
    host = (
        other
        if kind == "foreign_visit"
        else home
        if kind in ("home_visit", "return_home", "home_delivery", "home_coast")
        else None
    )
    if host is not None:
        label = names[host]
        if kind == "home_coast":
            label = label.removesuffix("Clan") + "Clan coast"
    else:
        full = lambda name: name if name.endswith("Clan") else name + "Clan"
        label = " / ".join(full(names[group]) for group in (home, other))
        if kind == "border":
            label += " border"
    return dict(
        schema=1,
        kind=kind,
        groups=[home, other],
        names=names,
        host_group=host,
        label=label,
    )


def resident_frame(actor, game, owner):
    from .resident_misc import Residence

    group = current_group(actor, game.clan)
    frame = Residence(game, owner, group, groups(game.clan))
    frame.officials = {
        alias: cat
        if cat is not None and not shunned(cat, group) and not cat.not_working()
        else None
        for alias, cat in frame.officials.items()
    }
    return frame


def install_residence(cls, game, owner):

    if cls.__dict__.get("_ww_named_foreign_residence", False):
        return
    native = cls.execute_event

    @wraps(native)
    def resident(event, other_clan=None, *, injury_residence=None):
        group = current_group(event.main_cat, game.clan)
        if (
            (event.event_id not in SCENES and event.event_id != border_injuries.COASTAL)
            or group in (None, "1")
            or injury_residence is not None
        ):
            return native(event, other_clan, injury_residence=injury_residence)
        from .residence_resources import medical_scope

        frame = resident_frame(event.main_cat, game, owner)
        target = next(
            (
                target
                for target in frame.neighbors
                if target.group_ID == target_group(game.clan, other_clan)
            ),
            None,
        )
        if target is None:
            return None
        with medical_scope(game, event.main_cat):
            return native(event, target, injury_residence=frame)

    class WithheldRequest(Exception):
        pass

    @wraps(native)
    def execute(event, other_clan=None, *, injury_residence=None):
        if event.event_id not in herb_aid.REQUESTS | herb_aid.YELLOWCOUGH_REQUESTS | {
            omen_consultations.EVENT
        }:
            return resident(event, other_clan, injury_residence=injury_residence)
        from .leadership_journey import savepoint
        from .object_graph import Graph
        import random

        graph = Graph()
        graph.object(event)

        graph.object(game.clan.herb_supply)
        for clan in groups(game.clan).values():
            graph.object(clan)
        before = len(game.cur_events_list)
        try:
            with savepoint(owner, game, random):
                result = resident(event, other_clan, injury_residence=injury_residence)
                if len(game.cur_events_list) == before:
                    raise WithheldRequest()
                consultation = getattr(event, "_ww_omen_consultation", None)
                if consultation is not None and game.clan.your_cat.ID not in (
                    consultation["source"]["speaker"],
                    consultation["source"]["listener"],
                ):
                    game.cur_events_list.remove(game.cur_events_list[before])
                return result
        except WithheldRequest:
            graph.restore()
            return None
        except BaseException:
            graph.restore()
            raise

    cls.execute_event = execute
    native_history = cls.handle_death_history

    @wraps(native_history)
    def death_history(event, *, clan=None):
        return border_injuries.death_history(
            event, lambda: native_history(event, clan=clan), game
        )

    cls.handle_death_history = death_history
    cls._ww_named_foreign_residence = True


def named(event):
    return event.event_id in border_injuries.EVENTS or event.event_id in SCENES


def usable(cat, group, game):
    away = optional_callback(game, "native.camp.away_on_journey")
    return (
        member(cat, group)
        and not getattr(cat, "example", False)
        and not shunned(cat, group)
        and not cat.status.is_lost(group)
        and not cat.not_working()
        and (away is None or not away(cat))
    )


def recent_graduate(cat):
    history = cat.status.group_history
    return (
        len(history) >= 2
        and rank(cat) == "medicine cat"
        and history[-1]["moons_as"] <= 1
        and str(history[-2]["rank"]) == "medicine cat apprentice"
    )


def available(event, actor, target, owner, game):

    if event.event_id in border_injuries.EVENTS:
        return border_injuries.available(event, actor, target, owner, game)
    if (
        event.event_id not in CONVERSATIONS | herb_aid.GATHERING
        and event.event_id != TEMPORARY_APPRENTICE
    ):
        return True
    group = target_group(game.clan, target)
    own = current_group(actor, game.clan)
    if group is None or own is None or group == own or not usable(actor, own, game):
        return False
    if event.event_id == TEMPORARY_APPRENTICE and not any(
        rank(cat) in ("leader", "deputy") and cat.moons >= 6 and usable(cat, own, game)
        for cat in owner.all_cats.values()
    ):
        return False
    known, pool = population.select(
        actor, group, SCENES[event.event_id].role, 1, owner.all_cats
    )
    candidates = [
        cat
        for cat in (*known, *pool)
        if usable(cat, group, game)
        and (
            event.event_id != TEMPORARY_APPRENTICE
            or str(getattr(cat, "age", "")) == "adolescent"
        )
    ]
    return bool(herb_aid.gathering_candidates(event, actor, candidates, game))


def local_representative(event, group, owner, game, rng):
    offices = (
        ("leader", "deputy")
        if getattr(event, "event_id", None) == TEMPORARY_APPRENTICE
        else ("medicine cat", "medicine cat apprentice", "leader", "deputy", "warrior")
    )
    for office in offices:
        pool = [
            cat
            for cat in owner.all_cats.values()
            if rank(cat) == office and cat.moons >= 6 and usable(cat, group, game)
        ]
        if pool:
            return (
                event.main_cat
                if any(cat is event.main_cat for cat in pool)
                else rng.choice(pool)
            )
    return None


def contact(event, scene, target, owner, game, rng):
    group = target_group(game.clan, target)
    actor = event.main_cat
    if group is None or group == current_group(actor, game.clan):
        return None
    known, pool = population.select(actor, group, scene.role, 1, owner.all_cats)
    existing = [*known, *pool]
    eligible = {
        cat.ID for cat in herb_aid.gathering_candidates(event, actor, existing, game)
    }
    acceptable = lambda cat: (
        usable(cat, group, game)
        and (not scene.graduate or recent_graduate(cat))
        and cat.ID in eligible
        and (
            event.event_id != TEMPORARY_APPRENTICE
            or str(getattr(cat, "age", "")) == "adolescent"
        )
    )
    preferred = [cat for cat in known if acceptable(cat)]
    if not preferred:
        available = [cat for cat in pool if acceptable(cat)]
        if available:
            preferred = [rng.choice(available)]

    if not preferred and (
        existing or scene.graduate or scene.role == "leader" or scene.existing_only
    ):
        return None
    from .foreign_population_native import pick

    actual = groups(game.clan)[group]
    participants = pick(
        actor, actual, scene.role, 1, owner, game, rng, preferred=preferred
    )
    return participants[0] if participants else None


def prepare_supplies(event, game, rng, *, translate=None):

    if "given_herb" not in event.text:
        return True
    template = getattr(event, "_ww_named_supply_template", None)
    if template is None:
        template = event._ww_named_supply_template = deepcopy(event.supplies)
    supplies = deepcopy(template)
    blocks = [block for block in supplies if block["type"] == "any_herb"]
    if len(blocks) != 1:
        return False
    (block,) = blocks
    stock = game.clan.herb_supply
    herbs = [
        herb
        for herb in stock.entire_supply
        if (
            "always" in block["trigger"]
            or stock.get_herb_rating(herb) in block["trigger"]
        )
        and ("reduce" not in block["adjust"] or stock.total_of_herb(herb) > 0)
    ]
    if not herbs:
        return False
    herb = rng.choice(herbs)
    if translate is None:
        import i18n

        translate = lambda value: i18n.t("conditions.herbs." + value, count=2)
    event.text = event.text.replace("given_herb", translate(herb))
    block["type"] = herb
    event.supplies = supplies
    return True


def bind(event, target, owner, game, rng):
    if event.event_id in border_injuries.EVENTS:
        return border_injuries.bind(event, target, owner, game, rng)
    event._ww_foreign_short = None
    event._ww_foreign_short_place = None
    scene = SCENES[event.event_id]
    group = current_group(event.main_cat, game.clan)
    temporary_visit = (
        event.event_id == TEMPORARY_APPRENTICE
        and event.new_cat_attributes == [["meeting", "clancat", "age:adolescent"]]
    )
    if (
        target is None
        or group is None
        or event.new_cat_attributes
        and not temporary_visit
    ):
        return False
    if scene.existing_only and not available(
        event, event.main_cat, target, owner, game
    ):
        return False
    local = (
        local_representative(event, group, owner, game, rng)
        if scene.representative
        else event.main_cat
    )
    if local is None or not usable(local, group, game):
        return False
    event.text = scene.text
    visitor = contact(event, scene, target, owner, game, rng)
    if visitor is None:
        return False
    if not herb_aid.prepare_request(event, local, visitor, owner, game, rng):
        return False
    if not omen_consultations.prepare(event, local, visitor, owner, game, rng):
        return False
    if not prepare_supplies(event, game, rng):
        return False
    place = history_place(event.event_id, local, visitor, game)
    if place is None:
        return False
    if not herb_aid.prepare(event, local, visitor, game, rng):
        return False
    event.new_cats.append([visitor])
    if scene.representative:
        event.new_cats.append([local])
    for cat in (visitor, local):
        if cat.ID not in event.all_involved_cat_ids:
            event.all_involved_cat_ids.append(cat.ID)
    if "other_clans" not in event.types:
        event.types.append("other_clans")
    event._ww_foreign_short = local, visitor
    event._ww_foreign_short_place = place
    return True


def relationships(event):
    if event.event_id in border_injuries.EVENTS:
        return border_injuries.relationships(event)
    participants = getattr(event, "_ww_foreign_short", None)
    if not participants:
        return []

    for cat in participants:
        if cat.ID not in event.all_involved_cat_ids:
            event.all_involved_cat_ids.append(cat.ID)
    scene = SCENES[event.event_id]
    local = "n_c:1" if scene.representative else "m_c"
    result = []
    for source, target, effects in (
        (local, "n_c:0", scene.outgoing),
        ("n_c:0", local, scene.incoming),
    ):
        for amount, rows in groupby(
            sorted(effects, key=lambda row: row[1]), key=lambda row: row[1]
        ):
            result.append(
                dict(
                    cats_from=[source],
                    cats_to=[target],
                    values=[field for field, _ in rows],
                    amount=amount,
                    log={"cats_from": event.text},
                )
            )
    return result


def remember(event, game):
    if event.event_id in border_injuries.EVENTS:
        return border_injuries.remember(event, game)
    participants = getattr(event, "_ww_foreign_short", None)
    if participants is None:
        return
    from integration.quarter_moon.clock import Calendar

    now = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    place = getattr(event, "_ww_foreign_short_place", None)
    if place is None:
        place = history_place(event.event_id, *participants, game)
    if place is None:
        raise ValueError("The encounter lost its actual Clan location.")

    key = (
        f"short_conversation|{now.tick}|{event.event_id}|{participants[0].ID}|{participants[1].ID}"
        if event.event_id in CONVERSATIONS
        else f"{game.clan.name}|{now.moon}|Cross-Clan encounter|"
        + "|".join(dict.fromkeys(str(cat.ID) for cat in participants))
        + "|"
        + event.text
    )
    brook_record_life(
        participants,
        now.moon,
        place["label"],
        "Cross-Clan encounter",
        event.text,
        dict(
            event=event.event_id,
            contact_group=str(participants[1].status.group_ID),
            ww_tick=now.tick,
            encounter_location=place,
            **herb_aid.details(event),
            **herb_aid.request_details(event),
            **omen_consultations.details(event),
        ),
        key=key,
    )
    herb_aid.remember_request(event)
    omen_consultations.remember(event, game)

from random import choice
import re

from .clan_relations import groups
from .hearing_jurisdiction import current_group, official, shunned
from .services import optional_callback, rank


CONTACT = "r_c:0"
HOSTILE = "gen_bord_otherclan_hostile1"
HOSTILE_TEAM = "gen_bord_otherclan_hostile2"
HOSTILE_MEETINGS = frozenset((HOSTILE, HOSTILE_TEAM))
QUARREL = "gen_bord_dislike2"
SHIPWRECK = "bch_bord_greenleaf_ship1"
NO_WITNESS = "no border witness"
RABBIT_ENCOUNTERS = frozenset(
    (
        "gen_bord_otherclan_rabbit1",
        "gen_bord_otherclan_allies2",
        "gen_bord_otherclan_hostile3",
    )
)
AMBUSHES = frozenset(
    ("gen_bord_ambush_hostile_disaster1", "gen_bord_ambush_hostile_disaster2")
)
SCENT_TRAILS = frozenset(
    (
        "gen_bord_scent1",
        "gen_bord_scent2",
        "gen_bord_scent_allies1",
        "gen_bord_scent_allies2",
        "gen_bord_scent_hostile1",
        "gen_bord_scent_hostile2",
    )
)
SCENT_RIVALS = "gen_bord_scent_hostile_dislikelocked1"
SOLO_BORDERS = frozenset(
    f"{biome}_bord_soloneutral1"
    for biome in ("bch", "dst", "fst", "mtn", "pln", "wtlnd")
)
SOLO_HOSTILE_BORDERS = frozenset(
    f"{biome}_bord_solohostile1" for biome in ("bch", "fst", "mtn", "pln", "wtlnd")
)
SOLO_ALLIED_BORDER = "gen_bord_solo_allies1"
SOLO_BORDER_OFFICIALS = SOLO_HOSTILE_BORDERS | {SOLO_ALLIED_BORDER}
HERB_BORDERS = frozenset(f"gen_med_borderherb{number}" for number in (1, 2, 3))
APPRENTICE_MISSION = "gen_bord_appmission"
BADGER_WARNING = "gen_border_otherclan_badger1"
SECRET_MATES = "gen_border_romeo_and_juliet"
BORDER_EXILE = "gen_bord_hostile_otherclanexile1"
BORDER_RECRUIT = "gen_bord_app_otherclanapp1"
ADMIT_APPRENTICE = "admit apprentice"
FOUNDLING_ENCOUNTERS = frozenset(("gen_bord_newkit1", "gen_bord_newkit5"))
KIT_ENCOUNTERS = frozenset(
    f"gen_bord_{standing}_otherclankits1"
    for standing in ("neutral", "allies", "hostile")
)
OUTCOME_CASTS = (
    SCENT_TRAILS
    | SOLO_BORDERS
    | SOLO_BORDER_OFFICIALS
    | HERB_BORDERS
    | {
        APPRENTICE_MISSION,
        BADGER_WARNING,
        SECRET_MATES,
        BORDER_EXILE,
        QUARREL,
        SHIPWRECK,
    }
)
HIDDEN_CONTACT = RABBIT_ENCOUNTERS | AMBUSHES | OUTCOME_CASTS | {SCENT_RIVALS}
REQUIRES_AUTHORED = (
    {SECRET_MATES, BORDER_EXILE, BORDER_RECRUIT, QUARREL, SHIPWRECK}
    | FOUNDLING_ENCOUNTERS
    | SOLO_BORDER_OFFICIALS
)
MEETINGS = (
    HOSTILE_MEETINGS
    | HIDDEN_CONTACT
    | KIT_ENCOUNTERS
    | REQUIRES_AUTHORED
    | {
        "gen_bord_otherclan1",
        "gen_bord_otherclan_allies1",
    }
)
ADULT_RANKS = frozenset(("warrior", "deputy", "leader"))


def authored(event):
    constraints = getattr(event, "lifegen_cat_constraints", None) or {}
    return (
        getattr(event, "patrol_id", None) in MEETINGS
        and constraints.get(CONTACT, {}).get("ww_border_patrol") is True
    )


def neighboring_group(patrol, world):
    home = current_group(patrol.patrol_leader, world)
    neighbor = next(
        (key for key, clan in groups(world).items() if clan is patrol.other_clan), None
    )
    if home is None or neighbor is None or neighbor == home:
        return None
    if (route := getattr(patrol, "_ww_territory_route", None)) is not None:
        site = route["site"]
        if (
            route["category"] != "clangen"
            or route["residence"]["group"] != home
            or site["category"] != "border"
            or site.get("kind") != "clan"
            or site.get("neighbor") != neighbor
            or route["neighbor"] is not patrol.other_clan
        ):
            return None
    return neighbor


def present(cat, group, owner, world, away):
    return (
        cat is not None
        and owner.all_cats.get(cat.ID) is cat
        and current_group(cat, world) == group
        and not getattr(cat, "example", False)
        and not cat.status.is_lost(group)
        and not shunned(cat, group)
        and (away is None or not away(cat))
    )


def adult(cat):
    return rank(cat) in ADULT_RANKS and cat.moons >= 12


def available(cat, group, owner, world, away):
    return present(cat, group, owner, world, away) and not cat.not_working()


def roles(cat):
    if adult(cat) and any(
        row.get("severity") in ("major", "severe") for row in cat.injuries.values()
    ):
        yield "wounded"
    if cat.not_working():
        return
    if adult(cat):
        yield "adult"
        yield rank(cat)
    elif rank(cat) == "apprentice" and cat.moons >= 6:
        yield "apprentice"
    elif rank(cat) == "medicine cat" and cat.moons >= 12:
        yield "medicine cat"


def choose_outcome_cast(patrol, event, group, owner, world, away):
    if event.patrol_id == QUARREL:
        adults = [
            cat
            for cat in owner.all_cats.values()
            if adult(cat) and available(cat, group, owner, world, away)
        ]
        event._ww_border_actors = {}
        if adults:
            speaker = choice(adults)
            event._ww_border_actors["adult"] = (speaker,)
            if len(adults) > 1:
                companion = choice([cat for cat in adults if cat is not speaker])
                event._ww_border_actors["adult patrol"] = (speaker, companion)
        return {"p_l": patrol.patrol_leader}
    candidates = {}
    named_solo = event.patrol_id in SOLO_BORDER_OFFICIALS
    for cat in owner.all_cats.values():
        if present(cat, group, owner, world, away) and (
            not named_solo or cat.ID in world.clan_cats
        ):
            for role in roles(cat):
                if role == "warrior" and not named_solo:
                    continue
                candidates.setdefault(role, []).append(cat)
    if named_solo:
        for office in ("leader", "deputy"):
            holder = official(owner, world, group, office)
            candidates[office] = [
                cat for cat in candidates.get(office, ()) if cat is holder
            ]
    selected = {role: (choice(cats),) for role, cats in candidates.items() if cats}
    if event.patrol_id in SOLO_BORDERS | SOLO_BORDER_OFFICIALS:
        pairs = []
        adults = candidates.get("adult", ())
        for apprentice in candidates.get("apprentice", ()):
            mentor = owner.all_cats.get(apprentice.mentor)
            if (
                any(mentor is adult_cat for adult_cat in adults)
                and apprentice.ID in mentor.apprentice
            ):
                pairs.append((apprentice, mentor))
        for role in ("mentor", "deputy mentor", "leader mentor"):
            eligible = [
                pair
                for pair in pairs
                if role == "mentor"
                or any(
                    pair[1] is holder
                    for holder in candidates.get(role.removesuffix(" mentor"), ())
                )
            ]
            if eligible:
                selected[role] = choice(eligible)
    if event.patrol_id in SOLO_HOSTILE_BORDERS and "warrior" in selected:
        for office in ("leader", "deputy"):
            if office in selected:
                selected[f"{office} patrol"] = selected[office] + selected["warrior"]
    event._ww_border_actors = selected
    return {"p_l": patrol.patrol_leader}


def choose_cast(patrol, event, game, owner):
    world = game.clan
    away = optional_callback(game, "native.camp.away_on_journey")
    if event.patrol_id in FOUNDLING_ENCOUNTERS:
        from . import border_foundlings

        return border_foundlings.choose(patrol, event, game, owner, away, choice)
    if (group := neighboring_group(patrol, world)) is None:
        if event.patrol_id == SHIPWRECK:
            event._ww_border_actors = {}
            return {"p_l": patrol.patrol_leader}
        return {}
    if event.patrol_id == SECRET_MATES:
        from . import border_mates

        return border_mates.choose(patrol, event, group, game, owner, away, choice)
    if event.patrol_id == BORDER_EXILE:
        from . import border_exiles

        return border_exiles.choose(patrol, event, group, game, owner, away, choice)
    if event.patrol_id == BORDER_RECRUIT:
        from . import border_recruit

        return border_recruit.choose(patrol, event, group, game, owner, away, choice)
    if event.patrol_id in KIT_ENCOUNTERS:
        from . import border_kits

        cast = border_kits.choose(group, owner, world, away, choice)
        event._ww_location_actors = cast
        return cast
    if event.patrol_id in OUTCOME_CASTS:
        if event.patrol_id in HERB_BORDERS and rank(patrol.patrol_leader) not in (
            "medicine cat",
            "medicine cat apprentice",
        ):
            return {}
        return choose_outcome_cast(patrol, event, group, owner, world, away)
    candidates = [
        cat
        for cat in owner.all_cats.values()
        if available(cat, group, owner, world, away) and adult(cat)
    ]
    if not candidates:
        event._ww_location_actors = {}
        if event.patrol_id in RABBIT_ENCOUNTERS:
            return {"p_l": patrol.patrol_leader}
        return {}
    cast = {CONTACT: choice(candidates)}
    event._ww_location_actors = cast
    return cast


def check(patrol, game, owner, path="proceed"):
    event = patrol.patrol_event
    group = neighboring_group(patrol, game.clan)
    contact = getattr(event, "_ww_location_actors", {}).get(CONTACT)
    actual = event.chosen_lifegen_cats
    away = optional_callback(game, "native.camp.away_on_journey")
    if event.patrol_id == SECRET_MATES:
        from . import border_mates

        return border_mates.check(patrol, group, game, owner, away)
    if event.patrol_id == BORDER_EXILE:
        from . import border_exiles

        return border_exiles.check(patrol, group, game, owner, away)
    if event.patrol_id == BORDER_RECRUIT:
        from . import border_recruit

        return border_recruit.check(patrol, group, game, owner, away)
    if event.patrol_id in FOUNDLING_ENCOUNTERS:
        from . import border_foundlings

        return border_foundlings.check(patrol, group, game, owner, away, path)
    if event.patrol_id in KIT_ENCOUNTERS:
        from . import border_kits

        return border_kits.checked(patrol, game, owner)
    if event.patrol_id == SHIPWRECK and group is None and not actual:
        event._ww_border_actors = {}
        return []
    if group is not None and path == "decline" and event.patrol_id in HIDDEN_CONTACT:
        return []
    if group is not None and event.patrol_id in OUTCOME_CASTS and not actual:
        event._ww_border_actors = {
            role: cats
            for role, cats in getattr(event, "_ww_border_actors", {}).items()
            if valid_role(
                role,
                cats,
                group,
                owner,
                game.clan,
                away,
                official_only=event.patrol_id in SOLO_BORDER_OFFICIALS,
            )
        }
        return []
    if group is not None and event.patrol_id in RABBIT_ENCOUNTERS:
        if contact is None and not actual:
            return []
        if (
            len(actual) == 1
            and actual[0] is contact
            and (
                not available(contact, group, owner, game.clan, away)
                or not adult(contact)
            )
        ):
            event.chosen_lifegen_cats = []
            event._ww_location_actors = {}
            return []
    if (
        group is None
        or len(actual) != 1
        or actual[0] is not contact
        or not available(contact, group, owner, game.clan, away)
        or not adult(contact)
    ):
        raise ValueError("The cat at this border is no longer available.")
    return actual


def hidden_contact(event):
    return authored(event) and event.patrol_id in HIDDEN_CONTACT | FOUNDLING_ENCOUNTERS


def valid_role(role, cats, group, owner, world, away, *, official_only=False):
    if not all(present(cat, group, owner, world, away) for cat in cats):
        return False
    if official_only:
        if any(cat.ID not in world.clan_cats for cat in cats):
            return False
        for cat in cats:
            if (
                rank(cat) in ("leader", "deputy")
                and official(owner, world, group, rank(cat)) is not cat
            ):
                return False
    if role.endswith(" patrol"):
        captain, companion = cats
        captain_role = role.removesuffix(" patrol")
        companion_role = "adult" if captain_role == "adult" else "warrior"
        return captain_role in roles(captain) and companion_role in roles(companion)
    if role.endswith("mentor"):
        apprentice, mentor = cats
        expected_rank = role.removesuffix(" mentor") if role != "mentor" else "adult"
        return (
            "apprentice" in roles(apprentice)
            and expected_rank in roles(mentor)
            and apprentice.mentor == mentor.ID
            and apprentice.ID in mentor.apprentice
        )
    return role in roles(cats[0])


def outcome_role(outcome):
    return getattr(outcome, "_ww_border_role", None)


def permits(patrol, outcome):
    event = patrol.patrol_event
    if not authored(event):
        return True
    if event.patrol_id == BORDER_RECRUIT:
        role = outcome_role(outcome)
        if role in (ADMIT_APPRENTICE, "fallback"):
            return (role == ADMIT_APPRENTICE) == (event._ww_recruit_leader is not None)
        return True
    if event.patrol_id in FOUNDLING_ENCOUNTERS and outcome.antagonize:
        from . import border_foundlings

        has_recipient = event._ww_foundling_recipient is not None
        return has_recipient != (outcome_role(outcome) == border_foundlings.UNAVAILABLE)
    if event.patrol_id in OUTCOME_CASTS:
        role = outcome_role(outcome)
        actors = getattr(event, "_ww_border_actors", {})
        if event.patrol_id == SHIPWRECK and role == NO_WITNESS:
            return "adult" not in actors
        return role is None or role == "fallback" or role in actors
    if event.patrol_id not in RABBIT_ENCOUNTERS:
        return True
    has_contact = bool(event.chosen_lifegen_cats)
    if CONTACT in outcome.text:
        return has_contact

    return outcome.success or not has_contact


def prefer_cast_outcomes(patrol, outcomes):
    event = patrol.patrol_event
    if not authored(event) or event.patrol_id not in OUTCOME_CASTS | {BORDER_RECRUIT}:
        return outcomes
    return [
        outcome for outcome in outcomes if outcome_role(outcome) != "fallback"
    ] or outcomes


def outcome_cast(event, outcome, cats):
    if event.patrol_id == BORDER_RECRUIT:
        return (
            [*cats, event._ww_recruit_leader]
            if outcome_role(outcome) == ADMIT_APPRENTICE
            else cats
        )
    if CONTACT not in outcome.text:
        return []
    if event.patrol_id in OUTCOME_CASTS:
        role = outcome_role(outcome)
        if event.patrol_id in REQUIRES_AUTHORED and role == "fallback":
            return cats
        return list(event._ww_border_actors[role])
    return cats


def decline_relationships(patrol, game, owner):
    from . import border_apprentice

    event = patrol.patrol_event
    story = event.patrol_id in border_apprentice.STORIES and border_apprentice.authored(
        event
    )
    if not story and (
        not authored(event)
        or event.patrol_id
        not in HOSTILE_MEETINGS | {SECRET_MATES, BORDER_EXILE, BORDER_RECRUIT}
    ):
        return []
    from integration.quarter_moon.rewards import scene_call
    from scripts.events_module.consequences import unpack_rel_block

    effects = [
        {
            "cats_from": ["p_l"],
            "cats_to": [CONTACT],
            "values": ["comfort", "trust"],
            "amount": -3,
            "log": {"cats_from": "cat_from backed away after cat_to jeered at them."},
        }
    ]
    if event.patrol_id == SECRET_MATES:
        effects = [
            {
                "cats_from": [CONTACT],
                "cats_to": ["p_l"],
                "values": ["respect"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_from respected cat_to for leaving before the meeting drew attention."
                },
            }
        ]
    if event.patrol_id == BORDER_EXILE:
        effects = [
            {
                "cats_from": [CONTACT],
                "cats_to": ["p_l"],
                "values": ["trust"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_from appreciated that cat_to gave them room to leave the border."
                },
            }
        ]
    if event.patrol_id == BORDER_RECRUIT:
        effects = [
            {
                "cats_from": [CONTACT],
                "cats_to": ["p_l"],
                "values": ["comfort", "trust"],
                "amount": -3,
                "log": {
                    "cats_from": "cat_from was hurt when cat_to sent them home without hearing them out."
                },
            }
        ]
    if story:
        effects = [
            {
                "cats_from": [border_apprentice.ESCORT],
                "cats_to": ["p_l"],
                "values": ["respect"],
                "amount": 2,
                "log": {
                    "cats_from": "cat_from appreciated cat_to agreeing to finish marking the border."
                },
            }
        ]
    return scene_call(
        game,
        unpack_rel_block,
        owner,
        effects,
        patrol,
        clan_group=current_group(patrol.patrol_leader, game.clan),
    )


def history_opponent(patrol, text):

    from . import border_apprentice

    event = patrol.patrol_event
    if not isinstance(text, str) or not (
        authored(event) or border_apprentice.authored(event)
    ):
        return None
    if event.patrol_id in KIT_ENCOUNTERS | {BORDER_EXILE, BORDER_RECRUIT} and re.search(
        r"\bp_l\b", text
    ):
        return patrol.patrol_leader
    if match := re.search(r"\br_c:(\d+)\b", text):
        index = int(match[1])
        if index < len(patrol.chosen_lifegen_cats):
            return patrol.chosen_lifegen_cats[index]
    return None


def render_history(patrol, text, opponent):
    if not text or opponent is None:
        return text
    if (
        patrol.patrol_event.patrol_id in KIT_ENCOUNTERS | {BORDER_EXILE, BORDER_RECRUIT}
        and opponent is patrol.patrol_leader
    ):
        return re.sub(r"\bp_l\b", lambda _: str(opponent.name), text)
    return re.sub(r"\br_c:\d+\b", lambda _: str(opponent.name), text)

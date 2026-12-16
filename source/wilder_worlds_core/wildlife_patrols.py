import re
from copy import copy
from functools import lru_cache
from hashlib import sha256

from .patrol_predators import (
    INTRO_SPECIES, MIXED_PATROLS, OBSERVATION_EVENTS, OBSERVATION_INTROS,
    PATROL_THREATS, dangers,
)
from .clan_relations import groups
from .hearing_jurisdiction import current_group
from . import wildlife_habitats as habitats
from . import wildlife_story_bank as stories


CHECKED_INTROS = frozenset(event for event, digest in INTRO_SPECIES)


@lru_cache(maxsize=512)
def _digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


BIRDS = frozenset(
    (
        "hawk",
        "golden eagle",
        "vulture",
        "great horned owl",
        "goshawk",
        "eagle owl",
        "sea eagle",
        "gull",
        "falcon",
        "barn owl",
        "marsh harrier",
        "owl",
    )
)


def environment(patrol, game, biome, camp):

    route = getattr(patrol, "_ww_territory_route", None)
    actor = patrol.patrol_leader
    group = current_group(actor, game.clan)
    territory = groups(game.clan).get(group)
    if territory is None:
        return None
    biome, camp = str(biome).casefold(), str(camp).casefold()
    if route is not None:
        if route.get("category") != "clangen" or route.get("expedition"):
            return None
        site = route.get("site") or {}
        biome = str(route.get("biome") or site.get("biome") or "").casefold()
        if not biome:
            return None
        if group != "1" or biome != str(game.clan.biome).casefold():
            camp = str(
                getattr(territory, "camp_bg", "") if group != "1" else ""
            ).casefold()
        water = None
        if site.get("category") == "water":
            body = site.get("water_body")
            if isinstance(body, str) and site.get("significant_water") is True:
                water = body.casefold()
            elif site.get("id") == "river_edge":
                name = str(site.get("name", "")).casefold()
                water = (
                    "river"
                    if "river" in name
                    else "stream"
                    if "stream" in name
                    else None
                )
            elif not any(
                word in str(site.get("name", "")).casefold()
                for word in ("well", "spring", "drinking")
            ):
                view = habitats.profile(biome, camp)
                water = view["water"] if view else None
    else:
        if group != "1":
            biome = str(
                getattr(territory, "override_biome", None)
                or getattr(territory, "biome", "")
            ).casefold()
            camp = str(getattr(territory, "camp_bg", "")).casefold()
        elif biome != str(game.clan.biome).casefold():
            camp = ""
        view = habitats.profile(biome, camp)
        water = view["water"] if view else None

        for body in getattr(territory, "significant_water", ()) or ():
            if isinstance(body, dict) and body.get("significant") is True:
                if body.get("kind") in (
                    "river",
                    "sea",
                    "ocean",
                    "stream",
                    "lake",
                    "pond",
                ):
                    water = body["kind"]
                    break
    view = habitats.profile(biome, camp)
    return dict(view, biome=biome, camp=camp, water=water) if view else None


def injury(animal):
    if animal == "rattlesnake":
        return "snake bite"
    if animal == "scorpion":
        return "poisoned"
    if animal == "large crab":
        return "small cut"
    if animal == "large rat":
        return "rat bite"
    if animal == "heron":
        return "beak bite"
    return (
        "claw-wound"
        if animal in BIRDS
        or animal in ("lynx", "bobcat", "snow leopard", "mountain lion")
        else "bite-wound"
    )


def identifier(animal):
    return re.sub("[^a-z0-9]+", "_", animal)


def rows(view, season):

    if view is None:
        return []
    theme, biome = view["theme"], view["biome"]
    season = str(season).casefold()
    foods = [(animal, "land") for animal in view["prey"]]
    foods += [
        (animal, view["water"]) for animal in habitats.fishing(view["water"], season)
    ]
    result = []
    for animal, habitat in foods:
        size = (
            "very_small"
            if any(
                word in animal
                for word in (
                    "cricket",
                    "beetle",
                    "flea",
                    "moth",
                    "grasshopper",
                    "worm",
                    "minnow",
                    "stickleback",
                )
            )
            else "large"
            if animal in ("salmon", "marmot", "young jackrabbit")
            else "small"
        )
        story = stories.PREY[animal] if habitat == "land" else stories.AQUATIC[animal]
        result.append(
            dict(
                patrol_id="brook_wild_" + theme + "_" + identifier(animal),
                biome=[biome],
                camp=["any"],
                season=[season],
                types=["hunting"],
                tags=[],
                frequency=2,
                patrol_art="hunt_general_intro",
                min_cats=1,
                max_cats=6,
                min_max_status={},
                intro_text=story.intro,
                decline_text=story.decline,
                chance_of_success=45
                if habitat not in ("land", "sea", "ocean") and season == "leaf-bare"
                else 55,
                success_outcomes=[
                    dict(text=story.success, exp=10, prey=[size], frequency=4)
                ],
                fail_outcomes=[dict(text=story.failure, exp=2, frequency=4)],
            )
        )
    for animal in view["predators"]:
        article = "an" if animal[0] in "aeiou" else "a"
        story = stories.PREDATORS[animal]
        result.append(
            dict(
                patrol_id="brook_pred_" + theme + "_" + identifier(animal),
                biome=[biome],
                camp=["any"],
                season=[season],
                types=["hunting"],
                tags=[],
                frequency=1,
                patrol_art="hunt_general_intro",
                min_cats=1,
                max_cats=6,
                min_max_status={},
                intro_text=story.intro,
                decline_text=story.decline,
                chance_of_success=60,
                success_outcomes=[dict(text=story.success, exp=12, frequency=4)],
                fail_outcomes=[
                    dict(
                        text=story.failure,
                        exp=4,
                        frequency=4,
                        injury=[dict(cats=["r_c"], injuries=[injury(animal)])],
                        history_text=dict(
                            scar=f"m_c was scarred while escaping {article} {animal}.",
                            death=f"m_c died of injuries from {article} {animal}.",
                        ),
                    )
                ],
            )
        )
    return result


def augment(patrol, possible, game, biome, camp, season, kind):
    from scripts.game_structure.game.switches import Switch, switch_get_value

    if kind == "hunting" and switch_get_value(Switch.patrol_category) == "clangen":
        view = environment(patrol, game, biome, camp)
        additions = rows(view, season)
        existing = {event.patrol_id for event in possible}
        possible = [
            *possible,
            *patrol.generate_patrol_events(
                [row for row in additions if row["patrol_id"] not in existing]
            ),
        ]
    from scripts.cat.cats import Cat

    # Several stories can draw on the same warning. Check it once per
    # patrol, then start fresh next time in case a new report came in.
    warned = {}
    available = []
    for event in possible:
        candidate = prepare(event, patrol, game, Cat, warned=warned)
        if candidate is not None:
            available.append(candidate)
    return available


def _border(event, patrol, game):
    route = getattr(patrol, "_ww_territory_route", None) or {}
    border = (route.get("site") or {}).get("neighbor")
    if not border and not route and "border" in getattr(event, "types", ()):
        border = next(
            (
                key
                for key, clan in groups(game.clan).items()
                if clan is getattr(patrol, "other_clan", None)
            ),
            None,
        )
    return border


def _fallback(outcome):
    return not any(
        getattr(outcome, field, None)
        for field in (
            "stat_skill", "stat_trait", "stat_cluster", "stat_faith",
            "stat_residence", "relationship_constraints", "min_max_status",
        )
    )


def _warned(animal, patrol, game, owner, border, cache):
    from .wildlife_sightings import warning

    key = animal, border
    if key not in cache:
        cache[key] = bool(warning(animal, patrol.patrol_leader, owner, game, border=border))
    return cache[key]


def prepare(event, patrol, game, owner, choices=None, *, warned=None):
    if warned is None:
        warned = {}
    expected = MIXED_PATROLS.get(event.patrol_id)
    if expected is None:
        return event if _standard_permitted(event, patrol, game, owner, warned) else None

    if choices is None:
        from integration.core_features import patrol_choices as choices
    from . import winter_patrols

    if choices.contract(choices._authored_event(event)) != expected:
        return None

    border = _border(event, patrol, game)

    def safe_to_offer(outcome):
        if not any(getattr(outcome, field, None) for field in (
            "injury", "dead_cats", "lost_cats", "murder"
        )):
            return True

        return all(
            _warned(animal, patrol, game, owner, border, warned)
            for animal in dangers(event.patrol_id, _digest(outcome.text))
        )

    # The game picks an ending for both rolls before deciding who wins.
    # A safe success alone still leaves the failure roll with nothing to pick.
    probe = copy(patrol)
    probe.patrol_event = event
    changes = {}
    for pool in choices.POOLS:
        original = getattr(event, pool, ())
        if not original and pool in ("antag_success_outcomes", "antag_fail_outcomes"):
            continue
        kept = [outcome for outcome in original if safe_to_offer(outcome)]
        if not any(
            _fallback(outcome)
            and winter_patrols.permits(probe, outcome, owner, game, choices)
            for outcome in kept
        ):
            return None
        if len(kept) != len(original):
            changes[pool] = kept

    if not changes:
        return event
    # Another patrol may share this story but have different warnings.
    candidate = copy(event)
    choices.apply_outcome_subset(candidate, changes)
    return candidate


def permitted(event, patrol, game, owner):
    return prepare(event, patrol, game, owner) is not None


def _standard_permitted(event, patrol, game, owner, warned):
    from .wildlife_sightings import encounter

    if event.patrol_id == "gen_border_otherclan_badger1":
        return True
    outcomes = [
        outcome
        for key in (
            "success_outcomes",
            "fail_outcomes",
            "antag_success_outcomes",
            "antag_fail_outcomes",
        )
        for outcome in getattr(event, key, ())
    ]
    harmless = not any(
        getattr(outcome, "injury", ()) or getattr(outcome, "dead_cats", ())
        for outcome in outcomes
    )
    if event.patrol_id.startswith("brook_wild_") and harmless:
        return True
    if harmless:
        if re.search(
            r"\b(?:tracks?|scent\w*|diggings|warn\w*)\b", event.intro_text, re.I
        ):
            return True
    species = None
    if event.patrol_id in CHECKED_INTROS:
        species = INTRO_SPECIES.get((event.patrol_id, _digest(event.intro_text)))
    observed = event.patrol_id in OBSERVATION_EVENTS
    if observed and OBSERVATION_INTROS.get(event.patrol_id) == _digest(event.intro_text):
        found = set()
    else:
        found = {species} if species else set(encounter(event.intro_text))
    for outcome in outcomes:
        text = getattr(outcome, "text", "")
        if (species or observed) and text and (event.patrol_id, _digest(text)) in PATROL_THREATS:
            continue
        found.update(
            encounter(
                text,
                harmful=bool(
                    getattr(outcome, "injury", ()) or getattr(outcome, "dead_cats", ())
                ),
            )
        )
    if event.patrol_id.startswith("brook_pred_") and not any(
        animal != "predator" for animal in found
    ):
        return False
    border = _border(event, patrol, game)
    return all(
        _warned(animal, patrol, game, owner, border, warned) for animal in found
    )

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
        view = habitats.profile(biome, camp)
        water = habitats.site_water(site, view)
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
    return dict(view, biome=biome, camp=camp, water=water, site=(route or {}).get("site")) if view else None


def injury(animal):
    if animal == "rattlesnake":
        return "snake bite"
    if animal == "scorpion":
        return "envenomated"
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


def trail_intro(view, season):
    setting = {
        "beach": ("The falling tide has left a line of shells along the wrack.", "Waves break against the far end of the beach."),
        "forest": ("A fallen beech has opened a patch of sunlight in the woods.", "The leaf litter is soft beneath the patrol’s paws."),
        "mountainous": ("The trail narrows above a shelf of loose stone.", "Wind whistles through a cleft in the rock."),
        "plains": ("A narrow run winds through the grass.", "A kestrel’s shadow skims the open ground."),
        "wetlands": ("The reeds part around an old trail.", "The ground quivers underpaw at the edge of the marsh."),
        "desert": ("The patrol follows a dry wash between the rocks.", "The lee of a sandstone ridge offers a little shade."),
    }.get(view["biome"])
    if not setting:
        return ""
    return setting[int(season in ("leaf-bare", "leaf-fall"))] + " "


def rows(view, season, *, seasonal=True):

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
        site = view.get("site") or {}
        if seasonal and habitat != "land":
            story = stories.FISHING.get((season, animal), story)
        elif (seasonal and site.get("category") != "cave"
                and site.get("id") not in ("well", "hugeboulder")):
            story = stories.SEASONAL.get((theme, season, animal), story)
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
                intro_text=(trail_intro(view, season) if not result else "") + story.intro,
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


def location_encounters(view, season, kind, *, week=0):
    """A patrol's chosen mapped destination can offer a story of its own."""
    if not view or not view.get("site"):
        return []
    site = view["site"]
    category = site.get("category")
    biome = view["biome"]
    season = str(season).casefold()
    if kind == "border":
        if category != "border":
            return []
        # Rotate one routine alternative without making it more likely as we
        # add stories. The other two share the draw that can produce a rescue.
        routine = stories.ROUNDS[week % len(stories.ROUNDS)]
        return [
            dict(patrol_id="ww_watch_" + key, biome=["any"], season=["any"],
                 types=["border"], tags=[], frequency=4 if key == routine else 2,
                 patrol_art="bord_general_intro",
                 min_cats=2, max_cats=6, min_max_status={}, chance_of_success=55,
                 intro_text=story.intro, decline_text=story.decline,
                 success_outcomes=[dict(text=story.success, exp=6, frequency=1)],
                 fail_outcomes=[dict(text=story.failure, exp=2, frequency=1)])
            for key, story in stories.BORDER_WATCH.items() if key in (routine, "signal", season)
        ]
    if kind == "training":
        practice = {
            "forest": ("a root crossing", "p_l works out how to use the thick roots to make a sudden turn without losing balance.",
                       "p_l trips over the same root twice and decides to try a slower approach."),
            "beach": ("a stretch of damp sand", "p_l learns to follow a broken line of prints across sand stirred by the wind.",
                      "The wind fills the prints before p_l can work out where they lead."),
            "mountainous": ("a shelf of loose stones", "p_l finds a safer approach along the solid edge of the slope.",
                           "p_l sends a handful of stones rattling down the slope and retreats."),
            "plains": ("a patch of tall grass", "p_l practises moving between the patches of shelter without giving away a silhouette.",
                       "The grass sways conspicuously whenever p_l moves. More practice is needed."),
            "wetlands": ("a flooded trail", "p_l learns where the firm hummocks lie beneath the reeds.",
                         "A muddy paw slips into the water. p_l returns to the bank."),
            "desert": ("a shadowed gully", "p_l remembers a route between the shaded rocks and finds a shorter way back.",
                       "p_l mistakes one ridge for another and heads back along the familiar path."),
        }.get(biome)
        if not practice:
            return []
        landmark, success, failure = practice
        return [dict(patrol_id="ww_map_train_" + biome, biome=[biome], season=[season],
                     types=[kind], tags=[], frequency=3, patrol_art="gen_solo",
                     min_cats=1, max_cats=6, min_max_status={},
                     intro_text=f"The trail leads to {landmark}. p_l considers using the spot to practise.",
                     decline_text="The patrol decides to continue along the route instead.",
                     chance_of_success=65, success_outcomes=[dict(text=success, exp=12, frequency=1)],
                     fail_outcomes=[dict(text=failure, exp=4, frequency=1)])]
    # These encounters appear only when the corresponding mapped landmark is chosen.
    local_hunts = {
        "ww_deepwood": ("Leaf litter lies thick beneath the canopy. A small rustle comes from the roots of a fallen tree.",
                        "The patrol approaches quietly and catches a mouse beneath the roots.", "The rustling fades into a maze of roots.", "scrapes"),
        "ww_old_nest": ("A broken wall shelters a patch of dry grass. A tiny shadow darts across the entrance.",
                        "p_l waits outside the unstable wall until a small animal ventures into the open.", "The animal escapes through a gap too narrow to follow.", "small cut"),
        "ww_sunning_rocks": ("The rocks hold the warmth of the day. A tiny creature moves between the cracks.",
                         "A small animal pauses at the edge of the rocks and the patrol catches it.", "It disappears deep into the cracks before anyone reaches it.", "bruises"),
        "ww_gullcliffs": ("A gust scatters loose sand from the cliff path. Small tracks lead toward thicker vegetation inland.",
                         "The patrol follows the tracks uphill, away from the edge, and catches a small animal.", "The tracks vanish in the windblown sand.", "sprain"),
        "ww_rookery": ("Birdcalls fill the air. Away from the nests, the grass stirs near a sheltered hollow.",
                        "The patrol catches a small animal in the grass without disturbing the birds.", "The grass falls still. The patrol leaves the nesting ground alone.", "scrapes"),
        "ww_tideline": ("Tangling driftwood rattles in the wind. A tiny scent leads along the dry sand.",
                        "p_l follows the scent between the logs and catches a small animal.", "A tangle of wood blocks the trail, so the patrol returns.", "small cut"),
        "ww_eagle_ledge": ("The upper path is narrow and loose stone falls from above. There are small tracks near a sheltered rock.",
                          "The patrol keeps away from the exposed edge and finds a small animal on firmer ground.", "The trail ends at a dangerously narrow shelf.", "broken bone"),
        "ww_windswept_tree": ("The old tree leans over the trail, its roots providing sheltered gaps.",
                             "A small animal slips out near the roots, and the patrol makes a quick catch.", "Wind shakes branches overhead and the animal stays hidden.", "scrapes"),
        "ww_waterfall": ("Spray has left the lookout damp. A faint scent leads into the sheltered vegetation.",
                         "The patrol stays above the wet stones and catches a small animal amongst the leaves.", "The trail becomes too slippery to follow.", "sprain"),
        "ww_horse_place": ("Tall grass grows along the old fence. The patrol can hear something rustling under the lowest rail.",
                           "p_l waits at the grassy edge and catches a small animal.", "The animal vanishes into the taller grass beyond the fence.", "small cut"),
        "ww_ford": ("Old prints mark the bank beside the crossing. A fresh trail leads away from the wet ground.",
                    "The patrol follows the muddy prints up the bank and makes a catch.", "Water has washed away the freshest prints.", "sprain"),
        "ww_lake": ("The lake is quiet and ripples move through the reeds beside the path.",
                    "The patrol catches a small animal sheltering in the dry reeds.", "The animal slips away beneath the reed cover.", "sprain"),
    }
    scene = local_hunts.get(site.get("id"))
    if kind == "hunting" and scene:
        intro, success, failure, injury_name = scene
        if season == "leaf-bare":
            intro = "Frost makes the footing difficult. " + intro
        elif season == "greenleaf":
            intro = "The ground is warm in the afternoon light. " + intro
        outcomes = [dict(text=failure, exp=3, frequency=8),
                    dict(text=failure + " r_c returns with an injury after losing their footing.", exp=3, frequency=1,
                         injury=[dict(cats=["r_c"], injuries=[injury_name])],
                         history_text=dict(scar="m_c was injured while hunting on difficult ground.",
                                           death="m_c died after an accident on difficult ground."))]
        if site["id"] == "ww_eagle_ledge":
            outcomes.append(dict(text="A shelf of loose rock gives way beneath r_c. The patrol cannot reach them in time.",
                                 dead_cats=["r_c"], exp=0, frequency=1,
                                 history_text=dict(death="m_c fell from an exposed ledge while hunting.")))
        return [dict(patrol_id="ww_map_hunt_" + site["id"], biome=[biome], season=[season],
                     types=[kind], tags=[], frequency=4, patrol_art="hunt_general_intro",
                     min_cats=1, max_cats=6, min_max_status={}, intro_text=intro,
                     decline_text="The patrol decides to hunt along safer ground.",
                     chance_of_success=65, success_outcomes=[dict(text=success, exp=10, prey=["small"], frequency=1)],
                     fail_outcomes=outcomes)]
    # Wet ground only causes this encounter at a mapped water site in wet seasons.
    if kind == "hunting" and category == "water" and season in ("newleaf", "leaf-fall"):
        return [dict(patrol_id="ww_map_rising_water_" + biome, biome=[biome], season=[season],
                     types=[kind], tags=[], frequency=2, patrol_art="hunt_general_intro",
                     min_cats=1, max_cats=6, min_max_status={},
                     intro_text="Fresh water has covered the low trail. Something rustles in the dry vegetation just above the flood line.",
                     decline_text="The patrol marks the dangerous crossing with scent and returns by higher ground.",
                     chance_of_success=60,
                     success_outcomes=[dict(text="p_l follows the upper bank and catches a small animal sheltering from the water.",
                                            exp=10, prey=["small"], frequency=2)],
                     fail_outcomes=[dict(text="The water rises again. The patrol abandons the hunt and returns safely.", exp=3, frequency=3),
                                    dict(text="r_c slips on a muddy bank and limps back with the patrol.", exp=3, frequency=1,
                                         injury=[dict(cats=["r_c"], injuries=["sprain"])],
                                         history_text=dict(scar="m_c was injured on a flooded trail.",
                                                           death="m_c died after an accident on a flooded trail."))])]
    return []


def apply_conditions(view, season, encounters):
    """Adjust only newly generated local stories, leaving shared scripts and choice text intact."""
    from . import field_conditions as conditions

    if not view or not view.get("site"):
        return encounters
    field = conditions.wildlife(view["site"], view, season)
    allowed = {}
    for prefix, pool in (("brook_wild_", [*field["land"], *field["fish"]]),
                         ("brook_pred_", [*field["predators"], *field["hazards"]])):
        for animal in pool:
            allowed[prefix + view["theme"] + "_" + identifier(animal)] = animal
    result = []
    for row in encounters:
        key = row["patrol_id"]
        if key not in allowed:
            continue
        animal = allowed[key]
        predator = key.startswith("brook_pred_")
        if predator:
            if animal in field["hazards"]:
                # Non-hunting hazards keep their own original encounter odds.
                result.append(row)
                continue
            build, motion, adjustment = conditions.predator_traits(field, animal)
            note = f"The {animal} looks {build}. You spot it {motion}."
        else:
            adjustment = conditions.catch_adjustment(field)
            row["success_outcomes"][0]["prey"] = [conditions.size(animal, field)]
            note = conditions.behaviour(field, False)
        row["chance_of_success"] += adjustment
        row["field_notes"] = note
        row["field_weight"] = conditions.encounter_weight(field, animal, predator)
        result.append(row)
    return result


def augment(patrol, possible, game, biome, camp, season, kind):
    from scripts.game_structure.game.switches import Switch, switch_get_value

    route = getattr(patrol, "_ww_territory_route", None) or {}
    watch = kind == "border" and (route.get("site") or {}).get("category") == "border"
    if (kind in ("hunting", "training") or watch) and switch_get_value(Switch.patrol_category) == "clangen":
        view = environment(patrol, game, biome, camp)
        additions = apply_conditions(view, season, rows(view, season)) if kind == "hunting" else []
        calendar = getattr(game.clan, "_ww_weekly_clock", None) or {}
        additions.extend(location_encounters(view, season, kind, week=calendar.get("week", 0)))
        leader = getattr(patrol, "patrol_leader", None)
        skills = getattr(leader, "skills", None)
        if any(getattr(getattr(skill, "path", None), "name", None) == "STEALTH"
               and not getattr(skill, "interest_only", False)
               for skill in (getattr(skills, "primary", None), getattr(skills, "secondary", None))):
            for encounter in additions:
                if any(outcome.get("prey") for outcome in encounter["success_outcomes"]):
                    encounter["chance_of_success"] += 5
        existing = {event.patrol_id for event in possible}
        fresh = [row for row in additions if row["patrol_id"] not in existing]
        by_id = {row["patrol_id"]: row for row in fresh}
        events = patrol.generate_patrol_events(fresh)
        for event in events:
            row = by_id.get(event.patrol_id, {})
            if kind == "border" and row:
                from integration.core_features.patrol_choices import contract
                from .wildlife_choices import watch_definition

                event._ww_approach_definition = watch_definition(row, contract)
            if "field_weight" in row:
                event.weight *= row["field_weight"]
                event._ww_field_notes = row["field_notes"]
        possible = [*possible, *events]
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

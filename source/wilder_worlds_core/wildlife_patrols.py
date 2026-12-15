import re

from .clan_relations import groups
from .hearing_jurisdiction import current_group
from . import wildlife_habitats as habitats
from . import wildlife_story_bank as stories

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

    return [event for event in possible if permitted(event, patrol, game, Cat)]


def permitted(event, patrol, game, owner):
    from .wildlife_sightings import encounter, warning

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
        import re

        if re.search(
            r"\b(?:tracks?|scent\w*|diggings|warn\w*)\b", event.intro_text, re.I
        ):
            return True
    found = encounter(event.intro_text)
    for outcome in outcomes:
        found += encounter(
            getattr(outcome, "text", ""),
            harmful=bool(
                getattr(outcome, "injury", ()) or getattr(outcome, "dead_cats", ())
            ),
        )
    if event.patrol_id.startswith("brook_pred_") and not any(
        animal != "predator" for animal in found
    ):
        return False
    actor = patrol.patrol_leader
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
    return all(
        warning(animal, actor, owner, game, border=border) for animal in set(found)
    )

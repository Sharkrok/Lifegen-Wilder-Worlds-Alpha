from copy import deepcopy
import math


def build(world, state, residence):
    if residence.get("kind") not in ("home", "foreign"):
        raise ValueError("The territory overview requires a living Clan residence.")
    clans = {"1": world}
    clans.update((str(clan.group_ID), clan) for clan in world.all_other_clans)
    borders = state.get("borders", {})
    ring, groups = borders.get("ring"), borders.get("groups")
    if (
        len(clans) != len(world.all_other_clans) + 1
        or not isinstance(ring, list)
        or not ring
        or len(set(ring)) != len(ring)
        or set(ring) != set(clans)
        or not isinstance(groups, dict)
        or set(groups) != set(clans)
        or any(not isinstance(row, dict) for row in groups.values())
        or residence.get("group") not in clans
    ):
        raise ValueError("The current Clan borders need review.")
    result = {}
    for index, group in enumerate(ring):
        native, saved = clans[group], groups[group]
        neighbors = saved.get("neighbors") if isinstance(saved, dict) else None
        if (
            not isinstance(neighbors, list)
            or group in neighbors
            or len(set(neighbors)) != len(neighbors)
            or any(
                other not in clans or group not in groups[other].get("neighbors", ())
                for other in neighbors
            )
        ):
            raise ValueError("The neighboring Clan borders need review.")
        adjacent = {ring[(index - 1) % len(ring)], ring[(index + 1) % len(ring)]} - {
            group
        }
        if set(neighbors) != adjacent:
            raise ValueError("The Clan borders do not match their relative positions.")
        biome, camp = getattr(native, "biome", None), getattr(native, "camp_bg", None)
        if (
            not isinstance(biome, str)
            or not biome
            or not isinstance(camp, str)
            or not camp
        ):
            raise ValueError("A neighboring Clan habitat is unavailable.")
        name = str(getattr(native, "displayname", None) or native.name)
        if not name.endswith("Clan"):
            name += "Clan"
        result[group] = dict(
            name=name, biome=biome, camp=camp, neighbors=list(neighbors)
        )
    return dict(
        ring=list(ring),
        groups=result,
        current=residence["group"],
        season=str(world.current_season),
    )


def scenery(row, season, dark=False):

    biome, camp = row["biome"].capitalize(), row["camp"]
    if biome not in ("Forest", "Mountainous", "Plains", "Beach"):
        biome, camp = "Forest", "camp1"
    season = str(season).casefold().replace("-", "")
    if season not in ("newleaf", "greenleaf", "leaffall", "leafbare"):
        raise ValueError("The current season is unavailable.")
    mode = "dark" if dark else "light"
    return f"resources/images/camp_bg/clancat/{biome.casefold()}/{season}_{camp}_{mode}.png"


def draw(parent, state):

    import pygame
    import pygame_gui
    from scripts.game_structure import image_cache
    from scripts.game_structure.game.settings import game_setting_get
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale

    state = deepcopy(state)
    ring, groups = state["ring"], state["groups"]
    surface = pygame.Surface((480, 420), pygame.SRCALPHA)
    center, radius = (240, 210), 202
    dark = game_setting_get("dark mode")
    markers = []
    for index, group in enumerate(ring):
        start = -90 + (index - 0.5) * 360 / len(ring)
        points = [center] + [
            (
                center[0]
                + radius * math.cos(math.radians(start + step * 360 / len(ring) / 40)),
                center[1]
                + radius * math.sin(math.radians(start + step * 360 / len(ring) / 40)),
            )
            for step in range(41)
        ]
        mask = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(mask, (255, 255, 255, 255), points)
        path = scenery(groups[group], state["season"], dark)
        art = image_cache.load_image(path).convert_alpha()
        art = pygame.transform.scale(art, surface.get_size())
        art.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        surface.blit(art, (0, 0))
        pygame.draw.lines(surface, "#b8a778", True, points, 2)
        angle = math.radians(-90 + index * 360 / len(ring))
        marker = (
            round(center[0] + 125 * math.cos(angle)),
            round(center[1] + 125 * math.sin(angle)),
        )
        pygame.draw.circle(surface, "#514a33" if dark else "#b8a778", marker, 18)
        pygame.draw.circle(surface, "#b8a778" if dark else "#514a33", marker, 18, 2)
        markers.append(marker)
    picture = pygame_gui.elements.UIImage(
        ui_scale(pygame.Rect(20, 70, 480, 420)),
        pygame.transform.scale(surface, ui_scale(pygame.Rect(0, 0, 480, 420)).size),
        manager=MANAGER,
        container=parent.window,
    )
    parent.widgets.append(picture)
    parent.text((240, 39, 40, 30), "N", centered=True, bold=True)
    for index, (group, marker) in enumerate(zip(ring, markers)):
        parent.text(
            (20 + marker[0] - 17, 70 + marker[1] - 17, 34, 34),
            str(index + 1),
            centered=True,
        )
        row = groups[group]
        parent.text(
            (515, 80 + index * 65, 215, 60),
            f"{index + 1}. {row['name']}\n{row['biome']}",
            bold=group == state["current"],
        )

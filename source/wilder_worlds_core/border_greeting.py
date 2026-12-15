from random import choice

from wilder_worlds_core.clan_relations import FOUNDING_GROUP, groups
from wilder_worlds_core.hearing_jurisdiction import current_group, official
from wilder_worlds_core.departure_rules import permitted, require


EVENT = "gen_life_J1"
JOIN = "ww_join_border_friend"


def authored(event):
    constraints = getattr(event, "lifegen_cat_constraints", None) or {}
    return (
        getattr(event, "patrol_id", None) == EVENT
        and constraints.get("r_c:0", {}).get("ww_border_greeting") is True
    )


def clan_pair(patrol, game, player):
    world = game.clan
    home = current_group(player, world)
    neighbor = next(
        (key for key, clan in groups(world).items() if clan is patrol.other_clan), None
    )
    if home is None or neighbor is None or home == neighbor:
        return None
    context = getattr(patrol, "_ww_territory_route", None)
    if context is not None:
        site = context["site"]
        if (
            context["category"] != "lifegen"
            or context["residence"]["group"] != home
            or site["category"] != "border"
            or site.get("kind") != "clan"
            or site.get("neighbor") != neighbor
            or context["neighbor"] is not patrol.other_clan
        ):
            return None
    return home, neighbor


def eligible(cat, player, neighbor, world):
    if (
        current_group(cat, world) != neighbor
        or str(cat.status.rank) != "warrior"
        or cat.moons < 14
        or cat.not_working()
        or not permitted(cat, world)
    ):
        return False
    links = player.relationships.get(cat.ID), cat.relationships.get(player.ID)
    return all(link is not None and (link.like > 0 or link.trust > 0) for link in links)


def choose_friend(patrol, event, game, owner):
    player = game.clan.your_cat
    pair = clan_pair(patrol, game, player)
    if pair is None or patrol.patrol_cats != [player]:
        return {}
    home, neighbor = pair
    candidates = [
        cat
        for cat in owner.all_cats.values()
        if eligible(cat, player, neighbor, game.clan)
    ]
    if not candidates:
        return {}
    friend = choice(candidates)
    event._ww_location_actors = {"r_c:0": friend}
    if official(owner, game.clan, home, "leader") is None:
        from integration.core_features.patrol_choices import apply_outcome_subset

        remaining = [out for out in event.success_outcomes if out.new_cat != [[JOIN]]]
        apply_outcome_subset(event, {"success_outcomes": remaining})
    return {"p_l": player, "r_c:0": friend}


def checked_friend(patrol, game, owner):
    player = game.clan.your_cat
    pair = clan_pair(patrol, game, player)
    event = patrol.patrol_event
    cast = event.chosen_lifegen_cats
    selected = getattr(event, "_ww_location_actors", {}).get("r_c:0")
    if (
        pair is None
        or patrol.patrol_cats != [player]
        or len(cast) != 1
        or cast[0] is not selected
        or owner.all_cats.get(cast[0].ID) is not cast[0]
        or not eligible(cast[0], player, pair[1], game.clan)
    ):
        raise ValueError("The cat at this border is no longer available.")
    return cast[0], pair


def decline(patrol, game, owner):
    from integration.quarter_moon.rewards import scene_call
    from scripts.events_module.consequences import change_relationship_values

    event = patrol.patrol_event
    if getattr(event, "_ww_ignored_border_greeting", False):
        return
    friend, _ = checked_friend(patrol, game, owner)
    player = game.clan.your_cat
    scene_call(
        game,
        change_relationship_values,
        [player],
        [friend],
        like=-2,
        log=f"{friend.name} was disappointed when {player.name} kept walking.",
    )
    event._ww_ignored_border_greeting = True


def recruit(patrol, game, owner):
    from scripts.cat.enums import CatSocial

    friend, (home, _) = checked_friend(patrol, game, owner)
    world = game.clan
    if official(owner, world, home, "leader") is None:
        raise ValueError(
            "The receiving Clan no longer has a leader to hear the invitation."
        )
    require(friend, world)
    friend.leave_clan(CatSocial.LONER, new_group_ID=home, cat_age=friend.age)
    if current_group(friend, world) != home:
        raise ValueError("The invited cat could not join the receiving Clan.")
    friend.name.status = friend.status.rank
    friend.clan = str(groups(world)[home].name)
    world.add_cat(friend)
    if home == FOUNDING_GROUP:
        owner.outside_cats.pop(friend.ID, None)
    else:
        owner.outside_cats[friend.ID] = friend
    return friend

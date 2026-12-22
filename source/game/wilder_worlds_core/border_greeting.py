from random import choices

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
    note = contact(player, cat)
    if note and note.get("response") == "space" and type(note.get("week")) is int:
        from integration.quarter_moon.clock import Calendar

        now = Calendar.load(world.age, getattr(world, "_ww_weekly_clock", None)).tick
        if 0 <= now - note["week"] < 4:
            return False
    links = player.relationships.get(cat.ID), cat.relationships.get(player.ID)
    from .clan_stories import willing_pair

    return willing_pair(cat, player) and all(
        link is not None and (link.like > 0 or link.trust > 0) for link in links
    )


CONTACTS = "ww_gathering_friends"


def contact(player, other):
    history = getattr(player, "history", None)
    entries = (getattr(history, "beginning", None) or {}).get(CONTACTS, {})
    if not isinstance(entries, dict):
        return None
    note = entries.get(str(other.ID))
    if (isinstance(note, dict) and note.get("home") == str(player.status.group_ID)
            and note.get("neighbor") == str(other.status.group_ID)):
        return note


def signal(player, other, game):
    from integration.quarter_moon.clock import Calendar

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if "echoes-of-the-clans" not in getattr(runtime, "selected", ()):
        return None
    note = contact(player, other)
    if not note or note.get("response") or type(note.get("signal")) is not int:
        return None
    now = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)).tick
    if 0 <= now - note["signal"] <= 12:
        return note


def _encounter(player, cat, game, response):
    from .twoleg_food import tick
    from .services import history_beginning

    if "interwoven-fates" not in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ()):
        return
    home, neighbor = (current_group(c, game.clan) for c in (player, cat))
    if not home or not neighbor or home == neighbor:
        return
    book = history_beginning(player).setdefault(CONTACTS, {})
    if isinstance(book, dict):
        book[cat.ID] = dict(home=home, neighbor=neighbor, week=tick(game),
                            topic="border", response=response)


def invitation_line(patrol, game, player, cat):
    if "interwoven-fates" not in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ()):
        return ""
    outcome = getattr(patrol, "_ww_public_patrol_outcome", None)
    if (outcome is None or not outcome.success or any(getattr(outcome, field, None)
            for field in ("injury", "dead_cats", "lost_cats", "new_cat", "murder"))):
        return ""
    event = patrol.patrol_event
    if not hasattr(event, "_ww_border_invite_line"):
        from expansions.interwoven_fates.weekly_meetings import invite_from_border
        from .relationship_options import remember_conversation

        remember_conversation(player, cat, player=player)
        route = getattr(patrol, "_ww_territory_route", None) or {}
        event._ww_border_invite_line = invite_from_border(player, cat, game, site=route.get("site")) or ""
    return event._ww_border_invite_line


def recognize(patrol, game, result):
    event = patrol.patrol_event
    if not authored(event):
        return result
    cat = getattr(event, "_ww_location_actors", {}).get("r_c:0")
    player = game.clan.your_cat
    from .clan_stories import fit_to_talk, willing_pair
    from .twoleg_food import tick

    if (not fit_to_talk(cat) or not fit_to_talk(player)
            or len(patrol.patrol_cats) != 1 or patrol.patrol_cats[0] is not player
            or getattr(event, "_ww_ignored_border_greeting", False)
            or getattr(event, "_ww_greeting_answered", False)
            or not willing_pair(player, cat)):
        return result
    pair = clan_pair(patrol, game, player)
    if not pair or current_group(cat, game.clan) != pair[1]:
        return result
    for source in (event, patrol):
        chosen = getattr(source, "chosen_lifegen_cats", None)
        if chosen is not None and (len(chosen) != 1 or chosen[0] is not cat):
            return result
    note = signal(player, cat, game)
    if not note:
        if getattr(event, "chosen_lifegen_cats", None):
            _encounter(player, cat, game, "greeted")
            invitation = invitation_line(patrol, game, player, cat)
            if invitation:
                return (result[0] + " " + invitation, *result[1:])
        return result
    if pair != (note["home"], note["neighbor"]):
        return result
    event._ww_greeting_answered = True
    note.update(response="answered", week=tick(game))
    invitation = invitation_line(patrol, game, player, cat)
    return (f"Two flicks of a tail. It’s {cat.name}! You flick yours twice in answer. "
            + result[0] + (" " + invitation if invitation else ""), *result[1:])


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
    promised = [cat for cat in candidates if signal(player, cat, game)]
    pool = promised or candidates
    weights = []
    for cat in pool:
        edge = cat.relationships.get(player.ID)
        weights.append(1 + max(0, edge.like + edge.trust + edge.romance) / 45 if edge else 1)
    friend = choices(pool, weights=weights, k=1)[0]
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
    note = signal(player, friend, game)
    if note:
        from .twoleg_food import tick

        note.update(response="ignored", week=tick(game))
    else:
        _encounter(player, friend, game, "ignored")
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

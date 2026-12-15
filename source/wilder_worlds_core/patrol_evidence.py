from copy import deepcopy
from hashlib import sha256
import json
import re

from integration.quarter_moon.clock import Calendar
from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .leader_lives import counter
from .services import rank


FIELD = "public_report"
PUBLIC_TYPES = frozenset(("hunting", "border", "training", "med", "herb_gathering"))
EFFECT_FIELDS = (
    "dead_cats",
    "lost_cats",
    "injury",
    "new_cat",
    "herbs",
    "prey",
    "other_clan_rep",
    "outsider_rep",
)


CONFIRMED_REMOVALS = {
    (
        "fst_hunt_redfox_scavenge1",
        "7de25cbcf4fee1d4135a0b5a1f02b7b0624819c918aac098c92bb8a8d19cc288",
        "fox",
    ),
    (
        "pln_hunt_redfox_scavenge1",
        "7de25cbcf4fee1d4135a0b5a1f02b7b0624819c918aac098c92bb8a8d19cc288",
        "fox",
    ),
    (
        "pln_bord_newleaf_coyote_big_patrol1",
        "26640578b8eba3dc4e4cd8d30c7f09d36de0f066ce22e33ac64e155019a23e63",
        "coyote",
    ),
}


def signature(text):
    return sha256(text.encode("utf-8")).hexdigest()


def context(game, patrol, participants):

    event = getattr(patrol, "patrol_event", None)
    kinds = getattr(event, "types", ())
    tags = getattr(event, "tags", ())
    if (
        not kinds
        or not all(isinstance(kind, str) for kind in kinds)
        or not set(kinds) <= PUBLIC_TYPES
        or any(
            tag in ("romance", "romantic") or str(tag).startswith("rom_")
            for tag in tags
        )
    ):
        return None
    world = game.clan
    player = world.your_cat
    group = current_group(player, world)
    territory = groups(world).get(group)
    if territory is None or not participants:
        return None
    neighbor = getattr(patrol, "other_clan", None)
    candidate = getattr(neighbor, "clan", None)
    if (
        candidate is not None
        and groups(world).get(str(getattr(neighbor, "group_ID", ""))) is candidate
    ):
        neighbor = candidate
    neighbor_id = next(
        (key for key, clan in groups(world).items() if clan is neighbor), None
    )
    neighbor = (
        dict(group=neighbor_id, name=str(neighbor.name))
        if groups(world).get(neighbor_id) is neighbor and neighbor is not None
        else None
    )
    if any(
        cat is None or cat.dead or getattr(cat, "faded", False) for cat in participants
    ):
        return None
    clock = Calendar.load(world.age, getattr(world, "_ww_weekly_clock", None))
    biome = str(
        getattr(territory, "override_biome", None) or getattr(territory, "biome", "")
    ).strip()
    location = (
        (biome.capitalize() + " territory")
        if biome
        else str(territory.name) + "Clan territory"
    )
    route = getattr(patrol, "_ww_territory_route", None)
    if isinstance(route, dict):
        if route.get("category") != "clangen" or route.get("expedition"):
            return None
        site = route.get("site") or {}
        if isinstance(site.get("name"), str) and site["name"].strip():
            location = site["name"]
    party = [dict(id=str(cat.ID), name=str(cat.name)) for cat in participants]
    leader = getattr(patrol, "patrol_leader", None)
    leader_id = str(leader.ID) if leader is not None else None
    if leader_id not in {row["id"] for row in party}:
        leader_id = None
    leaders = {
        str(cat.ID): counter(cat, game).remaining
        for cat in participants
        if getattr(cat.status, "rank", None) is not None and rank(cat) == "leader"
    }
    return dict(
        world=world,
        player=player,
        group=group,
        clan=str(territory.name),
        moon=clock.moon,
        week=clock.week,
        season=str(world.current_season),
        territory=location,
        participants=party,
        leader_id=leader_id,
        patrol_id=str(event.patrol_id),
        patrol_types=sorted(set(kinds)),
        neighbor=neighbor,
        intro_contract=signature(event.intro_text),
        _leader_counts=leaders,
    )


def attach(game, patrol, record, participants, narrative, consequences, *, owner=None):

    from .patrol_referents import attach as attach_referents

    attach_referents(game, patrol, record)
    before = getattr(patrol, "_ww_public_patrol_context", None)
    if (
        before is None
        or not narrative.strip()
        or before["world"] is not game.clan
        or before["player"] is not game.clan.your_cat
    ):
        return
    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    if (clock.moon, clock.week) != (before["moon"], before["week"]):
        return
    event = patrol.patrol_event
    if event is None or str(event.patrol_id) != before["patrol_id"]:
        return
    path = record["patrol"]["path"]
    outcome = getattr(patrol, "_ww_public_patrol_outcome", None)
    if path != "decline" and outcome is None:
        return
    raw = event.decline_text if path == "decline" else outcome.text
    if not isinstance(raw, str):
        return
    effects = {key: deepcopy(getattr(outcome, key, None)) for key in EFFECT_FIELDS}
    try:
        json.dumps(effects, allow_nan=False)
    except (TypeError, ValueError):
        return

    private = bool(getattr(outcome, "murder", None)) or bool(
        re.search(r"\b(secret|secretly|private|affair|romantic|flirt\w*)\b", raw, re.I)
    )
    witnesses = []
    for cat in participants:
        if (
            cat.dead
            or getattr(cat, "faded", False)
            or current_group(cat, game.clan) != before["group"]
        ):
            continue
        lost = getattr(cat.status, "is_lost", None)
        if callable(lost) and lost(before["group"]):
            continue
        witnesses.append(str(cat.ID))
    value = {
        key: deepcopy(item)
        for key, item in before.items()
        if key not in ("world", "player", "_leader_counts")
    }
    value.update(
        schema=1,
        source_contract=signature(raw),
        path=path,
        success=record["patrol"]["success"],
        public=not private and bool(witnesses),
        witnesses=witnesses,
        outcome=narrative,
        consequences=consequences,
        effects=effects,
    )

    leaders = before.get("_leader_counts", {})
    if any(
        not cat.dead
        and str(cat.ID) in leaders
        and 0 < counter(cat, game).remaining < leaders[str(cat.ID)]
        for cat in participants
    ):
        dead = [str(cat.name) for cat in participants if cat.dead]
        summary = "The patrol encountered danger."
        if dead:
            names = (
                dead[0] if len(dead) == 1 else ", ".join(dead[:-1]) + " and " + dead[-1]
            )
            summary += " " + names + " died."
        if witnesses:
            summary += " Returning cats brought back a warning."
        value["public_outcome"] = summary
    from .coastal_patrols import project_public

    project_public(patrol, value, owner)
    from .border_hunts import project_public as project_border_hunt

    project_border_hunt(patrol, value)
    from .patrol_accounts import project as project_account

    project_account(patrol, value)
    review(value)
    record["patrol"][FIELD] = value
    found = (
        set(encounter_sources(event.intro_text, raw, effects))
        if value["public"] and not event.patrol_id.startswith("brook_wild_")
        else set()
    )
    if found:
        if owner is None:
            from scripts.cat.cats import Cat as owner
        from .wildlife_sightings import report

        reporter = next((cat for cat in participants if str(cat.ID) in witnesses), None)
        for animal in found:
            resolved = (event.patrol_id, signature(raw), animal) in CONFIRMED_REMOVALS

            if (
                event.patrol_id == "gen_border_otherclan_badger1"
                or "o_c_n" in event.intro_text + raw
            ):
                continue
            recipient = report(
                reporter,
                animal,
                owner,
                game,
                source="returned_patrol",
                source_id=str(
                    record.get("uid")
                    or signature(raw + "|" + str(clock.tick) + "|" + event.patrol_id)
                ),
                resolved=resolved,
            )
            if recipient is not None:
                value.setdefault("predator_reports", []).append(
                    dict(
                        animal=animal,
                        reporter=str(reporter.ID),
                        recipient=str(recipient.ID),
                        resolved=resolved,
                    )
                )


def encounter_sources(intro, raw, effects):
    from .wildlife_sightings import encounter

    return encounter(intro) + encounter(
        raw, harmful=bool(effects.get("injury") or effects.get("dead_cats"))
    )


def review(value):

    def require(condition):
        if not condition:
            raise ValueError("Saved public patrol evidence needs review")

    require(
        isinstance(value, dict)
        and type(value.get("schema")) is int
        and value["schema"] == 1
    )
    require(
        all(
            isinstance(value.get(key), str) and value[key]
            for key in ("group", "clan", "season", "territory", "patrol_id", "outcome")
        )
    )
    require(type(value.get("moon")) is int and value["moon"] >= 0)
    require(type(value.get("week")) is int and 0 <= value["week"] < 4)
    require(value.get("path") in ("proceed", "antag", "decline"))
    if "patrol_types" in value:
        kinds = value["patrol_types"]
        require(
            isinstance(kinds, list)
            and bool(kinds)
            and all(isinstance(kind, str) and kind in PUBLIC_TYPES for kind in kinds)
            and len(kinds) == len(set(kinds))
        )
    require(value.get("success") is None or type(value["success"]) is bool)
    require(
        type(value.get("public")) is bool and isinstance(value.get("consequences"), str)
    )
    if "public_outcome" in value:
        require(
            isinstance(value["public_outcome"], str)
            and bool(value["public_outcome"].strip())
        )
    require(
        isinstance(value.get("source_contract"), str)
        and re.fullmatch("[0-9a-f]{64}", value["source_contract"]) is not None
    )
    if "intro_contract" in value:
        require(
            isinstance(value["intro_contract"], str)
            and re.fullmatch("[0-9a-f]{64}", value["intro_contract"]) is not None
        )
    neighbor = value.get("neighbor")
    require(
        neighbor is None
        or isinstance(neighbor, dict)
        and all(
            isinstance(neighbor.get(key), str) and neighbor[key]
            for key in ("group", "name")
        )
    )
    party = value.get("participants")
    require(isinstance(party, list) and bool(party))
    require(
        all(
            isinstance(cat, dict)
            and all(
                isinstance(cat.get(key), str) and cat[key] for key in ("id", "name")
            )
            for cat in party
        )
    )
    ids = [cat["id"] for cat in party]
    require(
        len(ids) == len(set(ids))
        and (value.get("leader_id") is None or value["leader_id"] in ids)
    )
    if "reported_account" in value:
        from .patrol_accounts import matches

        require(matches(value["reported_account"], value))
    witnesses = value.get("witnesses")
    require(
        isinstance(witnesses, list)
        and all(isinstance(key, str) and key in ids for key in witnesses)
    )
    require(
        len(witnesses) == len(set(witnesses))
        and (not value["public"] or bool(witnesses))
    )
    require(isinstance(value.get("effects"), dict))
    if "border_hunt" in value:
        from .border_hunts import valid

        incident = value["border_hunt"]
        require(
            valid(incident)
            and value["public"] is False
            and incident["patrol_id"] == value["patrol_id"]
            and incident["source_contract"] == value["source_contract"]
            and incident["tick"] == value["moon"] * 4 + value["week"]
            and incident["participants"] == ids
        )
    try:
        json.dumps(value, allow_nan=False)
    except (TypeError, ValueError):
        require(False)

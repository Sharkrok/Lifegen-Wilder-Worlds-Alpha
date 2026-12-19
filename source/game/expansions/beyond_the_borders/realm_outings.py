from copy import deepcopy
from hashlib import sha256
import json
import re

from .moonplace_guidance import GHOST_EVENT, GHOST_FAITH, GHOST_SITE
from .residence import REALM_PATROL_TAGS, history_only
from wilder_worlds_core.clan_relations import groups


PASSAGE = "afterlife_borders"
PASSAGE_EVENT = "wanderingalone_URDEAD_H1"
STARCLAN_BORDER = "starclan_border"
STARCLAN_KIT_VISIT = "df_kit_deadpatrol_E1"
STARCLAN_KIT_RETURN = "life_df_sam1"
REALM_BORDERS = {
    "unknown_residence": (PASSAGE, "dark_forest", "Borders of the afterlives"),
    "dark_forest": (STARCLAN_BORDER, "starclan", "StarClan border"),
}
BORDER_ORIGINS = {route[0]: origin for origin, route in REALM_BORDERS.items()}
BORDER_HASHES = {
    PASSAGE_EVENT: "1bbdaf8af34f1c665cea414ff863acdc4b1eb0b067555485c13bd851c7b4f4a9",
    STARCLAN_KIT_VISIT: "f98d9454d81af78d8bf9bd29010135d92eedc373fe4c3e9c41cdef995c37370f",
    STARCLAN_KIT_RETURN: "7626af653e7fbde98d05c6235d5fdf12fd5bb2db3d713356c353caecebf0fd75",
}
MOONPLACE_HASH = "c38ab8a1ab697a0699d15d3767d35049110517d266ed9cae41d3a5e2f49a6da7"
WATCH_PREFIX = "starclan_watch_"
WATCH_PREFIXES = {"starclan": WATCH_PREFIX, "dark_forest": "dark_forest_watch_"}
STARCLAN_MEDICINE_WATCH = "life_sc_sam1"
WATCH_EVENTS = {
    "deputy": ("dead_patrol_J3", "deputy"),
    "leader": ("leaderinteract_DEAD_H1", "kitten"),
    "medicine cat apprentice": (STARCLAN_MEDICINE_WATCH, "medicine cat"),
}
DARK_FOREST_CAMP_VISIT = "dead_patrol_J5"
DARK_FOREST_ELDER_WATCH = "life_df_leader_rad1"
DARK_FOREST_ELDER_PREFIX = "dark_forest_elders_"
FORMER_SCENE_HASHES = {
    DARK_FOREST_CAMP_VISIT: "750f5580630bda1a8f928a44360ea154f918f15f1ab1919f7ea7bf1648c55287",
    DARK_FOREST_ELDER_WATCH: "7c444945bde48c96b55db46ea2620045d721e0301bed7d74443a125bddcbfd9e",
    STARCLAN_MEDICINE_WATCH: "8a8f0e9d11119ac4357af5d9e629cc8dd2c1f147854e685293f0fcff34851dd8",
    "dead_patrol_J3": "205ccaec34c654e40d4082183a9606cabfaee8507fc08156eecc9e1c4e2adbb9",
    "leaderinteract_DEAD_H1": "74ecf53fcd7e5b24024312036f1d0a02040267fa4520c1e1ad52fad637b5ddd0",
    "life_sc_sam4": "53a54715ead6f9eb877c93a5a1a07eced1e926730c3480d457a8c9d5c3e62c9b",
    "dead_patrol_J4": "7d160c620e90af3766a663400014cc9e806b1920f437d9878a8b8c22ca8433f8",
}
LOCAL_EVENTS = {
    "starclan": frozenset(
        (
            "sc_kitten_c0",
            "sc_life_mediator_rad1",
            "life_sc_sam2",
            "life_sc_sam3",
            "life_sc_sam4",
            "dead_patrol_J4",
        )
    ),
    "dark_forest": frozenset(
        ("df_deadpatrol_E1", "life_df_elder_rad1", "life_df_sam3")
    ),
    "unknown_residence": frozenset(("life_ur_sam2",)),
}
RESIDENCE_CODES = {"starclan": "sc", "dark_forest": "df", "unknown_residence": "ur"}
LOCAL_TEXT = {
    "starclan": (
        "A familiar path winds through the starlight. You wonder how far it goes.",
        "The path leads you to a still pool. You settle down and watch the light drift across it.",
        "The path soon doubles back. You recognize the same bend and decide to head home.",
        "You turn toward home at the bend and leave the rest of the path for another night.",
    ),
    "dark_forest": (
        "Between the roots of two old trees, you notice a narrow trail you haven't followed.",
        "You follow the trail to a dry patch of ground where the trees block the wind.",
        "The trail sinks into mud. You turn back before the roots disappear from view.",
        "You circle back around the old roots and keep to the ground you know.",
    ),
    "unknown_residence": (
        "You notice a line of flat stones. You can see three clearly before the mist swallows the rest.",
        "You find a sheltered place to sit. The mist thins for a little while, and you watch it return.",
        "The stones grow harder to find, so you follow your own pawsteps back.",
        "You leave the stones where they are and follow your pawsteps away from the mist.",
    ),
}


def border_event(site_id, player_rank):
    if site_id == PASSAGE:
        return None if player_rank == "kitten" else PASSAGE_EVENT
    if site_id == STARCLAN_BORDER:
        return STARCLAN_KIT_VISIT if player_rank == "kitten" else STARCLAN_KIT_RETURN
    return None


def border_contact(cat, site_id, group):
    origin = BORDER_ORIGINS.get(site_id)
    if (
        origin is None
        or not cat.dead
        or history_only(cat)
        or cat.status.group_ID != group
    ):
        return False
    target = REALM_BORDERS[origin][1]
    return str(cat.status.group) == target and (
        target != "starclan" or str(cat.status.rank) == "kitten"
    )


def former_clan(game, player):

    for record in reversed(getattr(player.status, "group_history", ())):
        group = record.get("group")
        if group is None:
            continue
        kind = game.used_group_IDs.get(group)
        if kind == "player_clan" and group == "1":
            return group, game.clan, game.clan.displayname
        if kind == "other_clan":
            matches = [
                other
                for other in game.clan.all_other_clans
                if str(other.group_ID) == group
            ]
            if len(matches) == 1:
                return group, matches[0], matches[0].name
        if kind in (None, "player_clan", "other_clan"):
            return None
    return None


def clan_spirit(cat, world, group):
    if (
        world is None
        or not cat.dead
        or history_only(cat)
        or str(cat.status.group) != "dark_forest"
    ):
        return False
    clans = groups(world)
    last = next(
        (
            row["group"]
            for row in reversed(cat.status.group_history)
            if row["group"] in clans
        ),
        None,
    )
    return group is not None and last == group


def watch_prefix(realm, site_id):
    if site_id.startswith(DARK_FOREST_ELDER_PREFIX):
        return DARK_FOREST_ELDER_PREFIX if realm == "dark_forest" else None
    return WATCH_PREFIXES.get(realm)


def watch_event(realm, player_rank, site_id=None):
    if site_id and site_id.startswith(DARK_FOREST_ELDER_PREFIX):
        return (
            DARK_FOREST_ELDER_WATCH
            if realm == "dark_forest" and player_rank == "leader"
            else None
        )
    if realm == "dark_forest" and player_rank not in ("newborn", "kitten"):
        return DARK_FOREST_CAMP_VISIT
    if realm == "starclan" and player_rank in WATCH_EVENTS:
        return WATCH_EVENTS[player_rank][0]
    return None


def watch_plan(game, registry, player, group, *, site_id=None):
    player_rank, realm = str(player.status.rank), str(player.status.group)
    event = watch_event(realm, player_rank, site_id)
    if event is None:
        return None
    kind = "player_clan" if group == "1" else "other_clan"
    members = [
        cat
        for cat in registry.values()
        if not cat.dead
        and not history_only(cat)
        and cat.status.group_ID == group
        and str(cat.status.group) == kind
    ]
    if event == STARCLAN_MEDICINE_WATCH:
        medics = tuple(
            cat
            for cat in members
            if cat.in_camp
            and not cat.not_working()
            and str(cat.status.rank) == "medicine cat"
        )
        patients = tuple(
            cat
            for cat in members
            if cat.in_camp
            and cat.injuries
            and any(cat is not medic for medic in medics)
        )
        if not medics or not patients:
            return None
        cast = {"r_c:0": medics, "r_c:1": patients}
        peers = tuple(
            cat
            for cat in registry.values()
            if cat is not player
            and cat.dead
            and not history_only(cat)
            and cat.status.group_ID == player.status.group_ID
            and str(cat.status.group) == "starclan"
        )
        if peers:
            cast["r_c:2"] = peers
        return dict(event=event, cast=cast, recognition=False)
    if realm == "starclan":
        _, rank = WATCH_EVENTS[player_rank]
        members = [cat for cat in members if str(cat.status.rank) == rank]
        if rank == "deputy" and (
            len(members) != 1 or group == "1" and game.clan.deputy is not members[0]
        ):
            return None
    elif event == DARK_FOREST_ELDER_WATCH:
        members = [cat for cat in members if str(cat.status.rank) == "elder"]
    living = tuple(cat for cat in members if cat.in_camp and not cat.not_working())
    if not living:
        return None
    if realm == "starclan" or event == DARK_FOREST_ELDER_WATCH:
        return dict(event=event, cast={"r_c:0": living}, recognition=False)

    familiar = tuple(
        cat
        for cat in living
        if str(cat.status.rank) not in ("newborn", "kitten")
        and getattr(cat.relationships.get(player.ID), "like", 0) >= 20
    )
    escorts = tuple(
        cat
        for cat in registry.values()
        if cat is not player
        and cat.dead
        and not history_only(cat)
        and str(cat.status.group) == realm
        and cat.status.group_ID == player.status.group_ID
        and str(cat.status.rank) not in ("newborn", "kitten")
    )
    cast = {"r_c:0": familiar or living}
    if escorts:
        cast["r_c:1"] = escorts
    return dict(event=event, cast=cast, recognition=bool(familiar))


def allowed(event_id, realm, site, *, player_rank):
    if site["category"] == "realm_guidance":
        return (
            realm == "starclan" and site["id"] == GHOST_SITE and event_id == GHOST_EVENT
        )
    if site["category"] == "realm_border":
        return BORDER_ORIGINS.get(site["id"]) == realm and event_id == border_event(
            site["id"], player_rank
        )
    if site["category"] == "realm_watch":
        return event_id == watch_event(realm, player_rank, site["id"])
    return event_id in LOCAL_EVENTS[realm] or event_id == "ww_realm_outing_" + realm


def scene_rows(
    rows, realm, site, *, include_local, shunned, player_rank, former=None, watch=None
):
    for row in rows:
        event_id = row["patrol_id"]
        if not allowed(event_id, realm, site, player_rank=player_rank):
            continue
        if site["category"] == "realm_watch" and (
            watch is None or event_id != watch["event"]
        ):
            continue
        expected = (
            MOONPLACE_HASH
            if event_id == GHOST_EVENT
            else (BORDER_HASHES.get(event_id) or FORMER_SCENE_HASHES.get(event_id))
        )
        if expected is not None:
            encoded = json.dumps(row, sort_keys=True, separators=(",", ":")).encode()
            if sha256(encoded).hexdigest() != expected:
                continue
        if event_id in FORMER_SCENE_HASHES and former is None:
            continue
        row = deepcopy(row)
        if event_id == GHOST_EVENT:
            row["random_cats"] = {"r_c:0": {"group": ["player_clan"]}}
            row["intro_text"] = (
                "At the Moonplace, you find r_c:0 resting beside the water after this half-moon's journey."
            )
            row["decline_text"] = "You leave r_c:0 to rest and return to StarClan."
            success, failure = row["success_outcomes"][0], row["fail_outcomes"][0]
            success["text"] = (
                "You touch your nose to r_c:0 and send a dream of warmth and familiar voices. "
                "When r_c:0 stirs, the tension in {PRONOUN/r_c:0/poss} shoulders has eased."
            )
            success.pop("faith_effect")
            success["faith_effects"] = deepcopy(GHOST_FAITH)
            failure["text"] = (
                "You try to reach r_c:0, but the dream slips away. "
                "You stay nearby until {PRONOUN/r_c:0/subject} {VERB/r_c:0/wake/wakes}."
            )
            row["success_outcomes"], row["fail_outcomes"] = [success], [failure]
        elif event_id == DARK_FOREST_CAMP_VISIT:
            row["random_cats"] = {
                "r_c:0": {
                    "group": ["player_clan" if former[0] == "1" else "other_clan"]
                }
            }
            row.pop("relationships")
            success, failure = row["success_outcomes"], row["fail_outcomes"]
            success[0]["text"] = (
                "As you walk into the c_n camp, it becomes clear that no cat can see you. "
                "You drift past r_c:0 and hear {PRONOUN/r_c:0/object} remark on the sudden chill."
            )
            success[1]["text"] = success[1]["text"].replace(
                "the cats go about their day", "r_c:0 go about the day"
            )
            row["success_outcomes"] = success[:2]
            if watch["recognition"]:
                success[3]["text"] = success[3]["text"].replace("r_c:1", "r_c:0")
                row["success_outcomes"].append(success[3])
            row["fail_outcomes"] = failure[:1]
            if "r_c:1" in watch["cast"]:
                row["random_cats"]["r_c:1"] = {"residence": ["df"]}
                failure[1]["text"] = failure[1]["text"].replace("r_c:4", "r_c:1")
                row["fail_outcomes"].append(failure[1])
        elif site["category"] == "realm_watch":
            row["random_cats"]["r_c:0"]["group"] = [
                "player_clan" if former[0] == "1" else "other_clan"
            ]
            if event_id == STARCLAN_MEDICINE_WATCH:
                row["random_cats"]["r_c:1"]["group"] = row["random_cats"]["r_c:0"][
                    "group"
                ][:]
                if "r_c:2" not in watch["cast"]:
                    row["random_cats"].pop("r_c:2")
        if site["id"] == STARCLAN_BORDER:
            row["random_cats"] = {"r_c:0": {"residence": ["sc"], "rank": ["kitten"]}}
            if event_id == STARCLAN_KIT_RETURN:
                row["intro_text"] = row["intro_text"].replace(
                    "a starry-pelted kit", "the StarClan kit r_c:0"
                )
            else:
                outcome = row["success_outcomes"][1]
                outcome["text"] = outcome["text"].replace(
                    "a StarClan kit!", "r_c:0, a StarClan kit!"
                )

                row["fail_outcomes"][0]["text"] = (
                    "The glare makes it hard to see the path. You turn back while the Dark Forest is still in sight."
                )
                row["fail_outcomes"][1]["text"] = (
                    "You stumble onto the unfamiliar ground and startle r_c:0. "
                    "The kit bolts into the starlight, and you hurry back into the gloom."
                )
        if event_id in FORMER_SCENE_HASHES and former[0] != "1":
            for key in ("intro_text", "decline_text"):
                row[key] = re.sub(r"\bc_n\b", "o_c_n", row[key])
            for key in ("success_outcomes", "fail_outcomes"):
                for outcome in row.get(key, ()):
                    outcome["text"] = re.sub(r"\bc_n\b", "o_c_n", outcome["text"])
        if row.get("random_cats"):
            row["random_cats"].setdefault("y_c", {})["residence"] = [
                RESIDENCE_CODES[realm]
            ]
        if shunned and "shunned" not in row["tags"]:
            row["tags"].append("shunned")
        yield row
    if include_local and site["category"] == "realm":
        intro, success, failure, decline = LOCAL_TEXT[realm]
        tags = [REALM_PATROL_TAGS[realm]]
        if shunned:
            tags.append("shunned")
        yield dict(
            patrol_id="ww_realm_outing_" + realm,
            min_cats=1,
            max_cats=1,
            types=["lifegen"],
            tags=tags,
            intro_text=intro,
            chance_of_success=50,
            decline_text=decline,
            success_outcomes=[dict(text=success, frequency=4, exp=0)],
            fail_outcomes=[dict(text=failure, frequency=4, exp=0)],
        )

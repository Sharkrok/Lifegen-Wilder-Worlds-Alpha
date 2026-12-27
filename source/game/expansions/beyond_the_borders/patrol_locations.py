from copy import deepcopy
from . import flood_routes
from wilder_worlds_core.record_copy import copy_json_record
import re

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.hearing_jurisdiction import member
from wilder_worlds_core.medical_care import MARIGOLD_SEARCH
from wilder_worlds_core.patrol_officials import (
    available_outcomes,
    named_officials,
    outcome_texts,
)
from wilder_worlds_core.river_events import APPRENTICE_SWIM, swimming_site
from wilder_worlds_core.services import rank, optional_callback
from .moonplace_guidance import GHOST_EVENT, GHOST_FAITH, GHOST_SITE
from .patrol_creation import LEADER_STROLL
from .patrol_expeditions import (
    DIPLOMACY_FAMILIES,
    FAMILIES,
    available as expedition_reports,
    can_plan as can_plan_expedition,
    available_delegates,
    eligible_leaders,
)
from .patrol_receipts import weekly_border_reports
from .residence import REALM_PATROL_TAGS
from .territory_records import TWOLEG_BEACH, TWOLEG_PLAINS


REALM_SITES = ("realm", "realm_border", "realm_watch", "realm_guidance")
CAMP_OUTINGS = (
    {f"lifegen_kit{number}" for number in range(1, 19)}
    | {f"lifegen_app{number}" for number in (3, 11, 13, 14, 15, 17, 19, 30, 31)}
    | {f"life_mediapp_og{number}" for number in range(1, 9)}
    | {f"life_qapp_og{number}" for number in range(1, 5)}
    | {
        "lg_shunned_kit_J1",
        "life_shunkit_Guy1",
        "lifegen_kit_R1",
        "lg_app_shunned_J1",
        "lg_app_shunned_R2",
        "life_medapp_og1",
        "life_medapp_og3",
        "life_medapp_og5",
        "life_medapp_og6",
        "lg_medcatapp_shunned_J1",
        "life_qapp_R1",
        "life_qapp_R2",
        "lg_queenapp_shunned_J1",
        "life_queenappmusical_PS1",
        "lg_mediatorapp_shunned_J1",
        "life_warrior_og6",
        "life_warrior_og9",
        "life_warrior_og11",
        "life_warrior_og13",
        "life_warrior_og15",
        "life_warrior_og16",
        "lg_shunned_warrior_J1",
        "life_warrior_J1",
        "lg_dep_og1",
        "lg_dep_og2",
        "lg_dep_og4",
        "lg_dep_og7",
        "lg_dep_og10",
        "lg_deputy_shunned_J1",
        "lg_deputy_shunned_J2",
        "life_dep_J1",
        "lifegen_deputy_SQ1",
        "life_lead_og1",
        "life_lead_og2",
        "life_lead_og4",
        "life_lead_og5",
        "life_lead_og6",
        "life_lead_og7",
        "lg_leader_shunned_J1",
        "life_lead_CZ1",
        "life_lead_R1",
        "life_lead_R2",
        "leaderwithkits_H1",
        "life_med_og1",
        "life_med_og2",
        "life_med_og4",
        "life_med_og5",
        "life_med_og6",
        "life_med_og7",
        "lg_medcat_shunned_J1",
        "life_med_Guy1",
        "life_Med_Guy2",
        "life_Med_Guy3",
        "life_medcat_rad1",
        "life_medi_og1",
        "life_medi_og2",
        "life_medi_og3",
        "lg_mediator_shunned_J1",
        "life_medi_R1",
        "lg_elder_og1",
        "lg_elder_og2",
        "lg_elder_og3",
        "lg_elder_og4",
        "lg_elder_og5",
        "lg_elder_og7",
        "lg_elder_og8",
        "lg_elder_og9",
        "lg_elder_shunned_J1",
        "life_elder_R1",
        "life_elder_R2",
        "life_queen_og1",
        "life_queen_og2",
        "life_queen_og3",
        "life_queen_og5",
        "life_queen_R1",
        "life_queen_R2",
        "life_queen_R3",
        "life_queen_R4",
        "life_queen_R5",
        "life_queen_R6",
        "lg_queen_shunned_J1",
        "IG_rarequeen_imaginaryfriend_H1",
        "life_queen_J1",
    }
)
TRAINING_APPRENTICE_OUTINGS = {
    "lifegen_app1",
    "lifegen_app12",
    "lifegen_app16",
    "lifegen_app21",
    "lifegen_app28",
    "lifegen_32",
}
BORDER_APPRENTICE_OUTINGS = {
    "lifegen_app2",
    "lifegen_app7",
    "lifegen_app8",
    "lifegen_app10",
    "lifegen_app22",
}
NAMED_APPRENTICE_BORDERS = {"lifegen_app7", "lifegen_app8"}
UNASSIGNED_APPRENTICE = "normalpatrol_app_H1"
WARRIOR_MOUSE = "life_warrior_og1"
DEPUTY_PATROL = "life_warrior_og4"
WARRIOR_HUNTS = {WARRIOR_MOUSE, "life_warrior_og7", "life_warrior_og8"}
TRAINING_OUTINGS = frozenset(
    {
        "life_warrior_og5",
        "lg_dep_og3",
        "lg_dep_og5",
        "lg_dep_og12",
        "life_medi_og4",
        "life_medi_R2",
    }
)
RIVER_OUTINGS = frozenset({"life_warrior_og14", "life_warrior_og17", "lg_dep_og8"})
PERSONAL_DIPLOMACY = frozenset({"life_lead_og3", LEADER_STROLL, "life_medi_og5"})
NAMED_BORDER_OUTINGS = frozenset(
    {
        "life_warrior_og2",
        "lg_dep_og6",
        "lg_dep_og13",
        "life_lead_og3",
        "life_lead_R3",
        "life_Med_Guy4",
        "life_medi_og5",
    }
)
OUTER_BORDER_OUTINGS = frozenset(
    {"life_warrior_og10", "lg_dep_og9", "lg_dep_og11", "life_mediator_rad1"}
)
ELDER_FOX_WALK = "lg_elder_og6"

SHORE_PATROLS = frozenset(
    {
        "bch_train_session1",
        "bch_train_stuck1",
        "bch_train_stuck2",
        "bch_train_stuck3",
        "bch_train_soloapp1",
        "bch_train_solo2",
        "bch_train_octopus1",
        "bch_train_octopus2",
        "bch_train_stormwaves1",
        "bch_train_shellhunt1",
        "bch_train_sunset1",
        "bch_train_biolumin1",
        "bch_train_arguingromance1",
        "bch_training_dolphinlore1",
        "bch_train_nessie1",
        "bch_train_mauifishing_storylocked1",
        "bch_train_mauislowingthesun_storylocked1",
        "bch_train_themoonandthetides_storylorelocked1",
        "bch_train_glnl_romantic_oceanswim1",
        "bch_train_greenleaf_twolegmigration_lorelocked1",
        "bch_train_greenleafmudflats",
        "bch_train_greenleaf_dryhot1",
        "bch_train_lore1",
        "bch_train_lore2",
        "bch_train_leaffall_lifeguarding_storyloreswimmerlocked1",
        "bch_train_elephantseal1",
        "bch_train_newleaf_keepyourfooting_loreteacherswimmerrunnerlocked1",
        "bch_med_herblocation2",
        "bch_hunt_solo2",
        "bch_hunt_octopus1",
        "bch_hunt_octopus2",
        "bch_hunt_octopus3",
        "bch_hunt_octopus4",
        "bch_hunt_eagleswim1",
        "bch_hunt_redfox_scavenge1",
        "bch_hunt_foxgray_scavenge1",
        "bch_hunting_patrol_dolphinofferings1",
        "bch_hunt_nessie1",
        "bch_hunt_bishopfish1",
        "bch_hunt_fish1",
        "bch_hunt_fish2",
        "bch_hunt_wareprey_lorelocked1",
        "bch_hunt_nlgl_ganneteggtheft",
        "bch_hunt_random_siblings2warriorslocked3",
        "bch_hunt_random_siblings3to6warriorslocked3",
        "bch_hunt_random_siblings2warriorslocked5",
        "bch_hunt_random_siblings3to6warriorslocked5",
        "bch_hunt_leafbaresnowstorm1",
        "bch_hunt_leafbaresnowstorm2",
        "bch_hunt_leafbaresnowstorm3",
        "date_storm",
        "date_sea",
        "beach_coquina",
        "life_warrior_og19",
        "life_warrior_og20",
        "life_warrior_og21",
        "life_warrior_og22",
    }
)
WATERSIDE_DATES = frozenset({"pond_encounter", "fishing_encounter", "poly_date_J2"})
TWOLEG_BEACH_HUNTS = frozenset(
    {
        "bch_gen_hunt_twolegplace1",
        "bch_gen_hunt_twolegplace2",
        "bch_hunt_gonetwolegden_solo",
        "bch_hunt_gonetwolegden_solo_app",
        "bch_hunt_twolegdencatdare1",
        "bch_hunt_gonetwolegtrap1",
        "bch_hunt_gonetwolegtrap2",
        "bch_hunt_twolegsobject1",
        "bch_hunt_greenleaf_picnicheist",
    }
)
TWOLEG_PLAINS_HUNTS = frozenset(
    {
        "pln_hunt_twolegplace1",
        "pln_hunt_twolegplace2",
        "pln_hunt_windmill1",
        "pln_hunt_gonetwolegden1",
        "pln_hunt_gonetwolegden2",
        "pln_hunt_twolegdencatdare1",
        "pln_hunt_gonetwolegtrap1",
        "pln_hunt_gonetwolegtrap2",
        "pln_hunt_greenleaf_twolegsobject1",
    }
)
TWOLEG_SITE_BIOMES = {TWOLEG_BEACH: "beach", TWOLEG_PLAINS: "plains"}
TWOLEG_HUNT_SITES = {
    **dict.fromkeys(TWOLEG_BEACH_HUNTS, TWOLEG_BEACH),
    **dict.fromkeys(TWOLEG_PLAINS_HUNTS, TWOLEG_PLAINS),
}
SHELTERED_BEACH_TRAINING = frozenset(
    {
        "bch_train_leafbare_icebergmyth_storylocked1",
        "bch_train_leafbare_stormfables_storylorelocked1",
    }
)


CATEGORIES = {
    "training": {"training"},
    "border": {"border"},
    "med": {"water", "border", "scenic", "landmark", "refuge", "cave"},
    "hunting": {"water", "landmark", "refuge", "scenic", "cave", "border"},
    "date": {"landmark", "refuge", "scenic", "meeting", "realm"},
    "life": {
        "camp",
        "training",
        "water",
        "landmark",
        "refuge",
        "scenic",
        "cave",
        "moonplace",
        "border",
        "outside",
        *REALM_SITES,
    },
}


def beach_shore(site):
    return site["id"] == "river_edge" and site.get("biome") == "beach"


def site_fits(site, kind):
    if not site["discovered"] or not site["available"]:
        return False
    if site["id"] in TWOLEG_SITE_BIOMES:
        return site.get("biome") == TWOLEG_SITE_BIOMES[site["id"]] and kind in (
            "hunting",
            "life",
        )
    if kind in ("training", "med") and beach_shore(site):
        return True
    if site["category"] not in CATEGORIES.get(kind, set()):
        return False
    if kind == "med" and site["category"] == "border":
        return site.get("kind") in ("inner", "clan")
    if kind == "hunting" and site["category"] == "border":
        return site.get("kind") == "outer"
    return True


def expand_records(state, rows):

    result = []
    for record in rows:
        if "poi" not in record:
            result.append(copy_json_record(record))
            continue
        requirement = record["poi"]
        if not isinstance(requirement, dict) or set(requirement) - {"category", "name"}:
            continue
        values = {}
        for key in ("category", "name"):
            value = requirement.get(key, [])
            value = [value] if isinstance(value, str) else value
            if not isinstance(value, list) or any(
                not isinstance(v, str) or not v for v in value
            ):
                break
            values[key] = value
        else:
            for site in state["sites"].values():
                if (
                    not site["discovered"]
                    or not site["available"]
                    or site["category"] in (*REALM_SITES, "meeting")
                    or values["category"]
                    and site["category"] not in values["category"]
                    or values["name"]
                    and site["id"] not in values["name"]
                ):
                    continue

                def adjust(value):
                    if isinstance(value, str):
                        return value.replace("POI", site["name"])
                    if isinstance(value, list):
                        return [adjust(v) for v in value]
                    if isinstance(value, dict):
                        return {k: adjust(v) for k, v in value.items()}
                    return value

                row = adjust(deepcopy(record))
                row["patrol_id"] = record["patrol_id"] + "__" + site["id"]
                row["brook_poi"] = site["id"]
                result.append(row)
    return result


def unassigned_apprentice_successes(site):

    if swimming_site(site):
        return (3,)
    return {
        "camp": (0, 5, 6, 7, 8, 9),
        "training": (1,),
        "border": (2, 4),
        "landmark": (2,),
        "refuge": (2,),
        "scenic": (2,),
    }.get(site["category"], ())


def warrior_outcomes(event, site):

    if event.patrol_id == WARRIOR_MOUSE:
        if site.get("kind") != "outer":
            return {
                "success_outcomes": [
                    row for row in event.success_outcomes if not row.new_cat
                ]
            }
    elif event.patrol_id == DEPUTY_PATROL:
        if site.get("kind") == "clan":
            return {
                "success_outcomes": [
                    row for row in event.success_outcomes if not row.new_cat
                ]
            }
        if site.get("kind") == "outer":
            return {
                "success_outcomes": [
                    row for row in event.success_outcomes if "o_c_n" not in row.text
                ]
            }
    return {}


def leader_stroll_outcomes(event, site, *, neighboring_leader=False):
    success = {0, 3, 5}
    failure = {0, 2, 3, 4}
    if neighboring_leader:
        success.update((1, 4))
        failure.add(1)
    elif site.get("kind") == "outer":
        success.add(2)
    elif site["id"] in TWOLEG_SITE_BIOMES:
        success.add(6)
    return {
        "success_outcomes": [
            row for index, row in enumerate(event.success_outcomes) if index in success
        ],
        "fail_outcomes": [
            row for index, row in enumerate(event.fail_outcomes) if index in failure
        ],
    }


def event_fits(
    event,
    site,
    *,
    clan_stories=None,
    residence=None,
    former_clan_alias=None,
    resident_team=False,
    herb_habitat=False,
    officials=(),
    date_clan=False,
):
    from wilder_worlds_core.border_greeting import authored
    from .patrol_creation import (
        compatible,
        NAMED_CROSSINGS,
        TWOLEG_MEETINGS,
        nursery_arrival,
    )

    if not compatible(event, site, clan_stories=clan_stories):
        return False
    if authored(event):
        return (
            not resident_team
            and (residence or {}).get("kind") in ("home", "foreign")
            and site.get("neighbor") != residence["group"]
        )
    event_id = getattr(event, "patrol_id", None)
    category = site["category"]
    kind = site.get("kind")
    if (
        event_id in WARRIOR_HUNTS or event_id == LEADER_STROLL
    ) and category not in CATEGORIES["hunting"]:
        return False
    if event_id in NAMED_BORDER_OUTINGS and kind != "clan":
        return False
    if event_id == DEPUTY_PATROL and kind not in ("clan", "outer"):
        return False
    if event_id in TRAINING_OUTINGS and category != "training":
        return False
    if event_id in OUTER_BORDER_OUTINGS and kind != "outer":
        return False
    if event_id == MARIGOLD_SEARCH and category not in (
        "water",
        "refuge",
        "scenic",
        "training",
    ):
        return False
    if event_id == "life_warrior_og12" and category not in (
        "water",
        "refuge",
        "scenic",
        "training",
    ):
        return False
    if event_id in RIVER_OUTINGS and (
        site["id"] != "river_edge" or "river" not in site["name"].casefold()
    ):
        return False
    if event_id in CAMP_OUTINGS and category != "camp":
        return False
    if event_id == ELDER_FOX_WALK and category not in ("landmark", "refuge", "scenic"):
        return False
    if event_id in TRAINING_APPRENTICE_OUTINGS and category != "training":
        return False
    if event_id in BORDER_APPRENTICE_OUTINGS and category != "border":
        return False
    if event_id in NAMED_APPRENTICE_BORDERS and site.get("kind") != "clan":
        return False
    if event_id == APPRENTICE_SWIM and not swimming_site(site):
        return False
    if event_id == UNASSIGNED_APPRENTICE and not unassigned_apprentice_successes(site):
        return False
    if event_id == "life_medapp_og2" and category not in (
        "water",
        "refuge",
        "scenic",
        "training",
    ):
        return False
    if event_id == "life_medapp_og4" and site["id"] not in ("spring", "refuge"):
        return False
    shore = beach_shore(site)
    twoleg_biome = TWOLEG_SITE_BIOMES.get(site["id"])
    twoleg_site = (
        site["id"] if twoleg_biome and site.get("biome") == twoleg_biome else None
    )
    if (
        event_id in TWOLEG_MEETINGS or event_id == "life_warrior_og18"
    ) and twoleg_site is None:
        return False
    if event_id in SHORE_PATROLS and not shore:
        return False
    if event_id in WATERSIDE_DATES and site["id"] != "river_edge":
        return False
    if event_id in TWOLEG_HUNT_SITES and TWOLEG_HUNT_SITES[event_id] != twoleg_site:
        return False
    if event_id in SHELTERED_BEACH_TRAINING and shore:
        return False
    marker = getattr(event, "brook_poi", None)
    if marker is not None and marker != site["id"]:
        return False
    tags = getattr(event, "tags", ())
    if site["category"] in REALM_SITES:
        expected = REALM_PATROL_TAGS.get((residence or {}).get("group_type"))
        if (
            expected is None
            or expected not in tags
            or any(tag in tags for tag in REALM_PATROL_TAGS.values() if tag != expected)
        ):
            return False
    elif any(tag in tags for tag in ("df", *REALM_PATROL_TAGS.values())):
        return False
    text = str(event.intro_text).lower()
    name = site["name"].lower()
    outcomes = sum(
        (
            list(getattr(event, field, ()) or ())
            for field in (
                "success_outcomes",
                "fail_outcomes",
                "antag_success_outcomes",
                "antag_fail_outcomes",
            )
        ),
        [],
    )
    if residence is not None and residence["kind"] != "home":
        unbound = {"future_event"}
        local_nursery = residence["kind"] == "foreign" and nursery_arrival(event, site)
        if not resident_team:
            unbound.add("outsider_rep")
            if not (
                residence["kind"] == "foreign"
                and (
                    event_id == LEADER_STROLL
                    and category == "border"
                    and kind == "outer"
                    or local_nursery
                )
            ):
                unbound.add("new_cat")
            if not (
                event_id in PERSONAL_DIPLOMACY
                and category == "border"
                and kind == "clan"
                and residence["kind"] == "foreign"
            ):
                unbound.add("other_clan_rep")
        if any(any(getattr(row, field, None) for field in unbound) for row in outcomes):
            return False
        if resident_team and any(
            getattr(row, "other_clan_rep", None) is not None for row in outcomes
        ):
            if category != "border" or site.get("kind") != "clan":
                return False
        if any(
            getattr(row, "herbs", None) or getattr(row, "prey", None)
            for row in outcomes
        ):
            if residence["kind"] == "realm":
                return False
            if not herb_habitat and any(
                "random_herbs" in (getattr(row, "herbs", ()) or ()) for row in outcomes
            ):
                return False
        texts = [event.intro_text, getattr(event, "decline_text", "")] + [
            getattr(row, "text", "") for row in outcomes
        ]
        allowed_names = {former_clan_alias}
        aliases = r"\b(?:c_n|l_n|d_n|l_c|d_c)\b"
        if date_clan and residence["kind"] == "foreign":
            allowed_names.add("c_n")
        if local_nursery:
            allowed_names.add("c_n")
        if resident_team:
            allowed_names.add("c_n")
            texts.extend(value for row in outcomes for value in outcome_texts(row))
            if not named_officials(texts) <= set(officials):
                return False
        if any(
            alias not in allowed_names
            for value in texts
            for alias in re.findall(aliases, str(value))
        ):
            return False
        if (
            not resident_team
            and not local_nursery
            and getattr(event, "biome", ["any"]) != ["any"]
        ):
            return False
    named_border = category == "border" and site.get("kind") == "clan"
    if getattr(event, "other_clan", False) and not named_border:
        return False
    if (
        not named_border
        and former_clan_alias != "o_c_n"
        and any(
            "o_c_n" in str(value)
            for value in [event.intro_text, getattr(event, "decline_text", "")]
            + [
                getattr(row, field, "")
                for row in outcomes
                for field in ("text", "history_death", "history_scar")
            ]
        )
    ):
        return False
    if category in REALM_SITES:
        if any(
            any(
                getattr(row, field, None)
                for field in (
                    "dead_cats",
                    "lost_cats",
                    "murder",
                    "convert",
                    "injury",
                    "accessory",
                )
            )
            for row in outcomes
        ):
            return False
        return all(
            not getattr(row, "faith_effects", None)
            or (
                category == "realm_guidance"
                and site["id"] == GHOST_SITE
                and event.patrol_id == GHOST_EVENT
                and row in event.success_outcomes
                and row.faith_effects == GHOST_FAITH
            )
            for row in outcomes
        )
    if category == "border":
        if (
            named_border
            and getattr(event, "patrol_id", None) not in NAMED_CROSSINGS
            and re.search(r"\b(?:rogues?|loners?|kittypets?)\b", text)
        ):
            return False
        if site.get("kind") == "inner":
            if any(
                any(
                    getattr(row, field, False)
                    for field in ("dead_cats", "lost_cats", "murder", "new_cat")
                )
                for row in outcomes
            ):
                return False
            if re.search(
                r"\b(?:rogues?|loners?|kittypets?|ambush\w*|war|battle\w*)\b", text
            ):
                return False
        return True
    water = category == "water" and site["id"] != "well" or site["id"] == "river_edge"
    terrain = [
        (r"\b(?:river|stream|lake|pond)\b", water and not shore),
        (r"\b(?:shore|beach)\b", water or twoleg_site == TWOLEG_BEACH),
        (r"\b(?:cave|cavern)\b", category == "cave" or "cave" in name),
        (r"\b(?:twoleg nest|twolegplace)\b", twoleg_site is not None),
    ]
    return all(not re.search(pattern, text) or allowed for pattern, allowed in terrain)


class PatrolRoutes:
    def __init__(
        self, host, available, *, duty_active=lambda cat: False, residence=None
    ):
        self.host, self.available, self.duty_active = host, available, duty_active
        self.residence = residence

    def current(self):
        here = self.residence() if self.residence is not None else None
        if here is not None and here["kind"] not in ("home", "foreign"):
            raise ValueError("Team patrols need a living Clan residence.")
        return here

    def read(self):
        self.current()
        return self.host.read()

    def sites(self, kind):
        state = self.read()
        return [
            deepcopy(site)
            for site in state["sites"].values()
            if site_fits(site, kind)
            and not flood_routes.restriction(self.host.game, state, site)
        ]

    def available_on_patrol(self, cat, cats, kind, period):
        if getattr(cat, "moons", 6) >= 6:
            return self.available(cat)
        from wilder_worlds_core.early_training import pupil

        return (pupil(cat) and self._supervised(cat, cats, kind, period)
                and self.available(cat, supervised=True))

    def _supervised(self, pupil, cats, kind, period):
        if any(cat.ID == pupil.mentor and rank(cat) in ("warrior", "deputy", "leader") for cat in cats):
            return True
        # The weekly plan can assign temporary cover while a mentor recovers.
        runtime = getattr(self.host.game, "_wilder_worlds_runtime", None)
        if "the-warriors-path" not in getattr(runtime, "selected", ()):
            return False
        from expansions.the_warriors_path import activity_native, mentor_cover

        row = activity_native.EXECUTING.get()
        return (row is not None and row["kind"] == kind and row["period"] == period
                and set(row["participants"]) == {cat.ID for cat in cats}
                and mentor_cover.live_for(row, pupil, self.host.owner, self.host.game))

    def prepare(
        self,
        expected,
        site_id,
        cats,
        kind,
        *,
        expedition=None,
        leader=None,
        period=None,
    ):
        residence = self.current()
        current = self.host.read()
        if current != expected:
            raise ValueError("Territory changed. Choose the patrol location again.")
        site = current["sites"].get(site_id)
        if (
            site is None
            or not site_fits(site, kind)
            or flood_routes.restriction(self.host.game, current, site)
        ):
            raise ValueError("Choose a discovered location for this patrol type.")
        cats = list(cats)
        if not 1 <= len(cats) <= 6 or len({cat.ID for cat in cats}) != len(cats):
            raise ValueError("Choose one to six distinct registered patrol cats.")
        clan, game = self.host.game.clan, self.host.game
        clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
        family = None
        if expedition is not None:
            if not can_plan_expedition(clan):
                raise ValueError("You can plan an expedition once you become an apprentice.")
            report = expedition_reports(current, clock).get(expedition)
            if kind != "border" or report is None or report["id"] != site_id:
                raise ValueError(
                    "This expedition report is unavailable at the selected destination."
                )
            family = report["expedition_kind"]
            minimum = FAMILIES[family]["event"]["min_cats"]
            if len(cats) < minimum or leader not in {
                cat.ID for cat in eligible_leaders(cats, family)
            }:
                raise ValueError(
                    f"Choose at least {minimum} cats and an eligible expedition leader."
                )
        elif (
            kind == "border" or kind == "med" and site.get("neighbor") is not None
        ) and (site_id in weekly_border_reports(current, clock, period)):
            raise ValueError("This border has already been patrolled at that time.")
        if family not in DIPLOMACY_FAMILIES and any(
            rank(cat) == "mediator" for cat in cats
        ):
            raise ValueError("A mediator can join this team for border talks.")
        from .territory_surveys import recorded_outing

        field_spent = (
            optional_callback(game, "weekly.activity.field-spent")
            if period is not None
            else None
        )
        if (period is not None and field_spent is None
                and "the-warriors-path" in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())):
            from expansions.the_warriors_path.time_slots import field_used

            def field_spent(cat, slot):
                return field_used(cat, slot, game)

        for cat in cats:
            if (
                self.host.owner.all_cats.get(cat.ID) is not cat
                or not self.available_on_patrol(cat, cats, kind, period)
                or residence is not None
                and not member(cat, residence["group"])
                or (
                    field_spent(cat, period)
                    if field_spent is not None
                    else cat.ID in {str(value) for value in game.patrolled}
                )
            ):
                raise ValueError(
                    "A selected cat is unavailable at that time."
                )
            if reason := recorded_outing(current, cat, clock, period):
                raise ValueError(reason)
        ticks = [cat for cat in cats if self.duty_active(cat)]
        medics = [
            cat
            for cat in cats
            if cat not in ticks
            and rank(cat) in ("medicine cat", "medicine cat apprentice")
        ]
        if kind == "med" and not medics or ticks and (kind != "med" or not medics):
            raise ValueError(
                "Herb gathering and tick-duty helpers need a separate medicine-cat escort."
            )
        neighbor = None
        if site["category"] == "border" and site.get("kind") == "clan":
            target = site["neighbor"]
            matches = (
                [clan]
                if target == "1"
                else [
                    other
                    for other in clan.all_other_clans
                    if str(other.group_ID) == target
                ]
            )
            if len(matches) != 1:
                raise ValueError("The selected neighboring Clan identity needs review.")
            neighbor = matches[0]
        context = dict(
            site=deepcopy(site),
            kind=kind,
            category="clangen",
            cat_ids=tuple(cat.ID for cat in cats),
            neighbor=neighbor,
            frame=self.host.frame(),
            revision=current["revision"],
        )
        if period is not None:
            context["activity_period"] = period
        if expedition is not None:
            context.update(
                expedition=expedition, expedition_leader=leader, expedition_kind=family
            )
            if family in DIPLOMACY_FAMILIES:
                delegates = available_delegates(self.host.owner, clan, site["neighbor"])
                if not delegates:
                    raise ValueError(
                        "The neighboring Clan has no available deputy or leader for the talks."
                    )
                context["expedition_delegate"] = delegates[0]
        if residence is not None:
            context.update(
                residence=residence,
                residence_scope=deepcopy(current.get("residence_scope")),
                player_ref=clan.your_cat,
            )
        if residence is not None and residence["kind"] == "foreign":
            biome = site.get("biome")
            if not biome or biome == "unknown":
                biome = current.get("ecology", {}).get("biome")
            context["biome"] = biome
        return context

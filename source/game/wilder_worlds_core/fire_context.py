from copy import deepcopy
from hashlib import sha256

from integration.quarter_moon.clock import Calendar
from .clan_relations import groups
from .hearing_jurisdiction import current_group, member
from .services import optional_callback


KEY = "ww_wildfire_episodes"
MARKER = "_ww_fire_source"
HERBS = "gen_misc_herb_greenleafdestruction1"
MASS = "multi_death_massdeath_fire1"
SOURCES = {
    "dst_injury_flame_anymultiage1": {
        "hash": "7a201ca23a7c21fad1ca7a5dc688400189138b3e94dfe31bf10d9932f8d25353",
        "outdoor": True,
        "contract": {},
        "text": "Embers from the wildfire blow into the nursery "
        "bedding. m_c carries r_c to the open clearing, "
        "scorching {PRONOUN/m_c/poss} own pelt while escaping "
        "the flames.",
    },
    "dst_injury_spikyspinifex2": {
        "hash": "71fd9650a7b41d78750a650650c077518a2e555439e4cf7afca3754023685156",
        "outdoor": True,
        "contract": {},
        "text": "As the wildfire reaches the spinifex near camp, m_c and "
        "r_c help each other through a gap in the burning grass. "
        "Both make it to open ground, but the flames leave them "
        "with burns.",
    },
    "fst_injury_burn_greenleafany1": {
        "hash": "ec43d6e45864b12b8865304f845cb81e7cbec4caf77885a04d89aceb95bc5b19",
        "outdoor": True,
        "contract": {},
        "text": "Flames catch m_c's fur as the wildfire reaches the "
        "camp entrance. r_c helps {PRONOUN/m_c/object} pull "
        "free and smother the burning fur. The two reach open "
        "ground, where they can check m_c's burns.",
    },
    "fst_injury_burn_greenleafmultiage1": {
        "hash": "71083e038149304872618f41a6e43d4b0b9456181f233fb0a61a583e8ea7a54e",
        "outdoor": True,
        "contract": {},
        "text": "An ember from the wildfire catches in the nursery "
        "bedding. m_c pulls r_c out through the smoke and "
        "carries {PRONOUN/r_c/object} to safety, burning "
        "{PRONOUN/m_c/poss} pelt during the escape.",
    },
    "gen_death_fire_any1": {
        "hash": "4a3e4fb19f1d0eafa78a4a16c9766eb2c724bc87ae1cf90371ad2453147c2812",
        "outdoor": False,
        "contract": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c was killed in a fire while trying to save r_c.",
                }
            ],
            "injury": [],
            "tags": [],
            "relationships": [
                {
                    "cats_from": ["r_c"],
                    "cats_to": ["m_c"],
                    "mutual": False,
                    "values": ["like", "respect"],
                    "amount": 40,
                    "log": {
                        "cats_from": "cat_to saved "
                        "cat_from from a "
                        "fire but was burned "
                        "alive in the "
                        "process."
                    },
                }
            ],
            "supplies": [],
            "exclude_involved": [],
            "m_c": {
                "age": ["-kitten"],
                "status": ["any"],
                "relationship_status": [],
                "trait": [
                    "bold",
                    "ambitious",
                    "compassionate",
                    "daring",
                    "confident",
                    "fierce",
                    "loyal",
                    "loving",
                    "responsible",
                ],
                "dies": True,
                "skill": [],
                "not_skill": [],
                "not_trait": [],
                "backstory": [],
                "gender": [],
            },
            "r_c": {
                "age": ["any"],
                "status": ["any"],
                "relationship_status": [],
                "skill": [],
                "not_skill": [],
                "trait": [],
                "not_trait": [],
                "backstory": [],
                "dies": False,
                "gender": [],
            },
            "sub_type": [],
            "new_cat_attributes": [],
            "new_accessory": [],
            "new_gender": [],
            "outsider": {},
            "other_clan": {},
            "future_event": {},
            "faith_effect": 0,
        },
        "text": "m_c was burned alive while trying to save r_c from a fire.",
    },
    "gen_death_fire_anylead1": {
        "hash": "9c4a2568ef34c3abf9e98a3c35015ece1a70c9e32392916b007051d504457583",
        "outdoor": False,
        "contract": {
            "history": [
                {
                    "cats": ["m_c"],
                    "death": "m_c was killed in a fire trying "
                    "to save {PRONOUN/m_c/poss} "
                    "Clanmates.",
                }
            ],
            "injury": [],
            "tags": ["all_lives", "no_body"],
            "relationships": [
                {
                    "cats_from": ["clan", "high_stable"],
                    "cats_to": ["m_c"],
                    "values": ["like", "trust", "respect"],
                    "amount": 30,
                    "log": {
                        "cats_from": "cat_from will "
                        "always remember "
                        "how cat_to gave "
                        "every last life "
                        "to save "
                        "{PRONOUN/cat_to/poss} "
                        "Clanmates from "
                        "a fire."
                    },
                }
            ],
            "supplies": [],
            "exclude_involved": [],
            "m_c": {
                "status": ["leader"],
                "trait": [
                    "bold",
                    "ambitious",
                    "compassionate",
                    "daring",
                    "confident",
                    "fierce",
                    "loyal",
                    "loving",
                    "responsible",
                ],
                "dies": True,
                "age": ["any"],
                "relationship_status": [],
                "skill": [],
                "not_skill": [],
                "not_trait": [],
                "backstory": [],
                "gender": [],
            },
            "r_c": {},
            "sub_type": [],
            "new_cat_attributes": [],
            "new_accessory": [],
            "new_gender": [],
            "outsider": {},
            "other_clan": {},
            "future_event": {},
            "faith_effect": 0,
        },
        "text": "m_c was burned alive while trying to save {PRONOUN/m_c/poss} "
        "Clanmates from a fire.",
    },
    "multi_death_massdeath_fire1": {
        "hash": "187959b29d7e75e17d10f9c6912a37c7637b70e8af6fcda986cc39fb069a2332",
        "outdoor": False,
        "contract": {
            "history": [
                {
                    "cats": ["multi_cat"],
                    "death": "m_c died in a fire that raged through camp.",
                }
            ],
            "injury": [],
            "tags": [],
            "relationships": [],
            "supplies": [],
            "exclude_involved": [],
            "m_c": {
                "age": ["any"],
                "status": ["any"],
                "relationship_status": [],
                "skill": [],
                "not_skill": [],
                "trait": [],
                "not_trait": [],
                "backstory": [],
                "dies": False,
                "gender": [],
            },
            "r_c": {},
            "sub_type": ["mass_death"],
            "new_cat_attributes": [],
            "new_accessory": [],
            "new_gender": [],
            "outsider": {},
            "other_clan": {},
            "future_event": {},
            "faith_effect": 0,
        },
        "text": "multi_cat are killed after a fire rages through the camp.",
    },
    "gen_misc_herb_greenleafdestruction1": {
        "hash": "e59262fdcecdb9e6dbc6a65501a4fa5d3fa4f71de353b93a09778b67b94a42f3",
        "outdoor": False,
        "contract": {
            "history": [],
            "injury": [],
            "tags": [],
            "relationships": [],
            "supplies": [
                {
                    "type": "all_herb",
                    "trigger": ["adequate", "full", "excess"],
                    "adjust": "reduce_half",
                }
            ],
            "exclude_involved": ["m_c", "r_c"],
            "m_c": {
                "age": ["any"],
                "status": ["any"],
                "relationship_status": [],
                "skill": [],
                "not_skill": [],
                "trait": [],
                "not_trait": [],
                "backstory": [],
                "dies": False,
                "gender": [],
            },
            "r_c": {},
            "sub_type": [],
            "new_cat_attributes": [],
            "new_accessory": [],
            "new_gender": [],
            "outsider": {},
            "other_clan": {},
            "future_event": {},
            "faith_effect": 0,
        },
        "text": "Embers from the wildfire reach dry bedding "
        "beside the herb stores. The flames are smothered "
        "before anyone there is hurt, but many herbs have "
        "burned.",
    },
}
HERB_TEXT = (
    "Embers from the wildfire reach dry bedding beside the herb stores. "
    "The flames are smothered before anyone there is hurt, but many herbs have burned."
)


def tick(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick


def _ledger(game):
    journal = getattr(game.clan, "_ww_journal", None)
    extra = getattr(journal, "extra", None)
    if not isinstance(extra, dict):
        return None
    value = extra.get(KEY, dict(schema=1, episodes=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("episodes"), list)
    ):
        return None
    seen = set()
    for row in value["episodes"]:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("world"), str)
            or not isinstance(row.get("group"), str)
            or type(row.get("tick")) is not int
            or row["tick"] < 0
            or row.get("model") not in ("legacy", "ongoing")
            or row.get("slot")
            not in (
                "disaster",
                "second_disaster",
                "primary_disaster",
                "secondary_disaster",
            )
            or type(row.get("collateral_done")) is not bool
            or not isinstance(row.get("exposed"), list)
            or not isinstance(row.get("sources"), list)
            or any(not isinstance(ID, str) for ID in row["exposed"])
            or len(row["exposed"]) != len(set(row["exposed"]))
            or any(not isinstance(ID, str) for ID in row["sources"])
        ):
            return None
        identity = (row["world"], row["group"], row["tick"])
        if identity in seen:
            return None
        seen.add(identity)
    return value


def _burning(territory, model, slot):
    if model == "legacy":
        counter = {
            "disaster": "disaster_moon",
            "second_disaster": "second_disaster_moon",
        }.get(slot)
        return (
            counter is not None
            and getattr(territory, slot, None) == "Wildfire"
            and type(getattr(territory, counter, None)) is int
            and getattr(territory, counter) == 1
        )
    event = getattr(territory, slot, None)
    return (
        slot in ("primary_disaster", "secondary_disaster")
        and getattr(event, "event", None) == "Wildfire"
        and type(getattr(event, "current_duration", None)) is int
        and event.current_duration == 0
    )


def announce(game, notice, *, group="1", model="legacy", slot="disaster"):

    territory = groups(game.clan).get(group)
    value = _ledger(game)
    if (
        territory is None
        or value is None
        or notice not in game.cur_events_list
        or not _burning(territory, model, slot)
    ):
        return False
    now = tick(game)
    if any(
        row["world"] == str(game.clan.name)
        and row["group"] == group
        and row["tick"] == now
        for row in value["episodes"]
    ):
        return False
    row = dict(
        world=str(game.clan.name),
        group=group,
        tick=now,
        model=model,
        slot=slot,
        collateral_done=False,
        exposed=[],
        sources=[],
    )
    value = deepcopy(value)
    value["episodes"].append(row)
    game.clan._ww_journal.extra[KEY] = value
    notice._ww_event_unknown_fields = {
        **getattr(notice, "_ww_event_unknown_fields", {}),
        "ww_wildfire_episode": deepcopy(row),
    }
    return True


def episode(game, group):
    value = _ledger(game)
    territory = groups(game.clan).get(group)
    if value is None or territory is None:
        return None
    return next(
        (
            row
            for row in value["episodes"]
            if row["world"] == str(game.clan.name)
            and row["group"] == group
            and row["tick"] == tick(game)
            and _burning(territory, row["model"], row["slot"])
        ),
        None,
    )


def just_started_secondary(game):
    row = episode(game, "1")
    return (
        row is not None
        and row["model"] == "legacy"
        and row["slot"] == "second_disaster"
    )


def evidence(subject, game):
    row = episode(game, current_group(subject, game.clan))
    if row is None or str(subject.ID) in row["exposed"]:
        return None
    return dict(requirement="wildfire", episode=deepcopy(row))


def _present(cat, owner, game, group):
    if (
        cat is None
        or owner.all_cats.get(str(cat.ID)) is not cat
        or not member(cat, group)
        or not cat.in_camp
        or cat.status.is_lost(group)
    ):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    return away is None or not away(cat)


def mark(cat, game, *, group=None):
    if cat is None:
        return

    value = _ledger(game)
    if value is None:
        return
    group = str(cat.status.group_ID) if group is None else group
    row = episode(game, group)
    if row is not None and str(cat.ID) not in row["exposed"]:
        row["exposed"].append(str(cat.ID))


def normalize(event):
    source = SOURCES.get(event.event_id)
    if source is None or not isinstance(event.text_template, str):
        return False
    original = sha256(event.text_template.encode()).hexdigest()
    if getattr(event, "_ww_outdoor_incident_review", None) == source["hash"]:
        setattr(event, MARKER, source["hash"])
        return True
    if original != source["hash"] or any(
        getattr(event, key, None) != value for key, value in source["contract"].items()
    ):
        return False
    if event.event_id == HERBS:
        event.text = event.text_template = HERB_TEXT
    setattr(event, MARKER, source["hash"])
    return True


def mass_pool(event, pool, owner, game, *, actor=None):
    if event.event_id != MASS:
        return pool
    group = current_group(event.main_cat if actor is None else actor, game.clan)
    row = episode(game, group)
    return (
        []
        if row is None
        else [
            cat
            for cat in pool
            if _present(cat, owner, game, group) and str(cat.ID) not in row["exposed"]
        ]
    )


def allowed(event, actor, owner, game):
    source = SOURCES.get(event.event_id)
    if source is None:
        return True
    if (
        getattr(event, MARKER, None) != source["hash"]
        or actor is None
        or event.text_template != source["text"]
        or not source.get("outdoor")
        and any(
            getattr(event, key, None) != value
            for key, value in source["contract"].items()
        )
    ):
        return False
    group = current_group(actor, game.clan)
    row = episode(game, group)
    if row is None or not _present(actor, owner, game, group):
        return False
    if event.event_id == HERBS:
        return HERBS not in row["sources"]
    if str(actor.ID) in row["exposed"]:
        return False
    if event.event_id == MASS:
        return (
            len(
                mass_pool(
                    event, list(owner.all_cats.values()), owner, game, actor=actor
                )
            )
            > 15
        )
    if event.event_id.startswith("gen_death_fire_"):
        if actor.moons < 12 or actor.not_working():
            return False
        return any(
            other is not actor
            and _present(other, owner, game, group)
            and str(other.ID) not in row["exposed"]
            for other in owner.all_cats.values()
        )
    return True


def partner_allowed(event, actor, other, owner, game):
    if event.event_id not in SOURCES or event.event_id == HERBS:
        return True
    if not allowed(event, actor, owner, game):
        return False
    if not event.r_c:
        return other is None
    group = current_group(actor, game.clan)
    row = episode(game, group)
    return (
        other is not actor
        and _present(other, owner, game, group)
        and str(other.ID) not in row["exposed"]
    )


def candidates(event, pool, actor, owner, game):
    return (
        [cat for cat in pool if partner_allowed(event, actor, cat, owner, game)]
        if event.event_id in SOURCES
        else pool
    )


def execute(event, owner, game, native, *args, **kwargs):
    if event.event_id not in SOURCES:
        return native(*args, **kwargs)
    if not allowed(event, event.main_cat, owner, game) or not partner_allowed(
        event, event.main_cat, event.random_cat, owner, game
    ):
        return None
    group = current_group(event.main_cat, game.clan)
    context = deepcopy(episode(game, group))
    before = len(game.cur_events_list)
    result = native(*args, **kwargs)
    if len(game.cur_events_list) > before:
        row = episode(game, group)
        if event.event_id == HERBS:
            if HERBS not in row["sources"]:
                row["sources"].append(HERBS)
        else:
            people = [
                event.main_cat,
                event.random_cat,
                *getattr(event, "dead_cat_objects", []),
            ]
            for cat in people:
                if cat is not None and str(cat.ID) not in row["exposed"]:
                    row["exposed"].append(str(cat.ID))
        notice = game.cur_events_list[-1]
        notice._ww_event_unknown_fields = {
            **getattr(notice, "_ww_event_unknown_fields", {}),
            "ww_fire_incident": dict(episode=context, source=event.event_id),
        }
    return result


def impacts_allowed(disaster, game):
    if disaster.get("event") != "Wildfire":
        return True
    row = episode(game, "1")
    return row is not None and not row["collateral_done"]


def run_impacts(disaster, owner, game, native):
    if disaster.get("event") != "Wildfire":
        return native(disaster)
    if not impacts_allowed(disaster, game):
        return None
    episode(game, "1")["collateral_done"] = True
    previous = getattr(game, "_ww_wildfire_processing", False)
    game._ww_wildfire_processing = True
    try:
        return native(disaster)
    except Exception:
        game._ww_weekly_turn_failed = True
        raise
    finally:
        game._ww_wildfire_processing = previous


def collateral_allowed(cat, owner, game):
    return (
        getattr(game, "_ww_wildfire_processing", False) is True
        and episode(game, "1") is not None
        and _present(cat, owner, game, "1")
        and str(cat.ID) not in episode(game, "1")["exposed"]
    )


def target_ids(disaster, owner, game):
    if disaster.get("event") != "Wildfire":
        return game.clan.clan_cats
    row = episode(game, "1")
    return (
        []
        if row is None
        else [
            ID
            for ID in game.clan.clan_cats
            if (cat := owner.all_cats.get(ID)) is not None
            and cat.moons >= 6
            and _present(cat, owner, game, "1")
            and str(cat.ID) not in row["exposed"]
        ]
    )

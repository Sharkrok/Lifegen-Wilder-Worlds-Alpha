from copy import deepcopy
from hashlib import sha256
from html import escape

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group
from .services import rank
from . import ground_conditions, outdoor_incidents, water_locations


EVENT = "dst_injury_newcatthirsty1"
MARKER = "_ww_water_sharing_review"
KEY = "ww_water_sharing"
SOURCE_HASH = "abc86f9fa636a02b60761ac4369e2360a82511e2c72b6d9c9cdee5e00283d050"
TEXT = (
    "At water_source, m_c offers n_c:0 a drink during the heatwave. "
    "m_c waits nearby while the panting traveler drinks and rests in the shade."
)
ATTRIBUTES = [["rogue", "meeting", "exists", "old_name", "age:young adult"]]
RELATIONSHIPS = [
    dict(
        cats_from=["n_c:0"],
        cats_to=["m_c"],
        values=["trust", "like"],
        amount=5,
        mutual=False,
        log={
            "cats_from": "cat_to shared a freshwater source with cat_from and waited while {PRONOUN/cat_from/subject} drank and rested."
        },
    )
]
SOURCE_ACTOR = dict(
    age=["senior", "adolescent", "young adult", "adult", "senior adult"],
    status=["warrior", "deputy", "leader"],
    relationship_status=[],
    skill=[],
    not_skill=[],
    trait=[],
    not_trait=[],
    backstory=[],
    dies=False,
    gender=[],
)
SOURCE_RELATIONSHIPS = [
    dict(
        cats_to=["m_c"],
        cats_from=["n_c:0"],
        mutual=False,
        values=["trust", "like"],
        amount=20,
        log={
            "cats_from": "cat_to offered cat_from a lifesaving water source while {PRONOUN/cat_from/subject} {VERB/cat_from/were/was} wandering the desert."
        },
    )
]

SOURCE_ROW = {
    "event_id": "dst_injury_newcatthirsty1",
    "location": ["desert"],
    "season": ["any"],
    "frequency": 4,
    "event_text": "m_c finds an outsider near the border, panting in the heat of the day. "
    "{PRONOUN/m_c/subject/CAP} {VERB/m_c/send/sends} the dehydrated n_c:0 onwards, but "
    "not before sharing one of c_n's water sources with {PRONOUN/n_c:0/object}.",
    "m_c": {
        "age": ["senior", "adolescent", "young adult", "adult", "senior adult"],
        "status": ["warrior", "deputy", "leader"],
    },
    "new_cat": [["rogue", "meeting", "exists"]],
    "relationships": [
        {
            "cats_to": ["m_c"],
            "cats_from": ["n_c:0"],
            "mutual": False,
            "values": ["trust", "like"],
            "amount": 20,
            "log": {
                "cats_from": "cat_to offered cat_from a lifesaving water source while "
                "{PRONOUN/cat_from/subject} {VERB/cat_from/were/was} "
                "wandering the desert."
            },
        }
    ],
    "injury": [{"cats": ["n_c:0"], "injuries": ["dehydrated"]}],
    "outsider": {"current_rep": ["any"], "changed": 3},
}


def catalogue(file_path, rows, native):

    if file_path not in ("injury/general.json", "injury/desert.json"):
        return rows
    if file_path == "injury/desert.json":
        return [row for row in rows if row != SOURCE_ROW]
    if any(row.get("event_id") == EVENT for row in rows):
        return rows
    original = native("injury/desert.json")
    if not any(row == SOURCE_ROW for row in original):
        return rows
    return [*rows, dict(deepcopy(SOURCE_ROW), location=["any"])]


def normalize(event):
    if (
        event.event_id != EVENT
        or not isinstance(event.text_template, str)
        or sha256(event.text_template.encode()).hexdigest() != SOURCE_HASH
        or event.m_c != SOURCE_ACTOR
        or event.r_c
        or event.new_cat_attributes != [["rogue", "meeting", "exists"]]
        or event.injury != [dict(cats=["n_c:0"], injuries=["dehydrated"])]
        or event.relationships != SOURCE_RELATIONSHIPS
        or event.outsider != dict(current_rep=["any"], changed=3)
        or event.season != ["any"]
        or getattr(event, "location", None) not in (["desert"], ["any"])
        or any(
            getattr(event, key, None)
            for key in (
                "history",
                "tags",
                "sub_type",
                "new_accessory",
                "new_gender",
                "other_clan",
                "supplies",
                "future_event",
                "exclude_involved",
                "faith_effect",
            )
        )
    ):
        return False
    event.text = event.text_template = TEXT
    event.location = ["any"]
    event.new_cat_attributes = deepcopy(ATTRIBUTES)
    event.injury = []
    event.relationships = deepcopy(RELATIONSHIPS)
    event.outsider = {}
    setattr(event, MARKER, SOURCE_HASH)
    return True


def _tick(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick


def _rows(actor, game):
    beginning = actor.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        return None
    value = (beginning or {}).get(KEY, dict(schema=1, events=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("events"), list)
    ):
        return None
    for row in value["events"]:
        if (
            not isinstance(row, dict)
            or row.get("source") != EVENT
            or row.get("actor") != str(actor.ID)
            or not isinstance(row.get("world"), str)
            or not isinstance(row.get("group"), str)
            or type(row.get("tick")) is not int
            or not 0 <= row["tick"] <= _tick(game)
            or not isinstance(row.get("partners"), list)
            or any(not isinstance(i, str) for i in row["partners"])
        ):
            return None
    return value


def allowed(event, actor, owner, game):
    if event.event_id != EVENT:
        return True
    if (
        getattr(event, MARKER, None) != SOURCE_HASH
        or event.text_template != TEXT
        or event.m_c != SOURCE_ACTOR
        or event.r_c
        or event.injury
        or event.outsider
        or event.new_cat_attributes != ATTRIBUTES
        or event.relationships != RELATIONSHIPS
        or event.season != ["any"]
        or event.location != ["any"]
        or any(
            getattr(event, key, None)
            for key in (
                "history",
                "tags",
                "sub_type",
                "new_accessory",
                "new_gender",
                "other_clan",
                "supplies",
                "future_event",
                "exclude_involved",
                "faith_effect",
            )
        )
        or actor is None
        or actor.moons < 12
        or rank(actor) not in ("warrior", "deputy", "leader")
        or not outdoor_incidents._present(actor, owner, game)
    ):
        return False
    source = water_locations.drinking_source(game, actor)
    rows = _rows(actor, game)
    group = current_group(actor, game.clan)
    return (
        source is not None
        and ground_conditions.heat_evidence(actor, game) is not None
        and rows is not None
        and not any(
            row["world"] == str(game.clan.name)
            and row["group"] == group
            and row["tick"] == _tick(game)
            for row in rows["events"]
        )
    )


def execute(event, owner, game, native, *args, **kwargs):
    if event.event_id != EVENT:
        return native(*args, **kwargs)
    if not allowed(event, event.main_cat, owner, game):
        return None
    actor = event.main_cat
    source = water_locations.drinking_source(game, actor)
    heat = ground_conditions.heat_evidence(actor, game)
    name = (
        source["name"]
        if source["name"].casefold().startswith("the ")
        else "the " + source["name"]
    )
    rendered = TEXT.replace("water_source", escape(name), 1)
    template = event.text_template
    event.text = event.text_template = rendered
    event.types[:] = [
        kind for kind in event.types if kind not in ("health", "birth_death")
    ]
    if "misc" not in event.types:
        event.types.append("misc")
    before = len(game.cur_events_list)
    try:
        result = native(*args, **kwargs)
    finally:
        event.text_template = template
    if len(game.cur_events_list) > before:
        partners = [str(cat.ID) for group in event.new_cats for cat in group]
        row = dict(
            source=EVENT,
            world=str(game.clan.name),
            group=current_group(actor, game.clan),
            tick=_tick(game),
            actor=str(actor.ID),
            partners=partners,
            water=deepcopy(source),
            heat=deepcopy(heat),
        )
        value = deepcopy(_rows(actor, game))
        value["events"].append(row)
        if actor.history.beginning is None:
            actor.history.beginning = {}
        actor.history.beginning[KEY] = value
        notice = game.cur_events_list[-1]
        notice._ww_event_unknown_fields = {
            **getattr(notice, "_ww_event_unknown_fields", {}),
            "ww_water_sharing": deepcopy(row),
        }
    return result

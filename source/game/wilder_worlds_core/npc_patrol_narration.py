from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
import re


POOLS = (
    "success_outcomes",
    "fail_outcomes",
    "antag_success_outcomes",
    "antag_fail_outcomes",
)


@dataclass(frozen=True)
class Scene:
    intro: str
    decline: str
    success: tuple
    failure: tuple
    action: str
    avoid: str
    description: str
    withdrawal: str
    approach: str = "talk"
    antag_success: tuple = ()
    antag_failure: tuple = ()
    alternate: str = ""
    alternate_description: str = ""
    requires_df: bool = False
    romantic_meeting: bool = False


def fingerprint(row):

    fields = (
        "patrol_id",
        "intro_text",
        "decline_text",
        *POOLS,
        "random_cats",
        "relationship_constraint",
        "min_cats",
        "max_cats",
        "min_max_status",
        "tags",
        "types",
    )
    return sha256(
        json.dumps(
            {key: row.get(key, [] if key in POOLS else "") for key in fields},
            sort_keys=True,
            ensure_ascii=True,
        ).encode()
    ).hexdigest()


def date_scene(row):
    from .npc_date_narration import SCENES, DIGESTS

    name = row["patrol_id"]
    if name.startswith("ww_date_"):
        from .territory_dates import DATES, rows

        authored = next((item for item in rows() if item["patrol_id"] == name), None)
        if authored is not None and fingerprint(row) == fingerprint(authored):
            return DATES[name.removeprefix("ww_date_")]
    if name not in SCENES or fingerprint(row) != DIGESTS.get(name):
        raise ValueError("This NPC date needs a narration review: " + name)
    return SCENES[name]


def df_scene(row):
    from .npc_df_narration import SCENES, DIGESTS

    name = row["patrol_id"]
    if name not in SCENES or fingerprint(row) != DIGESTS.get(name):
        raise ValueError(
            "This NPC Dark Forest patrol needs a narration review: " + name
        )
    return SCENES[name]


def adapt(row, scene):
    result = deepcopy(row)
    result["intro_text"], result["decline_text"] = scene.intro, scene.decline
    for pool, texts in zip(
        POOLS, (scene.success, scene.failure, scene.antag_success, scene.antag_failure)
    ):
        outcomes = result.get(pool, ())
        if len(outcomes) != len(texts) or any(not text.strip() for text in texts):
            raise ValueError(
                "The NPC patrol outcome wording needs review: " + row["patrol_id"]
            )
        for outcome, text in zip(outcomes, texts):
            outcome["text"] = text
            for key in ("history_text", "history_death", "history_scar"):
                history = outcome.get(key)
                if isinstance(history, str):
                    outcome[key] = history.replace("y_c", "p_l")
                elif isinstance(history, dict):
                    outcome[key] = {
                        key: value.replace("y_c", "p_l")
                        if isinstance(value, str)
                        else value
                        for key, value in history.items()
                    }
    return result


def clan_label(binding):
    import i18n
    from .clan_relations import groups

    origin = groups(binding.world)[binding.group]
    name = getattr(origin, "displayname", None) or origin.name
    return i18n.t("general.clan", name=str(name).removesuffix("Clan"))


def name_clan(row, label):

    def replace(value):
        if isinstance(value, str):
            return re.sub(r"\bc_n\b", lambda match: label, value)
        if isinstance(value, dict):
            return {key: replace(text) for key, text in value.items()}
        return value

    for key in ("intro_text", "decline_text"):
        row[key] = replace(row[key])
    for pool in POOLS:
        for outcome in row.get(pool, ()):
            for key in ("text", "history_text", "history_death", "history_scar"):
                if key in outcome:
                    outcome[key] = replace(outcome[key])
    return row


def generate(patrol, game, native, rows):
    from .patrol_dispatch import checked

    binding = checked(patrol, game)
    if binding is None or binding.category not in ("date", "df"):
        from . import date_background

        if not any(date_background.matches_date(row) or row["patrol_id"].startswith("ww_date_") for row in rows):
            return native(rows)
        return date_background.player_events(native, rows, party=patrol.patrol_cats)
    from integration.core_features.patrol_choices import contract

    events = []
    for row in rows:
        if row["min_cats"] > 2:
            continue
        if row["patrol_id"].startswith("ww_date_"):
            from .clan_stories import willing_pair
            if len(binding.cats) != 2 or not willing_pair(*binding.cats):
                continue
        scene = date_scene(row) if binding.category == "date" else df_scene(row)
        if scene.requires_df:
            if (
                not all(cat.joined_df for cat in binding.cats)
                or any(
                    (
                        getattr(getattr(cat, "history", None), "beginning", None) or {}
                    ).get("brook_soul_lost")
                    for cat in binding.cats
                )
                or getattr(patrol, "_ww_territory_route", None) is not None
            ):
                continue
        if scene.romantic_meeting and (
            binding.cats[0].moons < 14 or binding.cats[0].no_mates
        ):
            continue
        from . import date_background

        adapted = date_background.revise(
            name_clan(adapt(row, scene), clan_label(binding)), npc=True
        )
        for event in native([adapted]):
            date_background.mark(event)
            event._ww_npc_patrol_scene = scene
            event._ww_npc_patrol_contract = contract(event)
            events.append(event)
    return events


def source_rows(patrol, game, location, native):

    from .patrol_dispatch import checked

    binding = checked(patrol, game)
    if binding is None or location != "lifegen/" + binding.category + ".json":
        rows = native()
        if location != "lifegen/date.json":
            return rows

        from pathlib import Path
        from integration.core_features.patrol_resource_corrections import (
            apply_corrections,
            CHANGES_BY_FILE,
        )
        from .dream_dates import EVENTS
        from .date_background import EVENTS as BACKGROUND

        canonical = json.loads(
            (Path("resources/lang/en/patrols") / location).read_text(encoding="utf-8")
        )
        canonical = apply_corrections(canonical, CHANGES_BY_FILE.get(location, ()))
        by_id = {
            row["patrol_id"]: row
            for row in canonical
            if row["patrol_id"] in EVENTS | BACKGROUND
        }
        return [by_id.get(row["patrol_id"], row) for row in rows]
    from pathlib import Path
    from integration.core_features.patrol_resource_corrections import (
        apply_corrections,
        CHANGES_BY_FILE,
    )

    rows = json.loads(
        (Path("resources/lang/en/patrols") / location).read_text(encoding="utf-8")
    )
    return apply_corrections(rows, CHANGES_BY_FILE.get(location, ()))


def meeting_message(patrol, game, cat, spoken=False):
    from .patrol_dispatch import checked

    binding = checked(patrol, game)
    subject = str(binding.cats[0].name) if binding is not None else "You"
    verb = "has" if binding is not None else "have"
    return f"{subject} {verb} {'spoken with' if spoken else 'met'} {cat.name}."


def encounter_summary(patrol, game, kind, names, count, native):
    from .patrol_dispatch import checked

    binding = checked(patrol, game)
    if binding is not None and kind in (
        "screens.patrol.met_first_encountered",
        "screens.patrol.met_encountered",
    ):
        return f"{binding.cats[0].name} met {names} in the dream."
    if (
        binding is not None
        and binding.category == "df"
        and kind == "screens.patrol.dead_outsider"
    ):
        return f"{binding.cats[0].name} met {names} in the Dark Forest."
    return native(kind, cats=names, count=count)


def creation_group(patrol, game, native_group):
    from .patrol_dispatch import checked

    binding = checked(patrol, game)
    return binding.group if binding is not None else native_group


def local_member(patrol, game, cat, native):
    from .patrol_dispatch import checked
    from .hearing_jurisdiction import member

    binding = checked(patrol, game)
    residence = getattr(patrol, "_ww_resident_cast", None)
    if residence is not None:
        return member(cat, residence.group)
    return member(cat, binding.group) if binding is not None else native(patrol, cat)


def create_encounter(
    native, game, owner, relationship, patrol, cast, index, attributes, **kwargs
):

    from .patrol_dispatch import checked

    binding = checked(patrol, game)
    residence = getattr(patrol, "_ww_resident_cast", None)
    if residence is not None:
        kwargs["encounter_group"] = residence.group
    spirit = binding is not None and "residence:df" in attributes
    if spirit:
        if "exists" in attributes:
            raise ValueError("An existing spirit needs an explicit encounter cast.")
        attributes = [*attributes, *([] if "dead" in attributes else ["dead"])]
    cats = native(owner, relationship, patrol, cast, index, attributes, **kwargs)
    if spirit:
        from scripts.cat.enums import CatGroup

        for cat in cats:
            cat.status.send_to_afterlife(target_ID=CatGroup.DARK_FOREST_ID)
    return cats


def definition_for(event, contract, identifier):
    date = getattr(event, "_ww_date_choices", None)
    if date and date["contract"] == contract(event):
        return date

    scene = getattr(event, "_ww_npc_patrol_scene", None)
    if scene is None or getattr(event, "_ww_npc_patrol_contract", None) != contract(
        event
    ):
        return None
    choices = [
        dict(
            key="npc_main",
            approach=scene.approach,
            label=scene.action,
            description=scene.description,
            route="proceed",
            risk_label="Main action",
            reviewed=True,
        ),
        dict(
            key="npc_decline",
            approach="avoid",
            label=scene.avoid,
            description=scene.withdrawal,
            route="not_proceed",
            risk_label="Leave it",
            reviewed=True,
        ),
    ]
    if scene.alternate:
        choices.append(
            dict(
                key="npc_alternate",
                approach="confront",
                label=scene.alternate,
                description=scene.alternate_description,
                route="antagonize",
                risk_label="Confront",
                reviewed=True,
            )
        )
    return dict(contract=contract(event), choices=choices)

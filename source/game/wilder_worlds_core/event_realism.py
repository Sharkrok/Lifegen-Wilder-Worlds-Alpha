from hashlib import sha256
from typing import NamedTuple

from .hearing_jurisdiction import current_group
from .services import optional_callback, rank


class Scene(NamedTuple):
    source_hash: str
    text: str
    species: str
    injury: str | None


SCENES = {
    "gen_death_fox_any2": Scene(
        "adeb63a93ff5c9bc07941864c9d7801d0ec2fab028dd0bb370199677400022ff",
        "Catching the scent of a fox nearby, m_c gives it a wide berth and heads back "
        "toward camp. There is no sense in facing a larger predator alone.",
        "fox",
        None,
    ),
    "gen_death_badger_any1": Scene(
        "c8b9073c53649a5eb8724f176848335bd3301ef9f5e9dd021f8587c271cc131e",
        "m_c startles a badger at close range. When it lashes out, m_c springs back "
        "and retreats with a few shallow scratches.",
        "badger",
        "scrapes",
    ),
    "gen_death_dog_any1": Scene(
        "34f7d956010222214618ebd82646aeef28bbbbb8dbcb4183e854f94f98a56b8c",
        "A dog rushes at m_c outside camp. m_c dodges its snapping jaws and flees; "
        "a tumble during the escape leaves {PRONOUN/m_c/object} with a few scrapes.",
        "dog",
        "scrapes",
    ),
}
MARKER = "_ww_routine_predator_review"
MASS_SNOW = "multi_death_massdeath_snow1"
SNOW_MARKER = "_ww_mass_snow_review"
SNOW_TEXT = "multi_cat succumb to the cold as the blizzard continues."
SNOW_HASH = sha256("multi_cat freeze during a snowstorm.".encode()).hexdigest()
SNOW_ACTOR = dict(
    age=["any"],
    status=["any"],
    relationship_status=[],
    skill=[],
    not_skill=[],
    trait=[],
    not_trait=[],
    backstory=[],
    dies=False,
    gender=[],
)


def _snow_contract(event, *, original=False):
    return (
        event.m_c == SNOW_ACTOR
        and not event.r_c
        and event.season == (["leaf-bare"] if original else ["any"])
        and event.sub_type == ["mass_death"]
        and event.tags == []
        and event.history
        == [dict(cats=["multi_cat"], death="m_c died in a snowstorm.")]
        and not any(
            getattr(event, key, None)
            for key in (
                "injury",
                "relationships",
                "new_cat_attributes",
                "new_accessory",
                "new_gender",
                "outsider",
                "other_clan",
                "supplies",
                "future_event",
                "exclude_involved",
                "faith_effect",
            )
        )
    )


def _snow_context(event, actor, owner, game):
    if (
        getattr(event, SNOW_MARKER, None) != SNOW_HASH
        or event.text_template != SNOW_TEXT
        or not _snow_contract(event)
        or actor is None
        or owner.all_cats.get(str(actor.ID)) is not actor
    ):
        return None
    from .ground_conditions import evidence

    value = evidence("snow", actor, game)
    if value is None or not any(
        row["name"] == "Great Blizzard" and row["phase"] >= 2
        for row in value["conditions"]["sources"]
    ):
        return None
    callbacks = getattr(game, "_ww_optional_callbacks", {})
    checks = [
        check
        for name, check in callbacks.items()
        if name != "native.camp.absence.weekly_activities"
        and (
            name == "native.camp.away_on_journey"
            or name.startswith("native.camp.absence.")
        )
    ]
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "the-warriors-path.active-outside"
    outside = (
        runtime.get(capability)(game)
        if capability in getattr(runtime, "capabilities", ())
        else ()
    )
    return current_group(actor, game.clan), checks, outside


def _snow_present(cat, owner, game, context):
    group, checks, outside = context
    return (
        owner.all_cats.get(str(cat.ID)) is cat
        and not cat.dead
        and not getattr(cat, "faded", False)
        and cat.in_camp
        and current_group(cat, game.clan) == group
        and not cat.status.is_lost(group)
        and str(cat.ID) not in outside
        and not any(check(cat) for check in checks)
    )


def mass_pool(event, pool, owner, game):

    if event.event_id != MASS_SNOW:
        return pool
    context = _snow_context(event, event.main_cat, owner, game)
    return (
        []
        if context is None
        else [cat for cat in pool if _snow_present(cat, owner, game, context)]
    )


WITHHELD = frozenset(
    (
        "gen_death_curious_any1",
        "gen_death_curious_anylead1",
        "gen_death_sneak_any1",
        "gen_death_warned_anylead1",
        "gen_death_train_any1",
        "gen_death_mistery",
        "multi_death_massdeath_mistery1",
        "gen_death_worms1",
        "gen_death_worms2",
        "gen_death_medmessup1",
        "gen_injury_medmessup1",
        "dst_injury_duststorm_anymultiagestatustrait1",
        "dst_injury_cold_anykit1",
        "dst_injury_leafbarefalling1",
        "gen_injury_clawwoundcatbite_anymultiagenotfighterothercatmultitrait3",
        "gen_injury_catbite_anyapprenticemultitraitappmentor1",
        "gen_injury_clawwound_appmentorharshtraining",
        "gen_injury_mangledleg_anyapprenticeappmentorothercat1",
    )
)


def normalize(event):

    if event.event_id == MASS_SNOW:
        if (
            not isinstance(event.text_template, str)
            or sha256(event.text_template.encode()).hexdigest() != SNOW_HASH
            or not _snow_contract(event, original=True)
        ):
            return False
        event.text = event.text_template = SNOW_TEXT
        event.season = ["any"]
        setattr(event, SNOW_MARKER, SNOW_HASH)
        return True
    scene = SCENES.get(event.event_id)
    if (
        scene is None
        or not isinstance(event.text_template, str)
        or sha256(event.text_template.encode()).hexdigest() != scene.source_hash
        or event.m_c.get("dies") is not True
        or event.history
        != [dict(cats=["m_c"], death=f"m_c was killed by a {scene.species}.")]
        or any(
            getattr(event, key, None)
            for key in (
                "r_c",
                "tags",
                "sub_type",
                "injury",
                "relationships",
                "new_cat_attributes",
                "new_accessory",
                "new_gender",
                "outsider",
                "other_clan",
                "supplies",
                "future_event",
                "exclude_involved",
            )
        )
    ):
        return False
    event.text = event.text_template = scene.text
    event.m_c = dict(event.m_c, dies=False)
    event.injury = [dict(cats=["m_c"], injuries=[scene.injury])] if scene.injury else []
    event.history = (
        [
            dict(
                cats=["m_c"],
                scar=f"m_c was scraped while escaping from a {scene.species}.",
                death="",
            )
        ]
        if scene.injury
        else []
    )
    setattr(event, MARKER, scene.source_hash)
    return True


def allowed(event, cat, owner, game):
    from . import origin_search

    if event.event_id in origin_search.EVENTS:
        return origin_search.allowed(event, cat, owner, game)
    from .wildlife_sightings import short_allowed

    if not short_allowed(event, cat, owner, game):
        return False
    if event.event_id == MASS_SNOW:
        context = _snow_context(event, cat, owner, game)
        return context is not None and _snow_present(cat, owner, game, context)
    if event.event_id in WITHHELD:
        return False
    scene = SCENES.get(event.event_id)
    if scene is None:
        return True
    if (
        getattr(event, MARKER, None) != scene.source_hash
        or event.text_template != scene.text
        or event.m_c.get("dies") is not False
        or cat is None
        or owner.all_cats.get(str(cat.ID)) is not cat
        or cat.dead
        or getattr(cat, "faded", False)
        or cat.moons < 6
        or cat.not_working()
    ):
        return False
    group = current_group(cat, game.clan)
    role = rank(cat)
    if (
        group is None
        or cat.status.is_lost(group)
        or role in ("newborn", "kitten")
        or "apprentice" in role
    ):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    return away is None or not away(cat)


def _execute(event, owner, game, native, *args, **kwargs):
    from . import origin_search

    if event.event_id in origin_search.EVENTS:
        return (
            native(*args, **kwargs)
            if origin_search.allowed(event, event.main_cat, owner, game)
            else None
        )
    if event.event_id == MASS_SNOW:
        return (
            native(*args, **kwargs)
            if allowed(event, event.main_cat, owner, game)
            else None
        )
    if event.event_id in WITHHELD:
        return None
    if event.event_id not in SCENES:
        return native(*args, **kwargs)
    if not allowed(event, event.main_cat, owner, game):
        return None

    event.types[:] = [kind for kind in event.types if kind != "birth_death"]
    category = "health" if SCENES[event.event_id].injury else "misc"
    if category not in event.types:
        event.types.append(category)
    return native(*args, **kwargs)


def execute(event, owner, game, native, *args, **kwargs):
    from . import wildlife_sightings as wildlife
    from .twoleg_food import tick
    from html import escape

    actor = event.main_cat
    if not wildlife.short_allowed(event, actor, owner, game):
        return None
    found = wildlife.encounter(
        getattr(event, "text_template", ""),
        harmful=bool(
            getattr(event, "injury", ()) or getattr(event, "m_c", {}).get("dies")
        ),
    )
    unreported = (
        bool(found)
        and event.event_id == wildlife.SURPRISE
        and not wildlife.warning("fox", actor, owner, game)
    )
    prior = getattr(event, "text", None), getattr(event, "text_template", None)
    origin = current_group(actor, game.clan) if found else None
    harmful = bool(
        getattr(event, "injury", ())
        or any(getattr(event, key, {}).get("dies") for key in ("m_c", "r_c"))
    )
    before = {id(row) for row in game.cur_events_list} if found else set()
    try:
        if unreported:
            event.text = event.text_template = wildlife.SURPRISE_TEXT
        result = _execute(event, owner, game, native, *args, **kwargs)
        produced = (
            [row for row in game.cur_events_list if id(row) not in before]
            if found
            else []
        )
        if produced:
            from .services import history_beginning

            history_beginning(actor).setdefault(wildlife.INCIDENTS, []).append(
                dict(
                    group=origin,
                    tick=tick(game),
                    source="short_event",
                    event=event.event_id,
                    actor=str(actor.ID),
                    harmful=harmful,
                    animals=list(found),
                )
            )
            for animal in found:
                recipient = wildlife.report(
                    actor,
                    animal,
                    owner,
                    game,
                    source="short_event",
                    source_id=f"{tick(game)}|{event.event_id}|{actor.ID}",
                    harmful=harmful,
                )
                if recipient is not None:
                    text = (
                        f"{actor.name} warns the Clan about the {animal} encounter."
                        if recipient is actor
                        else f"{actor.name} reports the {animal} encounter to {recipient.name}."
                    )
                    produced[0].text += "\n\n" + escape(text)
            if unreported:
                history_beginning(actor).setdefault(wildlife.AMBUSHES, []).append(
                    str(tick(game)) + "|" + str(origin)
                )
        return result
    finally:
        if unreported:
            event.text, event.text_template = prior

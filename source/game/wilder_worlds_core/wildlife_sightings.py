from copy import deepcopy
import random
import re
from hashlib import sha256
from functools import lru_cache

from integration.quarter_moon.clock import Calendar
from .clan_relations import groups
from .hearing_jurisdiction import current_group, member, official
from .services import history_beginning, optional_callback
from .wildlife_habitats import profile

KEY = "ww_wildlife_checked_moons"
WARNINGS = "ww_predator_warnings"
AMBUSHES = "ww_unreported_predator_ambushes"
INCIDENTS = "ww_predator_incidents"
RECENT_WEEKS = 4
SURPRISE = "gen_injury_mangledtail_anynotskillfighter1"
SURPRISE_SOURCE = "m_c's tail was badly injured by a fox."
SURPRISE_TEXT = (
    "Without warning, a fox lunges from cover at m_c. Its jaws catch "
    "{PRONOUN/m_c/poss} tail before {PRONOUN/m_c/subject} can pull free and escape."
)
ANIMALS = {
    # "Fox-dung!" is a complaint. "Fox dung" can still be a real sign.
    "fox": r"fox(?:es)?(?!(?:[- ]lengths?|-(?:dung|heart(?:ed)?))\b)|vixens?",
    "badger": r"badgers?",
    "dog": r"(?<!prairie )(?<!prairie-)dogs?",
    "wolf": r"(?<!maned )(?:wolves|wolf)",
    "maned wolf": r"maned (?:wolves|wolf)",
    "coyote": r"coyotes?",
    "bear": r"bears?",
    "eagle": r"eagles?",
    "hawk": r"hawks?|goshawks?",
    "owl": r"owls?",
    "falcon": r"falcons?",
    "gull": r"gulls?",
    "vulture": r"vultures?",
    "buzzard": r"buzzards?",
    "snake": r"snakes?|adders?|rattlesnakes?",
    "raccoon": r"raccoons?",
    "rat": r"(?:large )?rats?(?! king\b)",
    "rat king": r"rat king",
    "weasel": r"weasels?",
    "stoat": r"stoats?",
    "heron": r"herons?",
    "otter": r"otters?",
    "seal": r"seals?",
    "crab": r"(?:large )?crabs?",
    "scorpion": r"scorpions?",
    "wildcat": r"lynx|bobcats?|cougars?|mountain lions?|snow leopards?",
    "boar": r"boars?",
    "wolverine": r"wolverines?",
    "hyena": r"hyenas?",
    "alligator": r"alligators?",
    "harrier": r"(?:marsh )?harriers?",
    "snapping turtle": r"snapping turtles?",
    "predator": r"predators?|large creature",
}

_BASE_PATTERNS = tuple(ANIMALS.items())
_ANIMAL_MENTION = re.compile(r"\b(?:" + "|".join(ANIMALS.values()) + r")\b", re.I)


def animals(text):
    return _animals(str(text), tuple(ANIMALS.items()))


@lru_cache(maxsize=8192)
def _animals(text, patterns):
    if patterns == _BASE_PATTERNS and not _ANIMAL_MENTION.search(text):
        return ()
    found = tuple(
        key
        for key, pattern in patterns
        if re.search(r"\b(?:" + pattern + r")\b", text, re.I)
    )
    return tuple(key for key in found if key != "predator") if len(found) > 1 else found


def encounter(text, *, harmful=False):
    return _encounter(str(text), bool(harmful), tuple(ANIMALS.items()))


@lru_cache(maxsize=8192)
def _encounter(text, harmful, patterns):
    # Most patrol lines mention no animal. Only check for dreams, jokes and
    # signs of danger once there's a possible sighting to explain.
    if patterns == _BASE_PATTERNS and not _ANIMAL_MENTION.search(text):
        return ()
    text = " ".join(
        part
        for part in re.split(r"(?<=[.!?])\s+", text)
        if not re.search(
            r"\b(?:pretend\w*|imagines?|dream\w*|wishes?|stories|story|jok\w*)\b",
            part,
            re.I,
        )
    )
    return (
        _animals(text, patterns)
        if harmful
        or re.search(
            r"\b(?:attack\w*|ambush\w*|chas\w*|bit(?:e|es|ten)|lung\w*|snapp\w*|"
            r"predators?|corner\w*|encounter\w*|spots?|spotted|scents?|tracks?|setts?|"
            r"warn\w*|diggings|prowling|fight\w*|escap\w*|flee\w*)\b",
            text,
            re.I,
        )
        else ()
    )


def territory(game, group):
    clan = groups(game.clan).get(group)
    return (
        str(
            getattr(clan, "override_biome", None) or getattr(clan, "biome", "")
        ).casefold(),
        str(getattr(clan, "camp_bg", "")).casefold(),
    )


def warning(animal, actor, owner, game, *, border=None):

    from .twoleg_food import tick

    group = current_group(actor, game.clan)
    now = tick(game)
    for cat in owner.all_cats.values():
        rows = (getattr(getattr(cat, "history", None), "beginning", None) or {}).get(
            WARNINGS, ()
        )
        for row in rows:
            if (
                isinstance(row, dict)
                and row.get("schema") == 1
                and row.get("animal") == animal
                and row.get("group") == group
                and row.get("resolved") is False
                and not row.get("closed_by")
                and type(row.get("tick")) is int
                and 0 <= now - row["tick"] <= RECENT_WEEKS
                and tuple(row.get("territory", ())) == territory(game, group)
                and row.get("recipient") == str(cat.ID)
                and row.get("reporter") in owner.all_cats
            ):
                return row

    value = getattr(game.clan, "ww_clan_expeditions", None)
    if not isinstance(value, dict) or value.get("timing") != {
        "schema": 1,
        "unit": "weeks",
        "conversion": "legacy-moons-v1",
    }:
        return None
    store = value.get("store", {})
    for report in reversed(store.get("reports", ())):
        if (
            report.get("clock_unit") != "weeks"
            or type(report.get("tick")) is not int
            or not 0 <= now - report["tick"] <= RECENT_WEEKS
        ):
            continue
        for source in report.get("actionable_reports", ()):
            issue = store.get("native_incidents", {}).get(source.get("issue"), {})
            if (
                source.get("public") is True
                and issue.get("resolved") is False
                and not issue.get("world_resolution")
                and issue.get("kind") == animal
                and source.get("clan") == issue.get("reporter")
                and (
                    issue.get("reporter") == group
                    or group == "1"
                    and border == issue.get("reporter")
                    and issue.get("location") == "border:" + border
                )
            ):
                return dict(
                    source="gathering",
                    id=source["id"],
                    tick=report["tick"],
                    animal=animal,
                )
    return None


def report(
    actor, animal, owner, game, *, source, source_id, resolved=False, harmful=False
):

    from .sneaking import present
    from .twoleg_food import tick

    group = current_group(actor, game.clan)
    if animal not in ANIMALS or not present(actor, owner, game):
        return None
    recipient = next(
        (
            cat
            for role in ("deputy", "leader")
            if (cat := official(owner, game.clan, group, role)) is not None
            and present(cat, owner, game)
        ),
        None,
    )
    if recipient is None:
        return None
    beginning = history_beginning(recipient)
    rows = beginning.setdefault(WARNINGS, [])
    key = source + "|" + str(source_id) + "|" + group + "|" + animal
    existing = next((row for row in rows if row.get("id") == key), None)
    if existing is not None:
        return None
    if resolved:
        for cat in owner.all_cats.values():
            for old in (
                getattr(getattr(cat, "history", None), "beginning", None) or {}
            ).get(WARNINGS, ()):
                if old.get("animal") == animal and old.get("group") == group:
                    old.update(closed_by=key, closed_at=tick(game))
    rows.append(
        dict(
            schema=1,
            id=key,
            source=source,
            source_id=str(source_id),
            tick=tick(game),
            group=group,
            animal=animal,
            territory=list(territory(game, group)),
            reporter=str(actor.ID),
            recipient=str(recipient.ID),
            resolved=bool(resolved),
            harmful=bool(harmful),
        )
    )
    return recipient


def outdoor_actor(actor, owner, game):
    from .services import rank
    from .sneaking import present

    if not present(actor, owner, game) or actor.moons < 6 or actor.not_working():
        return None
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if "the-warriors-path.weekly-activities" in getattr(runtime, "capabilities", ()):
        capability = "the-warriors-path.outdoor-context"
        if capability not in runtime.capabilities:
            return None
        mentor = owner.all_cats.get(str(getattr(actor, "mentor", None)), actor)
        return runtime.get(capability)(
            actor, mentor, game, kinds=["hunting", "border", "med"], allow_joined=True
        )
    return None if "apprentice" in rank(actor) else {}


def surprise(actor, owner, game):

    from .twoleg_food import tick

    group = current_group(actor, game.clan)
    now = tick(game)
    key = str(now) + "|" + str(group)
    for cat in owner.all_cats.values():
        if key in (getattr(getattr(cat, "history", None), "beginning", None) or {}).get(
            AMBUSHES, ()
        ):
            return False

    salt = str(game.clan.name) + "|" + str(getattr(game.clan, "starting_season", ""))
    return (
        int(
            sha256((salt + "|" + key + "|predator-ambush").encode()).hexdigest()[:16],
            16,
        )
        % 512
        == 0
    )


def short_allowed(event, actor, owner, game):
    text = getattr(event, "text_template", "")
    found = encounter(
        text,
        harmful=bool(
            getattr(event, "injury", ()) or getattr(event, "m_c", {}).get("dies")
        ),
    )
    if not found:
        return True
    if actor is None:
        return False

    if not getattr(event, "injury", ()) and not any(
        getattr(event, key, {}).get("dies") for key in ("m_c", "r_c")
    ):
        if re.search(r"\b(?:warn\w*|reports?|tracks?|diggings|scent\w*)\b", text, re.I):
            return True
    from .twoleg_food import tick

    group = current_group(actor, game.clan)
    for cat in owner.all_cats.values():
        saved = getattr(getattr(cat, "history", None), "beginning", None) or {}
        for row in [*saved.get(INCIDENTS, ()), *saved.get(WARNINGS, ())]:
            if (
                row.get("group") == group
                and row.get("tick") == tick(game)
                and row.get("source") == "short_event"
                and row.get("harmful") is True
            ):
                return False
    camp = bool(
        re.search(r"\b(?:in|into|inside) (?:the )?(?:camp|den|nursery)\b", text, re.I)
    )
    if camp:
        from .sneaking import present

        outing = {} if present(actor, owner, game) else None
    else:
        outing = outdoor_actor(actor, owner, game)
    if outing is None:
        return False
    border = outing.get("border_target")
    if all(warning(animal, actor, owner, game, border=border) for animal in found):
        return True
    return (
        event.event_id == SURPRISE
        and text in (SURPRISE_SOURCE, SURPRISE_TEXT)
        and event.injury
        == [
            dict(
                cats=["m_c"],
                injuries=["mangled tail"],
                scars=["HALFTAIL", "MANTAIL", "NOTAIL", "TAILSCAR"],
            )
        ]
        and not event.m_c.get("dies")
        and not event.r_c
        and not any(
            getattr(event, key, None)
            for key in (
                "new_cat_attributes",
                "new_accessory",
                "other_clan",
                "relationships",
                "supplies",
                "future_event",
                "tags",
            )
        )
        and surprise(actor, owner, game)
    )


def habitat(actor, game):
    group = current_group(actor, game.clan)
    territory = groups(game.clan).get(group)
    if territory is None:
        return None
    biome = getattr(territory, "override_biome", None) or getattr(
        territory, "biome", ""
    )
    camp = getattr(territory, "camp_bg", "")
    if group != "1" and not biome:
        runtime = game._wilder_worlds_runtime
        capability = "beyond-the-borders.residence-map-read"
        if capability in runtime.capabilities:
            try:
                state = runtime.get(capability)(actor)
            except ValueError:
                return None
            scope = state.get("residence_scope") or {}
            if scope.get("kind") == "foreign" and scope.get("group") == group:
                biome = state.get("ecology", {}).get("biome", "")
    if str(biome).casefold() != str(getattr(territory, "biome", "")).casefold():
        camp = ""
    return profile(biome, camp)


def local_sighting(game, player, actor, view, rng):
    """Prefer known, open trails. Never reveal an undiscovered site in the feed."""
    from . import field_conditions as conditions

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "beyond-the-borders.residence-map-read"
    sites = []
    if key in getattr(runtime, "capabilities", ()):
        state = runtime.get(key)(player)
        sites = [site for site in state["sites"].values()
                 if site.get("discovered") and site.get("available")
                 and site.get("category") in ("water", "scenic", "cave", "landmark", "refuge", "border")]
    site = rng.choice(sites) if sites else {}
    if site.get("category") == "border":
        where = "near the " + site["name"].split(" - ")[0].lower()
    elif site:
        name = site["name"]
        where = "near " + (name if name == "Fourtrees" else "the " + name[0].lower() + name[1:])
    else:
        where = "in the Clan’s territory"
    season = getattr(game.clan, "current_season", "newleaf")
    field = conditions.wildlife(site, view, season)
    prey = field["land"] + list(field["fish"])
    if not prey and not field["predators"]:
        return None
    threat = bool(field["predators"]) and (not prey or rng.random() < (0.05 + 0.1 * field["risk"]))
    if threat:
        animal = rng.choice(field["predators"])
        build, movement, _ = conditions.predator_traits(field, animal)
        words = f"{actor.name} spots a {build} {animal} {movement} {where}."
    else:
        animal = rng.choice(prey)
        behaviour = ("keeping to the shallows" if animal in field["fish"] else
                     "darting between the stones" if field["cover"] == "rock" else
                     "making for cover" if field["cover"] == "open" else
                     "moving along a narrow trail")
        prey_name = conditions.describe_prey(animal, field)
        article = "an" if prey_name[0] in "aeiou" else "a"
        words = f"{actor.name} spots {article} {prey_name} {behaviour} {where}."
    return animal, threat, words


def advance(owner, game, rng=random):
    from scripts.event_class import Single_Event
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from .life_events import brook_record_life

    world = game.clan
    player = world.your_cat
    group = current_group(player, world)
    view = habitat(player, game)
    if group is None or view is None:
        return False
    anchor = official(owner, world, group, "leader") or player
    ledger = (anchor.history.beginning or {}).get(KEY, {})
    if not isinstance(ledger, dict) or any(
        not isinstance(key, str)
        or type(value) is not int
        or not 0 <= value <= world.age
        for key, value in ledger.items()
    ):
        raise ValueError("The saved wildlife reporting dates need review")
    if ledger.get(group) == world.age:
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    eligible = [
        cat
        for cat in owner.all_cats_list
        if member(cat, group)
        and not cat.faded
        and cat.moons >= 6
        and not cat.not_working()
        and not (away and away(cat))
    ]
    officials = [
        cat
        for role in ("leader", "deputy")
        if (cat := official(owner, world, group, role)) is not None
    ]
    histories = [
        (cat, cat.history.beginning, deepcopy(cat.history.beginning))
        for cat in {cat.ID: cat for cat in [anchor, *eligible, *officials]}.values()
    ]
    events, before = game.cur_events_list, list(game.cur_events_list)
    stream, flag = rng.getstate(), switch_get_value(Switch.saved_clan)
    try:
        history_beginning(anchor).setdefault(KEY, {})[group] = world.age
        if rng.random() < 0.12 and eligible:
            actor = rng.choice(eligible)
            sighting = local_sighting(game, player, actor, view, rng)
            if not sighting:
                switch_set_value(Switch.saved_clan, False)
                return True
            animal, predator, text = sighting
            if predator:
                canonical = animals(animal)
                recipient = (
                    report(
                        actor,
                        canonical[0],
                        owner,
                        game,
                        source="local_sighting",
                        source_id=f"{world.age}|{actor.ID}|{animal}",
                    )
                    if canonical
                    else None
                )
                if recipient is None:
                    switch_set_value(Switch.saved_clan, False)
                    return True
                text += (
                    f" {actor.name} warns the Clan."
                    if recipient is actor
                    else f" {actor.name} reports the sighting to {recipient.name}."
                )
            details = dict(
                animal=animal, predator=predator, theme=view["theme"], clan_group=group
            )
            name = str(groups(world)[group].name).removesuffix("Clan") + "Clan"
            brook_record_life(
                [actor], world.age, name, "local_wildlife_sighting", text, details
            )
            events.append(Single_Event(text, ["misc"], [actor.ID]))
        switch_set_value(Switch.saved_clan, False)
        return True
    except BaseException:
        for cat, original, previous in histories:
            if isinstance(original, dict):
                original.clear()
                original.update(previous)
            cat.history.beginning = original
        events[:] = before
        game.cur_events_list = events
        rng.setstate(stream)
        switch_set_value(Switch.saved_clan, flag)
        raise


def after_turn(game):
    if not getattr(game, "_ww_weekly_turn_processing", False):
        raise ValueError("Wildlife reports require the weekly scheduler")
    if (
        Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)).week
        == 0
    ):
        from scripts.cat.cats import Cat

        advance(Cat, game)

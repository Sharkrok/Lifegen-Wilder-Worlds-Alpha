"""Narrow corrections to retained LifeGen v0.7.7.5 English monthly content.

Original resource bytes/text and distribution provenance remain untouched.
Resource licensing and attribution remain subject to the publication review.
"""

from copy import deepcopy
from functools import wraps
from hashlib import sha256
import json

RESOURCE = "events/lifegen_events/moon_events/living/deputy.json"
ORIGINAL_SHA = "59c88fc5b6eebd366c746a7043722b92d71a638d85b2e931f0810c09b9947ab2"
CORRECTED_SHA = "1f7052ccc2feda90897831087d3e251ca65bc9fdd76723a5f5794708e73178fe"
CICADA_RESOURCE = "events/lifegen_events/moon_events/living/general_no_kit.json"
FLY_TEXT = "A buzzing fly is being annoying. It ends up being caught in your keen paws for it's crime of being bothersome."
CICADA_TEXT = "A screeching cicada is being annoying. You catch it with your keen paws for it's crime of being bothersome."


def fingerprint(row):
    return sha256(
        json.dumps(
            row, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
    ).hexdigest()


def reviewed(location, rows):
    location = str(location).replace("\\", "/")
    if location == "events/lifegen_events/moon_events/living/apprentice.json":
        from .affectionate_gifts import (
            SMALL_GIFTS_TEXT,
            NAMED_SMALL_GIFT_TEXT,
            GIVER_RANKS,
        )

        record = rows.get("sweet109") if isinstance(rows, dict) else None
        if isinstance(record, dict) and record.get("event") == SMALL_GIFTS_TEXT:
            changed = deepcopy(record)
            changed["event"] = NAMED_SMALL_GIFT_TEXT
            changed["cats"]["r_c:0"] = dict(rank=list(GIVER_RANKS))
            return dict(rows, sweet109=changed)
        return rows
    if location == CICADA_RESOURCE:
        record = rows.get("general35") if isinstance(rows, dict) else None
        if isinstance(record, dict) and record.get("event") == FLY_TEXT:
            return dict(rows, general35=dict(record, event=CICADA_TEXT))
        return rows
    if location != RESOURCE:
        return rows
    if not isinstance(rows, dict):
        raise ValueError("The deputy memorial resource needs review")
    value = fingerprint(rows.get("rare40"))
    if value == CORRECTED_SHA:
        return rows
    if value != ORIGINAL_SHA:
        raise ValueError("The deputy memorial resource revision needs review")
    result = dict(rows)
    record = deepcopy(rows["rare40"])

    record["relationships"][0]["cats_to"] = ["r_c:0"]
    record["cats"]["r_c:1"] = {"residence": ["any"]}
    result["rare40"] = record
    return result


def install(events):
    if getattr(events, "_ww_reviewed_monthly_flavor", False):
        return
    bank = getattr(events, "kit_events", None)
    if isinstance(bank, dict) and fingerprint(bank.get("kit_events")) == (
        "221699be993dfbdffb466b34efd0b0017ac0eae148719ab06af006d098bf7b97"
    ):
        from .nursery_stories import STORIES

        events.kit_events = dict(bank, kit_events=deepcopy(STORIES))
    original = events.load_lang_resource

    @wraps(original)
    def load(location, *args, **kwargs):
        if str(location).replace("\\", "/") == CICADA_RESOURCE:
            actor = events.game.clan.your_cat
            if actor.moons < 6:
                return {}
        rows = reviewed(location, original(location, *args, **kwargs))
        if (
            str(location)
            .replace("\\", "/")
            .startswith("events/lifegen_events/moon_events/living/")
        ):
            from .wildlife_sightings import encounter, warning

            game, Cat = events.game, events.Cat
            actor = game.clan.your_cat
            rows = {
                key: row
                for key, row in rows.items()
                if all(
                    warning(animal, actor, Cat, game)
                    for animal in encounter(row.get("event", ""))
                )
            }
        return rows

    events.load_lang_resource = load
    events._ww_reviewed_monthly_flavor = True
    from .staged_omens import install as install_staged_omens

    install_staged_omens(events)

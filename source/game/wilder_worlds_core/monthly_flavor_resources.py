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


HONEY = "A warrior brings you some honey to taste. It's absolutely delicious and you beg the warrior for more."


def parent_visit(parent, owner, game):
    from .childhood_ui import den_rows
    from .hearing_jurisdiction import current_group
    from .medical_care import patient_tab
    from .recovery_moments import contagious, present
    from .services import rank

    player = game.clan.your_cat
    if (not present(parent, owner, game) or not present(player, owner, game)
            or current_group(parent, game.clan) != current_group(player, game.clan)
            or contagious(parent) or contagious(player) or patient_tab(player) == "in_den"):
        return None
    if patient_tab(parent) == "in_den":
        place = "the medicine den"
    elif any(parent in family for family in den_rows(owner, game, "nursery_label")):
        place = "the nursery"
    else:
        place = {"leader": "the leader’s den", "medicine cat": "the medicine den",
                 "elder": "the elders’ den", "warrior": "the warriors’ den",
                 "queen": "the nursery"}.get(rank(parent), "the entrance to the apprentices’ den")
    return ("You find your {PRONOUN/r_c:0/parent}, r_c:0, " +
            ("at " if place.startswith("the entrance") else "in ") + place +
            ". “How did training go?” {PRONOUN/r_c:0/subject/CAP} {VERB/r_c:0/nudge/nudges} a robin your way. "
            "You’ve barely taken a bite before you’re telling {PRONOUN/r_c:0/object} all about your day.")


PATROL_IMPRESSIONS = {
    "general7": "1dae96a55c5f34c976a874f349841729df2cbb9b7aaa9eca40987baea1588869",
    "general13": "11115923db0a4ca17047bb2db0d7a946570279224dcbae5f147496fadb7c1d90",
    "general29": "e9b550a2d8288bba21b5aaf52a46c14ebd1bff767c0f370c90a68d084a73bbac",
    "assertive33": "1730ae3a85c776566a1bb5130e256c97db92f065c51a850ec42f68b5a49fb51f",
    "cool60": "2b992276f1f235219639ef5995130eb6969bb6fe7e65329daeaac94ca2743afb",
}


WARRIOR_MOMENTS = {
    "general1": (
        "58debbe9a396b483bbd69fa1d12ec2ffa4b7408079f53a82014a31ff382afe97",
        "“Belly low,” you whisper. r_c:0 sinks into a perfect hunting crouch. Then a tiny paw darts out and pins your tail.",
    ),
    "general23": (
        "69b790d93c3df7152405ebf70abb0525c0cc7495ef952fd9d8c9b092f969cfac",
        "Snap! The mouse is gone. r_c:0 turns slowly to look at you. You lift your paw off the broken twig.",
    ),
    "general30": (
        "20271c25634b3909af9b1082c3bb6844eba4ea405984d528ab92e117a7f8697e",
        "You’ve nearly worked the burr out of r_c:0’s tail when it catches on your tongue. Now there are two of you stuck.",
    ),
}


def reviewed(location, rows):
    location = str(location).replace("\\", "/")
    if location == "events/lifegen_events/moon_events/living/warrior.json" and isinstance(rows, dict):
        revised = dict(rows)
        for key, (signature, line) in WARRIOR_MOMENTS.items():
            if key in rows and fingerprint(rows[key]) == signature:
                revised[key] = deepcopy(rows[key])
                revised[key]["event"] = line
                if key == "general1":
                    revised[key]["cats"]["r_c:0"] = {"rank": ["kitten"]}
        return revised
    if location == "events/lifegen_events/moon_events/living/kitten.json":
        if not isinstance(rows, dict):
            return rows
        replaced = {key for key, digest in PATROL_IMPRESSIONS.items()
                    if key in rows and fingerprint(rows[key]) == digest}
        if replaced:
            rows = {key: row for key, row in rows.items() if key not in replaced}
        record = rows.get("general21")
        if isinstance(record, dict) and record.get("event") == HONEY:
            changed = deepcopy(record)
            changed["cats"]["r_c:0"] = dict(ww_affectionate_gift="honey")
            changed["event"] = (
                "r_c:0 holds out a leaf with a drop of honey on it. "
                "You lick it clean, then turn it over in case there’s more on the other side."
            )
            return dict(rows, general21=changed)
        return rows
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
    # Leave translations and edited story collections alone.
    bank = getattr(events, "kit_events", None)
    if isinstance(bank, dict) and fingerprint(bank.get("kit_events")) == (
        "221699be993dfbdffb466b34efd0b0017ac0eae148719ab06af006d098bf7b97"
    ):
        from .nursery_stories import STORIES

        events.kit_events = dict(bank, kit_events=deepcopy(STORIES))
    original = events.load_lang_resource

    @wraps(original)
    def load(location, *args, **kwargs):
        # The Clan rank check also passes for kits. Keep their own stories
        # and leave the hunting trips and camp gossip for older cats.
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
            from . import patrol_story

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
            if (rows.get("general13", {}).get("event") == patrol_story.ORIGINAL
                    and patrol_story.hunting_report(actor, Cat, game) is None):
                rows.pop("general13")
        return rows

    events.load_lang_resource = load
    events._ww_reviewed_monthly_flavor = True
    from .staged_omens import install as install_staged_omens

    install_staged_omens(events)

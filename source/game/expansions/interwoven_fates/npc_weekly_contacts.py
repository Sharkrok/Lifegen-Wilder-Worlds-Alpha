from copy import deepcopy
import logging
from random import Random

from wilder_worlds_core.clan_wars import at_war_with
from wilder_worlds_core.close_gifts import known_family
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.sneaking import present

from . import courtship, courtship_progress, cross_clan_records as records
from .courtship_controller import available, _apply, _opinions
from .joining_native import _event
from .native import tick
from .transfer_transaction import moving


KEY = "ww_npc_weekly_contact"
SCENES = {
    "friends": (
        "trade stories about their week before returning to their own territories",
        "compare the little ways their Clans do things and discover how much they have in common",
        "sit along their own sides of the border and share a joke before heading home",
        "trade memories of small moments in their own camps and ask each other about their families",
    ),
    "secret_meetings": (
        "meet in a quiet spot and talk about their growing feelings for each other",
        "share the small things that have been on their minds since their last meeting",
        "brush shoulders as they talk, both reluctant to leave when the night grows late",
        "talk about how they can keep finding time for one another despite their Clan duties",
    ),
    "secret_mates": (
        "find a little time together and talk about the lives they lead on opposite sides of the border",
        "settle close for a while, purring softly as they catch up on the things they have missed",
        "take turns grooming each other before they must return to their separate camps",
        "reassure each other that they will find another chance to meet soon",
    ),
}


def eligible(owner, game, first, second, pair):
    if (game.clan.your_cat in (first, second) or pair["stage"] not in SCENES
            or dict(zip(pair["cats"], pair["groups"])) != {cat.ID: str(cat.status.group_ID) for cat in (first, second)}
            or not courtship.valid(first, second)):
        return False
    return all(available(cat, game) and present(cat, owner, game) for cat in (first, second))


def visit(owner, game, first, second, pair, rng):
    from scripts.clan_package.settings import get_clan_setting

    now = tick(game)
    previous = pair.get(KEY, {})
    if (not isinstance(previous, dict) or type(previous.get("tick", -8)) is not int
            or now - previous.get("tick", -8) < 2 or not eligible(owner, game, first, second, pair)):
        return None
    periods = ("daytime", "dusk", "night") if pair["stage"] == "friends" else ("dusk", "night", "night")
    if "the-warriors-path" in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ()):
        from expansions.the_warriors_path.time_slots import departure_error

        periods = [p for p in periods if not any(departure_error(c, p, game) for c in (first, second))]
        if not periods:
            return None
    with moving(game, owner, rng=rng, participants=(first, second)):
        opinions = _opinions(first, second)
        if min(row["like"] + row["trust"] for row in opinions) < -30:
            return None
        stage = pair["stage"]
        romance_allowed = (courtship.valid(first, second, romance=True)
                           and courtship_progress._permission(first, second, bool(get_clan_setting("affair"))))
        mutual_interest = all(row["romance"] >= 20 and row["trust"] >= 15 for row in opinions)
        strained = any(min(row["trust"], row["comfort"]) < 0 for row in opinions)
        war = at_war_with(game.clan, current_group(first, game.clan), current_group(second, game.clan))
        family = stage == "friends" and known_family(first, second)
        if family and not strained:
            scenes = (
                "meet at the border to catch up on their lives and talk about how their family is doing",
                "share memories of their family and talk about the next time they might see each other",
                "talk about how different their lives have become since they came to live in separate Clans",
            )
            scene = rng.choice([line for line in scenes if line != previous.get("scene")])
            effects = {"like": 3, "trust": 3, "comfort": 2}
        elif war:
            loyal = any(str(cat.personality.trait).lower() in ("loyal", "strict", "righteous", "responsible")
                        for cat in (first, second))
            if strained or loyal and min(row["trust"] for row in opinions) < 35:
                scene = "struggle to talk about the fighting between their Clans and part with their loyalties still weighing on them"
                effects = {"comfort": -2, "trust": -1}
            elif stage == "friends":
                choices = (
                    "share a quiet moment away from the fighting, careful to avoid talking about either Clan's battle plans",
                    "meet briefly during the war and talk about how difficult it has become to remain friends across the border",
                    "talk about the strain of seeing familiar faces among the cats their Clan considers enemies",
                )
                scene = rng.choice([line for line in choices if line != previous.get("scene")])
                effects = {"trust": 3, "comfort": 1}
            else:
                choices = (
                    "talk about how much they miss each other when the fighting keeps them apart",
                    "find a moment alone during the war and reassure each other that they are safe for now",
                    "admit how difficult it is to hear other cats in their Clans speaking badly about each other's home",
                )
                scene = rng.choice([line for line in choices if line != previous.get("scene")])
                effects = {"trust": 3, "comfort": 2}
                if romance_allowed or stage == "secret_mates":
                    effects["romance"] = 2
        elif previous.get("war") and not strained:
            scene = "meet again after the fighting between their Clans ends and share their relief"
            effects = {"like": 3, "comfort": 3, "trust": 2}
        elif strained:
            scene = "try to talk, but part early after an awkward disagreement"
            effects = {"comfort": -1}
        elif stage == "friends" and romance_allowed and mutual_interest:
            scene = "admit to each other that their feelings have grown beyond friendship and agree to keep meeting"
            stage = "secret_meetings"
            effects = {"like": 2, "trust": 3, "comfort": 2, "romance": 4}
        elif (stage == "friends" and romance_allowed and max(row["romance"] for row in opinions) >= 18
              and min(row["romance"] for row in opinions) < 12
              and previous.get("scene") != "share a pleasant conversation, though one lingers a little at the farewell"):
            scene = "share a pleasant conversation, though one lingers a little at the farewell"
            effects = {"like": 2, "trust": 2, "comfort": 2}
        else:
            choices = [line for line in SCENES[stage] if line != previous.get("scene")]
            scene = rng.choice(choices)
            effects = {"like": 3, "trust": 2, "comfort": 2}
            if stage != "friends" and romance_allowed:
                effects["romance"] = 3
        for row in opinions:
            for field, amount in effects.items():
                row[field] = max(0 if field == "romance" else -100, min(100, row[field] + amount))
            if stage == "friends" and romance_allowed and not strained and not war and row["romance"] >= 10 and row["trust"] >= 15:
                row["romance"] = min(100, row["romance"] + 2)
        changes = _apply(first, second, opinions, scene)
        updated = deepcopy(pair)
        updated["stage"] = stage
        from .private_sightings import meeting_words

        speaker = rng.choice((first, second))
        topic, words = meeting_words(stage, family, war, strained, rng, speaker)
        period = rng.choice(periods)
        updated[KEY] = dict(tick=now, scene=scene, war=war, topic=topic, words=words, period=period, speaker=speaker.ID)
        saved = records.store(updated, first, second, expected_revision=pair["revision"])
        text = f"{first.name} and {second.name} {scene}. {speaker.name} murmurs, “{words}”"
        _event(game, [first, second], "weekly_private_meeting", text,
               dict(ww_tick=now, meeting_succeeded=True, pair_key=pair["key"], private=True,
                    known_to_clans=False, npc=True, stage=stage, relationship_changes=changes),
               clan_group=current_group(first, game.clan), key=f"{pair['key']}:npc-visit:{now}")
        return saved


def advance(game):
    from scripts.cat.cats import Cat

    now = tick(game)
    rng = Random(f"{game.clan.name}:{now}:npc-border-visits")
    seen, occupied, candidates = set(), set(), []
    completed = 0
    for cat in Cat.all_cats.values():
        try:
            rows = records.mapping(cat)
        except records.PairError as error:
            logging.getLogger(__name__).warning("NPC visit history retained for review: %s", error)
            continue
        for key, row in rows.items():
            if key in seen or not isinstance(row, dict) or not isinstance(row.get("cats"), list) or len(row["cats"]) != 2:
                continue
            seen.add(key)
            first, second = (Cat.all_cats.get(identifier) for identifier in row["cats"])
            if first is None or second is None:
                continue
            try:
                pair = records.find(first, second)
            except records.PairError as error:
                logging.getLogger(__name__).warning("NPC visit pair retained for review: %s", error)
                continue
            if pair is None:
                continue
            previous = pair.get(KEY, {})
            if not isinstance(previous, dict) or type(previous.get("tick", -8)) is not int:
                continue
            if previous.get("tick") == now:
                completed += 1
                occupied.update((first.ID, second.ID))
                continue
            if now - previous.get("tick", -8) < 2 or not eligible(Cat, game, first, second, pair):
                continue
            one, two = (cat.relationships.get(other.ID) for cat, other in ((first, second), (second, first)))
            closeness = min(getattr(edge, "like", 0) + getattr(edge, "trust", 0) for edge in (one, two))
            chance = .25 + max(0, closeness) / 600 + (.18 if pair["stage"] != "friends" else 0)
            if at_war_with(game.clan, current_group(first, game.clan), current_group(second, game.clan)):
                chance *= .35
            if rng.random() < chance:
                candidates.append((first, second, pair))
    from wilder_worlds_core.affectionate_gifts import public_parents

    parents_by_cat = {cat.ID: public_parents(cat) for cat in Cat.all_cats.values()
                      if not cat.dead and not cat.faded}
    children_by_parent = {}
    for child, parents in parents_by_cat.items():
        for parent in parents:
            children_by_parent.setdefault(parent, set()).add(child)
    for first in Cat.all_cats.values():
        if first is game.clan.your_cat or first.dead or first.moons < 6 or current_group(first, game.clan) is None:
            continue
        parents = parents_by_cat.get(first.ID, set())
        relatives = set(parents) | children_by_parent.get(first.ID, set())
        for identifier in parents:
            relatives.update(children_by_parent.get(identifier, set()))
        for identifier in sorted(relatives - {first.ID}):
            second = Cat.all_cats.get(identifier)
            if second is None or second is game.clan.your_cat or not courtship.valid(first, second) or not known_family(first, second):
                continue
            key = records.pair_key(first, second)
            if key in seen:
                continue
            seen.add(key)
            pair = courtship.new_acquaintance(first, second, game.clan.age)
            if not eligible(Cat, game, first, second, pair):
                continue
            chance = .30 if not at_war_with(game.clan, current_group(first, game.clan), current_group(second, game.clan)) else .10
            if rng.random() < chance:
                candidates.append((first, second, pair))
    rng.shuffle(candidates)
    results = []
    for first, second, pair in candidates:
        if completed + len(results) >= 3:
            break
        if first.ID in occupied or second.ID in occupied:
            continue
        try:
            result = visit(Cat, game, first, second, pair, rng)
        except (ValueError, TypeError, KeyError) as error:
            logging.getLogger(__name__).warning("NPC border visit paused: %s", error)
            continue
        if result is not None:
            results.append(result)
            occupied.update((first.ID, second.ID))
    return results

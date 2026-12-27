import json
import random
from pathlib import Path

from .clan_relations import FOUNDING_GROUP, groups
from .hearing_jurisdiction import current_group, member
from .starting_families import family_tree_only


AFTERLIVES = frozenset(("2", "3", "4"))


def affiliation(status):
    history = status.get("group_history", ()) if isinstance(status, dict) else status.group_history
    # Death changes the current group to an afterlife. Count the cat under the
    # group they belonged to before death, rather than every cat in StarClan.
    for entry in reversed(history):
        group = str(entry["group"]) if entry["group"] is not None else None
        if group not in AFTERLIVES:
            return group
    return None


def home(game):
    player = game.clan.your_cat
    selected = current_group(player, game.clan) or affiliation(player.status)
    return selected if selected in groups(game.clan) else FOUNDING_GROUP


def cats(owner, game):
    group = home(game)
    return tuple(cat for cat in owner.all_cats_list
                 if not cat.example and (cat.dead or cat.faded or cat.moons >= 0)
                 and affiliation(cat.status) == group
                 and not family_tree_only(cat, game.clan.your_cat))


def resident_roster(owner, world, cat):
    group = current_group(cat, world)
    if group is None:
        return []
    return [resident for resident in owner.all_cats.values()
            if not getattr(resident, 'example', False) and resident.moons >= 0 and member(resident, group)]


def clanborn(cat, clan_groups):
    backstory = str(getattr(cat, 'backstory', '')).lower()
    if backstory in ('clanborn', 'clan_founder', 'outsider_roots1', 'outsider_roots2'):
        return True
    history = getattr(cat.status, 'group_history', ()) or ()
    if history and str(history[0].get('group')) not in clan_groups:
        return False
    beginning = getattr(getattr(cat, 'history', None), 'beginning', None) or {}
    if beginning.get('clan_born') is True:
        return True
    if backstory.startswith(('kittypet', 'loner', 'rogue', 'abandoned', 'adopted', 'outsider')):
        return False
    return bool(history and str(history[0].get('group')) in clan_groups)


def newcomer_chance(chance, roster, world):
    size = len(roster)
    if size < 9:
        return chance
    clan_groups = groups(world)
    immigrants = [cat for cat in roster if not clanborn(cat, clan_groups)]
    outsider_share = len(immigrants) / size
    # Small Clans can benefit from new members, while established Clans rely
    # increasingly on the cats growing up in their own nursery.
    recruitment = 0.75 if size < 20 else 0.55 if size < 40 else 0.4
    recruitment *= max(0.35, 1 - max(0, outsider_share - 0.2) * 1.1)
    recent = 0
    for cat in immigrants:
        beginning = getattr(getattr(cat, 'history', None), 'beginning', None) or {}
        arrived = beginning.get('moon')
        if type(arrived) is int and 0 <= world.age - arrived < 2:
            recent += 1
    recruitment /= 1 + 0.35 * min(4, recent)
    return max(chance, round(chance / recruitment))


def _recent_rescue(roster, game, group):
    from integration.quarter_moon.clock import WEEKS_PER_MOON
    from .social_news import history, tick

    now = tick(game)
    for cat in roster:
        if not str(getattr(cat, "backstory", "")).startswith(("abandoned", "orphaned")):
            continue
        beginning = history(cat) or {}
        if "ww_birth_origin" in beginning or "ww_player_birth_source" in beginning:
            continue
        arrival = beginning.get("ww_litter_news") or {}
        if not isinstance(arrival, dict) or arrival.get("kind") != "arrival":
            continue
        account = arrival.get("arrival_account")
        source = account.get("source") if isinstance(account, dict) else None
        if not isinstance(source, dict):
            source = {}
        if source.get("group", group) != group:
            continue
        # Older saves and arrivals with no witness may only have a family
        # record or the moon. Never infer arrival time from the kit's age.
        when = source.get("tick")
        family = beginning.get("ww_found_parentage")
        if when is None and isinstance(family, dict):
            when = family.get("created_tick")
        if type(when) is int:
            if 0 <= now - when < WEEKS_PER_MOON:
                return True
        elif arrival.get("moon") == game.clan.age:
            return True
    return False


def _offer_patrol(event, recruit):
    from .border_foundlings import RESCUE

    # The event flag only recognizes an explicit join tag. The outcome
    # handler also settles living newcomers by default unless just meeting.
    if not recruit and event.new_cat:
        return False
    for field in ("success_outcomes", "fail_outcomes", "antag_success_outcomes", "antag_fail_outcomes"):
        for outcome in getattr(event, field, ()) or ():
            for flags in outcome.new_cat:
                if "meeting" in flags or "dead" in flags:
                    continue
                if not recruit:
                    return False
                if any(
                    tag == RESCUE or tag.startswith(("backstory:abandoned", "backstory:orphaned"))
                    for tag in flags
                ):
                    return False
    return True


def recruitment_patrols(patrol, events, owner, game):
    if getattr(patrol, 'debug_patrol', None):
        return events
    roster = resident_roster(owner, game.clan, patrol.patrol_leader)
    chance = newcomer_chance(100, roster, game.clan)
    recruit = chance == 100 or random.randrange(chance) < 100
    if recruit and not _recent_rescue(roster, game, current_group(patrol.patrol_leader, game.clan)):
        return events
    return [event for event in events if _offer_patrol(event, recruit)]


def family_growth(roster, pregnancies):
    size = len(roster)
    if size == 0:
        return 1.0
    young = sum(cat.moons < 12 for cat in roster)
    expected = 2 * sum(cat.ID in pregnancies for cat in roster)
    shortfall = max(0, 1 - (young + expected) / (size * 0.25))
    return 1 + 1.5 * shortfall * min(1, 45 / size)


def local_litter_chance(chance, first, second, affair, world, roster):
    if chance <= 1 or affair or second is None or world.your_cat in (first, second):
        return chance
    group = current_group(first, world)
    if (group is None or current_group(second, world) != group
            or second.ID not in first.mate or first.ID not in second.mate):
        return chance
    return max(1, round(chance / family_growth(roster, world.pregnancy_data)))


def faded_count(game, owner, saved_ids):
    from scripts.housekeeping.datadir import get_save_dir

    group = home(game)
    selected = {str(cat.ID) for cat in cats(owner, game) if cat.faded}
    folder = Path(get_save_dir()) / game.clan.name / "faded_cats"
    for cat_id in set(map(str, saved_ids)) - selected:
        if not cat_id.isdigit():
            continue
        path = folder / (cat_id + ".json")
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        status = value.get("status", {})
        previous = FOUNDING_GROUP if isinstance(status, str) else affiliation(status)
        if previous == group:
            selected.add(cat_id)
    return len(selected)

import json
from pathlib import Path

from .clan_relations import FOUNDING_GROUP, groups
from .hearing_jurisdiction import current_group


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
                 and affiliation(cat.status) == group)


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

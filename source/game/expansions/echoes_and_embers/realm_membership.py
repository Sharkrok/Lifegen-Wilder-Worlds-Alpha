from copy import deepcopy
from .mentorship import OWNER, present

MARKER = "_brook_df_roster"
PREFIX = "events/lifegen_events/moon_events/"


def selected(game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    return runtime is not None and OWNER in runtime.selected


def marked(block, game):
    return selected(game) and block.get(MARKER) is True


def eligible(cat):
    from scripts.cat.enums import CatGroup

    return present(cat, CatGroup.DARK_FOREST)


def resources(path, value, game):
    if (
        not selected(game)
        or not str(path).startswith(PREFIX)
        or not isinstance(value, dict)
    ):
        return value
    result = None
    for key, event in value.items():
        if not isinstance(event, dict) or "df" not in event.get("types", []):
            continue
        for role, block in event.get("cats", {}).items():
            if role in ("y_c", "m_c") or not isinstance(block, dict):
                continue
            if "df_trainee" not in block.get("rank", []) and "df" not in block.get(
                "residence", []
            ):
                continue
            if result is None:
                result = deepcopy(value)
            result[key]["cats"][role][MARKER] = True
    return value if result is None else result


def rank_block(block):
    result = dict(block)
    result["rank"] = [rank for rank in block.get("rank", []) if rank != "df_trainee"]
    return result

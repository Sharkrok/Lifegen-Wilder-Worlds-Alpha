from copy import deepcopy
from hashlib import sha256
import json, random

KEY = "ww_action_dialogue"


def reply(owner, game, report, first, second, action):
    import i18n
    from .conversation import available
    from .state import current
    from wilder_worlds_core.talk_facts import states

    if (
        action not in ("flirt", "insult")
        or i18n.config.get("locale") != "en"
        or "echoes-of-the-clans" not in game._wilder_worlds_runtime.selected
        or first is not game.clan.your_cat
        or any(owner.all_cats.get(cat.ID) is not cat for cat in (first, second))
        or current(game, report["id"]) is not report
        or not available(report, first, second, action)
    ):
        return None
    verified = {"gathering", "public_audience"} | states(second)
    if str(first.status.group_ID) != str(second.status.group_ID):
        verified.add("different_clans")
    if action == "flirt":
        if min(first.moons, second.moons) < 12:
            return None

        from dialogue.voices import disposition

        if disposition(second, first) in ("hostile", "guarded"):
            return None
        verified.add("accept")
    relation = second.relationships.get(first.ID)
    if relation is not None and relation.trust <= -30:
        verified.add("trust_low")
    from dialogue.gathering_responses import POOLS

    options = [
        variant
        for pool in POOLS
        if pool["action"] == action
        and set(pool["all"]) <= verified
        and not set(pool["none"]) & verified
        for variant in pool["variants"]
    ]
    if not options:
        return None
    beginning = first.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        return None
    old = (beginning or {}).get(KEY, {"schema": 1, "pairs": {}})
    if (
        not isinstance(old, dict)
        or type(old.get("schema")) is not int
        or old["schema"] != 1
        or not isinstance(old.get("pairs"), dict)
    ):
        return None
    key = second.ID + ":" + action
    recent = old["pairs"].get(key, [])
    if not isinstance(recent, list) or any(
        not isinstance(value, str) for value in recent
    ):
        return None
    unused = [variant for variant in options if variant[0] not in recent]
    if unused:
        options = unused
    else:
        last = {value: index for index, value in enumerate(recent)}
        oldest = min(last[variant[0]] for variant in options)
        options = [variant for variant in options if last[variant[0]] == oldest]
    seed = sha256(
        json.dumps([str(game.clan.name), game.clan.age, first.ID, key, recent]).encode()
    ).digest()
    chosen = random.Random(seed).choice(options)
    updated = deepcopy(old)
    updated["pairs"][key] = (recent + [chosen[0]])[-32:]
    if first.history.beginning is None:
        first.history.beginning = {}
    first.history.beginning[KEY] = updated
    return chosen

from copy import deepcopy
from functools import wraps
from hashlib import sha256
import json, random

from .talk_facts import facts
from .talk_replies import KEY, STATES, plain


def response(cat, you, game, action, pools, *, outcome=None):
    if action not in ("flirt", "insult"):
        return None
    verified = set(facts(cat, you, game))
    if not verified:
        return None
    if action == "flirt":
        if (
            type(outcome) is not bool
            or min(cat.moons, you.moons) < 12
            or not you.is_potential_mate(cat, for_love_interest=True)
            or not cat.is_potential_mate(you, for_love_interest=True)
        ):
            return None
        verified.update(
            ("both_adult", "romance_allowed", "accept" if outcome else "reject")
        )
        if cat.mate:
            verified.add("target_has_mate")
        if you.mate:
            verified.add("player_has_mate")
    beginning = you.history.beginning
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
    key = cat.ID + ":" + action
    recent = old["pairs"].get(key, [])
    if not isinstance(recent, list) or any(
        not isinstance(value, str) for value in recent
    ):
        return None
    enabled = getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
    eligible = [
        pool
        for pool in pools
        if pool["action"] == action
        and (pool["expansion"] is None or pool["expansion"] in enabled)
        and set(pool["all"]) <= verified
        and not set(pool["none"]) & verified
        and (
            "target_adult" in verified
            or set(pool["all"]) & {"target_kit", "target_adolescent"}
        )
    ]
    options = [
        (pool, variant)
        for pool in eligible
        for variant in pool["variants"]
        if set(variant[2]) <= verified
    ]
    coverage = max(
        (len(set(pool["all"]) & STATES) for pool, variant in options), default=-1
    )
    options = [
        (pool, variant)
        for pool, variant in options
        if len(set(pool["all"]) & STATES) == coverage
    ]
    if not options:
        return None
    from dialogue.voices import disposition, prefer_bond

    options = prefer_bond(options, disposition(cat, you))
    unused = [row for row in options if row[1][0] not in recent]
    if unused:
        options = unused
    else:
        last = {value: index for index, value in enumerate(recent)}
        oldest = min(last[variant[0]] for pool, variant in options)
        options = [row for row in options if last[row[1][0]] == oldest]
    seed = sha256(
        json.dumps([str(game.clan.name), game.clan.age, you.ID, key, recent]).encode()
    ).digest()
    chosen = random.Random(seed).choices(
        options, weights=[1 + 3 * len(pool["all"]) for pool, variant in options], k=1
    )[0][1]
    updated = deepcopy(old)
    updated["pairs"][key] = (recent + [chosen[0]])[-32:]
    if you.history.beginning is None:
        you.history.beginning = {}
    you.history.beginning[KEY] = updated
    return chosen[0], chosen[1]


def install(owner, game):
    if owner.__dict__.get("_ww_supplemental_social", False):
        return
    native = owner.choose_dialogue

    @wraps(native)
    def choose(self, possible_dialogue, flirt=False):
        key, block = native(self, possible_dialogue, flirt)
        import i18n
        from scripts.game_structure.game.switches import Switch, switch_get_value

        category = switch_get_value(Switch.talk_category)
        if (
            getattr(self, "debug", False)
            or i18n.config.get("locale") != "en"
            or category not in ("flirt", "insult")
            or (category == "flirt") != (flirt is True)
        ):
            return key, block
        from dialogue.talk_responses import PROTECTED_KEYS

        if not plain(key, block, PROTECTED_KEYS):
            return key, block
        from dialogue.social_responses import POOLS

        outcome = self.get_flirt_success() if flirt else None
        selected = response(self.cat, self.you, game, category, POOLS, outcome=outcome)
        if selected is None:
            return key, block
        revised = deepcopy(block)
        revised["intro"] = [selected[1]]
        revised["_ww_supplemental_response_id"] = selected[0]
        self._ww_response_id = selected[0]
        return key, revised

    owner.choose_dialogue = choose
    owner._ww_supplemental_social = True

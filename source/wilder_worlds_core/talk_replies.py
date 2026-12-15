from copy import deepcopy
from functools import wraps
from hashlib import sha256
import json, random

from .talk_facts import facts

KEY = "ww_action_dialogue"
STATES = frozenset({"sick", "grieving", "shunned", "injured"})


def plain(key, block, protected):
    if (
        key in protected
        or str(key).startswith(("WW_", "ww_"))
        or not isinstance(block, dict)
    ):
        return False
    if "murder" in str(key).lower():
        return False
    if block.get("insult_withheld"):
        return False
    if any(str(k).startswith(("_ww_", "_brook_")) for k in block):
        return False
    if any(block.get(k) for k in ("camp", "biome", "season", "relationships")):
        return False
    cats = block.get("cats")
    if not isinstance(cats, dict) or set(cats) - {"y_c", "t_c"}:
        return False
    demographic = {
        "rank",
        "age",
        "moons",
        "trait",
        "cluster",
        "gender",
        "sex",
        "group",
        "group_ID",
        "gender_align",
    }

    sensory = {
        "blind:any:false",
        "blind:false:false",
        "deaf:any:false",
        "deaf:false:false",
    }
    for spec in cats.values():
        if not isinstance(spec, dict) or set(spec) - demographic - {"condition"}:
            return False
        conditions = spec.get("condition", [])
        if not isinstance(conditions, list) or any(
            c not in sensory for c in conditions
        ):
            return False
    if (
        not isinstance(block.get("intro"), list)
        or len(block["intro"]) != 1
        or not isinstance(block["intro"][0], str)
    ):
        return False
    metadata = {"tags", "season", "biome", "camp", "relationships"}
    scenes = {
        k
        for k, v in block.items()
        if k == "intro"
        or k.startswith(("scene", "choice"))
        or k.endswith("_choices")
        or isinstance(v, list)
        and k not in metadata
    }
    if scenes != {"intro"}:
        return False
    return not any(
        v
        for k, v in block.items()
        if k == "effects" or k.endswith("_effects") or k.endswith("_scene_effects")
    )


def response(cat, you, game, pools):
    verified = facts(cat, you, game)
    if not verified:
        return None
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
    key = str(cat.ID) + ":talk"
    recent = old["pairs"].get(key, [])
    if not isinstance(recent, list) or any(not isinstance(i, str) for i in recent):
        return None
    enabled = getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
    eligible = [
        p
        for p in pools
        if (p["expansion"] is None or p["expansion"] in enabled)
        and set(p["all"]) <= verified
        and not set(p["none"]) & verified
        and (
            "target_adult" in verified
            or set(p["all"]) & {"target_kit", "target_adolescent"}
        )
    ]

    options = [
        (p, variant)
        for p in eligible
        for variant in p["variants"]
        if set(variant[2]) <= verified
    ]
    coverage = max((len(set(p["all"]) & STATES) for p, v in options), default=-1)
    options = [(p, v) for p, v in options if len(set(p["all"]) & STATES) == coverage]
    if not options:
        return None
    unused = [row for row in options if row[1][0] not in recent]
    if unused:
        options = unused
    else:
        last = {value: i for i, value in enumerate(recent)}
        oldest = min(last[v[0]] for p, v in options)
        options = [row for row in options if last[row[1][0]] == oldest]
    seed = sha256(
        json.dumps(
            [str(game.clan.name), game.clan.age, str(you.ID), key, recent]
        ).encode()
    ).digest()
    chosen = random.Random(seed).choices(
        options, weights=[1 + 3 * len(p["all"]) for p, v in options], k=1
    )[0][1]
    updated = deepcopy(old)
    updated["pairs"][key] = (recent + [chosen[0]])[-32:]
    if you.history.beginning is None:
        you.history.beginning = {}
    you.history.beginning[KEY] = updated
    text = chosen[1]
    if "omen_shared_knowledge" in verified:
        from dialogue.talk_responses import KNOWLEDGE_REPLIES

        role = (
            "observer"
            if "knowledge_reported_by_speaker" in verified
            else "listener"
            if "knowledge_reported_by_player" in verified
            else None
        )
        text = KNOWLEDGE_REPLIES.get(chosen[0], {}).get(role, text)
    return chosen[0], text


def install(owner, game):
    if owner.__dict__.get("_ww_supplemental_talk", False):
        return
    native = owner.choose_dialogue

    @wraps(native)
    def choose(self, possible_dialogue, flirt=False):
        key, block = native(self, possible_dialogue, flirt)
        import i18n
        from scripts.game_structure.game.switches import Switch, switch_get_value

        if (
            flirt
            or getattr(self, "debug", False)
            or i18n.config.get("locale") != "en"
            or switch_get_value(Switch.talk_category) in ("flirt", "insult")
        ):
            return key, block
        from dialogue.talk_responses import POOLS, PROTECTED_KEYS

        if not plain(key, block, PROTECTED_KEYS):
            return key, block
        selected = response(self.cat, self.you, game, POOLS)
        if selected is None:
            return key, block
        revised = deepcopy(block)
        revised["intro"] = [selected[1]]
        revised["_ww_supplemental_response_id"] = selected[0]
        self._ww_response_id = selected[0]
        return key, revised

    owner.choose_dialogue = choose
    owner._ww_supplemental_talk = True

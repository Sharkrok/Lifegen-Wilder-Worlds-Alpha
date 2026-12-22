from copy import deepcopy
from functools import wraps
from hashlib import sha256
import json, random

from .talk_facts import facts, beginning, shared_rows
from .talk_replies import KEY, STATES


def context(first, second, game):
    from .partner_kits import affair, living_mates
    from .young_parenthood import tick

    if (
        min(first.moons, second.moons) < 12
        or not first.in_camp
        or not second.in_camp
        or not affair(first, second)
        or not first.is_dateable(second, age_restriction=False)
        or not second.is_dateable(first, age_restriction=False)
    ):
        return frozenset()
    verified = set(facts(second, first, game))
    if not verified:
        return frozenset()
    verified.update(("both_adult", "romance_allowed"))
    if living_mates(first):
        verified.add("player_has_mate")
    if living_mates(second):
        verified.add("target_has_mate")

    partners = []
    for cat, other in ((first, second), (second, first)):
        rows = beginning(cat).get("brook_affair_partners", {})
        partners.append(rows.get(other.ID) if isinstance(rows, dict) else None)
    if partners[0] == partners[1] and isinstance(partners[0], dict):
        receipt = partners[0]
        if (
            type(receipt.get("tick")) is int
            and 0 <= receipt["tick"] <= tick(game)
            and type(receipt.get("discovered")) is bool
        ):
            for row in shared_rows(first, second, "brook_life_events"):
                details = row.get("details", {})
                involved = row.get("involved")
                if (
                    row.get("kind") == "Affair meeting"
                    and isinstance(row.get("clan"), str)
                    and row["clan"]
                    and isinstance(involved, list)
                    and all(isinstance(i, str) for i in involved)
                    and set(involved) == {first.ID, second.ID}
                    and isinstance(details, dict)
                    and details.get("private") is True
                    and type(details.get("ww_tick")) is int
                    and details["ww_tick"] == receipt["tick"]
                    and details.get("discovered") is receipt["discovered"]
                ):
                    verified.add("previous_affair_together")
                    break
    return frozenset(verified)


def response(first, second, game, verified, accepted):
    import i18n

    if i18n.config.get("locale") != "en" or type(accepted) is not bool or not verified:
        return None
    from dialogue.affair_responses import POOLS

    verified = set(verified) | {"accept" if accepted else "reject"}
    enabled = getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
    pools = [
        pool
        for pool in POOLS
        if (pool["expansion"] is None or pool["expansion"] in enabled)
        and set(pool["all"]) <= verified
        and not set(pool["none"]) & verified
    ]
    options = [
        (pool, variant)
        for pool in pools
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
    saved = first.history.beginning
    if saved is not None and not isinstance(saved, dict):
        return None
    old = (saved or {}).get(KEY, {"schema": 1, "pairs": {}})
    if (
        not isinstance(old, dict)
        or type(old.get("schema")) is not int
        or old["schema"] != 1
        or not isinstance(old.get("pairs"), dict)
    ):
        return None
    key = second.ID + ":affair"
    recent = old["pairs"].get(key, [])
    if not isinstance(recent, list) or any(not isinstance(v, str) for v in recent):
        return None
    unused = [row for row in options if row[1][0] not in recent]
    if unused:
        options = unused
    else:
        last = {value: index for index, value in enumerate(recent)}
        oldest = min(last[variant[0]] for pool, variant in options)
        options = [row for row in options if last[row[1][0]] == oldest]
    seed = sha256(
        json.dumps([str(game.clan.name), game.clan.age, first.ID, key, recent]).encode()
    ).digest()
    selected = random.Random(seed).choices(
        options, weights=[1 + 3 * len(pool["all"]) for pool, variant in options], k=1
    )[0][1]
    updated = deepcopy(old)
    updated["pairs"][key] = (recent + [selected[0]])[-32:]
    if first.history.beginning is None:
        first.history.beginning = {}
    first.history.beginning[KEY] = updated
    return selected[0], selected[1]


def invitation(first, second, game, verified, text, *, accepted, severe=False):
    selected = response(first, second, game, verified, accepted)
    if selected is None:
        return text, None
    if accepted:
        text = f"{second.name} draws closer. “{selected[1]}”\n\n" + text
    else:
        text = f"{second.name} refuses {first.name}’s invitation. “{selected[1]}”"
        if severe:
            text += " The refusal turns into a sharp argument before they part to cool down."
    return text, selected[0]


def install(owner, game):
    if owner.__dict__.get("_ww_affair_replies", False):
        return
    native_change, native_text = owner.change_cat, owner.adjust_txt
    attribute = "_ww_affair_speech_context"
    absent = object()

    @wraps(native_change)
    def change(self, affair_cat=None):
        prior = getattr(self, attribute, absent)

        pending = (
            context(game.clan.your_cat, affair_cat, game)
            if affair_cat is not None
            else frozenset()
        )
        setattr(self, attribute, (game.clan.your_cat, affair_cat, pending))
        try:
            return native_change(self, affair_cat)
        finally:
            if prior is absent:
                delattr(self, attribute)
            else:
                setattr(self, attribute, prior)

    @wraps(native_text)
    def text(self, value, cat):
        import i18n
        from dialogue.affair_responses import NARRATIVES

        known = i18n.config.get("locale") == "en" and value in NARRATIVES
        if known and value in getattr(self, "mu_txt", {}).get("fail", ()):
            from .partner_kits import discovery_text

            original = discovery_text(cat)
        elif known and value in getattr(self, "mu_txt", {}).get("success", ()):
            original = random.choice((
                f"You wait until {cat.name} is out of sight before you follow the trail home. "
                "No one asks where you’ve been.",
                f"By the time you slip back into camp, {cat.name} is already asleep. "
                "It seems your secret is safe.",
                f"You and {cat.name} take different paths back to camp. No one seems to notice.",
            ))
        else:
            original = native_text(self, NARRATIVES[value] if known else value, cat)
        pending = getattr(self, attribute, None)
        if (
            pending is None
            or pending[0] is not game.clan.your_cat
            or pending[1] is not cat
        ):
            return original
        setattr(self, attribute, None)
        if not known:
            return original
        rendered, identity = invitation(
            pending[0], cat, game, pending[2], original, accepted=True
        )
        if identity is not None:
            self._ww_response_id = identity
        return rendered

    owner.change_cat, owner.adjust_txt = change, text
    owner._ww_affair_replies = True

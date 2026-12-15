from copy import deepcopy
import random
from .hearing_jurisdiction import current_group, member
from .services import optional_callback, rank

EVENTS = frozenset(
    (
        "date_star",
        "butterfly_date_J1",
        "shunned_date_J1",
        "shunned_date_J2",
        "shunned_date_J3",
        "shunned_date_J4",
    )
)
PLAYER = {
    "date_star": {
        "fail_outcomes": (
            "When you ask r_c to watch the stars, {PRONOUN/r_c/subject} says {PRONOUN/r_c/subject} would rather stay and talk with r_c:0. You leave the invitation there and withdraw, disappointed.",
        )
    },
    "butterfly_date_J1": {
        "fail_outcomes": (
            "At the camp entrance, r_c:0 calls you and r_c over as the light fades. Reluctantly, you leave the sunset behind and return to the clearing together.",
        )
    },
    "shunned_date_J1": {
        "success_outcomes": (
            "To your surprise, r_c agrees to spend time with you. You stay inside camp and lie in the sun with your tails entwined. r_c:0 glances over, but you and r_c keep your attention on one another.",
        ),
        "fail_outcomes": (
            "Before you finish the invitation, r_c refuses so loudly that r_c:0 turns to look. You retreat to your nest, embarrassed.",
        ),
    },
    "shunned_date_J2": {
        "fail_outcomes": (
            "r_c stands and moves into the shade, telling you that romantic advances are unwelcome while things stand as they do.",
            "r_c rolls away, hiding a smile from you. But after noticing r_c:0 watching, r_c gets up and leaves without a word. You wonder whether being watched made the moment too difficult.",
        )
    },
    "shunned_date_J3": {
        "fail_outcomes": (
            "As you begin to doze against r_c, r_c:0 calls out, asking to speak with {PRONOUN/r_c/object}. You understand, but still feel disappointed when your mate gets up to join r_c:0.",
        )
    },
    "shunned_date_J4": {
        "success_outcomes": (
            "r_c leads you up a thick tree in the corner of camp. When r_c:0 asks what you are doing, r_c stays beside you and licks your cheek as the sunset fills the sky. When you praise the colors, r_c replies that you are prettier.",
        ),
        "fail_outcomes": (
            "As you approach the tree, r_c:0 asks you to remain where {PRONOUN/r_c:0/subject} can keep watch. You follow r_c back to the clearing and try to glimpse the sunset through the branches.",
        ),
    },
}


def revise(row, *, npc=False):
    if row["patrol_id"] not in EVENTS:
        return row
    if not npc:
        from .npc_patrol_narration import date_scene

        date_scene(row)
    value = deepcopy(row)
    value["random_cats"] = dict(value.get("random_cats") or {})
    value["random_cats"].setdefault("y_c", {})
    value["random_cats"]["r_c:0"] = (
        {"rank": ["warrior", "deputy", "leader"]}
        if row["patrol_id"] == "shunned_date_J4"
        else {}
    )
    if row["patrol_id"] == "date_star":
        for relation in value["fail_outcomes"][0].get("relationships", ()):
            if relation.get("log", {}).get("cats_from"):
                relation["log"]["cats_from"] = (
                    "cat_from invited cat_to to watch the sky, but cat_to chose to stay in their current conversation instead."
                )
    if not npc:
        for pool, texts in PLAYER[row["patrol_id"]].items():
            if len(value.get(pool, ())) != len(texts):
                raise ValueError("The reviewed date outcome count changed.")
            for outcome, text in zip(value[pool], texts):
                outcome["text"] = text
    return value


def mark(event):
    if event.patrol_id in EVENTS:
        from integration.core_features.patrol_choices import contract

        event._ww_date_background_contract = contract(event)
    return event


def authored(event):
    if getattr(event, "patrol_id", None) not in EVENTS:
        return False
    from integration.core_features.patrol_choices import contract, _authored_event

    return getattr(event, "_ww_date_background_contract", None) == contract(
        _authored_event(event)
    )


def present(cat, party, group, game, owner, physical=None):
    if (
        cat in party
        or owner.all_cats.get(getattr(cat, "ID", None)) is not cat
        or cat.dead
        or cat.faded
        or not cat.in_camp
        or cat.not_working()
        or cat.moons < 12
        or current_group(cat, game.clan) != group
        or not member(cat, group)
        or cat.status.is_lost(group)
        or cat.status.is_exiled(group)
        or cat.status.is_shunned(group)
    ):
        return False
    if physical is not None:
        return bool(physical(cat))
    away = optional_callback(game, "native.camp.away_on_journey")
    return away is None or not away(cat)


def choose(patrol, event, game, owner):
    if not authored(event):
        return None
    from . import patrol_dispatch as dispatch

    party = tuple(patrol.patrol_cats)
    focal = dispatch.actor(patrol, game)
    if len(party) != 2 or focal not in party:
        return None
    group = current_group(focal, game.clan)
    if group is None or any(current_group(cat, game.clan) != group for cat in party):
        return None
    provider = optional_callback(game, "native.camp.physical-presence")
    physical = provider() if provider is not None else None
    candidates = [
        cat
        for cat in owner.all_cats.values()
        if present(cat, party, group, game, owner, physical)
        and (
            event.patrol_id != "shunned_date_J4"
            or rank(cat) in ("warrior", "deputy", "leader")
        )
    ]
    if not candidates:
        return None
    witness = random.choice(candidates)
    partner = next(cat for cat in party if cat is not focal)
    event._ww_date_background = dict(
        world=game.clan,
        player=game.clan.your_cat,
        tick=dispatch.clock(game.clan).tick,
        party=party,
        group=group,
        witness=witness,
    )
    return {"p_l": focal, "y_c": focal, "r_c": partner, "r_c:0": witness}


def execute(patrol, game, owner, native, path):
    event = patrol.patrol_event
    saved = getattr(patrol, "_ww_date_background_result", None)
    if saved is not None:
        if (
            saved["event"] is not event
            or saved["path"] != path
            or saved["state"] != "done"
        ):
            raise ValueError(
                "This date was interrupted or its choice changed. Reload the last save."
            )
        return saved["result"]
    from .patrol_dispatch import clock

    lease = getattr(event, "_ww_date_background", None)
    provider = optional_callback(game, "native.camp.physical-presence")
    physical = provider() if provider is not None else None
    if (
        not authored(event)
        or lease is None
        or lease["world"] is not game.clan
        or lease["player"] is not game.clan.your_cat
        or lease["tick"] != clock(game.clan).tick
        or tuple(patrol.patrol_cats) != lease["party"]
        or any(
            current_group(cat, game.clan) != lease["group"] for cat in lease["party"]
        )
        or tuple(event.chosen_lifegen_cats) != (lease["witness"],)
        or not present(
            lease["witness"], lease["party"], lease["group"], game, owner, physical
        )
    ):
        raise ValueError(
            "The Clanmate in this date scene is no longer available. Choose a new outing."
        )
    receipt = dict(event=event, path=path, state="executing")
    patrol._ww_date_background_result = receipt
    try:
        result = native(path)
        receipt.update(state="done", result=result)
        return result
    except BaseException:
        receipt["state"] = "failed"
        raise

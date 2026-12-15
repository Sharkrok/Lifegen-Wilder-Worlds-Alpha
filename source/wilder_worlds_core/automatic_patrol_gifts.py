from copy import copy, deepcopy
from dataclasses import dataclass
from functools import wraps

from .close_gifts import close_ties


@dataclass(frozen=True)
class Gift:
    pairs: tuple
    ordinary: str
    npc: str = ""


GIFTS = {
    ("lifegen_app1", 3): Gift(
        (("p_l", "r_c:0"),),
        "You track r_c:0 through the territory, surprising {PRONOUN/r_c:0/object} with how quietly you can move. "
        "Each time {PRONOUN/r_c:0/subject} looks back, you're already following the next trail. "
        "You return to camp pleased with the lesson.",
    ),
    ("life_queenappmusical_PS1", 2): Gift(
        (("r_c:0", "p_l"),),
        "After all your hard work, the performance runs smoothly. r_c:0 approaches you, still beaming, "
        "and thanks you for helping with the play.",
    ),
    ("Life_alreadymates_date_H1", 1): Gift(
        (("p_l", "r_c"),),
        "r_c agrees to linger among the wildflowers. You settle beside {PRONOUN/r_c/object}, watching "
        "the seeds drift past as the light fades. Before returning to camp, you share an affectionate bunt of heads.",
        "p_l and r_c settle among the wildflowers, watching the seeds drift past as the light fades. "
        "Before returning to camp, the mates share an affectionate bunt of heads.",
    ),
    ("poly_date_SQ1", 3): Gift(
        (("r_c", "p_l"), ("r_c", "o_c1")),
        "You lead r_c and o_c1 closer to the waterfall, carefully leaping across the boulders until you "
        "reach its veil of mist. The three of you admire the sunlight sparkling through the spray before "
        "settling together to watch the water.",
    ),
    ("shunned_poly_date_J1", 0): Gift(
        (
            ("p_l", "r_c"),
            ("p_l", "o_c1"),
            ("r_c", "p_l"),
            ("r_c", "o_c1"),
            ("o_c1", "p_l"),
            ("o_c1", "r_c"),
        ),
        "To your delight, r_c and o_c1 agree to spend some time with you. You settle in the flower field "
        "just outside camp, talking and enjoying the warm afternoon together.",
    ),
}


def specification(outcome, patrol):
    event = patrol.patrol_event
    for (identifier, index), spec in GIFTS.items():
        if (
            event.patrol_id == identifier
            and len(event.success_outcomes) > index
            and event.success_outcomes[index] is outcome
        ):
            return spec
    return None


def participants(spec, patrol, selected, owner):
    party = patrol.patrol_cats
    leader, companion = patrol.patrol_leader, patrol.random_cat
    others = [cat for cat in party if cat is not leader and cat is not companion]
    roles = {
        "p_l": leader,
        "r_c": companion,
        "o_c1": others[0] if len(others) == 1 else None,
        **{f"r_c:{index}": cat for index, cat in enumerate(selected)},
    }
    involved = {role: roles.get(role) for pair in spec.pairs for role in pair}
    if any(
        cat is None
        or owner.all_cats.get(getattr(cat, "ID", None)) is not cat
        or cat.dead
        or cat.faded
        for cat in involved.values()
    ):
        return None
    if len({id(cat) for cat in involved.values()}) != len(involved) or any(
        not any(cat is member for member in party)
        for role, cat in involved.items()
        if not role.startswith("r_c:")
    ):
        return None
    return [(involved[giver], involved[recipient]) for giver, recipient in spec.pairs]


def adapt(outcome, patrol, owner, *, selected=None, preparing=False):
    spec = specification(outcome, patrol)
    if spec is None:
        return outcome
    selected = (
        getattr(patrol, "chosen_lifegen_cats", ()) if selected is None else selected
    )
    pairs = participants(spec, patrol, selected, owner)
    if pairs is None:
        if preparing:
            return outcome
        raise ValueError("The automatic gift needs its actual selected participants.")
    if all(close_ties(giver, recipient) for giver, recipient in pairs):
        return outcome
    ordinary = copy(outcome)
    ordinary._ww_automatic_gift_variant = True
    ordinary.text = (
        spec.npc
        if spec.npc and hasattr(patrol.patrol_event, "_ww_npc_patrol_scene")
        else spec.ordinary
    )
    ordinary.accessory = []
    ordinary.relationship_effects = deepcopy(outcome.relationship_effects)
    for block in ordinary.relationship_effects:
        if "log" in block:
            block["log"] = {
                key: "cat_from and cat_to enjoyed spending time together."
                for key in block["log"]
            }
    return ordinary


def install(owner, cats):
    if owner.__dict__.get("_ww_automatic_patrol_gifts", False):
        return
    native_prepare, native_execute = (
        owner.prepare_allowed_outcomes,
        owner.execute_outcome,
    )

    @wraps(native_prepare)
    def prepare(possible, patrol):
        return native_prepare(
            [adapt(value, patrol, cats, preparing=True) for value in possible], patrol
        )

    @wraps(native_execute)
    def execute(self, patrol, chosen_lifegen_cats=None):
        if specification(self, patrol) is None and not getattr(
            self, "_ww_automatic_gift_variant", False
        ):
            return native_execute(self, patrol, chosen_lifegen_cats or [])
        selected = (
            getattr(patrol, "chosen_lifegen_cats", ())
            if chosen_lifegen_cats is None
            else chosen_lifegen_cats
        )
        return native_execute(
            adapt(self, patrol, cats, selected=selected), patrol, list(selected)
        )

    owner.prepare_allowed_outcomes = staticmethod(prepare)
    owner.execute_outcome = execute
    owner._ww_automatic_patrol_gifts = True

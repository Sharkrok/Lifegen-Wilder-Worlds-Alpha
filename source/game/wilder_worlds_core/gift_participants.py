from copy import copy, deepcopy
from functools import wraps

from .close_gifts import close_ties
from .hearing_jurisdiction import current_group
from .sneaking import present

CEREMONY = "gen_misc_any_accessory4"
ORIGINAL = (
    "m_c is given acc_plural as a congratulations. r_c watches from the side "
    "with a jealous glint in {PRONOUN/r_c/poss} eyes."
)
NAMED = (
    "n_c:0 gives m_c acc_plural to congratulate {PRONOUN/m_c/object}. "
    "r_c watches from the side with a jealous glint in {PRONOUN/r_c/poss} eyes."
)
DONOR = "_ww_ceremony_gift_donor"
MEDICINE = "gen_med_romance_greenleaf2"
SHELLS = "bch_train_shellhunt1"
MED_GIFT = (
    "r_c disappears for a moment, only to return with a pretty flower in {PRONOUN/r_c/poss} jaws. "
    "p_l chuckles and reminds {PRONOUN/r_c/object} that it's not medicinal. r_c smiles, setting the flower down. "
    "Perhaps not, but {PRONOUN/r_c/subject} thought it would make a nice gift. p_l, charmed, "
    "carries the flower with {PRONOUN/p_l/object} for the rest of the patrol."
)
SHELL_GIFT = (
    "app1 finds a shell with a brilliant internal sheen. Picking it up, {PRONOUN/app1/subject} "
    "shyly {VERB/app1/present/presents} it to app2, wondering if app2 might like it for "
    "{PRONOUN/app2/poss} nest. Blushing to the tips of {PRONOUN/app2/poss} ears, app2 accepts {PRONOUN/app1/poss} gift."
)
SHELL_DECLINED = (
    "app1 tries to give app2 a shell, but {PRONOUN/app2/subject} {VERB/app2/do/does}n't want it. "
    "The crestfallen app1 keeps the shell and slinks off."
)
SHELL_DECLINED_LEGACY = (
    "app1 tries to give app2 a shell, but {PRONOUN/app2/subject} {VERB/app2/do/does}n't want it, "
    "and the crestfallen app1 slinks off."
)
MED_SEARCH = (
    "p_l and r_c search the greenleaf growth together, comparing the plants they find "
    "and chatting as they gather useful herbs. The shared work leaves them smiling."
)
SHELL_SEARCH = (
    "app1 and app2 explore the shore together, comparing the shells they find and "
    "laughing when a hermit crab scuttles past their paws. They head home in good spirits."
)
EMPTY_SHORE = (
    "app1 and app2 search along the shore, but the shells they find are cracked or dull. "
    "They return to camp empty-pawed."
)


def named(event):
    return event.event_id == CEREMONY


def candidates(event, recipient, witness, owner, game):
    if (
        not present(recipient, owner, game)
        or not present(witness, owner, game)
        or recipient is witness
        or event.text_template != ORIGINAL
        or not event.new_accessory
        or event.new_cat_attributes
        or event.injury
        or event.future_event
        or event.supplies
        or event.outsider
        or event.other_clan
        or event.new_gender
        or any((getattr(event, role) or {}).get("dies") for role in ("m_c", "r_c"))
    ):
        return []
    group = current_group(recipient, game.clan)
    if group != current_group(witness, game.clan):
        return []
    return [
        cat
        for cat in owner.all_cats.values()
        if cat is not recipient
        and cat is not witness
        and present(cat, owner, game)
        and current_group(cat, game.clan) == group
        and close_ties(cat, recipient)
    ]


def available(event, recipient, witness, owner, game):
    return not named(event) or bool(candidates(event, recipient, witness, owner, game))


def bind(event, owner, game, rng):
    possible = candidates(event, event.main_cat, event.random_cat, owner, game)
    if not possible:
        return False
    giver = rng.choice(possible)
    event.text = NAMED
    event.new_cats.append([giver])
    event.all_involved_cat_ids.append(giver.ID)
    setattr(event, DONOR, giver)
    return True


def relationships(event):
    if not named(event) or getattr(event, DONOR, None) is None:
        return []

    return [
        dict(
            cats_from=["n_c:0"],
            cats_to=["m_c"],
            mutual=True,
            values=["like"],
            amount=15,
            log=dict(
                cats_from="n_c:0 gave m_c a gift to celebrate {PRONOUN/m_c/poss} ceremony."
            ),
        )
    ]


def account_details(event):
    giver = getattr(event, DONOR, None)
    if not named(event) or giver is None:
        return {}
    return dict(
        giver=giver.ID, recipient=event.main_cat.ID, witness=event.random_cat.ID
    )


def install_short(owner, game, cats):
    if owner.__dict__.get("_ww_gift_participants", False):
        return
    native = owner.execute_event

    @wraps(native)
    def execute(self, *args, **kwargs):
        if not available(self, self.main_cat, self.random_cat, cats, game):
            return None
        return native(self, *args, **kwargs)

    owner.execute_event = execute
    owner._ww_gift_participants = True


def patrol_scene(outcome, patrol):
    identifier = patrol.patrol_event.patrol_id
    if identifier == MEDICINE and outcome.text == MED_GIFT:
        return "medicine"
    if identifier == SHELLS:
        if outcome.text == SHELL_GIFT:
            return "shell"
        if outcome.text in (SHELL_DECLINED, SHELL_DECLINED_LEGACY):
            return "declined"
    return None


def patrol_pair(scene, patrol, owner, game):
    if scene == "medicine":
        pair = (patrol.random_cat, patrol.patrol_leader)
    else:
        if len(patrol.patrol_apprentices) != 2:
            return None
        pair = tuple(patrol.patrol_apprentices)
    if (
        pair[0] is pair[1]
        or any(
            cat is None
            or owner.all_cats.get(cat.ID) is not cat
            or not any(cat is member for member in patrol.patrol_cats)
            or cat.dead
            or cat.faded
            for cat in pair
        )
        or current_group(pair[0], game.clan) != current_group(pair[1], game.clan)
    ):
        return None
    return pair


def patrol_outcome(outcome, patrol, owner, game):
    scene = patrol_scene(outcome, patrol)
    if scene is None:
        return outcome
    pair = patrol_pair(scene, patrol, owner, game)
    if pair is None:
        raise ValueError("The automatic gift participants no longer match this patrol.")
    if close_ties(*pair):
        return outcome

    result = copy(outcome)
    result.text = (
        MED_SEARCH
        if scene == "medicine"
        else SHELL_SEARCH
        if scene == "shell"
        else EMPTY_SHORE
    )
    result.accessory = []
    result.relationship_effects = (
        deepcopy(outcome.relationship_effects) if scene != "declined" else []
    )
    for block in result.relationship_effects:
        if "log" in block:
            block["log"] = {
                key: "cat_from and cat_to enjoyed working together on patrol."
                for key in block["log"]
            }
    return result


def install_outcome(owner, game, cats):
    if owner.__dict__.get("_ww_gift_participants", False):
        return
    native_prepare, native_execute = (
        owner.prepare_allowed_outcomes,
        owner.execute_outcome,
    )

    @wraps(native_prepare)
    def prepare(possible, patrol):
        return native_prepare(
            [patrol_outcome(value, patrol, cats, game) for value in possible], patrol
        )

    @wraps(native_execute)
    def execute(self, patrol, chosen_lifegen_cats=[]):
        return native_execute(
            patrol_outcome(self, patrol, cats, game), patrol, chosen_lifegen_cats
        )

    owner.prepare_allowed_outcomes = staticmethod(prepare)
    owner.execute_outcome = execute
    owner._ww_gift_participants = True

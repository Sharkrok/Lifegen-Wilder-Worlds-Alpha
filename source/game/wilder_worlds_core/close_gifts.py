from functools import wraps

from .affectionate_gifts import public_parents, public_grandparents

SHORT_SCENES = frozenset(
    (
        "fst_misc_ceremony_parent_child_acc1",
        "gen_misc_any_accessory2",
        "gen_misc_any_accessory5",
        "gen_misc_any_accessory7",
        "gen_misc_any_mateaccessory1",
        "gen_misc_any_mateaccessory2",
        "multi_misc_leaffall_mateaccessory1",
        "gen_misc_any_traitaccessorykit1",
        "gen_misc_any_accessorykitkit1",
        "gen_misc_any_accessoryapprenticekit1",
        "gen_misc_ceremony_any_medicinecatacc1",
        "gen_misc_ceremony_parent_child_acc1",
        "gen_misc_ceremony_parent_child_acc2",
        "gen_misc_ceremony_parent_child_acc3",
        "gen_misc_ceremony_parent_child_acc4",
        "gen_misc_ceremony_sibling_sibling_acc1",
        "gen_misc_ceremony_sibling_sibling_acc2",
        "gen_misc_ceremony_sibling_sibling_acc3",
        "gen_misc_ceremony_sibling_sibling_acc4",
        "gen_misc_ceremony_sibling_sibling_acc5",
        "gen_misc_ceremony_mentor_app_acc1",
        "gen_misc_ceremony_mentor_app_acc2",
        "gen_misc_ceremony_mentor_app_acc3",
        "multi_misc_any_patch_accessory",
        "multi_misc_mate_accessory_bud",
        "mtn_misc_any_patch_accessory",
    )
)
FEATHER = "gen_misc_any_accessoryapprenticekit1"
OLD_GREETING = "m_c is nearly blindsided by r_c"
GREETING = "m_c is eagerly greeted by r_c"


def known_family(first, second):

    a, b = public_parents(first), public_parents(second)
    if first.ID in b or second.ID in a or a & b:
        return True
    ga, gb = public_grandparents(first, a), public_grandparents(second, b)
    return bool(first.ID in gb or second.ID in ga or a & gb or b & ga or ga & gb)


def close_ties(first, second):
    if (
        first is None
        or second is None
        or first is second
        or first.dead
        or second.dead
        or first.faded
        or second.faded
    ):
        return False
    relations = (first.relationships.get(second.ID), second.relationships.get(first.ID))
    if any(relation is None for relation in relations):
        return False
    mates = second.ID in first.mate and first.ID in second.mate
    like, trust = (
        (50, 30) if mates else (70, 40) if known_family(first, second) else (80, 50)
    )
    return all(
        relation.like >= like and relation.trust >= trust for relation in relations
    )


def allowed(event, first, second):
    return event.event_id not in SHORT_SCENES or close_ties(first, second)


def install(owner, game, cats):
    if owner.__dict__.get("_ww_close_gifts", False):
        return
    native_init, native_execute = owner.__init__, owner.execute_event

    @wraps(native_init)
    def initialize(self, *args, **kwargs):
        native_init(self, *args, **kwargs)
        if self.event_id == "gen_misc_any_mateaccessory1":
            for field in ("text", "text_template"):
                value = getattr(self, field)
                setattr(self, field, value.replace("m_c gives r_c", "r_c gives m_c", 1))
        if self.event_id == FEATHER:
            for field in ("text", "text_template"):
                value = getattr(self, field)
                if value.startswith(OLD_GREETING):
                    setattr(self, field, GREETING + value[len(OLD_GREETING) :])

    @wraps(native_execute)
    def execute(self, *args, **kwargs):
        if self.event_id in SHORT_SCENES:
            from .hearing_jurisdiction import current_group
            from .sneaking import present

            first, second = self.main_cat, self.random_cat
            if (
                not present(first, cats, game)
                or not present(second, cats, game)
                or current_group(first, game.clan) != current_group(second, game.clan)
                or not close_ties(first, second)
            ):
                return None
        return native_execute(self, *args, **kwargs)

    owner.__init__, owner.execute_event = initialize, execute
    owner._ww_close_gifts = True

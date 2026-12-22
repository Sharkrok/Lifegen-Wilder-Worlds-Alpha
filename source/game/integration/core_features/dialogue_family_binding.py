
from contextvars import ContextVar
from functools import wraps


FAMILY_TAGS = frozenset({
    'parent/child', 'child/parent', 'birth parent/birth child', 'birth child/birth parent',
    'adoptive parent/adoptive child', 'adoptive child/adoptive parent',
    "sibling's mate/mate's sibling", "mate's sibling/sibling's mate", 'cousins',
    'adoptive siblings', "parent's sibling/sibling's kit", 'siblings', 'littermates',
    'grandparent/grandchild', 'grandchild/grandparent', 'half-siblings', 'related',
})
_STATE = ContextVar('ww_dialogue_public_family', default=None)


class FamilyState:
    def __init__(self):
        from scripts.cat.cats import Cat
        from scripts.game_structure import game
        from .family_visibility import display_edges, DisplayGraph
        from .journal import journal_path
        hidden = display_edges(Cat.all_cats)
        self.graph = DisplayGraph(Cat.all_cats, hidden, journal_path(game).parent) if hidden else None
        self.inheritances = {}

    def cat(self, cat):
        return self.graph.resolve(cat.ID) if self.graph is not None else cat

    def inheritance(self, cat):
        identifier = str(cat.ID)
        if identifier not in self.inheritances:
            if self.graph is not None:
                value = self.graph.inheritance(identifier)
            else:
                if not cat.inheritance:
                    cat.create_inheritance_new_cat()
                value = cat.inheritance
            self.inheritances[identifier] = value
        return self.inheritances[identifier]


def _nursery_litter(kit):
    if getattr(kit, "moons", 6) >= 6:
        return None
    history = getattr(getattr(kit, "history", None), "beginning", None)
    if not isinstance(history, dict):
        return None
    for key in ("ww_initial_family", "ww_found_parentage", "ww_litter_news"):
        row = history.get(key)
        if not isinstance(row, dict):
            continue
        members = row.get("members")
        if (isinstance(members, list) and kit.ID in members
                and all(isinstance(i, str) and i for i in members)):
            return frozenset(members)
    return None


def matches(tag, first, second):
    if tag not in FAMILY_TAGS:
        raise ValueError('Not a narrative family tag: ' + tag)
    holder = _STATE.get()
    try:
        if holder is None:
            state = FamilyState()
        else:
            if not holder:
                holder.append(FamilyState())
            state = holder[0]
        a, b = state.cat(first), state.cat(second)
        if a is None or b is None:
            return False
        aid, bid = str(first.ID), str(second.ID)
        def parents(cat):
            return {str(v) for v in (cat.parent1, cat.parent2) if v is not None}
        def adopted(cat):
            return {str(v) for v in cat.adoptive_parents if v is not None}
        if tag == 'parent/child':
            return aid in parents(b) | adopted(b)
        if tag == 'child/parent':
            return bid in parents(a) | adopted(a)
        if tag == 'birth parent/birth child':
            return aid in parents(b)
        if tag == 'birth child/birth parent':
            return bid in parents(a)
        if tag == 'adoptive parent/adoptive child':
            return aid in adopted(b)
        if tag == 'adoptive child/adoptive parent':
            return bid in adopted(a)
        if tag == 'half-siblings':
            return aid != bid and len(parents(a) & parents(b)) == 1
        if tag == "mate's sibling/sibling's mate":
            return aid in state.inheritance(second).get_siblings_mates()
        if tag == "sibling's mate/mate's sibling":
            return bid in state.inheritance(first).get_siblings_mates()
        if tag == 'adoptive siblings':
            return aid in state.inheritance(second).get_no_blood_siblings()
        if tag in ("siblings", "littermates") and aid != bid:
            left, right = _nursery_litter(first), _nursery_litter(second)
            if left is not None or right is not None:
                together = ((left is None or bid in left) and (right is None or aid in right)
                            and getattr(first, "moons", None) == getattr(second, "moons", None))
                if together or tag == "littermates":
                    return together
        inheritance = state.inheritance(first)
        fields = {'siblings': 'siblings', 'cousins': 'cousins',
                  "parent's sibling/sibling's kit": 'siblings_kits',
                  'grandparent/grandchild': 'grand_kits'}
        if tag in fields:
            return bid in getattr(inheritance, fields[tag])
        if tag == 'grandchild/grandparent':
            return aid in state.inheritance(second).grand_kits
        if tag == 'littermates':
            row = inheritance.siblings.get(bid)
            return bool(row and 'litter mates' in row['additional'])
        if tag == 'related':
            from scripts.clan_package.settings import get_clan_setting
            relatives = inheritance.all_but_cousins if get_clan_setting('first cousin mates') else inheritance.all_involved
            return bid in relatives
        raise AssertionError('Unhandled narrative family tag')
    except (OSError, ValueError, AttributeError, KeyError, TypeError):

        return False


_CANDIDATES = ContextVar('ww_candidate_families', default=None)


def event_candidates(validate):
    @wraps(validate)
    def shortlist(abbrev, cat_block, possible_cats, your_cat, the_cat):
        batch = _CANDIDATES.get()
        if batch is None or _STATE.get() is not batch[0] or len(possible_cats) < 2:
            return validate(abbrev, cat_block, possible_cats, your_cat, the_cat)

        # Most stories ask for a Clanmate or a personality. Anything more
        # specific can depend on the scene, including who knows a secret.
        spec = cat_block[abbrev]
        if spec and (len(spec) != 1 or not isinstance(spec.get("cluster"), list)
                     or not all(isinstance(tag, str) for tag in spec["cluster"])):
            return validate(abbrev, cat_block, possible_cats, your_cat, the_cat)

        _, pools, _ = batch
        roster = tuple(map(id, possible_cats))
        if roster not in pools:
            # Shunned cats roll their chance for each scene. Never reuse that roll.
            pools[roster] = None if any(cat.status.is_shunned() for cat in possible_cats) else {}
        choices = pools[roster]
        if choices is None:
            return validate(abbrev, cat_block, possible_cats, your_cat, the_cat)
        key = (abbrev, id(your_cat), id(the_cat), tuple(spec["cluster"]) if spec else None)
        if key not in choices:
            choices[key] = tuple(validate(abbrev, cat_block, possible_cats, your_cat, the_cat))
        # The caller removes cats as it assigns roles. Keep the original order
        # and a fresh list so each story still gets its own shuffle.
        return list(choices[key])

    @wraps(validate)
    def filtered(abbrev, cat_block, possible_cats, your_cat, the_cat):
        choices = shortlist(abbrev, cat_block, possible_cats, your_cat, the_cat)
        batch = _CANDIDATES.get()
        if (batch is None or _STATE.get() is not batch[0] or batch[2] is None
                or abbrev not in ("r_c:0", "r_c:1", "r_c:2")):
            return choices
        return [cat for cat in choices if batch[2](cat, abbrev)]

    return filtered


def event_selector(select):
    # Only the candidates for this one event draw share a family tree.
    # The next draw may follow a birth, adoption or a parentage reveal.
    families = []
    pools = {}

    @wraps(select)
    def select_cast(*args, visit_filter=None, **kwargs):
        token = _CANDIDATES.set((families, pools, visit_filter))
        try:
            return select(*args, **kwargs)
        finally:
            _CANDIDATES.reset(token)

    return select_cast


def install(module):
    if getattr(module, '_ww_public_dialogue_family', False):
        return
    module._ww_dialogue_family = matches
    native = module.choose_random_cats
    @wraps(native)
    def choose(*args, **kwargs):
        batch = _CANDIDATES.get() if _STATE.get() is None else None
        token = _STATE.set(batch[0] if batch is not None else [])
        try:
            return native(*args, **kwargs)
        finally:
            _STATE.reset(token)
    module.choose_random_cats = choose
    module._ww_public_dialogue_family = True

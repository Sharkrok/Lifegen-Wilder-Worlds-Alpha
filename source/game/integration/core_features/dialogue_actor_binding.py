"""Keep explicitly supplied actors stable through native eligibility filtering."""
from contextvars import ContextVar
from copy import deepcopy
from functools import wraps
from threading import RLock


_PINNED = ContextVar('ww_dialogue_pinned_actors', default=None)
SERIOUS='visible_serious_injury'


def serious_injury(cat):
    injuries=getattr(cat,'injuries',None)
    return isinstance(injuries,dict) and any(isinstance(row,dict) and row.get('severity') in ('major','severe')
        and row.get('revealed',True) is True for row in injuries.values())


def install(module):
    if getattr(module, '_ww_explicit_actor_binding', False):
        return
    native_choose = module.choose_random_cats
    native_validate = module._validate_cat
    native_check = module.__check_valid
    lock = RLock()

    def current(cat):
        identifier = getattr(cat, 'ID', None)
        return identifier is not None and module.Cat.all_cats.get(str(identifier)) is cat

    @wraps(native_validate)
    def validate(abbrev, block, possible, your_cat, the_cat):
        pinned = _PINNED.get() or {}
        if abbrev in pinned:
            chosen = pinned[abbrev]
            possible = [cat for cat in possible if cat is chosen]
        # Native rank, health, realm, group and standing predicates still run.
        result=native_validate(abbrev, block, possible, your_cat, the_cat)
        spec=block.get(abbrev,{})
        if SERIOUS not in spec:return result
        if spec[SERIOUS] is not True:return []
        return [cat for cat in result if serious_injury(cat)]

    @wraps(native_check)
    def valid(to_abbrev, to_cat, from_abbrev, from_cat, selected, your_cat, the_cat, cat_dict):
        for alias, cat in ((to_abbrev, to_cat), (from_abbrev, from_cat)):
            if alias in cat_dict and (cat_dict[alias] is not cat or not current(cat)):
                return False
        # Native previously refused every supplied alias, even the same actor.
        # Remove only these validated pins from that blanket refusal; keep all
        # other uniqueness and player/target checks in the native predicate.
        remaining = {key: value for key, value in cat_dict.items() if key not in (to_abbrev, from_abbrev)}
        return native_check(to_abbrev, to_cat, from_abbrev, from_cat, selected, your_cat, the_cat, remaining)

    @wraps(native_choose)
    def choose(cats_block=None, rel_block=None, your_cat=None, the_cat=None, cat_dict=None, key=''):
        pinned = dict(cat_dict or {})
        if any(not current(cat) for cat in pinned.values()):
            return {}
        if ('y_c' in pinned and pinned['y_c'] is not your_cat
                or 't_c' in pinned and pinned['t_c'] is not the_cat):
            return {}
        # The pinned native selector uses a module-global scratch table. Give
        # each call its own table and restore it for nested callers; serialize
        # access so UI and event generation cannot share partially filled pools.
        with lock:
            previous = module.possible_cats_dict
            module.possible_cats_dict = {}
            token = _PINNED.set(pinned)
            try:
                result = native_choose(deepcopy(cats_block or {}), deepcopy(rel_block or []),
                                       your_cat, the_cat, pinned, key)
                if not result or any(alias in result and result[alias] is not cat for alias, cat in pinned.items()):
                    return {}
                return {**pinned, **result}
            finally:
                _PINNED.reset(token)
                module.possible_cats_dict = previous

    module._validate_cat, module.__check_valid, module.choose_random_cats = validate, valid, choose
    module._ww_explicit_actor_binding = True

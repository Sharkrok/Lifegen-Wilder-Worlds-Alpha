"""Isolate native record projections, RNG and family caches for reviewed changes."""
from contextlib import contextmanager
from copy import copy,deepcopy
import random,sys,threading
from .legacy_weekly_boundary import locked
_lock=threading.RLock()
_active=False

@contextmanager
def native_random(seed):
    """Route only native cat-generation modules to a private generator."""
    rng=random.Random(seed);changed=[]
    methods={id(getattr(random,name)):getattr(rng,name) for name in
        ('random','randint','randrange','choice','choices','sample','shuffle','uniform','getrandbits')}
    try:
        for name in ('cats','pelts','names','skills','personality','status'):
            module=sys.modules.get('scripts.cat.'+name)
            if module is None:continue
            for key,value in list(vars(module).items()):
                replacement=rng if value is random else methods.get(id(value))
                if replacement is not None:
                    changed.append((module,key,value));setattr(module,key,replacement)
        yield
    finally:
        for module,key,value in reversed(changed):setattr(module,key,value)


@contextmanager
def isolated_generation(parents,seed):
    global _active
    from scripts.cat.cats import Cat
    from scripts.cat.names import names as native_names
    from scripts.game_structure import game
    if threading.current_thread() is not threading.main_thread():
        raise ValueError('Native record projections must run on the game UI thread.')
    names=('all_cats','outside_cats','all_cats_list','ordered_cat_list','_living_clan_cache','_living_clan_cache_len','disable_random','id_iter')
    with locked(game),_lock:
        if _active:raise ValueError('Another native record projection is already running.')
        _active=True
        saved={name:getattr(Cat,name) for name in names};clan=game.clan
        prefix_history=native_names.prefix_history
        try:
            Cat.all_cats=dict(saved['all_cats']);Cat.outside_cats=dict(saved['outside_cats'])
            Cat.all_cats_list=list(saved['all_cats_list']);Cat.ordered_cat_list=list(saved['ordered_cat_list'])
            Cat._living_clan_cache=None;Cat._living_clan_cache_len=-1
            Cat.id_iter=copy(saved['id_iter'])
            native_names.prefix_history=list(prefix_history)
            # Native coat inheritance reads the parent pelt. Isolate that input.
            for identifier in parents:
                parent=copy(Cat.all_cats[identifier]);parent.pelt=deepcopy(parent.pelt);parent.status=deepcopy(parent.status)
                Cat.all_cats[identifier]=parent
            game.clan=copy(clan)
            game.clan.clan_cats=list(clan.clan_cats)
            with native_random(seed):yield
        finally:
            game.clan=clan
            native_names.prefix_history=prefix_history
            for name,value in saved.items():setattr(Cat,name,value)
            _active=False


def cache_data(caches):
    return {i: {k: deepcopy(v) for k, v in vars(h).items() if k != 'cat'} for i, h in caches.items()}


def clone_actor(cat):
    result = copy(cat)
    for name, value in vars(cat).items():
        if name != 'relationships' and isinstance(value, (list, dict, set)):
            setattr(result, name, deepcopy(value))
    result.pelt = deepcopy(cat.pelt)
    result.personality = deepcopy(cat.personality)
    result.skills = deepcopy(cat.skills)
    result.status = deepcopy(cat.status)
    result.name = copy(cat.name)
    result.name.cat = result
    result._history = copy(cat.history)
    for name, value in vars(cat.history).items():
        if name != 'cat':
            setattr(result._history, name, deepcopy(value))
    result._history.cat = result
    result.relationships = {}
    result.inheritance = None
    return result


def install_caches(plan, registry):
    from scripts.cat_relations.inheritance import Inheritance
    current = Inheritance.all_inheritances
    result = dict(current)
    memo = {id(cache.cat): registry[i] for i, cache in plan.inheritances.items() if i in registry}
    for identifier, cache in plan.inheritances.items():
        if identifier not in registry:
            continue
        duplicate = copy(cache)
        duplicate.cat = registry[identifier]
        for name, value in vars(cache).items():
            if name != 'cat':
                setattr(duplicate, name, deepcopy(value, memo))
        result[identifier] = duplicate
    Inheritance.all_inheritances = result
    for identifier, cat in registry.items():
        cat.inheritance = result.get(identifier)


def identifier(value):return str(getattr(value,'ID',value)) if value is not None else None


def offices(game):
    clan=game.clan
    return dict(leader=identifier(clan.leader),deputy=identifier(clan.deputy),medicine_cat=identifier(clan.medicine_cat),
        leader_lives=clan.leader_lives,med_cat_list=list(clan.med_cat_list),med_cat_number=clan.med_cat_number,
        just_died=[identifier(v) for v in game.just_died],to_grieve=[identifier(v) for v in game.dead_cats_to_grieve])



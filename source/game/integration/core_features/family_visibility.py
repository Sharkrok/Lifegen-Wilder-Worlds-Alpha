from wilder_worlds_core.parentage_visibility import public_blood as _ww_public_blood, display_blood as _ww_display_blood, blood_ids as _ww_blood_ids, projection_masks as _ww_projection_masks

import json
from copy import deepcopy
from types import SimpleNamespace

def hidden_edges(cats, births=()):
    hidden = {row.kit for row in births}
    for identifier, cat in cats.items():
        try:
            history = getattr(cat, '_history', None)
            if history is None:
                history = getattr(cat, 'history', None)
            beginning = getattr(history, 'beginning', None) or {}
            if not isinstance(beginning, dict):
                raise ValueError('Malformed family history')
        except (OSError, ValueError, TypeError, AttributeError):
            hidden.add(str(identifier))
            continue
        if 'brook_secret_birth' in beginning:
            hidden.add(str(identifier))
    return _ww_projection_masks(hidden, cats.values())

def blood_parents(cat, hidden):
    return () if str(cat.ID) in hidden else _ww_public_blood(cat)

def display_edges(cats):
    from scripts.game_structure import game
    from .family_records import private_births, save_root
    births, uncertain = private_births(game)
    masks = hidden_edges(cats, births)
    hidden = set(masks)
    partial = masks.partial
    if uncertain:
        hidden.update((str(key) for key in cats))
    root = save_root(game)
    for faded in (root / 'faded_cats').glob('*.json'):
        key = faded.stem
        if not key.isdecimal():
            continue
        if uncertain:
            hidden.add(key)
        history = root / 'history' / (key + '_history.json')
        if not history.exists():
            continue
        try:
            data = json.loads(history.read_text(encoding='utf-8-sig'))
            beginning = data.get('beginning') or {}
            if not isinstance(beginning, dict):
                raise ValueError('Malformed faded family history')
            partial = partial or set(_ww_blood_ids(data.get('parent1'), data.get('parent2'), beginning)) != {value for value in (data.get('parent1'), data.get('parent2')) if value is not None}
            if uncertain or 'brook_secret_birth' in beginning:
                hidden.add(key)
        except (OSError, ValueError, TypeError, AttributeError):
            hidden.add(key)
    return _ww_projection_masks(hidden, cats.values(), partial=partial)

def faded_source(key, data):

    from scripts.cat.status import Status
    from scripts.cat.names import Name
    from scripts.cat.cats import Cat
    from scripts.cat.enums import CatAge, CatRank, CatStanding
    raw = data.get('status')
    if isinstance(raw, dict) and raw.get('group_history'):
        status = Status.__new__(Status)
        status.group_history = deepcopy(raw['group_history'])
        status.standing_history = deepcopy(raw.get('standing_history', []))
        for entry in status.group_history:
            status._convert_old_group_saves(entry)
            entry['rank'] = CatRank(entry['rank'])
        for entry in status.standing_history:
            status._convert_old_group_saves(entry)
            entry['standing'] = [item if isinstance(item, list) else CatStanding(item) for item in entry['standing']]
        if data.get('df'):
            status.send_to_afterlife(target_ID='3')
        status.change_current_moons_as(data.get('dead_for', 1))
    else:
        rank = raw if isinstance(raw, str) else 'warrior'
        rank = 'warrior' if rank.casefold() in ('lost', 'exiled', 'former clancat') else rank
        status = SimpleNamespace(rank=CatRank(rank), is_former_clancat=False, is_lost=lambda group: False)
    moons = data.get('moons', 0)
    age = CatAge.SENIOR if moons > 300 else CatAge.NEWBORN if moons == 0 else next((stage for stage, bounds in Cat.age_moons.items() if bounds[0] <= moons <= bounds[1]), None)
    dead_for = sum((entry.get('moons_as', 0) for entry in status.group_history if entry.get('group') in ('2', '3', '4'))) if hasattr(status, 'group_history') else data.get('dead_for', 1)
    source = SimpleNamespace(ID=key, status=status, age=age, parent1=data.get('parent1'), parent2=data.get('parent2'), adoptive_parents=data.get('adoptive_parents', []), faded_offspring=data.get('faded_offspring', []), mate=[], previous_mates=[], moons=moons, dead_for=dead_for, faded=True, dead=True)
    name = Name.__new__(Name)
    name.cat, name.prefix, name.suffix, name.specsuffix_hidden = (source, data['name_prefix'], data['name_suffix'], False)
    source.name = name
    return source

class DisplayCat:

    def __init__(self, source, graph, hidden):
        self.source, self.graph = (source, graph)
        self.parent1 = None if source.parent1 not in _ww_display_blood(source, masked=str(source.ID) in hidden) else source.parent1
        self.parent2 = None if source.parent2 not in _ww_display_blood(source, masked=str(source.ID) in hidden) else source.parent2
        self.adoptive_parents = list(source.adoptive_parents)
        self.mate = list(getattr(source, 'mate', ()))
        self.previous_mates = list(getattr(source, 'previous_mates', ()))
        self.faded_offspring = list(getattr(source, 'faded_offspring', ()))

    @property
    def all_cats(self):
        return self.graph.cats

    def fetch_cat(self, identifier):
        return self.graph.resolve(identifier)

    def __getattr__(self, name):
        return getattr(self.source, name)

class DisplayGraph:

    def __init__(self, cats, hidden, root=None):
        self.hidden, self.root, self.faded = (hidden, root, {})
        self.cats = {str(identifier): DisplayCat(cat, self, hidden) for identifier, cat in cats.items()}

    def resolve(self, identifier):
        key = str(identifier)
        if key in self.cats:
            return self.cats[key]
        if key in self.faded:
            return self.faded[key]
        self.faded[key] = None
        if self.root is None or not key.isdecimal():
            return None
        try:
            data = json.loads((self.root / 'faded_cats' / (key + '.json')).read_text(encoding='utf-8-sig'))
            source = faded_source(key, data)
            history_path = self.root / 'history' / (key + '_history.json')
            hidden = self.hidden
            if history_path.exists():
                try:
                    history = json.loads(history_path.read_text(encoding='utf-8-sig'))
                    source._history = SimpleNamespace(beginning=history.get('beginning'))
                except (OSError, ValueError, TypeError, AttributeError):
                    hidden = hidden | {key}
            hidden = hidden | hidden_edges({key: source})
            self.faded[key] = DisplayCat(source, self, hidden)
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            pass
        return self.faded[key]

    def inheritance(self, identifier):
        from scripts.cat_relations.inheritance import Inheritance
        uncertain = bool(self.hidden)

        class DisplayInheritance(Inheritance):
            all_inheritances = {}
            _ww_hidden_ancestry = uncertain
        root = self.resolve(identifier)
        if root is None:
            raise ValueError('Family record unavailable')
        return DisplayInheritance(root)

def family_inheritance(cat):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    from .family_records import save_root
    from wilder_worlds_core.relationship_knowledge import family_mate_changes
    hidden = display_edges(Cat.all_cats)
    changes = family_mate_changes(game, Cat)
    if not hidden and (not changes):
        if not cat.inheritance:
            cat.create_inheritance_new_cat()
        known = set(cat.inheritance.get_children()).intersection(Cat.all_cats)
        current = {key for key, child in Cat.all_cats.items() if cat.ID in (child.parent1, child.parent2) or cat.ID in child.adoptive_parents}
        if known == current:
            return cat.inheritance
    graph = DisplayGraph(Cat.all_cats, hidden, save_root(game))
    for identifier, mates in changes.items():
        node = graph.cats[str(identifier)]
        node.mate, node.previous_mates = mates
    return graph.inheritance(cat.ID)

def public_parents(cat):
    from scripts.cat.cats import Cat
    if not display_edges(Cat.all_cats):
        return tuple(cat.get_parents())
    return tuple(family_inheritance(cat).parents)

def display_blood_parents(cat, hidden):
    return _ww_display_blood(cat, masked=str(cat.ID) in hidden)

def display_parents(cat):
    from scripts.cat.cats import Cat
    hidden = display_edges(Cat.all_cats)
    return tuple(dict.fromkeys((*display_blood_parents(cat, hidden), *cat.adoptive_parents)))

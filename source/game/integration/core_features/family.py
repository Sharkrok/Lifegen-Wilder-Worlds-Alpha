"""Explicit family records without invoking lazy inheritance/save loaders."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Relative:
    cat_id: str
    name: str
    available: bool
    generation: int = 0
    reference_only: bool = False


def historical_reference_names(record):
    """Existing named/unnamed genealogy, without bodies or life-status guesses."""
    if not isinstance(record,dict) or record.get('cast_mode')!='canonical':return {}
    population=record.get('population',{});reproduction=record.get('reproduction',{})
    if not isinstance(population,dict) or not isinstance(reproduction,dict):return {}
    archive=population.get('ancestry',{});actors=reproduction.get('actors',{})
    if not isinstance(archive,dict) or not isinstance(actors,dict):return {}
    names={}
    for ident in archive.values():
        if not isinstance(ident,str):continue
        actor=actors.get(ident,{})
        if (not isinstance(actor,dict) or actor.get('ancestry_only') is not True
                or actor.get('present') is not False or actor.get('spirit_active') is not False):continue
        name=actor.get('name')
        if actor.get('name_known') is True and isinstance(name,str) and name.strip():names[ident]=name
        elif actor.get('name_known') is False:names[ident]='Unknown relative'
    return names


def relative(identifier, cats, generation=0, references=None):
    key = str(identifier)
    cat = cats.get(key)
    available = cat is not None and not getattr(cat, 'faded', False)
    reference=cat is None and references is not None and key in references
    name=str(cat.name) if cat is not None else references[key] if reference else f'Unrecorded cat #{key}'
    return Relative(key,name,available,generation,reference)


def ancestors(cat, cats, generations=5, hidden=None, references=None):
    """Breadth-first ancestry with path-local cycle guards.

    Repeated relatives appear once per generation, including legitimate shared
    ancestry at different depths. Missing records retain their ID and depth.
    """
    if not 0 <= generations <= 5:
        raise ValueError('Ancestry supports zero through five generations')
    from .family_visibility import hidden_edges, blood_parents
    hidden = hidden_edges(cats) if hidden is None else hidden
    queue = [(cat, 0, frozenset({str(cat.ID)}))]
    rows, seen_rows = [], set()
    for node, depth, trail in queue:
        if depth >= generations:
            continue
        for identifier in blood_parents(node, hidden):
            if identifier is None:
                continue
            key = str(identifier)
            if key in trail:
                continue
            generation = depth + 1
            if (key, generation) not in seen_rows:
                rows.append(relative(key, cats, generation,references))
                seen_rows.add((key, generation))
            parent = cats.get(key)
            if parent is not None:
                queue.append((parent, generation, trail | {key}))
    return tuple(rows)


def family_groups(cat, cats, hidden=None, references=None):
    def records(ids):
        return tuple(relative(key, cats,references=references) for key in dict.fromkeys(str(x) for x in ids
                     if x is not None and str(x) != str(cat.ID)))
    mentors = ([cat.mentor] if cat.mentor is not None else []) + list(cat.former_mentor)
    return {
        'Ancestors': ancestors(cat, cats, hidden=hidden,references=references),
        'Adoptive parents': records(cat.adoptive_parents),
        'Adopted kits': records(other.ID for other in cats.values()
                                if str(cat.ID) in {str(x) for x in other.adoptive_parents}),
        'Former mates': records(cat.previous_mates),
        'Mentors': records(mentors),
    }

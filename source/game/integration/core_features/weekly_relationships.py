
from collections import defaultdict
from itertools import chain, combinations
from types import SimpleNamespace

from wilder_worlds_core.affectionate_gifts import public_parents

from .interaction_repair import saved_relation
from .relationship_graph import materialize
from .relationship_persistence import recover_retained


def maintain(registry):
    living = {identifier: cat for identifier, cat in registry.items()
              if not cat.dead and not cat.faded and cat.moons >= 0}
    groups = defaultdict(list)
    children_by_parent = defaultdict(list)
    mentor_students = defaultdict(list)
    missing_mentors = []
    displaced = []
    retained = {}
    parents = {}
    pairs = set()
    for identifier, cat in living.items():
        if group_id := cat.status.group_ID:
            groups[group_id].append(identifier)
        parents[identifier] = {parent for parent in (cat.parent1, cat.parent2, *cat.adoptive_parents) if parent}
        visible_parents = public_parents(cat)
        for parent in visible_parents:
            children_by_parent[parent].append(identifier)
        retained[identifier] = {row['cat_to_id']: row for row in getattr(cat, '_ww_retained_relationships', ())}
        mentor = registry.get(cat.mentor)
        if (mentor is not None and mentor.ID in living and mentor is not cat and not cat.status.is_outsider
                and not cat.status.is_shunned(cat.status.group_ID) and cat.is_valid_mentor(mentor)):
            mentor_students[mentor.ID].append(identifier)
        elif mentor is not None and mentor.status.group_ID != cat.status.group_ID and not mentor.faded:
            displaced.append(cat)
        elif mentor is not None:

            if cat.moons > 6 and mentor is not cat and not mentor.faded:
                cat.former_mentor = list(dict.fromkeys([*cat.former_mentor, mentor.ID]))
                mentor.former_apprentices = list(dict.fromkeys([*mentor.former_apprentices, identifier]))
            cat.mentor = None
        elif cat.mentor:
            missing_mentors.append(cat)
        neighbors = set(cat.relationships) | retained[identifier].keys() | visible_parents | set(cat.mate)
        pairs.update(tuple(sorted((identifier, other))) for other in neighbors
                     if other != identifier and other in living)
    for identifiers in chain(groups.values(), children_by_parent.values()):
        pairs.update(tuple(sorted(pair)) for pair in combinations(identifiers, 2))

    changed_mates = []
    for identifier, cat in living.items():
        students = mentor_students[identifier]
        roster = [student for student in dict.fromkeys(cat.apprentice) if student in students]
        roster.extend(student for student in students if student not in roster)
        if roster != cat.apprentice:
            cat.apprentice = roster
        mates = [other for other in dict.fromkeys(cat.mate) if other != identifier
                 and (other not in living or identifier in living[other].mate)]
        if mates != cat.mate:
            cat.mate = mates
            changed_mates.append(cat)

    # Rebuild rosters first so the normal assignment path sees free teachers
    # and can distinguish real transfers from stale cross-Clan links.
    for cat in displaced:
        cat.update_mentor()

    if missing_mentors:
        from scripts.cat.save_load import get_faded_ids

        archived = set(get_faded_ids())
        for cat in missing_mentors:
            previous = cat.mentor
            cat.mentor = None
            cat.patrol_with_mentor = 0
            if previous in archived:
                if cat.moons > 6 and previous not in cat.former_mentor:
                    cat.former_mentor.append(previous)
            else:

                cat.update_mentor()

    new = defaultdict(dict)
    restored = defaultdict(dict)
    valid_pairs = []
    for first, second in sorted(pairs):
        a, b = living[first], living[second]
        mates = second in a.mate and first in b.mate
        family = second in parents[first] or first in parents[second] or bool(parents[first] & parents[second])
        directions = []
        for actor, other in ((a, b), (b, a)):
            existing = actor.relationships.get(other.ID)
            stored = retained[actor.ID].get(other.ID)
            if existing is not None and (existing.cat_from.ID != actor.ID or existing.cat_to.ID != other.ID):
                break
            try:
                if stored is not None:
                    row, extra = recover_retained(actor, other.ID, stored,
                                                  existing.to_dict() if existing is not None else None)
                else:
                    row = saved_relation({}, actor.ID, other.ID) if existing is None else None
                    extra = None
            except (TypeError, ValueError):
                break
            if row is not None:
                row.update(mates=mates, family=family or row['family'] or bool(existing and existing.family))
            directions.append((actor.ID, other.ID, row, extra))
        if len(directions) != 2:
            continue
        valid_pairs.append((first, second, mates, family))
        for actor, other, row, extra in directions:
            if row is not None:
                new[actor][other] = row
            if extra is not None:
                restored[actor][other] = extra

    additions = materialize(SimpleNamespace(relationships=new), living)
    for identifier, rows in additions.items():
        living[identifier].relationships.update(rows)
    for identifier, rows in restored.items():
        cat = living[identifier]
        unknown = getattr(cat, '_ww_relationship_unknown_fields', {}).copy()
        for other, extra in rows.items():
            if extra:
                unknown[other] = extra
        cat._ww_relationship_unknown_fields = unknown
        cat._ww_retained_relationships = [row for row in cat._ww_retained_relationships
                                          if row['cat_to_id'] not in rows]
    for first, second, mates, family in valid_pairs:
        a, b = living[first], living[second]
        direct, reverse = a.relationships[second], b.relationships[first]


        direct.cat_from, direct.cat_to = a, b
        reverse.cat_from, reverse.cat_to = b, a
        direct.opposite_relationship, reverse.opposite_relationship = reverse, direct
        for relation in (direct, reverse):
            relation.mate = mates
            stored = retained[relation.cat_from.ID].get(relation.cat_to.ID, {})
            relation.family = family or relation.family or bool(stored.get('family'))
    for cat in changed_mates:
        if cat.inheritance is not None:
            cat.inheritance.update_inheritance()
            cat.inheritance.update_all_related_inheritance()

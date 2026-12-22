from html import escape

from .clan_relations import FOUNDING_GROUP
from .hearing_jurisdiction import current_group, member
from .services import history_beginning


def joined_names(names):
    if len(names) < 2:
        return "".join(names)
    if len(names) == 2:
        return " and ".join(names)
    return ", ".join(names[:-1]) + ", and " + names[-1]


def record(
    kits, kind, moon, *, carers=(), parents=(), unexplained=False, arrival_origin=None
):
    members = [str(kit.ID) for kit in kits]
    if not members:
        return
    for kit in kits:
        row = {
            "kind": kind,
            "moon": moon,
            "members": members.copy(),
            "carers": [str(cat.ID) for cat in carers],
            "parents": [str(cat.ID) for cat in parents],
        }
        if unexplained:
            row["unexplained"] = True
        if arrival_origin is not None:
            row["arrival_origin"] = str(arrival_origin)
        history_beginning(kit)["ww_litter_news"] = row


def record_birth(kits, mother, other, moon):
    parents = []
    if not mother.status.is_outsider:
        parents.append(mother)
        if (
            other is not None
            and other.status.group_ID == mother.status.group_ID
            and (other.ID in mother.mate or not mother.mate and not other.mate)
        ):
            parents.append(other)
    if kits:
        from .conception_sources import BIRTH, valid_birth

        birth = (kits[0].history.beginning or {}).get(BIRTH)
        if valid_birth(birth):
            allowed = set(birth["public"])
            parents = [
                cat for cat in (mother, other) if cat is not None and cat.ID in allowed
            ]
        from .found_parentage import row_for

        initial = row_for(kits[0])
        if initial is not None:
            parents = [
                cat
                for cat in (mother, other)
                if cat is not None and cat.ID in initial["public"]
            ]
    record(kits, "birth" if parents else "arrival", moon, parents=parents)


def record_player_birth(kits, kind, first, second, adoptive_ids, owner, moon):

    for kit in kits:
        history_beginning(kit)["ww_player_birth_source"] = dict(schema=1, kind=kind)
    if kind in ("birth_one_adoptive_parent", "birth_two_adoptive_parents"):
        carers = tuple(
            owner.all_cats[identifier]
            for identifier in adoptive_ids
            if identifier in owner.all_cats
        )
        record(kits, "adoption", moon, carers=carers)
    elif kind in ("birth_no_parents", "birth_alone"):
        record(kits, "arrival", moon, unexplained=True)
    else:
        record_birth(kits, first, second, moon)


def named_event(text, kits):
    names = joined_names([escape(str(kit.name)) for kit in kits])
    return (
        text + " Their " + ("names are " if len(kits) > 1 else "name is ") + names + "."
        if names
        else text
    )


def receiving_group(cat, world):
    group = current_group(cat, world)
    if group not in (None, FOUNDING_GROUP) and group == current_group(
        world.your_cat, world
    ):
        return group
    return None


def receiving_pair(first, second, world):
    return member(second, receiving_group(first, world))


def clan_members(registry, group):
    return [cat for cat in registry.values() if member(cat, group)]

from contextvars import ContextVar
from contextlib import contextmanager
from copy import deepcopy
from functools import wraps
import random

from . import social_news as news
from .clan_relations import groups
from .hearing_jurisdiction import current_group, member
from .services import history_beginning, optional_callback

KEY = "ww_starting_family"
WORLD = "ww_starting_households"
ROOT = "ww_archival_family_root"
ACTIVE = ContextVar("ww_starting_household_generation", default=None)
MIN_PARENT = 24
OWN_ORIGINS = frozenset(
    ("clanborn", "clan_founder", "outsider_roots1", "outsider_roots2")
)
OTHER_SOURCES = frozenset(
    ("ww_initial_family", "ww_birth_origin", "ww_found_parentage")
)


def identifiers(value):
    return (
        isinstance(value, list)
        and all(isinstance(i, str) and i for i in value)
        and len(value) == len(set(value))
    )


def valid(row):
    if (
        not isinstance(row, dict)
        or set(row)
        != {
            "schema",
            "world",
            "created",
            "subject",
            "parents",
            "public",
            "knowers",
            "names",
            "age_moons",
            "birth_group",
            "backstory",
            "dead_at_start",
            "self_known",
            "source",
            "seal",
        }
        or type(row["schema"]) is not int
        or row["schema"] != 1
        or row["source"] != "native_starting_household"
        or not isinstance(row["world"], str)
        or not row["world"]
        or type(row["created"]) is not int
        or row["created"] < 0
        or type(row["age_moons"]) is not int
        or row["age_moons"] < 0
        or not isinstance(row["subject"], str)
        or not row["subject"]
        or row["birth_group"] is not None
        and (not isinstance(row["birth_group"], str) or not row["birth_group"])
        or not isinstance(row["backstory"], str)
        or not row["backstory"]
        or not isinstance(row["names"], dict)
    ):
        return False
    if any(
        not identifiers(row[key])
        for key in ("parents", "public", "knowers", "dead_at_start", "self_known")
    ):
        return False
    return (
        len(row["parents"]) == 2
        and row["subject"] not in row["parents"]
        and set(row["public"]) <= set(row["parents"])
        and set(row["names"]) == {row["subject"], *row["parents"]}
        and set(row["dead_at_start"]) <= set(row["parents"])
        and set(row["self_known"]) <= set(row["parents"])
        and set(row["parents"]) <= set(row["knowers"])
        and all(isinstance(value, str) and value for value in row["names"].values())
        and row["seal"]
        == news.seal({key: value for key, value in row.items() if key != "seal"})
    )


def read(cat):
    value = (news.history(cat) or {}).get(KEY)
    if value is None:
        return None
    if (
        not valid(value)
        or value["subject"] != cat.ID
        or value["parents"] != [cat.parent1, cat.parent2]
    ):
        raise ValueError(
            "The starting family record needs review; its original data has been preserved."
        )
    return value


def ancestry(cat, owner):
    seen = set()
    queue = [cat]
    for child in queue:
        for identifier in (child.parent1, child.parent2):
            if identifier is None or identifier in seen:
                continue
            if identifier == cat.ID:
                raise ValueError("The starting ancestry contains a cycle.")
            parent = owner.all_cats.get(identifier)
            if parent is None or parent.faded:
                raise ValueError("A starting parent is unavailable.")
            seen.add(identifier)
            queue.append(parent)
    return seen


def archival_ancestor(cat):
    history = getattr(cat, "history", None)
    beginning = getattr(history, "beginning", None)
    record = beginning.get(ROOT) if isinstance(beginning, dict) else None
    return (
        isinstance(record, dict)
        and record.get("boundary") == "ancestral_generation_before_starting_roster"
        and type(record.get("dead_before_start")) is int
        and record["dead_before_start"] > 0
    )


def family_tree_only(cat, player):
    """Keep generated family roots out of rosters until they have an afterlife story."""
    if cat is player or str(cat.status.group_ID) not in {"2", "3", "4"} or not archival_ancestor(cat):
        return False
    history = getattr(cat.status, "group_history", ()) or ()
    return not any(str(entry.get("group")) in {"2", "3", "4"}
                   for entry in history[:-1] if isinstance(entry, dict))


def age_at_start(cat):
    return cat.moons + (cat.dead_for if cat.dead else 0)


def parent_eligible(parent, child):
    return (
        parent is not None
        and not parent.faded
        and not getattr(parent, "example", False)
        and parent.ID != child.ID
        and parent.ID not in child.adoptive_parents
        and age_at_start(parent) - child.moons >= MIN_PARENT
        and (not parent.dead or parent.dead_for <= child.moons)
        and not parent.status.rank.is_any_apprentice_rank()
    )


def safe_pair(child, parents, owner, *, existing=False):
    if (
        len(parents) != 2
        or parents[0] is parents[1]
        or any(not parent_eligible(parent, child) for parent in parents)
    ):
        return False
    if not existing and parents[0].gender == parents[1].gender:
        return False
    branches = [{parent.ID} | ancestry(parent, owner) for parent in parents]
    if branches[0] & branches[1]:
        return False
    relatives = branches[0] | branches[1]
    for identifier in child.mate:
        mate = owner.all_cats.get(identifier)
        if mate is not None and ({mate.ID} | ancestry(mate, owner)) & relatives:
            return False
    return True


def household(child, owner, game):

    group = current_group(child, game.clan)
    if child.backstory == "abandoned3":
        foreign = [
            identifier for identifier in groups(game.clan) if identifier != group
        ]
        prior = [
            entry["group"]
            for entry in child.status.group_history
            if entry["group"] in foreign
        ]
        if prior:
            return prior[0]
        if not foreign:
            raise ValueError("A foreign-born starting cat needs an actual other Clan.")
        return random.Random(str(game.clan.name) + "|birthplace|" + child.ID).choice(
            sorted(foreign)
        )
    if child.backstory == "outsider_roots2":
        return None
    if group == "1" and game.clan.clan_age == "new":
        return None
    if child.backstory not in OWN_ORIGINS:
        return None
    return group


def outside_home(child, game):
    from scripts.cat.enums import CatGroup

    if child.backstory == "abandoned4":
        return CatGroup.HOUSEHOLD_ID
    possible = {CatGroup.LONER_GROUP_ID, CatGroup.ROGUE_GROUP_ID, CatGroup.HOUSEHOLD_ID}
    previous = [
        entry["group"]
        for entry in child.status.group_history
        if entry["group"] in possible
    ]
    return previous[0] if previous else CatGroup.LONER_GROUP_ID


def pair_candidates(child, known, roster, owner, game):
    home = household(child, owner, game)
    result = []
    for first in known or roster:
        if not parent_eligible(first, child):
            continue
        for identifier in first.mate:
            second = owner.all_cats.get(identifier)
            if second is None or first.ID not in second.mate:
                continue
            pair = (first, second)
            if known and any(parent not in pair for parent in known):
                continue
            if (
                not known
                and child.backstory != "outsider_roots1"
                and (
                    not home
                    or any(current_group(parent, game.clan) != home for parent in pair)
                )
            ):
                continue
            if (
                child.backstory == "outsider_roots1"
                and sum(current_group(parent, game.clan) is None for parent in pair)
                != 1
            ):
                continue
            if child.backstory == "outsider_roots1" and not any(
                current_group(parent, game.clan) == current_group(child, game.clan)
                for parent in pair
            ):
                continue
            if child.backstory == "orphaned5" and not all(
                parent.dead for parent in pair
            ):
                continue
            if safe_pair(child, pair, owner):
                signature = tuple(sorted(parent.ID for parent in pair))
                if not any(signature == old[0] for old in result):
                    result.append((signature, pair))
    return [pair for _, pair in result]


def available_litter(parents, child, roster):

    female = next((parent for parent in parents if parent.gender == "female"), None)
    if female is None:
        return False
    children = [
        other
        for other in roster
        if other is not child and female.ID in (other.parent1, other.parent2)
    ]
    if any(0 < abs(other.moons - child.moons) < 3 for other in children):
        return False
    litter = [other for other in children if other.moons == child.moons]
    return len(litter) < 5 and all(
        set((other.parent1, other.parent2)) == {parent.ID for parent in parents}
        for other in litter
    )


def establish_pair(child, roster, owner, game, rng):
    home = household(child, owner, game)
    if home is None or child.moons >= 12:
        return None
    possible = [
        cat
        for cat in roster
        if parent_eligible(cat, child)
        and not cat.mate
        and current_group(cat, game.clan) == home
    ]
    rng.shuffle(possible)
    for first in possible:
        for second in possible:
            if (
                first is second
                or not safe_pair(child, (first, second), owner)
                or not available_litter((first, second), child, roster)
                or not first.is_potential_mate(second)
                or not second.is_potential_mate(first)
            ):
                continue

            first.set_mate(second)
            return first, second
    return None


def create_parent(
    child, gender, owner, game, rng, *, living, group, residence=None, orphan=False
):

    from scripts.cat.enums import CatGroup, CatRank
    from integration.quarter_moon.clock import Calendar

    gap = rng.randint(MIN_PARENT, 65)
    limit = max(0, child.moons - (min(2, child.moons) if residence is not None else 0))
    before = (
        max(0, child.moons - min(2, child.moons))
        if orphan
        else 0
        if living
        else rng.randint(1, max(1, min(24, limit)))
    )
    age = child.moons + gap - before
    actual_group = group or outside_home(child, game)
    role = (
        CatRank.WARRIOR
        if group
        else CatRank.KITTYPET
        if actual_group == CatGroup.HOUSEHOLD_ID
        else CatRank.ROGUE
        if actual_group == CatGroup.ROGUE_GROUP_ID
        else CatRank.LONER
    )
    history = [dict(group=actual_group, rank=role, moons_as=age)]
    if residence is not None and residence != actual_group:
        time_here = max(0, child.moons - min(2, child.moons) - before)
        history[0]["moons_as"] = age - time_here
        history.append(dict(group=residence, rank=CatRank.WARRIOR, moons_as=time_here))
        role = CatRank.WARRIOR
    if not living:
        history.append(
            dict(group=CatGroup.UNKNOWN_RESIDENCE_ID, rank=role, moons_as=before)
        )
    story = (
        "clanborn"
        if group
        else "loner1"
        if residence is not None
        else "current_kittypet1"
        if actual_group == CatGroup.HOUSEHOLD_ID
        else "current_rogue1"
        if actual_group == CatGroup.ROGUE_GROUP_ID
        else "current_loner1"
    )
    parent = owner(
        moons=age,
        gender=gender,
        status_dict=dict(group_history=history),
        backstory=story,
    )
    if owner.all_cats.get(parent.ID) is not parent or parent.dead == living:
        raise ValueError(
            "A starting ancestor was not created with the requested native status."
        )
    if not living:
        parent.dead_for = before
    home = residence or group
    parent.in_camp = bool(living and home == "1")
    parent._ww_weekly_age = Calendar(age).encode()
    for target in groups(game.clan):
        if not member(parent, target):
            parent.status.make_standing_unknown(target)
    game.clan.add_cat(parent)
    if living and home not in (None, "1"):
        owner.outside_cats[parent.ID] = parent
    else:
        owner.outside_cats.pop(parent.ID, None)
    if parent.history.beginning is None:
        parent.history.add_beginning()
    history_beginning(parent)[ROOT] = dict(
        schema=1,
        world=str(game.clan.name),
        created=news.tick(game),
        subject=child.ID,
        age_at_start=child.moons + gap,
        dead_before_start=before,
        boundary="ancestral_generation_before_starting_roster",
    )
    return parent


def assign(child, roster, owner, game, rng):
    original = [child.parent1, child.parent2]
    known = [
        owner.all_cats.get(identifier)
        for identifier in original
        if identifier is not None
    ]
    if any(parent is None for parent in known):
        raise ValueError("An existing starting parent cannot be replaced.")
    if len(known) == 2:
        if not safe_pair(child, known, owner, existing=True):
            raise ValueError(
                "The native starting family has incompatible ages or ancestry."
            )
        return original
    candidates = [
        pair
        for pair in pair_candidates(child, known, roster, owner, game)
        if available_litter(pair, child, roster)
    ]
    if (
        not candidates
        and not known
        and child.backstory
        not in (
            "outsider_roots1",
            "outsider_roots2",
            "orphaned1",
            "orphaned2",
            "orphaned5",
        )
    ):
        established = establish_pair(child, roster, owner, game, rng)
        if established is not None:
            candidates = [established]
    if candidates:
        chosen = list(rng.choice(candidates))
    else:
        if any(not parent_eligible(parent, child) for parent in known):
            raise ValueError("An existing starting parent has an incompatible age.")
        home = household(child, owner, game)

        living = child.moons < 12
        chosen = list(known)
        sexes = (
            ["male" if known[0].gender == "female" else "female"]
            if known
            else ["female", "male"]
        )
        for gender in sexes:
            position = len(chosen)
            group = home
            residence = None
            if child.backstory == "outsider_roots1":
                needs_clan = (
                    not known
                    and position == 0
                    or bool(known)
                    and current_group(known[0], game.clan) is None
                )
                group = current_group(child, game.clan) if needs_clan else None
            elif child.backstory == "outsider_roots2":
                group = None
                needs_carer = (
                    not known
                    and position == 0
                    or bool(known)
                    and current_group(known[0], game.clan) is None
                )
                if needs_carer:
                    residence = current_group(child, game.clan)
            orphan = child.backstory in ("orphaned1", "orphaned2", "orphaned5") and (
                position == 0 or child.backstory == "orphaned5"
            )
            chosen.append(
                create_parent(
                    child,
                    gender,
                    owner,
                    game,
                    rng,
                    living=living and not orphan,
                    group=group,
                    residence=residence,
                    orphan=orphan,
                )
            )
        if (
            len(known) == 0
            and living
            and child.backstory
            not in (
                "outsider_roots1",
                "outsider_roots2",
                "orphaned1",
                "orphaned2",
                "orphaned5",
            )
        ):
            chosen[0].set_mate(chosen[1])
        if not safe_pair(child, chosen, owner):
            raise ValueError(
                "The newly established household is not a suitable biological family."
            )
    remaining = [parent.ID for parent in chosen if parent.ID not in original]
    result = [
        identifier if identifier is not None else remaining.pop(0)
        for identifier in original
    ]
    child.parent1, child.parent2 = result
    return original


def record(child, original, roster, owner, game):
    parents = [child.parent1, child.parent2]
    home = household(child, owner, game)
    public = [identifier for identifier in parents if identifier in original]
    if child.backstory in OWN_ORIGINS and home is not None:
        public = [
            identifier
            for identifier in parents
            if current_group(owner.all_cats[identifier], game.clan) == home
            or owner.all_cats[identifier].dead
            and owner.all_cats[identifier].status.get_last_living_group() == home
        ]
    if child.backstory in ("outsider_roots1", "outsider_roots2"):
        here = current_group(child, game.clan)
        public = [
            identifier
            for identifier in parents
            if current_group(owner.all_cats[identifier], game.clan) == here
            or owner.all_cats[identifier].dead
            and owner.all_cats[identifier].status.get_last_living_group() == here
        ][:1]
    elif child.backstory == "orphaned1":
        public = [
            identifier for identifier in parents if owner.all_cats[identifier].dead
        ][:1]
    elif child.backstory == "orphaned2":
        public = []
    knowers = set(parents)
    self_known = parents if child.backstory in ("clanborn", "clan_founder") else public
    if set(self_known) == set(parents):
        knowers.add(child.ID)
    if set(public) == set(parents):
        knowers.update(
            other.ID
            for other in roster
            if other is not game.clan.your_cat
            and not other.dead
            and other.moons >= child.moons + 6
            and home is not None
            and current_group(other, game.clan) == home
        )
        knowers.update(
            identifier
            for identifier in child.mate
            if identifier in owner.all_cats
            and child.ID in owner.all_cats[identifier].mate
            and home is not None
            and current_group(owner.all_cats[identifier], game.clan) == home
        )
    names = {
        identifier: str(owner.all_cats[identifier].name)
        for identifier in [child.ID, *parents]
    }
    row = dict(
        schema=1,
        world=str(game.clan.name),
        created=news.tick(game),
        subject=child.ID,
        parents=parents,
        public=public,
        knowers=sorted(knowers),
        names=names,
        age_moons=child.moons,
        birth_group=home,
        backstory=child.backstory,
        self_known=list(self_known),
        source="native_starting_household",
    )
    row["dead_at_start"] = [
        identifier for identifier in parents if owner.all_cats[identifier].dead
    ]
    row["seal"] = news.seal(row)
    if not valid(row):
        raise ValueError("The starting household cannot be retained.")
    history_beginning(child)[KEY] = row
    return row


def relationships(roster, owner):

    pairs = {}
    for child in roster:
        row = read(child)
        if row is None:
            continue
        for identifier in row["parents"]:
            parent = owner.all_cats[identifier]
            pairs[tuple(sorted((child.ID, parent.ID)))] = (
                child,
                parent,
                parent.ID in row["self_known"],
            )
    for index, first in enumerate(roster):
        first_row = read(first)
        if first_row is None:
            continue
        for second in roster[index + 1 :]:
            second_row = read(second)
            if second_row is None or not set(first_row["parents"]) & set(
                second_row["parents"]
            ):
                continue
            shared = set(first_row["self_known"]) & set(second_row["self_known"])
            known = bool(shared)
            pairs[tuple(sorted((first.ID, second.ID)))] = (first, second, known)
    for first, second, known in pairs.values():
        for actor, other in ((first, second), (second, first)):
            relation = actor.relationships.get(other.ID)
            created = relation is None
            if relation is None:
                if not known:
                    continue
                relation = actor.create_one_relationship(other)
            relation.romance = 0
            if known:
                relation.family = True
                if created:
                    for field, value in (("like", 15), ("trust", 20), ("comfort", 15)):
                        setattr(relation, field, value)
                relation.log.append(
                    "They knew one another as family before your life in the Clan began."
                )
    for actor in roster:
        for identifier, relation in actor.relationships.items():
            other = owner.all_cats.get(identifier)
            if (
                other is not None
                and identifier not in actor.mate
                and actor.is_related(other, True)
            ):
                relation.romance = 0


def remove_example_ties(roster, owner):

    for cat in roster:
        for identifier in tuple(cat.mate):
            other = owner.all_cats.get(identifier)
            if other is None or not getattr(other, "example", False):
                continue
            cat.mate.remove(identifier)
            if cat.ID in other.mate:
                other.mate.remove(cat.ID)
        for identifier in tuple(cat.relationships):
            other = owner.all_cats.get(identifier)
            if other is not None and getattr(other, "example", False):
                cat.relationships.pop(identifier)


@contextmanager
def staging(owner, game):
    from .found_parentage import transaction
    from .neighbor_life import FIELD

    clan = game.clan
    before = {
        name: (hasattr(clan, name), deepcopy(getattr(clan, name, None)))
        for name in (WORLD, FIELD)
    }
    try:
        with transaction(owner, game):
            yield
    except BaseException:
        for name, (had, value) in before.items():
            if had:
                setattr(clan, name, value)
            elif hasattr(clan, name):
                delattr(clan, name)
        raise


def first_family_thoughts(owner, ancestors):
    # These cats joined the roster after the initial pass. Wait for family
    # relationships, and keep cosmetic choices out of the next world rolls.
    state = random.getstate()
    try:
        for identifier in ancestors:
            cat = owner.all_cats[identifier]
            if not (cat.thought or "").strip():
                cat.get_new_thought()
    finally:
        random.setstate(state)


def initialize(clan, owner, game):
    if ACTIVE.get() != (id(clan), id(owner)) or clan is not game.clan:
        raise ValueError(
            "Starting households can only be established during native new-game creation."
        )
    if getattr(clan, WORLD, None) is not None:
        return False
    roster = [
        cat
        for cat in owner.all_cats.values()
        if not cat.dead
        and not cat.faded
        and not getattr(cat, "example", False)
        and cat is not clan.your_cat
        and cat.moons >= 0
        and ROOT not in (news.history(cat) or {})
    ]
    targets = [
        cat for cat in roster if not OTHER_SOURCES.intersection(news.history(cat) or {})
    ]

    targets.sort(key=lambda cat: (-cat.moons, str(cat.ID)))
    old = set(owner.all_cats)
    with staging(owner, game):
        remove_example_ties(roster, owner)
        for child in targets:
            rng = random.Random(str(clan.name) + "|starting-household|" + child.ID)
            original = assign(child, roster, owner, game, rng)
            record(child, original, roster, owner, game)
            genes = optional_callback(game, "native.starting_family.genes-selected")
            if genes is not None:
                genes(child)
        for cat in owner.all_cats.values():
            if not getattr(cat, "example", False):
                cat.create_inheritance_new_cat()
        relationships(targets, owner)

        from . import neighbor_life

        world = neighbor_life.read(clan)
        neighbor_life.observe(world, game, owner.all_cats, baseline=True)
        neighbor_life.write(clan, world)
        value = dict(
            schema=1,
            world=str(clan.name),
            created=news.tick(game),
            subjects=[cat.ID for cat in targets],
            ancestors=sorted(set(owner.all_cats) - old),
            boundary="one_generated_ancestral_layer_for_unlinked_initial_roster",
        )
        from .ancestor_lives import remember

        value["seal"] = news.seal(value)
        setattr(clan, WORLD, value)
        remember(clan, owner, founding=True)
        first_family_thoughts(owner, value["ancestors"])
    return True


def save(clan, data):
    if hasattr(clan, WORLD):
        data[WORLD] = deepcopy(getattr(clan, WORLD))


def restore(clan, data):
    value = data.get(WORLD)
    if value is None:
        return
    if (
        not isinstance(value, dict)
        or set(value)
        != {"schema", "world", "created", "subjects", "ancestors", "boundary", "seal"}
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or value["world"] != str(clan.name)
        or type(value["created"]) is not int
        or value["created"] < 0
        or not identifiers(value["subjects"])
        or not identifiers(value["ancestors"])
        or value["boundary"]
        != "one_generated_ancestral_layer_for_unlinked_initial_roster"
        or value["seal"]
        != news.seal({key: entry for key, entry in value.items() if key != "seal"})
    ):
        raise ValueError(
            "The initial household census needs review; its original data has been preserved."
        )
    setattr(clan, WORLD, deepcopy(value))


def install(cls, owner, game):
    if cls.__dict__.get("_ww_starting_households", False):
        raise ValueError("Starting household generation is already installed.")
    native = cls.create_clan

    @wraps(native)
    def create(clan, *args, **kwargs):
        token = ACTIVE.set((id(clan), id(owner)))
        try:
            return native(clan, *args, **kwargs)
        finally:
            ACTIVE.reset(token)

    load = cls.load_clan_json

    @wraps(load)
    def restore_ancestors(*args, **kwargs):
        from .ancestor_lives import remember

        version = load(*args, **kwargs)
        remember(game.clan, owner)
        return version

    cls.load_clan_json = restore_ancestors
    cls.create_clan = create
    cls._ww_starting_households = True

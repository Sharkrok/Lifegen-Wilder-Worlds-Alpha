from contextlib import nullcontext
from copy import deepcopy
from functools import wraps
from inspect import signature
import random

from . import social_news as news
from .clan_relations import groups
from .hearing_jurisdiction import current_group, member
from .services import history_beginning

KEY = "ww_found_parentage"
BOOK = "ww_found_parentage_families"
BACKSTORIES = frozenset(("abandoned1", "abandoned2", "abandoned3", "abandoned4"))


def valid(row):
    fields = {
        "schema",
        "world",
        "created_tick",
        "age_moons",
        "source",
        "parents",
        "members",
        "names",
        "public",
        "knowers",
        "seal",
    }
    if (
        not isinstance(row, dict)
        or type(row.get("schema")) is not int
        or row["schema"] not in (1, 2)
    ):
        return False
    if row["schema"] == 2:
        fields.add("origin")
        origin = row.get("origin")
        if (
            row.get("source") != "native_arrival_family"
            or not isinstance(origin, dict)
            or set(origin) != {"event", "block"}
            or not isinstance(origin["event"], str)
            or not origin["event"]
            or type(origin["block"]) is not int
            or origin["block"] < 1
        ):
            return False
    elif row.get("source") not in (
        "native_found_litter",
        "native_adopted_litter",
        "native_initial_birth",
    ):
        return False
    if (
        set(row) != fields
        or not isinstance(row["world"], str)
        or not row["world"]
        or type(row["created_tick"]) is not int
        or row["created_tick"] < 0
        or type(row["age_moons"]) is not int
        or not 0 <= row["age_moons"] < 6
        or not isinstance(row["names"], dict)
    ):
        return False
    for key in ("parents", "members", "public", "knowers"):
        value = row[key]
        if (
            not isinstance(value, list)
            or any(not isinstance(i, str) or not i for i in value)
            or len(value) != len(set(value))
        ):
            return False
    if (
        len(row["parents"]) != 2
        or not row["members"]
        or set(row["parents"]) & set(row["members"])
        or not set(row["public"]) <= set(row["parents"])
        or not set(row["knowers"]) <= set(row["parents"])
        or not set(row["public"]) <= set(row["knowers"])
        or set(row["names"]) != set(row["parents"] + row["members"])
        or any(
            not isinstance(value, str) or not value for value in row["names"].values()
        )
    ):
        return False
    return row["seal"] == news.seal(
        {key: value for key, value in row.items() if key != "seal"}
    )


def prepare(
    owner,
    game,
    age,
    parent1,
    parent2,
    backstory,
    original_group,
    create,
    *,
    source="native_found_litter",
    excluded=(),
):

    if type(age) is not int or not 0 <= age < 6:
        return None
    if (parent1 is None) != (parent2 is None):
        from .arrival_families import prepare as arriving_family

        return arriving_family(owner, game, age, parent1, parent2, create, excluded)
    if parent1 is not None or parent2 is not None or backstory not in BACKSTORIES:
        return None
    from scripts.cat.enums import CatSocial, CatRank

    world = game.clan
    clans = groups(world)
    group = None
    if backstory == "abandoned3":
        candidates = [
            key for key in clans if key != str(world.your_cat.status.group_ID)
        ]
        if original_group in candidates:
            group = original_group
        elif candidates:
            group = random.choice(candidates)
        else:
            return None
        pairs = []
        for first in owner.all_cats.values():
            if (
                not member(first, group)
                or first.ID in excluded
                or first.moons - age < 23
                or str(first.status.rank).endswith("apprentice")
            ):
                continue
            for identifier in first.mate:
                other = owner.all_cats.get(identifier)
                if (
                    other is None
                    or other.ID in excluded
                    or first.ID >= other.ID
                    or not member(other, group)
                    or other.moons - age < 23
                    or str(other.status.rank).endswith("apprentice")
                    or first.ID not in other.mate
                    or first.gender == other.gender
                ):
                    continue
                if age == 0 and any(
                    cat.birth_cooldown > 0 or cat.ID in world.pregnancy_data
                    for cat in (first, other)
                ):
                    continue
                pairs.append((first, other))
        if not pairs:
            return None
        parents = random.choice(pairs)
        return dict(
            world=str(world.name),
            tick=news.tick(game),
            age=age,
            source=source,
            parents=[cat.ID for cat in parents],
        )
    social = (
        CatSocial.CLANCAT
        if group
        else CatSocial.KITTYPET
        if backstory == "abandoned4"
        else CatSocial.LONER
    )
    parents = []
    for gender in ("female", "male"):
        (parent,) = create(
            owner,
            moons=age + random.randint(23, 110),
            gender=gender,
            alive=True,
            outside=True,
            rank=CatRank.WARRIOR if group else None,
            original_social=social,
            original_group=group,
            backstory="clanborn"
            if group
            else "current_kittypet1"
            if backstory == "abandoned4"
            else "loner1",
            _ww_known_encounter=False,
        )
        if (
            owner.all_cats.get(parent.ID) is not parent
            or parent.dead
            or parent.faded
            or parent.moons - age < 23
            or current_group(parent, world) != group
        ):
            raise ValueError(
                "A generated found-litter parent has an invalid age or residence."
            )

        for target in clans:
            if not member(parent, target):
                parent.status.make_standing_unknown(target)
        parents.append(parent)

    parents[0].set_mate(parents[1])
    if any(
        other.ID not in cat.mate
        for cat, other in ((parents[0], parents[1]), (parents[1], parents[0]))
    ):
        raise ValueError("The generated parents did not retain their actual pair.")
    return dict(
        world=str(world.name),
        tick=news.tick(game),
        age=age,
        source=source,
        parents=[cat.ID for cat in parents],
    )


def capture(kits, plan, owner, game):
    if plan is None or not kits:
        return
    parents = plan["parents"]
    if any(
        owner.all_cats.get(kit.ID) is not kit
        or kit.moons != plan["age"]
        or {kit.parent1, kit.parent2} != set(parents)
        for kit in kits
    ):
        raise ValueError(
            "The generated litter does not match its real biological family."
        )
    actors = [*parents, *(kit.ID for kit in kits)]
    row = dict(
        schema=2 if plan["source"] == "native_arrival_family" else 1,
        world=plan["world"],
        created_tick=plan["tick"],
        age_moons=plan["age"],
        source=plan["source"],
        parents=list(parents),
        members=[kit.ID for kit in kits],
        names={i: str(owner.all_cats[i].name) for i in actors},
        public=list(plan.get("public", ())),
        knowers=list(parents),
    )
    if row["schema"] == 2:
        row["origin"] = deepcopy(plan["origin"])
    row["seal"] = news.seal(row)
    if not valid(row):
        raise ValueError("The generated litter origin is invalid.")
    for kit in kits:
        history_beginning(kit)[KEY] = deepcopy(row)
    for identifier in parents:
        beginning = history_beginning(owner.all_cats[identifier])
        value = beginning.get(BOOK, [])
        if not isinstance(value, list) or any(not valid(old) for old in value):
            raise ValueError("The generated parent family record needs review.")
        beginning[BOOK] = [*deepcopy(value), deepcopy(row)]


def adoption_plan(owner, game, backstory, create, adopters):
    plan = prepare(
        owner,
        game,
        0,
        None,
        None,
        backstory,
        None,
        create,
        source="native_adopted_litter",
        excluded=adopters or (),
    )
    if plan is None and backstory == "abandoned3":
        backstory = "abandoned2"
        plan = prepare(
            owner,
            game,
            0,
            None,
            None,
            backstory,
            None,
            create,
            source="native_adopted_litter",
            excluded=adopters or (),
        )
    if plan is None:
        raise ValueError("No real biological family is available for this adoption.")
    return plan, backstory


def recipient(adopter, world, fallback):
    group = current_group(adopter, world) if adopter is not None else None
    return group if group in groups(world) and member(adopter, group) else fallback


def row_for(cat):
    row = (news.history(cat) or {}).get(KEY)
    if (
        not valid(row)
        or cat.ID not in row["members"]
        or {cat.parent1, cat.parent2} != set(row["parents"])
    ):
        return None
    return row


def learned(viewer, row):
    if viewer is None:
        return False
    if viewer.ID in row["knowers"]:
        return True
    knowledge = news.book(viewer)
    if knowledge is None:
        return False
    for topic, entry in knowledge["known"].items():
        if not isinstance(entry, dict) or not isinstance(entry.get("sources"), dict):
            continue
        for receipt in entry["sources"].values():
            if (
                not isinstance(receipt, dict)
                or receipt.get("method") != news.METHOD
                or receipt.get("listener") != viewer.ID
            ):
                continue
            fact = receipt.get("fact", {})
            origin = fact.get("origin", {})
            if (
                fact.get("private") is True
                and fact.get("topic") == "found_parentage"
                and fact.get("uid") == news.seal(origin)
                and topic == "news:" + fact["uid"]
                and origin.get("family") == row
                and origin.get("speaker") in row["knowers"]
            ):
                return True
    return False


def visible(cat, viewer):
    row = row_for(cat)
    if row is None:
        return None
    return tuple(row["parents"] if learned(viewer, row) else row["public"])


def confidences(speaker, player, owner, game):
    from .family_confidences import parent_words

    if not news.confides(speaker, player):
        return []
    value = (news.history(speaker) or {}).get(BOOK, [])
    if not isinstance(value, list):
        return []
    from .litter_news import joined_names

    result = []
    for row in value:
        if (
            not valid(row)
            or row["world"] != str(game.clan.name)
            or speaker.ID not in row["knowers"]
            or set(row["public"]) == set(row["parents"])
            or not 0 <= row["created_tick"] <= news.tick(game)
            or any(
                i not in owner.all_cats or owner.all_cats[i].faded for i in row["names"]
            )
            or any(row_for(owner.all_cats[i]) != row for i in row["members"])
        ):
            continue
        young = joined_names([str(owner.all_cats[i].name) for i in row["members"]])
        other = owner.all_cats[next(i for i in row["parents"] if i != speaker.ID)]
        disclosure = parent_words(speaker, player, other, row["members"], owner)
        if not disclosure or learned(player, row):
            continue
        origin = dict(
            kind="found_parentage",
            world=row["world"],
            family=deepcopy(row),
            speaker=speaker.ID,
        )
        fact = dict(
            schema=1,
            uid=news.seal(origin),
            origin=origin,
            world=row["world"],
            kind="confidence",
            private=True,
            tick=news.tick(game),
            actors=list(row["names"]),
            title="Your other parent" if player.ID in row["members"] else young + "’s parentage",
            statement=disclosure[0],
            source_text=disclosure[1],
            chain=[],
            firsthand=True,
            topic="found_parentage",
        )
        if news.valid(fact, game, owner):
            result.append(fact)
    return result


def transaction(owner, game):
    if getattr(game, "_ww_population_transaction", False):
        return nullcontext()
    from .population_transaction import creating

    return creating(owner, game, random)


def install_factory(namespace, game):
    native = namespace["create_new_cat"]
    params = signature(native)

    @wraps(native)
    def create(owner, *args, **kwargs):
        bound = params.bind(owner, *args, **kwargs)
        bound.apply_defaults()
        args_by_name = bound.arguments
        young = (
            args_by_name.get("kit")
            or args_by_name.get("litter")
            or str(args_by_name.get("rank")) in ("newborn", "kitten")
            or type(args_by_name.get("moons")) is int
            and 0 <= args_by_name["moons"] < 6
        )
        story = args_by_name.get("backstory")
        supported = (
            story in BACKSTORIES
            if isinstance(story, str)
            else isinstance(story, list) and any(i in BACKSTORIES for i in story)
        )
        from .arrival_families import applicable

        partial = applicable(
            args_by_name.get("parent1"), args_by_name.get("parent2"), owner, game
        )
        target = young and (
            partial
            or supported
            and all(args_by_name.get(k) is None for k in ("parent1", "parent2"))
        )
        if not target:
            return native(owner, *args, **kwargs)
        with transaction(owner, game):
            return native(owner, *args, **kwargs)

    namespace["create_new_cat"] = create


def install_adoption(pregnancy, owner, game):
    native = pregnancy.get_kits

    @wraps(native)
    def kits(
        kits_amount,
        cat=None,
        other_cat=None,
        clan=None,
        adoptive_parents=None,
        **kwargs,
    ):
        clan = game.clan if clan is None else clan
        if cat is not None or other_cat is not None or kits_amount < 1:
            return native(kits_amount, cat, other_cat, clan, adoptive_parents, **kwargs)
        with transaction(owner, game):
            return native(kits_amount, cat, other_cat, clan, adoptive_parents, **kwargs)

    pregnancy.get_kits = staticmethod(kits)

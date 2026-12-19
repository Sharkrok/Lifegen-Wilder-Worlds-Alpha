from contextvars import ContextVar
from contextlib import nullcontext
from functools import wraps
from weakref import WeakKeyDictionary, ref
import re

from . import social_news as news
from .hearing_jurisdiction import current_group, member
from .services import rank

ACTIVE = ContextVar("ww_newcomer_family_cast", default=None)
CASTS = WeakKeyDictionary()


def parents(event, index, attributes):

    result = []
    for tag in attributes:
        match = re.match(r"parent:([,0-9]+)", tag)
        if match is None:
            continue
        for value in match.group(1).split(","):
            previous = int(value)
            if previous >= index:
                continue
            result.append(event.new_cats[previous][0])
    return tuple(result[:1] + result[-1:]) if len(result) > 1 else tuple(result)


def scope(owner, game, event, index, attributes):

    try:
        if index == 0:
            state = dict(
                owner=owner,
                world=ref(game.clan),
                tick=news.tick(game),
                blocks=[],
                families={},
            )
            CASTS[event] = state
        else:
            state = CASTS.get(event)
    except TypeError:
        return None
    if (
        not isinstance(state, dict)
        or state.get("owner") is not owner
        or state["world"]() is not game.clan
        or state.get("tick") != news.tick(game)
        or len(state.get("blocks", ())) != index
    ):
        return None
    for previous, row in enumerate(state["blocks"]):
        actual = tuple(value() for value in row["cats"])
        if (
            previous >= len(event.new_cats)
            or tuple(event.new_cats[previous]) != actual
            or any(
                cat is None or owner.all_cats.get(cat.ID) is not cat for cat in actual
            )
        ):
            return None
    explicit = parents(event, index, attributes)
    fresh = {
        value().ID: row["known"]
        for row in state["blocks"]
        for value in row["cats"]
        if value().ID in row["created"]
    }
    identifier = getattr(event, "event_id", None) or getattr(
        getattr(event, "patrol_event", None), "patrol_id", None
    )
    return dict(
        owner=owner,
        world=game.clan,
        tick=state["tick"],
        state=state,
        parents=explicit,
        fresh=fresh,
        known="unknown" not in attributes,
        index=index,
        event=identifier,
        prepared={},
    )


def applicable(parent1, parent2, owner, game):
    context = ACTIVE.get()
    given = [value for value in (parent1, parent2) if value is not None]
    return (
        isinstance(context, dict)
        and context["owner"] is owner
        and context["world"] is game.clan
        and context["tick"] == news.tick(game)
        and isinstance(context["event"], str)
        and bool(context["event"])
        and len(given) == 1
        and tuple(cat.ID for cat in context["parents"]) == tuple(given)
        and given[0] in context["fresh"]
        and owner.all_cats.get(given[0]) is context["parents"][0]
    )


def prepare(owner, game, age, parent1, parent2, create, excluded=()):
    if not applicable(parent1, parent2, owner, game):
        return None
    context = ACTIVE.get()
    first = context["parents"][0]

    if (
        first.dead
        or first.faded
        or first.moons - age < 24
        or "apprentice" in rank(first)
        or first.ID in excluded
        or first.gender not in ("female", "male")
    ):
        return None
    from scripts.cat.enums import CatSocial

    previous = context["state"]["families"].get(first.ID)
    second = owner.all_cats.get(previous) if previous is not None else None
    if previous is not None and second is None:
        raise ValueError("The arrival family lost its already recorded co-parent.")
    if second is None:
        (second,) = create(
            owner,
            moons=first.moons,
            gender="male" if first.gender == "female" else "female",
            alive=True,
            outside=True,
            original_social=CatSocial.LONER,
            backstory="loner1",
            _ww_known_encounter=False,
        )
    if (
        owner.all_cats.get(second.ID) is not second
        or second.dead
        or second.faded
        or second.moons - age < 24
        or second.ID in excluded
        or second.ID == first.ID
        or current_group(second, game.clan) is not None
    ):
        raise ValueError("The newly generated family has no eligible real co-parent.")
    from .clan_relations import groups

    for group in groups(game.clan):
        if not member(second, group):
            second.status.make_standing_unknown(group)
    second.in_camp = False
    context["prepared"][first.ID] = second.ID
    actual = [first.ID, second.ID] if parent1 is not None else [second.ID, first.ID]
    return dict(
        world=str(game.clan.name),
        tick=news.tick(game),
        age=age,
        source="native_arrival_family",
        parents=actual,
        public=[first.ID] if context["known"] and context["fresh"][first.ID] else [],
        origin=dict(event=context["event"], block=context["index"]),
    )


def install(namespace, game):
    native = namespace["create_new_cat_block"]
    if getattr(native, "_ww_arrival_family_cast", False):
        return

    @wraps(native)
    def block(
        Cat,
        Relationship,
        event,
        in_event_cats,
        i,
        attribute_list,
        other_clan=None,
        *,
        encounter_group=None,
    ):
        owner = Cat
        context = scope(owner, game, event, i, attribute_list)
        before = set(owner.all_cats)
        token = ACTIVE.set(context)
        try:
            from .found_parentage import transaction

            family = (
                context is not None
                and len(context["parents"]) == 1
                and context["parents"][0].ID in context["fresh"]
            )

            with transaction(owner, game) if family else nullcontext():
                result = native(
                    owner,
                    Relationship,
                    event,
                    in_event_cats,
                    i,
                    attribute_list,
                    other_clan,
                    encounter_group=encounter_group,
                )
        finally:
            ACTIVE.reset(token)
        if context is not None:
            context["state"]["families"].update(context["prepared"])
            context["state"]["blocks"].append(
                dict(
                    cats=tuple(ref(cat) for cat in result),
                    created=frozenset(cat.ID for cat in result if cat.ID not in before),
                    known=context["known"],
                )
            )
        return result

    block._ww_arrival_family_cast = True
    namespace["create_new_cat_block"] = block

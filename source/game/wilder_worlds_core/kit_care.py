from copy import deepcopy
from html import escape
import random

from integration.quarter_moon.clock import Calendar
from .litter_news import joined_names
from .object_graph import Graph
from .services import history_beginning, optional_callback, rank

KEY = "ww_dependent_kit_care"
KINDS = frozenset(("family", "nursery", "housefolk", "unavailable"))


def age(cat):
    return Calendar.load(cat.moons, getattr(cat, "_ww_weekly_age", None)).tick


def read(kit):
    beginning = getattr(getattr(kit, "history", None), "beginning", None) or {}
    if KEY not in beginning:
        return []
    value = beginning[KEY]
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("weeks"), list)
    ):
        raise ValueError(
            "The saved kit-care history needs review. Its original record has been preserved."
        )
    previous = -1
    for row in value["weeks"]:
        if (
            not isinstance(row, dict)
            or set(row) != {"tick", "age", "group", "carer", "kind"}
            or type(row["tick"]) is not int
            or row["tick"] < 0
            or row["tick"] < previous
            or type(row["age"]) is not int
            or not 0 <= row["age"] < 12
            or row["group"] is not None
            and not isinstance(row["group"], str)
            or row["kind"] not in KINDS
            or row["kind"] in ("family", "nursery")
            and not isinstance(row["carer"], str)
            or row["kind"] in ("housefolk", "unavailable")
            and row["carer"] is not None
        ):
            raise ValueError(
                "A saved week of kit care needs review. Its original record has been preserved."
            )
        previous = row["tick"]
    return value["weeks"]


def capable(cat):

    return not any(
        row["severity"] != "minor" for row in cat.illnesses.values()
    ) and not any(
        name != "recovering from birth" and row["severity"] != "minor"
        for name, row in cat.injuries.items()
    )


def nearby(cat, kit):
    group = kit.status.group_ID
    return (
        cat is not None
        and not cat.dead
        and not cat.faded
        and cat.in_camp
        and cat.status.group_ID == group
        and capable(cat)
        and not cat.status.is_lost(group)
        and not cat.status.is_exiled(group)
        and (group is None or not cat.status.is_shunned(group))
    )


def feeding_carer(kit, population, *, game=None):

    weeks = read(kit)
    if (
        not weeks
        or weeks[-1]["age"] != age(kit)
        or weeks[-1]["group"] != kit.status.group_ID
    ):
        return False, None
    row = weeks[-1]
    if (
        game is not None
        and row["tick"] != Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick
    ):
        return False, None
    carer = next((cat for cat in population if cat.ID == row["carer"]), None)
    away = (
        optional_callback(game, "native.camp.away_on_journey")
        if game is not None
        else None
    )
    if carer is not None and away is not None and away(carer):
        carer = None
    return True, carer if nearby(carer, kit) else None


def _parents(kit, registry, available):
    parents = [
        registry[i]
        for i in kit.get_parents()
        if i in registry and available(registry[i], kit)
    ]
    if (
        len(parents) == 2
        and parents[0].gender != "female"
        and parents[1].gender == "female"
    ):
        parents.reverse()
    return parents


def plans(owner, game):
    now = Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick
    people = [
        cat
        for cat in owner.all_cats.values()
        if not cat.dead
        and not cat.faded
        and cat.status.alive_in_your_cat_group
        and not getattr(cat, "example", False)
    ]
    kits = sorted((cat for cat in people if 0 <= cat.moons < 3), key=lambda cat: cat.ID)
    away = optional_callback(game, "native.camp.away_on_journey")

    def available(cat, kit):
        return (
            owner.all_cats.get(cat.ID) is cat
            and nearby(cat, kit)
            and (away is None or not away(cat))
        )

    rows, used, litters = [], {}, {}
    for kit in kits:
        weeks = read(kit)
        if weeks and weeks[-1]["tick"] > now:
            raise ValueError("The saved kit-care history is ahead of this week.")
        same_week = bool(weeks and weeks[-1]["tick"] == now)
        if same_week:
            previous = owner.all_cats.get(weeks[-1]["carer"])
            if (
                previous is not None
                and available(previous, kit)
                or weeks[-1]["kind"] == "housefolk"
                and str(kit.status.group) == "household"
            ):
                continue
        parents = _parents(kit, owner.all_cats, available)
        old = weeks[-1] if weeks else None
        carer = parents[0] if parents else None
        kind = "family" if carer else "unavailable"
        litter = (getattr(kit.history, "beginning", None) or {}).get(
            "ww_litter_news", {}
        )
        identity = tuple(litter.get("members", ())) or (kit.ID,)
        if carer is None:
            from .birth_rescue import carer_for

            rescuer = carer_for(kit, owner)
            previous = owner.all_cats.get(old["carer"]) if old else None
            shared = owner.all_cats.get(litters.get(identity))
            volunteers = [
                cat
                for cat in people
                if cat.moons >= 12
                and available(cat, kit)
                and (kit.status.group_ID is not None or cat is rescuer)
            ]
            if shared in volunteers:
                carer = shared
            elif previous in volunteers:
                carer = previous
            elif volunteers:
                carer = min(
                    volunteers,
                    key=lambda cat: (
                        used.get(cat.ID, 0),
                        rank(cat) != "queen",
                        -(cat.personality.sociability - cat.personality.aggression),
                        cat.ID,
                    ),
                )
            if carer is not None:
                kind = "nursery"
            elif str(kit.status.group) == "household":
                kind = "housefolk"
        if carer is not None:
            used[carer.ID] = used.get(carer.ID, 0) + 1
            litters[identity] = carer.ID
        row = dict(
            tick=now,
            age=age(kit),
            group=kit.status.group_ID,
            carer=carer.ID if carer else None,
            kind=kind,
        )
        changed = old is None or (old["carer"], old["kind"], old["group"]) != (
            row["carer"],
            row["kind"],
            row["group"],
        )
        if same_week and not changed:
            continue
        announce = changed and (kind != "family" or old is not None)
        rows.append((kit, carer, row, announce))
    return rows


def advance(owner, game, *, factory, change):

    from .read_queries import scope

    with scope(game):
        selected = plans(owner, game)
    if not selected:
        return []
    graph = Graph()
    graph.visit(game.cur_events_list)
    people = {
        cat.ID: cat for kit, carer, _, _ in selected for cat in (kit, carer) if cat
    }
    for cat in people.values():
        graph.object(cat)
        graph.object(cat.history)
        for rel in cat.relationships.values():
            graph.object(rel)
    state = random.getstate()
    notifications = {}
    try:
        for kit, carer, row, announce in selected:
            beginning = history_beginning(kit)
            beginning.setdefault(KEY, dict(schema=1, weeks=[]))["weeks"].append(
                deepcopy(row)
            )
            if announce:
                notifications.setdefault((row["kind"], row["carer"]), []).append(kit)
        events = []
        for (kind, identifier), kits in notifications.items():
            subjects = joined_names([escape(str(kit.name)) for kit in kits])
            if identifier is not None:
                carer = owner.all_cats[identifier]
                text = f"{escape(str(carer.name))} settles with {subjects} and takes on their care in the nest."
                for kit in kits:
                    change([carer], [kit], trust=2, comfort=2, log=text)
                    change([kit], [carer], like=2, comfort=2, log=text)
                involved = [carer.ID, *(kit.ID for kit in kits)]
            elif kind == "housefolk":
                text = f"The housefolk make a warm nest for {subjects} and tend to their feeding."
                involved = [kit.ID for kit in kits]
            else:
                text = f"There is no available adult here to care for {subjects}. They need warmth and help with feeding."
                involved = [kit.ID for kit in kits]
            event = factory(text, ["misc", "relation"], involved)
            event._ww_event_unknown_fields = {
                KEY: dict(
                    tick=selected[0][2]["tick"],
                    carer=identifier,
                    kits=[kit.ID for kit in kits],
                    kind=kind,
                )
            }

            ids = {kit.ID for kit in kits}

            def superseded(old):
                fields = getattr(old, "_ww_event_unknown_fields", {})
                row = fields.get(KEY) if isinstance(fields, dict) else None
                return (
                    isinstance(row, dict)
                    and row.get("tick") == selected[0][2]["tick"]
                    and bool(row.get("kits"))
                    and set(row["kits"]).issubset(ids)
                )

            game.cur_events_list[:] = [
                old for old in game.cur_events_list if not superseded(old)
            ]
            game.cur_events_list.append(event)
            events.append(event)
        return events
    except BaseException:
        graph.restore()
        random.setstate(state)
        raise

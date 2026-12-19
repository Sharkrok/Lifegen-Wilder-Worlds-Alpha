from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import FOUNDING_GROUP, current_group, member, registered
from .services import optional_callback


PATROL_KEY = "ww_recovery_patrol"
CARE_KEY = "ww_recovery_support"
BEDSIDE_KEY = "ww_bedside_support"
ACTIVITY_KEY = "ww_convalescence_activity"


def _receipts(clan, value, tick):
    if isinstance(value, list):
        value = {FOUNDING_GROUP: value}
    if not isinstance(value, dict):
        return {}
    return {
        group: receipt
        for group, receipt in value.items()
        if isinstance(group, str)
        and registered(clan, group)
        and isinstance(receipt, list)
        and len(receipt) == 2
        and type(receipt[0]) is int
        and receipt[0] == tick
        and type(receipt[1]) is int
        and receipt[1] in (1, 3)
    }


def record_patrol(game, patrol):

    from copy import deepcopy

    rows = [
        (row, deepcopy(row))
        for cat in patrol.patrol_cats
        for table in (cat.illnesses, cat.injuries)
        for row in table.values()
    ]
    existed = hasattr(game.clan, PATROL_KEY)
    previous = deepcopy(getattr(game.clan, PATROL_KEY, None))
    try:
        return _record_patrol(game, patrol)
    except BaseException:
        for row, value in rows:
            row.clear()
            row.update(value)
        if existed:
            setattr(game.clan, PATROL_KEY, previous)
        elif hasattr(game.clan, PATROL_KEY):
            delattr(game.clan, PATROL_KEY)
        raise


def _record_patrol(game, patrol):
    if not getattr(game, "_ww_weekly_loop_enabled", False):
        return

    tick = Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick
    for cat in patrol.patrol_cats:
        group = current_group(cat, game.clan)
        if group is not None:
            record_activity(
                game,
                cat,
                dict(
                    id="patrol-work|" + str(tick) + "|" + patrol.patrol_event.patrol_id,
                    status="completed",
                    tick=tick,
                    kind="patrol",
                    group=group,
                    participants=[person.ID for person in patrol.patrol_cats],
                ),
            )
    if "herb_gathering" not in patrol.patrol_event.types:
        return
    clan = game.clan
    route = getattr(patrol, "_ww_territory_route", None) or {}
    residence = route.get("residence") or {}
    group = (
        residence.get("group")
        if residence.get("kind") in ("home", "foreign")
        else current_group(clan.your_cat, clan)
    )
    if group is None or not registered(clan, group):
        return
    if not any(
        member(cat, group) and cat.status.rank.is_any_medicine_rank()
        for cat in patrol.patrol_cats
    ):
        return
    success = getattr(patrol, "_ww_patrol_success", None)
    if type(success) is not bool:
        return
    tick = Calendar.load(clan.age, clan._ww_weekly_clock).tick
    receipts = _receipts(clan, getattr(clan, PATROL_KEY, None), tick)
    units = 3 if success else 1
    if group not in receipts or units > receipts[group][1]:
        receipts[group] = [tick, units]
        setattr(clan, PATROL_KEY, receipts)


def save(clan, data):
    pending = getattr(clan, PATROL_KEY, None)
    if not pending:
        return
    tick = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None)).tick
    receipts = _receipts(clan, pending, tick)
    if receipts:
        data[PATROL_KEY] = {
            group: receipt.copy() for group, receipt in receipts.items()
        }


def restore(clan, data):
    tick = Calendar.load(clan.age, clan._ww_weekly_clock).tick
    receipts = _receipts(clan, data.get(PATROL_KEY), tick)
    if receipts:
        setattr(
            clan,
            PATROL_KEY,
            {group: receipt.copy() for group, receipt in receipts.items()},
        )


def bedside_units(row, tick):

    value = row.get(BEDSIDE_KEY)
    if value is None:
        return 0
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or type(value.get("tick")) is not int
        or not isinstance(value.get("source"), str)
        or not isinstance(value.get("episode"), dict)
    ):
        raise ValueError(
            "A bedside-care receipt needs review. Its original data has been preserved."
        )
    episode = row.get("ww_weekly_recovery", {}).get("recovery", {})
    identity = {key: episode.get(key) for key in ("kind", "name", "onset")}
    return int(
        value["tick"] == tick - 1
        and value["episode"] == identity
        and type(identity["onset"]) is int
        and identity["name"] != "pregnant"
    )


def activity_episode(row):
    value = row.get("ww_weekly_recovery", {}).get("recovery", {})
    return {key: value.get(key) for key in ("kind", "name", "onset")}


def activity_record(row):
    value = row.get(ACTIVITY_KEY)
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "tick", "episode", "rest", "work"}
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or type(value["tick"]) is not int
        or value["tick"] < 0
        or not isinstance(value["episode"], dict)
        or set(value["episode"]) != {"kind", "name", "onset"}
        or value["episode"]["kind"] not in ("illness", "injury")
        or not isinstance(value["episode"]["name"], str)
        or type(value["episode"]["onset"]) is not int
        or value["episode"]["onset"] < 0
        or not isinstance(value["rest"], list)
        or not isinstance(value["work"], list)
        or any(
            not isinstance(identifier, str) or not identifier
            for identifier in value["rest"] + value["work"]
        )
        or len(set(value["rest"] + value["work"])) != len(value["rest"] + value["work"])
    ):
        raise ValueError(
            "A recovery activity receipt needs review. Its original data has been preserved."
        )
    return value


def record_activity(game, cat, plan):

    from integration.quarter_moon import native_health
    from .hearing_jurisdiction import current_group

    if not getattr(game, "_ww_weekly_loop_enabled", False) or cat.dead or cat.faded:
        return
    tick = Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick
    if (
        plan.get("status") != "completed"
        or plan.get("tick") != tick
        or cat.ID not in plan.get("participants", ())
        or not isinstance(plan.get("id"), str)
        or not plan["id"]
    ):
        raise ValueError("The recovery activity needs its completed assignment.")
    if plan.get("group") != current_group(cat, game.clan):
        return
    changes = []
    for kind, conditions in (("illness", cat.illnesses), ("injury", cat.injuries)):
        for name, row in conditions.items():
            if name == "pregnant":
                continue
            meta = (
                native_health.metadata(row)
                if native_health.KEY in row
                else native_health.attach(game, cat, kind, name, row, legacy=True)
            )
            from integration.quarter_moon.recovery import Recovery

            state = Recovery.load(meta["recovery"])
            if (
                state.kind != kind
                or state.name != name
                or state.severity != row["severity"]
            ):
                raise ValueError("The recovery activity lost its condition episode.")
            if state.duration(True) is None and state.duration(False) is None:
                continue
            identity = activity_episode(row)
            old = activity_record(row)
            if old is not None and old["tick"] > tick:
                raise ValueError("The recovery activity belongs to a later week.")
            value = dict(schema=1, tick=tick, episode=identity, rest=[], work=[])
            if old is not None and old["tick"] == tick and old["episode"] == identity:
                value = dict(old, rest=list(old["rest"]), work=list(old["work"]))
            field = "rest" if plan.get("kind") == "rest" else "work"
            if plan["id"] in value["work" if field == "rest" else "rest"]:
                raise ValueError("A completed recovery assignment changed its kind.")
            if plan["id"] not in value["rest"] + value["work"]:
                value[field].append(plan["id"])
            changes.append((row, value))
    for row, value in changes:
        row[ACTIVITY_KEY] = value


def activity_units(row, tick):
    value = activity_record(row)
    if (
        value is None
        or value["tick"] != tick - 1
        or value["episode"] != activity_episode(row)
        or not value["rest"]
    ):
        return 0

    return 1 if value["work"] else 2


def units_for_week(game, cat, tick, condition=None):
    if not getattr(cat, "in_camp", False):
        return 0
    clan = game.clan
    group = current_group(cat, clan)
    if group is None or cat.status.is_lost(group) or cat.status.is_exiled(group):
        return 0
    away = optional_callback(game, "native.camp.away_on_journey")
    if away is not None and away(cat):
        return 0
    from .clan_focus import for_cat

    rest = 2 if for_cat(game, cat) else 0
    receipts = _receipts(clan, getattr(clan, PATROL_KEY, None), tick - 1)
    patrol = receipts[group][1] if group in receipts else 0
    bedside = bedside_units(condition, tick) if condition is not None else 0
    activity = activity_units(condition, tick) if condition is not None else 0
    return rest + patrol + bedside + activity


def record_week(row, tick, units):
    recent = [entry for entry in row.get(CARE_KEY, []) if entry[0] == tick - 1]
    if units:
        recent.append([tick, units])
    if recent:
        row[CARE_KEY] = recent
    else:
        row.pop(CARE_KEY, None)
    return sum(entry[1] for entry in recent)

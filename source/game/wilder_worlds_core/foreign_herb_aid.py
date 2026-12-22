from collections import defaultdict
from copy import deepcopy
from functools import wraps

from integration.quarter_moon.clock import Calendar
from .residence_resources import clan_store_key
from .hearing_jurisdiction import current_group
from .services import optional_callback, rank


OUTGOING = frozenset(
    (
        "gen_misc_herb_anyallyrequest3",
        "gen_misc_herb_anyallyrequest4",
        "gen_misc_herb_anyallyrequeslungwort1",
        "gen_misc_herb_anyallyrequeslungwort2",
    )
)
INCOMING = frozenset("gen_misc_herb_anyallyaid" + str(index) for index in range(1, 6))
GATHERING = frozenset(("gen_misc_herb_anyallyaid4", "gen_misc_herb_anyallyaid5"))
REQUESTS = frozenset(
    "gen_misc_herb_anyallyrequest" + str(index) for index in range(1, 7)
)
YELLOWCOUGH_REQUESTS = frozenset(
    "gen_misc_herb_anyallyrequeslungwort" + str(index) for index in range(1, 5)
)
REQUEST_KEY = "ww_herb_request_basis"


def request_book(cat):
    from .social_news import seal

    value = (cat.history.beginning or {}).get(REQUEST_KEY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or type(value["schema"]) is not int
        or not isinstance(value.get("records"), list)
    ):
        raise ValueError(
            "The herb request history needs review. Its original data was preserved."
        )
    seen = set()
    for row in value["records"]:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("source"), dict)
            or row.get("id") != seal(row["source"])
            or row["id"] in seen
            or row["source"].get("requester") != cat.ID
            or not isinstance(row.get("basis"), dict)
        ):
            raise ValueError(
                "A recorded herb request needs review. Its original data was preserved."
            )
        seen.add(row["id"])
    return deepcopy(value)


def request_patients(owner, group, herb, *, yellowcough=False):

    from scripts.cat.constants import ILLNESSES
    from .hearing_jurisdiction import member

    result = []
    for cat in owner.all_cats.values():
        if (
            not member(cat, group)
            or cat.status.is_lost(group)
            or cat.status.is_exiled(group)
            or getattr(cat, "example", False)
        ):
            continue
        for name in cat.illnesses:
            if yellowcough and name != "yellowcough":
                continue
            ingredients = {
                item
                for level in ILLNESSES.get(name, {}).get("herbs", {}).values()
                for item in level
            }
            if herb in ingredients:
                result.append(dict(cat=cat.ID, condition=name))
    return sorted(result, key=lambda row: (row["cat"], row["condition"]))


def request_thresholds(owner, group):

    from scripts.game_structure import constants
    from .hearing_jurisdiction import member

    config = constants.CONFIG["clan_resources"]["herbs"]
    size = sum(
        member(cat, group)
        and not cat.status.is_lost(group)
        and not cat.status.is_exiled(group)
        and not getattr(cat, "example", False)
        for cat in owner.all_cats.values()
    )
    required = int(size * config["required_herbs_per_cat"])
    return dict(
        adequate=round(required / config["adequate"]),
        full=required,
        excess=required * config["excess"],
    )


def request_rating(amount, thresholds):
    if not amount:
        return "empty"
    if amount <= thresholds["adequate"]:
        return "low"
    if amount <= thresholds["full"]:
        return "adequate"
    if amount <= thresholds["excess"]:
        return "full"
    return "excess"


def prepare_request(event, local, visitor, owner, game, rng):

    event._ww_herb_request_basis = None
    if event.event_id not in REQUESTS | YELLOWCOUGH_REQUESTS:
        return True
    supply = game.clan.herb_supply
    home, requesting = (current_group(cat, game.clan) for cat in (local, visitor))
    if home is None or requesting is None or home == requesting:
        return False
    template = getattr(event, "_ww_named_supply_template", None)
    supplies = deepcopy(event.supplies if template is None else template)
    if len(supplies) != 1:
        raise ValueError("The herb request supply definition changed.")
    (block,) = supplies
    if (
        block.get("type") not in ("any_herb", "all_herb", "lungwort")
        or block.get("adjust") not in ("", "reduce_eighth")
        or not isinstance(block.get("trigger"), list)
    ):
        raise ValueError("The herb request no longer matches its reviewed supplies.")
    host_stock, requesting_stock = (
        stock(supply, group) for group in (home, requesting)
    )
    host_thresholds, requesting_thresholds = (
        request_thresholds(owner, group) for group in (home, requesting)
    )
    yellowcough = event.event_id in YELLOWCOUGH_REQUESTS
    patients_required = yellowcough or event.event_id == "gen_misc_herb_anyallyrequest2"
    possible = ["lungwort"] if yellowcough else sorted(supply.herb)
    candidates = []
    for herb in possible:
        if (
            herb not in supply.herb
            or total(requesting_stock, herb) > requesting_thresholds["adequate"]
        ):
            continue
        rating = request_rating(total(host_stock, herb), host_thresholds)
        if block["type"] == "all_herb":
            if total(host_stock, herb) > host_thresholds["adequate"]:
                continue
        elif "always" not in block["trigger"] and rating not in block["trigger"]:
            continue
        if block["adjust"] == "reduce_eighth" and total(host_stock, herb) < 8:
            continue
        patients = (
            request_patients(owner, requesting, herb, yellowcough=yellowcough)
            if patients_required
            else []
        )
        if patients_required and not patients:
            continue
        candidates.append((herb, patients))
    if not candidates:
        return False
    herb, patients = rng.choice(candidates)
    from .social_news import seal

    now = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    source = dict(
        world=str(game.clan.name),
        tick=now.tick,
        requester=visitor.ID,
        host=local.ID,
        requesting_group=requesting,
        host_group=home,
        herb=herb,
    )
    identity = seal(source)
    if any(row["id"] == identity for row in request_book(visitor)["records"]):
        return False
    event._ww_herb_request_basis = dict(
        id=identity,
        source=source,
        basis=dict(
            event=event.event_id,
            requesting_stock=total(requesting_stock, herb),
            host_stock=total(host_stock, herb),
            patients=patients,
            requesting_thresholds=requesting_thresholds,
            host_thresholds=host_thresholds,
            patient_identities_disclosed=False,
        ),
    )

    event._ww_named_supply_template = deepcopy(supplies)
    block["type"] = herb
    event.supplies = supplies
    if "given_herb" in event.text:
        import i18n

        event.text = event.text.replace(
            "given_herb", i18n.t("conditions.herbs." + herb, count=2)
        )
    return True


def request_details(event):
    row = getattr(event, "_ww_herb_request_basis", None)
    return (
        {}
        if row is None
        else dict(herb_request_receipt=row["id"], requested_herb=row["source"]["herb"])
    )


def remember_request(event):

    row = getattr(event, "_ww_herb_request_basis", None)
    participants = getattr(event, "_ww_foreign_short", None)
    if row is None or participants is None:
        return
    visitor = participants[1]
    value = request_book(visitor)
    if any(previous["id"] == row["id"] for previous in value["records"]):
        return
    from .services import history_beginning

    value["records"].append(deepcopy(row))
    history_beginning(visitor)[REQUEST_KEY] = value


def _meeting(game):
    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    provider = optional_callback(game, "gathering.herb_aid_attendance")
    if not clock.moon_boundary or provider is None:
        return None
    meeting = provider()
    if meeting is None:
        return None
    if (
        not isinstance(meeting, dict)
        or not isinstance(meeting.get("id"), str)
        or not meeting["id"]
        or type(meeting.get("moon")) is not int
        or meeting["moon"] != clock.moon - 1
        or not isinstance(meeting.get("attendance"), dict)
    ):
        raise ValueError("The herb request needs a completed Gathering record.")
    return meeting


def _at_meeting(event, local, visitor, game, meeting):
    if meeting is None:
        return None
    groups = [current_group(cat, game.clan) for cat in (local, visitor)]
    if None in groups or groups[0] == groups[1]:
        return None
    roles = (
        ("leader",)
        if event.event_id.endswith("4")
        else ("medicine cat", "medicine cat apprentice")
    )
    if rank(local) not in roles or rank(visitor) != (
        "leader" if event.event_id.endswith("4") else "medicine cat"
    ):
        return None
    for cat, group in zip((local, visitor), groups):
        if not any(
            row["id"] == cat.ID and row["role"] == rank(cat)
            for row in meeting["attendance"].get(group, ())
        ):
            return None
    return dict(
        id=meeting["id"],
        moon=meeting["moon"],
        groups=groups,
        cats=[local.ID, visitor.ID],
    )


def _receipt(event, donor, recipient, groups, now, meeting=None):
    date = "gathering:" + meeting["id"] if meeting is not None else str(now.tick)
    return f"herb_handoff|{date}|{event.event_id}|{groups[0]}|{groups[1]}|{donor.ID}|{recipient.ID}"


def _incoming_herbs(supply, donor, recipient, amount):
    return [
        name
        for name in supply.herb
        if total(recipient, name) <= supply.adequate_qualifier
        and total(donor, name) >= amount * 2
    ]


def gathering_candidates(event, local, visitors, game):

    if event.event_id not in GATHERING:
        return visitors
    meeting = _meeting(game)
    if meeting is None:
        return []
    now = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    supply = game.clan.herb_supply
    amount = 20 if event.event_id.endswith("5") else 10
    result = []
    for visitor in visitors:
        context = _at_meeting(event, local, visitor, game, meeting)
        if context is None:
            continue
        groups = list(reversed(context["groups"]))
        receipt = _receipt(event, visitor, local, groups, now, context)
        if (
            _known(local, receipt)
            or _known(visitor, receipt)
            or not _incoming_herbs(
                supply, stock(supply, groups[0]), stock(supply, groups[1]), amount
            )
        ):
            continue
        result.append(visitor)
    return result


def stock(supply, group):
    identifier = clan_store_key(group)
    result = dict(
        storage=deepcopy(dict(supply._storage_groups.get(identifier, {}))),
        collected=deepcopy(dict(supply._collected_groups.get(identifier, {}))),
    )
    if any(
        not isinstance(name, str)
        or name not in supply.herb
        or not isinstance(ages, list)
        or any(type(amount) is not int or amount < 0 for amount in ages)
        for name, ages in result["storage"].items()
    ) or any(
        name not in supply.herb or type(amount) is not int or amount < 0
        for name, amount in result["collected"].items()
    ):
        raise ValueError("The herb handoff stocks need review.")
    return result


def total(value, herb):
    return sum(value["storage"].get(herb, ())) + value["collected"].get(herb, 0)


def handoff(donor, recipient, herb, amount):

    if type(amount) is not int or amount <= 0 or amount > total(donor, herb):
        raise ValueError("The herb handoff amount is unavailable.")
    donor, recipient = deepcopy(donor), deepcopy(recipient)
    remaining = amount
    ages = donor["storage"].get(herb, [])
    received = recipient["storage"].setdefault(herb, [])
    for age in range(len(ages) - 1, -1, -1):
        take = min(remaining, ages[age])
        if take:
            received.extend([0] * max(0, age + 1 - len(received)))
            received[age] += take
            ages[age] -= take
            remaining -= take
        if not remaining:
            break
    if remaining:
        donor["collected"][herb] -= remaining
        recipient["collected"][herb] = recipient["collected"].get(herb, 0) + remaining
    return donor, recipient


def _known(cat, receipt):
    return any(
        isinstance(row, dict)
        and isinstance(row.get("details"), dict)
        and row["details"].get("herb_handoff_receipt") == receipt
        for row in (cat.history.beginning or {}).get("brook_life_events", ())
    )


def prepare(event, local, visitor, game, rng):

    event._ww_herb_handoff = None
    if event.event_id not in OUTGOING | INCOMING:
        return True
    if len(event.supplies) != 1:
        raise ValueError("The cross-Clan herb supply definition changed.")
    (block,) = event.supplies
    donor, recipient = (
        (local, visitor) if event.event_id in OUTGOING else (visitor, local)
    )
    donor_group, recipient_group = (
        current_group(cat, game.clan) for cat in (donor, recipient)
    )
    if donor_group is None or recipient_group is None or donor_group == recipient_group:
        return False
    now = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    meeting = None
    if event.event_id in GATHERING:
        meeting = _at_meeting(event, local, visitor, game, _meeting(game))
        if meeting is None:
            return False
    receipt = _receipt(
        event, donor, recipient, [donor_group, recipient_group], now, meeting
    )
    if _known(donor, receipt) or _known(recipient, receipt):
        return False
    supply = game.clan.herb_supply
    before = [stock(supply, group) for group in (donor_group, recipient_group)]
    if event.event_id in OUTGOING:
        herb = block["type"]
        if block["adjust"] != "reduce_eighth" or herb not in supply.herb:
            raise ValueError("The outgoing herb handoff definition changed.")
        amount = total(before[0], herb) // 8
        if amount < 1:
            return False
    else:
        expected = 20 if event.event_id.endswith("5") else 10
        if block != dict(
            type="any_herb", trigger=["low"], adjust=f"increase_{expected}"
        ):
            raise ValueError("The incoming herb handoff definition changed.")

        candidates = _incoming_herbs(supply, before[0], before[1], expected)
        if not candidates:
            return False
        herb, amount = rng.choice(candidates), expected
    event._ww_herb_handoff = dict(
        receipt=receipt,
        groups=[donor_group, recipient_group],
        cats=[donor, recipient],
        herb=herb,
        amount=amount,
        before=before,
        after=handoff(*before, herb, amount),
        block=deepcopy(block),
        gathering=meeting,
        completed=False,
    )
    return True


def apply(event, block, game):
    plan = getattr(event, "_ww_herb_handoff", None)
    if plan is None:
        return False
    if plan["completed"] or block != plan["block"]:
        raise ValueError("The herb handoff has already run or its supplies changed.")
    if plan.get("gathering") is not None:
        local, visitor = plan["cats"][1], plan["cats"][0]
        if (
            _at_meeting(event, local, visitor, game, _meeting(game))
            != plan["gathering"]
        ):
            raise ValueError("The herb request lost its Gathering participants.")
    supply = game.clan.herb_supply
    keys = [clan_store_key(group) for group in plan["groups"]]
    import i18n
    from .residence_resources import key as current_store

    notice = "loss_event" if current_store(game) == keys[0] else "gain_event"
    herb_notice = i18n.t(
        "screens.med_den." + notice,
        herbs=i18n.t("conditions.herbs." + plan["herb"], count=2),
    )
    transfer(supply, plan["groups"], plan["before"], plan["after"])
    event.chosen_herb = plan["herb"]
    event.herb_notice = herb_notice
    plan["completed"] = True
    return True


def transfer(supply, groups, before, after):
    """Commit both stocks together, keeping each herb's age and collection date."""
    if len(groups) != 2 or groups[0] == groups[1] or len(after) != 2:
        raise ValueError("The herb handoff needs two separate Clans.")
    if [stock(supply, group) for group in groups] != before:
        raise ValueError("The herb stocks changed before the agreed handoff.")
    keys = [clan_store_key(group) for group in groups]
    old = [
        (mapping, key, key in mapping, mapping.get(key))
        for mapping in (supply._storage_groups, supply._collected_groups)
        for key in keys
    ]
    try:
        for key, value in zip(keys, after):
            supply._storage_groups[key] = defaultdict(list, value["storage"])
            supply._collected_groups[key] = defaultdict(int, value["collected"])
        if [stock(supply, group) for group in groups] != list(after):
            raise ValueError("The herb handoff could not be completed.")
    except BaseException:
        for mapping, key, existed, value in reversed(old):
            if existed:
                mapping[key] = value
            else:
                mapping.pop(key, None)
        raise


def details(event):
    plan = getattr(event, "_ww_herb_handoff", None)
    if plan is None or not plan["completed"]:
        return {}
    result = dict(
        herb_handoff_receipt=plan["receipt"],
        herb=plan["herb"],
        amount=plan["amount"],
        donor_id=str(plan["cats"][0].ID),
        recipient_id=str(plan["cats"][1].ID),
        donor_group=plan["groups"][0],
        recipient_group=plan["groups"][1],
        completed=True,
    )
    if plan.get("gathering") is not None:
        result["gathering_herb_aid"] = deepcopy(plan["gathering"])
    return result


def install_core_clinics(herbs, game):

    if herbs.__dict__.get("_ww_core_clinics", False):
        return
    from .residence_resources import (
        install_clan_herbs,
        HerbLog,
        HerbLogEntry,
        visible_herb_log,
        _SCOPE,
    )
    from .residence_herbs import monthly_clans, home_focus

    install_clan_herbs(herbs, game)
    original = herbs.handle_moon
    running = False

    @wraps(original)
    def monthly(supply, *args, **kwargs):
        nonlocal running

        if running or _SCOPE.get() is not None:
            return original(supply, *args, **kwargs)
        from scripts.cat.cats import Cat

        if not isinstance(game.herb_events_list, HerbLog):
            game.herb_events_list = HerbLog(game, game.herb_events_list)
        running = True
        try:
            if supply._mc_outside_group() is not None:
                original(supply, *args, **kwargs)
            monthly_clans(game, Cat)
        finally:
            running = False

            visible = {id(entry) for entry in visible_herb_log(game)}
            game.herb_events_list[:] = [
                entry
                for entry in game.herb_events_list
                if not isinstance(entry, HerbLogEntry) or id(entry) in visible
            ]

    herbs.handle_moon = monthly
    herbs.handle_focus = home_focus(herbs.handle_focus, game)
    herbs._ww_core_clinics = True

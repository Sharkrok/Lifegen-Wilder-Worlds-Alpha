from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.hearing_jurisdiction import member
from wilder_worlds_core.services import optional_callback
from . import mentorship, spirit_loss, vengeance_clans as clans

POINTER = "brook_vengeance_aid_trip"
AWAY = frozenset(("outward", "audience", "returning"))
REQUEST_STAGES = frozenset(
    ("travelling", "pending", "cancelled", "refused", "liberated", "defeated")
)


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def identity(state, row):
    return ":".join(
        (
            state["trial_key"],
            "petition",
            str(row["moon"]),
            row["destination_group"],
            row["petitioner_id"],
        )
    )


def inspect(state, row, game):
    mentorship.require(
        isinstance(row, dict)
        and row.get("stage") in REQUEST_STAGES
        and isinstance(row.get("petitioner_id"), str)
        and isinstance(row.get("destination_group"), str)
        and type(row.get("moon")) is int
        and 0 <= row["moon"] <= game.clan.age,
        "The saved aid request needs review",
    )
    trip = row.get("trip")
    if trip is None:
        return None
    now = tick(game)
    mentorship.require(
        isinstance(trip, dict)
        and trip.get("version") == 1
        and trip.get("id") == identity(state, row)
        and trip.get("home_group") == state["home_group"]
        and trip.get("stage") in (*AWAY, "home", "ended"),
        "The saved aid journey needs review",
    )
    dates = [trip.get(k) for k in ("departed_tick", "leg_tick", "last_tick")]
    mentorship.require(
        all(type(n) is int for n in dates)
        and 0 <= dates[0] <= dates[1] <= dates[2] <= now,
        "The aid journey chronology needs review",
    )
    return trip


def active(state):
    from .vengeance_relief_travel import active as force_active

    return force_active(state) or any(
        isinstance(row.get("trip"), dict) and row["trip"].get("stage") in AWAY
        for row in state.get("aid_requests", ())
    )


def linked(cat, owner, game, *, pointer_key=POINTER):

    if cat is None or owner.all_cats.get(cat.ID) is not cat:
        return None
    pointer = (cat.history.beginning or {}).get(pointer_key)
    if pointer is None:
        return None
    mentorship.require(
        isinstance(pointer, dict), "The aid traveler identity needs review"
    )
    villain = owner.all_cats.get(pointer.get("villain_id"))
    if villain is None:
        return None
    registry = (villain.history.beginning or {}).get("brook_vengeance", {})
    state = registry.get("campaigns", {}).get(pointer.get("trial_key"))
    if state is None:
        return None
    rows = [
        row
        for row in state.get("aid_requests", ())
        if identity(state, row) == pointer.get("id")
    ]
    mentorship.require(len(rows) == 1, "The aid traveler request identity changed")
    row = rows[0]
    return state, row


def present(cat, owner, game):
    linked_row = linked(cat, owner, game)
    if linked_row is None:
        return False
    state, row = linked_row
    mentorship.require(row["petitioner_id"] == cat.ID, "The aid traveler changed")
    trip = inspect(state, row, game)
    return bool(
        trip
        and trip["stage"] in AWAY
        and not cat.dead
        and not cat.faded
        and member(cat, trip["home_group"])
    )


def fit(cat, game):
    from .vengeance_aid_presence import physical_health

    with physical_health():
        return not cat.not_working()


def can_depart(cat, state, owner, game):
    away = optional_callback(game, "native.camp.away_on_journey")
    family_plans = state.get("pending_escape_choices", {}).values()
    reserved = any(
        cat is not None
        and cat.ID in [plan.get("fugitive_id"), *plan.get("companion_ids", ())]
        for plan in family_plans
    )
    return bool(
        not reserved
        and cat is not None
        and clans.local(cat, state)
        and not cat.faded
        and not spirit_loss.lost(cat)
        and cat.in_camp
        and fit(cat, game)
        and not (away and away(cat))
    )


def notice(state, row, cat, game, kind, text, record, *, public_home=False):
    details = dict(
        request_id=identity(state, row),
        destination_group=row["destination_group"],
        tick=tick(game),
        private_to_conspirators=not public_home,
    )
    record([cat], game.clan.age, clans.name(state, game), kind, text, details)
    if cat is game.clan.your_cat and not public_home:
        from scripts.event_class import Single_Event

        game.cur_events_list.append(Single_Event(text, ["misc"], [cat.ID]))


def start(state, row, cat, owner, game, record):
    mentorship.require(
        can_depart(cat, state, owner, game), "The petitioner cannot leave camp now"
    )
    mentorship.require(
        inspect(state, row, game) is None, "This aid journey has already departed"
    )
    from .vengeance_secrecy import initialize

    initialize(state, owner, game)
    now = tick(game)
    row["trip"] = dict(
        version=1,
        id=identity(state, row),
        home_group=state["home_group"],
        stage="outward",
        departed_tick=now,
        leg_tick=now,
        last_tick=now,
    )
    row["stage"] = "travelling"
    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[POINTER] = dict(
        villain_id=state["villain_id"],
        trial_key=state["trial_key"],
        id=identity(state, row),
    )
    destination = clans.clans(game)[row["destination_group"]]
    name = str(destination.name)
    name = name if name.endswith("Clan") else name + "Clan"
    notice(
        state,
        row,
        cat,
        game,
        "vengeance_aid_departure",
        f"{cat.name} slips away from the occupied camp to seek help from {name}. The plea must wait until they reach its leader.",
        record,
    )
    return row


def depart(state, cat, destination, owner, game, record):
    row = dict(
        petitioner_id=cat.ID,
        destination_group=clans.group(destination, game),
        moon=game.clan.age,
        stage="pending",
    )
    mentorship.require(
        not any(r["petitioner_id"] == cat.ID for r in state.get("aid_requests", ())),
        "This petitioner already has an aid request",
    )
    start(state, row, cat, owner, game, record)
    state.setdefault("aid_requests", []).append(row)
    return row


def returning(state, row, game, *, reason):
    trip = inspect(state, row, game)
    if trip is not None and trip["stage"] in ("outward", "audience"):
        trip.update(
            stage="returning",
            leg_tick=tick(game),
            last_tick=tick(game),
            return_reason=reason,
        )


def audience(state, row, owner, game):
    trip = inspect(state, row, game)
    cat = owner.all_cats.get(row["petitioner_id"])
    return bool(
        trip
        and trip["stage"] == "audience"
        and cat
        and present(cat, owner, game)
        and fit(cat, game)
    )


def answered(state, row, official, owner, game, record):

    trip = inspect(state, row, game)
    if trip is None or trip["stage"] != "audience":
        return False
    row["reply_by"] = official.ID
    row["reply_tick"] = tick(game)
    returning(state, row, game, reason="accepted" if row.get("accepted") else "refused")
    cat = owner.all_cats[row["petitioner_id"]]
    notice(
        state,
        row,
        cat,
        game,
        "vengeance_aid_return_departure",
        f"{cat.name} leaves {official.name} with an answer and starts the journey home."
        + (
            " The receiving Clan is assembling a relief force."
            if row.get("accepted")
            else " No relief force follows."
        ),
        record,
    )
    return True


def home(state, row, game):
    trip = inspect(state, row, game)
    return bool(trip and trip["stage"] == "home")


def advance(state, owner, game, record):

    now = tick(game)
    changed = False
    for row in state.get("aid_requests", ()):
        trip = inspect(state, row, game)
        cat = owner.all_cats.get(row["petitioner_id"])
        if trip is None:
            if row["stage"] == "pending" and can_depart(cat, state, owner, game):
                start(state, row, cat, owner, game, record)
                changed = True
            continue
        if trip["stage"] not in AWAY or trip["last_tick"] == now:
            continue
        trip["last_tick"] = now
        changed = True
        if (
            cat is None
            or cat.dead
            or cat.faded
            or spirit_loss.lost(cat)
            or not member(cat, state["home_group"])
        ):
            trip.update(stage="ended", reason="traveler_unavailable")
            row["stage"] = "cancelled"
            continue
        destination = clans.clans(game).get(row["destination_group"])
        if (
            state["stage"] != "occupation"
            or destination is None
            or row["stage"] == "cancelled"
        ):
            row["stage"] = "cancelled"
            returning(state, row, game, reason="petition_ended")
        if not fit(cat, game) or now <= trip["leg_tick"]:
            continue
        if trip["stage"] == "outward":
            trip.update(stage="audience", leg_tick=now)
            row["stage"] = "pending"
            notice(
                state,
                row,
                cat,
                game,
                "vengeance_aid_arrival",
                f"{cat.name} reaches the other Clan and asks to see its leader about the occupation. They wait there for an answer.",
                record,
            )
        elif trip["stage"] == "returning":
            trip.update(stage="home", leg_tick=now)
            answer = ""
            if row["stage"] == "refused" and "refusal_reported_tick" not in row:
                from wilder_worlds_core.clan_relations import change

                row["clan_relations_delta"] = change(
                    game, state["home_group"], row["destination_group"], -30
                )
                row["refusal_reported_tick"] = now
                official = owner.all_cats.get(row.get("reply_by"))
                answer = f" They report that {official.name if official else 'the receiving leader'} refused to send help. Their Clan bitterly resents the refusal."
            notice(
                state,
                row,
                cat,
                game,
                "vengeance_aid_home",
                f"{cat.name} returns to their Clan after the journey for aid."
                + answer
                + (
                    " The receiving leader has agreed to help; the relief party must complete its own journey."
                    if row.get("accepted") and row["stage"] == "pending"
                    else ""
                ),
                record,
                public_home=True,
            )
    from .vengeance_relief_travel import advance as force_advance

    return force_advance(state, owner, game, record) or changed

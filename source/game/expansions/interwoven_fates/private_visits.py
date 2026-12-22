from copy import deepcopy
import random

from wilder_worlds_core.hearing_jurisdiction import current_group
from . import weekly_meetings as meetings, meeting_sessions as sessions

KEY = "ww_interwoven_private_visits"
ABSENCE = "native.camp.absence.private_visits"
PERIODS = ("dusk", "night")


def enabled(game):
    selected = getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
    return "interwoven-fates" in selected and "the-warriors-path" not in selected


def journal(game):
    book = getattr(game.clan, "_ww_journal", None)
    if book is None or not isinstance(book.extra, dict) or getattr(book, "error", ""):
        raise ValueError(
            "The private-visit record is unavailable. Reload the last completed save."
        )
    return book


def read(game):
    value = journal(game).extra.get(KEY)
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or type(value.get("tick")) is not int
        or not 0 <= value["tick"] <= meetings.tick(game)
        or not isinstance(value.get("rows"), list)
    ):
        raise ValueError(
            "The saved private visits need review. Their original record was preserved."
        )
    seen, slots, active = set(), set(), 0
    for row in value["rows"]:
        if (
            not isinstance(row, dict)
            or row.get("tick") != value["tick"]
            or row.get("period") not in PERIODS
            or row.get("status") not in ("planned", "active", "completed", "cancelled")
            or any(
                not isinstance(row.get(key), str) or not row[key]
                for key in ("id", "leader", "partner", "group")
            )
            or row["leader"] == row["partner"]
            or type(row.get("revision")) is not int
            or row["revision"] < 0
            or type(row.get("bond_revision")) is not int
            or row["bond_revision"] < 0
            or row.get("participants") != [row["leader"], row["partner"]]
            or row["id"] in seen
        ):
            raise ValueError(
                "A private booking needs review. Its original record was preserved."
            )
        seen.add(row["id"])
        saved = sessions.session(row)
        if row["status"] == "active":
            active += 1
            if saved is None or saved["phase"] == "completed":
                raise ValueError("An active visit has no pending decision.")
        if row["status"] != "cancelled":
            for identifier in row["participants"]:
                slot = identifier, row["period"]
                if slot in slots:
                    raise ValueError(
                        "A cat has two private visits in the same time period."
                    )
                slots.add(slot)
    if active > 1:
        raise ValueError("Finish the active private visit before beginning another.")
    return value


def current(game):
    value = read(game)
    return value if value is not None and value["tick"] == meetings.tick(game) else None


def _write(game, value):
    book = journal(game)
    book.extra[KEY] = value
    book.dirty = True


def _state(game):
    previous = read(game)
    if previous is not None and previous["tick"] == meetings.tick(game):
        return deepcopy(previous)
    if previous is not None and any(
        row["status"] == "active" for row in previous["rows"]
    ):
        raise ValueError("An earlier private visit still needs its final decision.")
    return dict(
        previous or {},
        schema=1,
        tick=meetings.tick(game),
        rows=[],
        previous=deepcopy(previous["rows"]) if previous else [],
    )


def pending(game):
    value = current(game)
    return (
        next(
            (
                row
                for row in value["rows"]
                if row["status"] == "active" and row["leader"] == game.clan.your_cat.ID
            ),
            None,
        )
        if value
        else None
    )


def row(game, identifier, revision=None):
    value = current(game)
    found = (
        next((item for item in value["rows"] if item["id"] == identifier), None)
        if value
        else None
    )
    if found is None or revision is not None and found["revision"] != revision:
        raise ValueError("That private booking changed. Review the current visits.")
    if found["leader"] != game.clan.your_cat.ID or found["group"] != current_group(
        game.clan.your_cat, game.clan
    ):
        raise ValueError("This visit belongs to a different cat or Clan.")
    return found


def reservation(owner, game, partner, period, *, offers=None):
    if not enabled(game):
        raise ValueError(
            "Use Clan activities to arrange visits with Warrior’s Path selected."
        )
    if period not in PERIODS:
        raise ValueError("Choose Dusk or Night for a private visit.")
    if pending(game) is not None:
        raise ValueError("Finish the active private visit first.")
    offer = next(
        (
            offer
            for offer in (meetings.options(owner, game) if offers is None else offers)
            if offer["partner"] == partner
        ),
        None,
    )
    if offer is None:
        raise ValueError("This cat is unavailable for a private visit this week.")
    value = _state(game)
    actor = game.clan.your_cat
    if any(
        item["status"] in ("planned", "active")
        and set(item["participants"]) == {actor.ID, partner}
        for item in value["rows"]
    ):
        raise ValueError(
            "You already have a booking with this cat. Review or cancel that visit first."
        )
    if any(
        item["status"] != "cancelled"
        and item["period"] == period
        and {actor.ID, partner}.intersection(item["participants"])
        for item in value["rows"]
    ):
        raise ValueError(
            "That time is already reserved or spent. Choose the other evening period."
        )
    other = owner.all_cats[partner]
    from .joining_attendance import appointments

    if any(
        item["period"] == period
        for cat in (actor, other)
        for item in appointments(cat, game)
    ):
        raise ValueError(
            "That time was spent on a joining trial. Choose another free time."
        )
    return value, actor, other, offer


def reserve(owner, game, partner, period):
    value, actor, other, offer = reservation(owner, game, partner, period)
    saved = dict(
        id=f"private_visit|{value['tick']}|{actor.ID}|{partner}|{period}|{len(value['rows'])}",
        revision=0,
        bond_revision=offer["revision"],
        tick=value["tick"],
        group=current_group(actor, game.clan),
        leader=actor.ID,
        partner=partner,
        participants=[actor.ID, partner],
        period=period,
        status="planned",
        kind="meeting",
        names={actor.ID: str(actor.name), partner: str(other.name)},
    )
    value["rows"].append(saved)
    _write(game, value)
    return saved


def cancel(game, identifier, revision):
    saved = row(game, identifier, revision)
    if saved["status"] != "planned":
        raise ValueError(
            "A visit already begun keeps its spent time. End the visit instead."
        )
    saved.update(
        status="cancelled",
        revision=saved["revision"] + 1,
        reason="You cancelled before leaving camp.",
    )
    journal(game).dirty = True


def choose(
    owner, game, identifier, revision, choice=None, session_revision=None, *, rng=random
):
    saved = row(game, identifier, revision)
    if not enabled(game):
        raise ValueError("Use Clan activities for this expansion selection.")
    if saved["status"] not in ("planned", "active"):
        raise ValueError("This visit already has a result.")
    active = pending(game)
    if active is not None and active["id"] != identifier:
        raise ValueError("Finish the current private visit first.")
    from wilder_worlds_core.leadership_journey import savepoint

    with savepoint(owner, game, rng):
        if choice is None:
            result = sessions.start(owner, game, saved)
        else:
            result = sessions.step(
                owner, game, saved, choice, revision=session_revision, rng=rng
            )
        journal(game).dirty = True
        return result


def finish_week(game):
    if not enabled(game):
        return
    reconcile(game)
    value = current(game)
    if value is None:
        return
    if any(item["status"] == "active" for item in value["rows"]):
        raise ValueError(
            "Continue or end the current private visit before advancing the week."
        )
    for item in value["rows"]:
        if item["status"] == "planned":
            item.update(
                status="cancelled",
                revision=item["revision"] + 1,
                reason="You advanced the week without leaving for this visit.",
            )
            journal(game).dirty = True


def native_away(cat):
    from scripts.game_structure import game

    if not enabled(game) or getattr(game, "clan", None) is None:
        return False
    saved = pending(game)
    return bool(
        saved
        and sessions.session(saved)["phase"] == "conversation"
        and cat.ID in saved["participants"]
    )


def reconcile(game):

    value = current(game)
    if value is None:
        return
    actor = game.clan.your_cat
    for saved in value["rows"]:
        if saved["status"] in ("planned", "active") and (
            saved["leader"] != actor.ID
            or saved["group"] != current_group(actor, game.clan)
            or actor.dead
        ):
            text = (
                "This visit was interrupted when the active character or Clan changed."
            )
            saved.update(
                status="cancelled", revision=saved["revision"] + 1, reason=text
            )
            if (progress := sessions.session(saved)) is not None:
                progress.update(
                    phase="completed", revision=progress["revision"] + 1, result=text
                )
            journal(game).dirty = True


def initialize(game):
    from wilder_worlds_core.services import register_optional_callbacks

    register_optional_callbacks(game, {ABSENCE: native_away})
    reconcile(game)


def save_guard(game):
    if not enabled(game):
        return
    reconcile(game)
    read(game)


def install_patrol(cls, game):
    from functools import wraps

    if cls.__dict__.get("_ww_private_visit_guard", False):
        return
    setup = cls.setup_patrol

    @wraps(setup)
    def guarded(patrol, people, *args, **kwargs):
        active = pending(game) if enabled(game) else None
        if active is not None and any(
            cat.ID in active["participants"] for cat in people
        ):
            raise RuntimeError(
                "Finish or end the active private visit before sending its participants on a patrol."
            )
        return setup(patrol, people, *args, **kwargs)

    cls.setup_patrol = guarded
    cls._ww_private_visit_guard = True

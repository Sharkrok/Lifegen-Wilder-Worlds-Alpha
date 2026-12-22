from contextvars import ContextVar
from copy import deepcopy
from functools import wraps

from .services import rank

_EXECUTING = ContextVar("ww_retained_mentor_patrol", default=None)


def provider(game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path.mentor-field-route"
    return runtime.get(key) if key in getattr(runtime, "capabilities", {}) else None


def shared_clock(game):
    return provider(game) is not None


def preview(game, teacher, pupil):
    native = provider(game)
    if native is None:
        return ""
    try:
        native("preview", game, teacher, pupil)
    except ValueError as error:
        return str(error)
    return ""


def watchers(host, game, teacher, pupil, people):

    result = []
    native = provider(game)
    for cat in people:
        if not (
            str(cat.status.rank) in ("leader", "deputy", "warrior")
            or str(cat.status.rank) == "apprentice"
            and str(cat.mentor) == teacher.ID
        ):
            continue
        if native is not None:
            try:
                native("preview", game, teacher, pupil, people=(teacher, pupil, cat))
            except ValueError:
                continue
        result.append(cat)
    return result


def form(party, game, teacher, pupil, session, people, kind):
    native = provider(game)
    if native is not None:
        return native(
            "form",
            game,
            teacher,
            pupil,
            people=people,
            party=party,
            session=session,
            kind=kind,
        )
    token = _EXECUTING.set(
        dict(
            phase="formation",
            world=game.clan,
            player=game.clan.your_cat,
            party=party,
            session=session,
            people=tuple(people),
            kind=kind,
        )
    )
    try:
        return party.add_patrol_cats(people, game.clan, kind)
    finally:
        _EXECUTING.reset(token)


def attach(party, game, session, plan):
    ref = getattr(party, "_ww_mentor_field_booking", None)
    if ref is None:
        return
    native = provider(game)
    if native is None:
        raise ValueError("The weekly mentor outing is no longer available.")
    native(
        "seal",
        game,
        session=session,
        reference=ref,
        source=plan["source"],
        people=plan["formation"]["members"],
    )
    plan["weekly_booking"] = deepcopy(ref)


def _session(game, ticket):
    from integration.core_features import mentor_lessons as host

    if (
        ticket.get("clan") is not game.clan
        or ticket.get("player") is not game.clan.your_cat
        or ticket.get("clock") != list(host.social.clock(game))
    ):
        raise ValueError("The mentor outing belongs to a different week or character.")
    session = host.data(game)["sessions"].get(ticket.get("session"))
    plan = (session or {}).get("social", {}).get("patrol", {})
    if (
        session is None
        or plan.get("source") != ticket.get("source")
        or plan.get("kind") != ticket.get("kind")
        or plan.get("formation", {}).get("members") != ticket.get("members")
        or plan.get("status") not in ("prepared", "queued", "opened", "started")
    ):
        raise ValueError("The outing no longer matches its agreed mentor party.")
    return session, plan


def authorized(patrol, owner, game, people, kind):

    frame = _EXECUTING.get()
    if frame is None or provider(game) is not None:
        return False
    if frame["world"] is not game.clan or frame["player"] is not game.clan.your_cat:
        return False
    if frame["phase"] == "formation":
        party = frame["party"]
        session = frame["session"]
        expected = frame["people"]
    else:
        party = frame["screen"].patrol_obj
        session, _ = _session(game, frame["ticket"])
        expected = tuple(owner.all_cats.get(i) for i in frame["ticket"]["members"])
    from integration.core_features import mentor_lessons as host

    teacher, pupil = (
        owner.all_cats.get(session.get(key)) for key in ("mentor", "pupil")
    )
    saved = host.data(game)["sessions"].get(session.get("uid"))
    if (
        patrol is not party
        or kind != frame["kind"]
        or kind not in ("training", "hunting")
        or len(people) != len(expected)
        or {id(cat) for cat in people} != {id(cat) for cat in expected}
        or teacher is None
        or pupil is None
        or host.roles(teacher, pupil) != (teacher, pupil)
        or rank(teacher) not in ("warrior", "deputy", "leader")
        or saved is None
        or any(
            saved.get(key) != session.get(key)
            for key in ("mentor", "pupil", "clock", "player")
        )
        or game.clan.your_cat not in (teacher, pupil)
        or session["clock"] != list(host.social.clock(game))
        or any(
            cat is None
            or owner.all_cats.get(cat.ID) is not cat
            or cat.not_working()
            or not host.social.present(game, cat)
            for cat in expected
        )
    ):
        raise ValueError(
            "The mentor outing must use exactly its agreed cats, kind and current assignment."
        )
    return True


def lock(screen):
    for key in (
        "add_remove_cat",
        "add_one",
        "add_three",
        "add_six",
        "random",
        "remove_all",
        "cat_icon",
        "df_icon",
        "date_icon",
        "your_cat",
        "paw",
        "mouse",
        "claws",
        "herb",
    ):
        if key in screen.elements:
            screen.elements[key].disable()
    for control in screen.cat_buttons.values():
        getattr(control, "button", control).disable()


def assign_screen(screen, game, row):

    from integration.core_features import (
        mentor_patrol_route as route,
        mentor_lessons as host,
    )

    if getattr(game, route.TICKET, None) is not None:
        return
    ref = row.get("mentor_lesson")
    if ref is None:
        return
    session = host.data(game)["sessions"].get(ref["session"])
    if session is None:
        raise ValueError("The mentor outing lost its lesson record.")
    plan = session.get("social", {}).get("patrol", {})
    booking = plan.get("weekly_booking")
    if booking is None:
        raise ValueError("The mentor outing lost its weekly reservation.")
    native = provider(game)
    if native is None or not native(
        "applied", game, session=session, reference=booking, screen=screen
    ):
        raise ValueError("The opened mentor outing differs from its agreed group.")
    ticket = dict(
        clan=game.clan,
        player=game.clan.your_cat,
        clock=list(host.social.clock(game)),
        session=session["uid"],
        mentor=session["mentor"],
        pupil=session["pupil"],
        source=plan["source"],
        members=list(plan["formation"]["members"]),
        kind=plan["kind"],
        weekly_booking=deepcopy(booking),
    )
    route.install(type(screen))
    screen._ww_mentor_applied_ticket = ticket
    route.mark(game, ticket, "opened")
    lock(screen)


def install(route):
    if getattr(route, "_ww_bound_mentor_route", False):
        return
    native_reason, native_request, native_apply, native_mark = (
        route.handoff_reason,
        route.request,
        route.apply,
        route.mark,
    )
    native_install = route.install

    @wraps(native_reason)
    def reason(game, session):
        plan = session.get("social", {}).get("patrol", {})
        ref = plan.get("weekly_booking")
        if ref is None:
            return native_reason(game, session)
        if session.get("facts", {}).get("pupil_requested_break"):
            return "The apprentice asked for a break. Leave this patrol plan for now."
        native = provider(game)
        if native is None:
            return "The saved weekly outing needs its training expansion to resume."
        try:
            native("reason", game, session=session, reference=ref)
            screen = route.native_screen()
            if any(
                getattr(screen, key, None) is not None
                and getattr(screen, key).is_alive()
                for key in ("start_patrol_thread", "proceed_patrol_thread")
            ):
                return "Finish the current patrol operation first."
            from .patrol_authority import pending_patrol

            cached = pending_patrol(screen, game)
            if isinstance(cached, dict) and cached.get("patrol_stage") not in (
                None,
                "choose_cats",
            ):
                return "Return from the current patrol before opening this group."
        except (ValueError, KeyError) as error:
            return str(error)
        return ""

    @wraps(native_install)
    def install_screen(cls):
        native_install(cls)
        if getattr(cls, "_ww_exact_mentor_party", False):
            return
        update, start = cls.update_button, cls.run_patrol_start

        @wraps(update)
        def refresh(screen, *args, **kwargs):
            result = update(screen, *args, **kwargs)
            if (
                getattr(screen, "_ww_mentor_applied_ticket", None) is not None
                and screen.patrol_stage == "choose_cats"
            ):
                lock(screen)
            return result

        @wraps(start)
        def starting(screen, *args, **kwargs):
            from scripts.game_structure import game

            ticket = getattr(screen, "_ww_mentor_applied_ticket", None)
            if ticket is None:
                return start(screen, *args, **kwargs)
            _session(game, ticket)
            if (
                len(screen.current_patrol) != len(ticket["members"])
                or {cat.ID for cat in screen.current_patrol} != set(ticket["members"])
                or screen.patrol_type != ticket["kind"]
            ):
                raise ValueError(
                    "This mentor outing must keep its agreed cats and lesson type."
                )
            token = _EXECUTING.set(
                dict(
                    phase="starting",
                    world=game.clan,
                    player=game.clan.your_cat,
                    screen=screen,
                    ticket=ticket,
                    kind=ticket["kind"],
                )
            )
            try:
                return start(screen, *args, **kwargs)
            finally:
                _EXECUTING.reset(token)

        cls.update_button, cls.run_patrol_start = refresh, starting
        cls._ww_exact_mentor_party = True

    @wraps(native_request)
    def request(game, teacher, pupil, uid):
        from integration.core_features import mentor_lessons as host
        from scripts.cat.cats import Cat
        from integration.quarter_moon.acute_boundary import world_lock
        from .mentor_lesson_schedule import lesson_transaction

        with world_lock(game), lesson_transaction(Cat, game, teacher, pupil):
            session = host.data(game)["sessions"][uid]
            ref = session.get("social", {}).get("patrol", {}).get("weekly_booking")
            if ref is not None:
                native = provider(game)
                if native is None:
                    raise ValueError(
                        "The saved weekly outing needs its training expansion to resume."
                    )
                native("open", game, session=session, reference=ref)
            result = native_request(game, teacher, pupil, uid)
            if ref is not None:
                getattr(game, route.TICKET)["weekly_booking"] = deepcopy(ref)
            return result

    @wraps(native_apply)
    def apply(screen, game, ticket):
        ref = ticket.get("weekly_booking")
        if ref is None:
            result = native_apply(screen, game, ticket)
        else:
            session, _ = _session(game, ticket)
            native = provider(game)
            result = native is not None and native(
                "applied", game, session=session, reference=ref, screen=screen
            )
            if result:
                screen._ww_mentor_applied_ticket = ticket
                route.mark(game, ticket, "opened")
        if result:
            lock(screen)
        return result

    @wraps(native_mark)
    def mark(game, ticket, status, patrol=None):
        if status == "started" and (
            len(getattr(patrol, "patrol_cats", ())) != len(ticket["members"])
            or {cat.ID for cat in patrol.patrol_cats} != set(ticket["members"])
        ):
            raise ValueError(
                "The departed mentor patrol differs from its agreed party."
            )
        return native_mark(game, ticket, status, patrol)

    route.handoff_reason, route.request, route.apply, route.mark = (
        reason,
        request,
        apply,
        mark,
    )
    route.install = install_screen
    route._ww_bound_mentor_route = True

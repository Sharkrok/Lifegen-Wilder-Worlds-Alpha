from copy import deepcopy
from contextlib import contextmanager
from functools import wraps
import random

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group
from .medicine_knowledge import transaction
from .services import rank

BIND = "ww_reserved_lesson"
REQUEST = "ww_fresh_start_request"
QUIET = frozenset(
    (
        "end",
        "apology",
        "den_talk",
        "boundary",
        "break",
        "leave",
        "return",
        "forgive",
        "hear_only",
        "not_ready",
        "trust_why",
        "trust_assessment_worry",
        "trust_own_error",
        "trust_confidence",
        "trust_privacy",
        "trust_sharing",
    )
)
PERIOD_NAMES = dict(dawn="Dawn", daytime="Day", dusk="Dusk", night="Night")


@contextmanager
def lesson_transaction(owner, game, teacher, pupil):
    from .object_graph import Graph

    skills = Graph()
    for cat in (teacher, pupil):
        for skill in (cat.skills.primary, cat.skills.secondary):
            skills.object(skill)
    with transaction(owner, game, random):
        try:
            yield
        except BaseException:
            skills.restore()
            raise


def skill_context(game, teacher, pupil):
    from scripts.cat.skills import SkillPath
    from .lesson_progress import lesson_estimate

    path = SkillPath.FIGHTER
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path.training-drills"
    if runtime is not None and key in runtime.capabilities:
        path = next(
            (path for label, path in runtime.get(key)() if label == "Footwork"), path
        )
    skill = next(
        (
            item
            for item in (pupil.skills.primary, pupil.skills.secondary)
            if item is not None and item.path == path
        ),
        None,
    )
    return path, skill, lesson_estimate("Footwork", pupil, teacher, skill, path=path)


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def callback(game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path.mentor-lesson-time"
    return (
        runtime.get(key)
        if runtime is not None and key in runtime.capabilities
        else None
    )


def preview(host, game, teacher, pupil, *, period=None, session=None):
    if (
        host.roles(teacher, pupil) != (teacher, pupil)
        or rank(teacher) not in ("warrior", "deputy", "leader")
        or any(cat.not_working() for cat in (teacher, pupil))
    ):
        return (
            None,
            "The currently assigned warrior mentor and apprentice must both be fit for practice.",
        )
    provider = callback(game)
    if provider is not None:
        return provider(game, teacher, pupil, period=period)
    for old in host.data(game)["sessions"].values():
        binding = old.get(BIND)
        if (
            binding is not None
            and old["uid"] != session
            and binding["tick"] == tick(game)
            and {teacher.ID, pupil.ID}.intersection((old["mentor"], old["pupil"]))
        ):
            return (
                None,
                "This mentor or apprentice has already had their extra lesson this week.",
            )
    return dict(
        tick=tick(game),
        period=period or "daytime",
        group=current_group(pupil, game.clan),
        mentor=teacher.ID,
        learner=pupil.ID,
        names={teacher.ID: str(teacher.name), pupil.ID: str(pupil.name)},
    ), ""


def _edit(host, game, teacher, pupil, uid, operation, checkpoint=None):
    def change(value, saved):
        session = value["sessions"].get(uid)
        if session is None or (session["mentor"], session["pupil"]) != (
            teacher.ID,
            pupil.ID,
        ):
            raise ValueError("The retained lesson no longer belongs to these cats.")
        result = operation(value, saved, session)
        host.seal(value, game, session, teacher, pupil)
        return result

    return host.social.transaction(
        game, teacher, pupil, change, checkpoint, namespace=host.KEY, reader=host.data
    )


def bind(host, game, teacher, pupil, uid, timing, *, shift=False):
    identifier = "mentor-lesson|" + uid + "|" + timing["period"]
    provider = callback(game)
    if provider is not None:
        _, error = provider(
            game,
            teacher,
            pupil,
            identifier=identifier,
            expected=timing,
            period=timing["period"],
            summary=str(teacher.name)
            + " and "
            + str(pupil.name)
            + " use "
            + PERIOD_NAMES[timing["period"]]
            + " for their agreed camp lesson.",
        )
        if error:
            raise ValueError(error)

    def attach(value, saved, s):
        previous = s.get(BIND)
        if previous is not None and not shift:
            raise ValueError("This lesson already has its time receipt.")
        proof = host.event(
            value,
            game,
            teacher,
            pupil,
            "mentor_lesson_period_reserved",
            dict(
                session=uid,
                period=timing["period"],
                tick=timing["tick"],
                source=identifier,
                shared_schedule=provider is not None,
            ),
            sources=[s["invitation"]],
        )
        if previous is None:
            s[BIND] = dict(
                schema=1,
                tick=timing["tick"],
                mentor=teacher.ID,
                learner=pupil.ID,
                periods=[],
                rewards=None,
                shared_schedule=provider is not None,
            )
        s[BIND]["periods"].append(
            dict(period=timing["period"], source=identifier, proof=proof["uid"])
        )
        s["scene"]["time_of_day"] = dict(
            dawn="morning", daytime="day", dusk="dusk", night="night"
        )[timing["period"]]
        s["scene"]["origin"] = "reserved_native_weekly_mentor_lesson"
        s["scene"]["weather_observation"] = deepcopy(
            host.camp.scene(game).get("observation")
        )
        host.emit(
            value,
            saved,
            game,
            s,
            teacher,
            pupil,
            "reserved_time",
            PERIOD_NAMES[timing["period"]]
            + " is set aside for this lesson. Practice can earn progress; reading or discussing the lesson alone does not.",
        )

    _edit(host, game, teacher, pupil, uid, attach)


def reward(host, game, teacher, pupil, uid):
    s = host.data(game)["sessions"][uid]
    binding = s.get(BIND)
    if (
        binding is None
        or binding.get("rewards") is not None
        or s["phase"] not in ("closed", "heard")
    ):
        return
    value = host.data(game)
    events = [
        row
        for row in value["receipts"]["events"].values()
        if row["metadata"].get("session") == uid
    ]
    coached = any(row["kind"] == "mentor_ground_step_coached" for row in events)
    ground = [
        row
        for row in events
        if row["kind"] == "mentor_trust_action"
        and any(
            key in row["metadata"].get("facts", {})
            for key in ("trust_own_way", "trust_footing")
        )
    ]
    tracks = [
        row
        for row in events
        if row["kind"] == "mentor_trust_action"
        and any(
            key in row["metadata"].get("facts", {})
            for key in ("trust_lost_scent", "trust_familiar_trail")
        )
    ]
    from scripts.cat.skills import SkillPath
    from .lesson_progress import lesson_reward

    tasks = []
    if s["attempts"] or s["demos"] or coached or ground:
        path, _, _ = skill_context(game, teacher, pupil)
        tasks.append(("Footwork", path, bool(s["facts"].get("movement_completed"))))
    if s["facts"].get("first_climb_completed"):
        tasks.append(("Climbing", SkillPath.CLIMBER, True))
    if tracks:
        passed = any(
            row["metadata"]["facts"].get("trust_familiar_trail") is True
            or row["metadata"]["facts"].get("trust_lost_scent") is False
            for row in tracks
        )
        tasks.append(("Tracking", SkillPath.HUNTER, passed))
    if not tasks:
        return

    def award(value, saved, session):
        domains = []
        experience = pupil.experience
        allowance = max(2, 6 // len(tasks))
        for label, path, passed in tasks:
            skill = next(
                (
                    item
                    for item in (pupil.skills.primary, pupil.skills.secondary)
                    if item is not None and item.path == path
                ),
                None,
            )
            domains.append(
                dict(
                    lesson=label,
                    **lesson_reward(
                        label,
                        pupil,
                        teacher,
                        skill,
                        rng=random,
                        path=path,
                        successful=passed,
                        max_experience=allowance,
                    ),
                )
            )
        old = teacher.experience
        cap = teacher.experience_levels_range["master"][1]
        teacher.experience = max(old, min(cap, old + 2))
        outcome = dict(
            session=uid,
            experience_gain=pupil.experience - experience,
            mentor_experience_gain=teacher.experience - old,
            domains=domains,
        )
        session[BIND]["rewards"] = deepcopy(outcome)
        proof = host.event(
            value,
            game,
            teacher,
            pupil,
            "mentor_lesson_progress_awarded",
            deepcopy(outcome),
            sources=[row["proof"] for row in session[BIND]["periods"]],
        )
        outcome["proof"] = proof["uid"]
        session[BIND]["rewards"] = deepcopy(outcome)
        text = (
            str(pupil.name)
            + " gains "
            + str(outcome["experience_gain"])
            + " experience from the completed lesson. "
            + str(teacher.name)
            + " gains "
            + str(outcome["mentor_experience_gain"])
            + " experience from teaching. "
        )
        for row in domains:
            text += (
                "\n"
                + row["lesson"]
                + ": +"
                + str(row["gain"])
                + " "
                + row["practice_path"].title()
                + " practice."
            )
        text += "\nPractice still counts when an exercise needs more work. Each skill has its own progress cap; the learner’s lesson experience is limited to six."
        if outcome["experience_gain"] == 0 or any(row["gain"] == 0 for row in domains):
            text += " A completed progress track cannot increase beyond its cap."
        host.emit(value, saved, game, session, teacher, pupil, "earned_practice", text)

    _edit(host, game, teacher, pupil, uid, award)


def request_reason(host, game, teacher, pupil, s):
    if s.get("clock") != list(host.social.clock(game)) or s.get("phase") not in (
        "practice",
        "boundary",
        "leaving",
    ):
        return "Arrange a later discussion during the current lesson."
    if not s["facts"].get("harsh_source"):
        return "An actual harsh instruction is needed before arranging this follow-up."
    if s.get(REQUEST):
        return "A later discussion has already been requested."
    if s.get("social", {}).get("patrol", {}).get("status") in (
        "prepared",
        "queued",
        "opened",
    ):
        return "Resolve the already prepared patrol before arranging this later discussion."
    return host.participants(game, teacher, pupil)


def request_fresh_start(host, game, teacher, pupil, uid, checkpoint=None):
    def arrange(value, saved, s):
        error = request_reason(host, game, teacher, pupil, s)
        if error:
            raise ValueError(error)
        proof = host.event(
            value,
            game,
            teacher,
            pupil,
            "mentor_later_discussion_requested",
            dict(
                session=uid,
                requested_tick=tick(game),
                not_before_tick=tick(game) + 1,
                harsh_source=s["facts"]["harsh_source"],
                native_calendar_advanced=False,
            ),
            sources=[s["facts"]["harsh_source"]],
        )
        s[REQUEST] = dict(
            source=proof["uid"],
            tick=tick(game),
            not_before=tick(game) + 1,
            followup=None,
        )
        s["commands"].append("trust_morning_reset")
        s["phase"] = "closed"
        host.emit(
            value,
            saved,
            game,
            s,
            teacher,
            pupil,
            "later_discussion_requested",
            str(teacher.name)
            + " and "
            + str(pupil.name)
            + " leave the earlier instruction to discuss after some time apart. "
            "This ends the lesson without skipping time. A later discussion becomes available after the next week advances.",
        )
        return deepcopy(s)

    return _edit(host, game, teacher, pupil, uid, arrange, checkpoint)


def followup_review(host, game, teacher, pupil, uid):
    source = host.data(game)["sessions"].get(uid)
    request = (source or {}).get(REQUEST)
    if (
        request is None
        or request["followup"] is not None
        or tick(game) < request["not_before"]
        or host.roles(teacher, pupil) != (teacher, pupil)
        or source["player"] != game.clan.your_cat.ID
    ):
        raise ValueError(
            "This follow-up needs its earlier lesson and a later actual week."
        )
    error = host.participants(game, teacher, pupil) or host.social.reason(
        game,
        game.clan.your_cat,
        pupil if game.clan.your_cat is teacher else teacher,
        "visit",
    )
    if error:
        raise ValueError(error)
    return dict(
        uid=uid,
        world=game.clan,
        player=game.clan.your_cat,
        tick=tick(game),
        source=deepcopy(source),
        fingerprint=host.social.context(game, teacher, pupil),
    )


def followup(host, game, teacher, pupil, shown, checkpoint=None):
    if followup_review(host, game, teacher, pupil, shown["uid"]) != shown:
        raise ValueError(
            "The earlier lesson or available cats changed. Review the follow-up again."
        )

    def conversation(value, saved):
        previous = value["sessions"][shown["uid"]]
        request = previous[REQUEST]
        actor = game.clan.your_cat
        other = pupil if actor is teacher else teacher
        accepted = host.social.willing(
            actor,
            other,
            "mentor_later_discussion",
            list(host.social.clock(game)),
            game.clan.name,
        )
        invitation = host.event(
            value,
            game,
            teacher,
            pupil,
            "mentor_lesson_invitation",
            dict(
                requested_by=actor.ID,
                accepted=accepted,
                current_mentor=pupil.mentor,
                mentor_apprentices=list(teacher.apprentice),
                purpose="later_discussion",
                prior_session=previous["uid"],
            ),
            sources=[request["source"]],
            outcome="accepted" if accepted else "declined",
        )
        s = dict(
            uid=invitation["uid"],
            invitation=invitation["uid"],
            mentor=teacher.ID,
            pupil=pupil.ID,
            player=actor.ID,
            clock=list(host.social.clock(game)),
            phase="practice" if accepted else "closed",
            attempts=0,
            demos=0,
            rows=[],
            row_hashes={},
            commands=[],
            private_facts=deepcopy(previous["private_facts"]),
            ww_discussion_only=True,
            facts=dict(
                misses=0,
                teaching_goal_recorded=False,
                learning_goal_recorded=False,
                carried_prey=0,
                harsh_source=previous["facts"]["harsh_source"],
            ),
            scene=dict(
                place="quiet_mentor_conversation",
                weather=host.camp.scene(game)["weather"],
                time_of_day="day",
                origin="later_native_week_mentor_discussion",
                native_calendar_advanced=False,
            ),
            prior_lesson=previous["uid"],
        )
        value["sessions"][s["uid"]] = s
        request["followup"] = s["uid"]
        host.emit(
            value,
            saved,
            game,
            s,
            teacher,
            pupil,
            "later_discussion",
            str(teacher.name)
            + " and "
            + str(pupil.name)
            + (
                " agree to revisit the earlier instruction after time apart. "
                "This is a conversation, not another physical lesson. Either cat can still ask for space."
                if accepted
                else " leave the follow-up for another time. Neither is required to forgive or resume practice."
            ),
        )
        budget = host.social.ledger(game)
        budget["last"][actor.ID] = list(host.social.clock(game))
        saved.extra[host.social.KEY] = budget
        host.seal(value, game, previous, teacher, pupil)
        host.seal(value, game, s, teacher, pupil)
        return s["uid"]

    return host.social.transaction(
        game,
        teacher,
        pupil,
        conversation,
        checkpoint,
        namespace=host.KEY,
        reader=host.data,
    )


def install(host):
    if getattr(host, "_ww_actual_lesson_time", False):
        return
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    from integration.quarter_moon.acute_boundary import world_lock

    original_reason, original_review, original_begin = (
        host.reason,
        host.review,
        host.begin,
    )
    original_advance, original_action, original_pending = (
        host.advance,
        host.action_reason,
        host.pending,
    )
    original_choose, original_attempt = host.choose, host.perform_attempt

    @wraps(original_choose)
    def choose(game, s, label, options, decision):
        if decision is not None or not (
            label.startswith("pupil_attempt_") or label.startswith("mentor_demo_")
        ):
            return original_choose(game, s, label, options, decision)
        teacher, pupil = Cat.all_cats.get(s["mentor"]), Cat.all_cats.get(s["pupil"])
        if teacher is None or pupil is None:
            raise ValueError("The teaching pair is no longer available.")
        _, _, estimate = skill_context(game, teacher, pupil)
        rng = random.Random(
            host.journal.digest(
                [str(game.clan.name), s["uid"], label, "observed_practice"]
            )
        )
        if label.startswith("mentor_demo_"):
            return (
                "wrong"
                if rng.random() < max(0.03, 0.18 - 0.04 * estimate["mentor_tier"])
                else "clear"
            )
        if rng.random() < estimate["chance"]:
            return "success"
        failures = [item for item in options if item != "success"]
        if host.camp.scene(game)["biome"] != "forest":
            failures = [item for item in failures if item != "bramble"]
        trait = str(pupil.personality.trait)
        if trait in ("daring", "bold", "impulsive", "adventurous", "competitive"):
            failures += ["rushed", "rushed"]
        elif trait in ("careful", "nervous", "insecure", "reserved"):
            failures += ["hesitant", "hesitant"]
        return rng.choice(failures)

    @wraps(original_attempt)
    def attempt(value, saved, game, s, teacher, pupil, decision):
        path, _, estimate = skill_context(game, teacher, pupil)
        result = original_attempt(value, saved, game, s, teacher, pupil, decision)
        proof = host.event(
            value,
            game,
            teacher,
            pupil,
            "mentor_attempt_skill_context",
            dict(
                session=s["uid"],
                attempt=s["attempts"],
                skill_path=path.name,
                learner_tier=estimate["aptitude"],
                mentor_tier=estimate["mentor_tier"],
                chance=estimate["chance"],
                actual_result=s["facts"]["outcome"],
            ),
            sources=[s["invitation"]],
        )
        s["facts"]["latest_skill_context"] = proof["uid"]
        return result

    @wraps(original_reason)
    def reason(game, one, two):
        error = original_reason(game, one, two)
        if error:
            return error
        teacher, pupil = host.roles(one, two)
        return preview(host, game, teacher, pupil)[1]

    @wraps(original_review)
    def review(game, one, two):
        proposal = original_review(game, one, two)
        teacher, pupil = host.roles(one, two)
        timing, error = preview(host, game, teacher, pupil)
        if error:
            raise ValueError(error)
        proposal["ww_time"] = timing
        proposal["fingerprint"] = host.journal.digest([proposal["fingerprint"], timing])
        return proposal

    @wraps(original_begin)
    def begin(game, proposal, **kwargs):
        with (
            world_lock(game),
            lesson_transaction(Cat, game, proposal["mentor"], proposal["pupil"]),
        ):
            uid = original_begin(game, proposal, **kwargs)
            if host.data(game)["sessions"][uid]["phase"] == "practice":
                bind(
                    host,
                    game,
                    proposal["mentor"],
                    proposal["pupil"],
                    uid,
                    proposal["ww_time"],
                )
            return uid

    @wraps(original_action)
    def action(game, teacher, pupil, s, command):
        if command == "trust_morning_reset":
            return request_reason(host, game, teacher, pupil, s)
        if command != "end" and s.get("ww_discussion_only") and command not in QUIET:
            return "This follow-up is a conversation about the earlier lesson. Plan physical training separately."
        if (
            command != "end"
            and not s.get(BIND)
            and not s.get("ww_discussion_only")
            and command not in QUIET
        ):
            return "There is no current practice arranged. You can discuss the earlier lesson, or ask for a new one when both cats are free."
        error = original_action(game, teacher, pupil, s, command)
        if error:
            return error
        if command in ("hunt_plan", "patrol_audience"):
            from .mentor_field_route import preview as field_preview

            return field_preview(game, teacher, pupil)
        if command in ("climb", "climb_request") and host.camp.scene(game)[
            "biome"
        ] not in ("forest", "wetlands"):
            return "This exercise needs a suitable low tree branch. Choose ground practice in this camp."
        if (
            command == "dusk"
            and s.get(BIND)
            and not any(row["period"] == "dusk" for row in s[BIND]["periods"])
        ):
            return preview(host, game, teacher, pupil, period="dusk", session=s["uid"])[
                1
            ]
        return ""

    @wraps(original_advance)
    def advance(game, teacher, pupil, uid, command, **kwargs):
        s = host.data(game)["sessions"].get(uid)
        if s is None:
            raise ValueError("That lesson is unavailable.")
        if command == "trust_morning_reset":
            with world_lock(game), lesson_transaction(Cat, game, teacher, pupil):
                request_fresh_start(
                    host, game, teacher, pupil, uid, kwargs.get("checkpoint")
                )
                reward(host, game, teacher, pupil, uid)
                return deepcopy(host.data(game)["sessions"][uid])
        needs_time = (
            command == "dusk"
            and s.get(BIND)
            and not any(row["period"] == "dusk" for row in s[BIND]["periods"])
        )
        timing, error = (
            preview(host, game, teacher, pupil, period="dusk", session=uid)
            if needs_time
            else (None, "")
        )
        if error:
            raise ValueError(error)
        with world_lock(game), lesson_transaction(Cat, game, teacher, pupil):
            original_advance(game, teacher, pupil, uid, command, **kwargs)
            if timing is not None:
                bind(host, game, teacher, pupil, uid, timing, shift=True)
            reward(host, game, teacher, pupil, uid)
            return deepcopy(host.data(game)["sessions"][uid])

    @wraps(original_pending)
    def pending(game, teacher, pupil):
        found = original_pending(game, teacher, pupil)
        value = host.data(game)
        if (
            found
            and value["sessions"][found]["clock"] == list(host.social.clock(game))
            and value["sessions"][found]["phase"] != "closed"
        ):
            return found
        for s in reversed(tuple(value["sessions"].values())):
            request = s.get(REQUEST)
            if (
                (s["mentor"], s["pupil"]) == (teacher.ID, pupil.ID)
                and s["player"] == game.clan.your_cat.ID
                and request
                and request["followup"] is None
                and tick(game) >= request["not_before"]
            ):
                return s["uid"]
        return found

    host.reason, host.review, host.begin = reason, review, begin
    host.action_reason, host.advance, host.pending = action, advance, pending
    host.choose, host.perform_attempt = choose, attempt
    host.ACTIONS["trust_morning_reset"] = "Arrange a later fresh-start discussion"
    host._ww_actual_lesson_time = True


def install_ui(cls, host):
    if getattr(cls, "_ww_actual_lesson_time", False):
        return
    original_draw, original_event = cls.draw, cls.process_event

    @wraps(original_draw)
    def draw(view):
        from .mentor_lesson_menu import rendering, hint

        try:
            with rendering(host, host_game()):
                result = original_draw(view)
                if view.uid and not view.closed:
                    view.text(
                        (20, 542, 625, 22),
                        hint(host.data(host_game())["sessions"][view.uid]),
                    )
        except (ValueError, KeyError, TypeError) as problem:
            view.error = str(problem)
            result = original_draw(view)
        view._ww_fresh_start = None
        if view.uid and view.closed and view.clan is host_game().clan:
            try:
                proposal = followup_review(
                    host, host_game(), view.teacher, view.pupil, view.uid
                )
            except ValueError:
                proposal = None
            if proposal is not None:
                view._ww_fresh_start = proposal
                view.action(
                    (20, 345, 625, 34),
                    "Ask to revisit the earlier lesson",
                    "fresh_start",
                )
        elif view.proposal is not None and "ww_time" in view.proposal:
            period = view.proposal["ww_time"]["period"]
            view.text(
                (20, 505, 625, 42),
                "If accepted, this extra lesson uses "
                + PERIOD_NAMES[period]
                + " for both cats. Required duties come first.",
            )
        return result

    @wraps(original_event)
    def event(view, event):
        import pygame_gui

        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and view.actions.get(getattr(event, "ui_element", None)) == "fresh_start"
        ):
            try:
                from scripts.cat.cats import Cat
                from integration.quarter_moon.acute_boundary import world_lock

                game = host_game()
                with (
                    world_lock(game),
                    lesson_transaction(Cat, game, view.teacher, view.pupil),
                ):
                    view.uid = followup(
                        host, game, view.teacher, view.pupil, view._ww_fresh_start
                    )
                view.error = ""
            except (ValueError, KeyError, TypeError) as problem:
                view.error = str(problem)
            view.draw()
            return True
        return original_event(view, event)

    cls.draw, cls.process_event = draw, event
    cls._ww_actual_lesson_time = True


def host_game():
    from scripts.game_structure import game

    return game

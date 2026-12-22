from copy import deepcopy
from hashlib import sha256
import random

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group, official
from .services import optional_callback, rank
from .play_options import manual_patrols

KEY = "ww_outing_invitations"
PERIODS = ("dawn", "daytime", "dusk", "night")


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def pending_patrol(screen, game):
    cached = getattr(screen, "in_progress_data", None)
    clan = game.clan
    if not isinstance(cached, dict) or clan is None or getattr(screen, "_ww_patrol_closed", False):
        return None
    if cached.get("patrol_stage") == "patrol_complete":
        return None
    if cached.get("_ww_patrol_clan_object", clan) is not clan or cached.get("current_moon", clan.age) != clan.age:
        return None
    weekly = bool(getattr(game, "_ww_weekly_loop_enabled", False))
    context = cached.get("_ww_patrol_context")
    if context is not None:
        week = (getattr(clan, "_ww_weekly_clock", None) or {}).get("week")
        if (context[0] is not clan or context[1] is not clan.your_cat
                or context[2:5] != (clan.age, week, weekly)):
            return None
    if "_ww_patrol_clock" in cached:
        now = ("week", tick(game)) if weekly else ("moon", clan.age)
        if cached["_ww_patrol_clock"] != now:
            return None
    patrol = cached.get("patrol_obj")
    for field, result in (("_ww_week_activity", "_ww_activity_result"),
                          ("_ww_personal_departure", "_ww_personal_time_result")):
        binding = getattr(patrol, field, None)
        if binding is None:
            continue
        if (binding.get("world", clan) is not clan
                or binding.get("player", clan.your_cat) is not clan.your_cat
                or ("tick" in binding and binding["tick"] != tick(game))
                or getattr(patrol, result, None) is not None):
            return None
    return cached


def provider(game, name):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path." + name
    return runtime.get(key) if key in getattr(runtime, "capabilities", {}) else None


def patrol_choices(game, people, requested):
    ranks = {rank(cat) for cat in people}
    if not ranks:
        return requested, ("hunting", "border", "training", "med")
    if ranks.intersection(("medicine cat", "medicine cat apprentice")):
        active = provider(game, "duty-active")
        choices = ("med",)
        if "medicine cat apprentice" in ranks and not (
            active and any(active(cat, game) for cat in people)
        ):
            choices = ("med", "hunting", "border")
        return requested if requested in choices else "med", choices
    return "general" if requested == "med" else requested, ("hunting", "border", "training")


def command(owner, game):

    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    if actor is None or group is None or owner.all_cats.get(actor.ID) is not actor:
        return None
    for role in ("leader", "deputy"):
        if rank(actor) == role and official(owner, game.clan, group, role) is actor:
            return role
    return None


def core_crews(owner, game):
    from .services import optional_callback

    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    if group is None or not actor.in_camp:
        return
    away = optional_callback(game, "native.camp.away_on_journey")
    used = {str(getattr(cat, "ID", cat)) for cat in game.patrolled}
    warriors = [
        cat for cat in owner.all_cats.values()
        if cat is not actor and cat.ID not in used
        and current_group(cat, game.clan) == group
        and rank(cat) in ("leader", "deputy", "warrior")
        and cat.in_camp and not cat.illnesses and not cat.not_working()
        and not cat.status.is_lost(group) and not cat.status.is_exiled(group)
        and not cat.status.is_shunned(group) and not (away and away(cat))
    ]
    prefer = optional_callback(game, "native.social.familiar.prefer")
    while warriors:
        size = 3 if len(warriors) > 4 else len(warriors)
        if prefer:
            prefer(warriors, size, lambda cat: 0, game)
        yield warriors[:size]
        warriors = warriors[size:]


def finish_core_patrols(owner, game):
    # The Warrior’s Path fills its own schedule after checking reserved duties.
    if not manual_patrols() or provider(game, "weekly-activities") is not None:
        return
    from scripts.game_structure.game.switches import Switch, switch_get_value, switch_set_value
    from scripts.events_module.patrol.patrol import Patrol
    from .coastal_patrols import automatic_choice

    previous = switch_get_value(Switch.patrol_category)
    switch_set_value(Switch.patrol_category, "clangen")
    try:
        for index, people in enumerate(core_crews(owner, game)):
            patrol = Patrol()
            kind = "border" if index % 2 else "hunting"
            try:
                patrol.setup_patrol(people, kind)
            except RuntimeError as exc:
                # Native patrols use an empty error when no encounter fits.
                if exc.args:
                    raise
                continue
            patrol.proceed_patrol(automatic_choice(patrol))
    finally:
        switch_set_value(Switch.patrol_category, previous)


def own_apprentices(actor, people):
    apps = [cat for cat in people if rank(cat) == "apprentice"]
    return (
        actor in people
        and rank(actor) in ("warrior", "deputy", "leader")
        and bool(apps)
        and all(cat is actor or cat in apps for cat in people)
        and all(str(getattr(cat, "mentor", "")) == actor.ID for cat in apps)
    )


def _state(game):
    actor = game.clan.your_cat
    value = (actor.history.beginning or {}).get(KEY)
    if value is None:
        return dict(
            schema=1, tick=tick(game), group=current_group(actor, game.clan), answers={}
        )
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or type(value.get("tick")) is not int
        or not 0 <= value["tick"] <= tick(game)
        or not isinstance(value.get("group"), str)
        or not isinstance(value.get("answers"), dict)
    ):
        raise ValueError(
            "The saved outing invitations need review. Their original record was preserved."
        )
    for row in value["answers"].values():
        if (
            not isinstance(row, dict)
            or row.get("status") not in ("approved", "declined")
            or not isinstance(row.get("cat"), str)
            or not isinstance(row.get("text"), str)
            or row.get("period") not in PERIODS
            or not isinstance(row.get("kind"), str)
        ):
            raise ValueError(
                "A saved outing reply needs review. Its original record was preserved."
            )
    if value["tick"] != tick(game) or value["group"] != current_group(actor, game.clan):
        return dict(
            value,
            tick=tick(game),
            group=current_group(actor, game.clan),
            answers={},
            previous=deepcopy(
                {key: value[key] for key in ("tick", "group", "answers")}
            ),
        )
    return value


def _key(cat, kind, period):
    return "|".join((cat.ID, kind, period))


def personal_category(game, category):
    actor = game.clan.your_cat
    return (
        category in ("lifegen", "date")
        and actor is not None
        and not actor.dead
        and not actor.faded
        and current_group(actor, game.clan) is not None
    )


def invitation_kind(kind, personal):
    return "personal:" + kind if personal else kind


def replies(game, people, kind, period, *, personal=False):
    state = _state(game)
    actor = game.clan.your_cat
    return [
        state["answers"].get(_key(cat, invitation_kind(kind, personal), period))
        for cat in people
        if cat is not actor
    ]


def dispatch(owner, game, people, *, personal=False):
    # Sending a crew from camp grants no authority over personal invitations.
    return not personal and (
        bool(command(owner, game))
        or (manual_patrols() and game.clan.your_cat not in people)
    )


def practice(game, people, kind, *, personal=False):
    if kind != "training" or personal:
        return False
    check = optional_callback(game, "native.training.practice")
    return bool(check and check(people))


def too_young(actor):
    return actor.moons < 6 or rank(actor) in ("newborn", "kitten")


def work_limit(actor, plans, period):
    # Finish required assignments before going on a personal outing.
    # Optional bookings still reserve their own time slot.
    required = [
        row for row in plans
        if actor.ID in row["participants"] and not row.get("optional")
        and row["status"] != "cancelled"
    ]
    pending = [row for row in required if row["status"] != "completed"]
    if pending:
        first = min(pending, key=lambda row: PERIODS.index(row["period"]))
        when = first["period"]
        focus = first["focus"]
        return f"Finish your assigned work first ({when} - {focus})."
    if any(row["period"] == period for row in required):
        return "You already used that time for your assigned work."
    if not required and (rank(actor) == "apprentice" or rank(actor).endswith(" apprentice")):
        return "Your mentor must assign this week’s duties before you arrange an extra outing."
    return ""


def personal_limit(game, period):
    actor = game.clan.your_cat
    if too_young(actor):
        return "Kits remain in camp until their apprentice ceremony."
    schedule = provider(game, "weekly-activities")
    value = schedule(game) if schedule else None
    return work_limit(actor, value["plans"], period) if value else ""


def error(owner, game, people, kind, period, *, consent=True, personal=False):

    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    if (
        group is None
        or owner.all_cats.get(getattr(actor, "ID", None)) is not actor
        or not getattr(actor, "in_camp", True)
        or getattr(game, "_ww_weekly_turn_processing", False)
    ):
        return "Only your available Clan character can arrange an outing."
    if not people or len({cat.ID for cat in people}) != len(people):
        return "Choose a patrol group."
    if any(
        owner.all_cats.get(cat.ID) is not cat
        or current_group(cat, game.clan) != group
        or not getattr(cat, "in_camp", True)
        or cat.not_working()
        for cat in people
    ):
        return "Choose available cats from your current Clan."
    if period not in PERIODS:
        return "Choose a free time for this outing."
    if actor in people and too_young(actor):
        return personal_limit(game, period)
    independent = practice(game, people, kind, personal=personal)
    if kind == "training" and not independent:
        if not own_apprentices(actor, people):
            return "Only a mentor can arrange training for their own apprentices. " + (
                "Join your mentor’s assigned session in This week."
                if provider(game, "weekly-activities") is not None
                else "Your mentor must lead your training."
            )
        if provider(game, "weekly-activities") is not None:
            return "Choose the lesson for your apprentice group in This week, then begin its training session."
        return ""
    if dispatch(owner, game, people, personal=personal):
        if independent or actor in people:
            check = provider(game, "free-outing-error")
            if check is not None:
                return check(owner, game, people, kind, period) or ""
        return ""
    if actor not in people:
        if personal:
            return "Your character must attend a personal outing."
        return "Only the Clan’s leader or deputy can dispatch other cats. " + (
            "Join an assigned group in This week, or arrange an outing that you attend."
            if provider(game, "weekly-activities") is not None
            else "Arrange an outing that you attend."
        )
    check = provider(game, "free-outing-error")
    if check is not None and (reason := check(owner, game, people, kind, period)):
        return reason

    if any(
        cat is not actor
        and (rank(cat) == "apprentice" or rank(cat).endswith(" apprentice"))
        and str(getattr(cat, "mentor", "")) != actor.ID
        for cat in people
    ):
        return "Another apprentice needs their mentor’s assigned group. Invite an available adult instead."
    if consent:
        answers = replies(game, people, kind, period, personal=personal)
        if any(row is None for row in answers):
            return "Ask your companions before beginning this free-time outing."
        if any(row["status"] == "declined" for row in answers):
            return "A companion declined. Respect their answer and choose another willing group or time."
    return ""


def invite(owner, game, people, kind, period, *, personal=False):
    reason = error(owner, game, people, kind, period, consent=False, personal=personal)
    if reason:
        raise ValueError(reason)
    if dispatch(owner, game, people, personal=personal) or (
        kind == "training" and not practice(game, people, kind, personal=personal)
    ):
        return [], False
    actor = game.clan.your_cat
    state = deepcopy(_state(game))
    kind = invitation_kind(kind, personal)
    changed = False
    for cat in people:
        if cat is actor or _key(cat, kind, period) in state["answers"]:
            continue
        relation = cat.relationships.get(actor.ID)
        feeling = (
            sum(getattr(relation, name, 0) for name in ("like", "trust", "comfort")) / 3
        )
        chance = 0.65 + feeling / 250
        trait = str(cat.personality.trait)
        if trait in ("cold", "grumpy", "insecure", "strict", "reserved"):
            chance -= 0.15
        if trait in ("friendly", "playful", "loyal", "adventurous"):
            chance += 0.1
        mood = str(getattr(cat, "mood", "")).casefold()
        if mood in ("tired", "angry", "upset", "grumpy"):
            chance -= 0.2
        seed = f"{game.clan.name}|{tick(game)}|{state['group']}|{actor.ID}|{_key(cat, kind, period)}"
        accepted = random.Random(
            int.from_bytes(sha256(seed.encode()).digest(), "big")
        ).random() < max(0.1, min(0.95, chance))
        text = (
            f"{cat.name} agrees to come with you."
            if accepted
            else f"{cat.name} declines your invitation and chooses to stay in camp."
        )
        state["answers"][_key(cat, kind, period)] = dict(
            cat=cat.ID,
            kind=kind,
            period=period,
            status="approved" if accepted else "declined",
            text=text,
        )
        changed = True
    if changed:
        if actor.history.beginning is None:
            actor.history.beginning = {}
        actor.history.beginning[KEY] = state

    return replies(game, people, kind, period), changed


def date_error(owner, game, people, period, *, allow_npc=False):

    actor = game.clan.your_cat
    if actor not in people:
        if allow_npc:
            from .patrol_dispatch import preview

            try:
                preview(game, owner, people, "date")
            except ValueError as reason:
                return str(reason)
            return ""
        return "Your character must attend their own date."
    return error(owner, game, [actor], "date", period, consent=False, personal=True)


def guard(patrol, game, owner, people, kind, category):
    if category == "date":
        from .patrol_dispatch import checked

        if checked(patrol, game, people) is not None:
            return
    dream = getattr(patrol, "_ww_dream_date", None)
    if category == "date" and dream is not None:
        from .dream_dates import checked

        checked(dream, game, people)
        return
    personal = personal_category(game, category)
    if category != "clangen" and not personal:
        return
    period = getattr(patrol, "_ww_activity_period", None) or "daytime"
    if personal and category == "date":
        if reason := date_error(owner, game, people, period):
            raise RuntimeError(reason)
        return
    from .mentor_field_route import authorized as mentor_approved

    if mentor_approved(patrol, owner, game, people, kind):
        return
    authorized = provider(game, "assigned-patrol-execution")
    if authorized is not None and authorized(patrol, owner, game, people, kind):
        return
    if reason := error(owner, game, people, kind, period, personal=personal):
        raise RuntimeError(reason)

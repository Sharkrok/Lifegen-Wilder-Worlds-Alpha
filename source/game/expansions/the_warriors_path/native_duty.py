from html import escape
from functools import wraps
import random
import re


_TICK_INCIDENT = re.compile(r"\bticks?\b|tick[ _-]?(?:fever|bite)", re.I)


def filter_events(native):

    @wraps(native)
    def filtered(
        possible_events,
        main_cat,
        random_cat,
        other_clan,
        sub_types=None,
        allowed_events=None,
        excluded_events=None,
        ignore_subtyping=False,
        reduction_avoidance_chance=1,
        **kwargs,
    ):
        game, count = _capability("duty-count")
        active = None
        excluded = excluded_events
        while True:
            event, actor = native(
                possible_events,
                main_cat,
                random_cat,
                other_clan,
                sub_types,
                allowed_events,
                excluded,
                ignore_subtyping,
                reduction_avoidance_chance,
                **kwargs,
            )
            if event is None or count is None:
                return event, actor

            text = " ".join(
                str(getattr(event, key, "")) for key in ("text_template", "event_id")
            )
            if not _TICK_INCIDENT.search(text):
                return event, actor
            if active is None:
                active = count(game, main_cat)
            if not active or random.random() < 0.65**active:
                return event, actor
            identifier = event.event_id
            if excluded and identifier in excluded:
                return None, random_cat
            excluded = [*(excluded or ()), identifier]

    return filtered


def _capability(name):
    from scripts.game_structure import game

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path." + name
    return game, runtime.get(
        key
    ) if runtime is not None and key in runtime.capabilities else None


def _dirty():
    from scripts.game_structure.game.switches import Switch, switch_set_value

    switch_set_value(Switch.saved_clan, False)


def short_event(event, displayed):
    game, assign = _capability("duty-assign")
    if assign is not None:
        actor, other = event.main_cat, getattr(event, "random_cat", None)
        participants = [(actor, other)]
        if (
            getattr(event, "event_id", "") == "gen_misc_any_apprentice4"
            and other is not None
            and other is not actor
        ):
            participants.append((other, actor))
        original_text = str(displayed.text)
        assignments = [
            text
            for main, peer in participants
            if (
                text := assign(
                    event,
                    main,
                    peer,
                    game,
                    rendered_text=original_text,
                    include_reason=False,
                )
            )
        ]
        if assignments:
            displayed.text += " " + " ".join(assignments)
            for cat in (actor, other):
                if cat is None:
                    continue
                duty = (cat.history.beginning or {}).get("brook_tick_duty", {})
                authority = (
                    duty.get("authority_id")
                    if duty.get("source_event_id") == event.event_id
                    else None
                )
                if authority and authority not in displayed.cats_involved:
                    displayed.cats_involved.append(authority)
            _dirty()


def expire():
    game, service = _capability("duty-expire")
    if service is not None and service(game):
        _dirty()


def guard_patrol(cats, patrol_type):
    game, allowed = _capability("duty-patrol-allowed")
    from wilder_worlds_core.medical_care import contagious
    if any(contagious(cat) for cat in cats):
        raise RuntimeError("Cats in isolation cannot go on patrol.")
    if allowed is None:
        return
    from scripts.game_structure.game.switches import Switch, switch_get_value

    category = switch_get_value(Switch.patrol_category)
    if any(not allowed(cat, patrol_type, category, game) for cat in cats):
        raise RuntimeError("Cats on tick duty may only join herb-gathering patrols.")


def patrol_pools(patrol, pools):
    from wilder_worlds_core.patrol_dispatch import varied_patrols

    game, active = _capability("duty-active")
    if active is not None and any(active(cat, game) for cat in patrol.patrol_cats):
        pools = tuple(
            [event for event in pool if "herb_gathering" in event.types]
            for pool in pools
        )
    return varied_patrols(game, patrol, pools)


def patrol_selection(screen):
    game, allowed = _capability("duty-patrol-allowed")
    if allowed is None:
        return
    from scripts.game_structure.game.switches import Switch, switch_get_value

    category = switch_get_value(Switch.patrol_category)
    patrol_type = screen.patrol_type
    if category == "clangen" and not getattr(screen.patrol_obj, "_ww_week_activity", None):
        from wilder_worlds_core.patrol_authority import patrol_choices

        patrol_type, _ = patrol_choices(game, screen.current_patrol, patrol_type)

    from wilder_worlds_core.medical_care import contagious

    def selectable(cat):
        if contagious(cat):
            return False
        starts_herb_patrol = (
            category == "clangen" and cat.status.rank.is_any_medicine_rank()
        )
        return allowed(
            cat, "med" if starts_herb_patrol else patrol_type, category, game
        )

    screen.able_cats = [cat for cat in screen.able_cats if selectable(cat)]
    screen.current_patrol = [
        cat
        for cat in screen.current_patrol
        if not contagious(cat) and allowed(cat, patrol_type, category, game)
    ]
    if screen.selected_cat is not None and not selectable(screen.selected_cat):
        screen.selected_cat = None
        screen.update_selected_cat()
        screen.elements["add_remove_cat"].disable()
    from .activity_native import selection

    selection(screen, game)


def thought(cat):
    game, summary = _capability("duty-summary")
    if summary and summary(cat, game):
        from .duty import DUTY_THOUGHT

        cat.thought = DUTY_THOUGHT


def profile(cat, text):
    game, summary = _capability("duty-summary")
    duty = summary(cat, game, profile=True) if summary else ""
    return text.rstrip() + "\n" + escape(duty) + "\n" if duty else text


def camp_positions(screen):
    game, active = _capability("duty-active")
    from wilder_worlds_core.medical_care import wards
    beds = wards(game)
    # Patients stay inside. Healthy apprentices use the warriors’ side during overflow.
    for identifier in beds:
        screen.taken_spaces.pop(identifier, None)
    screen.cats_in_camp = [cat for cat in screen.cats_in_camp if cat.ID not in beds]
    if "overflow" in beds.values() and screen.layout.get("warrior place"):
        from copy import deepcopy
        spaces = deepcopy(screen.layout)
        for cat in screen.cats_in_camp:
            if cat.status.rank.is_any_apprentice_rank():
                cat.placement, base = screen.choose_nonoverlapping_positions(spaces, ["warrior place"], [1])
                screen.taken_spaces[cat.ID] = base
    if active is None or not screen.layout.get("medicine place"):
        return
    from copy import deepcopy

    for cat in screen.cats_in_camp:
        if active(cat, game):
            screen.taken_spaces.pop(cat.ID, None)
            cat.placement, base = screen.choose_nonoverlapping_positions(
                deepcopy(screen.layout), ["medicine place"], [1]
            )
            screen.taken_spaces[cat.ID] = base

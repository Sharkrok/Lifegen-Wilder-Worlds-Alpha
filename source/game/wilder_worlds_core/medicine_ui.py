from contextlib import contextmanager
from functools import wraps
from html import escape
from types import SimpleNamespace
from wilder_worlds_core.medical_care import (
    capture_den_view,
    restore_den_view,
    residents,
    presence_scope,
)


def capacity(owner, game, patient, native, amount_per_med):
    population = residents(owner, game, patient)
    with presence_scope(game, population):
        return native(population, amount_per_med, _ww_residence_bound=True)


def clinic_clan(game):

    clan = game.clan
    player = clan.your_cat
    if player is not None and str(player.status.group) == "other_clan":
        for neighbor in clan.all_other_clans:
            if str(neighbor.group_ID) == str(player.status.group_ID):
                return SimpleNamespace(displayname=escape(str(neighbor.name)))
    return clan


def local(cat, owner, game):
    return (
        cat is not None
        and owner.all_cats.get(str(cat.ID)) is cat
        and any(
            cat is resident for resident in residents(owner, game, game.clan.your_cat)
        )
    )


def clicked_target(targets, widget):
    return next(
        (
            target
            for target in targets
            if widget is target or widget is getattr(target, "button", None)
        ),
        None,
    )


@contextmanager
def render_scope(owner, game):
    population = residents(owner, game, game.clan.your_cat)
    supply = game.clan.herb_supply
    required = supply.required_herb_count
    try:
        supply.set_required_herb_count(len(population))
        with presence_scope(game, population):
            yield
    finally:
        supply.required_herb_count = required


def install_herb_window(cls):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    from integration.quarter_moon.acute_boundary import world_lock
    from .residence_resources import key

    initialize, update, process_event = cls.__init__, cls.update, cls.process_event

    def frame():
        clan = game.clan
        return clan, getattr(clan, "your_cat", None), key(game)

    @wraps(initialize)
    def enter(window):
        with world_lock(game):
            if getattr(game.clan, "your_cat", None) is None:
                initialize(window)
            else:
                with render_scope(Cat, game):
                    initialize(window)
            window._ww_herb_frame = frame()

    def current(window):
        if not window.alive():
            return False
        opened = getattr(window, "_ww_herb_frame", None)
        if opened is not None and opened != frame():
            window.kill()
            return False
        return True

    @wraps(update)
    def refresh(window, delta):
        if current(window):
            return update(window, delta)

    @wraps(process_event)
    def event(window, event):
        return process_event(window, event) if current(window) else True

    cls.__init__, cls.update, cls.process_event = enter, refresh, event


def install(cls):
    if getattr(cls, "_ww_physical_medicine", False):
        return
    from scripts.game_structure import game
    from scripts.cat.cats import Cat
    from integration.quarter_moon.acute_boundary import world_lock
    from integration.quarter_moon.clock import Calendar
    from .residence_resources import key

    original_entry, original_exit = cls.screen_switches, cls.exit_screen
    original_use, original_event = cls.on_use, cls.handle_event
    original_display_save = cls.display_change_save
    original_display_rebuild = getattr(cls, "display_change_rebuild", None)

    def frame():
        clan = game.clan
        population = residents(Cat, game, clan.your_cat)
        identities = tuple(
            (
                id(cat),
                str(cat.ID),
                str(cat.name),
                str(cat.status.rank),
                cat.experience,
                tuple(
                    (getattr(skill, "path", None), getattr(skill, "points", None))
                    for skill in (cat.skills.primary, cat.skills.secondary)
                ),
                tuple(
                    sorted(
                        (name, row.get("severity"))
                        for name, row in cat.illnesses.items()
                    )
                ),
                tuple(
                    sorted(
                        (name, row.get("severity"))
                        for name, row in cat.injuries.items()
                    )
                ),
                tuple(
                    sorted(
                        (name, row.get("born_with"), row.get("moons_until"))
                        for name, row in cat.permanent_condition.items()
                    )
                ),
            )
            for cat in population
        )
        return (
            clan,
            clan.your_cat,
            game._wilder_worlds_runtime,
            clan.herb_supply,
            Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None)),
            key(game),
            identities,
            tuple(sorted(clan.herb_supply.entire_supply.items())),
        )

    def close(screen):
        if getattr(screen, "_ww_medicine_visible", False):
            screen._ww_medicine_visible = False
            label = getattr(screen, "_ww_medicine_scope_label", None)
            if label is not None:
                label.kill()
                screen._ww_medicine_scope_label = None
            original_exit(screen)

    def clinic(frame):

        return (*map(id, frame[:4]), frame[5])

    def view(screen):
        return clinic(screen._ww_medicine_frame), capture_den_view(screen)

    def restore_view(screen, previous):
        owner, saved_view = previous
        if owner == clinic(screen._ww_medicine_frame):
            restore_den_view(screen, saved_view)

    @wraps(original_display_save)
    def display_save(screen):
        state = original_display_save(screen)
        if getattr(screen, "_ww_medicine_visible", False):
            state["ww_medicine_view"] = view(screen)
        return state

    def display_rebuild(screen, state):
        if original_display_rebuild is None:
            screen.screen_switches()
        else:
            original_display_rebuild(screen, state)
        previous = state.pop("ww_medicine_view", None)
        if previous is not None and getattr(screen, "_ww_medicine_visible", False):
            restore_view(screen, previous)

    @wraps(original_entry)
    def enter(screen, *, keep_view=False):
        lock = world_lock(game)
        if not lock.acquire(blocking=False):
            close(screen)
            return
        try:
            previous = (
                view(screen)
                if keep_view and getattr(screen, "_ww_medicine_visible", False)
                else None
            )
            close(screen)
            screen.open_tab = "cats"
            with render_scope(Cat, game):
                original_entry(screen)
            if key(game).startswith("ww_journey_v1:"):
                import pygame
                from scripts.ui.scale import ui_scale
                from scripts.game_structure.screen_settings import MANAGER
                from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
                from scripts.ui.theme import get_text_box_theme

                screen._ww_medicine_scope_label = UITextBoxTweaked(
                    "Traveling party",
                    ui_scale(pygame.Rect(108, 61, 340, 34)),
                    manager=MANAGER,
                    object_id=get_text_box_theme("#text_box_30_horizleft"),
                )
            screen._ww_medicine_frame = frame()
            screen._ww_medicine_visible = True
            if previous is not None:
                restore_view(screen, previous)
        finally:
            lock.release()

    def current(screen):
        return (
            getattr(screen, "_ww_medicine_visible", False)
            and getattr(screen, "_ww_medicine_frame", None) == frame()
        )

    @wraps(original_use)
    def use(screen):
        lock = world_lock(game)
        if not lock.acquire(blocking=False):
            close(screen)
            return
        try:
            if not current(screen):
                enter(screen, keep_view=True)
            return original_use(screen)
        finally:
            lock.release()

    @wraps(original_event)
    def event(screen, event):
        widget = getattr(event, "ui_element", None)
        if widget is not None and hasattr(widget, "alive") and not widget.alive():
            return True
        lock = world_lock(game)
        if not lock.acquire(blocking=False):
            close(screen)
            return True
        try:
            if not current(screen):
                enter(screen, keep_view=True)
                return True
            targets = list(getattr(screen, "cat_buttons", {}).values())
            medic = getattr(screen, "med_cat", None)
            if medic is not None:
                targets.append(medic)
            target = clicked_target(targets, widget)
            if target is not None and not local(target.return_cat_object(), Cat, game):
                enter(screen, keep_view=True)
                return True
            with render_scope(Cat, game):
                return original_event(screen, event)
        finally:
            lock.release()

    def wrap_display(original):
        @wraps(original)
        def display(screen, *args, **kwargs):
            with render_scope(Cat, game):
                return original(screen, *args, **kwargs)

        return display

    for method in ("update_med_cat", "update_sick_cats", "draw_med_den"):
        setattr(cls, method, wrap_display(getattr(cls, method)))
    cls.screen_switches = enter
    cls.exit_screen = close
    cls.on_use = use
    cls.handle_event = event
    cls.display_change_save = display_save
    cls.display_change_rebuild = display_rebuild
    cls._ww_physical_medicine = True

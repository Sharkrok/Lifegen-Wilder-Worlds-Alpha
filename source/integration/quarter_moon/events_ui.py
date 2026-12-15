from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import wraps

from .clock import Calendar, WEEKS_PER_MOON
from .display import age_suffix
from wilder_worlds_core.clan_foundation import current_age


def clan_age_parts(clan, cats):
    import i18n

    week = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None)).week
    fraction = (
        i18n.t(
            "general.weekly_age_suffix",
            weeks=i18n.t("general.weeks_elapsed", count=week),
        )
        if week
        else ""
    )
    return i18n.t("general.moons_age", count=current_age(clan, cats)), fraction


def _tick(game):
    return Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)).tick


@dataclass
class MoonRun:
    clan: object
    player: object
    start: int
    weeks: list = field(default_factory=list)
    queued: bool = False

    def current(self, game):
        return (
            game.clan is self.clan
            and self.player is game.clan.your_cat
            and _tick(game) == self.start + len(self.weeks)
        )

    def record(self, game):
        self.queued = False
        if (
            self.clan is not game.clan or self.player is not game.clan.your_cat
            or len(self.weeks) >= WEEKS_PER_MOON
            or _tick(game) != self.start + len(self.weeks) + 1
        ):
            return False
        if self.weeks:
            from wilder_worlds_core.childhood import past_event

            when = self.start + len(self.weeks)
            self.weeks[-1] = tuple(
                past_event(event, self.player.ID, when) for event in self.weeks[-1]
            )
        # Each turn starts a fresh list. Keep this one live until then so choices
        # made during a pause can replace their invitations with the outcome.
        self.weeks.append(game.cur_events_list)
        self.queued = len(self.weeks) < WEEKS_PER_MOON and not self.player.dead
        return True


def _run(screen, game):
    run = getattr(screen, "_ww_moon_run", None)
    if run and run.current(game):
        return run
    return None


@contextmanager
def _feed(screen, game):
    # The simulation and Journal must only process the new week once.
    run = _run(screen, game)
    if run is None or len(run.weeks) < 2 or getattr(screen, "_ww_reading_moon", False):
        yield
        return
    latest = game.cur_events_list
    screen._ww_reading_moon = True
    game.cur_events_list = [event for week in run.weeks[:-1] for event in week] + latest
    try:
        yield
    finally:
        game.cur_events_list = latest
        screen._ww_reading_moon = False


def _buttons(screen, game):
    from integration.core_features.buttons import button

    if getattr(screen, "_ww_week_button", None) is not screen.timeskip_button:
        screen.timeskip_button.kill()
        screen.timeskip_button = button(
            (230, 223, 97, 30), "Skip week", screen.event_screen_container,
            tooltip="Advance one week.",
        )
        screen._ww_week_button = screen.timeskip_button
        screen._ww_moon_button = button(
            (332, 223, 98, 30), "Skip moon", screen.event_screen_container,
            tooltip="Advance four weeks and read their events together. Stops for your choices.",
        )
    run = _run(screen, game)
    done = len(run.weeks) if run else 0
    screen._ww_moon_button.set_text(
        f"{WEEKS_PER_MOON - done} left" if 0 < done < WEEKS_PER_MOON else "Skip moon"
    )


def _request_week(screen):
    import pygame
    import pygame_gui

    # Go through the outermost handler so ceremonies and assignments get a turn.
    screen.handle_event(pygame.event.Event(
        pygame_gui.UI_BUTTON_PRESSED, ui_element=screen.timeskip_button,
    ))


def _blocked(screen):
    from scripts.game_structure.game.switches import Switch, switch_get_value

    return (
        screen.display_change_blocked
        or not screen.timeskip_button.is_enabled
        or switch_get_value(Switch.window_open)
        or bool(switch_get_value(Switch.windows_dict))
    )


def _install_skip(owner, game):
    original_handle = owner.handle_event
    original_done = owner.timeskip_done
    original_use = owner.on_use
    original_lists = owner.update_display_events_lists
    original_exit = owner.exit_screen

    @wraps(original_handle)
    def handle(screen, event):
        import pygame_gui

        if not getattr(game, "_ww_weekly_loop_enabled", False):
            return original_handle(screen, event)

        element = getattr(event, "ui_element", None)
        if element is not None and element is getattr(screen, "_ww_moon_button", None):
            if event.type == pygame_gui.UI_BUTTON_PRESSED and not _blocked(screen):
                run = _run(screen, game)
                if run is None or len(run.weeks) == WEEKS_PER_MOON:
                    screen._ww_moon_run = MoonRun(game.clan, game.clan.your_cat, _tick(game))
                else:
                    run.queued = False
                _request_week(screen)
            return
        if event.type == pygame_gui.UI_BUTTON_START_PRESS and element is screen.timeskip_button:
            if not _blocked(screen):
                screen._ww_moon_run = None
        return original_handle(screen, event)

    @wraps(original_lists)
    def lists(screen, *args, **kwargs):
        with _feed(screen, game):
            return original_lists(screen, *args, **kwargs)

    @wraps(original_done)
    def done(screen):
        run = getattr(screen, "_ww_moon_run", None)
        if run and not run.record(game):
            screen._ww_moon_run = None
        return original_done(screen)

    @wraps(original_use)
    def use(screen):
        run = getattr(screen, "_ww_moon_run", None)
        queued = run is not None and run.queued
        result = original_use(screen)
        if queued and run.queued and run is _run(screen, game):
            run.queued = False
            if not _blocked(screen) and not run.player.dead:
                _request_week(screen)
        return result

    @wraps(original_exit)
    def leave(screen, *args, **kwargs):
        run = getattr(screen, "_ww_moon_run", None)
        if run:
            run.queued = False
        return original_exit(screen, *args, **kwargs)

    owner.handle_event = handle
    owner.update_display_events_lists = lists
    owner.timeskip_done = done
    owner.on_use = use
    owner.exit_screen = leave


def install(owner, game):
    _install_skip(owner, game)
    original = owner.update_events_display

    @wraps(original)
    def update(screen, *args, **kwargs):
        if (
            getattr(game, "_ww_weekly_release", None) is not None
            and getattr(game, "clan", None) is not None
            and getattr(game, "_ww_weekly_active_clan_id", None) != id(game.clan)
        ):
            from .production import ensure_active

            ensure_active(game)
        with _feed(screen, game):
            result = original(screen, *args, **kwargs)
        if not getattr(game, "_ww_weekly_loop_enabled", False):
            return result
        import i18n

        age, fraction = clan_age_parts(game.clan, game.cat_class.all_cats)
        screen.clan_info["season"].set_text(
            i18n.t(
                "general.weekly_calendar",
                season=i18n.t("general." + game.clan.current_season),
                age=age,
                fraction=fraction,
            )
        )
        cat = game.clan.your_cat
        if cat.moons >= 0:
            screen.clan_info["age"].set_text(
                i18n.t(
                    "general.weekly_player_age",
                    age=i18n.t("general.moons_age", count=cat.moons),
                    fraction=age_suffix(cat),
                )
            )
        _buttons(screen, game)
        from wilder_worlds_core.hub_ui import refresh

        refresh(screen, game)
        return result

    owner.update_events_display = update

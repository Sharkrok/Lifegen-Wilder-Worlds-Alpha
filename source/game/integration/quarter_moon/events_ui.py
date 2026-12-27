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
    food_notes: dict = field(default_factory=dict)
    retry_pending: bool = False

    def current(self, game):
        return (
            game.clan is self.clan
            and self.player is game.clan.your_cat
            and _tick(game) == self.start + len(self.weeks)
        )

    def record(self, game):
        self.queued = False
        self.retry_pending = False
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
        from wilder_worlds_core.hunting_log import key

        self.food_notes[len(self.weeks)] = (key(game), getattr(game, "freshkill_event_list", ()))
        from wilder_worlds_core.event_records import current_prompt

        self.queued = (
            len(self.weeks) < WEEKS_PER_MOON and not self.player.dead
            and not any(current_prompt(event, self.player.ID, self.start + len(self.weeks))
                        for event in game.cur_events_list)
        )
        return True


    def saved_feed(self, clan):
        if clan is not self.clan or self.player is not clan.your_cat:
            return None
        elapsed = Calendar.load(clan.age, clan._ww_weekly_clock).tick - self.start
        # An autosave runs inside the turn, before timeskip_done records it.
        # The last week already has its own live copy in events.json.
        if not (1 <= elapsed <= WEEKS_PER_MOON and elapsed in (len(self.weeks), len(self.weeks) + 1)):
            return None
        from wilder_worlds_core.childhood import past_event

        past = [
            [past_event(event, self.player.ID, self.start + i).to_dict() for event in week]
            for i, week in enumerate(self.weeks[:elapsed - 1], 1)
        ]
        return dict(schema=1, player=self.player.ID, clan=clan.name, start=self.start, past=past)


def _select_run(screen, game, run):
    from weakref import ref

    screen._ww_moon_run = run
    # The save writer can read this screen's progress without keeping the
    # screen, its cats or the previous Clan alive.
    game.clan._ww_moon_view = ref(run) if run else None
    game.clan._ww_loaded_moon_feed = None


def _resume(screen, game, feed):
    from scripts.event_class import Single_Event
    from wilder_worlds_core.event_records import _at_current_week

    if not _at_current_week(feed, game.clan):
        _select_run(screen, game, None)
        return
    run = MoonRun(game.clan, game.clan.your_cat, feed["start"])
    for week in feed["past"]:
        run.weeks.append(tuple(Single_Event.from_dict(row, game.cat_class) for row in week))
    run.weeks.append(game.cur_events_list)
    _select_run(screen, game, run)


def _run(screen, game):
    feed = getattr(game.clan, "_ww_loaded_moon_feed", None)
    if feed is not None:
        _resume(screen, game, feed)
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
            tooltip="Skip a moon or finish its remaining weeks. Stops when you need to make a choice.",
        )
    run = _run(screen, game)
    done = len(run.weeks) if run else 0
    remaining = WEEKS_PER_MOON - done
    label = "Skip moon"
    if 0 < remaining < WEEKS_PER_MOON:
        label = "Skip 1 week" if remaining == 1 else f"Skip {remaining} weeks"
    screen._ww_moon_button.set_text(label)


def pause_for_calendar(screen, game):
    run = _run(screen, game)
    if run is None or not run.queued or run.player.dead:
        return False
    # This is the gap between two weeks of one skip. A visit can take
    # several frames, so only its Finish button should request the next week.
    worker = getattr(screen, "events_thread", None)
    if worker is not None and worker.is_alive():
        return False
    if screen._before_time_advance():
        run.queued = False
        return True
    return False


def _request_week(screen):
    import pygame
    import pygame_gui

    # Go through the outermost handler so ceremonies and assignments get a turn.
    previous = getattr(screen, "events_thread", None)
    screen.handle_event(pygame.event.Event(
        pygame_gui.UI_BUTTON_PRESSED, ui_element=screen.timeskip_button, _ww_from_moon=True,
    ))
    worker = getattr(screen, "events_thread", None)
    return worker is not None and worker is not previous


def _blocked(screen):
    from scripts.game_structure.game.switches import Switch, switch_get_value

    return (
        screen.display_change_blocked
        or not screen.timeskip_button.is_enabled
        or switch_get_value(Switch.window_open)
        or bool(switch_get_value(Switch.windows_dict))
    )


def _clear_progress(screen):
    window = getattr(screen, "_ww_moon_progress", None)
    if window is not None:
        screen._ww_moon_progress = None
        window.kill()


def _show_progress(screen, run, worker):
    import pygame
    import pygame_gui
    from scripts.ui.scale import ui_scale
    from scripts.ui.event_load_animation import EventLoadingAnimation
    from scripts.ui.windows.window_base_class import GameWindow

    window = getattr(screen, "_ww_moon_progress", None)
    if window is None:
        window = GameWindow(
            ui_scale(pygame.Rect(350, 300, 100, 100)),
            window_display_title="Skip moon", object_id="#loading_window", back_button=False,
        )
        screen._ww_moon_progress = window
        window.frames = EventLoadingAnimation.load_images()
        window.phase = 0
        window.moon = pygame_gui.elements.UIImage(
            ui_scale(pygame.Rect(0, 0, 100, 100)), window.frames[0], container=window
        )
    # Each week advances one quarter of the moon. A slow week holds
    # its last frame until the next week actually starts.
    quarter = len(window.frames) // WEEKS_PER_MOON
    phase = len(run.weeks) * quarter + min(quarter - 1, int(worker.get_time_from_start() * 8))
    if window.phase < phase < len(window.frames):
        window.phase = phase
        window.moon.set_image(window.frames[phase])


def _install_loading(owner):
    original = getattr(owner, "loading_screen_on_use", None)
    if original is None:
        return

    @wraps(original)
    def loading(screen, worker, finish, loading_screen_pos=None, delay=0.7):
        run = getattr(screen, "_ww_moon_run", None)
        if (
            run and len(run.weeks) < WEEKS_PER_MOON
            and worker is not None and worker is screen.events_thread
        ):
            if worker.is_alive():
                _show_progress(screen, run, worker)
            delay = float("inf")
        return original(screen, worker, finish, loading_screen_pos, delay)

    owner.loading_screen_on_use = loading


def _continue_moon(screen, game, run):
    if run.player.dead:
        run.queued = False
        return
    worker = getattr(screen, "events_thread", None)
    if worker is not None and (worker.is_alive() or getattr(screen, "work_done", {}).get(worker.name, False)):
        return
    if _blocked(screen):
        # The progress window belongs to the skip itself. Clear it before
        # checking for an actual decision so it cannot cover a new prompt.
        _clear_progress(screen)
        if _blocked(screen):
            if run.retry_pending:
                run.queued = False
            else:
                run.retry_pending = True
            return
    run.queued = False
    if _request_week(screen):
        run.retry_pending = False
        return
    # A synthetic press can arrive while the previous turn releases its UI.
    # Retry once if there is still no worker, choice or Gathering to attend.
    if not _blocked(screen) and not getattr(game, "_gathering_island_scene", None) and not run.retry_pending:
        run.retry_pending = True
        run.queued = True


def _install_skip(owner, game):
    _install_loading(owner)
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
        if element is not None and element is getattr(screen, "_ww_alert_button", None):
            if event.type == pygame_gui.UI_BUTTON_START_PRESS and not _blocked(screen):
                from wilder_worlds_core import clan_alerts

                clan_alerts.show(screen)
            return
        if element is not None and element is getattr(screen, "_ww_moon_button", None):
            if event.type == pygame_gui.UI_BUTTON_PRESSED and not _blocked(screen):
                run = _run(screen, game)
                if run is None or len(run.weeks) == WEEKS_PER_MOON:
                    run = MoonRun(game.clan, game.clan.your_cat, _tick(game))
                    _select_run(screen, game, run)
                run.retry_pending = False
                _continue_moon(screen, game, run)
            return
        if (
            event.type == pygame_gui.UI_BUTTON_PRESSED and element is screen.timeskip_button
            and not getattr(event, "_ww_from_moon", False) and not _blocked(screen)
        ):
            _select_run(screen, game, None)
        return original_handle(screen, event)

    @wraps(original_lists)
    def lists(screen, *args, **kwargs):
        with _feed(screen, game):
            result = original_lists(screen, *args, **kwargs)
        from .event_groups import group_visible

        group_visible(screen, game)
        return result

    @wraps(original_done)
    def done(screen):
        run = getattr(screen, "_ww_moon_run", None)
        if run and not run.record(game):
            _select_run(screen, game, None)
        return original_done(screen)

    @wraps(original_use)
    def use(screen):
        run = getattr(screen, "_ww_moon_run", None)
        queued = run is not None and run.queued
        try:
            result = original_use(screen)
            if queued and run.queued and run is _run(screen, game):
                _continue_moon(screen, game, run)
        except Exception:
            _clear_progress(screen)
            raise
        worker = getattr(screen, "events_thread", None)
        if not (run and run.queued) and not (
            worker and (worker.is_alive() or screen.work_done.get(worker.name))
        ):
            _clear_progress(screen)
        return result

    @wraps(original_exit)
    def leave(screen, *args, **kwargs):
        alerts = getattr(screen, "_ww_alert_window", None)
        if alerts is not None:
            alerts.kill()
        _clear_progress(screen)
        run = getattr(screen, "_ww_moon_run", None)
        if run:
            run.queued = False
        return original_exit(screen, *args, **kwargs)

    owner.handle_event = handle
    owner.update_display_events_lists = lists
    owner.timeskip_done = done
    owner.on_use = use
    owner.exit_screen = leave


def _event_arrows(screen):
    display = getattr(screen, "event_display", None)
    bar = getattr(display, "vert_scroll_bar", None)
    if bar is None:
        return
    import pygame

    # The Events list rebuilds its scrollbar on each page. Keep its buttons
    # so the same focus, click and hold behavior follows the new arrows.
    for button, down in ((bar.top_button, False), (bar.bottom_button, True)):
        for attr in ("normal_image", "hovered_image", "selected_image", "disabled_image"):
            face = getattr(button, attr)
            if face is None:
                continue
            width, height = face.get_size()
            ink = face.get_at((width // 2, height // 2))
            # Sample beside the tip. The wide end reaches the quarter mark.
            tip = height * (10 if down else 5) // 16
            background = face.get_at((width // 4, tip))
            if ink == background:
                continue
            # Other screens share the theme's images. Only draw on a local copy.
            frame = face.copy()
            with pygame.PixelArray(frame) as pixels:
                pixels.replace(ink, background)
            arrow = pygame.Surface((16, 16), pygame.SRCALPHA)
            for row in range(5):
                y = 10 - row if down else 5 + row
                arrow.fill(ink, (7 - row, y, 2 + row * 2, 1))
            frame.blit(pygame.transform.scale(arrow, frame.get_size()), (0, 0))
            setattr(button, attr, frame)
        button.rebuild()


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
        _event_arrows(screen)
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

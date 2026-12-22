"""Queue a dream at the end of a real week, after other decisions have cleared."""
from functools import wraps
from html import escape
import random

from . import first_dream as story, forest_news


def open_dream(screen, game, cat, state):
    import pygame
    import pygame_gui
    from scripts.cat.cats import Cat
    from scripts.cat.enums import CatGroup
    from scripts.ui.windows.window_base_class import GameWindow
    from scripts.ui.scale import ui_scale
    from wilder_worlds_core import feature_ui as ui

    camp = (cat.history.beginning or {}).get(forest_news.KEY) is state
    key = forest_news.KEY if camp else story.KEY

    class Dream(GameWindow):
        def __init__(self):
            super().__init__(ui_scale(pygame.Rect(81, 122, 638, 456)), back_button=False)
            self.buttons = {}
            self.body = None
            self.faces = []
            self.draw_page()

        def draw_page(self):
            for button in self.buttons:
                button.kill()
            self.buttons.clear()
            if self.body is not None:
                self.body.kill()
            text = escape(state["text"]).replace("\n", "<br>")
            for face in self.faces:
                face.kill()
            self.faces = [ui.portrait(self, cat, 17, 56)]
            spirit = Cat.all_cats.get(state.get("teacher"))
            pupil = Cat.all_cats.get(state.get("pupil"))
            if spirit is not None and state.get("page") in ("question", "offer", "outcome", "caught", "spar", "heard"):
                self.faces.append(ui.portrait(self, spirit, 495, 16 if pupil else 56))
            if pupil is not None:
                self.faces.append(ui.portrait(self, pupil, 495, 122))
            self.body = ui.text(self, (126, 25, 363 if len(self.faces) > 1 else 443, 202), text)
            for i, label in enumerate(story.options(state)):
                button = ui.button(self, (88, 244 + i*42, 440, 36), label)
                self.buttons[button] = i

        def process_event(self, event):
            if event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element in self.buttons:
                if game.clan.your_cat is not cat or (cat.history.beginning or {}).get(key) is not state:
                    self.kill()
                    return True
                if camp:
                    if state["page"] == "heard":
                        state.pop("page")
                    else:
                        forest_news.listen(game, Cat, state, self.buttons[event.ui_element])
                else:
                    story.respond(cat, state, self.buttons[event.ui_element], Cat, game, CatGroup.DARK_FOREST, random)
                if state.get("page"):
                    self.draw_page()
                else:
                    from . import waking
                    if not camp:
                        waking.remember(cat, game, "thorns")
                    self.kill()
                    screen.update_display_events_lists()
                    screen.update_events_display()
                    run = getattr(screen, "_ww_dream_run", None)
                    if run and run is getattr(screen, "_ww_moon_run", None) and run.current(game):
                        run.queued = True
                    screen._ww_dream_run = None
                return True
            return super().process_event(event)

        def kill(self):
            super().kill()
            screen._ww_dream_window = None

    return Dream()


def install(cls, game):
    from integration.quarter_moon.events_ui import _tick, _blocked

    done, use, handle, leave = cls.timeskip_done, cls.on_use, cls.handle_event, cls.exit_screen

    @wraps(done)
    def finish(screen):
        result = done(screen)
        cat = game.clan.your_cat
        from scripts.cat.cats import Cat
        if cat and (story.schedule(cat, _tick(game)) or forest_news.offer(game, Cat)):
            run = getattr(screen, "_ww_moon_run", None)
            screen._ww_dream_run = run if run and run.queued else None
            if run:
                run.queued = False
        return result

    def pending(screen):
        cat = game.clan.your_cat
        state = (cat.history.beginning or {}).get(story.KEY) if cat else None
        if cat and not (state and state.get("page")):
            state = (cat.history.beginning or {}).get(forest_news.KEY)
        if (state and state.get("page") and not getattr(screen, "_ww_dream_window", None)
                and not getattr(screen, "_ww_guide", None)
                and not getattr(game, "_gathering_island_scene", None)
                and not _blocked(screen)):
            screen._ww_dream_window = open_dream(screen, game, cat, state)

    @wraps(use)
    def refresh(screen):
        result = use(screen)
        pending(screen)
        return result

    @wraps(handle)
    def event(screen, ev):
        if getattr(screen, "_ww_dream_window", None) is None:
            return handle(screen, ev)

    @wraps(leave)
    def exit_screen(screen, *args, **kwargs):
        window = getattr(screen, "_ww_dream_window", None)
        if window is not None:
            window.kill()
        screen._ww_dream_run = None
        return leave(screen, *args, **kwargs)

    cls.timeskip_done, cls.on_use = finish, refresh
    cls.handle_event, cls.exit_screen = event, exit_screen

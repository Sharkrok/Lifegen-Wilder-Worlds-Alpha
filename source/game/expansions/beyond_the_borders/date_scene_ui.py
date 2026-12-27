"""Stage two-cat outings without taking over patrol accounting or results."""
from html import escape

from wilder_worlds_core import feature_ui as ui
from . import date_scene


def open_date(screen, game, *, completed=False):
    patrol = screen.patrol_obj
    if (getattr(patrol, "_ww_territory_route", None) or {}).get("category") != "date":
        return
    from expansions.the_warriors_path.activities import tick

    player = game.clan.your_cat
    saved = getattr(patrol, "_ww_date_scene", None)
    if saved is None:
        saved = date_scene.begin(patrol, player, tick(game))
        if saved is None:
            return
        patrol._ww_date_scene = saved
    if getattr(screen, "_ww_date_view", None):
        screen._ww_date_view.close()
    if completed:
        saved["phase"] = "completed"
    partner = next(cat for cat in patrol.patrol_cats if cat is not player)
    screen._ww_date_view = DateView(screen, game, partner, saved)


def hop(start, end, t, height):
    """Foot position along one leap. Rest on the landing until the next cue."""
    u = max(0, min(1, t))
    return (round(start[0] + (end[0] - start[0]) * u),
            round(start[1] + (end[1] - start[1]) * u - 4 * height * u * (1 - u)))


class DateView:
    def __init__(self, screen, game, partner, saved):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow
        from scripts.game_structure.game.switches import Switch, switch_set_value

        self.screen, self.game = screen, game
        self.partner, self.saved = partner, saved
        self.widgets, self.actions = [], {}
        self.elapsed = None
        view = self

        class DateWindow(GameWindow):
            def update(self, time_delta):
                super().update(time_delta)
                if view.elapsed is not None:
                    view.animate(view.elapsed + time_delta)

        self.window = DateWindow(ui_scale(pygame.Rect(40, 25, 720, 650)), back_button=False)
        switch_set_value(Switch.window_open, True)
        self.draw()

    def close(self):
        from scripts.game_structure.game.switches import Switch, switch_set_value

        self.window.kill()
        self.screen._ww_date_view = None
        switch_set_value(Switch.window_open, False)

    def text(self, rect, text, **kwargs):
        self.widgets.append(ui.text(self.window, rect, text, **kwargs))

    def draw(self):
        from expansions.interwoven_fates.visit_scene_ui import clearing
        from wilder_worlds_core.name_cards import set_context

        for widget in self.widgets:
            widget.kill()
        self.widgets.clear()
        self.actions.clear()
        saved = self.saved
        clearing(self, saved, self.partner)
        phase = saved["phase"]
        if phase == "completed":
            body = self.screen.display_text
            buttons = [("View date report", "report"), ("Back to camp", "clan_return")]
        elif phase == "finish":
            body = self.screen.display_text
            buttons = [(choice.label, route) for route, choice in self.screen._ww_patrol_choices.items()]
            buttons.append(("See patrol chances", "chances"))
        else:
            words, buttons = date_scene.turn(saved, self.partner, self.game.clan.your_cat)
            body = escape(words)
        columns = 2 if phase == "topics" else 1
        bottom = 625 - 40 * ((len(buttons) + columns - 1) // columns)
        area = ui.panel(self.window, (20, 285, 660, bottom - 285))
        self.details = ui.text(area, (12, 6, 634, bottom - 297), body.replace("\n", "<br>"))
        self.widgets.extend((area, self.details))
        set_context(self.details, [self.partner], whole=False)
        for i, (label, action) in enumerate(buttons):
            x = 20 + 335 * (i % columns)
            y = bottom + 5 + 40 * (i // columns)
            widget = ui.button(self.window, (x, y, 325 if columns == 2 else 660, 34), label)
            self.widgets.append(widget)
            self.actions[widget] = action
        if (phase == "reply" and len(self.pair) == 2
                and any(action == "treaty" for _, action in buttons)):
            self.cues = (*date_scene.CLIMB, words.split("\n\n", 1)[1])
            self.revealed = None
            self.facing = [False, False]
            for button in self.actions:
                button.hide()
            self.animate(0)
        else:
            if saved.get("moment") == "share" and len(self.pair) == 2 and phase != "completed":
                self.facing = [False, False]
                self.position(0, (275, 90), True)
                self.position(1, (244, 110), True)
            ui.focus(self.actions, None, fallback=buttons[0][1])

    def position(self, index, feet, flip):
        import pygame
        from scripts.ui.scale import ui_scale

        widget, rect, art = self.pair[index]
        dest = rect.copy()
        dest.midbottom = feet
        widget.set_relative_position(ui_scale(dest).topleft)
        if self.facing[index] != flip:
            self.facing[index] = flip
            image = pygame.transform.flip(art, flip, False)
            widget.set_image(pygame.transform.scale(image, widget.rect.size))

    def animate(self, t):
        # Feet on the deputies’ ledge and the high shelf of the Fourtrees backdrop.
        ledge, top = (184, 156), (268, 93)
        start, witness = (rect.midbottom for _, rect, _ in self.pair)
        if t < 1.04:
            feet = hop(start, ledge, (t - .12) / .63, 31)
        elif t < 1.95:
            feet = hop(ledge, top, (t - 1.04) / .62, 24)
        else:
            feet = hop(top, top, (t - (1.95 if t < 2.23 else 2.23)) / .21, 5)
        self.position(0, feet, t >= 1.84)
        self.position(1, hop(witness, witness, (t - 3.18) / .23, 4), t >= 1.28)
        count = sum(t >= at for at in (.18, 1.14, 2.48, 3.42))
        if self.revealed != count:
            self.revealed = count
            words = " ".join(self.cues[:min(3, count)])
            if count == 4:
                words += "\n\n" + self.cues[3]
            self.details.set_text(escape(words).replace("\n", "<br>"))
        self.elapsed = t if count < 4 else None
        if self.elapsed is None:
            for button in self.actions:
                button.show()
            ui.focus(self.actions, None, fallback="treaty")

    def handle(self, event):
        import pygame, pygame_gui

        if (not self.window.alive()
                or getattr(self.screen.patrol_obj, "_ww_date_scene", None) is not self.saved):
            self.close()
            return
        if self.elapsed is not None:
            if ((event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN))
                    or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1)):
                self.animate(4)
            return
        if ui.page_details(event, self.details):
            return
        action = ui.keyboard(event, self.actions)
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            action = self.actions.get(event.ui_element)
        if action is None:
            return
        if self.saved["phase"] in ("finish", "completed"):
            self.close()
            if action not in ("report", "chances"):
                # Use the real decision button so the original receipt, checks,
                # time slot and relationship effects are applied exactly once.
                self.screen.handle_event(pygame.event.Event(
                    pygame_gui.UI_BUTTON_START_PRESS, ui_element=self.screen.elements[action]))
            return
        date_scene.choose(self.saved, self.partner, self.game.clan.your_cat, action)
        self.draw()

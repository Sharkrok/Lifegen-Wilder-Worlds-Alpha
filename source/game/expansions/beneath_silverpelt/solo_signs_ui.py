from html import escape

from wilder_worlds_core import feature_ui as ui
from wilder_worlds_core.litter_news import joined_names
from . import solo_signs as signs


def attach(screen, owner, game):
    request = signs.offer(screen.patrol_obj, owner, game)
    if not request:
        return
    screen._ww_was_visible = screen.elements["proceed"].visible
    screen.elements["proceed"].hide()
    screen.elements["ww_sign"] = ui.button(
        None, (550, 433, 172, 30),
        "Tell the patrol?" if request.group_lesson else "Another sign?" if request.prior else "A sign?",
        tooltip="Think about what you noticed on the way back from training.",
    )
    screen._ww_sighting = request


def open_window(screen, owner, game):
    import pygame
    import pygame_gui
    from scripts.ui.windows.window_base_class import GameWindow
    from scripts.ui.scale import ui_scale
    from scripts.game_structure.game.settings import game_setting_get
    from scripts.game_structure.game.switches import Switch, switch_set_value

    request = screen._ww_sighting
    if request != signs.offer(screen.patrol_obj, owner, game):
        screen.elements["ww_sign"].disable()
        return

    class SignWindow(GameWindow):
        def __init__(self):
            super().__init__(ui_scale(pygame.Rect(90, 142, 620, 410)))
            self.set_blocking(True)
            switch_set_value(Switch.window_open, True)
            self.buttons = {}
            self.index = 0
            self.body = None
            ui.text(self, (15, 8, 570, 44), "<b>On the way home</b>", heading=True, centered=True)
            self.draw()

        def button(self, rect, text, key, **kwargs):
            self.buttons[ui.button(self, rect, text, **kwargs)] = key

        def draw(self, response=None):
            for button in self.buttons:
                button.kill()
            self.buttons.clear()
            if self.body:
                self.body.kill()
            lines = [signs.scene(request)]
            if response:
                lines.append(response)
                self.button((198, 310, 202, 34), "Back to patrol", "close")
            elif request.group_lesson:
                names = joined_names([str(cat.name) for cat in request.audience])
                lines.append("You've talked it over with a medicine cat. Do you want to tell "
                             + names + " what you saw, too?")
                self.button((48, 306, 245, 34), "Tell the patrol", "tell")
                self.button((305, 306, 245, 34), "Leave it there", "close")
            else:
                lines.append("What do you make of it?")
                self.button((35, 212, 530, 36), signs.SIGNS[request.skill][2], "explain")
                self.button((35, 257, 260, 36), "Keep it to myself", "keep")
                if "wait" in request.choices():
                    self.button((305, 257, 260, 36), "Watch for another", "wait")
                if request.audience:
                    name = str(request.audience[self.index].name)
                    self.button((35, 302, 365, 36), ui.fitted("Ask " + name + " in private", 342),
                                "ask", tooltip="Speak with " + name + " back in camp.")
                    if len(request.audience) > 1:
                        self.button((409, 302, 156, 36), "Next healer", "next")
                else:
                    ui.text(self, (35, 307, 530, 36), "No medicine cat is free to talk right now.",
                            small=True, centered=True)
            self.body = ui.text(self, (34, 62, 532, 231 if response or request.group_lesson else 142),
                                "<br><br>".join(escape(line) for line in lines))
            ui.focus(self.buttons, "close" if response else "next" if self.index else "keep",
                     fallback="close")

        def kill(self):
            alive = self.alive()
            super().kill()
            if alive:
                switch_set_value(Switch.window_open, False)
                screen._ww_sign_window = None

        def process_event(self, event):
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and game_setting_get("keybinds"):
                self.kill()
                return True
            action = ui.keyboard(event, self.buttons)
            if event.type == pygame_gui.UI_BUTTON_START_PRESS:
                action = self.buttons.get(getattr(event, "ui_element", None))
            if not action:
                return super().process_event(event)
            if action == "close":
                self.kill()
            elif action == "next":
                self.index = (self.index + 1) % len(request.audience)
                self.draw()
            else:
                healer = request.audience[self.index] if action == "ask" else None
                try:
                    text = signs.answer(request, action, screen.patrol_obj, owner, game, healer)
                except ValueError as error:
                    self.draw(str(error))
                    return True
                switch_set_value(Switch.saved_clan, False)
                screen.elements["ww_sign"].hide()
                if screen._ww_was_visible:
                    screen.elements["proceed"].show()
                self.draw(text)
            return True

    screen._ww_sign_window = SignWindow()

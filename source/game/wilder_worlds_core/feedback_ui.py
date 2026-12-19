"""Show a committed result's details without repeating its action.

The owning screen keeps the result that produced this dialog. Closing it returns
focus to the control that opened it, so keyboard users can continue where they
left off. Names and any other rich text are escaped by the result's UI builder.
"""

from . import feature_ui as ui


class FeedbackDialog:
    def __init__(self, feedback, *, on_close=lambda: None):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow
        from scripts.game_structure.game.switches import Switch, switch_set_value

        controller = self

        class DetailsWindow(GameWindow):
            def kill(window):
                alive = window.alive()
                super().kill()
                if alive:
                    switch_set_value(Switch.window_open, False)
                    on_close()

            def process_event(window, event):
                if controller.handle(event):
                    return True
                return super().process_event(event)

        self.window = DetailsWindow(ui_scale(pygame.Rect(130, 140, 540, 390)))
        self.window.set_blocking(True)
        switch_set_value(Switch.window_open, True)
        ui.text(
            self.window, (20, 6, 480, 40), "<b>Changes</b>", heading=True, centered=True
        )
        self.body = ui.text(self.window, (24, 55, 470, 255), feedback.details)
        control = ui.button(self.window, (185, 325, 150, 32), "Close")
        self.actions = {control: ("close",)}
        ui.focus(self.actions, ("close",))

    def close(self):
        self.window.kill()

    def handle(self, event):
        import pygame
        import pygame_gui
        from scripts.game_structure.game.settings import game_setting_get

        if not hasattr(self, "actions") or not self.window.alive():
            return False
        if (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        ):
            self.close()
            return True
        if ui.page_details(event, self.body):
            return True
        action = ui.keyboard(event, self.actions)
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            action = self.actions.get(getattr(event, "ui_element", None))
        if action == ("close",):
            self.close()
            return True
        return False

from html import escape

import i18n
import pygame
import pygame_gui

from scripts.ui.windows.window_base_class import GameWindow
from scripts.ui.scale import ui_scale


_open_windows = []


def is_open():
    return any(window.alive() for window in _open_windows)


def handle_key(event):
    if event.type != pygame.KEYDOWN:
        return False
    window = next((item for item in reversed(_open_windows) if item.alive()), None)
    if window is None:
        return False
    if event.key == pygame.K_ESCAPE:
        from scripts.game_structure.game.settings import game_setting_get

        if game_setting_get("keybinds"):
            window.kill()
    return True


class SaveErrorWindow(GameWindow):
    def __init__(self, error_text):
        super().__init__(
            ui_scale(pygame.Rect((150, 150), (500, 400))),
        )
        message = i18n.t("windows.save_failed_title", error=error_text)
        self.changelog_popup_title = pygame_gui.elements.UITextBox(
            "<br>".join(escape(line) for line in message.splitlines()),
            ui_scale(pygame.Rect((20, 10), (445, 375))),
            object_id="#text_box_30",
            container=self,
        )
        _open_windows.append(self)

    def kill(self):
        if self in _open_windows:
            _open_windows.remove(self)
        super().kill()

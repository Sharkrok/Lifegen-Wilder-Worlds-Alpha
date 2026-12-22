import pygame
from scripts.ui.generate_button import ButtonStyles
from scripts.ui.icon import Icon
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .remembrance_ui import RemembranceWindow, button
from .history import CATEGORIES


class LifeHistoryWindow(RemembranceWindow):
    page_size = 1
    profile_entry = "_ww_life_entry"
    profile_window = "_ww_life_window"

    def __init__(self, profile, game, *, category="major", page=0):
        self.host = profile
        self.cat = profile.the_cat
        self.page = page
        self.widgets = []
        self.controls = {}
        self.filters = {}
        self.category = category
        self.keyboard_choice = None
        self.accounts = {}
        self.notice = ""
        self.capture_context(game)
        render = game._wilder_worlds_runtime.get("a-thousand-moons.history-text")
        try:
            for category in CATEGORIES:
                value = render(self.cat, category, viewer=game.clan.your_cat)
                self.accounts[category] = (
                    tuple(reversed(value.split("<br><br>"))) if value else ()
                )
        except (ValueError, TypeError, KeyError):
            self.accounts = {}
            self.notice = "This history needs review before it can be shown."
        GameWindow.__init__(self, ui_scale(pygame.Rect(55, 65, 690, 565)))
        self.draw()

    def draw(self):
        for widget in self.widgets:
            widget.kill()
        self.widgets = []
        self.controls = {}
        self.filters = {}
        self.rows = self.accounts.get(self.category, ())
        self.page = min(self.page, self.page_count() - 1)
        self.title("Life stories")
        self.text(
            (20, 54, 630, 84),
            "Recorded moments you know about, newest first. Dates in this view show the recorded moon.",
        )
        styles = (
            ButtonStyles.MENU_LEFT,
            ButtonStyles.MENU_MIDDLE,
            ButtonStyles.MENU_MIDDLE,
            ButtonStyles.MENU_RIGHT,
        )
        for index, (category, style) in enumerate(zip(CATEGORIES, styles)):
            label = (
                Icon.CAT_HEAD + " Major"
                if category == "major"
                else category.capitalize()
            )
            tooltip = "Main life events" if category == "major" else None
            widget = button(
                self,
                (20 + index * 155, 142, 155, 30),
                label,
                style=style,
                tooltip=tooltip,
            )
            self.widgets.append(widget)
            self.filters[widget] = category
            if category == self.category:
                widget.disable()
        if self.rows:
            self.body = self.text(
                (20, 187, 630, 273), self.rows[self.page], escaped_html=True
            )
        else:
            self.body = self.text(
                (20, 197, 630, 100),
                self.notice or "No recorded moments are available in this category.",
            )
        self.pagination()

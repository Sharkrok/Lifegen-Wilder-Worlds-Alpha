from html import escape
import pygame
import pygame_gui

from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.generate_button import get_button_dict, ButtonStyles
from scripts.events_module.relationship.pregnancy_events import Pregnancy_Events
from scripts.clan_package.settings import get_clan_setting
from . import partner_kits as policy

KEY = "brook_partner_kits"


class ResultWindow(GameWindow):
    def __init__(self, owner, text, *, queued=False):
        height = 172 if queued else 300
        super().__init__(ui_scale(pygame.Rect(140, 350 - height // 2, 520, height)))
        self.owner = owner
        self.text = text
        pygame_gui.elements.UITextBox(
            "Your next meeting" if queued else "Partner invitation",
            ui_scale(pygame.Rect(15, 10, 490, 38)),
            manager=MANAGER,
            container=self,
            object_id="#text_box_30_horizcenter",
        )
        pygame_gui.elements.UITextBox(
            escape(text).replace("\n", "<br>"),
            ui_scale(pygame.Rect(20, 55, 480, height - 111)),
            manager=MANAGER,
            container=self,
            object_id="#text_box_30_horizleft",
        )
        self.dismiss = UISurfaceImageButton(
            ui_scale(pygame.Rect(200, height - 51, 120, 30)),
            "Close",
            get_button_dict(ButtonStyles.SQUOVAL, (120, 30)),
            manager=MANAGER,
            container=self,
            object_id="@buttonstyles_squoval",
        )

    def process_event(self, event):
        if super().process_event(event):
            return True
        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and event.ui_element == self.dismiss
        ):
            self.kill()
            return True
        return False

    def kill(self):
        self.owner._ww_partner_window = None
        return super().kill()


def close(owner):
    window = getattr(owner, "_ww_partner_window", None)
    if window is not None:
        window.kill()


def attach(owner):
    first, second = game.clan.your_cat, owner.the_cat
    if (first is None or second is None or first is second or first.dead or second.dead
            or min(first.moons, second.moons) < 14):
        return
    cross = policy.cross_request(first, second, game)
    direct = policy.direct(first, second)
    if cross is None and not direct and not (
        first.is_dateable(second, age_restriction=False)
        and second.is_dateable(first, age_restriction=False)
    ):
        return
    reason = policy.reason(first, second, game, Pregnancy_Events, get_clan_setting)
    # Show eligible adult interactions even when the current week or bond blocks them.
    is_affair = cross is None and policy.affair(first, second)
    title = "Affair" if is_affair else "Mate / Kits"
    tip = reason or ("Talk about kits when you next meet." if cross is not None else "Ask about having kits.")
    rect = ui_scale(pygame.Rect((300, 148), (34, 34)))
    from scripts.game_structure import image_cache

    # Use the same button frame, palette and two-pixel grid as the native flirt icon.
    images = {}
    for state, filename in (("normal", "flirt.png"), ("hovered", "flirt_hover.png"),
                            ("selected", "flirt_hover.png"), ("disabled", "flirt_unavailable.png")):
        surface = image_cache.load_image("resources/images/buttons/" + filename).copy()
        cream = (239, 229, 207, 255)
        background = surface.get_at((6, 16))
        for y in range(surface.get_height()):
            for x in range(surface.get_width()):
                if surface.get_at((x, y)) == cream:
                    surface.set_at((x, y), background)
        bubble = ("..#########..", ".###########.", "#############",
                  "#############", "#############", "#############",
                  ".###########.", "..#########..", "...##........", "...#.........")
        for y, line in enumerate(bubble, 3):
            for x, pixel in enumerate(line, 2):
                if pixel == "#":
                    pygame.draw.rect(surface, cream, (x * 2, y * 2, 2, 2))
        heart = (".#.#.", "#####", ".###.", "..#..")
        for start in (3, 9):
            for y, line in enumerate(heart, 5):
                for x, pixel in enumerate(line, start):
                    if pixel == "#":
                        pygame.draw.rect(surface, background, (x * 2, y * 2, 2, 2))
        images[state] = surface
    button = UISurfaceImageButton(
        rect,
        "",
        images,
        manager=MANAGER,
        tool_tip_text=title + (" · " + escape(tip) if tip else ""),
        object_id="@buttonstyles_icon",
        starting_height=2,
    )
    button._ww_partner_action_title = title
    owner.profile_elements[KEY] = button
    if reason:
        button.disable()


def handle(owner, event):
    button = owner.profile_elements.get(KEY)
    if (
        event.type != pygame_gui.UI_BUTTON_START_PRESS
        or button is None
        or event.ui_element != button
    ):
        return False
    if not button.is_enabled:
        return True
    from scripts.screens.AffairScreen import AffairScreen

    def native_affair(partner):
        action = AffairScreen.__new__(AffairScreen)
        action.change_screen = lambda destination: None
        action.change_cat(partner)

    queued = False
    try:
        result = policy.attempt(
            game.clan.your_cat,
            owner.the_cat,
            game,
            Pregnancy_Events,
            get_clan_setting,
            native_affair=native_affair,
        )
        text = result["text"]
        queued = result.get("outcome") == "queued"
        if queued:
            button.set_tooltip("Mate / Kits · You’re already planning to ask when you meet.")
        elif result.get("outcome") == "planned":
            button.set_tooltip("Mate / Kits · You’ve already chosen to try for kits this moon.")
        else:
            button.set_tooltip("You’ve already invited this cat this week.")
    except ValueError as error:
        text = str(error)
    button.disable()
    close(owner)
    owner._ww_partner_window = ResultWindow(owner, text, queued=queued)
    return True

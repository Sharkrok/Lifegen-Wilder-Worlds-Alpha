from html import escape
import pygame
import pygame_gui

from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale, ui_scale_value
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
    flirt = owner.profile_elements.get("flirt")
    if flirt is None:
        return
    first, second = game.clan.your_cat, owner.the_cat
    cross = policy.cross_request(first, second, game)
    reason = policy.reason(first, second, game, Pregnancy_Events, get_clan_setting)
    is_affair = cross is None and policy.affair(first, second)
    if reason and cross is None and not policy.direct(first, second):
        return
    title = "Affair" if is_affair else "Mate"
    tip = reason or ("Talk about kits when you next meet." if cross is not None else "")
    rect = flirt.relative_rect.copy()
    rect.x -= rect.width + ui_scale_value(6)
    icon = pygame.Surface((34, 34), pygame.SRCALPHA)
    cream, dark = (235, 226, 190), (105, 101, 86)
    pygame.draw.rect(icon, cream, (6, 7, 22, 18))
    pygame.draw.polygon(icon, cream, [(8, 24), (8, 29), (14, 24)])
    heart = [
        (0, 1),
        (1, 0),
        (3, 0),
        (4, 1),
        (5, 0),
        (7, 0),
        (8, 1),
        (8, 4),
        (4, 8),
        (0, 4),
    ]
    for x in (8, 18):
        pygame.draw.polygon(icon, dark, [(x + px, 11 + py) for px, py in heart])
    images = {
        key: surface.copy()
        for key, surface in get_button_dict(ButtonStyles.ICON, (34, 34)).items()
    }
    for key, surface in images.items():
        glyph = pygame.transform.scale(icon, surface.get_size())
        if key == "disabled":
            glyph.set_alpha(110)
        surface.blit(glyph, (0, 0))
        if key == "hovered":
            surface.fill((215, 215, 215, 255), special_flags=pygame.BLEND_RGBA_MULT)
    button = UISurfaceImageButton(
        rect,
        "",
        images,
        manager=MANAGER,
        tool_tip_text=title + (" · " + escape(tip) if tip else ""),
        object_id="@buttonstyles_icon",
        container=flirt.ui_container,
        starting_height=flirt._layer,
    )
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
            button.set_tooltip("Mate · You’re already planning to ask when you meet.")
    except ValueError as error:
        text = str(error)
    button.disable()
    close(owner)
    owner._ww_partner_window = ResultWindow(owner, text, queued=queued)
    return True

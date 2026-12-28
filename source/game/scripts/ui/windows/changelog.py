import pygame
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.housekeeping.version import VERSION_NAME
from scripts.ui.windows.window_base_class import GameWindow
from scripts.ui.scale import ui_scale


class ChangelogWindow(GameWindow):
    def __init__(self):
        super().__init__(
            ui_scale(pygame.Rect((150, 150), (500, 400))),
        )

        self.changelog_popup_title = UITextBoxTweaked(
            '<b>Wilder Worlds update</b>',
            ui_scale(pygame.Rect((0, 10), (500, -1))),
            line_spacing=1,
            object_id="#changelog_popup_title",
            container=self,
            anchors={"centerx": "centerx"},
        )

        self.changelog_popup_subtitle = UITextBoxTweaked(
            'Public Alpha v0.1.3 Hotfix 2 | 2026.12.28',
            ui_scale(pygame.Rect((0, 35), (500, -1))),
            line_spacing=1,
            object_id="#changelog_popup_subtitle",
            container=self,
            anchors={"centerx": "centerx"},
        )

        file_cont = '<b>Reply to requests in Clan activities</b><br><br>Open Clan activities, choose Requests and select Reply beside a Clanmate. You can read the choices and go back without answering.<br><br>After you answer, you’ll see the result and can return to the other requests. View profile still works, and answering either way clears the same request.<br><br>This download includes the Nursery Memories crash fix and the birth-week autosave from Hotfix 1.<br><br><b>Credits</b><br>Wilder Worlds is based on LifeGen v0.7.7.5 and ClanGen. Thank you to the developers, artists and players who made this update possible. Full credits are included with the game.'

        self.changelog_text = UITextBoxTweaked(
            file_cont,
            ui_scale(pygame.Rect((10, 65), (480, 325))),
            object_id="#text_box_30",
            line_spacing=0.95,
            starting_height=2,
            container=self,
            manager=MANAGER,
        )

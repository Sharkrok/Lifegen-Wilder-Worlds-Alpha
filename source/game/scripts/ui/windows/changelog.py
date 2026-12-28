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
            'Public Alpha v0.1.3 Hotfix 1 | 2026.12.28',
            ui_scale(pygame.Rect((0, 35), (500, -1))),
            line_spacing=1,
            object_id="#changelog_popup_subtitle",
            container=self,
            anchors={"centerx": "centerx"},
        )

        file_cont = '<b>Nursery memories and littermates</b><br><br>Fixed a crash when you opened Memories after answering a nursery event. You can switch between This week and Memories after either choice.<br><br>With autosave on, the game now saves your kit and their littermates together at the end of the birth week. Your usual autosave schedule continues afterward.<br><br>Choose Save to keep a new nursery answer before quitting. The reminder and save confirmation now appear below the memory list.<br><br>This update cannot restore missing family links in an older save. Keep a backup of your Clan before updating.<br><br><b>Credits</b><br>Wilder Worlds is based on LifeGen v0.7.7.5 and ClanGen. Thank you to the developers, artists and players who made this update possible. Full credits are included with the game.'

        self.changelog_text = UITextBoxTweaked(
            file_cont,
            ui_scale(pygame.Rect((10, 65), (480, 325))),
            object_id="#text_box_30",
            line_spacing=0.95,
            starting_height=2,
            container=self,
            manager=MANAGER,
        )

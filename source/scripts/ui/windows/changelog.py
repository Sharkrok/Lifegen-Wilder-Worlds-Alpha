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
            'Alpha v0.1.04 | LifeGen v0.7.7.5',
            ui_scale(pygame.Rect((0, 35), (500, -1))),
            line_spacing=1,
            object_id="#changelog_popup_subtitle",
            container=self,
            anchors={"centerx": "centerx"},
        )

        file_cont = 'Lifegen Wilder Worlds | Alpha v0.1.04<br><br>- Fixed an issue where some of you couldn&#x27;t save a new Clan on Windows.<br>- Cut down the wait when skipping a week.<br>- The fresh-kill pile now shows how much prey your Clan needs each week and each moon.<br>- The food log tells you how much your Clan ate that week.<br>- Moved Another moment next to the prompt in Nursery life.<br>- Clanmates who have the same reaction to an adoption now share one line in Events.<br>- Warriors, apprentices and kits now show up by their own dens. If there&#x27;s no room, they&#x27;ll use the clearing.<br>- Fixed cat cards getting in the way when switching Clans on the Cats screen.<br>- Clicking a mate&#x27;s name now brings up the right cat even if another cat has the same name.<br>- If you&#x27;re playing v0.1.03, you can keep your Clan! Just click Continue.<br>'

        self.changelog_text = UITextBoxTweaked(
            file_cont,
            ui_scale(pygame.Rect((10, 65), (480, 325))),
            object_id="#text_box_30",
            line_spacing=0.95,
            starting_height=2,
            container=self,
            manager=MANAGER,
        )

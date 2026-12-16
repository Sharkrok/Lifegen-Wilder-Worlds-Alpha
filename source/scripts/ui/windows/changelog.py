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
            'Alpha v0.1.03 | LifeGen v0.7.7.5',
            ui_scale(pygame.Rect((0, 35), (500, -1))),
            line_spacing=1,
            object_id="#changelog_popup_subtitle",
            container=self,
            anchors={"centerx": "centerx"},
        )

        file_cont = 'Lifegen Wilder Worlds | Alpha v0.1.03<br><br>- Hover over a cat&#x27;s name or click it to keep their card open.<br>  From there you can open their profile or family tree.<br>- Click Share on a profile to save a picture of your cat.<br>- Want to tell the Clans apart? Turn on Clan name colors in Clan Settings.<br>  Pick a Clan to change its color.<br>- The pink and red favorite stars match the other three now.<br>- Forgot something while making your cat? Back on the name screen takes<br>  you straight to your cat with your changes still there.<br>- Clan activities opens up at six moons.<br>- In Clan Settings under Role settings, turn on Auto-train to let your<br>  apprentice train with their mentor when you skip ahead.<br>- Attend outing starts your assigned outing right away.<br>- Training portraits are a little smaller.<br>- Skip moon now shows one moon filling up over the four weeks.<br>- Patrols are less likely to run into the same thing twice in a moon.<br>- Some repeated events share a line in Events.<br>- At a Gathering, invite a visiting cat to sit with you or listen in.<br>  You&#x27;ll see what happens as soon as you choose.<br>- Clan news is sorted by Clan. A cat telling you about a patrol remembers<br>  who told them, and how they talk to you depends on how close you are.<br>- Expeditions shows up when there&#x27;s a report to read. Check the report<br>  to see who you can take back there.<br><br>Start a new Clan for this build. Your earlier saves stay in their own folder.<br>'

        self.changelog_text = UITextBoxTweaked(
            file_cont,
            ui_scale(pygame.Rect((10, 65), (480, 325))),
            object_id="#text_box_30",
            line_spacing=0.95,
            starting_height=2,
            container=self,
            manager=MANAGER,
        )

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
            'Public Alpha v0.1.3 | 2026.12.27 | LifeGen v0.7.7.5',
            ui_scale(pygame.Rect((0, 35), (500, -1))),
            line_spacing=1,
            object_id="#changelog_popup_subtitle",
            container=self,
            anchors={"centerx": "centerx"},
        )

        file_cont = '<b>Public Alpha v0.1.3</b><br><br><b>Clan life and friendships</b><br><br>• Friends can pick up an unfinished story, remember a quiet evening together or ask to meet again. Some groups turn a make-believe adventure into a regular tradition.<br>• A quarrel can follow two cats onto their next patrol. How they work together can give them a reason to make up or keep their distance.<br>• Look under Clan activities for Requests. Open the sender’s profile and use the marked Talk or Spend Time button. A patrol scheduled for later leaves time to answer while both cats are in camp.<br><br><b>Kits, dens and training</b><br><br>• Visit the nursery to see litters sharing moss nests with carers and visitors. Very large litters can take over a second nest.<br>• Kits can keep a treasure in their nest, invite a close friend on a secret outing or remember a game during a later hunting lesson.<br>• Apprentices get their own nests. Check Wardrobe to arrange keepsakes or save a pose for the selected age.<br>• Apprenticeship announcements name the assigned mentor. If nobody is available at the ceremony, the Clan checks again.<br><br><b>Outings and Gatherings</b><br><br>• Filter Territory by habitat. Seasonal prey, herbs and predator activity help you choose where to go. Rival cats don’t count toward the predator rating.<br>• Dates and private visits have more time for conversation. Try a date at Fourtrees and see what happens at the Great Rock.<br>• Patrols show current expedition leads. You can filter companions when planning an outing.<br>• Cross-Clan friends can arrange regular visits. Gathering leaders have different words for a kit lost before their first Gathering.<br><br><b>Clan decisions and care</b><br><br>• In Play settings during Clan creation, choose a Warrior Code preset or pick individual rules. The Player guide shows which rules apply in your game.<br>• Food shortages, injuries in battle and the age a kit can begin training can play out differently under different rules.<br>• Check Clan Alerts on Events for shortages and vacancies. Contagious cats recover apart from healthy denmates, with extra isolation space during outbreaks.<br>• Medicine cats have new den decisions, herb information and quieter half-moon visits.<br>• Eligible cats can ask different partners about kits in the same week, once per pair. A litter’s parentage can be uncertain until birth.<br><br><b>Fixes and settings</b><br><br>• Repeated stray kit rescues are less frequent. Generated ancestors have family histories and more appropriate afterlife placement.<br>• Profile arrows respect the selected roster group. Hover Names works in camp and at Gatherings.<br>• Autosave intervals include four weeks, eight weeks and five moons. Check your Clan settings after updating.<br><br><b>Credits</b><br>Wilder Worlds is based on LifeGen v0.7.7.5 and ClanGen. Thank you to the developers, artists and players who made this update possible. Full credits are included with the game.'

        self.changelog_text = UITextBoxTweaked(
            file_cont,
            ui_scale(pygame.Rect((10, 65), (480, 325))),
            object_id="#text_box_30",
            line_spacing=0.95,
            starting_height=2,
            container=self,
            manager=MANAGER,
        )

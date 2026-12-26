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
            'Public Alpha v0.1.2 | 2026.12.26 | LifeGen v0.7.7.5',
            ui_scale(pygame.Rect((0, 35), (500, -1))),
            line_spacing=1,
            object_id="#changelog_popup_subtitle",
            container=self,
            anchors={"centerx": "centerx"},
        )

        file_cont = '<b>Public Alpha v0.1.2</b><br><br><b>Wilder Worlds — Relationships &amp; Daily Life</b><br><br>• Friends may ask why you haven’t spent much time together, bring up an old promise or seek you out after a difficult patrol.<br><br>• Cats remember how you handled a secret. Press someone for answers and they may be a little more guarded next time.<br><br>• Apprentices can tell you which part of a lesson they’re struggling with and come back to let you know if your advice helped.<br><br>• Kits can have mixed feelings about a parent taking on an apprentice, especially if that parent has been too busy for them lately.<br><br>• Added more conversations about sharing prey, nursery life, illness, gifts and the little things cats notice around camp.<br><br>• Mates and cross-Clan love interests can bring up missed visits, boundaries and moments you’ve shared in private.<br><br>• Adult cats can become mates without a fixed age gap. Apprentices can only court close peers, and very young adults can’t start a relationship with a senior or much older elder.<br><br>• The Mate / Kits button now explains what’s stopping you from using it. With a mate in camp, you can try for kits next moon. With a cross-Clan partner, you can bring it up at your next private meeting.<br><br><b>Gatherings</b><br><br>• Gatherings now take place at Fourtrees. Leaders sit on the Great Rock, deputies gather on the lower ledge and medicine cats sit together at its base.<br><br>• Mingle before the speeches, introduce yourself to someone new or listen in on a conversation. Turn on Hover Names to see each cat’s name and ID.<br><br>• Friends and family may save you a spot, or you might catch someone’s eye across the clearing. Check Requests to see who’s inviting you over. Turning someone down can occasionally lead to hurt feelings or jealousy.<br><br>• You can see which side of a cat has room for you. Who you sit beside and who’s nearby will affect the gossip you hear.<br><br>• A cross-Clan mate might rest their tail on yours. If a Clanmate notices, they may have a few questions for you later.<br><br>• Leaders take turns sharing their news. Some boast about new warriors, others keep their troubles quiet, and some are all too happy to start an argument.<br><br>• Apprentices and warriors who stayed behind may be waiting to hear all about the Gathering. Someone might also pull you aside to ask if you saw a particular cat. Whether they tell you why depends on how much they trust you.<br><br><b>Clan Activities, Patrols &amp; Expeditions</b><br><br>• Open Clan activities and choose Plan outing to see who’s free at dawn, during the day, at dusk or at night. Cats make plans of their own and can still be free later after finishing a duty.<br><br>• Private visits stay private. If you notice a cat’s unexplained absence, you may get a chance to ask where they went the following week.<br><br>• Check Requests to answer invitations and follow up on conversations.<br><br>• Deputies give expeditions priority. An experienced deputy is more likely to pick cats with the skills the trip calls for. Look for the patrol’s report in Events when they return.<br><br>• Cats who dislike each other can miss one another’s signals on patrol. A successful outing might earn a rival’s respect.<br><br>• Deputies plan two watches per Clan border, with an earlier second patrol during the shorter days. Medicine cats are more likely to gather herbs away from the borders.<br><br><b>Health, Loss &amp; the Dark Forest</b><br><br>• Restored more of the original Clan death scenes. Reports now give the known cause and name the Clan involved when your cat has that information.<br><br>• A familiar routine, a keepsake or a vigil can bring back memories of a cat you’ve lost.<br><br>• Medicine cats can trade surplus herbs once a moon.<br><br>• Dark Forest commanders can rally their forces against the Clans and choose new leaders and deputies after a victory. Spirits lost in the fighting fade.<br><br>• Cats with Ghost Sense may spot an unexpected visitor in camp or at Fourtrees. If you see one, try talking to them.<br><br><b>Bug Fixes &amp; Quality of Life</b><br><br>• Fixed cases where you couldn’t name your kits or start a personal outing.<br><br>• Fixed a patrol outcome that could cost a leader the same life twice.<br><br>• Fixed kit plans carrying over to another player or save. Older weekly recaps and hideaway discoveries now carry over when you copy a Clan.<br><br>• Corrected cat name colours in medicine records and improved clickable cat names in event and activity reports.<br><br>• Fixed repeated lines, missing names and dialogue that spoke about your cat as though you weren’t there.<br><br>• Centred the page buttons under the event log, cleared up overlapping controls and updated the Player guide.<br><br>• Reduced repeated checks of old patrols and Clan records during week and moon skips.<br><br><b>LifeGen Development Credits</b><br><br>Wilder Worlds is based on LifeGen v0.7.7.5 and ClanGen. Thank you to the LifeGen development team and the original LifeGen and ClanGen artists for the feature ideas and artwork used in Wilder Worlds, including coat patterns, eyes and Clan symbols. Full credits are included with the game.'

        self.changelog_text = UITextBoxTweaked(
            file_cont,
            ui_scale(pygame.Rect((10, 65), (480, 325))),
            object_id="#text_box_30",
            line_spacing=0.95,
            starting_height=2,
            container=self,
            manager=MANAGER,
        )

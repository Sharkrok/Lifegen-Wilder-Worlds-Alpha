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
            'Alpha v0.1.11 | 2026.12.26 | LifeGen v0.7.7.5',
            ui_scale(pygame.Rect((0, 35), (500, -1))),
            line_spacing=1,
            object_id="#changelog_popup_subtitle",
            container=self,
            anchors={"centerx": "centerx"},
        )

        file_cont = '<b>Alpha v0.1.11</b><br><br><b>Wilder Worlds — Relationships &amp; Daily Life</b><br><br>• Friends can seek you out after a patrol, bring up a promise you made or ask why you haven’t spent much time together lately.<br>• Cats remember how you handled a confidence. A cat you pressed for answers may be more guarded the next time you speak.<br>• Apprentices can tell you which part of a lesson they’re struggling with and come back to tell you whether your advice helped.<br>• Kits can have very different feelings about a parent taking on an apprentice, especially if they’ve already been turned away when asking for attention.<br>• Added more dialogue for mates and cross-Clan relationships. Missed visits, boundaries and moments you’ve shared can come up again when you’re alone together.<br>• Added more everyday conversations about nursery life, illness, sharing prey, gifts and the little things cats notice around camp.<br><br><b>Gatherings &amp; Clan Activities</b><br><br>• You’ll have time to mingle before the Gathering begins. Introduce yourself, catch up with cats from other Clans or listen in on a conversation before choosing where to sit.<br>• Friends and family may save you a spot, or you might catch the eye of someone across the clearing. Check Requests to see who’s inviting you over. Turning someone down can occasionally lead to hurt feelings or jealousy.<br>• You can see which side of a cat has room for you before you sit down. Who you sit with and who’s sitting nearby will affect the gossip you hear.<br>• Cross-Clan mates and love interests can share little moments during the Gathering. A Clanmate who notices your tails touching might have a few questions for you later.<br>• Leaders now take turns sharing their Clan’s news. Some are quick to boast about their new warriors, while others keep their problems to themselves or challenge another Clan.<br>• Apprentices and warriors who stayed behind may be waiting to hear all about the Gathering when you return. A cat might also pull you aside to ask if you saw someone in particular. Whether they tell you why depends on how much they trust you.<br>• Use Plan outing in Clan activities to see who’s free at dawn, during the day, at dusk or at night. Cats can make plans of their own and still be available later in the day.<br>• Secret visits stay private. If you notice a cat’s unexplained absence, you may get a chance to ask where they went the following week.<br>• Open Requests in Clan activities to answer invitations and follow up on conversations.<br><br><b>Patrols &amp; Expeditions</b><br><br>• Deputies give expeditions priority and consider the skills needed for the trip. An experienced deputy is more likely to pick a well-suited patrol.<br>• Cats who dislike each other can miss one another’s signals on patrol. A successful outing can also earn a rival’s respect.<br>• Deputies plan two watches per Clan border, with an earlier second patrol during shorter days. Medicine cats are more likely to search for herbs away from the borders.<br>• Expedition reports now appear in the Events feed when the patrol returns.<br><br><b>Health, Loss &amp; the Dark Forest</b><br><br>• Restored more of the original Clan death scenes. Cats can react to a loss through memories of familiar routines, shared keepsakes and the vigil.<br>• Medicine cats can trade surplus herbs once a moon.<br>• Dark Forest commanders can rally their forces against the Clans and choose new leaders and deputies after a victory. Spirits lost in the fighting fade.<br><br><b>Bug Fixes &amp; Quality of Life</b><br><br>• Fixed cases where the player missed the chance to name their kits and where a personal outing could fail to start.<br>• Corrected cat name colours in medicine records and improved clickable cat names in event and activity reports.<br>• Cats at Gatherings now sit in groups, with close companions tucked up beside one another. Cats well enough to attend use their usual poses.<br>• Moved overlapping Events controls and made room for the cat preview on the murder screen.<br>• Fixed a save import issue involving weekly Clan recaps.<br>• Fixed a patrol outcome that could cost a leader the same life twice.<br>• Fixed repeated lines, missing names and dialogue that referred to your cat as though you weren’t there.<br>• Reduced repeated work when processing patrol records and journal entries.<br><br>Thank you so much for all the screenshots, suggestions, feedback and bug reports!! Your input continues to help shape Wilder Worlds.'

        self.changelog_text = UITextBoxTweaked(
            file_cont,
            ui_scale(pygame.Rect((10, 65), (480, 325))),
            object_id="#text_box_30",
            line_spacing=0.95,
            starting_height=2,
            container=self,
            manager=MANAGER,
        )

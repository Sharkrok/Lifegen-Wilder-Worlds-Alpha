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
            'Alpha v0.1.10 Hotfix 1 | 2026.12.22 | LifeGen v0.7.7.5',
            ui_scale(pygame.Rect((0, 35), (500, -1))),
            line_spacing=1,
            object_id="#changelog_popup_subtitle",
            container=self,
            anchors={"centerx": "centerx"},
        )

        file_cont = '<b>Alpha v0.1.10 Hotfix 1</b><br><br>Corrected misaligned coat and marking artwork across all cat poses, floating kit accessories, the skill tooltip, medicine den crashes, territory navigation, overlapping controls, outsider history and littermate records. New playable outsider starts are temporarily paused.<br><br>' + '<b>SINCE ALPHA v0.1.09 HOTFIX 1</b><br><br><b>LifeGen development features</b><br><br><b>The following additions are based on features from the LifeGen development build. New code and dialogue were developed for Wilder Worlds to fit its existing systems. The newly included LifeGen artwork is credited to its respective artists.</b><br><br>• Mallow, Dawn, Blossom and Rust coats, Freckled markings, new eye colours and more white and tortie patterns.<br>• Accessory categories, camp thought and relationship hover summaries, and two tornado Clan symbols.<br>• Social groups of three, personality-led courtship and conversations, and the possibility of unselected founding warriors appearing later as loners.<br>• Optional random mentor assignment, new ceremony details and solo training, Stealth as a separate skill, Skill Recall, and apprentice practice as a deputy focus.<br>• More location artwork and biome-specific outings, training routes and honeycomb gathering.<br>• Concussion, venom injuries, greencough descriptions, poisonous yew specimens and recovery from acquired leg or tail loss.<br>• Three-moon shelf life for new prey, with previously stored prey retaining its original expiry.<br>• Event filtering by role, keyboard customization, Page Up and Page Down navigation, and local bug reporting.<br><br><b>Wilder Worlds relationships and daily life</b><br><br>• Cats with strained mate bonds can work through disagreements over several weeks, reconcile or eventually separate if their relationship continues to deteriorate.<br>• Added more medicine cat interactions, parent and kit moments, pregnancy reactions and affair discovery dialogue.<br>• Cats have additional everyday thoughts suited to personality, age, role and residence.<br>• Group friendships and romances carry over to later conversations. Gathering conversations vary with each cat\'s personality and recent interactions.<br>• Ceremonies reflect relationships, mentors, parents and training. Skill Recall preserves the separate faith skill.<br>• Deputy abilities influence Clan hunting and diplomacy. Apprentices can remember and practise shared lessons with their mentors.<br>• Discover more mapped locations, with new hunting encounters, seasonal dangers, training routes, dates and allied border patrols.<br>• More Moonplace greetings and failed murder reactions. Fixed failed poisoning attempts sometimes using the wrong condition type.<br>• Concussion and venom use the weekly recovery system. Prey summaries show estimated demand and spoilage.<br>• Relationship and faith news include clearer announcements and tooltips. Patrol unread indicators clear as reports are opened.<br>• Improved save list loading and reduced repeated resource reads when opening a Clan. Save-loading errors include more context where available.<br><br><b>Crash fixes and saves</b><br><br>• Fixed a crash when switching between the History and Notes subtabs.<br>• Fixed missing patrol support routines that could interrupt a completed outing, border trace or conversation with a mentor.<br>• Simplified journal filtering and repaired several English text errors.<br>• Fixed older Clan saves failing to load when a saved cat was missing from the expected Clan roster.<br>• Fixed interrupted expeditions leaving the Patrols screen unavailable or preventing the game from being saved.<br>• Fixed Skip Moon stopping after just one week when there was no decision to make.<br>• Fixed cross-Clan mate visits getting stuck and reunited mates being unable to part ways again.<br><br><b>Clan life and relationships</b><br><br>• Restored Clan news for births, deaths, ceremonies and outside cats joining the Clan.<br>• You can tease your sibling about fixing up your own nest after helping with nursery bedding. Turning them down now affects your relationship.<br>• Nursery memories now affect the relationships between kits and the cats they spend time with.<br>• Cats keep their established mates and known siblings if one joins a Clan. Unknown family connections stay hidden until discovered.<br>• New arrivals begin with more appropriate relationship levels, and Clans are less likely to become overwhelmed by outsider recruitment.<br>• Added more personal conversations, reactions and small stories around camp, including moments between parents and their kits.<br>• You can discover private meetings between cats and choose whether to listen, respect their privacy or ask about them afterward.<br><br><b>Health and faith</b><br><br>• Fixed fleas persisting for multiple moons and improved recovery when a Clan has no medicine cat.<br>• Former kittypets may recognize when Twolegs are searching for them, and can occasionally suggest seeking Twoleg care for a seriously ill or injured Clanmate.<br>• Faith can develop through a cat\'s beliefs and experiences. Faith-related skills are displayed separately from ordinary skills.<br>• The compact cat profile follows the new overview design with labelled social actions and dedicated About and Clan life panels. Feelings are in Relations, and Insult, Flirt and eligible Mate or Affair actions have their own direct buttons. Health conditions have an expanded horizontal scrolling area, with colours for urgent and contagious problems. The separate View faith button opens the belief meter, personality-specific outlook and bonus faith skill. Relations, history, notes, settings and accessories now have full-width framed panels, clearer navigation and larger accessory previews.<br><br><b>Profiles, cat lists and customization</b><br><br>• Improved cat residence and afterlife grouping, including cats with an unknown residence.<br>• Fixed accessory selection and scrolling during customization, and improved trait selection.<br>• Improved cat-card PNG exports and fixed the Training Hollow control overlapping the Clan cat list.<br>• Sunshine, Soot and Honey coat colours have returned.<br><br>Thank you for the screenshots, suggestions and bug reports!!<br><a href="https://discord.gg/26ccZuJUK">Join the Wilder Worlds Discord</a>'

        self.changelog_text = UITextBoxTweaked(
            file_cont,
            ui_scale(pygame.Rect((10, 65), (480, 325))),
            object_id="#text_box_30",
            line_spacing=0.95,
            starting_height=2,
            container=self,
            manager=MANAGER,
        )

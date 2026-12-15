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
            'Alpha v0.1.02 | LifeGen v0.7.7.5',
            ui_scale(pygame.Rect((0, 35), (500, -1))),
            line_spacing=1,
            object_id="#changelog_popup_subtitle",
            container=self,
            anchors={"centerx": "centerx"},
        )

        file_cont = (
            'LIFEGEN WILDER WORLDS - ALPHA v0.1.02 Build WW-ALPHA-0.1.02-2026.12.14 | Windows alpha | LifeGen v0.7.7.5<br><br>CORE<br><br>GAMEPLAY AND PROGRESSION<br>- Added the option to Skip Week or Skip Moon from Events.<br>- Skipping a moon advances four individual weeks and combines their events into one feed.<br>- Weekly simulation still runs for each of those four weeks, including patrols, relationships, health and Clan activities.<br>- Moon skips pause when the player needs to make a decision.<br>- Interrupted moon skips can be resumed without starting another four weeks.<br>- Added MC has deputy/leader patrol permissions under Clan Settings.<br>- Players can enable manual patrol management regardless of their character&#x27;s rank, including while playing as a kit.<br>- The deputy stops automatically assigning patrol crews when manual management is enabled.<br>- Available warriors who haven&#x27;t been sent out are automatically assigned patrols when advancing time.<br>- Those automatic patrols generate reports in the Patrols event category.<br>- Players must still fulfill their character&#x27;s assigned responsibilities.<br>- Manual patrol permissions are disabled by default.<br><br>CLAN LIFE AND CONVERSATIONS<br>- Clanmates can now learn about births through ordinary conversations.<br>- Cats can tell other cats about a litter they witnessed.<br>- Cats who heard the news secondhand can identify who told them.<br>- Birth announcements account for which parents were actually present.<br>- Private information surrounding a kit&#x27;s origins is kept out of ordinary Clan gossip.<br>- Cats who witnessed congratulations can discuss the occasion afterward.<br>- Congratulations can spread through conversations between Clanmates.<br>- Cats involved in certain camp arguments can privately confide in a player they trust.<br>- Each participant can give their own account of what happened.<br>- The player&#x27;s response matters when a cat confides in them.<br>- Private disclosures stay between the cats involved.<br>- Improved family conversations so dialogue reflects the choices the player actually made.<br>- Family members now respond more appropriately when a cat hesitates, wants space or accepts physical comfort.<br><br>RAIDS, OCCUPATIONS AND FAMILY SURVIVAL<br>- Kits aged one to five moons can seek shelter with a willing parent during a Clan occupation.<br>- Families seeking shelter can have their request heard privately at dusk.<br>- Families can flee together at night.<br>- NPC families check that everyone involved is available before leaving.<br>- A delayed family departure no longer holds up unrelated occupation decisions.<br>- Interrupted departures preserve the household and its members together.<br><br>INTERFACE AND ACCESSIBILITY<br>- Clicking an empty area of a popup no longer automatically closes it in the corrected windows.<br>- Scrolling over non-interactive areas no longer dismisses those windows.<br>- Improved the handling of accidental mouse input during Spend Time and Practice.<br>- Pinned cat information cards can be deliberately dismissed.<br>- Adjusted spacing between buttons on the Cats screen.<br>- Adjusted patrol navigation and category controls.<br>- Corrected overlapping controls involving the Journal, Expeditions and Remove All buttons.<br>- Allowed more room for messages explaining why an activity is unavailable.<br><br>PATROLS AND CRASH FIXES<br>- Fixed the reported bch_bord_trackrogue5 crash when advancing time.<br>- Identified and corrected eight affected border patrol encounters across beach, forest, plains and wetland territories.<br>- Tracking patrols can now lose a trail when no other valid outcome exists.<br>- Existing tracking skills and evidence of previous visits still influence the outcome.<br>- Corrected ambiguous patrol choices involving rabbits, cries in the mountains and a winter apprentice hunt.<br>- Improved the handling of water rescue outcomes.<br>- Improved recovery when a patrol is interrupted or fails to complete.<br><br>THE WARRIOR&#x27;S PATH<br>- Hunting assessments now account for prey found in the relevant habitat.<br>- Automatically completed assessments retain information about the actual outcome.<br>- Newly graduated warriors can tell other cats about prey they caught during their assessment.<br>- Assessment stories can be shared with multiple listeners.<br>- Assigned assessment locations are checked before the cats depart.<br>- Manual patrol management accounts for existing training and work assignments.<br>- Cats already sent on patrol are excluded from automatic end-of-week patrols.<br>- Automatic patrol assignments prioritize uncovered patrol duties before additional hunting trips.<br>- Improved mentor assessment dialogue coverage.<br><br>ECHOES OF THE CLANS<br>- Added Gather once a season under Clan Settings.<br>- Players can choose between Gatherings every moon or every three moons.<br>- Monthly Gatherings remain the default.<br>- Changing the frequency preserves a Gathering already underway.<br>- Leadership absences are now counted by missed Gatherings.<br>- Diplomatic patrols and follow-up assignments account for the selected Gathering frequency.<br>- Patrols completed within their deadline can report at the next available Gathering.<br>- Hearing verdicts now appear in Events.<br>- Improved the delivery of public Gathering decisions and diplomatic updates.<br>- Prevented duplicate reports and inappropriate disclosure of private discussions.<br><br>BEYOND THE BORDERS<br>- Patrol planning now respects territory activities that already occupy a cat&#x27;s time.<br>- Improved handling of weekly, monthly and time-specific territory commitments.<br>- Improved checks for whether a patrol can depart for an assigned location.<br>- Reduced repeated processing of territory records.<br><br>PERFORMANCE AND STABILITY<br>- Reduced repeated calculations when generating patrol choices.<br>- Reduced unnecessary processing of wildlife encounters.<br>- Reduced repeated relationship and dialogue eligibility checks.<br>- Improved how the game temporarily preserves information in case a patrol fails.<br>- Reduced unnecessary copying of game data.<br>- Fixed a startup issue involving example cats attempting to access their history before a Clan was selected.<br>- Improved save recovery for longer Windows file paths.<br><br>GETTING STARTED<br>Choose New Clan to begin. This build includes Core and its selected expansions; no separate LifeGen installation or installer is needed. Read QUICK_START.txt beside the application for the main controls and limits.<br><br>SAVES AND UPDATES<br>Saves and logs are under %LOCALAPPDATA%\\Wilder Worlds, in the profile for the alpha-0.1 folder and then the expansion profile. The alpha starts fresh and does not load the working game&#x27;s Clans. Save and close the game before replacing a build, back up your Clan, and extract the complete update into a new folder.<br><br>This is an alpha. Loading times, assessment scene coverage and some event wording still need improvement. Older WW saves are not guaranteed compatible with every update. Base-LifeGen migration and changing a saved Clan&#x27;s expansion selection are not supported by this release.<br><br>Report WW-specific issues in the &quot;Sharkrok&#x27;s LifeGen: Wilder Worlds&quot; thread in the LifeGen Discord. Include the WW build, steps, screenshot and relevant log. The QUICK_START guide explains what information is useful.'
        )

        self.changelog_text = UITextBoxTweaked(
            file_cont,
            ui_scale(pygame.Rect((10, 65), (480, 325))),
            object_id="#text_box_30",
            line_spacing=0.95,
            starting_height=2,
            container=self,
            manager=MANAGER,
        )

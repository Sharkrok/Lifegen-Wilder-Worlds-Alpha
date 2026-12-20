import warnings

from .AllegiancesScreen import AllegiancesScreen
from .CeremonyScreen import CeremonyScreen
from .ChangeGenderScreen import ChangeGenderScreen
from .ChooseAdoptiveParentScreen import ChooseAdoptiveParentScreen
from .ChooseMateScreen import ChooseMateScreen
from .ChooseMentorScreen import ChooseMentorScreen
from .ClanScreen import ClanScreen
from .ClanSettingsScreen import ClanSettingsScreen
from .TalkScreen import TalkScreen
from .ChooseRebornScreen import ChooseRebornScreen
from .AchievementScreen import AchievementScreen
from .MurderScreen import MurderScreen
from .DeputyScreen import DeputyScreen
from .NameKitsScreen import NameKitsScreen
from .AffairScreen import AffairScreen
from .QueenScreen import QueenScreen
from .MoonplaceScreen import MoonplaceScreen

from .EventsScreen import EventsScreen
from .FamilyTreeScreen import FamilyTreeScreen
from .LeaderDenScreen import LeaderDenScreen
from .ListScreen import ListScreen
from .MakeClanScreen import MakeClanScreen
from .MedDenScreen import MedDenScreen
from .MediationScreen import MediationScreen
from .PatrolScreen import PatrolScreen
from .ProfileScreen import ProfileScreen
from .RelationshipScreen import RelationshipScreen
from .RoleScreen import RoleScreen
from .Screens import Screens
from .SettingsScreen import SettingsScreen
from .SpriteInspectScreen import SpriteInspectScreen
from .StartScreen import StartScreen
from .SwitchClanScreen import SwitchClanScreen
from .WarriorDenScreen import WarriorDenScreen
from .GiftScreen import GiftScreen
from .ElderStoryScreen import ElderStoryScreen
from .enums import GameScreen


screens = None
screen_dict = {}


def rebuild_all_screens():
    global screens
    screens = Screens()

    enum_to_class = {
        GameScreen.PROFILE: ProfileScreen,
        GameScreen.CEREMONY: CeremonyScreen,
        GameScreen.CHANGE_ROLE: RoleScreen,
        GameScreen.SPRITE_INSPECT: SpriteInspectScreen,
        GameScreen.MAKE_CLAN: MakeClanScreen,
        GameScreen.ALLEGIANCES: AllegiancesScreen,
        GameScreen.CAMP: ClanScreen,
        GameScreen.LIST: ListScreen,
        GameScreen.MED_DEN: MedDenScreen,
        GameScreen.WARRIOR_DEN: WarriorDenScreen,
        GameScreen.LEADER_DEN: LeaderDenScreen,
        GameScreen.EVENTS: EventsScreen,
        GameScreen.SETTINGS: SettingsScreen,
        GameScreen.CLAN_SETTINGS: ClanSettingsScreen,
        GameScreen.START: StartScreen,
        GameScreen.SWITCH_CLAN: SwitchClanScreen,
        GameScreen.PATROL: PatrolScreen,
        GameScreen.CHOOSE_MATE: ChooseMateScreen,
        GameScreen.CHOOSE_MENTOR: ChooseMentorScreen,
        GameScreen.CHOOSE_ADOPTIVE_PARENT: ChooseAdoptiveParentScreen,
        GameScreen.RELATIONSHIP: RelationshipScreen,
        GameScreen.FAMILY_TREE: FamilyTreeScreen,
        GameScreen.MEDIATION: MediationScreen,
        GameScreen.CHANGE_GENDER: ChangeGenderScreen,


        GameScreen.MURDER: MurderScreen,
        GameScreen.AFFAIR: AffairScreen,
        GameScreen.GIFT: GiftScreen,
        GameScreen.TALK: TalkScreen,
        GameScreen.MOONPLACE: MoonplaceScreen,
        GameScreen.NAME_KITS: NameKitsScreen,
        GameScreen.CHOOSE_REBORN: ChooseRebornScreen,
        GameScreen.CHOOSE_DEPUTY: DeputyScreen,
        GameScreen.ACHIEVEMENTS: AchievementScreen,
        GameScreen.ELDER_STORY: ElderStoryScreen,
        GameScreen.QUEEN: QueenScreen
    }

    for enum, classobj in enum_to_class.items():
        screen_dict[enum] = classobj(enum)


def get_screen(screen: GameScreen):
    if screen not in screen_dict:
        from wilder_worlds_core.feature_routes import dispatch
        supplied=dispatch('screen.'+screen.value, screen)
        if supplied is None:raise LookupError('This screen is unavailable in the selected feature configuration.')
        screen_dict[screen]=supplied
    return screen_dict[screen]


rebuild_all_screens()

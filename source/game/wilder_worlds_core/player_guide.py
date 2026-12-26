"""Player reference, opened from the main menu or the Events screen."""

from functools import wraps
from html import escape

# Each chapter has room for nine topics. Only list paths a player can open.
CHAPTERS = {
    "Start": (
        ("From LifeGen",
         "What should I do first?",
         "Start on Events. Read the news, then open Clan activities to see what you’ve been asked to do. A week gives you one day to plan in detail. When you skip, the Clan carries on and you get the news you missed.",
         "Want to go out? See Patrols for duties and outings. For Gatherings, private visits or expeditions, look under Beyond camp. To find the two hearts, open Cats and choose Mates and kits.",
         "Your age and rank change what you can do. Kits can explore nursery life, apprentices have lessons and leaders can make decisions for the Clan. You can still help organize a patrol even if you can’t join it."),
        ("Family ties",
         "Finding your family",
         "Birth parents and the cats who raise a kit can be different. If you don’t know your birth parents, listen for details that match your early memories. It may take several meetings before you’re sure enough to ask.",
         "Once a parent tells you the truth, keep it private or choose About my family in Talk to confide in a Clanmate. If you both want to stay in touch, you can keep meeting even if you live apart.",
         "Spend time with an adult relative or a mate to ask how things have been. They might want more time together or a little space. They can remember what you promised."),
        ("New Clan", "Where will you grow up?",
         "Pick a size and age for your Clan. Size also gives neighboring Clans a starting point. Their families and ranks can differ.",
         "Total Clans includes yours. Choose 4, 5 or 6. Open Clan customization to name the other Clans and pick their symbols, or let the game choose.",
         "Choose Clan color when naming your Clan. Play settings lets you set up your game before you finish.",
         "Next to Littermates, choose Background. Even with outsider parents, you grow up in the nursery. Found as a kit keeps your birth parents unknown."),
        ("Your cat", "Making your own cat",
         "If white patches cover your points, you can keep both markings or pick which one to keep. The name dice favor looks, then skills and personality.",
         "Choose a kit or customize your own. Use the arrows to look through your coat, markings, eyes, scars, accessories and skills.",
         "On the naming screen, check your family choices. Random leaves that part of your story up to the game. Back lets you revisit your design."),
        ("Gene information", "Colors of the Clans",
         "Open Gene information on a cat’s profile. You can read their coat details and turn Hidden genes on if you want to see the alleles they carry.",
         "Choose Offspring preview and select a female and male cat. Trait chances shows how their genes might combine. With Hidden genes off, the prediction uses their visible traits.",
         "The previews are possible coats, with illustrative eyes and markings. A particular litter can look different. Looking at a preview does not change anyone’s genes."),
        ("Saving", "Keeping your Clan",
         "Use Save Clan on Events or in camp before you leave. Wait for the save to finish before closing the game.",
         "Continue returns to your last Clan. To play a different save, use Switch Clan on the main menu.",
         "If a save fails, keep the error text and your original save. Avoid making another Clan with the same name while you sort it out."),
        ("Settings", "Where did that button go?",
         "Open Settings at the bottom right in your Clan. The speaker beside it toggles sound. Customization has den labels, Cat names and Clan name colors. Game options opens display, sound and controls. For Clan stats, open Clan Allegiances.",
         "Role settings include Auto-train and the optional Queen role. Parents can look after kits with that role off.",
         "Some actions only appear at the right age, rank or point in your story. Check your own profile and the den for your rank."),
    ),
    "Clan life": (
        ("Week or moon",
         "How far should I skip?",
         "One moon lasts four weeks. Skip week moves ahead one week. Skip moon plays through four weeks and brings the reports together.",
         "An interruption can leave weeks to play. Finish the choice, then use Skip moon again to carry on. Starting a separate week ends that combined skip.",
         "Before you skip, check Requests and any visits you promised to make. You can leave the Clan’s routine patrols to your deputy."),
        ("Events",
         "Finding a report",
         "Pick a category on the left. An exclamation mark means there’s news. Use the arrows below the log to turn pages. Click a linked name to see the cat’s card or double-click to open the profile.",
         "Patrols lists outings you joined or heard about. Check Births & deaths for a loss and watch for the vigil and the reactions of cats who knew them. A Clanmate may know something you haven’t heard yet.",
         "Want more everyday scenes in Events? Turn on Broader Clan news in Settings. Your cat still remembers only what they saw or heard."),
        ("Camp and dens", "Finding your Clanmates",
         "To Camp takes you back to the clearing. Check the weather at the top left and pick a den to see who’s there.",
         "Look for kits and their carers in the nursery, apprentices in their den and warriors in theirs. The leader’s den is where you can check on Clan business."),
        ("Nursery", "Before you’re six moons old",
         "Choose Nursery life on Events or in the nursery. Pick a moment, then decide what to do. Try another moment if you’d rather do something else.",
         "A kit can ask about news, play or spend time with family. What you remember can depend on who was there and what they were willing to tell you."),
        ("Ranks", "Changing responsibilities",
         "As you grow, check the den for your rank and the activities available to you. A ceremony can change who trains you and which jobs you can take.",
         "If you lead the Clan, check the leader’s den before a ceremony. Patrol permissions alone don’t make you leader."),
        ("Medicine training", "Becoming a medicine cat apprentice",
         "Kits who are curious about plants or interested in herbs can train as medicine cats. At four or five moons, a medicine cat with room for an apprentice may offer to teach you.",
         "You can also choose Discuss medicine training at your ceremony if a mentor is free. Accept the offer, check your mentor’s name and choose Begin my training.",
         "Already a warrior apprentice? Go to your profile, open Cat Settings and choose Manage roles. If you’re eligible, choose Switch to medicine cat apprentice."),
        ("Ceremonies", "Who gets a new name?",
         "Check Ceremonies after a skip. A change of rank can bring a mentor, a new name or new duties.",
         "Look at the cat’s History for what happened earlier. A former mentor and a current mentor can both be part of a cat’s story."),
        ("Life stories", "A Thousand Moons",
         "Open History on a cat’s profile, then Cat records and Life stories. Browse their major life events and the other categories. You can read moments your cat knows about, with the moon they happened.",
         "Choose Remembrance under Cat records to look back on the cats and losses they remember."),
        ("Everyday time", "A little time with your Clanmates",
         "Open a Clanmate’s profile and choose Talk. Spend time together may offer grooming, a game, bedding or a quiet visit. These short conversations leave your outing slots free.",
         "Adult cats can ask an experienced Clanmate about a shared skill. Look for Ask about in Talk when you know someone with more experience in one of your skills.",
         "Clanmates remember time spent together. Look for the same cat again in later weeks to continue a friendship or talk through a disagreement."),
    ),
    "Patrols": (
        ("Pick a team", "Sending cats out",
         "On Patrols, click Filter able cats. Pick Age, Rank or Favorites. Pick the same one again to reverse the order. Click once to see a card. Double-click to add the cat. Double-click a team member to take them off.",
         "The plus buttons fill spaces on the team. Remove all clears it. Check Skills & traits before you decide who should go."),
        ("Permissions", "Can I send someone else?",
         "Turn on MC patrol permissions in Settings to pick crews yourself, even if you’re a kit. You still have to be available for your own assignments.",
         "With manual control on, you get first pick. When you skip, available warriors you didn’t send can still go out. Look under Patrols to see what came back to camp. As a kit you can ask a Clanmate about it."),
        ("Clan activities",
         "Who’s going where?",
         "Open Clan activities in camp or on Events. This week shows your next duty. Choose Dawn, Day, Dusk or Night to check the plans for that part of the day.",
         "Select an activity to see who’s going, what’s expected of you and whether you can join. Afterward, check its report. Last week lets you catch up on outings you missed.",
         "Open Requests to see who wants a word with you. Select their profile and choose Spend Time to answer. Looking at a request won’t use a time slot."),
        ("Time and risk", "Before you go",
         "Once you’ve finished your duties, pick a free time and add yourself to the patrol. Go alone or add Clanmates and ask them to come along.",
         "Choose the time and type of patrol. A busy or recovering cat may have to stay home. Try another time or a different crew.",
         "Danger above the team is an estimate. Once you reach an encounter, compare the risks for each choice. Stripes mean there isn’t a reliable estimate. Even an easy hunt can go wrong."),
        ("Training", "Lessons and assessments",
         "Check your assignments. Attend outing starts your lesson with the assigned cats. For weeks you’d rather skip, turn on Auto-train in Role settings.",
         "After a hunt, choose how much to tell your mentor. They may ask about a step you rushed or a catch you timed just right. If you look up to your mentor, some of their habits may rub off on you. On your first hunt together as warriors, they might remember a catch from your assessment."),
        ("Free time",
         "Planning an outing",
         "Finish your duties, then choose Plan outing in Clan activities. Pick a time to see who’s free, sleeping or already out with other cats. A busy Clanmate may be free later.",
         "Invite someone and check their answer before leaving. If you’d rather go alone, leave the other places open.",
         "An unexplained absence doesn’t tell you where a cat went. If you notice someone missing at dusk or at night, try talking to them next week."),
        ("Beyond patrols",
         "When plans change",
         "The deputy tries to send cats suited to each expedition. A less experienced deputy can misjudge the risks or send rivals together. A good day on patrol can change how those cats see one another.",
         "For a return report, check Events. If it points to a follow-up trip, open Patrols and check Expeditions. You can also find leads in the destination list.",
         "Hunting, training and border patrols still matter. If a Clanmate wants to discuss an outing afterward, check Requests in Clan activities."),
        ("Territory", "Beyond camp",
         "Open Territory to see where the Clan can go. Check the route and which cats are available before setting out.",
         "Observe a location to check its conditions. If your cat notices a trail, return to the same place and choose Follow the trail when scouting is available. The survey notes keep track of your clue.",
         "At the border, another cat’s scent might be old. Read what your patrol actually saw before deciding what happened."),
    ),
    "Cats": (
        ("Cards", "Which cat was that?",
         "Click a name to see the cat, their Clan and their age. Use Family tree to follow their relatives. Double-click a linked name to open the profile directly.",
         "If two cats share a name, check the Clan and age. Share on a profile saves a picture of the cat at their current age."),
        ("Profiles",
         "Reading a profile",
         "About shows appearance, trait and skills. Hover there for skill progress. Clan life lists role, experience, apprentices, origin, parents and mates where known.",
         "Open Health & Faith to check conditions and beliefs. Relations leads to family, friendships and feelings. Cat Settings holds options for names, roles, family and mentors.",
         "Open Wardrobe to try on accessories. Click a tile to wear or remove it. Pose and age are previews. Remove all clears the outfit. Choose Save to keep your changes."),
        ("Names and colors", "Tell Clans apart",
         "In Settings, open Customization. Use Cat names to change the names the game can choose. To change how names look in stories, turn on Clan name colors and choose Edit colors.",
         "Choose a Clan or Outsiders and adjust the red, green and blue values. Save your palette when you’re happy with it."),
        ("Talk", "What will they tell me?",
         "Talk to the cat who saw something first. A Clanmate who heard the story later may only know part of it.",
         "If a friend tells you something in confidence, ask before bringing another cat into it. When you pass along patrol news, you can only repeat what you heard.",
         "A cat can like you and still keep a secret. Family ties, old arguments and how safe a cat feels with you can all change the answer. Spend Time is another way to get closer."),
        ("Feelings", "How do they feel about you?",
         "Open another cat’s profile, then Relations and Feelings. Read both directions. You might trust them much more than they trust you.",
         "When you mediate, either cat can refuse to talk. Asking takes your turn even if they walk away.",
         "A mate, sibling or mentor can still be angry with you. Don’t assume they’ll talk about something private just because you’re family."),
        ("History", "Looking back",
         "On a cat’s profile, open History for Cat records and earlier events. Check your own profile for your Journal.",
         "On your own profile, open History, Cat records and What you know for important discoveries and things shared with you in private.",
         "A memory belongs to the cat who experienced it. What you read there and what the whole Clan heard can differ."),
        ("Mates and kits",
         "What do the two hearts do?",
         "Use Cat Settings to choose a mate. Adult pairs have no fixed age gap. Cats under 24 moons can’t start a bond with a senior or much older elder. Apprentices can only court close peers.",
         "Mate / Kits is the double heart beside Flirt on a profile. Both cats must be 14 moons or older. With a mate in camp, press once to try next moon. Adoption depends on Clan settings.",
         "With a cross-Clan partner, this saves a question for your next private visit. Arrange the meeting separately. Either of you can say no.",
         "Other invitations need mutual romantic interest. Affair means one of you has another mate. Hover over a gray button for the reason. Check Cat toggles, recovery time and Clan settings."),
        ("Investigate", "Looking into a death",
         "In your profile, open History, Cat records, then Clan stories. Investigate lists recent deaths in your Clan. Pick one to see your notes.",
         "Follow one lead per case each week. Ask a friend for help, search the trail or question a Clanmate. Give them time to talk or ask who might have left the fur you found.",
         "After two clues you can confront a suspect. A wrong accusation can cost you their trust. You can keep a confession private. Ask another cat to speak up with you if they know something. Check your notes to see who’s ready to help before you choose Tell the Clan."),
        ("Dangerous", "Choices you can’t take back",
         "Open Dangerous on your own profile. Have an affair appears only if you have a living mate and someone eligible to approach.",
         "A murder can fail, be witnessed or cost you your own life. Cats with suitable skills get estimates of their chances. How well you hide your tracks and whether an accomplice can keep a secret can affect discovery.",
         "An accomplice can refuse. Even an attack the Clan never learns about can follow you after death."),
    ),
    "Supplies": (
        ("Fresh-kill", "Will there be enough prey?",
         "Open Supplies and check fresh-kill. Compare the pile with the weekly need for a short skip and the moon’s need for four weeks.",
         "The log shows what the Clan caught and ate. Fractions are portions of prey. The amount needed can change as kits grow or more cats join."),
        ("Feeding", "When prey runs low",
         "Check Feed Cats and the log before you ration prey. Pick who to feed or feed everyone. Change Tactics lets you adjust how food is shared.",
         "Try a hunting patrol before you skip. A full patrol is no guarantee of a full pile."),
        ("Medicine", "Caring for sick Clanmates",
         "Check Health & Faith on a cat’s profile to see what’s keeping them from work. Check the herb stores before you send a patrol out for more.",
         "Open the medicine den and Care & knowledge to browse Illnesses, Remedies and Herbs or choose Care & study. Patient rounds let qualified cats record what they see, compare symptoms at later checks and follow up with recovering patients.",
         "Medicine cats and their apprentices can attend a half-moon meeting when the Clan is 6, 12, 18 moons old and so on. Look for the moon on your profile while you’re in camp and well enough to travel."),
        ("Prophecies", "Beneath Silverpelt",
         "In the medicine den, open Prophecies and journeys. Current signs shows the active prophecy, if there is one. Ask the healers for their interpretations as the signs change.",
         "Under Journey and gifts, check who is available to travel and what the next stage requires. A journey can take cats away from their normal work. Past prophecies keeps earlier accounts.",
         "On your own profile, look under History, Cat records and What you know for discoveries. Think carefully about who you share a sign with."),
    ),
    "Beyond camp": (
        ("Other Clans",
         "News from across the border",
         "Open Cats and Choose group to see a neighboring Clan or outsiders. Check the Clan on the card before opening a profile.",
         "Patrols, visitors and Gatherings can bring news home. If you stayed behind, a cat who attended may fill you in.",
         "The deputy aims to cover each Clan border at dawn and again later. During short days the second patrol leaves earlier. Medicine cats usually look for herbs farther from the border. At a Gathering they may offer surplus herbs."),
        ("Gatherings",
         "Your evening at Fourtrees",
         "Open Gatherings on Events. If you’re attending, click cats to mingle before the speeches. Hover Names shows names and IDs. Check Requests under Choose a seat to see who’s saving you a place.",
         "Sit beside a friendly cat with room or settle on your own. Nearby cats shape what you overhear. A Clanmate might also notice who you sit close to.",
         "Follow Speeches as each leader takes a turn. A leader can leave things out. Ask a cat who was there about a border fight. Back home, someone may pull you aside to ask about a particular cat."),
        ("Private visits", "Interwoven Fates",
         "Open Private visits from camp or Events. If you use Clan activities, look under its Private visits tab. Choose an existing cross-Clan mate or a mutually trusted friend and arrange a free Dusk or Night.",
         "You can ask a mate about kits using the two hearts beside Flirt, then discuss it when you meet. Either cat can disagree. Talk to them before telling the Clans about your relationship.",
         "If you’re expecting kits, discuss the future with your mate. Open Relations and look for Family secrets under Bonds & family. Breaking a promise can cost you their trust. If both Clans know, the leaders may dispute where the kits belong."),
        ("Expeditions",
         "Following an expedition",
         "From six moons on, look under Patrols. Check Expeditions when you have a report to follow up on. When choosing a patrol destination, check the Expeditions tab for available leads.",
         "Read the request and match the team to the job. Your deputy usually gives expeditions priority. A good deputy considers experience, skills and how the cats get along.",
         "Check Events for the return report. A patrol may bring back another lead. Cats who are away can miss duties or a Gathering."),
        ("Disputes", "Who knows what happened?",
         "There’s a difference between hearing a rumor and seeing something yourself. When a dispute comes up, check who made the claim and what the witnesses know.",
         "Being accused, shunned or exiled doesn’t prove a cat committed a murder."),
        ("War and peace", "When the Clans are fighting",
         "Ask Clanmates about the war through Talk. Cats with different experiences or personalities may favor defending their border, pressing their claim or seeking peace.",
         "With Echoes of the Clans enabled, a Clan leader can issue border orders, or consider advice from Clanmates. A proposed peace meeting still needs representatives from both sides.",
         "When hostilities end, cats may bring up earlier conversations about the war.",
         "A large enough Dark Forest army can threaten the living Clans. StarClan may come to their aid. Spirits lost in battle fade. If the Dark Forest wins, its commander chooses living leaders and deputies from the defeated Clans."),
        ("After death",
         "StarClan or the Dark Forest?",
         "A recorded murder, a deliberate murder attempt by your cat or willingly helping in one sends that cat to the Dark Forest. Faith can’t cancel it. A dark dream or a cruel thought alone doesn’t count.",
         "Otherwise your Clan’s guide, faith and past actions influence where you go. Outsiders and exiles may go to the Unknown Residence.",
         "If your cat has Ghost Sense, look closely in camp and at Fourtrees. Occasionally you may spot a familiar face no one else can see. Click the visitor to talk."),
        ("A bad dream", "Who can I tell?",
         "After a frightening visit, open History, Cat records and Clan stories on your profile. Choose After the dream within four weeks.",
         "You can keep it to yourself or confide in a current or former mentor you trust. Sharing a bad dream won’t give away the name of a cat you met there.",
         "If you’re a Dark Forest mentor, open a trainee’s Clan stories to offer training or practice with your apprentice. Push them too far and they can leave."),
        ("Dark dreams", "A path into the Dark Forest",
         "From six moons on, a violent act or a dark streak can draw you into a dream. Examine your surroundings for clues before exploring. You can always hide and wake up.",
         "Hear a lesson? Listen from cover or step into the ring. Noisy cats are easier to catch. Cats you recognize will show up in Clan life on their profiles. One practice bout won’t sign you up.",
         "Hiding lets you wake up and finish your skip. If you do something cruel again, you might find yourself back among the thorns.",
         "Accept a mentor’s offer to unlock Dark Forest patrols at night. You can leave through Dangerous on your profile. If you’ve overheard a lesson before, you might recognize the same voices next time. A dream alone won’t decide where you go when you die."),
    ),
}

TOPIC_PACKS = {
    "Gene information": "colors-of-the-clans",
    "Life stories": "a-thousand-moons",
    "Prophecies": "beneath-silverpelt",
    "Gatherings": "echoes-of-the-clans",
    "Private visits": "interwoven-fates",
    "A bad dream": "echoes-and-embers",
    "Dark dreams": "echoes-and-embers",
    "Clan activities": "the-warriors-path",
    "Training": "the-warriors-path",
    "Expeditions": "beyond-the-borders",
    "Beyond patrols": "beyond-the-borders",
}


def topics(chapter, selected):
    return [entry for entry in CHAPTERS[chapter]
            if entry[0] not in TOPIC_PACKS or TOPIC_PACKS[entry[0]] in selected]


def open_guide(screen):
    from scripts.game_structure import game
    import pygame
    import pygame_gui
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale
    from scripts.ui.windows.window_base_class import GameWindow
    from . import feature_ui as ui

    class Guide(GameWindow):
        def __init__(self):
            super().__init__(ui_scale(pygame.Rect(22, 70, 756, 560)))
            ui.text(self, (20, 8, 680, 45), "<b>Wilder Worlds   /   Player guide</b>", heading=True)
            self.sections = {}
            self.tabs = {}
            self.page = None
            self.tool_widgets = []
            self.tool_actions = {}
            self.controls_button = ui.button(self, (208, 508, 210, 30), "Keyboard controls")
            self.report_button = ui.button(self, (430, 508, 210, 30), "Bug report")
            for i, name in enumerate(CHAPTERS):
                button = ui.button(self, (15 + 120*i, 57, 119, 34), name)
                self.sections[button] = name
            self.chapter("Start")

        def clear_tools(self):
            for widget in self.tool_widgets:
                widget.kill()
            self.tool_widgets.clear()
            self.tool_actions.clear()

        def tool_page(self, kind):
            from . import player_controls as controls
            self.clear_tools()
            if self.page is not None:
                self.page.kill()
                self.page = None
            if kind == "keys":
                self.page = ui.text(self, (208, 105, 516, 60),
                                    "<b>Events keyboard controls</b><br>Select a key to change it. The Keybindings setting still controls whether shortcuts are active.")
                value = controls.preferences()
                for i, (name, (label, _)) in enumerate(controls.BINDINGS.items()):
                    button = ui.button(self, (215, 175 + 45*i, 505, 36), label + "  ·  " + value[name].upper())
                    self.tool_widgets.append(button)
                    self.tool_actions[button] = ("key", name)
                button = ui.button(self, (215, 452, 505, 35), "Restore default controls")
                self.tool_widgets.append(button)
                self.tool_actions[button] = ("reset",)
            else:
                self.page = ui.text(self, (208, 105, 516, 295),
                                    "<b>Report an issue</b><br><br>" + escape(controls.bug_report(game)).replace("\n", "<br>"))
                button = ui.button(self, (215, 435, 505, 35), "Copy bug report")
                self.tool_widgets.append(button)
                self.tool_actions[button] = ("copy",)

        def chapter(self, name):
            self.clear_tools()
            for button, label in self.sections.items():
                button.select() if label == name else button.unselect()
            for button in self.tabs:
                button.kill()
            self.tabs.clear()
            selected = getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
            for i, entry in enumerate(topics(name, selected)):
                button = ui.button(self, (15, 108 + 43*i, 175, 37), entry[0])
                self.tabs[button] = entry
            self.show_page(next(iter(self.tabs)))

        def show_page(self, selected):
            self.clear_tools()
            if self.page is not None:
                self.page.kill()
            for button in self.tabs:
                button.select() if button is selected else button.unselect()
            _, title, *paragraphs = self.tabs[selected]
            body = "<b>" + escape(title) + "</b><br><br>" + "<br><br>".join(map(escape, paragraphs))
            self.page = ui.text(self, (208, 105, 516, 390), body)

        def process_event(self, ev):
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                self.kill()
                return True
            if ev.type == pygame_gui.UI_BUTTON_START_PRESS:
                from . import player_controls as controls
                if ev.ui_element is self.controls_button:
                    self.tool_page("keys")
                    return True
                if ev.ui_element is self.report_button:
                    self.tool_page("report")
                    return True
                if ev.ui_element in self.tool_actions:
                    action = self.tool_actions[ev.ui_element]
                    try:
                        if action[0] == "key":
                            controls.cycle(action[1])
                            self.tool_page("keys")
                        elif action[0] == "reset":
                            controls.reset()
                            self.tool_page("keys")
                        else:
                            message = controls.copy_report(game)
                            self.tool_page("report")
                            self.tool_widgets.append(ui.text(self, (210, 474, 510, 42), escape(message), small=True))
                    except (OSError, RuntimeError, ValueError) as exc:
                        self.tool_widgets.append(ui.text(self, (210, 474, 510, 42), escape(str(exc)), small=True))
                    return True
                if ev.ui_element in self.sections:
                    self.chapter(self.sections[ev.ui_element])
                    return True
                if ev.ui_element in self.tabs:
                    self.show_page(ev.ui_element)
                    return True
            return super().process_event(ev)

        def kill(self):
            super().kill()
            screen._ww_guide = None
            entry = getattr(screen, "_ww_guide_entry", None)
            if entry is not None and entry.alive():
                MANAGER.set_focus_set(entry.get_focus_set())

    return Guide()


def install(cls, main):
    import pygame_gui
    from . import feature_ui as ui
    from scripts.ui.generate_button import ButtonStyles
    from scripts.ui.scale import ui_scale_value

    enter, handle, leave = cls.screen_switches, cls.handle_event, cls.exit_screen

    def clear(screen):
        for attr in ("_ww_guide", "_ww_guide_entry"):
            widget = getattr(screen, attr, None)
            if widget is not None and widget.alive():
                widget.kill()
            setattr(screen, attr, None)

    @wraps(enter)
    def start(screen, *args, **kwargs):
        clear(screen)
        result = enter(screen, *args, **kwargs)
        if main:
            entry = ui.button(None, (70, 10, 200, 30), "Player guide", style=ButtonStyles.MAINMENU)
            entry.set_position((screen.quit.rect.left, screen.quit.rect.bottom + ui_scale_value(10)))
        else:
            entry = ui.button(None, (626, 60, 149, 30), "Player guide")
        screen._ww_guide_entry = entry
        return result

    @wraps(handle)
    def event(screen, ev):
        if getattr(screen, "_ww_guide", None) is not None:
            return
        if (ev.type == pygame_gui.UI_BUTTON_START_PRESS
                and ev.ui_element is getattr(screen, "_ww_guide_entry", None)
                and ev.ui_element is not None):
            screen._ww_guide = open_guide(screen)
            return
        return handle(screen, ev)

    @wraps(leave)
    def exit_screen(screen, *args, **kwargs):
        clear(screen)
        return leave(screen, *args, **kwargs)

    cls.screen_switches, cls.handle_event, cls.exit_screen = start, event, exit_screen

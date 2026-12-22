"""Player reference, opened from the main menu or the Events screen."""

from functools import wraps
from html import escape

# Each chapter has room for nine topics. Only list paths a player can open.
CHAPTERS = {
    "Start": (
        ("From LifeGen", "What’s different in Wilder Worlds?",
         "You’re still playing one cat. Start on Events to see your age, this week’s news and what you can do next.",
         "A moon takes four weeks. You can play one week at a time or skip ahead. When someone needs an answer, the rest of the moon can wait.",
         "Your rank matters. A kit can play in the nursery. An apprentice has lessons to attend. You can organize patrols for the Clan without giving your own cat a warrior’s privileges."),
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
        ("Week or moon", "How far should I skip?",
         "Skip Week if you want to choose your own outings and see what changes as it happens. Skip Moon runs four weeks and puts their news together.",
         "An interruption can leave weeks to play. Finish the choice, then use the moon button again to carry on. Starting a separate week ends that combined skip."),
        ("Events", "Finding a report",
         "An exclamation mark on the left means there’s news. Patrols keeps the outings you went on and the ones another cat told you about. Open each new page to clear the mark.",
         "You see what your cat witnessed or heard about, including ceremonies and public announcements in your own Clan.",
         "Read the names in a report to see who was involved. Click a linked name for a card. Double-click for the profile. A cat mentioned in a story might live across the border."),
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
        ("Clan activities", "Who’s going where?",
         "Open Clan activities on Events. Pick Dawn, Day, Dusk or Night. Each box on the left lists one activity, the cats going and whether you’re expected.",
         "The next outstanding commitment is selected when you open the board. Check the free periods once your duties are finished.",
         "Choose the activity to read the details on the right. Check the names even if two groups are doing the same thing. Ask to join if there’s room in your day.",
         "An invitation doesn’t take up your time until you accept it. Last week shows what happened on the outings you missed."),
        ("Time and risk", "Before you go",
         "Once you’ve finished your duties, pick a free time and add yourself to the patrol. Go alone or add Clanmates and ask them to come along.",
         "Choose the time and type of patrol. A busy or recovering cat may have to stay home. Try another time or a different crew.",
         "Danger above the team is an estimate. Once you reach an encounter, compare the risks for each choice. Stripes mean there isn’t a reliable estimate. Even an easy hunt can go wrong."),
        ("Training", "Lessons and assessments",
         "Check your assignments. Attend outing starts your lesson with the assigned cats. For weeks you’d rather skip, turn on Auto-train in Role settings.",
         "After a hunt, choose how much to tell your mentor. They may ask about a step you rushed or a catch you timed just right. If you look up to your mentor, some of their habits may rub off on you. On your first hunt together as warriors, they might remember a catch from your assessment."),
        ("Free time", "Asking someone along",
         "An outing with friends is different from sending a patrol. You go along and your companions can say no. Check their replies before leaving.",
         "If you’re expected elsewhere, finish your assigned work first. A free afternoon doesn’t mean someone else has one too."),
        ("Territory", "Beyond camp",
         "Open Territory to see where the Clan can go. Check the route and which cats are available before setting out.",
         "Observe a location to check its conditions. If your cat notices a trail, return to the same place and choose Follow the trail when scouting is available. The survey notes keep track of your clue.",
         "At the border, another cat’s scent might be old. Read what your patrol actually saw before deciding what happened."),
    ),
    "Cats": (
        ("Cards", "Which cat was that?",
         "Click a name to see the cat, their Clan and their age. Use Family tree to follow their relatives. Double-click a linked name to open the profile directly.",
         "If two cats share a name, check the Clan and age. Share on a profile saves a picture of the cat at their current age."),
        ("Profiles", "Getting to know a cat",
         "About shows a cat’s age, appearance and the parents you know about. Clan life shows their role, training, personality and background.",
         "Check Health for injuries and illnesses. Hover over the Faith bar to see how the cat feels about StarClan and the Dark Forest.",
         "Open Cat Settings to change a name, gender, family, role or mentor. Relations shows the cats they know and how they feel.",
         "Click an accessory to put it on or take it off. If you pick a new one for the same spot, the old one stays in your inventory."),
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
        ("Mates and kits", "Family and relationships",
         "Check Relations and the family tree before choosing a partner. A cat can already have a mate or be unavailable. Flirting doesn’t guarantee a relationship.",
         "The two hearts beside Flirt let you ask about kits. You can both say no.",
         "When you spend time with an adult relative or a mate, you may ask how things have been. They can ask for more time together or space, and may remember what you agreed to do.",
         "If you don’t know who your birth parents are, you may meet one of them as you grow up. Listen for details that match your own memories. It can take several meetings before you’re sure enough to ask.",
         "Once a parent tells you the truth, you can keep it private or use About my family in Talk to tell a Clanmate you trust. If you both want to stay in touch, you can keep meeting even if you live apart."),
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
         "Check Health on a cat’s profile to see what’s keeping them from work. Check the herb stores before you send a patrol out for more.",
         "Open the medicine den and Care & knowledge to browse Illnesses, Remedies and Herbs or choose Care & study. Patient rounds let qualified cats record what they see, compare symptoms at later checks and follow up with recovering patients.",
         "Medicine cats and their apprentices can attend a half-moon meeting when the Clan is 6, 12, 18 moons old and so on. Look for the moon on your profile while you’re in camp and well enough to travel."),
        ("Prophecies", "Beneath Silverpelt",
         "In the medicine den, open Prophecies and journeys. Current signs shows the active prophecy, if there is one. Ask the healers for their interpretations as the signs change.",
         "Under Journey and gifts, check who is available to travel and what the next stage requires. A journey can take cats away from their normal work. Past prophecies keeps earlier accounts.",
         "On your own profile, look under History, Cat records and What you know for discoveries. Think carefully about who you share a sign with."),
    ),
    "Beyond camp": (
        ("Other Clans", "Neighbors have lives of their own",
         "Use Cats and Choose group to view a neighboring Clan or outsiders. Check the Clan on the card before opening a profile.",
         "You won’t see every private event in another camp. Patrols, visitors and Gatherings can bring news home."),
        ("Gatherings", "Your turn to speak",
         "Look for an exclamation beside Gatherings on Events. Read the news for each Clan, then look under Your participation for a chance to take part.",
         "A medicine cat may offer part of a bundle of herbs. They’ll keep enough for the sick cats back home.",
         "If you were there for a border fight, look for the other cat at the Gathering. You can ask for their side of the story. Back home, you’ll need someone who went to pass on the news."),
        ("Private visits", "Interwoven Fates",
         "Open Private visits from camp or Events. If you use Clan activities, look under its Private visits tab. Choose an existing cross-Clan mate or a mutually trusted friend and arrange a free Dusk or Night.",
         "You can ask a mate about kits using the two hearts beside Flirt, then discuss it when you meet. Either cat can disagree. Talk to them before telling the Clans about your relationship.",
         "If you’re expecting kits, discuss the future with your mate. Open Relations and look for Family secrets under Bonds & family. Breaking a promise can cost you their trust. If both Clans know, the leaders may dispute where the kits belong."),
        ("Expeditions", "Farther from home",
         "Check the destination and which cats will go before you agree. Look at their other duties first. Cats away from camp may miss work or a Gathering.",
         "Check Events when they return to see what they found."),
        ("Disputes", "Who knows what happened?",
         "There’s a difference between hearing a rumor and seeing something yourself. When a dispute comes up, check who made the claim and what the witnesses know.",
         "Being accused, shunned or exiled doesn’t prove a cat committed a murder."),
        ("War and peace", "When the Clans are fighting",
         "Ask Clanmates about the war through Talk. Cats with different experiences or personalities may favor defending their border, pressing their claim or seeking peace.",
         "With Echoes of the Clans enabled, a Clan leader can issue border orders, or consider advice from Clanmates. A proposed peace meeting still needs representatives from both sides.",
         "When hostilities end, cats may bring up earlier conversations about the war."),
        ("After death", "StarClan or the Dark Forest?",
         "A recorded murder, a deliberate murder attempt by your cat or willingly helping in one sends that cat to the Dark Forest. Faith can’t cancel it. A dark dream or a cruel thought alone doesn’t count.",
         "Otherwise your Clan’s guide, faith and past actions influence where you go. Kits normally follow their guide. Outsiders without a Clan and exiles may go to the Unknown Residence.",
         "In Talk, ask a trusted cat, elder or mentor about the ancestors. You can reflect on a sign you saw, a loss you know about or your beliefs. Your responses respect any faith setting you chose for your cat."),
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
            self.controls_button = ui.button(self, (208, 525, 210, 30), "Keyboard controls")
            self.report_button = ui.button(self, (430, 525, 210, 30), "Bug report")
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
            self.page = ui.text(self, (208, 105, 516, 416), body)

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

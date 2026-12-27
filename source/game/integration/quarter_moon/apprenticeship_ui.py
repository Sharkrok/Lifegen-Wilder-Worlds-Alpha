from html import escape
import pygame
import pygame_gui

from scripts.game_structure import game
from scripts.game_structure.game.settings import game_setting_get
from scripts.game_structure.game.switches import Switch, switch_set_value
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from wilder_worlds_core.hearing_jurisdiction import official
from wilder_worlds_core.player_clan import current

from . import apprenticeship as policy
from .clock import Calendar
from .milestone_choices import stamp


INVITATIONS = {
    "medicine": "Here, smell these two leaves. They look almost the same, don’t they? I could teach you how to tell them apart. Would you like to be my apprentice?",
    "mediator": "You pay attention when cats disagree. Would you like to learn how to help them understand each other?",
    "nursery": "You take such care with the younger kits. Would you like to learn how to help in the nursery?",
}
DISCUSS = {
    "medicine": "Discuss medicine training",
    "mediator": "Discuss mediation",
    "nursery": "Discuss caring for kits",
}


def tick():
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


class ApprenticeshipWindow(GameWindow):
    def __init__(self, conversation=None, *, early=None):
        from scripts.cat.cats import Cat

        self.actors = Cat
        self.player = game.clan.your_cat
        self.context = stamp(game)
        self.early = early
        self.at_ceremony = conversation is None
        self.conversation = conversation
        self.notice = ""
        self.confirmed = False
        self.widgets = []
        self.actions = {}
        super().__init__(
            ui_scale(pygame.Rect(80, 88, 640, 524)), click_outside_to_close=False
        )
        switch_set_value(Switch.window_open, True)
        self.draw()

    def text(self, rect, value, *, centered=False, bold=False):
        html = escape(value).replace("\n", "<br>")
        if bold:
            html = "<b>" + html + "</b>"
        style = "#text_box_30_horizcenter" if centered else "#text_box_30_horizleft"
        widget = UITextBoxTweaked(
            html, ui_scale(pygame.Rect(rect)), object_id=style, container=self
        )
        self.widgets.append(widget)

    def picture(self, rect, image):
        scaled = ui_scale(pygame.Rect(rect))
        widget = pygame_gui.elements.UIImage(
            scaled,
            pygame.transform.scale(image, scaled.size),
            container=self,
        )
        self.widgets.append(widget)

    def button(self, rect, label, action):
        widget = UISurfaceImageButton(
            ui_scale(pygame.Rect(rect)),
            label,
            get_button_dict(ButtonStyles.SQUOVAL, rect[2:]),
            object_id="@buttonstyles_squoval",
            container=self,
        )
        self.widgets.append(widget)
        self.actions[widget] = action
        return widget

    def current_plan(self):
        return policy.plan(self.player, self.actors.all_cats, game=game)

    def draw(self):
        from scripts.game_structure.image_cache import load_image

        for widget in self.widgets:
            widget.kill()
        self.widgets.clear()
        self.actions.clear()
        self.primary_button = self.interest_button = self.warrior_button = (
            self.later_button
        ) = None

        if self.early:
            self.draw_early()
        elif self.conversation is not None:
            self.draw_conversation()
        elif self.at_ceremony:
            foliage = load_image("resources/images/season_newleaf.png")
            self.picture((24, 21, 80, 48), foliage)
            self.picture((536, 26, 80, 48), pygame.transform.flip(foliage, True, False))
            self.draw_ceremony()
        else:
            self.text((90, 26, 460, 54), "Training can wait", centered=True, bold=True)
            self.text((36, 183, 568, 110), self.notice)
            self.primary_button = self.button(
                (180, 370, 280, 36), "Continue this week", ("continue",)
            )

    def draw_early(self):
        from wilder_worlds_core.early_training import words
        choice = self.early
        row = choice["early"]
        leader = self.actors.all_cats[row["leader"]]
        self.text((35, 22, 570, 52), "An early apprenticeship", centered=True, bold=True)
        self.picture((37, 81, 127, 127), leader.sprite)
        self.text((180, 84, 410, 118), f"{leader.name} draws you aside. {words(row)}")
        self.text((36, 221, 568, 88),
                  f"You’re only {self.player.moons} moons old. If you agree, you’ll become "
                  f"{policy.preview_name(self.player)} and train as a warrior with {choice['mentor'].name}.")
        parent = self.actors.all_cats.get(row["parent"])
        reply = ("You can still choose your path at six moons." if not parent else
                 f"{parent.name} sounds worried. “You don’t have to say yes just because you were asked.”"
                 if row["view"] < 0 else
                 f"{parent.name} purrs. “I knew they’d notice how hard you’ve been practicing.”")
        self.text((36, 312, 568, 92), self.notice or reply)
        self.primary_button = self.button((36, 430, 277, 36), "Become an apprentice", ("begin_early",))
        self.later_button = self.button((326, 430, 277, 36), "Wait until six moons", ("wait_six",))

    def draw_ceremony(self):
        self.shown = choice = self.current_plan()
        role, mentor = choice["role"], choice["mentor"]
        name = policy.preview_name(self.player)
        group, clan = current(game.clan)
        leader = official(self.actors, game.clan, group, "leader")
        speaker = leader or official(self.actors, game.clan, group, "deputy")
        clan_name = (
            str(getattr(clan, "displayname", game.clan.name)).removesuffix("Clan")
            + "Clan"
        )

        self.text(
            (105, 18, 430, 55), "Your apprenticeship ceremony", centered=True, bold=True
        )
        self.picture((36, 89, 138, 138), self.player.sprite)
        self.text((190, 92, 418, 49), f"Your new name is {name}.")
        self.text((190, 142, 418, 40), policy.LABELS[role], bold=True)
        teacher = f"Mentor: {mentor.name}" if mentor else "Awaiting a warrior mentor"
        self.text((190, 181, 418, 49), teacher)
        welcome = (
            f"{speaker.name} welcomes you into your apprenticeship."
            if speaker
            else f"{clan_name} welcomes you into your apprenticeship."
        )
        guide = (
            f" {mentor.name} will guide your training."
            if mentor
            else " No warrior is free to take you on today. Your first lesson will have to wait."
        )
        self.text(
            (36, 238, 568, 109),
            f"{welcome} From this day forward, you will be known as {name}.{guide}",
        )
        if self.notice or choice["reason"]:
            self.text((36, 346, 568, 58), self.notice or choice["reason"])
        if role == "warrior":
            self.primary_button = self.button(
                (180, 415, 280, 36), "Begin my training" if mentor else "Accept my new name", ("appoint",)
            )
        else:
            self.primary_button = self.button(
                (36, 415, 278, 36), "Begin my training", ("appoint",)
            )
            self.warrior_button = self.button(
                (326, 415, 278, 36), "Train as a warrior", ("warrior",)
            )
        alternatives = [
            (other, teacher)
            for other, teacher in policy.offers(
                self.player, self.actors.all_cats, game=game
            )
            if other != role
        ]
        if (
            role != "medicine" and not self.notice and not choice["reason"]
            and policy.aptitude(self.player, "medicine")
            and not any(other == "medicine" for other, _ in alternatives)
        ):
            self.text((36, 346, 568, 58), "There’s no medicine cat free to train you right now.")
        for index, (other, teacher) in enumerate(alternatives):
            self.button(
                (36 + index * 290, 465, 278, 34),
                DISCUSS[other],
                ("discuss", other, teacher.ID),
            )

    def draw_conversation(self):
        role, mentor = self.conversation
        self.text((90, 26, 460, 54), "An offer to train", centered=True, bold=True)
        self.picture((36, 91, 138, 138), mentor.sprite)
        self.text((190, 101, 418, 53), str(mentor.name), bold=True)
        self.text((190, 151, 418, 65), policy.rank(mentor).capitalize())
        self.text((36, 243, 568, 108), "“" + INVITATIONS[role] + "”")
        if self.notice:
            self.text((36, 348, 568, 58), self.notice)
        self.interest_button = self.button(
            (36, 415, 278, 36),
            "I would like to learn from you",
            ("respond", "interested"),
        )
        self.warrior_button = self.button(
            (326, 415, 278, 36), "I want warrior training", ("respond", "warrior")
        )
        if self.at_ceremony:
            self.later_button = self.button(
                (180, 465, 280, 34), "Back to ceremony", ("back",)
            )
        else:
            self.later_button = self.button(
                (180, 465, 280, 34), "I would like more time", ("respond", "later")
            )

    def appoint(self):
        choice = self.current_plan()
        if policy.identity(choice) != policy.identity(self.shown):
            self.notice = (
                "The available training has changed. Review the updated ceremony."
            )
            self.draw()
            return
        policy.appoint(
            self.player,
            choice,
            self.actors.all_cats,
            tick(),
            weekly=bool(getattr(game, "_ww_weekly_loop_enabled", False)),
            game=game,
        )
        self.confirmed = True
        self.kill()

    def process_event(self, event):
        if not self.alive():
            return False
        if (
            stamp(game) != self.context
            or not policy.in_clan(self.player)
            or policy.rank(self.player) != "kitten"
            or self.player.status.is_shunned()
            or policy.player_away(game)
        ):
            self.kill()
            return True
        if (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        ):
            self.kill()
            return True
        if (
            event.type != pygame_gui.UI_BUTTON_START_PRESS
            or event.ui_element not in self.actions
        ):
            return super().process_event(event)

        action, *details = self.actions[event.ui_element]
        try:
            self.choose(action, *details)
        except ValueError as exc:
            self.notice = str(exc)
            if self.conversation is not None:
                role, mentor = self.conversation
                if not policy.available(
                    self.player, mentor, role, self.actors.all_cats, game=game
                ):
                    self.conversation = None
            self.draw()
        return True

    def choose(self, action, *details):
        if action in ("begin_early", "wait_six") and self.early:
            if action == "wait_six":
                saved = policy.state(self.player)
                saved["wait_until_six"] = True
                policy.write(self.player, saved)
            else:
                policy.appoint(self.player, self.early, self.actors.all_cats, tick(), game=game, early=True)
            self.confirmed = True
            self.kill()
            return
        if action == "appoint":
            self.appoint()
            return
        if action == "continue":
            policy.postpone(self.player, tick())
            self.confirmed = True
            self.kill()
            return
        if action == "warrior":
            policy.prefer_warrior(self.player, tick())
        elif action == "discuss":
            role, identifier = details
            mentor = self.actors.all_cats.get(identifier)
            if mentor is None or not policy.available(
                self.player, mentor, role, self.actors.all_cats, game=game
            ):
                raise ValueError("That mentor is no longer available.")
            self.conversation = role, mentor
            self.notice = ""
            self.draw()
            return
        elif action == "respond":
            role, mentor = self.conversation
            policy.respond(
                self.player,
                role,
                mentor,
                details[0],
                tick(),
                self.actors.all_cats,
                game=game,
            )
            if not self.at_ceremony:
                self.confirmed = True
                self.kill()
                return
        self.conversation = None
        self.notice = ""
        self.draw()

    def kill(self):
        if self.alive():
            switch_set_value(Switch.window_open, False)
        super().kill()

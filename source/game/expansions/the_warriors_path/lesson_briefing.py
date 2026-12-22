from html import escape
import random

from wilder_worlds_core import feature_ui as ui
from wilder_worlds_core.leadership_journey import savepoint
from wilder_worlds_core.player_feedback import Feedback
from . import activities, activity_native, training


PURPOSES = {
    "Sparring": "Practise blocking and timing a controlled counter. Claws stay sheathed.",
    "Footwork": "Practise balanced turns, sidesteps and recovering your stance.",
    "Ambush": "Find a hiding place and see how close you can creep before the others spot you.",
    "Brawling": "Wriggle out of a hold and keep your balance when your partner feints.",
    "Climbing": "Test the bark and step between two low branches. You can watch from the ground first.",
}
SKILLS = training.DRILL_SKILLS


def begin(game, owner, identifier, revision, focus):

    with savepoint(owner, game, random):
        value = training.lesson_preview(game, owner, identifier, revision, focus=focus)
        if value["reason"]:
            raise activities.ActivityError(value["reason"])
        row = value["row"]
        if row["focus"] != focus:
            row = activities.change_own_plan(
                owner, game, identifier, revision, "training", focus, row["period"]
            )
        answer = row["requests"].get(game.clan.your_cat.ID)
        if (
            not answer
            or answer["status"] != "approved"
            or answer.get("revision") != row["revision"]
        ):
            answer = activity_native.request(
                row["id"], row["revision"], owner=owner, game=game
            )
        if answer["status"] != "approved":
            raise activities.ActivityError(answer["text"])
        return activities.plan(game, row["id"], row["revision"])


def lesson_plan(value):
    signals = {pupil.get("signal") for pupil in value["pupils"]}
    if "touch" in signals:
        return {
            "Climbing": "Stay at the foot of the tree. Test the bark and feel for a steady foothold between the roots.",
            "Ambush": "Follow the edge of a log or creep under the brambles without stirring the leaves.",
        }.get(value["focus"], PURPOSES[value["focus"]]) + " Two taps on the shoulder are the signal to start. You can practise side by side first."
    if "tail" in signals:
        return PURPOSES[value["focus"]] + " Face each other first. A flick of the tail will be your signal to start."
    return PURPOSES[value["focus"]]


def overview(value):
    """Show the exercise and estimated rewards before the detailed skill account."""
    skill_name = SKILLS[value["focus"]].lower()
    lines = [escape(lesson_plan(value))]
    for pupil in value["pupils"]:
        cat, mentor, estimate = pupil["cat"], pupil["mentor"], pupil["estimate"]
        success = estimate["outcomes"]["success"]
        practice = estimate["outcomes"]["practice"]
        lines.append(
            "<b>"
            + escape(str(cat.name))
            + "</b> practises with "
            + escape(str(mentor.name))
            + "."
            + "<br>Successful attempt: +"
            + str(success["experience_gain"])
            + " experience, +"
            + str(success["gain"])
            + " "
            + escape(skill_name)
            + " points."
            + "<br>Another try or a demonstration: +"
            + str(practice["experience_gain"])
            + " experience, +"
            + str(practice["gain"])
            + " "
            + escape(skill_name)
            + " points."
        )
    lines.append(
        "Rewards are estimates. Each apprentice earns points for their own attempt."
    )
    if value["reason"]:
        lines.append(escape(value["reason"]))
    return "<br><br>".join(lines)


def feedback(value):
    # Both pages use the same preview. Switching pages must not book the lesson
    # or change which mentor, pupils or rewards the player is considering.
    return Feedback(overview(value), body(value))


def body(value):

    skill_name = SKILLS[value["focus"]]
    lines = [escape(lesson_plan(value))]
    for pupil in value["pupils"]:
        cat, mentor, estimate = pupil["cat"], pupil["mentor"], pupil["estimate"]
        good, practice = (estimate["outcomes"][key] for key in ("success", "practice"))
        stats = [
            "<b>"
            + escape(str(cat.name))
            + "</b> — mentor: "
            + escape(str(mentor.name)),
            "<b>"
            + escape(skill_name)
            + " skill</b>: "
            + str(estimate["points"])
            + " / "
            + str(estimate["skill_cap"])
            + " points.",
            "<b>Overall experience</b>: "
            + str(cat.experience)
            + (
                " (mentor’s training goal: " + str(pupil["assessment_goal"]) + ")."
                if pupil["assessment_goal"] is not None
                else " / " + str(estimate["experience_cap"]) + "."
            ),
            "<b>Successful attempt</b>: +"
            + str(good["experience_gain"])
            + " experience, +"
            + str(good["gain"])
            + " "
            + escape(skill_name.lower())
            + " skill points.",
            "<b>Another try or a demonstration</b>: +"
            + str(practice["experience_gain"])
            + " experience, +"
            + str(practice["gain"])
            + " "
            + escape(skill_name.lower())
            + " skill points.",
        ]
        lines.append("<br>".join(stats))
        if preparation := pupil.get("preparation"):
            lines.append(
                "<b>Chance of completing this exercise</b>: "
                + f"{preparation['success_chance'] * 100:.1f}%."
                + "<br>Practice, guidance, trust, nerves and footing all affect this chance. A demonstration counts as practice."
            )
        if estimate["mentor_description"]:
            lines.append(
                escape(str(mentor.name))
                + "’s relevant specialty: "
                + escape(estimate["mentor_description"])
                + ". A matching specialty can increase the experience gained."
            )
        elif not estimate["mentor_has_specialty"]:
            lines.append(
                escape(str(mentor.name))
                + " has no recorded "
                + escape(skill_name.lower())
                + " specialty. The standard lesson reward still applies."
            )
        if pupil["separate"]:
            lines.append(
                "These "
                + escape(skill_name.lower())
                + " points count as extra practice. You’ll keep both of your specialties."
            )
        if estimate["points"] >= estimate["skill_cap"]:
            lines.append("You’ve earned all the points you can for this skill.")
        if max(good["experience_gain"], practice["experience_gain"]) == 0:
            lines.append("You’ve earned all the experience you can from this drill.")
    lines.append(
        escape(skill_name)
        + " points count toward this skill. Overall experience counts toward graduation. Each apprentice earns their own rewards."
    )
    if value["reason"]:
        lines.append(escape(value["reason"]))
    return "<br><br>".join(lines)


def portrait_size(cat, width, height, space):
    age = max(0, cat.moons)
    growth = 1.0 if age >= 12 else 0.38 + age * 0.042
    scale = space * growth / max(width, height, 1)
    return max(1, round(width * scale)), max(1, round(height * scale))


def open_window(screen, owner, game, row, *, focus=None, close_origin=lambda: None):
    value = training.lesson_preview(
        game, owner, row["id"], row["revision"], focus=focus
    )
    old = getattr(screen, "_ww_lesson_briefing", None)
    if old is not None and old.window.alive():
        old.close()
    close_origin()
    view = LessonBriefing(screen, owner, game, value)
    screen._ww_lesson_briefing = view
    return view


class LessonBriefing:
    def __init__(self, screen, owner, game, value):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow
        from scripts.game_structure.game.switches import Switch, switch_set_value

        self.screen, self.owner, self.game = screen, owner, game
        self.identity = (
            game.clan,
            game.clan.your_cat,
            game._wilder_worlds_runtime,
            activities.tick(game),
        )
        row = value["row"]
        self.identifier, self.revision, self.focus = (
            row["id"],
            row["revision"],
            value["focus"],
        )
        self.notice = ""
        self.widgets = []
        self.actions = {}
        self.expanded = False
        controller = self

        class LessonDialog(GameWindow):
            def process_event(window, event):
                from scripts.game_structure.game.settings import game_setting_get

                if (
                    event.type == pygame.KEYDOWN
                    and event.key == pygame.K_ESCAPE
                    and game_setting_get("keybinds")
                ):
                    controller.close()
                    return True
                return super().process_event(event)

            def kill(window):
                alive = window.alive()
                super().kill()
                if alive:
                    switch_set_value(Switch.window_open, False)
                    control = getattr(screen, "_ww_activity_button", None) or getattr(
                        screen, "_ww_training_button", None
                    )
                    if control is not None and control.alive():
                        ui.focus({control: ("activities",)}, ("activities",))

        self.window = LessonDialog(ui_scale(pygame.Rect(40, 25, 720, 650)))
        self.window.set_blocking(True)
        switch_set_value(Switch.window_open, True)
        self.draw()

    def close(self):
        self.window.kill()

    def draw(self):
        previous = ui.focused(self.actions)
        for widget in self.widgets:
            widget.kill()
        self.widgets = []
        self.actions = {}
        self.portraits = []

        def text(rect, value, **kwargs):
            widget = ui.text(self.window, rect, value, **kwargs)
            self.widgets.append(widget)
            return widget

        def button(rect, label, action, **kwargs):
            widget = ui.button(self.window, rect, label, **kwargs)
            self.widgets.append(widget)
            self.actions[widget] = action
            return widget

        text((20, 5, 660, 42), "<b>Training briefing</b>", heading=True, centered=True)
        details_top = 210
        try:
            value = training.lesson_preview(
                self.game, self.owner, self.identifier, self.revision, focus=self.focus
            )
            row = value["row"]
            text((20, 44, 660, 28), "<b>" + escape(self.focus + " • " + row["period"].title()) + "</b>", centered=True)
            import pygame, pygame_gui
            from scripts.ui.scale import ui_scale
            from scripts.game_structure.screen_settings import MANAGER
            from wilder_worlds_core.name_cards import bind_sprite

            shown = row["participants"][:6]
            spacing = min(264, 660 // max(1, len(shown)))
            space = min(140, (spacing - 12) / 1.06)
            baseline = 74 + round(space * 1.06)
            left = 20 + (660 - len(shown) * spacing) // 2
            for index, identifier in enumerate(shown):
                cat = self.owner.all_cats[identifier]
                x = left + index * spacing
                sprite = cat.sprite
                bounds = sprite.get_bounding_rect()
                if bounds.width and bounds.height:
                    sprite = sprite.subsurface(bounds)
                width, height = portrait_size(
                    cat, sprite.get_width(), sprite.get_height(), space
                )
                rect = ui_scale(
                    pygame.Rect(x + (spacing - width) // 2, baseline - height, width, height)
                )
                image = pygame_gui.elements.UIImage(
                    rect,
                    pygame.transform.scale(sprite, rect.size),
                    manager=MANAGER,
                    container=self.window,
                )
                bind_sprite(image, cat)
                self.portraits.append((image, cat))
                self.widgets.append(image)
                text(
                    (x, baseline + 5, spacing, 28),
                    escape(ui.fitted(str(cat.name), spacing - 8)),
                    small=True,
                    centered=True,
                )
            details_top = baseline + 36
            detail = feedback(value).text(expanded=self.expanded)
            if len(row["participants"]) > len(shown):
                from wilder_worlds_core.litter_news import joined_names
                others = [str(self.owner.all_cats[i].name) for i in row["participants"][len(shown):]]
                detail = "Also attending: " + escape(joined_names(others)) + "<br><br>" + detail
            button(
                (20, 520, 660, 38),
                "Begin this lesson",
                ("begin",),
                enabled=not value["reason"],
            )
        except ValueError as error:
            detail = escape(str(error))
        if self.notice:
            detail += "<br><br>" + escape(self.notice)
        panel = ui.panel(self.window, (20, details_top, 660, 500 - details_top))
        self.widgets.append(panel)
        self.details = ui.text(panel, (14, 8, 630, 480 - details_top), detail)
        self.widgets.append(self.details)
        button((20, 585, 245, 32), "Back to activities", ("back",))
        button(
            (280, 585, 235, 32),
            "Lesson overview" if self.expanded else "Training details",
            ("details",),
        )
        button((530, 585, 150, 32), "Close", ("close",))
        text(
            (22, 562, 650, 22),
            "Open Training details to see each apprentice’s skills and goals.",
            small=True,
        )
        ui.focus(self.actions, previous, fallback=("close",))

    def handle(self, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.settings import game_setting_get

        if self.identity != (
            self.game.clan,
            self.game.clan.your_cat,
            self.game._wilder_worlds_runtime,
            activities.tick(self.game),
        ):
            self.close()
            return True
        if (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        ):
            self.close()
            return True
        if ui.page_details(event, self.details):
            return True
        action = ui.keyboard(event, self.actions)
        element = getattr(event, "ui_element", None)
        if action is None:
            if (
                event.type != pygame_gui.UI_BUTTON_START_PRESS
                or element not in self.actions
                or not element.is_enabled
            ):
                return True
            action = self.actions[element]
        if action[0] == "close":
            self.close()
            return True
        if action[0] == "details":
            self.expanded = not self.expanded
            self.draw()
            return True
        if action[0] == "back":
            self.close()
            from .activity_ui import WeeklyActivities

            self.screen._ww_activity_window = WeeklyActivities(
                self.screen, self.owner, self.game
            )
            return True
        try:
            row = begin(
                self.game, self.owner, self.identifier, self.revision, self.focus
            )
            from .activity_ui import depart

            self.screen.save_button.reset_save()
            depart(self.screen, self.game, row, close=self.close)
            return True
        except (ValueError, RuntimeError) as error:
            self.notice = str(error)
            self.draw()
            return True

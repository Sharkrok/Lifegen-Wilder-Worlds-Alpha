from functools import wraps
from html import escape

from wilder_worlds_core import feature_ui as ui
from . import activities, assessment_choices as choices
from .assessment_scenes import SCENES


def provider(game, name):
    return game._wilder_worlds_runtime.get("the-warriors-path." + name)


def important(game):
    return provider(game, "assessment-important")(game)


def label(game):
    row = choices.session(game.clan.your_cat)
    return (
        "Training check"
        if row and SCENES[row["case"]]["kind"] == "progress"
        else "Warrior assessment"
    )


def debrief(row, reason):
    if row.get("cohort_summary"):
        return "<b>Training check</b><br><br>" + escape(row["cohort_summary"])
    result = row["result"]
    text = result["text"]
    if result.get("training_check"):
        return "<b>Training check</b><br><br>" + escape(text)
    if result.get("decision"):
        heading = result["decision"]
        text = text.removeprefix(heading).lstrip()
    elif result["passed"]:
        heading = "Assessment passed"
    else:
        heading = {
            "withdrawn": "Assessment ended early",
            "deferred": "Assessment postponed",
            "recovery_review": "Recovery review needed",
        }.get(result["outcome"], "More practice needed")
    next_step = "<br>" + escape(reason) if reason and not result["passed"] else ""
    return f"<b>{escape(heading)}</b>{next_step}<br><br>{escape(text)}"


def identity(game):
    return (
        game.clan,
        game.clan.your_cat,
        game._wilder_worlds_runtime,
        activities.tick(game),
    )


def open_window(screen, game, *, advancing=False, assignment=None):
    old = getattr(screen, "_ww_assessment_window", None)
    if old is not None and old.window.alive():
        return old
    for field in ("_ww_activity_window", "_ww_training_hollow"):
        view = getattr(screen, field, None)
        if view is not None and view.window.alive():
            view.close()
    view = AssessmentWindow(screen, game, advancing=advancing, assignment=assignment)
    screen._ww_assessment_window = view
    return view


class AssessmentWindow:
    def __init__(self, screen, game, *, advancing=False, assignment=None):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow
        from scripts.game_structure.game.switches import Switch, switch_set_value

        self.screen, self.game = screen, game
        self.identity = identity(game)
        self.notice = ""
        self.advancing = advancing
        self.confirm = False
        self.assignment = assignment
        self.widgets = []
        self.actions = {}
        controller = self

        class AssessmentDialog(GameWindow):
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
                    controller.refresh_camp()
                    control = getattr(screen, "_ww_activity_button", None)
                    if control is not None and control.alive():
                        ui.focus({control: ("assessment",)}, ("assessment",))

        self.window = AssessmentDialog(ui_scale(pygame.Rect(40, 25, 720, 650)))
        self.window.set_blocking(True)
        switch_set_value(Switch.window_open, True)
        game._ww_assessment_reviewed = self.identity
        self.draw()

    def close(self):
        self.window.kill()

    def current(self):
        return self.identity == identity(self.game)

    def text(self, rect, text, **kwargs):
        value = ui.text(self.window, rect, text, **kwargs)
        self.widgets.append(value)
        return value

    def button(self, rect, label, action, **kwargs):
        value = ui.button(self.window, rect, label, **kwargs)
        self.widgets.append(value)
        self.actions[value] = action
        return value

    def refresh_camp(self):
        from .activity_native import native_away

        if not hasattr(self.screen, "cats_in_camp"):
            return
        for sprite in getattr(self.screen, "cat_buttons", ()):
            cat = sprite.return_cat_object()
            if cat is not None:
                sprite.hide() if native_away(cat) else sprite.show()

    def format(self, text, plan):
        owner = self.game.cat_class
        names = {
            key: str(owner.all_cats[identifier].name)
            if identifier in owner.all_cats
            else plan["names"].get(identifier, "Recorded cat")
            for key, identifier in (
                ("assessor", plan["assessor"]),
                ("helper", plan.get("helper_id")),
            )
        }
        names["candidate"] = str(owner.all_cats[plan["actor"]].name)
        source = plan.get("acquaintance_source")
        if source is not None:
            names["visitor"] = source["visitor_name"]
        return escape(text.format(**dict(plan, **names)))

    def lesson_detail(self, row):
        from dialogue.voices import disposition, temperament, upbringing

        plan = row["plan"]
        cats = self.game.cat_class.all_cats
        teacher, pupil = cats.get(plan["assessor"]), cats.get(plan["actor"])
        if not teacher or not pupil or plan.get("observer") or not row.get("log"):
            return None
        case = row["case"]
        steps = {part["stage"]: part for part in row["log"]}

        def choice(stage):
            return steps.get(stage, {}).get("choice")

        def caught(stage):
            return (steps.get(stage, {}).get("check") or {}).get("success")

        tone = temperament(teacher)
        bond = disposition(teacher, pupil)
        detail = None
        if case == "progress_hunt":
            if choice("return") != "account":
                return None
            if choice("stalk") == "hurry":
                detail = ("Even a mouse with a full belly can hear you coming at that pace. How would you slow down?"
                          if tone == "wry" else "You said you hurried. What made you think the trail would go cold so quickly?")
            elif choice("catch") == "quick":
                detail = "You sprang the moment you saw it move. Where were your hind paws?"
            elif choice("stalk") == "light" and caught("catch") is True:
                detail = ("We used to creep past a sleeping dog like that. One paw at a time. Did the mouse ever look up?"
                          if upbringing(teacher) == "kittypet" else
                          "You kept your weight on your hind paws. Could you feel the difference when you sprang?")
            elif caught("catch") is False:
                detail = "Think back to the last heartbeat before you sprang. Which way was the mouse facing?"
        elif case == "concealed_approach":
            if choice("strike") == "rush":
                detail = ("You nearly bowled me over. What would you have done if I’d ducked?"
                          if caught("strike") is True and tone == "wry" else
                          "Your hind paws were still moving when you sprang. Show me where you’d plant them next time.")
            elif choice("strike") == "wait" and caught("strike") is True:
                detail = ("I turned my back for half a heartbeat. That’s all you needed, wasn’t it?"
                          if tone == "blunt" else "You waited until I turned. How did you know I was going to?")
            elif caught("strike") is False:
                detail = "Something gave you away just before you sprang. What do you think I saw?"
        elif case == "patient_bird":
            if choice("intercept") == "snatch":
                detail = "You reached for the bird before you’d found your balance. Why the hurry?"
            elif caught("intercept") is True:
                detail = "That bird flew off without losing so much as a feather. How did you hold it so gently?"
            elif choice("patience") == "hurry":
                detail = "When you bounded forward, where did you expect the bird to go?"
        elif case == "sheltered_mouse":
            if choice("catch") == "high":
                detail = "Look how low those branches hang. Where could you spring without hitting your head?"
            elif choice("stalk") == "hurry":
                detail = "Those leaves crackled under your paws. How could you cross them more quietly?"
            elif choice("catch") == "low":
                detail = "You kept low under those branches. Would you have made the same leap out in the open?"
        elif case == "watch_and_spar":
            if choice("report") == "guess":
                detail = "Go over that report again. This time, tell me only what you saw with your own eyes."
            elif choice("report") == "again":
                detail = "You went back for a second look. What did you miss the first time?"
        elif case == "winter_restraint":
            if choice("boundary") == "respect":
                detail = "You came back hungry. What would you tell a younger apprentice who wanted to follow that scent across the border?"
            elif choice("boundary") == "cross":
                detail = "Suppose a patrol had found you across the border. What would you have said?"
        if not detail:
            return None
        if bond == "hostile":
            return "“Look at me when I’m speaking.” {assessor}’s tail lashes. “" + detail + "”"
        if bond == "guarded":
            return "{assessor} keeps a few paces between you. “" + detail + "”"
        if bond in ("close", "devoted"):
            return "{assessor} brushes your flank with their tail. “" + detail + "”"
        if tone == "quiet":
            return "{assessor} waits until you’re close enough to hear. “" + detail + "”"
        return "{assessor} turns to you. “" + detail + "”"

    def review_prompt(self, row, progress):
        plan = row["plan"]
        detail = self.lesson_detail(row)
        if detail:
            return self.format(detail, plan)
        if not progress:
            line = "{assessor} turns to you. “Ready to talk it over?”"
        elif plan.get("observer"):
            line = "{candidate} looks up at you. “Well? How did I do?”"
        elif row["case"] == "progress_hunt" and row["log"] and row["log"][-1]["stage"] == "return":
            if row["log"][-1]["choice"] == "avoid":
                line = "{assessor} slows to a stop. “Hang on. What happened when you sprang?”"
            else:
                line = "{assessor} walks beside you for a few strides. “If we went back tomorrow, what would you do differently?”"
        else:
            line = "{assessor} settles beside you. “How do you think that went?”"
        return self.format(line, plan)

    def portraits(self, plan):
        import pygame, pygame_gui
        from scripts.ui.scale import ui_scale
        from scripts.game_structure.screen_settings import MANAGER
        from wilder_worlds_core.name_cards import bind_sprite
        from .lesson_briefing import portrait_size

        roles = [
            (plan["actor"], "Apprentice"),
            (
                plan["assessor"],
                "Mentor" if plan.get("assessment_kind") == "progress" else "Assessor",
            ),
        ]
        if plan.get("cohort_check"):
            roles[1] = (
                plan["assessor"],
                "Mentor" if plan["mentor"] == plan["assessor"] else "Acting mentor",
            )
            roles.extend(
                (identifier, "Apprentice")
                for identifier in plan["cohort"]["learners"]
                if identifier != plan["actor"]
            )
        elif plan.get("helper_id"):
            roles.append((plan["helper_id"], plan.get("helper_role", "Helper")))
        current = choices.session(self.game.clan.your_cat)
        if (
            current
            and current["case"] == "progress_acquaintance"
            and current["status"] == "active"
        ):
            from .assessment_acquaintance import available, CONTACT_STEPS

            scene = SCENES[current["case"]]
            if (
                current["stage"] < len(scene["stages"])
                and scene["stages"][current["stage"]]["id"] in CONTACT_STEPS
                and available(current, self.game.cat_class, self.game)
            ):
                roles.append((plan["acquaintance_source"]["visitor"], "Acquaintance"))
        if (
            current
            and current["case"] == "passing_party_hunt"
            and current["status"] == "active"
        ):
            from .assessment_passing_party import read_state

            state = read_state(current)
            if state is not None and state["crossing"] is not None:
                roles.append(
                    (state["crossing"]["source"]["leader"], "Herb patrol leader")
                )
        for index, (identifier, role) in enumerate(roles):
            cat = self.game.cat_class.all_cats.get(identifier)
            if cat is None:
                continue
            compact = len(roles) > 3
            step = 648 // len(roles) if compact else 216
            size = 40 if compact else 64
            x = 26 + index * step
            sprite = cat.sprite
            bounds = sprite.get_bounding_rect()
            if bounds.width and bounds.height:
                sprite = sprite.subsurface(bounds)
            width, height = portrait_size(
                cat, sprite.get_width(), sprite.get_height(), (size - 4) / 1.06
            )
            rect = ui_scale(pygame.Rect(x + (size - width) // 2, 153 - height, width, height))
            image = pygame_gui.elements.UIImage(
                rect,
                pygame.transform.scale(sprite, rect.size),
                container=self.window,
                manager=MANAGER,
            )
            self.widgets.append(image)
            bind_sprite(image, cat)
            self.text(
                (x + size + 2, 91, step - size - 4, 64),
                "<b>" + role + "</b><br>" + escape(str(cat.name)),
                small=True,
            )

    def draw(self):
        old = ui.focused(self.actions)
        for widget in self.widgets:
            widget.kill()
        self.widgets = []
        self.actions = {}
        current = choices.session(self.game.clan.your_cat)
        from .training_cohort import (
            pending as group_pending,
            remaining as group_remaining,
        )

        unfinished_group = group_pending(current)
        progress = (
            self.assignment is not None
            or current
            and SCENES[current["case"]]["kind"] == "progress"
        )
        self.text(
            (22, 5, 650, 42),
            "<b>" + ("Training check" if progress else "Warrior assessment") + "</b>",
            heading=True,
        )
        self.button((530, 51, 150, 32), "Save", ("save",))
        self.button((20, 595, 180, 32), "Clan activities", ("activities",))
        self.button((530, 595, 150, 32), "Close", ("close",))
        try:
            self.value = (
                provider(self.game, "progress-preview")(*self.assignment)
                if self.assignment
                else provider(self.game, "assessment-preview")()
            )
        except ValueError as error:
            self.value = dict(reason=str(error), session=None)
        row = self.value.get("session")
        self.row = row
        plan = row["plan"] if row is not None else self.value.get("plan")
        if plan is not None:
            scene = SCENES[plan["case"]]
            label = (
                scene["title"]
                + " • "
                + {"dawn": "Dawn", "daytime": "Day", "dusk": "Dusk", "night": "Night"}[
                    plan["period"]
                ]
            )
            self.text((22, 52, 490, 35), "<b>" + escape(label) + "</b>")
            self.portraits(plan)
            self.text((22, 155, 650, 36), escape(plan["site"]), small=True)
        panel = ui.panel(self.window, (20, 192, 660, 216))
        self.widgets.append(panel)
        if row is not None and row["status"] in ("completed", "withdrawn"):
            body = debrief(row, self.value.get("reason"))
            memory = row["result"].get("personal_lesson")
            if memory and plan["actor"] == self.game.clan.your_cat.ID:
                body += "<br><br>" + escape(memory)
            if unfinished_group:
                self.revision = row["revision"]
                todo = group_remaining(row)
                body += (
                    "<br><br><b>Group outing still reserved</b><br>Not yet reviewed: "
                    + escape(", ".join(row["plan"]["names"][i] for i in todo))
                    + "."
                )
                if self.value.get("interrupted"):
                    body += "<br><br>" + escape(self.value["interrupted"])
                next_plan = self.value.get("cohort_next_plan")
                if self.confirm:
                    body += "<br><br>End now and keep the completed reviews. Unreviewed attempts will not receive a result."
                    self.button(
                        (20, 420, 660, 38),
                        "End outing and keep reviews",
                        ("end_group",),
                    )
                    self.button((20, 466, 660, 38), "Keep reviewing", ("keep_working",))
                else:
                    if next_plan:
                        self.button(
                            (20, 420, 660, 38),
                            "Review " + next_plan["names"][next_plan["actor"]],
                            ("next_group", choices.fingerprint(next_plan)),
                        )
                    self.button(
                        (20, 466, 660, 38), "End the group check here", ("end_group",)
                    )
        elif row is not None:
            self.revision = row["revision"]
            scene = SCENES[row["case"]]
            interruption = self.value.get("interrupted")
            if interruption:
                body = "<b>Assessment interrupted</b><br><br>" + escape(interruption)
            elif row["stage"] >= len(scene["stages"]):
                body = self.review_prompt(row, progress)
                self.button(
                    (20, 420, 660, 38),
                    "Talk about the hunt" if progress else "Hear the verdict",
                    ("choice", "verdict"),
                )
            else:
                step = scene["stages"][row["stage"]]
                from .assessment_acquaintance import step_text, visible_choices

                text = step_text(step, row, self.game.cat_class, self.game)
                number = (
                    f"Stage {len(row['log']) + 1}"
                    if row["case"] == "progress_acquaintance"
                    else f"Stage {row['stage'] + 1} of {len(scene['stages'])}"
                )
                body = (
                    "<b>"
                    + number
                    + " — "
                    + escape(step["title"])
                    + "</b><br><br>"
                    + self.format(text, plan)
                )
                for index, option in enumerate(
                    visible_choices(step, row, self.game.cat_class, self.game)
                ):
                    self.button(
                        (20, 420 + index * 46, 660, 38),
                        option["label"],
                        ("choice", option["id"]),
                    )
            if row["log"]:
                last = row["log"][-1]
                account = escape(last["account"])
                if last.get("check"):
                    account += " " + escape(last["check"]["text"])
                if not interruption and row["stage"] >= len(scene["stages"]):
                    body = account + "<br><br>" + body
                else:
                    body += "<br><br>" + account
            term = "training check" if progress else "assessment"
            stopped = row["evidence"].get("safety", 0) < scene.get(
                "minimum_safety", -100
            )
            postponed = row["evidence"].get("recovery_review", 0) > 0
            if stopped or postponed:
                self.text(
                    (24, 552, 650, 36),
                    "You’ve paused to recover. Talk it over to keep the practice you finished."
                    if postponed
                    else "Your assessor called a halt. Hear the verdict to finish.",
                    small=True,
                )
            else:
                self.button(
                    (20, 557, 245, 30),
                    "Confirm end of " + term
                    if self.confirm
                    else "End " + term + " early",
                    ("withdraw",),
                )
            if self.confirm and not stopped and not postponed:
                for control, action in self.actions.items():
                    if action[0] == "choice":
                        control.hide()
                self.button(
                    (280, 557, 400, 30),
                    "Keep working on the assessment",
                    ("keep_working",),
                )
                body = "<b>End this assessment?</b><br><br>You’ll keep the practice you’ve done. This time still counts as spent. You can try again next week."
        elif plan is not None:
            body = (
                (
                    "<b>Practice hunt</b>"
                    if progress
                    else "<b>Your final assessment</b>"
                )
                + "<br><br>"
                + self.format(scene["briefing"], plan)
            )
            body += "<br><br><b>What to do</b><br>" + escape(
                scene["goal"]
            )
            body += "<br><br>Even if you need another try, you keep the practice you’ve earned up to your skill and experience limits."
            if plan["replace"]:
                body += (
                    "<br><br>You’ll go with the same group at the usual time. Stay on the assigned trail."
                    if progress
                    else "<br><br>This replaces the group’s earlier plans. Everyone listed here will be busy until you finish."
                )
            self.button(
                (20, 420, 660, 38),
                "Begin the training check"
                if progress
                else "Begin the assigned assessment",
                ("begin", choices.fingerprint(plan)),
            )
        else:
            body = "<b>Before your final assessment</b><br><br>" + escape(
                self.value.get("reason") or "There is no current assessment assignment."
            )
        if self.notice:
            body += "<br><br>" + escape(self.notice)
        self.details = ui.text(panel, (14, 8, 630, 198), body)
        self.widgets.append(self.details)
        if plan is not None and plan.get("cohort_check"):
            from wilder_worlds_core.name_cards import set_context

            identifiers = set(plan["participants"])
            for source in plan["cohort"]["source"].get("mentor_cover", {}).values():
                identifiers.update((source["mentor"], source["issuer"]))
            set_context(
                self.details,
                (
                    cat
                    for i, cat in self.game.cat_class.all_cats.items()
                    if i in identifiers
                ),
                whole=False,
            )
        active = bool(row and row["status"] == "active") or unfinished_group
        if self.advancing and not active:
            self.button(
                (290, 535, 390, 32),
                "Continue to week skip"
                if row and row.get("cohort_finished")
                else "Leave assessment for another week",
                ("advance",),
            )
        elif not active and plan is not None and row is None:
            self.text(
                (24, 535, 650, 45),
                "You can go back to your plans now. If you close this window after starting, you’ll keep your place.",
                small=True,
            )
        ui.focus(self.actions, old, fallback=("close",))

    def handle(self, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.settings import game_setting_get

        if not self.current():
            self.close()
            return True
        if (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        ):
            event._ww_assessment_key = True
            self.close()
            return True
        if ui.page_details(event, self.details):
            return True
        action = ui.keyboard(event, self.actions)
        control = getattr(event, "ui_element", None)
        if action is None:
            if (
                event.type != pygame_gui.UI_BUTTON_START_PRESS
                or control not in self.actions
                or not control.is_enabled
            ):
                return True
            action = self.actions[control]
        try:
            if action[0] == "close":
                self.close()
                return True
            if action[0] == "save":
                from scripts.game_structure.game.switches import (
                    Switch,
                    switch_get_value,
                )

                self.screen.save_button.save_game(self.screen)
                self.notice = (
                    "Assessment progress saved."
                    if switch_get_value(Switch.saved_clan)
                    else "The save did not complete. Check the save message before continuing."
                )
            elif action[0] == "activities":
                self.close()
                from .activity_ui import WeeklyActivities

                self.screen._ww_activity_window = WeeklyActivities(
                    self.screen, self.game.cat_class, self.game
                )
                return True
            elif action[0] == "advance":
                self.close()
                self.screen._begin_time_advance()
                return True
            elif action[0] == "begin":
                if self.assignment:
                    provider(self.game, "progress-begin")(*self.assignment, action[1])
                else:
                    provider(self.game, "assessment-begin")(action[1])
            elif action[0] == "choice":
                self.confirm = False
                provider(self.game, "assessment-choose")(self.revision, action[1])
            elif action[0] == "next_group":
                self.confirm = False
                provider(self.game, "progress-next")(action[1])
            elif action[0] == "end_group":
                if not self.confirm:
                    self.confirm = True
                    self.draw()
                    return True
                provider(self.game, "progress-end-group")(self.revision)
                self.confirm = False
            elif action[0] == "withdraw":
                if not self.confirm:
                    self.confirm = True
                    self.draw()
                    return True
                provider(self.game, "assessment-withdraw")(self.revision)
                self.confirm = False
            elif action[0] == "keep_working":
                self.confirm = False
            self.screen.save_button.reset_save() if action[0] != "save" else None
        except ValueError as error:
            self.notice = str(error)
        self.draw()
        return True


def time_label(plan):
    return (
        {"dawn": "Dawn", "daytime": "Day", "dusk": "Dusk", "night": "Night"}[
            plan["period"]
        ]
        + " at "
        + plan["site"]
    )


def install(screen_class):
    if screen_class.__dict__.get("_ww_assessment_choices_ui", False):
        return
    from scripts.game_structure import game

    handle, exit_screen = screen_class.handle_event, screen_class.exit_screen

    @wraps(handle)
    def events(screen, event):
        view = getattr(screen, "_ww_assessment_window", None)
        if view is not None and view.window.alive():
            return view.handle(event)
        return handle(screen, event)

    @wraps(exit_screen)
    def leave(screen, *args, **kwargs):
        view = getattr(screen, "_ww_assessment_window", None)
        if view is not None and view.window.alive():
            view.close()
        screen._ww_assessment_window = None
        return exit_screen(screen, *args, **kwargs)

    screen_class.handle_event, screen_class.exit_screen = events, leave
    if hasattr(screen_class, "display_change_prepare_rebuild") and hasattr(
        screen_class, "display_change_rebuild"
    ):
        prepare, rebuild = (
            screen_class.display_change_prepare_rebuild,
            screen_class.display_change_rebuild,
        )

        @wraps(prepare)
        def before_display(screen, state):
            view = getattr(screen, "_ww_assessment_window", None)
            if view is not None and view.window.alive() and view.current():
                from integration.core_features.journal_ui import reading_position

                state["ww_assessment_choices"] = (
                    view.identity,
                    view.advancing,
                    reading_position(view.details),
                )
                view.close()
            return prepare(screen, state)

        @wraps(rebuild)
        def after_display(screen, state):
            saved = state.pop("ww_assessment_choices", None)
            result = rebuild(screen, state)
            if saved is not None and saved[0] == identity(game):
                from integration.core_features.journal_ui import (
                    restore_reading_position,
                )

                view = open_window(screen, game, advancing=saved[1])
                restore_reading_position(view.details, saved[2])
            return result

        (
            screen_class.display_change_prepare_rebuild,
            screen_class.display_change_rebuild,
        ) = before_display, after_display
    screen_class._ww_assessment_choices_ui = True

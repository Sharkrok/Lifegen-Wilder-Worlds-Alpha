from html import escape

from wilder_worlds_core import medicine_knowledge as medicine


def present(owner, game, learner, teacher, identifier):
    from .profile_ui import context
    from wilder_worlds_core.clan_wars import at_war_with

    report = context(game)
    if (
        report is None
        or report["id"] != identifier
        or report.get("resolved")
        or report.get("delivered")
        or report.get("superseded")
        or learner is not game.clan.your_cat
    ):
        raise medicine.MedicineError(
            "This medical conversation is no longer at an active Gathering."
        )
    for cat in (learner, teacher):
        if (
            cat is None
            or owner.all_cats.get(cat.ID) is not cat
            or cat not in medicine.staff(owner, game, cat, working=True)
        ):
            raise medicine.MedicineError(
                "Both cats must be available medicine cats or apprentices."
            )
        groups = [
            group for group, ids in report["delegations"].items() if cat.ID in ids
        ]
        if len(groups) != 1 or str(cat.status.group_ID) != groups[0]:
            raise medicine.MedicineError(
                "Only cats actually attending this Gathering can share a lesson."
            )
    if learner is teacher:
        raise medicine.MedicineError("Choose another medicine cat to ask.")
    if str(learner.status.group_ID) != str(teacher.status.group_ID):
        relationship = teacher.relationships.get(learner.ID)
        if (
            at_war_with(
                game.clan, str(learner.status.group_ID), str(teacher.status.group_ID)
            )
            or relationship is not None
            and relationship.trust < -20
        ):
            raise medicine.MedicineError(
                str(teacher.name)
                + " declines to share remedies while relations are hostile."
            )
    return report["id"]


def remember(owner, game, learner, teacher, illness, identifier, text):
    from .state import current
    from .social import effect_text, relationship, log_exchange

    present(owner, game, learner, teacher, identifier)
    report = current(game, identifier)
    if any(
        row["ids"][0] == learner.ID and row["moon"] == medicine.stamp(game).moon
        for row in report.get("medical_lessons", ())
    ):
        raise medicine.MedicineError(
            "This cat has already received medical instruction this moon."
        )
    text = (
        str(learner.name)
        + " asks "
        + str(teacher.name)
        + " about "
        + medicine.RECIPES[illness]["name"]
        + " at the Gathering. "
        + str(teacher.name)
        + " explains the ingredients and preparation. "
        + text
    )
    actual = [
        relationship(learner, teacher, {"trust": 2, "respect": 3}),
        relationship(teacher, learner, {"trust": 2, "respect": 1}),
    ]
    text += " " + effect_text([str(learner.name), str(teacher.name)], actual)
    log_exchange(learner, teacher, text)
    row = dict(
        schema=1,
        ids=[learner.ID, teacher.ID],
        illness=illness,
        moon=medicine.stamp(game).moon,
        tick=medicine.stamp(game).tick,
        changes=actual,
        text=text,
        topic="medical_instruction",
    )
    report.setdefault("medical_lessons", []).append(row)
    report.setdefault("social", []).append(row)
    return text


def review(report, moon):
    from .import_records import changes

    rows = report.get("medical_lessons", [])
    if not isinstance(rows, list):
        raise ValueError("Saved Gathering medical lessons need review.")
    delegates = {
        identifier for ids in report["delegations"].values() for identifier in ids
    }
    seen = set()
    for row in rows:
        if (
            not isinstance(row, dict)
            or type(row.get("schema")) is not int
            or row["schema"] != 1
            or not isinstance(row.get("illness"), str)
            or row["illness"] not in medicine.RECIPES
            or not isinstance(row.get("ids"), list)
            or len(row["ids"]) != 2
            or any(
                not isinstance(identifier, str) or identifier not in delegates
                for identifier in row["ids"]
            )
            or row["ids"][0] == row["ids"][1]
            or row["ids"][0] != report.get("mc_id", row["ids"][0])
            or type(row.get("moon")) is not int
            or not report["moon"] <= row["moon"] <= moon
            or type(row.get("tick")) is not int
            or not row["moon"] * 4 <= row["tick"] < (row["moon"] + 1) * 4
            or row.get("topic") != "medical_instruction"
            or not isinstance(row.get("text"), str)
            or not row["text"]
            or not changes(row.get("changes"))
            or len(row["changes"]) != 2
        ):
            raise ValueError("A saved Gathering medical lesson needs review.")
        identity = row["ids"][0], row["moon"]
        if identity in seen:
            raise ValueError("A saved Gathering medical lesson was duplicated.")
        seen.add(identity)


def choices(owner, game, teacher, identifier):
    learner = game.clan.your_cat
    present(owner, game, learner, teacher, identifier)
    if medicine.state(learner)["learning"].get("moon") == medicine.stamp(game).moon:
        raise medicine.MedicineError("You have already studied a remedy this moon.")
    topics, taught = medicine.known(learner), medicine.known(teacher)
    return {
        recipe["name"]: illness
        for illness, recipe in medicine.RECIPES.items()
        if "remedy:" + illness in taught and "remedy:" + illness not in topics
    }


def attach(screen, game, report):

    from wilder_worlds_core.services import rank

    control = getattr(screen, "choose_mate_button", None)
    teacher, learner = screen.the_cat, game.clan.your_cat
    if (
        screen.open_tab != "relations"
        or control is None
        or not control.alive()
        or teacher is learner
        or rank(learner) not in ("medicine cat", "medicine cat apprentice")
        or rank(teacher) not in ("medicine cat", "medicine cat apprentice")
    ):
        return None
    control.set_text("Ask about remedies")
    try:
        options = choices(game.cat_class, game, teacher, report["id"])
        reason = (
            ""
            if options
            else "This cat has no recorded preparation that you have yet to learn."
        )
    except medicine.MedicineError as error:
        options, reason = {}, str(error)
    control.enable() if options else control.disable()
    control.set_tooltip(escape(reason))
    return control


class Lesson:
    def __init__(self, screen, game, report, saved=None):
        from .native_ui import gv_window

        self.screen, self.game = screen, game
        self.owner, self.teacher, self.identifier = (
            game.cat_class,
            screen.the_cat,
            report["id"],
        )
        self.visit = game._echoes_profile_context
        self.frame = (
            game.clan,
            game.clan.your_cat,
            game._wilder_worlds_runtime,
            medicine.stamp(game).tick,
        )
        self.selected, self.feedback = saved or ("", "")
        self.window = gv_window(
            (140, 170, 520, 360), "Learn a remedy", dismissible=True
        )
        self._kill = self.window.kill
        self.window.kill = self.close
        self.widgets = []
        self.draw()

    def current(self):
        return (
            self.window.alive()
            and self.visit is getattr(self.game, "_echoes_profile_context", None)
            and self.teacher is self.screen.the_cat
            and self.frame
            == (
                self.game.clan,
                self.game.clan.your_cat,
                self.game._wilder_worlds_runtime,
                medicine.stamp(self.game).tick,
            )
        )

    def save(self):
        return self.selected, self.feedback

    def close(self):
        if self.window.alive():
            self._kill()
        control = getattr(self.screen, "_echoes_medical_button", None)
        if control is not None and control.alive():
            from scripts.game_structure.screen_settings import MANAGER

            MANAGER.set_focus_set(control.get_focus_set())

    def draw(self):
        import pygame, pygame_gui
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale, ui_scale_value
        from .native_ui import gv_button, gv_text

        for widget in self.widgets:
            widget.kill()
        self.widgets, self.dropdown, self.learn = [], None, None
        try:
            self.options = choices(self.owner, self.game, self.teacher, self.identifier)
            text = (
                str(self.teacher.name) + " can explain a preparation they know. "
                "You can study one remedy each moon."
            )
            if not self.options:
                text = (
                    "This cat has no recorded preparation that you have yet to learn."
                )
        except (medicine.MedicineError, ValueError) as error:
            self.options, text = {}, str(error)
        if self.feedback:
            text = self.feedback
        self.body = gv_text(self.window, (15, 42, 470, 120), escape(text))
        self.widgets.append(self.body)
        if self.options:
            if self.selected not in self.options:
                self.selected = next(iter(self.options))
            self.dropdown = pygame_gui.elements.UIDropDownMenu(
                list(self.options),
                self.selected,
                ui_scale(pygame.Rect(15, 178, 470, 32)),
                manager=MANAGER,
                container=self.window,
                expansion_height_limit=ui_scale_value(105),
            )
            self.learn = gv_button(self.window, (45, 229, 210, 32), "Learn this remedy")
            self.widgets += [self.dropdown, self.learn]
        self.dismiss = gv_button(self.window, (290, 284, 165, 32), "Close")
        self.widgets.append(self.dismiss)

    def event(self, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.settings import game_setting_get
        from .profile_ui import buttons

        if not self.current():
            self.close()
            return True
        if (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        ):
            self.close()
        elif (
            event.type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED
            and event.ui_element is self.dropdown
        ):
            self.selected = event.text
        elif event.type == pygame_gui.UI_BUTTON_START_PRESS:
            if event.ui_element is self.dismiss:
                self.close()
            elif event.ui_element is self.learn:
                selected = self.dropdown.selected_option
                self.selected = selected[0] if isinstance(selected, tuple) else selected
                try:
                    self.feedback = medicine.learn(
                        self.game.clan.your_cat,
                        self.options[self.selected],
                        self.owner,
                        self.game,
                        self.teacher,
                        meeting=self.identifier,
                    )
                except (medicine.MedicineError, ValueError) as error:
                    self.feedback = str(error)
                self.draw()
                buttons(self.screen, self.game)
        return True

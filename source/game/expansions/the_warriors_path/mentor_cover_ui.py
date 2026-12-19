from html import escape
from wilder_worlds_core import feature_ui as ui
from . import activities, activity_native, time_slots, mentor_cover as cover


def open_window(parent):
    saved = parent.save()
    parent.close(focus=False)
    value = CoverWindow(
        parent.screen,
        parent.owner,
        parent.game,
        parent.selected,
        parent.revision,
        saved,
    )
    parent.screen._ww_mentor_cover_window = value
    return value


class CoverWindow:
    def __init__(self, screen, owner, game, identifier, revision, saved):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow
        from scripts.game_structure.game.switches import Switch, switch_set_value

        self.screen, self.owner, self.game, self.identifier, self.revision = (
            screen,
            owner,
            game,
            identifier,
            revision,
        )
        self.saved = saved
        self.identity = (
            game.clan,
            game.clan.your_cat,
            game._wilder_worlds_runtime,
            activities.tick(game),
        )
        self.pupil = None
        self.selected = None
        self.notice = ""
        self.widgets = []
        self.actions = {}
        controller = self

        class CoverDialog(GameWindow):
            def process_event(window, event):
                if controller.handle(event):
                    return True
                return super().process_event(event)

            def kill(window):
                alive = window.alive()
                super().kill()
                if alive:
                    switch_set_value(Switch.window_open, False)
                    if controller.current():
                        from .activity_ui import WeeklyActivities

                        screen._ww_activity_window = WeeklyActivities(
                            screen, owner, game, controller.saved
                        )

        self.window = CoverDialog(ui_scale(pygame.Rect(40, 25, 720, 650)))
        self.window.set_blocking(True)
        switch_set_value(Switch.window_open, True)
        self.draw()

    def current(self):
        return self.identity == (
            self.game.clan,
            self.game.clan.your_cat,
            self.game._wilder_worlds_runtime,
            activities.tick(self.game),
        )

    def text(self, rect, value, **kwargs):
        item = ui.text(kwargs.pop("container", self.window), rect, value, **kwargs)
        self.widgets.append(item)
        return item

    def button(self, rect, label, action, **kwargs):
        item = ui.button(kwargs.pop("container", self.window), rect, label, **kwargs)
        self.widgets.append(item)
        self.actions[item] = action
        return item

    def draw(self, focus=None):
        for item in self.widgets:
            item.kill()
        self.widgets = []
        self.actions = {}
        self.text((20, 8, 660, 40), "<b>Temporary mentor cover</b>", heading=True)
        self.text(
            (20, 54, 660, 50),
            "Arrange supervision for a real recovering mentor’s apprentice. The assigned mentor is kept; this authorizes the selected weekly outing only.",
        )
        left = ui.panel(self.window, (20, 112, 240, 430))
        right = ui.panel(self.window, (272, 112, 408, 430))
        self.widgets.extend((left, right))
        try:
            row = activities.plan(self.game, self.identifier, self.revision)
            pupils = cover.pupils(row, self.owner, self.game)
            if self.pupil not in [cat.ID for cat in pupils]:
                self.pupil = pupils[0].ID if pupils else None
            for index, pupil in enumerate(pupils):
                control = self.button(
                    (10, 12 + index * 38, 218, 32),
                    str(pupil.name),
                    ("pupil", pupil.ID),
                    container=left,
                    selected=pupil.ID == self.pupil,
                )
                from wilder_worlds_core.name_cards import bind_sprite

                bind_sprite(control, pupil)
            pupil = self.owner.all_cats.get(self.pupil)
            if pupil is not None:
                import pygame, pygame_gui
                from scripts.ui.scale import ui_scale
                from scripts.game_structure.screen_settings import MANAGER
                from wilder_worlds_core.name_cards import bind_sprite

                mentor = self.owner.all_cats.get(pupil.mentor)
                for index, cat in enumerate((pupil, mentor)):
                    if cat is None:
                        continue
                    rect = ui_scale(pygame.Rect(16 + index * 112, 236, 80, 80))
                    image = pygame_gui.elements.UIImage(
                        rect,
                        pygame.transform.scale(cat.sprite, rect.size),
                        container=left,
                        manager=MANAGER,
                    )
                    self.widgets.append(image)
                    bind_sprite(image, cat)
                    self.text(
                        (12 + index * 112, 322, 106, 88),
                        "<b>"
                        + ("Apprentice" if index == 0 else "Assigned mentor")
                        + "</b><br>"
                        + escape(str(cat.name)),
                        container=left,
                        small=True,
                    )
            allowed = pupil is not None and cover.can_edit(
                row, self.owner, self.game, pupil.ID
            )
            options = (
                cover.choices(
                    activities.current(self.game),
                    pupil,
                    self.owner,
                    self.game,
                    [label for label, _ in activity_native.drills(self.game)],
                    exclude=row["id"],
                )
                if allowed
                else []
            )
            if self.selected not in options:
                self.selected = options[0] if options else None
            roster = ui.scroll(right, (8, 10, 392, 200), max(200, len(options) * 42))
            self.widgets.append(roster)
            for index, choice in enumerate(options):
                supervisor = self.owner.all_cats[choice["supervisor"]]
                label = str(supervisor.name) + (
                    " — herb help" if choice["kind"] == "med" else ""
                )
                control = self.button(
                    (5, index * 42, 358, 34),
                    label,
                    ("choose", choice["supervisor"]),
                    container=roster,
                    selected=choice == self.selected,
                )
                from wilder_worlds_core.name_cards import bind_sprite

                bind_sprite(control, supervisor)
            self.options = options
            if not allowed:
                body = "Only the Clan leader or deputy can arrange this supervision. A leader’s arrangement can be changed only by the leader."
            elif self.selected:
                choice = self.selected
                supervisor = self.owner.all_cats[choice["supervisor"]]
                mentor = self.owner.all_cats[pupil.mentor]
                crew = (
                    next(
                        item
                        for item in activities.current(self.game)["plans"]
                        if item["id"] == choice["join"]
                    )["participants"]
                    if choice["join"]
                    else [supervisor.ID]
                )
                names = ", ".join(
                    str(self.owner.all_cats[i].name)
                    for i in dict.fromkeys([*crew, pupil.ID])
                )
                body = (
                    f"<b>{escape(str(supervisor.name))}</b><br>{escape(choice['focus'].title())} · "
                    + time_slots.LABELS[choice["period"]]
                    + "<br><br><b>Assigned group</b><br>"
                    + escape(names)
                    + "<br><br>"
                    + escape(str(mentor.name))
                    + " remains "
                    + escape(str(pupil.name))
                    + "’s assigned mentor."
                )
                if choice["kind"] == "med":
                    body += "<br><br>Temporary herb-gathering help with this already planned group. The apprentice continues their warrior training."
                self.button((278, 553, 402, 34), "Confirm this cover", ("assign",))
            else:
                body = "No suitable supervised work is available at an open time. The apprentice keeps their existing camp duties."
            self.body = self.text((14, 222, 380, 196), body, container=right)
            from wilder_worlds_core.name_cards import set_context

            visible = {
                self.pupil,
                getattr(pupil, "mentor", None),
                self.selected["supervisor"] if self.selected else None,
            }
            if self.selected:
                visible.update(crew)
            set_context(
                self.body,
                (cat for cat in self.owner.all_cats.values() if cat.ID in visible),
                whole=False,
            )
            if pupil is not None and pupil.ID in row.get(cover.KEY, {}) and allowed:
                self.button((20, 553, 240, 34), "End this cover", ("revoke",))
        except activities.ActivityError as error:
            self.options = []
            self.body = self.text(
                (14, 14, 380, 390), escape(str(error)), container=right
            )
        self.text((278, 592, 402, 48), escape(self.notice), small=True)
        self.button((20, 606, 240, 32), "Back to weekly plans", ("close",))
        if focus:
            ui.focus(self.actions, focus, fallback=("close",))

    def handle(self, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.settings import game_setting_get

        if not self.current():
            self.window.kill()
            return False
        if (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        ):
            event._ww_activity_dismissed = True
            self.window.kill()
            return True
        action = ui.keyboard(event, self.actions)
        if action is None:
            if event.type != pygame_gui.UI_BUTTON_START_PRESS:
                return False
            element = getattr(event, "ui_element", None)
            action = self.actions.get(element)
            if action is None or not element.is_enabled:
                return False
        if action[0] == "close":
            self.window.kill()
            return True
        if action[0] == "pupil":
            self.pupil = action[1]
            self.selected = None
            self.notice = ""
            self.draw(focus=action)
            return True
        if action[0] == "choose":
            self.selected = next(
                item for item in self.options if item["supervisor"] == action[1]
            )
            self.draw(focus=action)
            return True
        try:
            if action[0] == "assign":
                identifier, message = cover.commit(
                    self.owner,
                    self.game,
                    self.identifier,
                    self.revision,
                    self.pupil,
                    self.selected,
                )
            elif action[0] == "revoke":
                identifier, message = cover.revoke(
                    self.owner, self.game, self.identifier, self.revision, self.pupil
                )
            else:
                return False
            row = next(
                item
                for item in activities.current(self.game)["plans"]
                if item["id"] == identifier
            )
            self.saved = (
                False,
                identifier,
                message,
                self.saved[3],
                row["period"],
                False,
            )
            self.window.kill()
            return True
        except activities.ActivityError as error:
            self.notice = str(error)
            self.draw(focus=action)
            return True

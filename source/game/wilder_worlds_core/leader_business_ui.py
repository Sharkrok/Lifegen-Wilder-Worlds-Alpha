from functools import wraps
from html import escape

from . import feature_ui as ui
from .hearing_jurisdiction import current_group, official
from .patrol_authority import command
from .services import optional_callback
from .territory_hub import frame


def open_window(screen, owner, game):
    old = getattr(screen, "_ww_clan_business", None)
    if old is not None and old.alive():
        old.kill()
    screen._ww_clan_business = _window_class()(screen, owner, game)
    return screen._ww_clan_business


def _window_class():
    import pygame, pygame_gui
    from scripts.ui.windows.window_base_class import GameWindow
    from scripts.ui.scale import ui_scale
    from scripts.game_structure.game.switches import Switch, switch_set_value
    from scripts.game_structure.game.settings import game_setting_get
    from integration.core_features.modal import suspend_parents, resume_parents

    class Business(GameWindow):
        def __init__(self, screen, owner, game):
            self.screen, self.owner, self.game = screen, owner, game
            self.identity = frame(game)
            self.page = 0
            self.widgets = []
            self.actions = {}
            self.notice = ""
            self.mode = (
                "reports"
                if optional_callback(game, "native.leader.reports") is not None
                else "counsel"
            )
            self.suspended = suspend_parents(screen)
            super().__init__(ui_scale(pygame.Rect(40, 25, 720, 650)))
            self.set_blocking(True)
            switch_set_value(Switch.window_open, True)
            self.draw()

        def kill(self):
            alive = self.alive()
            super().kill()
            if alive:
                switch_set_value(Switch.window_open, False)
                resume_parents(self.suspended)
                self.suspended = []
                entry = self.screen.screen_elements.get("ww_clan_business")
                if entry is not None and entry.alive():
                    ui.focus({entry: ("business",)}, ("business",))

        def current(self):
            return self.identity == frame(self.game)

        def update(self, delta):
            if self.alive() and not self.current():
                self.kill()
                return
            return super().update(delta)

        def text(self, container, rect, content, **kwargs):
            widget = ui.text(container, rect, content, **kwargs)
            self.widgets.append(widget)
            return widget

        def button(self, rect, label, action, **kwargs):
            widget = ui.button(self, rect, label, **kwargs)
            self.widgets.append(widget)
            self.actions[widget] = action
            return widget

        def draw(self):
            previous = ui.focused(self.actions)
            for widget in self.widgets:
                widget.kill()
            self.widgets = []
            self.actions = {}
            self.portraits = []
            game, owner = self.game, self.owner
            group = current_group(game.clan.your_cat, game.clan)
            leader = official(owner, game.clan, group, "leader")
            deputy = official(owner, game.clan, group, "deputy")
            role = command(owner, game)
            self.text(
                self,
                (20, 5, 660, 42),
                "<b>Clan business</b>",
                heading=True,
                centered=True,
            )
            from scripts.game_structure.screen_settings import MANAGER
            from .name_cards import bind_sprite

            people = [cat for cat in (leader, deputy) if cat is not None]
            for index, cat in enumerate(people):
                x = 218 + index * 140 if len(people) == 2 else 288
                rect = ui_scale(pygame.Rect(x, 52, 110, 110))
                image = pygame_gui.elements.UIImage(
                    rect,
                    pygame.transform.scale(cat.sprite, rect.size),
                    manager=MANAGER,
                    container=self,
                )
                bind_sprite(image, cat)
                self.widgets.append(image)
                self.portraits.append((image, cat))
                self.text(
                    self,
                    (x - 15, 164, 140, 26),
                    escape(ui.fitted(str(cat.name), 130)),
                    centered=True,
                    small=True,
                )
            rivals = optional_callback(game, "leader.border_orders") if role == "leader" else None
            if rivals and rivals("available", self, None):
                self.button(
                    (510, 92, 155, 36), "Rivals", ("mode", "rivals"),
                    selected=self.mode == "rivals",
                    tooltip="Choose how to handle each disputed border until the next moon.",
                )
            if role == "leader":
                if "echoes-and-embers" in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ()):
                    self.button((510, 136, 155, 36), "Envoys", ("mode", "envoys"),
                                selected=self.mode == "envoys", tooltip="Send word to another Clan or lead a patrol yourself.")
                from .homecoming import petitions

                requests = petitions(owner, game)
                if requests or self.mode == "home":
                    self.button(
                        (35, 92, 155, 36), "Coming home", ("mode", "home"),
                        selected=self.mode == "home",
                        tooltip="A Clanmate wants to speak for an exiled cat.",
                    )
            tabs = [("reports", "Expedition reports"), ("counsel", "Consultations"),
                    ("border", "Border accounts")]
            if role == "leader":
                tabs[0] = ("reports", "Expeditions")
                tabs[2] = ("border", "Borders")
                tabs[1] = ("counsel", "Counsel")
                tabs.extend((("plans", "Ceremonies"), ("customs", "Clan code")))
            step = 675 // len(tabs)
            for index, (key, label) in enumerate(tabs):
                self.button(
                    (20 + index * step, 196, step - 10, 32),
                    label,
                    ("mode", key),
                    selected=self.mode == key,
                )
            if role == "leader" and self.mode == "home":
                from .homecoming_ui import draw

                draw(self, previous, requests)
                return
            if self.mode == "envoys" and role == "leader":
                from expansions.echoes_and_embers.envoy_ui import draw

                draw(self, previous)
                return
            if self.mode == "rivals" and rivals:
                rivals("draw", self, previous)
                return
            if self.mode == "customs" and role == "leader":
                from .clan_customs import draw

                draw(self, previous)
                return
            if self.mode == "plans" and role == "leader":
                from .ceremony_plans import draw

                draw(self, previous)
                return
            if self.mode == "border":
                from .border_reports_ui import draw

                draw(self, previous)
                return
            if self.mode == "counsel":
                from .leader_counsel_ui import draw

                draw(self, previous)
                return
            provider = optional_callback(game, "native.leader.reports")
            try:
                rows = provider() if provider is not None and group is not None else []
                error = ""
            except ValueError as problem:
                rows = []
                error = str(problem)
            self.page = min(max(0, self.page), max(0, len(rows) - 1))
            self.selected = rows[self.page] if rows else None
            row = self.selected
            order_review = None
            if row is None:
                detail = error or (
                    "There are no public expedition reports to follow up."
                    if provider
                    else "Mapped expedition reports are not enabled in this game."
                )
                detail += (
                    "\n\nYour deputy handles routine patrol coverage. Use This week to review assignments and opportunities."
                    if optional_callback(game, "native.territory.work")
                    else "\n\nChoose Clan focus in the leader’s den. You can organise ordinary patrols from Patrols."
                )
            else:
                origin = (
                    "Gathering report"
                    if row["origin"] == "gathering"
                    else "Returning patrol"
                )
                lines = [
                    "<b>" + escape(row["location"]) + "</b>",
                    escape(
                        origin
                        + " • Moon "
                        + str(row["moon"])
                        + ", Week "
                        + str(row["week"] + 1)
                    ),
                    escape(row["text"]),
                    "<b>Follow-up</b>: " + escape(row["objective"]),
                    "Minimum crew: " + str(row["minimum"]) + " fit adult cats.",
                ]
                if row["reporter_names"]:
                    lines.insert(
                        2,
                        "Reported by: "
                        + escape(", ".join(row["reporter_names"]))
                        + ".",
                    )
                if row["latest"]:
                    lines.append("<b>Latest findings</b>: " + escape(row["latest"]))
                plan = row["plan"]
                if plan is not None:
                    reviewer = optional_callback(game, "weekly.report-order.review")
                    if reviewer is not None:
                        order_review = reviewer(
                            row["source"], plan["id"], plan["revision"]
                        )
                    planner = owner.all_cats.get(plan["report_order"]["planner"])
                    lines.append(
                        "<b>"
                        + escape(plan["status"].title())
                        + "</b> • "
                        + escape(plan["period"].title())
                        + "<br>"
                        + escape(
                            ", ".join(plan["names"][i] for i in plan["participants"])
                        )
                    )
                    if planner is not None:
                        lines.append(
                            escape(str(planner.name))
                            + " arranged this crew. Review its fixed group and route in This week."
                        )
                    if order_review and order_review["problem"]:
                        lines.append(
                            "<b>Needs replacement crew</b>: "
                            + escape(order_review["problem"])
                        )
                    if role and order_review and order_review["blocked"]:
                        lines.append(escape(order_review["blocked"]))
                elif row["source"] is None:
                    lines.append(
                        "No current follow-up remains available for this report."
                    )
                elif role:
                    lines.append(
                        (
                            escape(str(deputy.name))
                            + " will arrange an available crew and time."
                            if deputy is not None
                            else "The deputy position is vacant; you will arrange the crew."
                        )
                        + " Existing duties stay in place. Results arrive after the outing takes place."
                    )
                else:
                    lines.append(
                        "The leader or deputy decides whether to assign a follow-up. You can review any posted opportunity in This week."
                    )
                detail = "<br><br>".join(lines)
            if row is None:
                detail = escape(detail).replace("\n", "<br>")
            if self.notice:
                detail += "<br><br>" + escape(self.notice)
            panel = ui.panel(self, (20, 234, 660, 274))
            self.widgets.append(panel)
            self.details = self.text(panel, (14, 8, 630, 251), detail)
            self.button(
                (20, 518, 105, 30), "Previous", ("page", -1), enabled=self.page > 0
            )
            self.text(
                self,
                (130, 518, 90, 30),
                f"{self.page + 1 if rows else 0} / {len(rows)}",
                small=True,
                centered=True,
            )
            self.button(
                (225, 518, 105, 30),
                "Next",
                ("page", 1),
                enabled=self.page + 1 < len(rows),
            )
            can_order = bool(
                role
                and row
                and row["source"]
                and row["plan"] is None
                and optional_callback(game, "weekly.report-order.arrange")
            )
            has_order = bool(row and row["plan"])
            cancellable = bool(
                role
                and has_order
                and row["plan"]["status"] == "planned"
                and not (order_review and order_review["blocked"])
            )
            repairable = bool(
                cancellable
                and order_review
                and order_review["problem"]
                and optional_callback(game, "weekly.report-order.repair")
            )
            if has_order:
                self.button(
                    (345, 518, 163, 30),
                    "Replace crew",
                    ("repair-order",),
                    enabled=repairable,
                    tooltip=(
                        order_review["blocked"]
                        if order_review and order_review["blocked"]
                        else "Replace unavailable cats at the same time and destination. Available original crew members are preferred."
                    ),
                )
                self.button(
                    (518, 518, 162, 30),
                    "Withdraw order",
                    ("cancel-order",),
                    enabled=cancellable,
                    tooltip="Release this unstarted crew. The original report and earlier findings are kept.",
                )
            else:
                self.button(
                    (345, 518, 335, 30),
                    "Ask deputy to arrange"
                    if role == "leader" and deputy
                    else "Arrange follow-up",
                    ("order",),
                    enabled=can_order,
                    tooltip="Assigns a free crew to the reported location. It does not depart or resolve the encounter."
                    if can_order
                    else "Review This week for an assigned crew. Scheduling report follow-ups uses weekly activities; ordinary expedition preparation remains in Patrols.",
                )
            work = optional_callback(game, "native.territory.work")
            self.button(
                (20, 567, 200, 36), "This week", ("work",), enabled=work is not None
            )
            self.button((230, 567, 220, 36), "Warriors’ den", ("warriors",))
            self.button((460, 567, 220, 36), "Close", ("close",))
            self.text(
                self,
                (22, 609, 650, 22),
                "Public reports only • Reviewing this desk does not use time.",
                small=True,
                centered=True,
            )
            ui.focus(self.actions, previous, fallback=("close",))

        def process_event(self, event):
            if not self.current():
                self.kill()
                return True
            if (
                event.type == pygame.KEYDOWN
                and event.key == pygame.K_ESCAPE
                and game_setting_get("keybinds")
            ):
                self.kill()
                return True
            if ui.page_details(event, self.details):
                return True
            if (self.mode == "plans" and event.type == pygame.KEYDOWN
                    and getattr(self, "suffix", None) is not None
                    and self.suffix.alive() and self.suffix.is_focused):
                return super().process_event(event)
            action = ui.keyboard(event, self.actions)
            if action is None and event.type == pygame_gui.UI_BUTTON_START_PRESS:
                control = getattr(event, "ui_element", None)
                if control in self.actions and control.is_enabled:
                    action = self.actions[control]
            if action is None:
                return super().process_event(event)
            try:
                if action[0] == "close":
                    self.kill()
                elif action[0] in ("mode", "rules"):
                    self.review_index = None
                    self.dispatch_report = None
                    self.plotting = False
                    self.mode = "customs" if action[0] == "rules" else action[1]
                    self.notice = ""
                    self.draw()
                elif action[0] == "envoy":
                    from expansions.echoes_and_embers.envoy_ui import handle

                    handle(self, action)
                elif action[0] in ("review", "answer"):
                    from .clan_customs import answer

                    self.notice = ""
                    if action[0] == "review":
                        self.review_index = action[1]
                    else:
                        answer(self.owner, self.game, action)
                        switch_set_value(Switch.saved_clan, False)
                    self.draw()
                elif action[0] == "custom":
                    from .clan_customs import toggle

                    toggle(self.owner, self.game, action[1])
                    switch_set_value(Switch.saved_clan, False)
                    self.draw()
                elif action[0] in ("home_page", "home_answer"):
                    from .homecoming_ui import handle

                    handle(self, action)
                elif action[0].startswith("rival_"):
                    callback = optional_callback(self.game, "leader.border_orders")
                    if callback is None or command(self.owner, self.game) != "leader":
                        self.kill()
                        return True
                    callback("handle", self, action)
                elif action[0].startswith("plan_"):
                    from .ceremony_plans import handle

                    handle(self, action)
                elif action[0].startswith("counsel_"):
                    from .leader_counsel_ui import handle

                    handle(self, action)
                elif action[0].startswith("border_"):
                    from .border_reports_ui import handle

                    handle(self, action)
                elif action[0] == "page":
                    self.page += action[1]
                    self.notice = ""
                    self.draw()
                elif action[0] == "order":
                    row = self.selected
                    callback = optional_callback(
                        self.game, "weekly.report-order.arrange"
                    )
                    if callback is None or row is None or row["source"] is None:
                        raise ValueError("Review the current report again.")
                    plan = callback(row["source"], row["expected"])
                    switch_set_value(Switch.saved_clan, False)
                    saved = getattr(self.screen, "save_button", None)
                    if saved is not None:
                        saved.reset_save()
                    self.notice = (
                        "Assigned for "
                        + plan["period"]
                        + ": "
                        + ", ".join(plan["names"][i] for i in plan["participants"])
                        + ". Open This week to review or ask to join."
                    )
                    self.draw()
                elif action[0] == "repair-order":
                    row = self.selected
                    callback = optional_callback(
                        self.game, "weekly.report-order.repair"
                    )
                    if callback is None or row is None or row["plan"] is None:
                        raise ValueError("Review the current order again.")
                    plan = row["plan"]
                    updated = callback(
                        row["source"], row["expected"], plan["id"], plan["revision"]
                    )
                    switch_set_value(Switch.saved_clan, False)
                    saved = getattr(self.screen, "save_button", None)
                    if saved is not None:
                        saved.reset_save()
                    self.notice = (
                        "Replacement crew assigned for "
                        + updated["period"]
                        + ": "
                        + ", ".join(
                            updated["names"][i] for i in updated["participants"]
                        )
                        + ". The reported location and task are unchanged."
                    )
                    self.draw()
                elif action[0] == "cancel-order":
                    row = self.selected
                    callback = optional_callback(
                        self.game, "weekly.report-order.cancel"
                    )
                    if callback is None or row is None or row["plan"] is None:
                        raise ValueError("Review the current order again.")
                    plan = row["plan"]
                    callback(row["source"], plan["id"], plan["revision"])
                    switch_set_value(Switch.saved_clan, False)
                    saved = getattr(self.screen, "save_button", None)
                    if saved is not None:
                        saved.reset_save()
                    self.notice = "The unstarted crew is released. The original report and earlier findings are kept."
                    self.draw()
                elif action[0] == "work":
                    callback = optional_callback(self.game, "native.territory.work")
                    if callback is None:
                        raise ValueError("Weekly activities are unavailable.")
                    actions = callback()["actions"]
                    if not actions:
                        raise ValueError("You have no available activity board.")
                    self.kill()
                    actions[0]["open"](self.screen)
                elif action[0] == "warriors":
                    from scripts.screens.enums import GameScreen

                    self.kill()
                    self.screen.change_screen(GameScreen.WARRIOR_DEN)
            except ValueError as problem:
                self.notice = str(problem)
                self.draw()
            return True

    return Business


def install(cls):
    if cls.__dict__.get("_ww_clan_business_installed", False):
        return
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    import pygame_gui

    original, handle, exiting = cls.screen_switches, cls.handle_event, cls.exit_screen

    @wraps(original)
    def enter(screen):
        result = original(screen)
        if getattr(screen, "_ww_hearing_visit", None) is None:
            screen.screen_elements["ww_clan_business"] = ui.button(
                None, (154, 25, 185, 30), "Clan business"
            )
            screen.screen_elements["ww_clan_focus"] = ui.button(
                None, (347, 25, 173, 30), "Clan focus"
            )
        return result

    @wraps(handle)
    def event(screen, value):
        view = getattr(screen, "_ww_clan_business", None)
        if view is not None and view.alive():
            return
        if value.type == pygame_gui.UI_BUTTON_START_PRESS and getattr(value, "ui_element", None) is not None:
            if value.ui_element is screen.screen_elements.get("ww_clan_business"):
                open_window(screen, Cat, game)
                return
            if value.ui_element is screen.screen_elements.get("ww_clan_focus"):
                from .warrior_den_work import open_focus

                open_focus(screen, Cat, game)
                return
        return handle(screen, value)

    @wraps(exiting)
    def exit(screen):
        view = getattr(screen, "_ww_clan_business", None)
        if view is not None and view.alive():
            view.kill()
        return exiting(screen)

    cls.screen_switches, cls.handle_event, cls.exit_screen = enter, event, exit
    cls._ww_clan_business_installed = True

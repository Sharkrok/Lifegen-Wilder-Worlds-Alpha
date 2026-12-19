from functools import wraps
from html import escape
from wilder_worlds_core import feature_ui as ui
from . import (
    private_visits as rules,
    weekly_meetings as meetings,
    meeting_sessions as sessions,
)


class PrivateVisitsWindow:
    def __init__(self, screen, owner, game, *, target=None):
        import pygame
        from scripts.ui.windows.window_base_class import GameWindow
        from scripts.ui.scale import ui_scale
        from scripts.game_structure.game.switches import Switch, switch_set_value

        self.screen, self.owner, self.game = screen, owner, game
        self.identity = game.clan, game.clan.your_cat, meetings.tick(game)
        self.widgets, self.actions = [], {}
        self.notice = ""
        self.confirm = False
        self.period = "night"
        self.selected = None
        self.partner = target if target != game.clan.your_cat.ID else None
        active = rules.pending(game)
        if active is not None:
            self.selected = active["id"]
            self.partner = active["partner"]
            self.period = active["period"]
        controller = self

        class VisitsWindow(GameWindow):
            def kill(window):
                alive = window.alive()
                super().kill()
                if alive:
                    switch_set_value(Switch.window_open, False)
                    refresh(screen, game)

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

        self.window = VisitsWindow(ui_scale(pygame.Rect(40, 25, 720, 650)))
        self.window.set_blocking(True)
        switch_set_value(Switch.window_open, True)
        self.draw()

    def close(self):
        self.window.kill()

    def text(self, rect, value, *, container=None, **kwargs):
        widget = ui.text(container or self.window, rect, value, **kwargs)
        self.widgets.append(widget)
        return widget

    def button(self, rect, label, action, *, container=None, **kwargs):
        widget = ui.button(container or self.window, rect, label, **kwargs)
        self.widgets.append(widget)
        self.actions[widget] = action
        return widget

    def draw(self):
        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions = [], {}
        self.text((22, 5, 485, 42), "<b>Private visits</b>", heading=True)
        self.button((530, 9, 150, 32), "Save", ("save",))
        saved = None
        if self.selected is not None:
            try:
                saved = rules.row(self.game, self.selected)
            except ValueError:
                self.selected = None
        progress = sessions.session(saved) if saved else None
        if progress is not None:
            self.draw_visit(saved, progress)
            return
        self.text(
            (22, 53, 650, 66),
            "Meet an existing cross-Clan mate or trusted friend. Each cat can book one visit at Dusk and one at Night. Your companion may not come.",
            small=True,
        )
        value = rules.current(self.game)
        booked = (
            [
                row
                for row in value["rows"]
                if row["leader"] == self.game.clan.your_cat.ID
                and row["status"] != "cancelled"
            ]
            if value
            else []
        )
        offers = meetings.options(self.owner, self.game)
        contacts = {offer["partner"] for offer in offers} | {
            row["partner"] for row in booked
        }
        contacts = sorted(
            contacts, key=lambda identifier: str(self.owner.all_cats[identifier].name)
        )
        if self.partner not in contacts:
            self.partner = contacts[0] if contacts else None
        self.card = ui.panel(self.window, (20, 128, 660, 330))
        self.widgets.append(self.card)
        self.list_panel = ui.scroll(
            self.card, (10, 10, 275, 310), len(contacts) * 43 + 5
        )
        for index, identifier in enumerate(contacts):
            self.button(
                (4, 4 + index * 43, 235, 34),
                ui.fitted(self.owner.all_cats[identifier].name, 220),
                ("partner", identifier),
                container=self.list_panel,
                selected=identifier == self.partner,
            )
        lines = []
        if self.partner is not None:
            other = self.owner.all_cats[self.partner]
            lines.append("<b>" + escape(str(other.name)) + "</b>")
            for item in booked:
                if item["partner"] == self.partner:
                    lines.append(
                        escape(item["period"].capitalize() + ": " + item["status"])
                    )
            selected = next(
                (
                    item
                    for item in booked
                    if item["partner"] == self.partner and item["period"] == self.period
                ),
                None,
            )
            lines.append(
                "Dusk and Night are separate bookings. Cancelling before departure frees the time. Once you leave, that period stays spent."
            )
        else:
            selected = None
            lines.append(
                "There are no available visits. Meet cats at Gatherings or through cross-Clan encounters first. Existing mates and mutually trusted friends can appear here when both cats are fit and present."
            )
        self.text((300, 12, 340, 155), "<br><br>".join(lines), container=self.card)
        for index, period in enumerate(rules.PERIODS):
            self.button(
                (300 + index * 170, 180, 160, 32),
                period.capitalize(),
                ("period", period),
                container=self.card,
                selected=period == self.period,
            )
        if selected is not None:
            self.selected = selected["id"]
            self.revision = selected["revision"]
            self.button(
                (300, 226, 330, 34),
                {
                    "planned": "Leave for visit",
                    "active": "Continue visit",
                    "completed": "Review visit",
                }[selected["status"]],
                ("start",),
                container=self.card,
            )
            self.button(
                (300, 271, 330, 32),
                "Cancel booking",
                ("cancel",),
                container=self.card,
                enabled=selected["status"] == "planned",
            )
        else:
            self.selected = None
            self.button(
                (300, 226, 330, 34),
                "Reserve this time",
                ("reserve",),
                container=self.card,
                enabled=self.partner is not None
                and any(offer["partner"] == self.partner for offer in offers),
            )
        if rules.pending(self.game) is not None:
            self.notice = "A private visit is in progress. Continue or end it before advancing the week."
        self.details = self.text((22, 473, 650, 91), escape(self.notice), small=True)
        self.button((22, 595, 180, 32), "Close", ("close",))
        self.button(
            (475, 595, 205, 32),
            "Continue visit",
            ("resume",),
            enabled=rules.pending(self.game) is not None,
        )

    def draw_visit(self, saved, progress):
        context = progress["context"]
        partner = self.owner.all_cats[context["partner"]]
        self.revision = saved["revision"]
        self.session_revision = progress["revision"]
        self.text(
            (22, 54, 650, 85),
            "<b>"
            + escape(str(partner.name))
            + "</b><br>"
            + escape(context["place"]["name"]),
        )
        self.text(
            (22, 139, 650, 30),
            context["period"].capitalize()
            + ": this time stays reserved for the visit.",
            small=True,
        )
        panel = ui.panel(self.window, (20, 180, 660, 220))
        self.widgets.append(panel)
        if progress["phase"] == "approach":
            guard = self.owner.all_cats.get(context["guard"])
            body = (
                "You plan to meet "
                + escape(str(partner.name))
                + ". You have not told the Clan about this visit."
            )
            if guard is not None:
                body += "<br><br>" + escape(str(guard.name)) + " is on the camp watch."
            body += "<br><br>How will you leave?"
            self.button((20, 418, 660, 34), "Leave quietly", ("choose", "quiet"))
            if guard is not None:
                self.button((20, 460, 660, 34), "Speak to the guard", ("choose", "ask"))
            if context["can_dismiss"]:
                self.button(
                    (20, 502, 660, 34),
                    "Order the guard to bed early",
                    ("choose", "dismiss"),
                )
        elif progress["phase"] == "conversation":
            scene = progress["scene"]
            body = (
                (escape(progress["departure"]) + "<br><br>" if not progress.get("exchange") else "")
                + escape(scene["prompt"].format(partner=str(partner.name))).replace("\n", "<br>")
            )
            for index, answer in enumerate(scene["replies"]):
                self.button(
                    (20, 420 + index * 44, 660, 36),
                    answer["label"].strip("“”").replace("’", "'"),
                    ("choose", answer["id"]),
                )
        else:
            body = escape(progress["result"]).replace("\n", "<br>")
        if self.confirm and progress["phase"] != "completed":
            body = "Turn back from this visit?<br><br>The time stays spent and your choices so far are preserved."
            for widget, action in self.actions.items():
                if action[0] == "choose":
                    widget.hide()
            self.button((20, 420, 320, 36), "Turn back", ("choose", "end"))
            self.button((360, 420, 320, 36), "Continue the visit", ("keep",))
        if self.notice:
            body += "<br><br>" + escape(self.notice)
        self.details = self.text((14, 8, 630, 202), body, container=panel)
        if progress["phase"] != "completed":
            self.button((20, 553, 230, 30), "End visit early", ("end",))
        self.button((20, 595, 180, 32), "Visit plans", ("plans",))
        self.button((530, 595, 150, 32), "Close", ("close",))

    def handle(self, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.settings import game_setting_get

        if self.identity != (
            self.game.clan,
            self.game.clan.your_cat,
            meetings.tick(self.game),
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

        def reveal(widget):
            if self.actions[widget][0] == "partner":
                ui.reveal(self.list_panel, widget)

        action = ui.keyboard(event, self.actions, reveal=reveal)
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
            if action[0] == "partner":
                self.partner = action[1]
                self.selected = None
                self.notice = ""
            elif action[0] == "period":
                self.period = action[1]
                self.selected = None
                self.notice = ""
            elif action[0] == "reserve":
                saved = rules.reserve(self.owner, self.game, self.partner, self.period)
                self.selected = saved["id"]
                self.notice = "Time reserved. Leave when you are ready; booking alone does not play the meeting."
            elif action[0] == "cancel":
                rules.cancel(self.game, self.selected, self.revision)
                self.selected = None
                self.notice = "Booking cancelled; this time is free."
            elif action[0] == "start":
                if rules.row(self.game, self.selected)["status"] == "planned":
                    rules.choose(self.owner, self.game, self.selected, self.revision)
                self.notice = ""
            elif action[0] == "choose":
                rules.choose(
                    self.owner,
                    self.game,
                    self.selected,
                    self.revision,
                    action[1],
                    self.session_revision,
                )
                self.confirm = False
                self.notice = ""
            elif action[0] == "resume":
                self.selected = rules.pending(self.game)["id"]
                self.notice = ""
            elif action[0] == "plans":
                self.selected = None
                self.notice = ""
            elif action[0] == "end":
                self.confirm = True
            elif action[0] == "keep":
                self.confirm = False
            elif action[0] == "save":
                from scripts.game_structure.game.switches import (
                    Switch,
                    switch_get_value,
                )

                self.screen.save_button.save_game(self.screen)
                self.notice = (
                    "Visit progress saved."
                    if switch_get_value(Switch.saved_clan)
                    else "The save did not complete. Check the save message."
                )
            if action[0] not in (
                "save",
                "close",
                "partner",
                "period",
                "plans",
                "end",
                "keep",
                "resume",
            ):
                self.screen.save_button.reset_save()
        except (ValueError, RuntimeError) as error:
            self.notice = str(error)
        self.draw()
        return True


def refresh(screen, game):
    from wilder_worlds_core.medicine_catalogue import button
    from wilder_worlds_core.camp_spacing import shortcut_rects

    old = getattr(screen, "_ww_private_visits_button", None)
    if old is not None:
        old.kill()
    screen._ww_private_visits_button = None
    actor = game.clan.your_cat
    if (
        not rules.enabled(game)
        or actor.moons < 6
        or str(actor.status.rank) in ("newborn", "kitten")
    ):
        return
    rect = (
        shortcut_rects(game).get("private_visits")
        if hasattr(screen, "cats_in_camp")
        else (30, 250, 150, 28)
    )
    if rect is None:
        return
    active = rules.pending(game)
    screen._ww_private_visits_button = button(
        rect, "Continue visit" if active else "Private visits"
    )
    screen._ww_private_visits_button.set_tooltip(
        "Arrange a private Dusk or Night visit with an existing cross-Clan mate or trusted friend."
    )


def open_window(screen, owner, game, *, target=None):
    old = getattr(screen, "_ww_private_visits_window", None)
    if old is not None and old.window.alive():
        return old
    view = PrivateVisitsWindow(screen, owner, game, target=target)
    screen._ww_private_visits_window = view
    return view


def install(cls, route):
    if cls.__dict__.get("_ww_private_visits_installed", False):
        return
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    from scripts.game_structure.game.switches import Switch, switch_get_value

    if route == "camp":
        positions = cls.choose_cat_positions

        @wraps(positions)
        def choose_positions(screen, *args, **kwargs):
            result = positions(screen, *args, **kwargs)
            away = {cat.ID for cat in screen.cats_in_camp if rules.native_away(cat)}
            screen.cats_in_camp = [
                cat for cat in screen.cats_in_camp if cat.ID not in away
            ]
            for identifier in away:
                screen.taken_spaces.pop(identifier, None)
            return result

        cls.choose_cat_positions = choose_positions
    build, handle, leave = cls.screen_switches, cls.handle_event, cls.exit_screen

    @wraps(build)
    def enter(screen, *args, **kwargs):
        rules.initialize(game)
        result = build(screen, *args, **kwargs)
        screen._ww_private_visits_window = None
        refresh(screen, game)
        if (
            route == "camp"
            and (target := getattr(game, "_ww_private_visit_target", None)) is not None
        ):
            game._ww_private_visit_target = None
            open_window(screen, Cat, game, target=target)
        return result

    @wraps(handle)
    def events(screen, event):
        import pygame_gui

        view = getattr(screen, "_ww_private_visits_window", None)
        if view is not None and view.window.alive():
            return view.handle(event)
        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and getattr(event, "ui_element", None)
            is getattr(screen, "_ww_private_visits_button", None)
            and not switch_get_value(Switch.window_open)
        ):
            worker = getattr(screen, "events_thread", None)
            if worker is None or not worker.is_alive():
                open_window(screen, Cat, game)
            return
        return handle(screen, event)

    @wraps(leave)
    def exit_screen(screen, *args, **kwargs):
        view = getattr(screen, "_ww_private_visits_window", None)
        if view is not None and view.window.alive():
            view.close()
        control = getattr(screen, "_ww_private_visits_button", None)
        if control is not None:
            control.kill()
        screen._ww_private_visits_window = screen._ww_private_visits_button = None
        return leave(screen, *args, **kwargs)

    cls.screen_switches, cls.handle_event, cls.exit_screen = enter, events, exit_screen
    if route == "events":
        advance = cls._begin_time_advance

        @wraps(advance)
        def skip(screen):
            if rules.pending(game) is not None:
                open_window(screen, Cat, game)
                return
            return advance(screen)

        cls._begin_time_advance = skip
    cls._ww_private_visits_installed = True

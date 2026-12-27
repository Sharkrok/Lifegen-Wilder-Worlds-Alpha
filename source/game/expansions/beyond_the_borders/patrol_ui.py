from functools import wraps
from html import escape
from math import ceil
import logging

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.clan_foundation import calendar_moon
from wilder_worlds_core.patrol_authority import patrol_choices
from wilder_worlds_core.services import rank
from wilder_worlds_core.services import optional_callback
from .patrol_expeditions import (
    DIPLOMACY_FAMILIES,
    FAMILIES,
    FOLLOW_UPS,
    available as expedition_reports,
    can_plan as can_plan_expedition,
    available_delegates,
    dispatch_moon,
    eligible_leaders,
    reports as expedition_history,
    source_report,
)
from .patrol_receipts import patrol_names, weekly_border_reports
from .territory_ui import TerritoryWindow

logger = logging.getLogger(__name__)

DESTINATION_COPY = {
    "clangen": (
        "Patrol destination",
        "Start patrol",
        "Choosing or cancelling a destination does not spend a patrol.",
    ),
    "lifegen": (
        "Outing destination",
        "Start outing",
        "Choosing or cancelling a destination leaves the outing available.",
    ),
    "date": (
        "Date destination",
        "Start date",
        "Choosing or cancelling a destination leaves the date available.",
    ),
}


def current_border_reports(game, snapshot):
    clan = game.clan
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    return weekly_border_reports(snapshot, clock)


def open_expeditions(owner, clan, snapshot, clock, *, medic=False, mediator=False):
    """Share the same current leads between the entry, report and destination screens."""
    if medic or not can_plan_expedition(clan):
        return {}
    leads = {}
    for key, site in expedition_reports(snapshot, clock).items():
        if site["expedition_kind"] in DIPLOMACY_FAMILIES:
            if not available_delegates(owner, clan, site["neighbor"]):
                continue
        elif mediator:
            continue
        leads[key] = site
    return leads


def current_expedition_pages(snapshot, clock, leads):
    return [
        row for row in reversed(expedition_history(snapshot, clock))
        if (row["attempt"] or row["source"]) in leads
    ]


def mediator_outing_available(game):
    if not can_plan_expedition(game.clan):
        return False
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None or game.clan is None:
        return False
    clan = game.clan
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    try:
        state = runtime.get("beyond-the-borders.team-read")()
        from scripts.cat.cats import Cat

        return bool(open_expeditions(Cat, clan, state, clock, mediator=True))
    except ValueError:
        return False


class PatrolDestinationWindow(TerritoryWindow):
    def __init__(self, game, screen, start, *, reports_only=False):
        from scripts.game_structure.game.switches import Switch, switch_get_value

        self.screen, self.start = screen, start
        self.reports_only = reports_only
        self.category = switch_get_value(Switch.patrol_category)
        self.team = tuple(screen.current_patrol)
        self.patrol = screen.patrol_obj
        self.patrol_context = screen._patrol_context()
        self.search = None
        self.report_site_id = None
        self.expedition_leader = None
        self.has_medic = any(
            rank(cat) in ("medicine cat", "medicine cat apprentice")
            for cat in self.team
        )
        self.has_mediator = any(rank(cat) == "mediator" for cat in self.team)
        self.kind, self.choices = patrol_choices(game, self.team, screen.patrol_type)
        if self.category != "clangen":
            self.kind = "life" if self.category == "lifegen" else "date"
        elif self.has_mediator:
            self.kind = "expedition"
        elif self.kind not in self.choices:
            self.kind = None
        super().__init__(game)

    def can_restore(self, screen):
        return (
            self.is_current()
            and screen._patrol_context() == self.patrol_context
            and screen.patrol_stage == "choose_cats"
            and tuple(screen.current_patrol) == self.team
            and (self.reports_only or screen.elements["patrol_start"].is_enabled)
        )

    def draw(self):
        from scripts.game_structure.game.settings import game_setting_get

        if not self.is_current():
            self.close()
            return
        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions = [], {}
        self.team_body = None
        self.report_body = None
        self.border_reports = {}
        self.expeditions = {}
        try:
            self.snapshot = self.provider(
                "team-read" if self.category == "clangen" else "personal-read"
            )()
            if self.reports_only:
                self.border_reports = current_border_reports(self.game, self.snapshot)
                sites = [
                    site
                    for key, site in self.snapshot["sites"].items()
                    if key in self.border_reports
                ]
            elif self.category == "clangen":
                clock = Calendar.load(
                    self.clan.age, getattr(self.clan, "_ww_weekly_clock", None)
                )
                self.expeditions = open_expeditions(
                    self.owner, self.clan, self.snapshot, clock,
                    medic=self.has_medic, mediator=self.has_mediator,
                )
                if self.kind == "expedition":
                    sites = [
                        dict(site, id=source)
                        for source, site in self.expeditions.items()
                    ]
                else:
                    sites = (
                        self.provider("patrol-sites")(self.kind) if self.kind else []
                    )
                if self.kind == "border":
                    self.border_reports = weekly_border_reports(self.snapshot, clock, self.activity_time().get("period"))
                elif self.kind == "med":
                    reports = weekly_border_reports(self.snapshot, clock, self.activity_time().get("period"))
                    self.border_reports = {
                        site["id"]: reports[site["id"]]
                        for site in sites
                        if site.get("neighbor") is not None and site["id"] in reports
                    }
            else:
                sites = self.provider("personal-sites")(self.kind, team=self.team)
        except ValueError as error:
            self.notice = str(error)
            sites = []
        report = self.border_reports.get(self.report_site_id)
        if report is not None:
            self.draw_border_report(report)
            return
        self.report_site_id = None
        if self.reports_only:
            self.draw_reports(sites, game_setting_get("keybinds"))
            return
        title, confirm, note = DESTINATION_COPY[self.category]
        if self.kind == "expedition":
            title, confirm = "Expedition destination", "Start expedition"
        self.text((40, 12, 708, 38), title, centered=True, bold=True)
        team_names = ", ".join(str(cat.name) for cat in self.team)
        self.team_body = self.text((20, 48, 730, 58), team_names, centered=True)
        extra = 0
        if self.team_body.scroll_bar is not None:
            extra = 24
            self.widgets.remove(self.team_body)
            self.team_body.kill()
            self.team_body = self.text(
                (20, 48, 730, 58 + extra), team_names, centered=True
            )
        footer_extra = extra // 2
        if self.category == "clangen":
            kinds = [
                ("hunting", "Hunting"),
                ("border", "Border"),
                ("training", "Training"),
                ("med", "Herb gathering"),
            ]
            if self.expeditions or self.kind == "expedition":
                kinds.append(("expedition", "Expeditions"))
            step = 142 if len(kinds) == 5 else 175
            for n, (kind, label) in enumerate(kinds):
                allowed = (
                    kind == "expedition"
                    if self.has_mediator
                    else kind in self.choices or kind == "expedition" and not self.has_medic
                )
                self.button(
                    (20 + step * n, 109 + extra, step - 10, 35),
                    label,
                    ("type", kind),
                    allowed and kind != self.kind,
                )
        else:
            prompt = (
                "Choose a place to visit."
                if self.category == "lifegen"
                else "Choose where to meet."
            )
            self.text((20, 109 + extra, 710, 42), prompt)
        pages = max(1, ceil(len(sites) / 4))
        self.page = max(0, min(self.page, pages - 1))
        if (
            self.site_id not in {site["id"] for site in sites}
            or self.site_id in self.border_reports
        ):
            self.site_id = None
        info_height = 90 if self.kind == "expedition" else 65
        for n, site in enumerate(sites[self.page * 4 : self.page * 4 + 4]):
            x, y = 20 + (n % 2) * 370, 157 + extra + (n // 2) * 138
            site_id = site["id"]
            if site_id in self.border_reports:
                self.named_button((x, y, 345, 40), site["name"], ("report", site_id))
                self.text(
                    (x, y + 45, 345, 65),
                    "Already patrolled at this time\nView patrol report",
                )
            else:
                self.named_button(
                    (x, y, 345, 40),
                    site["name"],
                    ("destination", site_id),
                    site_id != self.site_id,
                )
                status = (
                    "Selected destination"
                    if site_id == self.site_id
                    else "Available route"
                )
                category = (
                    FAMILIES[site["expedition_kind"]]["objective"]
                    if self.kind == "expedition"
                    else site["category"].replace("_", " ").title()
                )
                self.text((x, y + 45, 345, info_height), category + "\n" + status)
        if not sites:
            unavailable = "No discovered routes are available for this patrol type."
            if self.category != "clangen":
                unavailable = "No discovered locations are available here."
            elif self.kind == "expedition":
                unavailable = "There are no current expedition reports."
            self.text(
                (30, 175 + extra, 680, 100),
                "Choose a patrol type." if self.kind is None else unavailable,
            )
        self.pagination(440 + extra, pages)
        ready = bool(self.site_id and self.team)
        if self.category == "date" and any(
            site["id"] == self.site_id and site["category"] == "dream" for site in sites
        ):
            note = "This meeting happens in a dream at night."
            runtime = getattr(self.game, "_wilder_worlds_runtime", None)
            if "the-warriors-path.participant-time-error" in getattr(
                runtime, "capabilities", {}
            ):
                note += " Each cat taking part uses their Night activity."
        if self.kind == "expedition":
            selected = self.expeditions.get(self.site_id)
            family = selected["expedition_kind"] if selected else None
            self.leaders = eligible_leaders(self.team, family)
            leader = next(
                (cat for cat in self.leaders if cat.ID == self.expedition_leader), None
            )
            if leader is None and self.leaders:
                leader = self.leaders[0]
            self.expedition_leader = leader.ID if leader else None
            if leader is not None:
                self.named_button(
                    (20, 487 + footer_extra, 345, 35),
                    f"Leader: {leader.name}",
                    ("leader",),
                    len(self.leaders) > 1,
                )
            minimum = FAMILIES[family]["event"]["min_cats"] if family else 2
            ready = bool(selected and len(self.team) >= minimum and leader is not None)
            note = "The report expires at the next full moon."
            if family in DIPLOMACY_FAMILIES:
                delegates = available_delegates(
                    self.owner, self.clan, selected["neighbor"]
                )
                ready = ready and bool(delegates)
                note = (
                    f"Meet {delegates[0].name} at the border. {note}"
                    if delegates
                    else "The neighboring Clan has no available deputy or leader for the talks."
                )
            if len(self.team) < minimum or leader is None:
                roles = (
                    "a warrior, mediator, deputy or leader"
                    if family in DIPLOMACY_FAMILIES
                    else ("a warrior, deputy or leader")
                )
                note = f"Choose at least {minimum} cats, including {roles}."
            self.text((20, 527 + footer_extra, 710, 45), self.notice or note)
        else:
            self.text((20, 490 + footer_extra, 710, 70), self.notice or note)
        self.button((150, 575 + footer_extra, 190, 35), "Cancel", ("cancel",))
        self.button((390, 575 + footer_extra, 190, 35), confirm, ("confirm",), ready)
        self.draw_keyboard_hint(
            game_setting_get("keybinds"), compact_footer=bool(footer_extra)
        )

    def draw_reports(self, sites, keybinds):
        self.text((40, 12, 708, 38), "Border reports", centered=True, bold=True)
        pages = max(1, ceil(len(sites) / 6))
        self.page = max(0, min(self.page, pages - 1))
        for index, site in enumerate(sites[self.page * 6 : self.page * 6 + 6]):
            x = 20 + (index % 2) * 370
            y = 72 + (index // 2) * 58
            self.named_button((x, y, 345, 40), site["name"], ("report", site["id"]))
        if not sites:
            self.text(
                (20, 72, 710, 70),
                self.notice or "No borders have been patrolled this week.",
            )
        if pages > 1:
            self.pagination(440, pages)
        self.button((270, 575, 190, 35), "Back to patrol", ("cancel",))
        self.draw_keyboard_hint(keybinds)

    def draw_border_report(self, report):
        from scripts.game_structure.game.settings import game_setting_get

        site = self.snapshot["sites"][report["site"]]
        outcome = report["outcome"]
        history = getattr(getattr(self.clan, "_ww_journal", None), "records", {})
        names = patrol_names(report["cats"], outcome, history, self.owner.fetch_cat)
        self.text((40, 12, 708, 38), "Border patrol report", centered=True, bold=True)
        self.text((20, 58, 710, 48), site["name"], centered=True)
        details = [f"Patrolled this week by {', '.join(names.values())}."]
        details.extend(
            outcome[key]
            for key in ("narrative", "effects", "relationships")
            if outcome[key]
        )
        self.report_body = self.text((20, 110, 710, 430), "\n\n".join(details))
        self.button(
            (270, 575, 190, 35),
            "Back to reports" if self.reports_only else "Back to routes",
            ("routes",),
        )
        self.draw_keyboard_hint(game_setting_get("keybinds"))

    def draw_keyboard_hint(self, enabled, *, compact_footer=False):
        choice = self.keyboard_choice
        self.focus_action(choice)
        if enabled:
            if self.keyboard_choice is None and choice in self.actions.values():
                self.keyboard_choice = choice
            hint = "Tab / arrows. Enter."
            body = self.reading_body()
            if body is not None and body.scroll_bar is not None:
                hint = "PgUp / PgDn to read."
            rect = (195, 627, 360, 28) if compact_footer else (195, 615, 360, 38)
            self.text(rect, hint, centered=True)

    def reading_body(self):
        return self.report_body if self.report_body is not None else self.team_body

    def handle_key(self, event):
        import pygame
        from scripts.game_structure.game.settings import game_setting_get

        modifiers = getattr(event, "mod", 0)
        if not game_setting_get("keybinds") or modifiers & (
            pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_GUI
        ):
            return False
        if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            body = self.reading_body()
            if body is not None and (rail := body.scroll_bar) is not None:
                direction = 1 if event.key == pygame.K_PAGEDOWN else -1
                position = rail.start_percentage + direction * rail.visible_percentage
                rail.set_scroll_from_start_percentage(
                    max(0, min(1 - rail.visible_percentage, position))
                )
                return True
        controls = self.keyboard_controls()
        if not controls:
            return False
        if event.key in (
            pygame.K_TAB,
            pygame.K_UP,
            pygame.K_DOWN,
            pygame.K_LEFT,
            pygame.K_RIGHT,
        ):
            backwards = event.key in (pygame.K_UP, pygame.K_LEFT) or (
                event.key == pygame.K_TAB and modifiers & pygame.KMOD_SHIFT
            )
            order = [
                action
                for action in self.actions.values()
                if action in controls or action == self.keyboard_choice
            ]
            if self.keyboard_choice in order:
                offset = -1 if backwards else 1
                index = (order.index(self.keyboard_choice) + offset) % len(order)
            else:
                index = -1 if backwards else 0
            self.focus_action(order[index])
            return True
        if (
            event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
            and self.keyboard_choice in controls
        ):
            return self.activate(self.keyboard_choice, keyboard=True)
        return False

    def handle(self, event):
        import pygame
        import pygame_gui

        if event.type == pygame.KEYDOWN:
            return self.handle_key(event)
        if event.type != pygame_gui.UI_BUTTON_START_PRESS:
            return False
        action = self.actions.get(event.ui_element)
        if action is None or not event.ui_element.is_enabled:
            return False
        return self.activate(action)

    def activate(self, action, *, keyboard=False):
        self.keyboard_choice = action if keyboard else None
        kind = action[0]
        if kind == "cancel":
            self.close()
            return True
        if kind == "type":
            self.kind, self.site_id, self.page, self.notice = action[1], None, 0, ""
        elif kind == "page":
            self.page += action[1]
        elif kind == "destination":
            self.site_id, self.notice = action[1], ""
        elif kind == "report" and action[1] in self.border_reports:
            self.report_site_id = action[1]
            self.keyboard_choice = ("routes",)
        elif kind == "routes":
            self.keyboard_choice = ("report", self.report_site_id)
            self.report_site_id = None
        elif kind == "leader" and len(self.leaders) > 1:
            identifiers = [cat.ID for cat in self.leaders]
            self.expedition_leader = identifiers[
                (identifiers.index(self.expedition_leader) + 1) % len(identifiers)
            ]
        elif kind == "confirm":
            from scripts.game_structure.game.switches import Switch, switch_get_value

            worker = getattr(self.screen, "start_patrol_thread", None)
            if worker is not None and worker.is_alive():
                self.notice = "This patrol is already starting."
            elif switch_get_value(Switch.patrol_category) != self.category:
                self.notice = "The outing category changed. Cancel and choose the destination again."
            elif (
                self.screen.patrol_obj is not self.patrol
                or tuple(self.screen.current_patrol) != self.team
            ):
                self.notice = (
                    "The patrol team changed. Cancel and choose the destination again."
                )
            else:
                try:
                    key = (
                        "patrol-prepare"
                        if self.category == "clangen"
                        else "personal-prepare"
                    )
                    if self.kind == "expedition":
                        site = self.expeditions.get(self.site_id)
                        if site is None:
                            raise ValueError("Choose a current expedition report.")
                        context = self.provider(key)(
                            self.snapshot,
                            site["id"],
                            self.team,
                            "border",
                            expedition=self.site_id,
                            leader=self.expedition_leader,
                            **self.activity_time(),
                        )
                    else:
                        context = self.provider(key)(
                            self.snapshot,
                            self.site_id,
                            self.team,
                            self.kind if self.category == "clangen" else self.category,
                            **self.activity_time(),
                        )
                except ValueError as error:
                    self.notice = str(error)
                else:
                    if "dream_date" in context:
                        self.patrol._ww_dream_date = context["dream_date"]
                        self.patrol.__dict__.pop("_ww_territory_route", None)
                    else:
                        self.patrol._ww_territory_route = context
                        self.patrol.__dict__.pop("_ww_dream_date", None)
                    if self.category == "clangen":
                        self.screen.patrol_type = context["kind"]
                    else:
                        self.screen.patrol_type = "med" if self.has_medic else "general"
                    self.close()
                    self.start(self.screen)
                    return True
        self.draw()
        return True

    def activity_time(self):
        provider = optional_callback(self.game, "weekly.activity.departure-period")
        return (
            {"period": provider(self.patrol)}
            if self.category == "clangen" and provider is not None
            else {}
        )


def expedition_page(clan, clock, row, records, available, names):
    source = records[row["source"]]
    # Once a patrol finds a lead, its own record is the departure point
    # for the next trip. The first report still owns the whole story.
    key = row["attempt"] or row["source"]
    site = available.get(key)
    due = dispatch_moon(source)
    title = FAMILIES[row["kind"]]["title"]
    lines = [f"{title} • {row['location']}"]
    if site:
        task = FAMILIES[site["expedition_kind"]]["objective"]
        from .expedition_planning import needs

        family = site["expedition_kind"]
        minimum = FAMILIES[family]["event"]["min_cats"]
        lines.append(f"Next step this moon\n{task}. Bring at least {minimum} cats. "
                     f"Look for {needs(family)[1]}.")
    elif row["attempt"] is None and clock.moon > due:
        lines.append("The time to send a patrol has passed.")
    elif clock.moon < due:
        lines.append(f"Send a patrol during moon {calendar_moon(clan, due)}.")
    lines.extend([
        f"Moon {calendar_moon(clan, row['moon'])}, week {row['week'] + 1} • "
        + ", ".join(names.values()),
        source["outcome"]["narrative"],
    ])
    for index, identifier in enumerate(row["attempts"]):
        attempt = records[identifier]
        heading = "First patrol" if index == 0 else "Follow-up patrol"
        outcome = attempt.get("outcome") or {}
        if attempt["status"] in ("pending", "departed"):
            result = "The patrol hasn't returned yet."
        elif attempt["status"] == "declined":
            result = "The patrol turned back."
        else:
            result = "\n".join(
                outcome[field] for field in ("narrative", "effects", "relationships")
                if outcome.get(field)
            )
        lines.append(f"{heading}\n{result}")
    return "\n\n".join(lines), key if site else None


class ExpeditionReportsWindow(PatrolDestinationWindow):
    def __init__(self, game, screen, start):
        self.expeditions_entry = True
        self.dispatching = False
        self.expedition_report_body = None
        super().__init__(game, screen, start)

    def can_restore(self, screen):
        return (
            self.is_current()
            and screen._patrol_context() == self.patrol_context
            and screen.patrol_stage == "choose_cats"
            and tuple(screen.current_patrol) == self.team
        )

    def reading_body(self):
        return (
            super().reading_body() if self.dispatching else self.expedition_report_body
        )

    def draw(self):
        if self.dispatching:
            super().draw()
            for button, action in self.actions.items():
                if action == ("cancel",):
                    button.set_text("Back to reports")
            return
        from scripts.game_structure.game.settings import game_setting_get

        if not self.is_current():
            self.close()
            return
        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions = [], {}
        self.team_body = self.report_body = self.expedition_report_body = None
        self.report_site_id = None
        self.expeditions = {}
        self.reports = []
        try:
            self.snapshot = self.provider("team-read")()
            clock = Calendar.load(
                self.clan.age, getattr(self.clan, "_ww_weekly_clock", None)
            )
            self.expeditions = open_expeditions(
                self.owner, self.clan, self.snapshot, clock,
                medic=self.has_medic, mediator=self.has_mediator,
            )
            self.reports = current_expedition_pages(self.snapshot, clock, self.expeditions)
        except ValueError as error:
            self.notice = str(error)
        self.text((40, 12, 708, 38), "Open expeditions", centered=True, bold=True)
        pages = max(1, len(self.reports))
        self.page = max(0, min(self.page, pages - 1))
        row = self.reports[self.page] if self.reports else None
        if row is None:
            content = self.notice or "There are no open expeditions for this patrol."
        else:
            records = self.snapshot["patrols"]["records"]
            source = records[row["source"]]
            names = patrol_names(
                source["cats"],
                source["outcome"],
                getattr(getattr(self.clan, "_ww_journal", None), "records", {}),
                self.owner.fetch_cat,
            )
            content, lead = expedition_page(
                self.clan, clock, row, records, self.expeditions, names
            )
        self.expedition_report_body = self.text((20, 65, 710, 385), content)
        self.pagination(470, pages)
        can_plan = False
        hint = ""
        if row and lead:
            family = self.expeditions[lead]["expedition_kind"]
            minimum = FAMILIES[family]["event"]["min_cats"]
            if len(self.team) < minimum or not eligible_leaders(self.team, family):
                roles = "a warrior, deputy or leader"
                if family in DIPLOMACY_FAMILIES:
                    roles = "a warrior, mediator, deputy or leader"
                hint = f"Go back and choose at least {minimum} cats, including {roles}."
            else:
                can_plan = True
                hint = "Choose who leads the patrol next. You'll set out once you confirm."
        self.text((20, 510, 710, 58), hint)
        self.button((140 if can_plan else 265, 575, 220, 35), "Back to patrol", ("cancel",))
        if can_plan:
            self.button((390, 575, 220, 35), "Plan follow-up", ("plan", lead))
        self.draw_keyboard_hint(game_setting_get("keybinds"))

    def activate(self, action, *, keyboard=False):
        if action[0] == "plan" and action[1] in self.expeditions and can_plan_expedition(self.clan):
            self.dispatching = True
            self.report_page = self.page
            self.kind, self.site_id, self.page, self.notice = (
                "expedition",
                action[1],
                list(self.expeditions).index(action[1]) // 4,
                "",
            )
            self.draw()
            return True
        if action[0] == "cancel" and self.dispatching:
            self.dispatching = False
            self.site_id, self.page, self.notice = None, self.report_page, ""
            self.draw()
            return True
        return super().activate(action, keyboard=keyboard)


def install_screen(screen_class):
    if screen_class.__dict__.get("_ww_patrol_destinations_installed", False):
        return
    from scripts.game_structure import game
    from scripts.game_structure.game.switches import Switch, switch_get_value

    def close(screen):
        old = getattr(screen, "_ww_destination_window", None)
        if old is not None:
            screen._ww_destination_window = None
            old.close()

    def bind_window(screen, view):
        from integration.core_features.modal import restore_focus

        window = view.window
        original_kill = window.kill
        screen._ww_destination_window = view

        def kill():
            original_kill()
            if (
                getattr(screen, "_ww_destination_window", None) is view
                and view.window is window
            ):
                screen._ww_destination_window = None
                if view.is_current() and screen.patrol_stage == "choose_cats":
                    key = (
                        "ww_expeditions"
                        if getattr(view, "expeditions_entry", False)
                        else "ww_border_reports"
                        if view.reports_only
                        else "patrol_start"
                    )
                    restore_focus(screen.elements.get(key))

        window.kill = kill

    original_update = screen_class.update_button

    @wraps(original_update)
    def update(screen):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.surface_image_button import UISurfaceImageButton
        from scripts.ui.generate_button import ButtonStyles, get_button_dict
        from scripts.ui.scale import ui_scale, ui_scale_value

        result = original_update(screen)
        if screen.patrol_stage != "choose_cats":
            return result
        entry = screen.elements.get("ww_expeditions")
        regular = (
            switch_get_value(Switch.patrol_category) == "clangen"
            and getattr(getattr(screen, "patrol_obj", None), "_ww_week_activity", None) is None
        )
        reports = {}
        has_expeditions = False
        if regular:
            try:
                snapshot = game._wilder_worlds_runtime.get("beyond-the-borders.team-read")()
                reports = current_border_reports(game, snapshot)
                clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
                from scripts.cat.cats import Cat

                roles = {rank(cat) for cat in screen.current_patrol}
                has_expeditions = bool(open_expeditions(
                    Cat, game.clan, snapshot, clock,
                    medic=bool(roles & {"medicine cat", "medicine cat apprentice"}),
                    mediator="mediator" in roles,
                ))
            except ValueError:
                pass
        if has_expeditions:
            if entry is None:
                size = (116, 30)
                screen.elements["ww_expeditions"] = UISurfaceImageButton(
                    ui_scale(pygame.Rect((190, 643), size)),
                    "Expeditions",
                    get_button_dict(ButtonStyles.SQUOVAL, size),
                    manager=MANAGER,
                    object_id="@buttonstyles_squoval",
                    tool_tip_text="See which expeditions you can still send this moon.",
                )
            else:
                entry.show()
        elif entry is not None:
            entry.hide()
        button = screen.elements.get("ww_border_reports")
        if reports:
            if button is None:
                size = (124, 30)
                screen.elements["ww_border_reports"] = UISurfaceImageButton(
                    ui_scale(pygame.Rect((476, 643), size)),
                    "Border reports",
                    get_button_dict(ButtonStyles.SQUOVAL, size),
                    manager=MANAGER,
                    object_id="@buttonstyles_squoval",
                )
            else:
                button.show()
        elif button is not None:
            button.hide()
        return result

    original_save = screen_class.display_change_save
    original_load = screen_class.display_change_load

    @wraps(original_save)
    def save_display(screen):
        from integration.core_features.journal_ui import reading_position

        state = original_save(screen)
        view = getattr(screen, "_ww_destination_window", None)
        if view is not None and view.window.alive() and view.can_restore(screen):
            body = view.reading_body()
            position = reading_position(body) if body is not None else None
            state["ww_destination_draft"] = view, position
        return state

    @wraps(original_load)
    def load_display(screen, state):
        from integration.core_features.journal_ui import restore_reading_position

        state = state.copy()
        saved = state.pop("ww_destination_draft", None)
        result = original_load(screen, state)
        if saved is not None:
            view, position = saved
            if view.can_restore(screen):
                close(screen)
                view.screen, view.patrol = screen, screen.patrol_obj
                view.open_window()
                body = view.reading_body()
                if position is not None and body is not None:
                    restore_reading_position(body, position)
                bind_window(screen, view)
        return result

    original_handle = screen_class.handle_event

    @wraps(original_handle)
    def handle(screen, event):
        import pygame
        from scripts.game_structure.game.settings import game_setting_get

        date = getattr(screen, "_ww_date_view", None)
        if date is not None:
            return date.handle(event)
        window = getattr(screen, "_ww_destination_window", None)
        if window is not None:
            if window.window.alive():
                if not window.is_current():
                    close(screen)
                elif (
                    event.type == pygame.KEYDOWN
                    and event.key == pygame.K_ESCAPE
                    and game_setting_get("keybinds")
                ):
                    if window.report_site_id is not None:
                        window.activate(("routes",))
                    else:
                        window.close()
                else:
                    window.handle(event)
                return
            screen._ww_destination_window = None
        if (
            screen.patrol_stage == "choose_cats"
            and event.type == pygame.KEYDOWN
            and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
            and game_setting_get("keybinds")
            and not event.mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_GUI)
        ):
            for key in ("ww_expeditions", "ww_border_reports", "patrol_start"):
                button = screen.elements.get(key)
                if (
                    button is not None
                    and button.is_focused
                    and open_destination(screen, button)
                ):
                    return
        return original_handle(screen, event)

    original_choose = screen_class.handle_choose_cats_events

    def start(screen):
        import pygame
        import pygame_gui

        event = pygame.event.Event(
            pygame_gui.UI_BUTTON_START_PRESS, ui_element=screen.elements["patrol_start"]
        )
        return original_choose(screen, event)

    def open_destination(screen, button):
        if (
            button is None
            or button
            not in (
                screen.elements.get("ww_expeditions"),
                screen.elements.get("ww_border_reports"),
                screen.elements.get("patrol_start"),
            )
            or not (button.alive() and button.visible and button.is_enabled)
        ):
            return False
        category = switch_get_value(Switch.patrol_category)
        player = game.clan.your_cat
        mapped = (
            category == "clangen"
            or player is not None
            and category in ("lifegen", "date")
        )
        if category == "clangen" and button is screen.elements.get("ww_expeditions"):
            if not can_plan_expedition(game.clan):
                close(screen)
                return True
            worker = getattr(screen, "start_patrol_thread", None)
            if worker is None or not worker.is_alive():
                close(screen)
                bind_window(screen, ExpeditionReportsWindow(game, screen, start))
            return True
        if category == "clangen" and button is screen.elements.get("ww_border_reports"):
            close(screen)
            bind_window(
                screen, PatrolDestinationWindow(game, screen, start, reports_only=True)
            )
            return True
        if mapped and button is screen.elements.get("patrol_start"):
            from wilder_worlds_core.patrol_authority_ui import before_start
            from scripts.cat.cats import Cat

            if not before_start(screen, Cat, game):
                return True
            if (
                category == "clangen"
                and getattr(screen.patrol_obj, "_ww_week_activity", None) is not None
            ):
                return False
            worker = getattr(screen, "start_patrol_thread", None)
            if worker is None or not worker.is_alive():
                close(screen)
                bind_window(screen, PatrolDestinationWindow(game, screen, start))
            return True
        return False

    @wraps(original_choose)
    def choose(screen, event):
        import pygame_gui

        if event.type == pygame_gui.UI_BUTTON_START_PRESS and open_destination(
            screen, event.ui_element
        ):
            return
        return original_choose(screen, event)

    original_run = screen_class.run_patrol_start

    @wraps(original_run)
    def run(screen):
        screen._ww_destination_error = ""
        screen._ww_outcome_error_for = None
        if getattr(screen.patrol_obj, "_ww_territory_route", None) is None:
            return original_run(screen)
        try:
            screen.display_text = screen.patrol_obj.setup_patrol(
                screen.current_patrol, screen.patrol_type
            )
        except (ValueError, RuntimeError) as error:
            screen._ww_destination_error = (
                str(error)
                or "No supported event fits this patrol. Choose another destination."
            )
            screen.display_text = None
        except Exception:
            logger.exception("Location patrol could not start")
            screen._ww_destination_error = (
                "The patrol could not start. Choose another destination or try again next week."
            )
            screen.display_text = None

    def show_interruption(screen):
        if getattr(screen, "_ww_outcome_error_for", None) is not screen.patrol_obj:
            return False
        from integration.core_features.patrol_ui import finish as close_information

        close_information(screen)

        screen.patrol_stage = "patrol_events"
        for name in ("proceed", "not_proceed", "antagonize"):
            widget = screen.elements.get(name)
            if widget is not None:
                widget.disable()
        screen.elements["patrol_text"].set_text(screen._ww_outcome_error)
        screen._ww_submitted_patrol = screen.patrol_obj
        return True

    original_finish = screen_class.open_patrol_event_screen

    @wraps(original_finish)
    def finish(screen):
        if screen.display_text is None:
            error = getattr(screen, "_ww_destination_error", "") or (
                "No opening event was available. Choose another patrol."
            )
            team, kind = list(screen.current_patrol or ()), screen.patrol_type
            route = getattr(screen.patrol_obj, "_ww_territory_route", None) or {}
            if route.get("expedition_receipt"):
                error = "The expedition departed, but its event could not open. Choose a different patrol."
            close(screen)
            screen.in_progress_data = None
            screen.open_choose_cats_screen()
            available = [*screen.current_patrol, *screen.able_cats]
            screen.current_patrol.extend(
                cat for cat in team
                if cat in available and cat not in screen.current_patrol
            )
            screen.patrol_type = kind
            screen.update_cat_images_buttons()
            screen.update_button()
            info = screen.elements["info"]
            info.set_text(escape(error))
            info.show()
            return
        result = original_finish(screen)
        if not show_interruption(screen) and not getattr(screen.patrol_obj, "_ww_territory_execution", None):
            from .date_scene_ui import open_date
            open_date(screen, game)
        return result

    original_proceed = screen_class.run_patrol_proceed

    @wraps(original_proceed)
    def proceed(screen, user_input):
        patrol = screen.patrol_obj
        route = getattr(patrol, "_ww_territory_route", None)
        if route is None:
            return original_proceed(screen, user_input)
        try:
            # Reopening the patrol screen can reset the category selector.
            # The confirmed outing still belongs to its original departure.
            category = route.get("category")
            if (category in ("lifegen", "date") and getattr(patrol, "_ww_personal_time_slot", None)
                    and switch_get_value(Switch.patrol_category) != category):
                from expansions.the_warriors_path.time_slots import personal_row
                from scripts.game_structure.game.switches import switch_set_value

                row = personal_row(patrol, game)
                if (row["status"] == "active" and row["kind"] == category
                        and row["source_id"] == patrol.patrol_event.patrol_id):
                    switch_set_value(Switch.patrol_category, category)
            result = original_proceed(screen, user_input)
        except Exception:
            logger.exception("Native location patrol could not finish")
            screen._ww_outcome_error_for = screen.patrol_obj
            if getattr(screen.patrol_obj, "_ww_territory_execution", None) is not None:
                screen._ww_outcome_error = (
                    "Patrol interrupted.<br><br>Some changes may already have happened. "
                    "This patrol cannot be retried or saved.<br><br>Return to the main menu without saving, "
                    "then load your last save to continue."
                )
            else:
                screen._ww_outcome_error = (
                    "The patrol could not continue. No outcome was applied.<br><br>"
                    "Return to camp to choose another patrol."
                )
            screen.display_text, screen.results_text = screen._ww_outcome_error, ""
            screen.rel_results, screen.outcome_art = [], None
            return
        patrol = screen.patrol_obj
        execution = getattr(patrol, "_ww_territory_execution", None)
        context = getattr(patrol, "_ww_territory_route", None)
        if execution is not None and (
            patrol.patrol_event.patrol_id in FOLLOW_UPS
            or source_report(
                patrol.patrol_event.patrol_id,
                context["kind"],
                execution["path"],
                context["site"].get("neighbor"),
            )
        ):
            clock = Calendar.load(
                game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
            )
            try:
                from scripts.cat.cats import Cat

                reports = open_expeditions(
                    Cat, game.clan, game._wilder_worlds_runtime.get("beyond-the-borders.team-read")(),
                    clock,
                )
            except ValueError:
                reports = {}
            if execution["key"] in reports:
                screen.display_text += "<br><br>Follow up on this report from the Expeditions tab when choosing a patrol destination."
        return result

    original_complete = screen_class.open_patrol_complete_screen

    @wraps(original_complete)
    def complete(screen):
        if not show_interruption(screen):
            result = original_complete(screen)
            from wilder_worlds_core import parent_encounters
            from scripts.cat.cats import Cat

            patrol = screen.patrol_obj
            if getattr(patrol, "_ww_date_scene", None):
                from .date_scene_ui import open_date
                open_date(screen, game, completed=True)
            elif not getattr(patrol, "_ww_parent_encounter_checked", False):
                patrol._ww_parent_encounter_checked = True
                row = parent_encounters.patrol_encounter(game, Cat, patrol)
                if row:
                    parent_encounters.refresh(screen, game, force=True)
                elif "interwoven-fates" in getattr(game._wilder_worlds_runtime, "selected", ()):
                    from expansions.interwoven_fates import private_sightings

                    if private_sightings.patrol_encounter(game, Cat, patrol):
                        private_sightings.refresh(screen, game, force=True)
            return result

    original_exit = screen_class.exit_screen

    @wraps(original_exit)
    def exit_screen(screen, *args, **kwargs):
        if getattr(screen, "_ww_date_view", None):
            screen._ww_date_view.close()
        close(screen)
        return original_exit(screen, *args, **kwargs)

    screen_class.handle_event = handle
    screen_class.update_button = update
    screen_class.display_change_save, screen_class.display_change_load = (
        save_display,
        load_display,
    )
    screen_class.handle_choose_cats_events, screen_class.run_patrol_start = choose, run
    screen_class.open_patrol_event_screen, screen_class.exit_screen = (
        finish,
        exit_screen,
    )
    screen_class.run_patrol_proceed, screen_class.open_patrol_complete_screen = (
        proceed,
        complete,
    )
    screen_class._ww_patrol_destinations_installed = True

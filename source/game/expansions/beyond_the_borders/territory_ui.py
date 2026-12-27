from functools import wraps
from html import escape
from math import ceil

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.services import rank, optional_callback
from .patrol_locations import REALM_SITES, site_fits
from . import territory_surveys as surveys
from . import flood_routes


SURVEYS_ENABLED = True


def visit_label(site, clock, restriction=None, place=None):
    if not site["available"]:
        return "Closed"
    if restriction:
        return restriction
    if place and site.get("region") and site["region"] != place[0]:
        return "Travel required"
    if not site["visits"]:
        return "No visits yet"
    last = site["visits"][-1]
    moons = clock.moon - last["moon"]
    if "week" in last:
        weeks = clock.tick - Calendar(last["moon"], last["week"]).tick
        if weeks < 8:
            return ("This week", "Last week")[weeks] if weeks < 2 else f"{weeks} weeks ago"
        moons = weeks // 4
    return ("This moon", "Last moon")[moons] if moons < 2 else f"{moons} moons ago"


class TerritoryWindow:
    def __init__(self, game, on_change=lambda: None, *, period="daytime", companions=(), invite=None):
        from scripts.cat.cats import Cat

        self.game, self.clan, self.owner = game, game.clan, Cat
        self.player, self.runtime = self.clan.your_cat, game._wilder_worlds_runtime
        self.residence = self.player_residence()
        self.on_change = on_change
        self.mode, self.page, self.site_id, self.actor_id = "map", 0, None, None
        self.detail_tab = "location"
        self.period = period
        self.companions = list(companions)
        self.invite = invite
        if invite:
            self.mode = "whisper"
        self.actor_id = self.player.ID if self.player is not None else None
        self.map_page = 0
        self.habitat = None
        self.query, self.notice = "", ""
        self.keyboard_choice = None
        self.open_window()

    def open_window(self, *, search_focused=False):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow

        self.widgets, self.actions = [], {}
        self.window = GameWindow(ui_scale(pygame.Rect(6, 6, 788, 675)))
        self.draw()
        if search_focused and self.search is not None and self.window.alive():
            MANAGER.set_focus_set(self.search.get_focus_set())

    def player_residence(self):
        if self.player is not None:
            return (
                self.player.dead,
                self.player.status.group,
                self.player.status.group_ID,
            )
        return None

    def is_current(self):
        return (
            self.game.clan is self.clan
            and self.clan.your_cat is self.player
            and self.game._wilder_worlds_runtime is self.runtime
            and self.player_residence() == self.residence
        )

    def provider(self, name):
        return self.game._wilder_worlds_runtime.get("beyond-the-borders." + name)

    def close(self):
        if self.window.alive():
            self.window.kill()

    def button(self, rect, label, action, enabled=True, *, style=None, tooltip=None):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale
        from scripts.ui.elements.surface_image_button import UISurfaceImageButton
        from scripts.ui.generate_button import get_button_dict, ButtonStyles

        style = style or ButtonStyles.SQUOVAL
        images = dict(get_button_dict(style, rect[2:]))
        images["selected"] = images["hovered"]
        widget = UISurfaceImageButton(
            ui_scale(pygame.Rect(rect)),
            label,
            images,
            manager=MANAGER,
            container=self.window,
            object_id=f"@buttonstyles_{style.value}",
            tool_tip_text=tooltip,
            # Page changes belong to this window, including when another screen
            # wrapper handles the posted button event before the territory view.
            command=(lambda: self.activate(action)) if action[0] == "page" else None,
        )
        if not enabled:
            widget.disable()
        self.widgets.append(widget)
        self.actions[widget] = action
        return widget

    def named_button(self, rect, text, action, enabled=True):
        from scripts.events_module.text_adjust import shorten_text_to_fit

        label = shorten_text_to_fit(
            text, rect[2] - 20, font_size=16, font_type="clangen"
        )
        self.button(
            rect,
            label,
            action,
            enabled,
            tooltip=escape(text) if label != text else None,
        )

    def text(self, rect, value, *, centered=False, bold=False):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
        from scripts.ui.scale import ui_scale

        text = escape(value).replace("\n", "<br>")
        if bold:
            text = "<b>" + text + "</b>"
        widget = UITextBoxTweaked(
            text,
            ui_scale(pygame.Rect(rect)),
            manager=MANAGER,
            container=self.window,
            object_id="#text_box_30_horizcenter"
            if centered
            else "#text_box_30_horizleft",
        )
        self.widgets.append(widget)
        return widget

    def pagination(self, y, pages):
        from scripts.ui.generate_button import ButtonStyles
        from scripts.ui.icon import Icon

        self.button(
            (310, y, 34, 34),
            Icon.ARROW_LEFT,
            ("page", -1),
            self.page > 0,
            style=ButtonStyles.ICON,
            tooltip="Previous page",
        )
        self.text((350, y, 100, 34), f"{self.page + 1} / {pages}", centered=True)
        self.button(
            (456, y, 34, 34),
            Icon.ARROW_RIGHT,
            ("page", 1),
            self.page + 1 < pages,
            style=ButtonStyles.ICON,
            tooltip="Next page",
        )

    def actors(self, *, exact=False):
        from integration.core_features.roster_search import matches

        available = self.provider("territory-available")
        clock = Calendar.load(self.clan.age, self.clan._ww_weekly_clock)
        return sorted(
            (
                cat
                for cat in self.owner.all_cats_list
                if available(cat)
                and not surveys.permission(self.owner, self.game, cat, self.period)
                and not surveys.spent(self.snapshot, cat, clock, self.period, self.game)
                and matches(cat, self.query, exact=exact)
            ),
            key=lambda cat: (str(cat.name).casefold(), cat.ID),
        )

    def draw_actor_choices(self):
        for widget in self.actor_widgets:
            self.actions.pop(widget, None)
            self.widgets.remove(widget)
            widget.kill()
        first = len(self.widgets)
        actors = self.actors()
        pages = max(1, ceil(len(actors) / 5))
        self.page = max(0, min(self.page, pages - 1))
        for n, cat in enumerate(actors[self.page * 5 : self.page * 5 + 5]):
            self.named_button(
                (30, 135 + n * 52, 680, 40),
                f"{cat.name} [{cat.ID}] - {rank(cat)}",
                ("actor", cat.ID),
            )
        if not actors:
            self.text((30, 150, 680, 90), "No available cats match this search.")
        self.pagination(440, pages)
        self.actor_widgets = self.widgets[first:]

    def secret_option(self):
        outing = optional_callback(self.game, "weekly.territory.secret")
        return outing if outing and outing(self.owner, self.game) else None

    def draw_secret(self, site, outing):
        reason = outing(self.owner, self.game, site, self.period)
        self.button((20, 382, 215, 34), "Invite friends", ("friends",), not reason)
        self.text((245, 382, 490, 38), self.party_label(), bold=True)
        for i, (period, label) in enumerate(zip(surveys.PERIODS, ("Dawn", "Day", "Dusk", "Night"))):
            self.button((20 + 179 * i, 423, 168, 34), label, ("period", period), period != self.period)
        for i, (action, label) in enumerate((("explore", "Explore quietly"), ("patrol", "Patrol together" if self.companions else "Patrol alone"))):
            self.button((20 + 360 * i, 468, 345, 35), label, ("sneak", action), not reason,
                        tooltip="Leave now. A patrol earns more experience but is easier to spot.")
        self.notice = reason or self.notice or (
            "You’ll ask before leaving. If anyone refuses, you’ll stay in camp."
            if self.companions else "One outing a week. Get caught and you can’t sneak out next week."
        )

    def party_label(self):
        if not self.companions:
            return "Going alone"
        return "With " + " and ".join(str(self.owner.all_cats[key].name) for key in self.companions
                                       if key in self.owner.all_cats)

    def refresh_companions(self):
        friends = optional_callback(self.game, "weekly.territory.friends")
        options = friends(self.owner, self.game, self.period)
        free = {cat.ID for cat, _ in options}
        self.companions = [key for key in self.companions if key in free]
        return options

    def draw_friends(self):
        options = self.refresh_companions()
        self.text((22, 53, 711, 38), "Who can keep a secret?", centered=True, bold=True)
        self.text((30, 99, 700, 84),
                  "Choose up to two close friends or siblings who are free at this time. "
                  "Only kits and apprentices can come. Someone who disapproves might tell an adult.")
        self.text((20, 176, 710, 44), self.party_label(), centered=True, bold=True)
        pages = max(1, ceil(len(options) / 10))
        self.page = min(self.page, pages - 1)
        if not options:
            self.text((30, 254, 700, 70), "No close friends or siblings are free to sneak out with you just now.", centered=True)
        for i, (cat, sibling) in enumerate(options[self.page * 10:self.page * 10 + 10]):
            selected = cat.ID in self.companions
            label = ("Remove " if selected else "") + str(cat.name) + (" (sibling)" if sibling else "")
            self.named_button((20 + i % 2 * 360, 224 + i // 2 * 41, 345, 34), label,
                              ("friend", cat.ID), selected or len(self.companions) < 2)
        if pages > 1:
            self.pagination(435, pages)
        self.button((176, 490, 180, 35), "Go alone", ("alone",), bool(self.companions))
        self.button((387, 490, 180, 35), "Done", ("back",))

    def draw_whisper(self):
        pending = optional_callback(self.game, "weekly.territory.invitation")
        if not pending or pending(self.owner, self.game) != self.invite:
            self.text((25, 130, 710, 70), "That invitation is no longer open.", centered=True)
            return
        sender = self.owner.all_cats[self.invite["sender"]]
        self.text((25, 73, 710, 45), f"{sender.name} wants to sneak out", centered=True, bold=True)
        self.text((50, 154, 665, 124), self.invite["words"])
        self.text((50, 295, 665, 94), "Choose a trail together or stay in camp. "
                  "If you tell an adult, your friend will be watched and may trust you less.")
        for i, (key, label) in enumerate((("join", "Choose a trail"), ("decline", "Stay in camp"), ("tell", "Tell an adult"))):
            self.button((25 + i * 241, 415, 225, 36), label, ("whisper", key))

    def draw(self):
        from scripts.game_structure.game.settings import game_setting_get

        if not self.is_current():
            self.close()
            return
        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions = [], {}
        self.search = None
        self.actor_widgets = []
        self.text(
            (30, 5, 708, 34),
            "Territory overview" if self.mode == "overview" else "Territory",
            centered=True,
            bold=True,
        )
        try:
            self.snapshot = self.provider("territory-read")()
        except ValueError as error:
            self.text(
                (20, 45, 710, 200), "Territory records need review.\n" + str(error)
            )
            self.button((290, 560, 160, 35), "Close", ("close",))
            self.focus_action(self.keyboard_choice)
            return
        if self.mode in ("friends", "whisper"):
            if self.mode == "friends":
                self.draw_friends()
            else:
                self.draw_whisper()
            self.footer(game_setting_get("keybinds"))
            return
        if self.mode == "result":
            # Survey results can contain a whole habitat's prey and herb lists.
            self.text((20, 55, 710, 495), self.notice + "\n\n")
            self.footer(game_setting_get("keybinds"))
            return
        if self.mode == "map":
            scope = self.snapshot.get("residence_scope") or {}
            outside = scope.get("kind") == "outside"
            place = None
            if outside:
                from wilder_worlds_core.outsider_regions import location

                place = location(self.player)
            sites = [
                site
                for site in self.snapshot["sites"].values()
                if site["discovered"]
                and site["category"] not in (*REALM_SITES, "meeting")
            ]
            from scripts.clan_resources.herb.herb import HERBS
            from wilder_worlds_core.field_conditions import LEVELS
            from .territory_details import resources

            habitats = sorted({site["category"] for site in sites})
            if self.habitat not in habitats:
                self.habitat = None
            choices = [None, *habitats]
            columns = min(6, ceil(len(choices) / 2) if len(choices) > 6 else len(choices))
            width = 740 // columns
            for index, key in enumerate(choices):
                row, col = divmod(index, columns)
                label = key.replace("_", " ").title() if key else "All habitats"
                self.named_button((14 + col * width, 43 + row * 34, width - 3, 31),
                                  label, ("habitat", key), self.habitat != key)
            if self.habitat:
                sites = [site for site in sites if site["category"] == self.habitat]
            header = 48 + 34 * ceil(len(choices) / columns)
            self.text((15, 5, 170, 32), self.clan.current_season.capitalize(), bold=True)
            if (scope.get("kind", "home") == "home" and str(self.clan.biome).casefold() == "plains"
                    and self.clan.camp_bg == "camp6"):
                self.text((505, 5, 222, 32), "Plains • City camp", centered=True)
            prompt = ""
            outing = self.secret_option()
            if outing:
                blocks = [outing(self.owner, self.game, period=period) for period in surveys.PERIODS]
                if all(blocks):
                    prompt = blocks[0] if len(set(blocks)) == 1 else "There’s no free time to slip out today."
                else:
                    prompt = (f"{self.party_label()} • Choose a familiar trail." if self.companions
                              else "Choose a familiar trail and a free time to sneak out of camp.")
            if place:
                prompt = f"You are in {place[0]}, near {place[1]}."
            if not sites:
                prompt = "You haven’t mapped any places here yet."
            if prompt:
                self.text((15, header, 740, 30), prompt, centered=True)
                header += 36
            per_page = max(1, (516 - header - 32) // 33)
            pages = max(1, ceil(len(sites) / per_page))
            self.page = max(0, min(self.page, pages - 1))
            headings = ((12, 187, "Location"), (200, 101, "Region" if outside else "Habitat"),
                        (301, 88, "Prey"), (389, 88, "Herbs"), (477, 102, "Predators"),
                        (579, 126, "Last visit"), (705, 55, "Visits"))
            for x, width, title in headings:
                self.text((x, header, width, 31), title, bold=True, centered=True)
            offset = self.page * per_page
            clock = Calendar.load(self.clan.age, self.clan._ww_weekly_clock)
            for n, site in enumerate(sites[offset:offset + per_page]):
                y = header + 32 + n * 33
                name = site["name"]
                if site["category"] == "border" and not outside:
                    name = name.replace(" border - ", " - ").replace(" border – ", " - ")
                self.named_button((12, y, 187, 30), name, ("site", site["id"]))
                habitat = site.get("region") or site["category"].replace("_", " ").title()
                restriction = flood_routes.restriction(self.game, self.snapshot, site) if site["available"] else None
                levels = resources(self.clan, self.snapshot, site, HERBS)["levels"]
                labels = [LEVELS[level] if level is not None else "-" for level in levels]
                cells = (habitat, *labels, visit_label(site, clock, restriction, place), str(len(site["visits"])))
                for (x, width, _), value in zip(headings[1:], cells):
                    self.text((x, y, width, 32), value, centered=True)
            if pages > 1:
                self.pagination(516, pages)
            else:
                self.text((15, 521, 740, 32), "Choose a location and open Resources for seasonal signs and likely catches.", centered=True)
            scope = self.snapshot.get("residence_scope")
            if not self.player.dead and (
                scope is None or scope.get("kind") == "foreign"
            ):
                self.button((390, 575, 220, 35), "Territory overview", ("overview",))
        elif self.mode == "overview":
            from .territory_overview import draw as draw_overview

            try:
                draw_overview(self, self.provider("territory-overview")())
            except (ValueError, OSError):
                self.text((30, 100, 680, 140), "The territory overview is unavailable.")
        elif self.mode == "actors":
            import pygame, pygame_gui
            from scripts.game_structure import image_cache
            from scripts.game_structure.screen_settings import MANAGER
            from scripts.ui.scale import ui_scale

            self.text(
                (20, 45, 710, 38),
                "Choose an available cat from this residence. Selecting a cat spends no activity.",
            )
            search_frame = pygame_gui.elements.UIImage(
                ui_scale(pygame.Rect(30, 90, 138, 34)),
                image_cache.load_image("resources/images/search_bar.png"),
                manager=MANAGER,
                container=self.window,
                object_id="#search_bar",
            )
            self.search = pygame_gui.elements.UITextEntryLine(
                ui_scale(pygame.Rect(39, 94, 122, 27)),
                manager=MANAGER,
                container=self.window,
                object_id="#search_entry_box",
                placeholder_text="general.name_search",
                initial_text=self.query,
            )
            self.search.set_tooltip(
                "Search by name or ID. Enter selects one exact match."
            )
            self.widgets.extend((search_frame, self.search))
            self.draw_actor_choices()
        else:
            site = self.snapshot["sites"].get(self.site_id)
            if site is None or not site["discovered"]:
                self.mode, self.page = "map", self.map_page
                self.draw()
                return
            closure = flood_routes.restriction(self.game, self.snapshot, site)
            wait = closure and (
                closure == flood_routes.HIGH
                or self.player is None
                or self.player.dead
                or self.player.moons < 6
                or rank(self.player).endswith("apprentice")
            )
            if not closure and site["category"] not in ("camp", "moonplace"):
                outing = self.secret_option()
                if outing:
                    self.draw_location(site)
                    self.draw_secret(site, outing)
                    self.footer(game_setting_get("keybinds"))
                    return
            if not SURVEYS_ENABLED:
                wait = bool(closure)
            read_only = not SURVEYS_ENABLED and not closure and site["category"] not in ("water", "moonplace")
            self.draw_location(site, closure=closure, wait=wait, read_only=read_only)
            if read_only:
                self.footer(game_setting_get("keybinds"))
                return
            if wait:
                self.notice = (
                    "The path is closed until the water falls."
                    if closure == flood_routes.HIGH
                    else "Leave this check to the patrols. The path should be clear next week."
                )
                self.footer(game_setting_get("keybinds"))
                return
            actor = self.owner.all_cats.get(self.actor_id)
            self.text(
                (20, 380, 710, 40),
                "Selected cat: " + (str(actor.name) if actor else "None"),
            )
            self.button((20, 425, 170, 35), "Choose cat", ("actors",))
            for n, (period, label) in enumerate(
                zip(surveys.PERIODS, ("Dawn", "Day", "Dusk", "Night"))
            ):
                self.button(
                    (200 + n * 133, 425, 125, 35),
                    label,
                    ("period", period),
                    self.period != period,
                    tooltip="Choose a free time. Browsing spends nothing; an action uses this time slot.",
                )
            clock = Calendar.load(self.clan.age, self.clan._ww_weekly_clock)
            reason = (
                (
                    surveys.permission(self.owner, self.game, actor, self.period)
                    or surveys.spent(
                        self.snapshot, actor, clock, self.period, self.game
                    )
                )
                if actor
                else "Choose an available adult cat."
            )
            ready = bool(
                actor and self.provider("territory-available")(actor) and not reason
            )
            if reason and not self.notice:
                self.notice = reason
            names = [("Observe", "observe")]
            outside = (self.snapshot.get("residence_scope") or {}).get("kind") == "outside"
            remote = False
            if outside and actor:
                from wilder_worlds_core.outsider_regions import location, travel_error

                place = location(actor)
                remote = bool(place and site.get("region") and site["region"] != place[0])
                if remote:
                    if travel_reason := travel_error(actor, clock.moon, site["region"]):
                        self.notice = travel_reason
            if outside and site_fits(site, "hunting"):
                names.append(("Hunt", "hunt"))
            if site["category"] == "water" or (
                outside and site.get("region") == "Farm" and site_fits(site, "med")
            ):
                names.append(("Forage", "forage"))
            if site["category"] == "moonplace":
                names = [("Visit ancestors", "commune")]
            unknown = any(
                not row["discovered"]
                and row["available"]
                and not row.get("quest")
                and row["category"] not in (*REALM_SITES, "meeting", "realm")
                for row in self.snapshot["sites"].values()
            )
            clue = surveys.clue_for(self.snapshot, clock.tick, actor.ID, site["id"]) if actor else None
            names.append(("Follow the trail" if clue else "Scout new routes", "scout"))
            if remote:
                names = [("Travel to " + site["region"], "travel")]
            elif outside and actor and site.get("region") == "City":
                from wilder_worlds_core.outsider_factions import ACTIONS, claim, faction_for, grievance, rivalry

                faction = claim(self.clan, site["id"])
                if faction:
                    belonging = faction_for(self.clan, actor)
                    actions = ["meet_faction"]
                    if record := grievance(actor, faction):
                        actions = [
                            "confront_faction" if record["stage"] == "fresh" else "revenge_faction",
                            "forgive_faction",
                        ]
                    if belonging is faction:
                        actions.append("leave_faction")
                    elif belonging is None:
                        actions.append("join_faction")
                    else:
                        state = rivalry(belonging, faction)
                        if clock.tick >= state["truce_until"]:
                            actions.append("raid_faction")
                        if state["war"]:
                            names = [(label, key) for label, key in names if key != "scout"]
                            actions.append("peace_faction")
                    names.extend((ACTIONS[key], key) for key in actions)
            if site["category"] == "clan_contact":
                from wilder_worlds_core.outsider_reputation import ACTIONS, approval

                names = [(label, action) for action, label in ACTIONS.items()]
                if actor and approval(actor, site["contact_clan"]):
                    names[-1] = ("Join Clan", "join_clan")
            if closure:
                names = [(closure, "observe")] if closure == flood_routes.CHECK else []
            if not SURVEYS_ENABLED:
                names = [(label, key) for label, key in names if key not in ("observe", "scout")]
            step, width = (145, 137) if len(names) > 4 else (180, 165) if len(names) > 3 else (235, 215)
            if len(names) > 5:
                step, width = 120, 112
            for n, (label, action) in enumerate(names):
                enabled = (
                    ready
                    and site["available"]
                    and self.provider("territory-action-available")(
                        actor, action, period=self.period
                    )
                )
                if action == "scout":
                    enabled = (
                        enabled
                        and unknown
                        and self.snapshot.get("last_scout") != clock.moon
                    )
                if action == "commune":
                    enabled = enabled and rank(actor) in (
                        "leader",
                        "medicine cat",
                        "medicine cat apprentice",
                    )
                self.button(
                    (20 + n * step, 470, width, 35),
                    label,
                    ("act", action),
                    enabled,
                    tooltip=("Return along the trail this cat noticed here to discover where it leads." if clue else
                             "One scouting trip per moon; observe a location first to look for a trail.")
                    if action == "scout"
                    else "Records current habitat and conditions; prepares this route for later field patrols this week."
                    if action == "observe"
                    else "Hunt local prey and bring your catch back to your current residence."
                    if action == "hunt"
                    else "Move to this region. You can travel between regions once per moon."
                    if action == "travel"
                    else None,
                )
        self.footer(game_setting_get("keybinds"))

    def footer(self, keybinds):
        if self.mode == "friends":
            self.focus_action(self.keyboard_choice)
            return
        if self.mode != "result":
            self.draw_notice()
        self.button((180, 575, 170, 35), "Back" if self.mode != "map" else "Close", ("back",))
        if self.mode != "map":
            self.button((390, 575, 170, 35), "Close", ("close",))
        if self.mode == "map" and not keybinds:
            self.text((10, 625, 750, 32), "Barren  •  Little  •  Moderate  •  High  •  Abundant       A dash means it doesn’t apply.", centered=True)
        if keybinds:
            self.text(
                (20, 620, 710, 35),
                "Tab or arrows to move. Enter to choose.",
                centered=True,
            )
        self.focus_action(self.keyboard_choice)

    def draw_notice(self):
        # The location list uses the notice area for its page controls.
        if self.mode == "map":
            return
        self.text(
            (
                20,
                515 if self.mode == "visit" else 495,
                710,
                50 if self.mode == "visit" else 70,
            ),
            "North is at the top. Territory sizes are not to scale.\n"
            "Your Clan is shown in bold."
            if self.mode == "overview"
            else "" if self.long_visit_report() else self.notice,
        )

    def long_visit_report(self):
        return self.mode == "visit" and len(self.notice) > 200

    def draw_location(self, site, *, closure=None, wait=False, read_only=False):
        from .territory_details import read, resource_text, survey_text

        self.text((20, 45, 710, 36), site["name"], bold=True)
        for n, (key, label) in enumerate(
            (
                ("location", "Location"),
                ("resources", "Resources"),
                ("notes", "Survey notes"),
            )
        ):
            self.button(
                (20 + n * 235, 88, 220, 32),
                label,
                ("detail", key),
                self.detail_tab != key,
            )
        try:
            details = read(self.owner, self.game, self.snapshot, site)
            if closure:
                details["access"] = (
                    "The path is underwater. Try another route."
                    if closure == flood_routes.HIGH
                    else "The water has fallen, but the patrols are waiting for firmer ground."
                    if wait
                    else "Check the bank to reopen the path now or wait a week."
                )
                details["description"] = (
                    "Broken branches spin past where the trail used to be."
                    if closure == flood_routes.HIGH
                    else "The mud is still soft where the water reached the roots."
                )
                details["weather"] = (
                    "The patrols are keeping away from the water."
                    if wait
                    else "Watch the bank for loose stones."
                )
        except ValueError as error:
            self.text(
                (20, 135, 710, 210), "Location details need review.\n" + str(error)
            )
            return
        caption = None
        width, height = (315, 356) if read_only else (275, 210)
        if details["art"]:
            import pygame, pygame_gui
            from scripts.game_structure import image_cache
            from scripts.game_structure.game.settings import game_setting_get
            from scripts.game_structure.screen_settings import MANAGER
            from scripts.ui.scale import ui_scale

            path = (
                details["art"].replace("_light.png", "_dark.png")
                if game_setting_get("dark mode")
                else details["art"]
            )
            try:
                art = image_cache.load_image(path).convert_alpha()
                frame = ui_scale(pygame.Rect(20, 135, width, height))
                ratio = min(
                    frame.width / art.get_width(), frame.height / art.get_height()
                )
                size = (
                    max(1, round(art.get_width() * ratio)),
                    max(1, round(art.get_height() * ratio)),
                )
                frame = pygame.Rect(
                    frame.centerx - size[0] // 2, frame.centery - size[1] // 2, *size
                )
                widget = pygame_gui.elements.UIImage(
                    frame,
                    pygame.transform.scale(art, size),
                    manager=MANAGER,
                    container=self.window,
                )
                self.widgets.append(widget)
                caption = (
                    details["biome"].title()
                    + " · "
                    + details["season"]
                )
            except (OSError, pygame.error):
                pass
        if caption:
            self.text((20, 130 + height, width, 38), caption)
        if self.detail_tab == "resources":
            text = resource_text(details)
            if (
                self.snapshot.get("residence_scope", {}).get("group_type")
                == "household"
            ):
                text += "\n\nHouseholds do not gather or store herbs."
        elif self.detail_tab == "notes":
            visits = details["notes"]
            text = (
                survey_text(details) + "\n\n" + str(len(visits)) + " recorded visits."
            )
            if visits:
                last = visits[-1]
                text += (
                    "\nLast activity: "
                    + ("bank check" if last.get("bank_check") else last["action"].replace("_", " "))
                    + ", moon "
                    + str(last["moon"])
                )
                if "week" in last:
                    text += ", week " + str(last["week"] + 1)
            clock = Calendar.load(self.clan.age, self.clan._ww_weekly_clock)
            survey = surveys.latest(self.snapshot, clock.tick, site["id"])
            if survey is not None:
                text += (
                    "\n\nSurveyed at "
                    + survey["period"].replace("daytime", "day")
                    + ". Up to +5 chance for later hunting, border and herb patrols here this week; does not stack."
                )
            clue = surveys.clue_for(self.snapshot, clock.tick, self.player.ID, site["id"])
            if clue:
                text += "\n\nYou noticed " + surveys.clue_text(self.snapshot, clue) + ". Return here to follow the trail."
        else:
            origin = site.get("discovery_source") or site.get("source") or "exploration"
            origin = {
                "territory scouting": "scouting",
                "current native residence": "familiar paths",
                "Wilder Worlds generated residence ecology v1": "local exploration",
            }.get(origin, origin)
            text = (
                details["owner"]
                + " | "
                + details["biome"].title()
                + "\n"
                + details["access"]
                + "\n\n"
                + details["description"]
                + "\n\n"
                + details["weather"]
                + "\n\nKnown through "
                + origin
                + ".\n\n"
                + details["seasonal_note"]
            )
        if not read_only and self.long_visit_report():
            text = self.notice + "\n\n" + text
        x = 35 + width if caption else 30
        self.text((x, 130, 730 - x, 385 if read_only else 245), text)

    def keyboard_controls(self):
        controls = {
            action: widget
            for widget, action in self.actions.items()
            if widget.is_enabled and widget.visible
        }
        if self.search is not None:
            controls[("search",)] = self.search
        return controls

    def focus_action(self, action):
        from scripts.game_structure.game.settings import game_setting_get
        from scripts.game_structure.screen_settings import MANAGER

        controls = self.keyboard_controls()
        previous = controls.get(self.keyboard_choice)
        if previous is not None and previous is not self.search:
            previous.unselect()
        control = controls.get(action) if game_setting_get("keybinds") else None
        self.keyboard_choice = action if control is not None else None
        if control is not None:
            MANAGER.set_focus_set(control.get_focus_set())
            if control is not self.search:
                control.select()

    def handle_key(self, event):
        import pygame
        from scripts.game_structure.game.settings import game_setting_get

        if event.key == pygame.K_ESCAPE:
            return self.activate(("back",), keyboard=True)
        modifiers = getattr(event, "mod", 0)
        if not game_setting_get("keybinds") or modifiers & (
            pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_GUI
        ):
            return False
        search_focused = self.search is not None and self.search.is_focused
        if search_focused and event.key != pygame.K_TAB:
            return False
        controls = self.keyboard_controls()
        if not controls:
            return False
        focused = ("search",) if search_focused else self.keyboard_choice
        if event.key in (
            pygame.K_TAB,
            pygame.K_UP,
            pygame.K_DOWN,
            pygame.K_LEFT,
            pygame.K_RIGHT,
        ):

            def position(action):
                rect = controls[action].get_abs_rect()
                return rect.y, rect.x

            order = sorted(controls, key=position)
            backwards = event.key in (pygame.K_UP, pygame.K_LEFT) or (
                event.key == pygame.K_TAB and modifiers & pygame.KMOD_SHIFT
            )
            if focused in order:
                index = (order.index(focused) + (-1 if backwards else 1)) % len(order)
            else:
                index = -1 if backwards else 0
            self.focus_action(order[index])
            return True
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and focused in controls:
            return self.activate(focused, keyboard=True)
        return False

    def handle(self, event):
        import pygame
        import pygame_gui

        if not self.is_current():
            self.close()
            return False
        if (
            event.type == pygame_gui.UI_TEXT_ENTRY_CHANGED
            and event.ui_element is self.search
        ):
            self.query, self.page = self.search.get_text(), 0
            self.draw_actor_choices()
            return True
        if (
            event.type == pygame_gui.UI_TEXT_ENTRY_FINISHED
            and event.ui_element is self.search
        ):
            self.query = self.search.get_text()
            candidates = self.actors(exact=True)
            if len(candidates) == 1:
                return self.activate(("actor", candidates[0].ID), keyboard=True)
            return True
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.focus_action(None)
        if event.type == pygame.KEYDOWN:
            return self.handle_key(event)
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            action = self.actions.get(event.ui_element)
            if action is not None and event.ui_element.is_enabled:
                if action[0] == "page":
                    # The button command handles the completed click once.
                    return True
                return self.activate(action)
        return False

    def activate(self, action, *, keyboard=False):
        self.focus_action(None)
        focus = None
        kind = action[0]
        if kind == "close" or kind == "back" and self.mode == "map":
            self.close()
            return True
        if kind == "back":
            if self.mode == "friends":
                self.mode, self.notice, self.page = "visit", "", self.map_page
                focus = ("friends",)
            elif self.mode == "result":
                self.mode, self.notice = ("visit" if self.site_id else "map"), ""
                focus = ("actors",)
            elif self.mode == "overview":
                self.mode, self.page = "map", self.map_page
                focus = ("overview",)
            elif self.mode == "actors":
                self.mode, self.page = "visit", 0
                focus = ("actors",)
            else:
                self.mode, self.page = "map", self.map_page
                focus = ("site", self.site_id)
        elif kind == "habitat":
            self.habitat, self.page = action[1], 0
            focus = ("habitat", None) if self.habitat else None
        elif kind == "page":
            self.page += action[1]
            if self.mode == "actors":
                self.draw_actor_choices()
                if keyboard:
                    self.focus_action(
                        action if action in self.keyboard_controls() else ("search",)
                    )
                return True
            focus = action
        elif kind == "site":
            self.map_page = self.page
            self.site_id, self.mode, self.page, self.notice = action[1], "visit", 0, ""
            self.detail_tab = "location"
            focus = ("actors",)
        elif kind == "detail":
            self.detail_tab = action[1]
            self.notice = ""
            focus = next(
                (
                    ("detail", key)
                    for key in ("location", "resources", "notes")
                    if key != self.detail_tab
                ),
                None,
            )
        elif kind == "friends":
            self.mode, self.notice, self.page = "friends", "", 0
        elif kind == "friend":
            if action[1] in self.companions:
                self.companions.remove(action[1])
            elif len(self.companions) < 2:
                self.companions.append(action[1])
            focus = action
        elif kind == "alone":
            self.companions.clear()
        elif kind == "whisper":
            try:
                if action[1] == "join":
                    if self.invite != optional_callback(self.game, "weekly.territory.invitation")(self.owner, self.game):
                        raise ValueError("That invitation is no longer open.")
                    self.period = self.invite["period"]
                    self.companions = [self.invite["sender"]]
                    self.mode, self.notice = "map", ""
                else:
                    reply = optional_callback(self.game, "weekly.territory.reply")
                    self.notice = reply(self.owner, self.game, self.invite, action[1] == "tell")
                    self.mode = "result"
                    self.on_change()
            except ValueError as error:
                self.notice = str(error)
        elif kind == "period":
            self.period, self.notice = action[1], ""
            if self.companions:
                self.companions.clear()
                self.notice = "You changed the time. Invite your companions again before you leave."
            focus = ("sneak", "explore") if ("sneak", "explore") in self.actions.values() else ("actors",)
        elif kind == "overview":
            self.map_page, self.mode, self.page = self.page, "overview", 0
            focus = ("back",)
        elif kind == "actors":
            self.mode, self.page = "actors", 0
            focus = ("search",)
        elif kind == "actor":
            self.actor_id, self.mode, self.notice = action[1], "visit", ""
            focus = ("actors",)
        elif kind == "sneak":
            if not self.is_current():
                self.close()
                return True
            try:
                outing = self.secret_option()
                state = self.provider("territory-read")()
                site = state["sites"].get(self.site_id)
                if (not outing or not site or state != self.snapshot
                        or flood_routes.restriction(self.game, state, site)):
                    raise ValueError("The route has changed. Check the map before leaving.")
                self.notice = outing(self.owner, self.game, site, self.period, action[1], self.companions)
                self.mode = "result"
                focus = ("back",)
                self.on_change()
            except ValueError as error:
                self.notice = str(error)
                if self.companions:
                    self.refresh_companions()
                    self.on_change()
        elif kind == "act":
            if not SURVEYS_ENABLED and action[1] in ("observe", "scout"):
                return
            try:
                if action[1] == "join_clan":
                    from wilder_worlds_core.outsider_reputation import join

                    self.notice = join(self.player, self.snapshot["sites"][self.site_id]["contact_clan"],
                                       self.owner, self.game, self.period)
                    self.on_change()
                    self.close()
                    return True
                ok, self.notice = self.provider("territory-action")(
                    self.snapshot,
                    self.site_id,
                    self.owner.all_cats.get(self.actor_id),
                    action[1],
                    period=self.period,
                )
                if ok:
                    self.on_change()
                    if action[1] in ("observe", "scout"):
                        self.mode = "result"
                        focus = ("back",)
                    if action[1] in ("observe", "scout") and "interwoven-fates" in self.runtime.selected:
                        from expansions.interwoven_fates import private_sightings

                        if private_sightings.pending(self.game, self.owner):
                            self.private_sighting = True
                            return True
            except ValueError as error:
                self.notice = str(error)
        if keyboard:
            self.keyboard_choice = focus
        self.draw()
        return True


def open_from_hub(screen, *, period="daytime", companions=(), invite=None):
    from scripts.game_structure import game
    from scripts.screens.enums import GameScreen

    player = game.clan.your_cat
    game._ww_territory_map_request = (
        game.clan,
        player,
        game._wilder_worlds_runtime,
        player.dead,
        player.status.group,
        player.status.group_ID,
        dict(period=period, companions=tuple(companions), invite=invite),
    )
    screen.change_screen(GameScreen.CAMP)


def install_camp(screen_class):
    if screen_class.__dict__.get("_ww_territory_installed", False):
        return
    from scripts.game_structure import game

    def close(screen):
        for name in ("_ww_territory_window", "_ww_territory_button"):
            value = getattr(screen, name, None)
            if value is not None:
                value.close() if name.endswith("window") else value.kill()
                setattr(screen, name, None)

    original_enter, original_handle, original_exit = (
        screen_class.screen_switches,
        screen_class.handle_event,
        screen_class.exit_screen,
    )

    @wraps(original_enter)
    def enter(screen, *args, **kwargs):
        close(screen)
        result = original_enter(screen, *args, **kwargs)
        from wilder_worlds_core.camp_spacing import shortcut_rects

        rect = shortcut_rects(game).get("territory")
        if rect is not None:
            import pygame
            from scripts.ui.scale import ui_scale
            from scripts.ui.elements.surface_image_button import UISurfaceImageButton
            from scripts.ui.generate_button import ButtonStyles, get_button_dict

            screen._ww_territory_button = UISurfaceImageButton(
                ui_scale(pygame.Rect(rect)),
                "Territory",
                get_button_dict(ButtonStyles.SQUOVAL, (155, 28)),
                object_id="@buttonstyles_squoval",
            )
        request = game.__dict__.pop("_ww_territory_map_request", None)
        player = game.clan.your_cat
        if isinstance(request, tuple) and request[:-1] == (
            game.clan,
            player,
            game._wilder_worlds_runtime,
            player.dead,
            player.status.group,
            player.status.group_ID,
        ):
            screen._ww_territory_window = TerritoryWindow(
                game, on_change=screen.save_button.reset_save, **request[-1]
            )
        return result

    @wraps(original_handle)
    def handle(screen, event):
        import pygame_gui

        open_map = getattr(screen, "_ww_territory_window", None)
        if open_map is not None:
            if open_map.window.alive():
                open_map.handle(event)
                if getattr(open_map, "private_sighting", False):
                    from expansions.interwoven_fates import private_sightings

                    open_map.close()
                    screen._ww_territory_window = None
                    private_sightings.refresh(screen, game, force=True)
                return
            screen._ww_territory_window = None
        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and event.ui_element is getattr(screen, "_ww_territory_button", None)
        ):
            from wilder_worlds_core.territory_hub import open_window

            open_window(screen, game)
            return
        return original_handle(screen, event)

    @wraps(original_exit)
    def exit_screen(screen, *args, **kwargs):
        close(screen)
        return original_exit(screen, *args, **kwargs)

    original_prepare = getattr(screen_class, "display_change_prepare_rebuild", None)
    original_rebuild = getattr(screen_class, "display_change_rebuild", None)

    def prepare_rebuild(screen, state):
        if original_prepare is not None:
            original_prepare(screen, state)
        view = getattr(screen, "_ww_territory_window", None)
        if view is not None and view.window.alive() and view.is_current():
            search_focused = view.search is not None and view.search.is_focused
            state["ww_territory_window"] = view, search_focused

    def rebuild(screen, state):
        if original_rebuild is None:
            screen.screen_switches()
        else:
            original_rebuild(screen, state)
        saved = state.pop("ww_territory_window", None)
        if saved is not None and screen._ww_territory_button is not None:
            view, search_focused = saved
            if view.is_current():
                view.on_change = screen.save_button.reset_save
                view.open_window(search_focused=search_focused)
                screen._ww_territory_window = view

    (
        screen_class.screen_switches,
        screen_class.handle_event,
        screen_class.exit_screen,
    ) = enter, handle, exit_screen
    screen_class.display_change_prepare_rebuild = prepare_rebuild
    screen_class.display_change_rebuild = rebuild
    screen_class._ww_territory_installed = True

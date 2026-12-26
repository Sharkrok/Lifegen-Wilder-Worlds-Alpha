from functools import wraps
from html import escape
import json

from . import medicine_knowledge as medicine
from . import medicine_den_work as work
from .herb_habitats import rarities
from . import feature_ui as ui


def button(rect, label, *, container=None, enabled=True):
    import pygame
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.generate_button import ButtonStyles, get_button_dict
    from scripts.ui.scale import ui_scale

    widget = UISurfaceImageButton(
        ui_scale(pygame.Rect(rect)),
        label,
        get_button_dict(ButtonStyles.SQUOVAL, rect[2:]),
        manager=MANAGER,
        container=container,
        object_id="@buttonstyles_squoval",
    )
    if not enabled:
        widget.disable()
    return widget


def data():
    from scripts.cat.constants import ILLNESSES

    with open("resources/dicts/herb_info.json", encoding="utf-8") as stream:
        herbs = json.load(stream)
    illnesses = {name: row for name, row in ILLNESSES.items() if name != "comment"}
    if set(illnesses) != set(medicine.RECIPES) or any(
        not set(recipe["ingredients"]) <= set(herbs)
        for recipe in medicine.RECIPES.values()
    ):
        raise medicine.MedicineError("The illness and remedy catalogue needs review.")
    return illnesses, herbs


def rows(tab, known_only, owner, game, selected=None):
    from .services import optional_callback
    from .herb_acquisition import instructions

    illnesses, herbs = data()
    player = game.clan.your_cat
    staff = medicine.staff(owner, game, player)
    topics = set().union(*(medicine.known(cat) for cat in staff)) if staff else set()
    result = []
    if tab == "Herbs":
        for herb, info in herbs.items():
            if selected is not None and herb != selected:
                continue
            familiar = "herb:" + herb in topics
            if known_only and not familiar:
                continue
            try:
                acquisition = instructions(herb)
            except (ValueError, KeyError) as error:
                raise medicine.MedicineError(
                    "The named herb-gathering instructions need review."
                ) from error
            habitats = {}
            for biome, seasons in rarities(info).items():
                seasons = [
                    season
                    for season, rarity in seasons.items()
                    if isinstance(rarity, (int, float)) and 0 < rarity < 7
                ]
                if seasons:
                    habitats.setdefault(tuple(seasons), []).append(str(biome))
            paths = [
                ", ".join(biomes) + ": " + ", ".join(seasons)
                for seasons, biomes in habitats.items()
            ]
            local = ""
            route_provider = optional_callback(game, "medicine.herb.routes")
            if route_provider is not None:
                try:
                    locations = route_provider(herb, info)
                except ValueError as error:
                    raise medicine.MedicineError(
                        "The recorded herb-gathering routes need review."
                    ) from error
                if locations:
                    local = (
                        "<br>Known routine gathering sites in your current territory: "
                        + escape(
                            "; ".join(
                                row["name"] + " (" + ", ".join(row["seasons"]) + ")"
                                for row in locations
                            )
                        )
                        + "."
                    )
                    local += " Choose Herb gathering at a listed site with an available medical patrol."
                else:
                    local = (
                        "<br>No routine gathering route is available now. A discovered suitable "
                        "destination and an available, unspent medicine cat or apprentice are required."
                    )
                local += (
                    " Other suitable sites must be discovered before they can be selected. "
                    "Patrol encounters can also award named herbs."
                )
            result.append(
                "<b>"
                + escape(herb.replace("_", " "))
                + "</b> ("
                + ("known" if familiar else "unknown")
                + ")<br>"
                + (
                    (
                        "Gather during routine medical duties in "
                        + escape("; ".join(paths))
                        + "."
                    )
                    if paths and route_provider is None
                    else ""
                )
                + local
                + " Returning with the herb during routine medical gathering or a medicine patrol "
                + "records personal knowledge for the cats who took part.<br>"
                + "<b>Named gathering encounters</b>: "
                + escape(acquisition)
            )
    else:
        teachers_here = medicine.staff(owner, game, player, working=True)
        clans = {"1": game.clan}
        clans.update((str(clan.group_ID), clan) for clan in game.clan.all_other_clans)
        foreign_staff = {}
        for resident in owner.all_cats_list:
            group = str(resident.status.group_ID)
            if (
                group in clans
                and group != str(player.status.group_ID)
                and group not in foreign_staff
                and not resident.dead
                and not resident.faded
            ):
                foreign_staff[group] = medicine.staff(
                    owner, game, resident, working=True
                )
        for illness, recipe in medicine.RECIPES.items():
            if selected is not None and illness != selected:
                continue
            topic = ("illness:" if tab == "Illnesses" else "remedy:") + illness
            if known_only and topic not in topics:
                continue
            buff = medicine.bonus(owner, game, player, illness)
            chance = min(90, recipe["base_success"] + buff)
            teachers = [
                str(cat.name)
                for cat in teachers_here
                if "remedy:" + illness in medicine.known(cat)
            ]
            foreign_teachers = [
                str(cat.name) + " of " + str(clans[group].name) + "Clan"
                for group, staff in foreign_staff.items()
                for cat in staff
                if "remedy:" + illness in medicine.known(cat)
            ]
            meeting_path = (
                " A medicine cat or apprentice can ask at a Gathering they both attend: "
                "open the teacher’s profile, choose Relations, then Ask about remedies. "
                "Hostile relations can prevent instruction."
                if optional_callback(game, "medicine.instruction.present") is not None
                else " They are outside this clinic. The Gathering instruction route is available "
                "with Echoes of the Clans; no remote lesson can be performed from this catalogue."
            )
            effect = (
                "helps the patient take a supporting meal; consumes actual prey and cannot replace food"
                if recipe["effect"] == "feeding"
                else "controls flea exposure with coat treatment and fresh bedding; infected campmates also need care"
                if recipe["effect"] == "exposure"
                else "reduces the existing mortality risk"
                if recipe["effect"] == "support"
                else "shortens the recovery course; ongoing weekly recovery and complications still apply"
            )
            detail = (
                "<b>"
                + escape(illness)
                + "</b> ("
                + ("known" if topic in topics else "unknown")
                + ") — "
                + escape(str(illnesses[illness].get("severity", "unknown")))
                + "<br>"
                if tab == "Illnesses"
                else ""
            )
            result.append(
                detail
                + "<b>"
                + escape(recipe["name"])
                + "</b> ("
                + ("known" if "remedy:" + illness in topics else "unknown")
                + ")<br>"
                + "Ingredients: "
                + escape(", ".join(recipe["ingredients"]))
                + ". "
                + escape(recipe["preparation"])
                + "<br>Effect: "
                + escape(effect)
                + ".<br>"
                + f"Improvement chance: {chance:g}% (base 60%; staff skill and treatment experience +{buff:g} percentage points; cap 90%). "
                + f"Native herb potency +{buff:g}%. Neither guarantees survival.<br>"
                + "Learning: gather each ingredient during routine medical duties or a medicine patrol, "
                + "then study the preparation, "
                + "or receive instruction from an available knowledgeable teacher. "
                + "Available teachers here: "
                + escape(", ".join(teachers) or "none")
                + "."
                + (
                    "<br>Other-Clan cats with recorded knowledge: "
                    + escape(", ".join(foreign_teachers))
                    + "."
                    + meeting_path
                    if foreign_teachers
                    else ""
                )
            )
    return "<br><br>".join(result) or "No knowledge matches this filter."


def choices(owner, game):
    return work.choices(owner, game)


class Catalogue:
    def __init__(self, screen, owner, game, saved=None):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow
        from .residence_resources import key

        self.screen, self.owner, self.game = screen, owner, game
        self.frame = (
            game.clan,
            game.clan.your_cat,
            game._wilder_worlds_runtime,
            key(game),
        )
        values = saved or ("Care", True, "", "")
        self.tab, self.known_only, self.feedback, self.selected = values[:4]
        self.topic = values[5] if len(values) > 5 else None
        self.query = values[6] if len(values) > 6 else ""
        from .recovery_moments import eligible
        from .services import rank

        self.care_kind = (
            values[7]
            if len(values) > 7
            else "recovery"
            if eligible(owner, game)
            else "rounds"
            if rank(game.clan.your_cat) in ("medicine cat", "medicine cat apprentice")
            else "treat"
        )
        self.window = GameWindow(ui_scale(pygame.Rect(40, 30, 720, 640)))
        self.widgets, self.actions = [], {}
        self.draw(values[4] if len(values) > 4 else None)

    def current(self):
        from .residence_resources import key

        return self.window.alive() and self.frame == (
            self.game.clan,
            self.game.clan.your_cat,
            self.game._wilder_worlds_runtime,
            key(self.game),
        )

    def close(self):
        if self.window.alive():
            self.window.kill()
            entry = getattr(self.screen, "_ww_medicine_catalogue_entry", None)
            if entry is not None and entry.alive():
                from scripts.game_structure.screen_settings import MANAGER

                MANAGER.set_focus_set(entry.get_focus_set())

    def save(self):
        from integration.core_features.journal_ui import reading_position

        return (
            self.tab,
            self.known_only,
            self.feedback,
            self.selected,
            reading_position(self.body),
            self.topic,
            self.query,
            self.care_kind,
        )

    def text(self, rect, value, *, container=None, heading=False, small=False):
        widget = ui.text(
            container or self.window, rect, value, heading=heading, small=small
        )
        self.widgets.append(widget)
        return widget

    def control(
        self,
        rect,
        label,
        action,
        enabled=True,
        *,
        container=None,
        style=None,
        selected=False,
        tooltip=None,
    ):
        widget = ui.button(
            container or self.window,
            rect,
            label,
            enabled=enabled,
            style=style,
            selected=selected,
            tooltip=tooltip,
        )
        self.widgets.append(widget)
        self.actions[widget] = action
        return widget

    def draw(self, reading=None, *, keep_search=False, focus=None):
        self.clinic_preview = None
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from pygame_gui.elements import UITextEntryLine
        from scripts.ui.generate_button import ButtonStyles
        from scripts.ui.scale import ui_scale

        previous_focus = focus or ui.focused(self.actions)
        retained = (self.search_frame, self.search) if keep_search else ()
        for widget in self.widgets:
            if widget not in retained:
                widget.kill()
        self.widgets, self.actions = list(retained), {}
        self.dropdown = None
        self.text((22, 5, 650, 40), "<b>Medicine den</b>", heading=True)
        tabs = (
            ("Care", "Care & study"),
            ("Illnesses", "Illnesses"),
            ("Treatments", "Remedies"),
            ("Herbs", "Herbs"),
            ("Healers", "Healers"),
        )
        for n, (key, label) in enumerate(tabs):
            style = (
                ButtonStyles.MENU_LEFT
                if n == 0
                else ButtonStyles.MENU_RIGHT
                if n == len(tabs) - 1
                else ButtonStyles.MENU_MIDDLE
            )
            self.control(
                (20 + n * 132, 51, 132, 32),
                label,
                ("tab", key),
                key != self.tab,
                style=style,
            )
        if self.tab == "Healers":
            from . import healer_exchange

            self.list_choices = set()
            self.search = self.search_frame = None
            healer_exchange.draw(self, previous_focus)
            return
        if self.tab == "Care":
            for n, (key, label) in enumerate(
                (
                    ("rounds", "Patient rounds"),
                    ("treat", "Treatments"),
                    ("learn", "Remedy study"),
                    ("recovery", "Your recovery"),
                )
            ):
                self.control(
                    (20 + n * 165, 91, 165, 32),
                    label,
                    ("care", key),
                    self.care_kind != key,
                )
            if self.care_kind == "recovery":
                from .recovery_moments_ui import draw

                draw(self, reading, previous_focus)
                return
            if self.care_kind == "rounds":
                from .medicine_rounds_ui import draw

                draw(self, reading, previous_focus)
                return
        else:
            self.control(
                (20, 91, 230, 32),
                "Known entries" if self.known_only else "All entries",
                ("filter",),
            )
            self.text(
                (265, 91, 410, 34),
                "Search by name or select an entry to read more.",
            )
        self.text((20, 132, 66, 34), "Search")
        if not retained:
            self.search_frame = ui.inset(self.window, (88, 132, 172, 34))
            self.widgets.append(self.search_frame)
            self.search = UITextEntryLine(
                ui_scale(pygame.Rect(5, 3, 162, 28)),
                manager=MANAGER,
                container=self.search_frame,
                object_id="#search_entry_box",
            )
            self.search.set_text(self.query)
            self.widgets.append(self.search)
        self.actions[self.search] = ("search",)
        self.list_choices = set()
        left = ui.panel(self.window, (20, 176, 240, 368))
        right = ui.panel(self.window, (272, 132, 408, 412))
        self.widgets.extend((left, right))
        self.list_panel = None
        self.options = {}
        entries = []
        try:
            if self.tab == "Care":
                self.options = choices(self.owner, self.game)
                for key, action in self.options.items():
                    if work.category(action) != self.care_kind:
                        continue
                    description = work.describe(
                        action, self.owner, self.game, include_schedule=False
                    )
                    title, sub = description["title"], description["sub"]
                    if (
                        self.query.casefold()
                        in (key + " " + title + " " + sub).casefold()
                    ):
                        entries.append((key, title, sub))
                keys = {row[0] for row in entries}
                if self.selected not in keys:
                    self.selected = (
                        entries[0][0] if entries and not self.feedback else ""
                    )
            else:
                illnesses, herbs = data()
                staff = medicine.staff(self.owner, self.game, self.game.clan.your_cat)
                known = (
                    set().union(*(medicine.known(cat) for cat in staff))
                    if staff
                    else set()
                )
                source = herbs if self.tab == "Herbs" else illnesses
                for key in sorted(source):
                    topic = (
                        "herb:"
                        if self.tab == "Herbs"
                        else "illness:"
                        if self.tab == "Illnesses"
                        else "remedy:"
                    ) + key
                    if self.known_only and topic not in known:
                        continue
                    title = (
                        key.replace("_", " ").title()
                        if self.tab != "Treatments"
                        else medicine.RECIPES[key]["name"]
                    )
                    if self.query.casefold() in (key + " " + title).casefold():
                        entries.append(
                            (
                                key,
                                title,
                                "Known in this clinic"
                                if topic in known
                                else "Not yet known",
                            )
                        )
                if self.topic not in {row[0] for row in entries}:
                    self.topic = entries[0][0] if entries else None
            self.list_panel = ui.scroll(
                left, (8, 8, 224, 350), max(350, len(entries) * 73)
            )
            self.widgets.append(self.list_panel)
            for n, (key, title, sub) in enumerate(entries):
                selected = key == (self.selected if self.tab == "Care" else self.topic)
                entry = self.control(
                    (3, n * 73, 199, 32),
                    ui.fitted(title, 180),
                    ("select", key),
                    container=self.list_panel,
                    selected=selected,
                    tooltip=title,
                )
                self.list_choices.add(entry)
                self.text(
                    (6, n * 73 + 34, 196, 35), escape(sub), container=self.list_panel
                )
            detail = "No entries match this search or filter."
            if self.tab == "Treatments" and self.known_only and not self.query and not entries:
                detail = "You haven’t learned any remedies yet. Select Known entries to see all remedies."
            title = "No available action" if self.tab == "Care" else "Catalogue"
            if self.tab == "Care" and self.selected:
                operation, provider_id, illness, target_id = self.options[self.selected]
                provider = self.owner.all_cats[provider_id]
                target = self.owner.all_cats.get(target_id)
                description = work.describe(
                    self.options[self.selected], self.owner, self.game
                )
                self.clinic_preview = dict(
                    key=self.selected,
                    tick=medicine.stamp(self.game).tick,
                    timing=description["timing"],
                    crew=description["crew"],
                )
                title = medicine.RECIPES[illness]["name"]
                treating = work.category(self.options[self.selected]) == "treat"
                detail = (
                    "<b>"
                    + (
                        "Your request for care"
                        if operation == "request"
                        else "Patient care"
                        if treating
                        else "Study & instruction"
                    )
                    + "</b><br>"
                )
                detail += "<br>".join(escape(line) for line in description["lines"])
                detail += "<br>Condition: " + escape(illness)
                available = description["available"]
                if treating:
                    preview = medicine.treatment_preview(
                        provider, target, illness, self.owner, self.game
                    )
                    available = available and preview["available"]
                    if preview["ingredients"]:
                        detail += (
                            "<br><br><b>Supplies for one attempt</b><br>"
                            + "<br>".join(
                                escape(
                                    f"{row['herb']}: {row['available']:g} available; {row['needed']:g} needed"
                                )
                                for row in preview["ingredients"]
                            )
                        )
                    detail += (
                        "<br><br><b>"
                        + ("Ready for treatment" if available else "Before treatment")
                        + "</b>"
                    )
                    if not preview["available"]:
                        detail += "<br>" + escape(preview["reason"])
                detail += "<br><br>" + rows(
                    "Treatments", False, self.owner, self.game, illness
                )
                self.control(
                    (272, 557, 408, 34), description["label"], ("perform",), available
                )
            elif self.tab == "Care":
                if self.feedback:
                    title = (
                        "Treatment result"
                        if self.care_kind == "treat"
                        else "Study result"
                    )
                    detail = ""
                else:
                    detail = (
                        "Medicine cats can treat local patients; apprentices need their actual mentor present. Other cats can request their own treatment from a working healer who knows the remedy. No eligible treatment is available now. Completed attempts remain recorded."
                        if self.care_kind == "treat"
                        else "Only a medicine cat or supervised medicine-cat apprentice can study remedies here. A medicine cat can teach their own apprentice. Study is limited to one remedy per moon, using known ingredients or an available qualified teacher."
                    )
            elif self.topic is not None:
                title = next(title for key, title, _ in entries if key == self.topic)
                detail = rows(
                    self.tab, self.known_only, self.owner, self.game, self.topic
                )
            if self.feedback:
                detail = "<b>" + escape(self.feedback) + "</b><br><br>" + detail
        except medicine.MedicineError as error:
            title = "Medicine record unavailable"
            detail = escape(str(error))
        self.text((14, 9, 380, 58), "<b>" + escape(title) + "</b>", container=right)
        self.body = self.text((14, 75, 380, 318), detail, container=right)
        if reading is not None:
            from integration.core_features.journal_ui import restore_reading_position

            restore_reading_position(self.body, reading)
        self.control((20, 594, 170, 32), "Close", ("close",))
        from scripts.game_structure.game.settings import game_setting_get

        keys = game_setting_get("keybinds")
        notice = "Treatments use this clinic’s actual supplies."
        if keys:
            notice += " PgUp/PgDn to read details."
        self.text((206, 594, 470, 34), notice, small=keys)
        if previous_focus is not None:
            ui.focus(
                self.actions,
                previous_focus,
                fallback=("search",),
                reveal=lambda widget: (
                    ui.reveal(self.list_panel, widget)
                    if widget in self.list_choices
                    else None
                ),
            )

    def event(self, event):
        import pygame, pygame_gui, random
        from scripts.game_structure.game.settings import game_setting_get

        if not self.current():
            self.close()
            return True
        if self.tab == "Care" and self.care_kind == "recovery":
            from .recovery_moments_ui import event as recovery_event

            return recovery_event(self, event)
        if self.tab == "Care" and self.care_kind == "rounds":
            from .medicine_rounds_ui import event as rounds_event

            return rounds_event(self, event)
        if (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        ):
            self.close()
            return True
        if (
            event.type == pygame_gui.UI_TEXT_ENTRY_CHANGED
            and self.search is not None and event.ui_element is self.search
        ):
            self.query = event.text
            self.draw(keep_search=True)
            return True
        if ui.page_details(event, self.body, editing=bool(self.search and self.search.is_focused)):
            return True
        action = ui.keyboard(
            event,
            self.actions,
            reveal=lambda widget: (
                ui.reveal(self.list_panel, widget)
                if widget in self.list_choices
                else None
            ),
        )
        if action is None:
            if event.type != pygame_gui.UI_BUTTON_PRESSED:
                return False
            element = getattr(event, "ui_element", None)
            action = self.actions.get(element)
            if action is None or not element.is_enabled:
                return False
        if action[0] == "close":
            self.close()
            return True
        if action[0] == "tab":
            self.tab = action[1]
            self.query = ""
            self.feedback = ""
        elif action[0] == "care":
            self.care_kind = action[1]
            self.query = ""
            self.feedback = ""
        elif action[0] == "filter":
            self.known_only = not self.known_only
        elif action[0] == "select":
            if self.tab == "Care":
                self.selected = action[1]
            else:
                self.topic = action[1]
            self.feedback = ""
        elif action[0] == "next_healer":
            self.exchange_index += 1
            self.feedback = ""
        elif action[0] == "exchange":
            from .healer_exchange import commit

            try:
                row = self.exchange_rows[self.exchange_index]
                self.feedback = commit(self.owner, self.game, row, action[1])
            except ValueError as error:
                self.feedback = str(error)
        elif action[0] == "perform":
            try:
                self.feedback = work.perform(
                    self.selected,
                    self.owner,
                    self.game,
                    random,
                    expected=self.clinic_preview,
                )
            except medicine.MedicineError as error:
                self.feedback = str(error)
        self.draw(focus=action)
        return True


def install_den(cls, owner, game):
    if cls.__dict__.get("_ww_medical_catalogue", False):
        return
    enter, leave, handle = cls.screen_switches, cls.exit_screen, cls.handle_event
    display_save = cls.display_change_save
    display_rebuild = getattr(cls, "display_change_rebuild", None)

    def close(screen):
        view = getattr(screen, "_ww_medicine_catalogue", None)
        if view is not None:
            view.close()
            screen._ww_medicine_catalogue = None
        entry = getattr(screen, "_ww_medicine_catalogue_entry", None)
        if entry is not None:
            entry.kill()
            screen._ww_medicine_catalogue_entry = None

    @wraps(enter)
    def entry(screen, *args, **kwargs):
        close(screen)
        result = enter(screen, *args, **kwargs)
        screen._ww_medicine_catalogue_entry = button(
            (505, 25, 200, 30), "Care & knowledge"
        )
        screen._ww_medicine_catalogue_entry.set_tooltip(
            "Make rounds, request care or study remedies. Open Healers for apprenticeship requirements and monthly exchanges."
        )
        pending = game.__dict__.pop("_ww_open_medicine_rounds", None)
        if pending == (game.clan, game.clan.your_cat, medicine.stamp(game).tick):
            screen._ww_medicine_catalogue = Catalogue(
                screen, owner, game, ("Care", True, "", "", None, None, "", "rounds")
            )
        return result

    @wraps(leave)
    def exit(screen, *args, **kwargs):
        close(screen)
        return leave(screen, *args, **kwargs)

    @wraps(handle)
    def events(screen, event):
        import pygame_gui

        view = getattr(screen, "_ww_medicine_catalogue", None)
        if view is not None and view.window.alive():
            if view.event(event):
                return True
        if event.type == pygame_gui.UI_BUTTON_PRESSED and getattr(
            event, "ui_element", None
        ) is getattr(screen, "_ww_medicine_catalogue_entry", None):
            screen._ww_medicine_catalogue = Catalogue(screen, owner, game)
            return True
        return handle(screen, event)

    @wraps(display_save)
    def save_display(screen):
        result = display_save(screen)
        view = getattr(screen, "_ww_medicine_catalogue", None)
        if view is not None and view.current():
            result["ww_medicine_catalogue"] = view.save()
        return result

    @wraps(display_rebuild)
    def rebuild_display(screen, saved):
        view = saved.pop("ww_medicine_catalogue", None)
        result = (
            display_rebuild(screen, saved)
            if display_rebuild is not None
            else screen.screen_switches()
        )
        if view is not None:
            screen._ww_medicine_catalogue = Catalogue(screen, owner, game, view)
        return result

    cls.screen_switches, cls.exit_screen, cls.handle_event = entry, exit, events
    cls.display_change_save, cls.display_change_rebuild = save_display, rebuild_display
    cls._ww_medical_catalogue = True

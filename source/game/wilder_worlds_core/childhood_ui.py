from html import escape
from . import childhood, feature_ui as ui


def memories(game, owner):
    from .hub_reports import date, reports
    from .name_mentions import recorded_text

    rows = childhood.read(game.clan.your_cat)["moments"]
    entries = []
    for row in rows:
        title = escape(row["title"])
        entries.append((row["tick"], f"<b>{title} — {_memory_age(row['age'])}</b><br>"
                        + memory_text(row, owner.all_cats, game.clan)
                        + "<br><i>" + escape(row["choice"]) + "</i>"
                        + memory_bonds(row, game.clan.your_cat.ID, owner.all_cats)))
    try:
        glimpses = reports(game, memories=True)
    except ValueError as error:
        entries.append((-1, escape(str(error))))
    else:
        for row in glimpses:
            when = date(row["tick"], row.get("precision", "week"))
            words = recorded_text(row["text"], owner.all_cats, row["cats"], row.get("names", {}))
            entries.append((row["tick"], f"<b>{escape(row['title'])} — {when}</b><br>" + words))
    entries.sort(key=lambda item: item[0], reverse=True)
    body = "<br><br>".join(text for _, text in entries)
    return "<b>Your childhood memories</b><br><br>" + (body or "Your first childhood memory will show up here.")


def memory_text(row, cats, clan=None):
    from .name_mentions import recorded_text

    names = dict(row.get("company_names", {}))
    if row.get("partner"):
        names[row["partner"]] = row["partner_name"]
    involved = list(names)
    if row.get("conversation"):
        fact = row["source"]["proof"]["fact"]
        recorded = row.get("news_names")
        if recorded is None:
            recorded = childhood.news_names(fact, cats, clan)
        for identifier in childhood.news_people(fact):
            if identifier not in involved:
                involved.append(identifier)
                if identifier in recorded:
                    names[identifier] = recorded[identifier]
    source = row.get("source", {})
    if source.get("kind") == "returning_hunters":
        proof = source["proof"]
        for identifier in proof["catch"]["cats"]:
            if identifier not in involved:
                involved.append(identifier)
                names[identifier] = proof["names"][identifier]
    cause = row.get("remembrance", {}).get("cause")
    if cause and cause not in involved:
        involved.append(cause)
    return recorded_text(row["text"], cats, involved, names)


def memory_bonds(row, actor_id, cats):
    """Render the recorded changes in each direction, including in past memories."""
    changes = row.get("changes", {})
    company = row.get("company", [row["partner"]] if row.get("partner") else [])
    names = row.get("company_names", {})
    outgoing = changes.get(actor_id, {})
    labels = {"like": "affection"}
    sections = []
    for identifier in company:
        name = escape(str(cats[identifier].name) if identifier in cats else
                      names.get(identifier, row.get("partner_name", "a remembered companion")))
        forward = outgoing.get(identifier, {}) if len(company) > 1 else outgoing
        reverse = changes.get(identifier, {})
        for heading, fields in (
            (f"Your bond with {name}", forward),
            (f"{name}’s bond with you", reverse),
        ):
            if not isinstance(fields, dict) or not fields:
                continue
            values = [
                labels.get(field, field) + f" {amount:+g}"
                for field, amount in fields.items()
                if type(amount) in (int, float) and amount
            ]
            detail = ", ".join(values) + "." if values else "No change."
            sections.append(f"<b>{heading}</b><br>{escape(detail)}")
    return "<br><br>" + "<br>".join(sections) if sections else ""


def _memory_age(weeks):
    if weeks == 0:
        return "Newborn"
    moons, weeks = divmod(weeks, 4)
    return ", ".join(
        f"{amount} {unit}" + ("s" if amount != 1 else "")
        for amount, unit in ((moons, "moon"), (weeks, "week"))
        if amount
    )


DENS = {
    "nursery_label": "Nursery",
    "app_den_label": "Apprentices' den",
    "elder_den_label": "Elders' den",
    "warrior_den_label": "Warriors' den",
    "leader_den_label": "Leader's den",
}


def den_rows(owner, game, area):
    from .warrior_den_work import present
    from .hearing_jurisdiction import current_group, official
    from .services import optional_callback, rank

    player = game.clan.your_cat
    group = current_group(player, game.clan)
    provider = optional_callback(game, "native.camp.physical-presence")
    check = provider() if provider is not None else None
    here = {cat.ID: cat for cat in owner.all_cats.values()
            if present(cat, owner, game, check=check)}
    if area == "leader_den_label":
        leader = official(owner, game.clan, group, "leader")
        if leader is None or leader.ID not in here:
            return []
        guests = [cat for cat in here.values() if cat is not leader and
                  (rank(cat) == "deputy" or cat.ID in leader.mate)]
        week = childhood.tick(game)
        if guests and week % 3 == 0:
            return [[leader, guests[(week // 3) % len(guests)]]]
        return [[leader]]
    if area != "nursery_label":
        role = {"warrior_den_label": "warrior", "elder_den_label": "elder"}.get(area)
        cats = [cat for cat in here.values() if
                (rank(cat) == role if role else cat.status.rank.is_any_apprentice_rank())]
        cats.sort(key=lambda cat: (cat is not player, str(cat.name)))
        return [cats[i:i + 4] for i in range(0, len(cats), 4)]

    # Don't guess a kit's mother from a mate link. A foster parent can be the
    # one actually caring for the litter this week.
    nests = {}
    for kit in here.values():
        if not childhood.young(kit):
            continue
        parents = [here[key] for key in kit.get_parents() if key in here]
        mother = next((cat for cat in parents if "recovering from birth" in cat.injuries), None)
        if mother is None and kit.moons < 3:
            records = childhood.kit_care.read(kit)
            if records and records[-1]["tick"] == childhood.tick(game):
                mother = here.get(records[-1]["carer"])
            elif not records:
                mother = next((cat for cat in parents if cat.gender == "female"), None)
        litter = (kit.history.beginning or {}).get("ww_litter_news", {})
        siblings = tuple(sorted(litter.get("members", ()))) or tuple(sorted(kit.get_parents()))
        key = (mother.ID, ) if mother else (None, siblings)
        nests.setdefault(key, []).append(kit)
    rows = []
    for key, kits in sorted(nests.items(), key=lambda item: player not in item[1]):
        family = ([here[key[0]]] if key[0] else []) + kits
        rows.extend(family[i:i + 4] for i in range(0, len(family), 4))
    return rows


class NurseryLife:
    def __init__(self, screen, owner, game, *, den=False):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow
        from scripts.game_structure.game.switches import Switch, switch_set_value

        self.screen, self.owner, self.game = screen, owner, game
        self.identity = (
            game.clan,
            game.clan.your_cat,
            game._wilder_worlds_runtime,
            childhood.tick(game),
        )
        self.notice = ""
        self.past = False
        self.opportunity = "ordinary"
        controller = self

        class NurseryWindow(GameWindow):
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
                    control = getattr(screen, "_ww_childhood_button", None)
                    if control is not None and control.alive():
                        from scripts.game_structure.screen_settings import MANAGER

                        MANAGER.set_focus_set(control.get_focus_set())

        self.window = NurseryWindow(ui_scale(pygame.Rect(40, 25, 720, 650)))
        self.window.set_blocking(True)
        switch_set_value(Switch.window_open, True)
        self.widgets, self.actions = [], {}
        self.details = None
        self.area = den
        if den:
            self.den()
        else:
            self.draw()

    def close(self):
        self.window.kill()

    def button(self, rect, label, action, **kwargs):
        control = ui.button(self.window, rect, label, **kwargs)
        self.widgets.append(control)
        self.actions[control] = action

    def portrait(self, panel, cat, y, *, x=520, size=96, width=146):
        import pygame
        from pygame_gui.elements import UIImage
        from scripts.ui.scale import ui_scale
        from scripts.game_structure.screen_settings import MANAGER
        from .name_cards import bind_sprite, set_context

        rect = ui_scale(pygame.Rect(x, y, size, size))
        image = UIImage(
            rect,
            pygame.transform.scale(cat.sprite, rect.size),
            manager=MANAGER,
            container=panel,
        )
        bind_sprite(image, cat)
        self.widgets.append(image)
        label = ui.text(
            panel,
            (x + (size - width) // 2, y + size + 1, width, 42),
            escape(ui.fitted(cat.name, width - 3)),
            small=True,
            centered=True,
        )
        set_context(label, (cat,))
        self.widgets.append(label)

    def den(self, page=0):
        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions = [], {}
        player = self.game.clan.your_cat
        rows = den_rows(self.owner, self.game, self.area)
        pages = max(1, (len(rows) + 2) // 3)
        page = min(max(page, 0), pages - 1)
        heading = DENS[self.area]
        self.widgets.append(ui.text(self.window, (22, 12, 640, 44), f"<b>{heading}</b>", heading=True))
        panel = ui.panel(self.window, (20, 70, 660, 456))
        self.widgets.append(panel)
        visible = rows[page * 3:page * 3 + 3]
        for y, row in enumerate(visible):
            top = 16 + (3 - len(visible)) * 70 + y * 145
            for i, cat in enumerate(row):
                left = 42 + 80 * (4 - len(row)) + 160 * i
                self.portrait(panel, cat, top, x=left, size=90)
        if not rows:
            self.widgets.append(ui.text(panel, (20, 190, 620, 60), "The den is quiet.", centered=True))
        if pages > 1:
            self.button((138, 538, 140, 32), "Previous", ("den", page - 1), enabled=page > 0)
            self.widgets.append(ui.text(self.window, (278, 535, 144, 40), f"{page + 1} / {pages}", centered=True))
            self.button((422, 538, 140, 32), "Next", ("den", page + 1), enabled=page + 1 < pages)
        self.button((20, 600, 150, 32), "To Camp", ("close",))
        if self.area in ("warrior_den_label", "leader_den_label"):
            leader = self.area == "leader_den_label"
            self.button((249, 600, 202, 32), "Clan business" if leader else "Clan focus",
                        ("business", "LEADER_DEN" if leader else "WARRIOR_DEN"))
        if self.area == "nursery_label" and childhood.young(player):
            self.button((249, 600, 202, 32), "Nursery life", ("life",))

    def draw(self, focus=None):
        from scripts.ui.generate_button import ButtonStyles

        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions = [], {}
        self.widgets.append(
            ui.text(self.window, (22, 5, 650, 40),
                    "<b>Kit life</b>" if childhood.outside(self.game.clan.your_cat) else "<b>Nursery life</b>", heading=True)
        )
        self.button(
            (20, 51, 225, 32),
            "This week",
            ("tab", False),
            enabled=self.past,
            style=ButtonStyles.MENU_LEFT,
        )
        self.button(
            (245, 51, 225, 32),
            "Memories",
            ("tab", True),
            enabled=not self.past,
            style=ButtonStyles.MENU_RIGHT,
        )
        self.button((515, 51, 165, 32), "Save", ("save",))
        panel = ui.panel(self.window, (20, 100, 660, 326))
        self.widgets.append(panel)
        self.proposal = None
        self.options = []
        try:
            if self.past:
                body = memories(self.game, self.owner)
            else:
                self.options = childhood.opportunities(self.owner, self.game)
                self.proposal = next(
                    (
                        row
                        for row in self.options
                        if row.get("opportunity") == self.opportunity
                    ),
                    self.options[0],
                )
                if not self.proposal["completed"]:
                    self.opportunity = self.proposal["opportunity"]
                if self.proposal["completed"]:
                    row = self.proposal["memory"]
                    body = (
                        "<b>"
                        + escape(row["title"])
                        + "</b><br><br>"
                        + memory_text(row, self.owner.all_cats, self.game.clan)
                    )
                    body += memory_bonds(row, self.game.clan.your_cat.ID, self.owner.all_cats)
                    body += "<br><br>Added to Memories."
                else:
                    body = (
                        "<b>"
                        + escape(self.proposal["title"])
                        + "</b><br><br>"
                        + escape(self.proposal["opening"])
                    )
                    memory = self.proposal["remembered"]
                    if memory:
                        body += (
                            "<br><br><b>A shared memory</b><br>"
                            + escape(memory["title"]) + "<br><i>"
                            + escape(memory["choice"]) + "</i>"
                        )
            if self.notice:
                body += "<br><br>" + escape(self.notice)
        except childhood.ChildhoodError as error:
            body = escape(str(error))
            self.proposal = None
        width = 630
        if self.proposal and not self.past:
            width = 462
            self.portrait(panel, self.game.clan.your_cat, 10)
            source = (
                self.proposal["memory"] if self.proposal["completed"] else self.proposal
            )
            company = source.get(
                "company", ([source["partner"]] if source["partner"] else [])
            )
            company = [
                self.owner.all_cats[identifier]
                for identifier in company
                if identifier in self.owner.all_cats
            ]
            if len(company) == 1:
                self.portrait(panel, company[0], 163)
            elif company:
                size = min(66, 132 // len(company))
                for index, cat in enumerate(company):
                    self.portrait(
                        panel, cat, 163, x=492 + index * size, size=size, width=size
                    )
        top = 10
        if self.proposal and not self.past and not self.proposal["completed"]:
            count = len(self.options)
            prompt = "Choose one moment this week"
            if count > 1:
                index = self.options.index(self.proposal) + 1
                prompt = f"Choose a moment ({index} of {count})"
                another = ui.button(panel, (284, 10, 192, 32), "Another moment",
                                    tooltip="Look at the next moment without spending this week's choice.")
                self.widgets.append(another)
                self.actions[another] = ("next",)
            self.widgets.append(ui.text(panel, (14, 10, 265 if count > 1 else width, 36), f"<b>{prompt}</b>"))
            top = 52
        self.details = ui.text(panel, (14, top, width, 313 - top), body)
        self.widgets.append(self.details)
        if self.proposal:
            from .name_cards import set_context

            source = (
                self.proposal["memory"] if self.proposal["completed"] else self.proposal
            )
            identifiers = [
                self.game.clan.your_cat.ID,
                *source.get(
                    "company", ([source["partner"]] if source["partner"] else [])
                ),
            ]
            if source.get("conversation"):
                fact = source["source"]["proof"]["fact"]
                identifiers.extend([*fact["actors"], *fact.get("chain", ())])
            if source.get("remembrance"):
                identifiers.append(source["remembrance"]["cause"])
            set_context(
                self.details,
                [
                    self.owner.all_cats[i]
                    for i in dict.fromkeys(identifiers)
                    if i in self.owner.all_cats
                ],
                whole=False,
            )
        if self.proposal and not self.proposal["completed"] and not self.past:
            choices = self.proposal["choices"]
            for index, choice in enumerate(choices):
                if len(choices) == 3 and index < 2:
                    rect = (20 + index * 335, 440, 325, 36)
                else:
                    rect = (20, 440 + min(index, 1) * 44, 660, 36)
                self.button(rect, choice["label"], ("choose", index))
        elif self.past:
            self.widgets.append(
                ui.text(
                    self.window,
                    (22, 443, 650, 73),
                    "Select This week to go back to the nursery.",
                )
            )
        callback = getattr(self.screen, "_ww_open_clan_activities", None)
        if callback:
            self.button((20, 538, 200, 32), "Clan plans", ("plans",))
        if (
            self.proposal
            and not self.past
            and not self.proposal["completed"]
            and len(self.options) > 1
        ):
            self.widgets.append(
                ui.text(
                    self.window,
                    (232 if callback else 20, 534, 445 if callback else 650, 55),
                    "Use Another moment to see your other choices. You can pick one per week.",
                    small=True,
                )
            )
        elif self.proposal and not self.past and not self.proposal["completed"]:
            self.widgets.append(
                ui.text(
                    self.window,
                    (232 if callback else 20, 534, 445 if callback else 650, 55),
                    "You can skip this moment if you like.",
                    small=True,
                )
            )
        self.button((20, 606, 130, 32), "Close", ("close",))
        if hasattr(self.screen, "_begin_time_advance"):
            self.button((350, 606, 155, 32), "Skip week", ("advance",))
            moon = getattr(self.screen, "_ww_moon_button", None)
            if moon is not None and moon.alive():
                self.button(
                    (520, 606, 160, 32), moon.text, ("moon",),
                    tooltip="Advance four weeks or finish a paused moon. Stops for your choices.",
                )
        if focus:
            ui.focus(self.actions, focus, fallback=("close",))

    def handle(self, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.settings import game_setting_get

        if self.identity != (
            self.game.clan,
            self.game.clan.your_cat,
            self.game._wilder_worlds_runtime,
            childhood.tick(self.game),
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
        if self.details is not None and ui.page_details(event, self.details):
            return True
        action = ui.keyboard(event, self.actions)
        control = getattr(event, "ui_element", None)
        if action is None:
            if control not in self.actions or not control.is_enabled:
                return True
            action = self.actions[control]
            # Let the player drag off a skip button before releasing the mouse.
            trigger = (
                pygame_gui.UI_BUTTON_PRESSED
                if action[0] in ("advance", "moon")
                else pygame_gui.UI_BUTTON_START_PRESS
            )
            if event.type != trigger:
                return True
        if action[0] == "business":
            from scripts.screens.enums import GameScreen
            self.close()
            self.screen.change_screen(getattr(GameScreen, action[1]))
            return True
        if action[0] == "den":
            self.den(action[1])
            return True
        if action[0] == "life":
            self.draw()
            return True
        if action[0] == "close":
            self.close()
            return True
        if action[0] in ("advance", "moon"):
            button = (
                self.screen._ww_moon_button
                if action[0] == "moon"
                else self.screen.timeskip_button
            )
            if not button.is_enabled:
                return True
            self.close()
            if action[0] == "advance":
                from integration.quarter_moon.events_ui import _select_run
                _select_run(self.screen, self.game, None)
            self.screen.handle_event(
                pygame.event.Event(pygame_gui.UI_BUTTON_PRESSED, ui_element=button)
            )
            return True
        if action[0] == "plans":
            self.close()
            self.screen._ww_open_clan_activities()
            return True
        if action[0] == "tab":
            self.past = action[1]
        elif action[0] == "next":
            index = next(
                (
                    i
                    for i, row in enumerate(self.options)
                    if row.get("opportunity") == self.opportunity
                ),
                0,
            )
            self.opportunity = self.options[(index + 1) % len(self.options)][
                "opportunity"
            ]
            self.notice = ""
        elif action[0] == "save":
            from scripts.game_structure.game.switches import Switch, switch_get_value

            self.screen.save_button.save_game(self.screen)
            self.notice = (
                "Saved."
                if switch_get_value(Switch.saved_clan)
                else "The save did not complete. Check the save message."
            )
        elif action[0] == "choose":
            try:
                childhood.commit(self.owner, self.game, self.proposal, action[1])
                self.screen.save_button.reset_save()
                if hasattr(self.screen, "update_events_display"):
                    self.screen.update_display_events_lists()
                    self.screen.update_events_display()
                self.notice = ""
            except childhood.ChildhoodError as error:
                self.notice = str(error)
        self.draw(action)
        return True


def attach(screen, route):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    from .hub_ui import NURSERY_BUTTON

    detach(screen)
    actor = game.clan.your_cat
    if route == "events" and childhood.young(actor):
        rect = NURSERY_BUTTON
        screen._ww_childhood_button = ui.button(
            None,
            rect,
            "Kit life" if childhood.outside(actor) else "Nursery life",
            tooltip="Spend this week’s childhood moment or revisit your childhood memories.",
        )


def handle(screen, event):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    from scripts.game_structure.game.switches import Switch, switch_get_value
    import pygame_gui

    window = getattr(screen, "_ww_childhood_window", None)
    if window is not None and window.window.alive():
        return window.handle(event)
    control = getattr(event, "ui_element", None)
    den = next((key for key in DENS if control is not None and control is getattr(screen, key, None)), None)
    if den and not game.clan.your_cat.status.group.is_any_clan_group():
        return False
    if (
        event.type == pygame_gui.UI_BUTTON_START_PRESS
        and control is not None
        and (den or control is getattr(screen, "_ww_childhood_button", None))
        and control.visible and control.is_enabled
        and not switch_get_value(Switch.window_open)
    ):
        worker = getattr(screen, "events_thread", None)
        if worker is None or not worker.is_alive():
            screen._ww_childhood_window = NurseryLife(screen, Cat, game, den=den)
        return True
    return False


def detach(screen):
    window = getattr(screen, "_ww_childhood_window", None)
    if window is not None and window.window.alive():
        window.close()
    button = getattr(screen, "_ww_childhood_button", None)
    if button is not None:
        button.kill()
    screen._ww_childhood_button = screen._ww_childhood_window = None


def prepare(screen, state):
    window = getattr(screen, "_ww_childhood_window", None)
    if window is not None and window.window.alive():
        state["ww_nursery_window"] = (
            window.identity,
            window.past,
            window.notice,
            window.opportunity,
        )
        window.close()


def restore(screen, state):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game

    saved = state.pop("ww_nursery_window", None)
    if saved and saved[0] == (
        game.clan,
        game.clan.your_cat,
        game._wilder_worlds_runtime,
        childhood.tick(game),
    ):
        window = NurseryLife(screen, Cat, game)
        window.past, window.notice = saved[1:3]
        if len(saved) > 3:
            window.opportunity = saved[3]
        window.draw()
        screen._ww_childhood_window = window

from html import escape
from . import childhood, feature_ui as ui
from .services import optional_callback


def memories(game, owner):
    from .clan_foundation import report_date
    from .hub_reports import reports
    from .name_mentions import recorded_text

    rows = childhood.read(game.clan.your_cat)["moments"]
    from . import nest_play
    data = game.clan.your_cat.history.beginning or {}
    entries = []
    first = data.get(nest_play.KEY)
    if first:
        text = recorded_text(first["text"], owner.all_cats, first["cats"], first["names"])
        entries.append((first["tick"], "<b>Your first keepsake</b><br>" + text))
    for game_row in data.get(nest_play.PLAY, ()):
        text = recorded_text(game_row["text"], owner.all_cats, game_row["cats"], game_row["names"])
        entries.append((game_row["tick"], "<b>In your nest</b><br>" + text))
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
            when = report_date(row["tick"], row.get("precision", "week"), clan=game.clan)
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


def den_rows(owner, game, area, *, beds=None):
    from .medical_care import wards
    from .warrior_den_work import present
    from .hearing_jurisdiction import current_group, official
    from .services import optional_callback, rank

    player = game.clan.your_cat
    group = current_group(player, game.clan)
    provider = optional_callback(game, "native.camp.physical-presence")
    check = provider() if provider is not None else None
    if beds is None:
        beds = wards(game, owner)
    overflow = "overflow" in beds.values()
    if overflow and area == "app_den_label":
        patients = [owner.all_cats[i] for i, den in beds.items() if den == "overflow"]
        return [patients[i:i + 4] for i in range(0, len(patients), 4)]
    here = {cat.ID: cat for cat in owner.all_cats.values()
            if cat.ID not in beds and present(cat, owner, game, check=check)}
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
                (rank(cat) == role if role else cat.status.rank.is_any_apprentice_rank())
                or (overflow and role == "warrior" and cat.status.rank.is_any_apprentice_rank())]
        cats.sort(key=lambda cat: (cat is not player, str(cat.name)))
        if area == "app_den_label":
            from .nest_art import apprentice_rows
            return apprentice_rows(cats)
        return [cats[i:i + 4] for i in range(0, len(cats), 4)]

    rows = nursery_groups(here, owner, childhood.tick(game))
    return sorted(rows, key=lambda row: player not in row)


def nursery_groups(here, owner, week):
    """Group litters before choosing company, so a visitor never takes another nest's carer."""
    from . import kit_care as care
    from .services import rank

    from functools import lru_cache

    @lru_cache(None)
    def relatives(identifier):
        return frozenset(care._parent_ids(here[identifier]))

    nests = {}
    for kit in here.values():
        if not childhood.young(kit):
            continue
        litter = (kit.history.beginning or {}).get("ww_litter_news", {})
        members = litter.get("members") if isinstance(litter, dict) else None
        parents = tuple(sorted(relatives(kit.ID)))
        key = (tuple(sorted(members)) if isinstance(members, list) and kit.ID in members
               else (kit.moons, parents) if parents else (kit.ID,))
        nests.setdefault(key, []).append(kit)

    rows = list(nests.values())
    free = {c.ID: c for c in here.values() if c.moons >= 12 and not getattr(c, "example", False)
            and not rank(c).endswith('apprentice') and not c.status.is_shunned(c.status.group_ID)
            and care.capable(c)}
    for row in rows:
        carers = care.direct_carers(row[0], owner)
        visits = care.read(row[0])
        if visits and visits[-1]["tick"] == week:
            current = free.get(visits[-1]["carer"])
            if current is not None:
                carers = [current, *carers]
        adult = next((cat for cat in carers if cat.ID in free), None)
        if adult is not None:
            row.insert(0, free.pop(adult.ID))

    def company(row, *, visitor):
        def affinity(cat):
            best = 0
            for relative in row:
                edge = cat.relationships.get(relative.ID)
                if edge and min(edge.like, edge.trust) < -10:
                    return -1
                if edge and edge.like >= 22 and edge.trust >= 0:
                    best = max(best, 15 + edge.like / 10)
                if cat.ID in relatives(relative.ID):
                    best = 100
                elif cat.ID in getattr(relative, "mate", ()):
                    best = max(best, 40)
                elif relatives(relative.ID) & relatives(cat.ID):
                    best = max(best, 30)
            return best or (5 if not visitor and rank(cat) == "queen" else 0)

        # Never use a secret blood link for either a visit or a label.
        hidden = {key for c in row for key in (c.parent1, c.parent2)
                  if key and key not in relatives(c.ID)}
        scores = [(affinity(cat), cat.ID) for cat in free.values() if cat.ID not in hidden]
        best = max((score for score, _ in scores), default=-1)
        if best <= 0 and (visitor or best < 0):
            return None
        pool = sorted(key for score, key in scores if score == best)
        return free.pop(pool[week % len(pool)])

    # Offer watch to a relative, queen or available adult before adding visitors.
    for row in rows:
        if row[0].moons < 6 and (adult := company(row, visitor=False)):
            row.insert(0, adult)
    for row in rows:
        if row[0].moons >= 12 and (len(row) <= 8 or len(row) > 11) and (guest := company(row, visitor=True)):
            row.append(guest)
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
        self.toy_text = ""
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
        from .medical_care import wards

        beds = wards(self.game, self.owner)
        overflow = "overflow" in beds.values()
        rows = den_rows(self.owner, self.game, self.area, beds=beds)
        is_nursery = self.area == "nursery_label"
        if is_nursery:
            from .nest_art import nursery_slots
            rows = nursery_slots(rows)
        per_page = 4 if is_nursery else 3
        pages = max(1, (len(rows) + per_page - 1) // per_page)
        page = min(max(page, 0), pages - 1)
        heading = DENS[self.area]
        if overflow and self.area == "app_den_label":
            heading = "Apprentices’ den · Isolation"
        elif overflow and self.area == "warrior_den_label":
            heading = "Warriors and apprentices"
        self.widgets.append(ui.text(self.window, (22, 12, 640, 44), f"<b>{heading}</b>", heading=True))
        panel = ui.panel(self.window, (20, 70, 660, 456))
        self.widgets.append(panel)
        visible = rows[page * per_page:(page + 1) * per_page]
        if is_nursery:
            from .nest_art import nursery
            nursery(self, panel, visible)
            if not rows:
                self.widgets.append(ui.text(self.window, (20, 538, 660, 40), "The nursery is quiet.", centered=True))
        elif not rows:
            self.widgets.append(ui.text(panel, (20, 190, 620, 60), "The den is quiet.", centered=True))
        elif self.area == "app_den_label":
            from .nest_art import apprentices
            apprentices(self, panel, visible, isolation=overflow)
        else:
            for y, row in enumerate(visible):
                top = 16 + (3 - len(visible)) * 70 + y * 145
                for i, cat in enumerate(row):
                    left = 42 + 80 * (4 - len(row)) + 160 * i
                    self.portrait(panel, cat, top, x=left, size=90)
        if pages > 1:
            self.button((138, 538, 140, 32), "Previous", ("den", page - 1), enabled=page > 0)
            self.widgets.append(ui.text(self.window, (278, 535, 144, 40), f"{page + 1} / {pages}", centered=True))
            self.button((422, 538, 140, 32), "Next", ("den", page + 1), enabled=page + 1 < pages)
        self.button((20, 600, 150, 32), "To Camp", ("close",))
        if self.area in ("warrior_den_label", "leader_den_label"):
            leader = self.area == "leader_den_label"
            self.button((249, 600, 202, 32), "Clan business" if leader else "Your Clan’s work",
                        ("business", "LEADER_DEN" if leader else "WARRIOR_DEN"))
        if self.area == "nursery_label" and childhood.young(player):
            self.button((249, 600, 202, 32), "Nursery life", ("life",))

    def toy_panel(self, panel):
        import pygame
        from pygame_gui.elements import UIImage
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale
        from . import nest_play, wardrobe
        from .name_mentions import recorded_text

        kit = self.game.clan.your_cat
        row = kit.history.beginning[nest_play.PLAY][-1]
        self.portrait(panel, kit, 14, x=156)
        rect = ui_scale(pygame.Rect(413, 14, 96, 96))
        image = UIImage(rect, wardrobe.keepsake_icon(kit, row["item"], rect), manager=MANAGER, container=panel)
        self.widgets.append(image)
        self.widgets.append(ui.text(panel, (325, 112, 270, 42),
                                    escape(nest_play.label(row["item"]).capitalize()), small=True, centered=True))
        return recorded_text(row["text"], self.owner.all_cats, row["cats"], row["names"])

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
            if self.toy_text:
                body = self.toy_panel(panel)
                body += "<br><br><i>You can play again next week. Playing leaves your nursery choice free.</i>"
            elif self.past:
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
            if self.notice and not self.past and self.proposal and not self.proposal["completed"]:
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
        top = 151 if self.toy_text else 10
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
        elif self.past or self.notice:
            message = escape(self.notice)
            if self.past:
                message += ("<br>" if message else "") + "Select This week to go back to the nursery."
            self.widgets.append(
                ui.text(
                    self.window,
                    (22, 443, 650, 73),
                    message,
                )
            )
        callback = getattr(self.screen, "_ww_open_clan_activities", None)
        if callback:
            self.button((20, 538, 200, 32), "Clan plans", ("plans",))
        elif not self.past and self.game.clan.your_cat.moons >= 2:
            outing = optional_callback(self.game, "weekly.territory.secret")
            if outing and outing(self.owner, self.game):
                callback = optional_callback(self.game, "native.territory.open_map")
                if callback:
                    pending = optional_callback(self.game, "weekly.territory.invitation")
                    invite = pending and pending(self.owner, self.game)
                    self.button((20, 538, 200, 32), "Secret invitation!" if invite else "Sneak out", ("sneak",),
                                tooltip="Read a friend’s invitation." if invite else "Explore or patrol alone or with friends.")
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
        from .cosmetic_inventory import nest_items
        actor = self.game.clan.your_cat
        if nest_items(actor) and childhood.young(actor) and childhood.present(actor, self.owner, self.game):
            self.button((159, 606, 181, 32), "Back to choices" if self.toy_text else "Nest toy",
                        ("toy",), tooltip="Play once a week. You can still choose a nursery moment.")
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
        if action[0] == "toy":
            from . import nest_play
            if self.toy_text:
                self.toy_text = ""
            else:
                actor = self.game.clan.your_cat
                self.toy_text = nest_play.play(actor, self.owner, self.game)
                self.past = False
                self.notice = ""
                self.screen.save_button.reset_save()
                if hasattr(self.screen, "update_events_display"):
                    self.screen.update_display_events_lists()
                    self.screen.update_events_display()
            self.draw()
            return True
        self.toy_text = ""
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
        if action[0] == "sneak":
            open_map = optional_callback(self.game, "native.territory.open_map")
            if open_map:
                self.close()
                pending = optional_callback(self.game, "weekly.territory.invitation")
                open_map(self.screen, invite=pending and pending(self.owner, self.game))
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
                self.notice = "Choose Save to keep this memory when you leave the game."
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

from html import escape
from . import allegiance, refuge_escort
from .clan_relations import groups
from .hearing_jurisdiction import current_group, official
from .name_cards import set_context


def open_window(cat, native_window):
    from scripts.game_structure import game

    if cat is not game.clan.your_cat:
        return native_window(cat)
    return create_window(game)


def create_window(game):
    import pygame
    import pygame_gui
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.game_structure.game.settings import game_setting_get
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
    from scripts.ui.generate_button import get_button_dict, ButtonStyles
    from scripts.ui.scale import ui_scale
    from scripts.ui.windows.window_base_class import GameWindow

    class AllegianceWindow(GameWindow):
        def __init__(self):
            choices = len(groups(game.clan)) - 1
            self._ww_allegiance_height = 575
            super().__init__(
                ui_scale(
                    pygame.Rect(
                        75,
                        (700 - self._ww_allegiance_height) // 2,
                        650,
                        self._ww_allegiance_height,
                    )
                )
            )
            self.world, self.player, self.now = (
                game.clan,
                game.clan.your_cat,
                allegiance.tick(game),
            )
            self.owner = game.cat_class
            self.content, self.actions = [], {}
            self.page, self.destination, self.notice = 0, None, ""
            self.task_period, self.task_approach, self.task_plan = "daytime", None, None
            self.move_plan = None
            self.family_mode = False
            self.family_selection = None
            self.family_page = 0
            self.family_period = "dawn"
            self.parent_mode = False
            self.parent_page = 0
            self.parent_period = "daytime"
            self.draw()

        def text(self, rect, text, *, heading=False, centered=False, people=False):
            widget = UITextBoxTweaked(
                ("<b>" if heading else "")
                + escape(text).replace("\n", "<br>")
                + ("</b>" if heading else ""),
                ui_scale(pygame.Rect(rect)),
                manager=MANAGER,
                container=self,
                object_id="#text_box_30_horizcenter"
                if heading or centered
                else "#text_box_30_horizleft",
            )
            set_context(widget, people, whole=False)
            self.content.append(widget)
            return widget

        def button(self, rect, label, action, *, enabled=True):
            widget = UISurfaceImageButton(
                ui_scale(pygame.Rect(rect)),
                label,
                get_button_dict(ButtonStyles.SQUOVAL, rect[2:]),
                object_id="@buttonstyles_squoval",
                manager=MANAGER,
                container=self,
            )
            if not enabled:
                widget.disable()
            self.content.append(widget)
            self.actions[widget] = action
            return widget

        def current(self):
            return (
                game.clan is self.world
                and self.world.your_cat is self.player
                and allegiance.tick(game) == self.now
            )

        def draw(self):
            for widget in self.content:
                widget.kill()
            self.content.clear()
            self.actions.clear()
            height = self._ww_allegiance_height
            self.text((18, 5, 590, 36), "Join another Clan", heading=True)
            state = allegiance.read(self.player)
            self.revision = state["revision"]
            row = state["application"]
            if row is None and self.parent_mode:
                self.draw_parents()
                return
            if row is not None and self.family_mode:
                self.draw_family(row)
                return
            if row is None and self.destination is None:
                choices = [
                    key
                    for key in groups(self.world)
                    if key != current_group(self.player, self.world)
                    and allegiance.refuge_context(self.player, key, self.owner, game)
                    is not None
                ]
                pages = max(1, (len(choices) + 4) // 5)
                self.page = min(self.page, pages - 1)
                self.text(
                    (18, 48, 590, 72),
                    "If your Clan has been taken over, choose a Clan where you and a parent can ask for shelter."
                    if refuge_escort.is_kit(self.player)
                    else "To join your mate’s Clan, use Choose Mate and their joining trials. If your Clan has been taken over, you may quietly ask another leader for refuge.",
                )
                for index, group in enumerate(
                    choices[self.page * 5 : self.page * 5 + 5]
                ):
                    leader = official(self.owner, self.world, group, "leader")
                    self.button(
                        (24, 130 + index * 65, 590, 34),
                        allegiance.clan_label(self.world, group),
                        ("choose", group),
                    )
                    self.text(
                        (32, 164 + index * 65, 574, 28),
                        "Leader: "
                        + (str(leader.name) if leader else "No current leader"),
                        people=(leader,) if leader else False,
                    )
                if not choices:
                    self.text(
                        (24, 130, 590, 64),
                        "You and a parent can only ask for shelter during a takeover."
                        if refuge_escort.required(self.player)
                        else "There's nowhere to seek refuge right now. To join a mate, open Choose Mate.",
                    )
                if pages > 1:
                    self.button(
                        (160, height - 94, 100, 30),
                        "Previous",
                        ("page", -1),
                        enabled=self.page > 0,
                    )
                    self.text(
                        (270, height - 94, 100, 30),
                        f"{self.page + 1} / {pages}",
                        centered=True,
                    )
                    self.button(
                        (380, height - 94, 100, 30),
                        "Next",
                        ("page", 1),
                        enabled=self.page + 1 < pages,
                    )
            else:
                destination = row["destination"] if row else self.destination
                label = allegiance.clan_label(self.world, destination)
                reason = allegiance.eligibility(
                    self.player, destination, self.owner, game
                )
                lines = [label, ""]
                people = []
                if row is None:
                    leader = official(self.owner, self.world, destination, "leader")
                    if leader is not None:
                        people.append(leader)
                    shelter = refuge_escort.is_kit(self.player)
                    if not reason and not shelter:
                        reason = allegiance.contact_error(
                            self.player, leader, self.owner, game
                        )
                    lines += [
                        "Ask a parent to help you leave. You can plan together in camp before either of you speaks to the other Clan.",
                    ] if shelter else [
                        f"Quietly ask {leader.name if leader else 'the leader'} for refuge from the occupation.",
                        "You'll meet in private at night. Once you've finished the leader's task, you can decide whether to leave.",
                    ]
                    if refuge_escort.required(self.player):
                        self.button(
                            (24, height - 158, 590, 30),
                            "Ask a parent to accompany you",
                            ("parents",),
                        )
                        try:
                            parent = refuge_escort.party(
                                self.player, destination, self.owner, game
                            )[0]
                            people.append(parent)
                            lines += [
                                "Accompanying parent: "
                                + str(parent.name)
                                + (". You will meet the leader together at dusk."
                                   if shelter else ". They travel with you, wait nearby during the private plea, and must also be admitted before you leave together.")
                            ]
                        except ValueError:
                            pass
                    if str(
                        self.player.status.rank
                    ) == "deputy" and not allegiance.refuge_context(
                        self.player, destination, self.owner, game
                    ):
                        lines += [
                            "",
                            "Leaving gives up your deputyship. Cats in both Clans will lose substantial respect for abandoning the office.",
                        ]
                    self.button(
                        (24, height - 118, 285, 34),
                        "Plan with your parent" if shelter else "Request secret refuge",
                        ("request", destination),
                        enabled=not reason,
                    )
                    self.button(
                        (329, height - 118, 285, 34), "Choose another Clan", ("back",)
                    )
                else:
                    shelter = row["task"] == "shelter"
                    leader = self.owner.all_cats.get(row["leader"])
                    if leader is not None:
                        if not shelter:
                            lines += [f"Task set by {leader.name}."]
                        people.append(leader)
                    guide = self.owner.all_cats.get(row.get("guide"))
                    if guide is not None:
                        people.append(guide)
                    lines += [allegiance.task_text(row, self.owner, game), ""]
                    from . import refuge_family

                    family = []
                    care = ""
                    try:
                        family = refuge_family.selected_party(
                            self.player, row, self.owner, game
                        )
                        people.extend(family)
                        lines.append("Planning to go: " + ", ".join(str(cat.name) for cat in family))
                        care = refuge_family.care_error(self.player, row, family, self.owner, game)
                    except ValueError as error:
                        care = str(error)
                    staying = [
                        self.owner.all_cats[i]
                        for i, answer in row.get("family", {}).get("answers", {}).items()
                        if not answer["agreed"] and i in self.owner.all_cats
                    ]
                    if staying:
                        people.extend(staying)
                        lines.append("Staying behind: " + ", ".join(str(cat.name) for cat in staying))
                    if care and row["status"] not in ("passed", "family_review"):
                        lines.append(care)
                    self.button(
                        (24, height - 158, 285, 30),
                        "Family plans",
                        ("family",),
                    )
                    if row["status"] in ("passed", "family_review"):
                        current = official(self.owner, self.world, destination, "leader")
                        admission = row.get("family_admission", {})
                        refused = [
                            self.owner.all_cats[i] for i in admission.get("refused", ())
                            if i in self.owner.all_cats
                        ]
                        if refused and not shelter:
                            people.extend(refused)
                            names = ", ".join(str(cat.name) for cat in refused)
                            lines.append(f"{label} turned away {names}.")
                        # An approval covers this group and this leader only.
                        successor = current is not None and current.ID != row["leader"]
                        blocked = care or reason or allegiance.refuge_error(
                            self.player, row, self.owner, game
                        )
                        if not blocked:
                            try:
                                refuge_family.check_admission(row, family)
                                needs_answer = successor
                            except ValueError:
                                needs_answer = True
                            if needs_answer:
                                try:
                                    refuge_family.meeting_party(self.player, row, self.owner, game)
                                except ValueError as error:
                                    blocked = str(error)
                                else:
                                    self.button(
                                        (329, height - 158, 285, 30),
                                        "Meet the leader at dusk",
                                        ("family_review",),
                                    )
                        from . import refuge_move

                        self.move_plan = None
                        try:
                            self.move_plan = refuge_move.prepare(
                                self.player, row, self.owner, game
                            )
                            reason = ""
                        except ValueError as error:
                            reason = blocked or str(error)
                        if not shelter:
                            lines += ["Task completed."]
                        if self.move_plan is not None:
                            lines.append("Tonight: " + self.move_plan["location"]["name"])
                            if not shelter:
                                lines.append(f"Joining {label} means leaving your old Clan and giving up any deputyship.")
                        self.button(
                            (24, height - 118, 285, 34),
                            "Join " + label,
                            ("join",),
                            enabled=not reason,
                        )
                    else:
                        if row["status"] == "failed":
                            lines += ["The last attempt was unsuccessful.", ""]
                        from . import refuge_tasks

                        choices = refuge_tasks.CHOICES[row["task"]]
                        if self.task_approach not in {item[0] for item in choices}:
                            self.task_approach = choices[0][0]
                        choice = next(
                            item for item in choices if item[0] == self.task_approach
                        )
                        self.task_plan = None
                        try:
                            self.task_plan = refuge_tasks.prepare(
                                self.player,
                                row,
                                self.owner,
                                game,
                                period=self.task_period,
                                approach=self.task_approach,
                            )
                            reason = ""
                        except ValueError as error:
                            reason = str(error)
                        lines += [
                            "Time: "
                            + self.task_period.replace("daytime", "Day").title(),
                            "Approach: " + choice[1],
                            choice[2],
                        ]
                        if self.task_plan is not None:
                            lines += [
                                "Destination: " + self.task_plan["location"]["name"],
                                "Taking part: "
                                + ", ".join(self.task_plan["names"].values()),
                                "Estimated success: "
                                + str(round(self.task_plan["chance"] * 100))
                                + "%.",
                                "The estimate uses your relevant skill, experience, chosen approach and current ground conditions.",
                                "Beginning uses this time for the listed cats, including the receiving leader’s preparation and review.",
                            ]
                        self.button(
                            (24, height - 198, 285, 34),
                            "Time: "
                            + self.task_period.replace("daytime", "Day").title(),
                            ("task_time",),
                        )
                        self.button(
                            (329, height - 198, 285, 34),
                            "Change approach",
                            ("task_approach",),
                        )
                        self.button(
                            (24, height - 118, 285, 34),
                            "Begin task",
                            ("attempt",),
                            enabled=not reason,
                        )
                    self.button(
                        (329, height - 118, 285, 34), "Stay in my Clan", ("withdraw",)
                    )
                if reason:
                    lines += ["", reason]
                self.text(
                    (24, 52, 590, height - 290),
                    "\n".join(lines),
                    people=tuple(people) if people else False,
                )
            if self.notice:
                self.text((24, height - 84, 590, 40), self.notice)
            self.button((235, height - 44, 180, 30), "Back to profile", ("close",))

        def draw_parents(self):
            from . import refuge_escort, refuge_family

            choices = refuge_escort.options(self.player, self.owner, game)
            self.text(
                (24, 48, 590, 100),
                "Pick a time to talk in private. If your parent agrees, you'll ask the other Clan for shelter together."
                if refuge_escort.is_kit(self.player)
                else "Pick a time to talk in private. A parent needs to go with you each time you visit the other Clan. You'll keep your apprenticeship.",
            )
            pages = max(1, (len(choices) + 2) // 3)
            self.parent_page = min(self.parent_page, pages - 1)
            proof = allegiance.refuge_context(
                self.player, self.destination, self.owner, game
            )
            if proof is None:
                self.parent_mode = False
                self.destination = None
                self.notice = "You can no longer ask this Clan for shelter."
                return self.draw()
            escort = refuge_escort.saved(self.player) or {}
            for n, cat in enumerate(
                choices[self.parent_page * 3 : self.parent_page * 3 + 3]
            ):
                key = refuge_family.answer_key(
                    dict(secret_refuge=proof, destination=self.destination), cat.ID
                )
                answer = refuge_family._answers(self.player).get(key)
                chosen = (
                    escort.get("context") == proof
                    and escort.get("parent") == cat.ID
                    and escort["agreed"]
                )
                declined = answer and not answer["agreed"]
                if cat.not_working():
                    label = f"{cat.name} needs to recover"
                elif chosen:
                    label = f"{cat.name} is coming with you"
                elif declined:
                    label = f"{cat.name} wants to stay"
                else:
                    label = f"Ask {cat.name} to come with you"
                self.button(
                    (24, 164 + n * 58, 590, 34),
                    label,
                    ("ask_parent", cat.ID),
                    enabled=not (chosen or declined or cat.not_working()),
                )
            if not choices:
                self.text(
                    (24, 164, 590, 80),
                    "No known adult parent is currently present in your Clan. You cannot make this journey alone.",
                )
            if pages > 1:
                self.button(
                    (24, 359, 120, 30),
                    "Previous",
                    ("parent_page", -1),
                    enabled=self.parent_page > 0,
                )
            self.button(
                (214, 359, 230, 30),
                "Time: " + self.parent_period.replace("daytime", "Day").title(),
                ("parent_time",),
            )
            if pages > 1:
                self.button(
                    (494, 359, 120, 30),
                    "Next",
                    ("parent_page", 1),
                    enabled=self.parent_page + 1 < pages,
                )
            if self.notice:
                self.text((24, 411, 590, 60), self.notice)
            self.button((24, 503, 285, 30), "Back to refuge request", ("parent_back",))
            self.button((329, 503, 285, 30), "Back to profile", ("close",))

        def draw_family(self, row):
            from . import refuge_family

            if row.get("parent_escort") or refuge_escort.required(self.player):
                try:
                    escorts = refuge_escort.party(self.player, row["destination"], self.owner, game)
                    if not escorts or row.get("parent_escort") != escorts[0].ID:
                        raise ValueError("Your parent has changed. Review the request first.")
                except ValueError as error:
                    self.text((24, 48, 590, 120), str(error))
                    self.button((329, 503, 285, 30), "Back to request", ("family_back",))
                    return
            choices = refuge_family.options(self.player, self.owner, game)
            available = {item["id"] for item in choices}
            if self.family_selection is None:
                self.family_selection = set(row.get("family", {}).get("selected", ()))
            self.family_selection &= available
            mandatory = (
                {row["parent_escort"]}
                if row.get("parent_escort") in available
                else set()
            )
            self.family_selection |= mandatory
            self.text(
                (24, 48, 590, 80),
                "Your parent is coming with you. Pick any littermates who need to come too. Talk it over with your family before you leave."
                if row["task"] == "shelter"
                else "Pick who to invite, then choose a time to talk. Each kit needs a parent to go with them or stay behind with them.",
            )
            pages = max(1, (len(choices) + 3) // 4)
            self.family_page = min(self.family_page, pages - 1)
            people = []
            for n, item in enumerate(
                choices[self.family_page * 4 : self.family_page * 4 + 4]
            ):
                cat = self.owner.all_cats[item["id"]]
                people.append(cat)
                answer = refuge_family._answers(self.player).get(
                    refuge_family.answer_key(row, cat.ID)
                )
                status = (
                    "dependent kit"
                    if item["kind"] == "dependent kit"
                    else "agreed"
                    if answer and answer["agreed"]
                    else "declined"
                    if answer
                    else "not asked"
                )
                label = (
                    (
                        "Accompanying parent: "
                        if cat.ID in mandatory
                        else "Selected: "
                        if cat.ID in self.family_selection
                        else "Invite: "
                    )
                    + str(cat.name)
                    + " - "
                    + status
                )
                self.button(
                    (24, 137 + n * 57, 590, 34),
                    label,
                    ("family_toggle", cat.ID),
                    enabled=cat.ID not in mandatory,
                )
            if not choices:
                self.text(
                    (24, 150, 590, 80),
                    "No known relatives are currently available in your Clan.",
                )
            if pages > 1:
                self.button(
                    (24, 377, 120, 30),
                    "Previous",
                    ("family_page", -1),
                    enabled=self.family_page > 0,
                )
                self.text(
                    (24, 348, 590, 25),
                    str(self.family_page + 1) + " / " + str(pages),
                    centered=True,
                )
            self.button(
                (214, 377, 230, 30),
                "Time: " + self.family_period.replace("daytime", "Day").title(),
                ("family_time",),
            )
            if pages > 1:
                self.button(
                    (494, 377, 120, 30),
                    "Next",
                    ("family_page", 1),
                    enabled=self.family_page + 1 < pages,
                )
            names = ", ".join(
                str(self.owner.all_cats[i].name) for i in sorted(self.family_selection)
            )
            self.text(
                (24, 410, 590, 42),
                "Selected: " + (names or "travel alone"),
                people=tuple(self.owner.all_cats[i] for i in self.family_selection)
                if self.family_selection
                else False,
            )
            if self.notice:
                self.text((24, 453, 590, 48), self.notice)
            self.button(
                (24, 503, 285, 30),
                "Discuss at " + self.family_period.replace("daytime", "Day").title()
                if self.family_selection
                else "Choose to travel alone",
                ("family_discuss",),
            )
            self.button((329, 503, 285, 30), "Back to request", ("family_back",))

        def activate(self, action):
            if not self.current():
                self.kill()
                return
            key = action[0]
            kwargs = dict(
                expected_clan=self.world,
                expected_tick=self.now,
                expected_revision=self.revision,
            )
            try:
                if key == "close":
                    self.kill()
                    return
                if key == "choose":
                    self.destination = action[1]
                elif key == "parents":
                    self.parent_mode = True
                elif key == "parent_back":
                    self.parent_mode = False
                elif key == "parent_page":
                    self.parent_page += action[1]
                elif key == "parent_time":
                    periods = ("dawn", "daytime", "dusk")
                    self.parent_period = periods[
                        (periods.index(self.parent_period) + 1) % len(periods)
                    ]
                elif key == "ask_parent":
                    from .refuge_escort import ask

                    answer = ask(
                        game,
                        self.owner,
                        self.destination,
                        action[1],
                        period=self.parent_period,
                        **kwargs,
                    )
                    self.parent_mode = not answer["agreed"]
                    parent = self.owner.all_cats[action[1]]
                    self.notice = (
                        f"{parent.name} will go with you."
                        if answer["agreed"]
                        else f"{parent.name} wants to stay."
                    )
                    self.draw()
                    return
                elif key == "page":
                    self.page += action[1]
                elif key == "back":
                    self.destination = None
                elif key == "family":
                    self.family_mode = True
                    self.family_selection = None
                elif key == "family_back":
                    self.family_mode = False
                elif key == "family_toggle":
                    if action[1] in self.family_selection:
                        self.family_selection.remove(action[1])
                    else:
                        self.family_selection.add(action[1])
                elif key == "family_time":
                    periods = ("dawn", "daytime", "dusk", "night")
                    self.family_period = periods[
                        (periods.index(self.family_period) + 1) % len(periods)
                    ]
                elif key == "family_page":
                    self.family_page += action[1]
                elif key == "family_discuss":
                    from .refuge_family import discuss

                    discuss(
                        game,
                        self.owner,
                        sorted(self.family_selection),
                        period=self.family_period,
                        **kwargs,
                    )
                    self.family_mode = False
                elif key == "family_review":
                    from .refuge_family import review

                    review(game, self.owner, **kwargs)
                elif key == "request":
                    allegiance.request(game, self.owner, action[1], **kwargs)
                elif key == "task_time":
                    from .refuge_tasks import PERIODS

                    self.task_period = PERIODS[
                        (PERIODS.index(self.task_period) + 1) % len(PERIODS)
                    ]
                elif key == "task_approach":
                    from .refuge_tasks import CHOICES

                    choices = [
                        item[0]
                        for item in CHOICES[
                            allegiance.read(self.player)["application"]["task"]
                        ]
                    ]
                    self.task_approach = choices[
                        (choices.index(self.task_approach) + 1) % len(choices)
                    ]
                elif key == "attempt":
                    allegiance.attempt(
                        game,
                        self.owner,
                        period=self.task_period,
                        approach=self.task_approach,
                        expected_plan=self.task_plan,
                        **kwargs,
                    )
                elif key in ("join", "withdraw"):
                    allegiance.decide(
                        game,
                        self.owner,
                        join=key == "join",
                        expected_move=self.move_plan if key == "join" else None,
                        **kwargs,
                    )
                    self.destination = None
                    if key == "join":
                        from scripts.screens.enums import GameScreen

                        self.kill()
                        screen = game.all_screens[GameScreen.PROFILE]
                        screen.exit_screen()
                        screen.screen_switches()
                        return
                self.notice = ""
            except ValueError as error:
                self.notice = str(error)
            self.draw()

        def process_event(self, event):
            if not self.current():
                self.kill()
                return False
            if event.type == pygame_gui.UI_BUTTON_START_PRESS:
                action = self.actions.get(event.ui_element)
                if action and event.ui_element.is_enabled:
                    self.activate(action)
                    return True
            elif (
                event.type == pygame.KEYDOWN
                and event.key == pygame.K_ESCAPE
                and game_setting_get("keybinds")
            ):
                self.kill()
                return True
            return super().process_event(event)

    return AllegianceWindow()

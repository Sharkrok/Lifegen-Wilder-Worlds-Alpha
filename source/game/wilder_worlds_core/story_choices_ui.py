from . import feature_ui as ui, clan_cases, clan_stories, inquiry_ui, case_conversations
from .twoleg_food import tick
from .services import optional_callback


class Stories:
    mode = "records"

    def __init__(self, screen, game):
        import pygame
        from scripts.cat.cats import Cat
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow

        self.screen, self.game, self.owner = screen, game, Cat
        self.cat = screen.the_cat
        self.identity = (game.clan, game.clan.your_cat, self.cat, game._wilder_worlds_runtime)
        self.window = GameWindow(ui_scale(pygame.Rect(65, 44, 670, 612)))
        self.window.set_blocking(True)
        self.widgets = []
        self.page = "home"
        self.offset = 0
        self.victim = None
        self.request = None
        self.draw()

    def close(self):
        self.window.kill()
        self.screen._ww_profile_tools = None

    def choices(self):
        owner, game = self.owner, self.game
        waking = optional_callback(game, "native.dark_forest.waking")
        lessons = optional_callback(game, "native.remembrance.lessons")
        if self.page == "home":
            if lessons and next(lessons().choices(self.cat, owner, game), None):
                yield ("page", "legacy"), "Pass on a lesson", "Teach your apprentice something a late mentor taught you."
            if waking and next(waking().choices(self.cat, owner, game), None):
                label = "After the dream" if self.cat is game.clan.your_cat else "A bad dream"
                detail = ("Find a quiet spot to think about last night." if self.cat is game.clan.your_cat
                          else f"{self.cat.name} wants a word with you in private.")
                yield ("page", "waking"), label, detail
            from .clan_customs import active, recent, summary
            if active(game) or recent(game):
                yield ("page", "customs"), "Clan code", summary(game)
            if next(case_conversations.listeners(self.cat, owner, game), None):
                yield ("page", "council"), "Before the hearing", "Ask a Clanmate to hear you out before the council votes."
            if next(clan_stories.social_choices(self.cat, owner, game), None):
                yield ("page", "talk"), "Talk in camp", "Listen to a memory or change someone’s mind about this cat."
            if next(clan_stories.dream_choices(self.cat, owner, game), None):
                yield ("page", "dream"), "Dark Forest", "Meet this trainee in a dream."
            if next(clan_cases.cases(owner, game), None):
                yield ("page", "cases"), "Investigate", "Ask about a recent Clan death. You can follow one lead per case each week."
            yield ("page", "guide"), "Murder guide", "How attempts, discovery and investigations work."
        elif self.page == "talk":
            yield from clan_stories.social_choices(self.cat, owner, game)
        elif self.page == "council":
            for ticket, name, context in case_conversations.listeners(self.cat, owner, game):
                yield ("approach", ticket), name, context
        elif self.page == "request":
            for stance, label, words in case_conversations.options(self.request, owner):
                yield ("speak", stance), label, f"“{words}”"
        elif self.page == "legacy" and lessons:
            yield from lessons().choices(self.cat, owner, game)
        elif self.page == "waking" and waking:
            yield from waking().choices(self.cat, owner, game)
        elif self.page == "dream":
            yield from clan_stories.dream_choices(self.cat, owner, game)
        elif self.page == "cases":
            for cat, row in clan_cases.cases(owner, game):
                yield ("case", cat.ID), str(cat.name), f"{tick(game)-row['tick']} weeks ago · " + (
                    "Review findings" if row["closed"] else "Review notes and follow leads")


    def draw(self, notice=""):
        from .name_cards import set_context

        for widget in self.widgets:
            widget.kill()
        self.widgets.clear()
        self.actions = {}

        def add(widget):
            set_context(widget, False)
            self.widgets.append(widget)
            return widget

        if self.page in inquiry_ui.PAGES:
            inquiry_ui.draw(self, add, notice)
            return
        subject = self.cat
        title = {"home": "Clan stories", "review": "Clan code", "customs": "Clan code", "talk": "Talk in camp", "cases": "Recent deaths",
                 "guide": "Murder guide", "dream": "Dark Forest",
                 "council": "Before the hearing", "request": "A word in private", "reply": "A word in private",
                 "waking": "After the dream", "legacy": "Pass on a lesson",
                 "taught": "A lesson passed down"}[self.page]
        if self.page != "waking":
            add(ui.text(self.window, (22, 10, 610, 46), f"<b>{title}</b>", centered=True, heading=True))
        def button(rect, label, key):
            self.actions[add(ui.button(self.window, rect, label))] = key

        if self.page == "taught":
            lesson, pupil, text = self.taught
            lesson.show(self.window, add, self.game.clan.your_cat, pupil, text)
        elif self.page == "review":
            from .clan_customs import review

            details = review(self.owner, self.game, self.review_index, button, 136, 430)
            add(ui.text(self.window, (38, 75, 572, 332), ui.safe(notice or details)))
        elif self.page == "customs":
            from .clan_customs import active, recent, summary, RULES
            rules = [summary(self.game)] + [" · ".join(RULES[key]) for key in active(self.game)]
            if len(rules) == 1:
                rules.append("Your Clan has no rules in effect right now.")
            if recent(self.game):
                button((220, 484, 213, 35), "What happened?", ("review", 0))
            add(ui.text(self.window, (38, 75, 572, 393), ui.safe("\n\n".join(rules))))
        elif self.page == "guide":
            add(ui.text(self.window, (38, 75, 572, 450), ui.safe(clan_cases.GUIDE)))
        elif self.page == "reply":
            people = case_conversations.participants(self.request, self.owner)
            for cat, x in zip(people[:2], (133, 357)):
                add(ui.portrait(self.window, cat, x, 69, 158))
            answer = add(ui.text(self.window, (48, 268, 554, 235), ui.safe(self.result)))
            set_context(answer, people)
        else:
            lines = [] if self.page == "waking" else [str(subject.name)]
            if self.page == "request":
                lines = [case_conversations.prompt(self.request, self.owner)]
            elif self.page == "council":
                lines = [f"Who do you want to talk to about {subject.name}’s hearing?"]
            if self.page == "legacy" and not notice:
                lines.append("Which lesson do you want them to remember? You can choose one for each apprentice.")
            if self.page == "waking" and not notice:
                waking = optional_callback(self.game, "native.dark_forest.waking")
                if waking:
                    lines.append(waking().passage(subject, self.owner, self.game))
            if notice and not any(line.endswith(notice) for line in lines):
                lines.insert(1, notice)
            elif not notice and self.page == "home":
                lines.append("Open another cat’s records to see what you can do together.")
            choices = list(self.choices())
            rect = (30, 62, 590, 103)
            if self.page == "waking":
                actor = self.game.clan.your_cat
                other = subject if subject is not actor else None
                provider = optional_callback(self.game, "native.dark_forest.waking")
                if provider and subject is actor:
                    story = provider()
                    row = story.context(subject, self.owner, self.game) or {}
                    other = next((cat for cat in story.teachers(subject, self.owner, self.game)
                                  if cat.ID == row.get("listener")), None)
                if len(choices) <= 3:
                    self.list = None
                    top = 40 if choices else 104
                    add(ui.portrait(self.window, actor, 137 if other else 245, top, 160))
                    if other:
                        add(ui.portrait(self.window, other, 353, top, 160))
                    add(ui.text(self.window, (55, top+181, 540, 120), ui.safe("\n".join(lines))))
                    for n, (key, label, words) in enumerate(choices):
                        button = add(ui.button(self.window, (140, 346+n*55, 370, 38), label, tooltip=words))
                        self.actions[button] = key
                    self.back = add(ui.button(self.window, (220, 541, 213, 35), "Back"))
                    self.actions[self.back] = ("back",)
                    ui.focus(self.actions, ("back",))
                    return
                add(ui.portrait(self.window, actor, 17, 35))
                if other:
                    add(ui.portrait(self.window, other, 524, 35))
                rect = (128, 30, 394 if other else 475, 130)
            intro = add(ui.text(self.window, rect, ui.safe("\n".join(lines))))
            if self.page == "request":
                set_context(intro, case_conversations.participants(self.request, self.owner))
            elif self.page == "council":
                set_context(intro, (subject,))
            panel = add(ui.panel(self.window, (22, 175, 606, 347)))
            # Keep the number of live widgets small even for large Clans.
            self.offset = min(self.offset, max(0, (len(choices)-1)//8 * 8))
            if len(choices) > 8:
                for x, label, step in ((35, "Previous", -8), (470, "Next", 8)):
                    button = add(ui.button(self.window, (x, 541, 150, 35), label,
                                           enabled=0 <= self.offset + step < len(choices)))
                    self.actions[button] = ("move", step)
            visible = choices[self.offset:self.offset+8]
            self.list = ui.scroll(panel, (7, 7, 590, 333), max(333, len(visible)*85))
            for n, (key, label, words) in enumerate(visible):
                button = ui.button(self.list, (6, n*85+10, 207, 35), ui.fitted(label, 185), tooltip=label)
                set_context(button, False)
                self.actions[button] = key
                caption = ui.text(self.list, (226, n*85, 328, 81), ui.safe(words))
                if self.page in ("council", "request"):
                    ticket = key[1] if self.page == "council" else self.request
                    set_context(caption, case_conversations.participants(ticket, self.owner))
                else:
                    set_context(caption, False)
        self.back = add(ui.button(self.window, (220, 541, 213, 35), "Back to records" if self.page == "home" else "Back"))
        self.actions[self.back] = ("back",)
        ui.focus(self.actions, ("back",))

    def handle(self, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.switches import Switch, switch_set_value

        game = self.game
        if (self.identity != (game.clan, game.clan.your_cat, self.screen.the_cat, game._wilder_worlds_runtime)
                or getattr(game, "_ww_weekly_turn_processing", False)):
            self.close()
            return True
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.close()
            return True
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            if event.ui_element is self.window.back_button:
                self.close()
                return True
            key = self.actions.get(event.ui_element)
        else:
            key = ui.keyboard(event, self.actions, reveal=lambda c: ui.reveal(self.list, c) if self.list is not None and self.actions[c][0] not in ("back", "move", "answer", "review") else None)
        if not key:
            return True
        notice = ""
        try:
            if key[0] == "move":
                self.offset += key[1]
                self.draw()
                return True
            if self.page in inquiry_ui.PAGES:
                action = inquiry_ui.navigate(self, key)
                if action is not None:
                    if action[0] == "respond":
                        notice = clan_cases.answer(self.victim, self.row, self.speaker, action[1], self.owner, game)
                    else:
                        notice = clan_cases.act(self.victim, self.row, action, self.owner, game)
                    switch_set_value(Switch.saved_clan, False)
                    self.offset = 0
                    if self.page in ("interview", "answer"):
                        self.result, self.page = notice, "answer"
                    else:
                        self.page = "case"
                self.draw(notice)
                return True
            self.offset = 0
            if key[0] == "approach":
                self.request = key[1]
                self.page = "request"
            elif key[0] == "speak" and self.page == "request":
                self.result = case_conversations.speak(self.cat, self.request, key[1], self.owner, game)
                self.page = "reply"
                switch_set_value(Switch.saved_clan, False)
            elif key[0] == "back":
                if self.page == "home":
                    from .profile_tools_ui import ProfileTools
                    self.close()
                    self.screen._ww_profile_tools = ProfileTools(self.screen, game, "records")
                    return True
                self.page = {"review": "customs", "request": "council"}.get(self.page, "home")
            elif key[0] == "review":
                self.page, self.review_index = "review", key[1]
            elif key[0] == "answer":
                from .clan_customs import answer

                answer(self.owner, game, key)
                switch_set_value(Switch.saved_clan, False)
            elif key[0] == "page":
                self.page = key[1]
            elif key[0] == "case":
                for victim, row in clan_cases.cases(self.owner, game):
                    if victim.ID == key[1]:
                        self.victim, self.row, self.page = victim, row, "case"
                        break
            else:
                if self.page == "talk":
                    notice = clan_stories.converse(self.cat, key, self.owner, game)
                elif self.page == "legacy":
                    lessons = optional_callback(game, "native.remembrance.lessons")
                    if not lessons:
                        raise ValueError("There’s no lesson to pass on right now.")
                    lesson = lessons()
                    text = lesson.teach(self.cat, key, self.owner, game)
                    self.taught = (lesson, self.owner.all_cats[key[-1]], text)
                    self.page = "taught"
                elif self.page == "waking":
                    waking = optional_callback(game, "native.dark_forest.waking")
                    if not waking:
                        raise ValueError("The dream has faded.")
                    notice = waking().act(self.cat, key, self.owner, game)
                    if key[0] == "leave":
                        column = self.screen.profile_elements.get("cat_info_column2")
                        if column is not None:
                            column.set_text(self.screen.generate_column2(self.cat))
                elif self.page == "dream":
                    notice = clan_stories.dream(self.cat, key, self.owner, game)
                switch_set_value(Switch.saved_clan, False)
        except ValueError as exc:
            notice = str(exc)
        self.draw(notice)
        return True

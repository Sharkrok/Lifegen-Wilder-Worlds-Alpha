from functools import wraps
from html import escape
from math import ceil
from pathlib import Path
import os
import random

from wilder_worlds_core.camp_spacing import shortcut_rects
from wilder_worlds_core.hearing_jurisdiction import current_group, member
from .assessments import (
    ASSESSMENT_HISTORY,
    assessment_lead,
    delegate_assessment,
    delegation_leader,
    qualified_mentor,
    wt_fit,
)
from .training import scheduled as training_scheduled


def _provider(game, name):
    return game._wilder_worlds_runtime.get("the-warriors-path." + name)


def _actor(game):
    pair = _provider(game, "training-partner")(game)
    return pair, pair[1] if pair else game.clan.your_cat


def _group_pages(groups):
    groups_per_page = 6
    apprentices_per_group = 9
    groups = list(groups.items())
    pages = []
    for start in range(0, len(groups), groups_per_page):
        batch = groups[start : start + groups_per_page]
        longest = max(len(apprentices) for _, apprentices in batch)
        for offset in range(0, longest, apprentices_per_group):
            pages.append(
                [
                    (slot, mentor, apprentices[offset : offset + apprentices_per_group])
                    for slot, (mentor, apprentices) in enumerate(batch)
                    if len(apprentices) > offset
                ]
            )
    return pages or [[]]


def _assessment_wait(cat, game):

    state = (cat.history.beginning or {}).get(ASSESSMENT_HISTORY, {})
    if state.get("passed"):
        return "Assessment passed. The Clan holds the ceremony when the graduation requirements are met."
    if cat.moons < 10:
        return "The final assessment is available from 10 moons old."
    attempts = state.get("attempts", [])
    if getattr(game, "_ww_weekly_loop_enabled", False) is True:
        from integration.quarter_moon.clock import Calendar

        tick = Calendar.load(int(game.clan.age), game.clan._ww_weekly_clock).tick
        due = state.get("retry_week_tick", state.get("retry_moon", 0) * 4)
        if due > tick:
            left = due - tick
            return (
                f"{left} more "
                + ("week" if left == 1 else "weeks")
                + " of practice before another assessment."
            )
        if attempts and attempts[-1].get("week_tick", attempts[-1]["moon"] * 4) == tick:
            return "An assessment has already been attempted this week."
    else:
        if state.get("retry_moon", -1) > int(game.clan.age):
            return "More practice is needed before another assessment next moon."
        if attempts and attempts[-1]["moon"] == int(game.clan.age):
            return "An assessment has already been attempted this moon."
    return ""


class TrainingHollow:
    def __init__(self, game, on_change=None):
        from .activity_native import initialize

        initialize(game)
        self.game, self.page = game, 0
        self.clan, self.player = game.clan, game.clan.your_cat
        self.group = current_group(self.player, self.clan)
        self.runtime = game._wilder_worlds_runtime
        from .activities import tick

        self.week_tick = tick(game)
        self.on_change = on_change or self.mark_unsaved
        self.notice, self.confirm = "", None
        self.inspected_mentor = None
        self.report_origin = None
        self.keyboard_choice = None
        self.open_window()

    def open_window(self):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow

        self.content, self.actions = [], {}
        self.window = GameWindow(ui_scale(pygame.Rect(6, 6, 788, 675)))
        self.draw()

    def is_current(self):
        from .activities import tick

        return (
            self.game.clan is self.clan
            and self.clan.your_cat is self.player
            and self.group is not None
            and current_group(self.player, self.clan) == self.group
            and self.game._wilder_worlds_runtime is self.runtime
            and tick(self.game) == self.week_tick
        )

    def discard_changed_confirmation(self, pair, actor):
        if self.confirm is None:
            return False
        _, trainee, primary, secondary, moon, mentor = self.confirm
        if (
            actor is trainee
            and actor.skills.primary is primary
            and actor.skills.secondary is secondary
            and self.clan.age == moon
            and (pair[0] if pair else None) is mentor
        ):
            return False
        self.confirm = None
        self.notice = "Training changed. Review the exercise again."
        return True

    def close(self):
        if self.window.alive():
            self.window.kill()

    @staticmethod
    def mark_unsaved():
        from scripts.game_structure.game.switches import Switch, switch_set_value

        switch_set_value(Switch.saved_clan, False)

    def button(self, rect, text, action, enabled=True, *, style=None, tooltip=None):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.surface_image_button import UISurfaceImageButton
        from scripts.ui.generate_button import get_button_dict, ButtonStyles
        from scripts.ui.scale import ui_scale

        style = style or ButtonStyles.SQUOVAL
        images = dict(get_button_dict(style, rect[2:]))
        images["selected"] = images["hovered"]
        widget = UISurfaceImageButton(
            ui_scale(pygame.Rect(rect)),
            text,
            images,
            manager=MANAGER,
            container=self.window,
            object_id=f"@buttonstyles_{style.value}",
            tool_tip_text=tooltip,
        )
        if not enabled:
            widget.disable()
        self.content.append(widget)
        self.actions[widget] = action
        return widget

    def text(self, rect, text, *, centered=False, bold=False):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
        from scripts.ui.scale import ui_scale

        html = escape(text).replace("\n", "<br>")
        if bold:
            html = "<b>" + html + "</b>"
        widget = UITextBoxTweaked(
            html,
            ui_scale(pygame.Rect(rect)),
            manager=MANAGER,
            container=self.window,
            object_id="#text_box_30_horizcenter"
            if centered
            else "#text_box_30_horizleft",
        )
        self.content.append(widget)
        return widget

    def image(self, rect, surface):
        import pygame
        import pygame_gui
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale

        scaled = ui_scale(pygame.Rect(rect))
        widget = pygame_gui.elements.UIImage(
            scaled,
            pygame.transform.scale(surface, scaled.size),
            manager=MANAGER,
            container=self.window,
        )
        self.content.append(widget)

    def training_cat(self, rect, mentor, cat):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.sprite_button import UISpriteButton
        from scripts.ui.scale import ui_scale

        sprite = UISpriteButton(
            ui_scale(pygame.Rect(rect)),
            cat.sprite,
            cat_object=cat,
            container=self.window,
            manager=MANAGER,
            starting_height=2,
            tool_tip_text=escape(str(cat.name)),
        )
        self.content.append(sprite)
        self.actions[sprite.button] = ("inspect", mentor, cat)
        self.cat_rects[sprite.button] = rect

    def assessment_targets(self):
        rank = str(self.player.status.rank)
        if rank == "apprentice":
            return [self.player]
        if self.player.dead:
            return []
        owner = self.game.cat_class
        candidates = [
            cat
            for cat in owner.all_cats_list
            if member(cat, self.group) and str(cat.status.rank) == "apprentice"
        ]
        own = [cat for cat in candidates if cat.mentor == self.player.ID]
        if rank != "leader":
            return own
        return own + [
            cat
            for cat in candidates
            if cat not in own
            and cat.moons >= 10
            and assessment_lead(cat, self.game, owner)[1] is self.player
        ]

    def draw_assessment(self, pair, content_x, content_width):
        targets = self.assessment_targets()
        if not targets:
            return ""
        selected = getattr(self.game, "_wt_apprentice", None)
        index = next((i for i, cat in enumerate(targets) if cat.ID == selected), None)
        if index is None:
            index = targets.index(pair[1]) if pair and pair[1] in targets else 0
        target = targets[index]
        if len(targets) > 1:
            self.button(
                (content_x + content_width - 230, 490, 230, 30),
                "Next apprentice",
                ("next", targets[(index + 1) % len(targets)].ID),
            )
        owner = self.game.cat_class
        mentor, assessor, reason = assessment_lead(target, self.game, owner)
        substitute = delegation_leader(target, self.game, owner)
        notice = _assessment_wait(target, self.game)
        if not notice and substitute is not None:
            if assessor is substitute:
                notice = f"{substitute.name} has permission to assess {target.name}."
            else:
                notice = (
                    f"Ask {substitute.name} to assess {target.name} while you recover."
                )
                self.button(
                    (content_x, 490, 240, 30),
                    "Ask Clan leader",
                    ("delegate", target.ID),
                )
            return notice

        own_assessment = target is self.player
        if not notice and (
            assessor is None or (not own_assessment and assessor is not self.player)
        ):
            if (
                qualified_mentor(mentor, target)
                and mentor.illnesses
                and assessor is None
            ):
                notice = (
                    f"{mentor.name} is too sick to lead. Their Clan leader can stand in "
                    "with their permission."
                )
            else:
                notice = f"There is no available assessor for {target.name}."
        if not notice and not wt_fit(target, self.game):
            notice = f"{target.name} needs to be fit before taking the assessment."
        self.button(
            (content_x, 490, 240, 30),
            "Take assessment" if own_assessment else "Assess apprentice",
            ("assess", target.ID),
            not notice,
        )
        if not notice and reason == "mentor_died":
            return f"After {mentor.name}’s death, {assessor.name} will assess {target.name}."
        if not notice and reason == "mentor_approved_while_sick":
            return f"{mentor.name} has asked {assessor.name} to assess {target.name} while they recover."
        if (
            not notice
            and not own_assessment
            and (not pair or target is not pair[1] or len(targets) > 1)
        ):
            return f"Final assessment for {target.name}."
        return notice

    def draw(self):
        from scripts.game_structure.game.settings import game_setting_get
        from scripts.game_structure.image_cache import load_image
        from scripts.ui.generate_button import ButtonStyles
        from scripts.ui.icon import Icon

        for widget in self.content:
            widget.kill()
        self.content.clear()
        self.actions.clear()
        self.cat_rects = {}
        self.focus_frame = None
        self.report_body = None
        content_x, content_width = 14, 730
        self.text((30, 5, 708, 34), "Training hollow", centered=True, bold=True)
        season = str(self.game.clan.current_season).lower().replace("-", "")
        if season not in ("newleaf", "greenleaf", "leaffall", "leafbare"):
            season = "greenleaf"
        resources = (
            Path(os.environ.get("WILDER_WORLDS_RESOURCE_DIR", ".")) / "resources"
        )
        scene = (content_x, 42, content_width, 336)
        art = resources / "wilder-worlds" / "training-hollow" / (season + ".png")
        if art.is_file():
            self.image(scene, load_image(str(art)))
        else:
            theme = "dark" if game_setting_get("dark mode") else "light"
            native = (
                resources
                / "images/camp_bg/clancat/forest"
                / f"{season}_camp1_{theme}.png"
            )
            if native.is_file():
                background = load_image(str(native))

                crop = background.get_rect()
                height = min(crop.height, crop.width * scene[3] // scene[2])
                crop = crop.inflate(0, height - crop.height)
                self.image(scene, background.subsurface(crop))
        pairs = _provider(self.game, "training-pairs")(self.game)
        drills = _provider(self.game, "training-drills")()
        groups = {}
        for mentor, apprentice in pairs:
            groups.setdefault(mentor, []).append(apprentice)
        group_pages = _group_pages(groups)
        pages = len(group_pages)
        self.page = max(0, min(self.page, pages - 1))
        visible = group_pages[self.page]
        for index, mentor, apprentices in visible:
            center = 132 + (index % 3) * 246
            top = 85 + (index // 3) * 140
            cats = [mentor, *apprentices]
            columns = min(len(cats), 5)
            stride = min(65, 224 // columns, 110 // ceil(len(cats) / columns))
            for offset, cat in enumerate(cats):
                row, column = divmod(offset, columns)
                row_size = min(columns, len(cats) - row * columns)
                x = center - row_size * stride // 2 + column * stride
                size = stride - 4
                self.training_cat((x + 2, top + row * stride, size, size), mentor, cat)
        mentor = self.inspected_mentor
        if any(leader is mentor for _, leader, _ in visible):
            self.draw_report(mentor, groups[mentor], drills, content_x, content_width)
        else:
            self.inspected_mentor = self.report_origin = None
            self.draw_training(drills, content_x, content_width)
        self.button((content_x, 615, 125, 30), "Back to camp", ("close",))
        self.button(
            (310, 615, 34, 34),
            Icon.ARROW_LEFT,
            ("page", -1),
            self.page > 0,
            style=ButtonStyles.ICON,
            tooltip="Previous page",
        )
        self.text((350, 615, 100, 34), f"{self.page + 1} / {pages}", centered=True)
        self.button(
            (456, 615, 34, 34),
            Icon.ARROW_RIGHT,
            ("page", 1),
            self.page + 1 < pages,
            style=ButtonStyles.ICON,
            tooltip="Next page",
        )
        if game_setting_get("keybinds"):
            self.focus_action(self.keyboard_choice)
            hint = "Tab / arrows. Enter."
            if self.report_body is not None and self.report_body.scroll_bar is not None:
                hint = "PgUp / PgDn to read."
            self.text((525, 613, 210, 40), hint)
        else:
            self.keyboard_choice = None

    def draw_report(self, mentor, apprentices, drills, x, width):
        from integration.quarter_moon.clock import Calendar

        clock = Calendar.load(
            self.clan.age, getattr(self.clan, "_ww_weekly_clock", None)
        )
        from .activities import assigned

        plan = assigned(mentor, self.game)
        ambient = (
            plan["focus"] if plan is not None and plan["kind"] == "training" else ""
        )
        valid_drills = {label for label, _ in drills}
        trainee_drills = []
        for cat in apprentices:
            lesson = (cat.history.beginning or {}).get("training_hollow")
            focus = ambient
            if (
                isinstance(lesson, dict)
                and lesson.get("week_tick") == clock.tick
                and lesson.get("mentor") == str(mentor.ID)
                and isinstance(lesson.get("focus"), str)
                and lesson["focus"] in valid_drills
            ):
                focus = lesson["focus"]
            trainee_drills.append((cat.name, focus))
        drills_shown = list(dict.fromkeys(focus for _, focus in trainee_drills))
        lines = [
            f"Led by {mentor.name}",
            "Training: " + ", ".join(drills_shown),
            "",
            "Apprentices",
        ]
        lines.extend(
            f"{name} ({focus})" if len(drills_shown) > 1 else str(name)
            for name, focus in trainee_drills
        )
        self.text((x, 382, width, 30), "Training patrol", bold=True)
        self.report_body = self.text((x, 416, width, 182), "\n".join(lines))
        self.button((x + 140, 615, 125, 30), "Close report", ("close-report",))

    def draw_training(self, drills, content_x, content_width):
        pair, actor = _actor(self.game)
        from .activities import assigned
        from .training import scheduled

        weekly = scheduled(self.game)
        plan = assigned(actor, self.game) if weekly else None
        self.discard_changed_confirmation(pair, actor)
        available = _provider(self.game, "training-availability")(actor, self.game)
        solo = (
            not weekly
            and pair is None
            and str(actor.status.rank) in ("warrior", "leader", "deputy")
            and available
        )
        ready = bool(pair) or solo
        heading = (
            str(pair[0].name) + " is training with " + str(actor.name) + "."
            if pair
            else str(actor.name) + " can practice alone."
            if solo
            else "There is no available training partner."
        )
        duty_summary = _provider(self.game, "duty-summary")
        if duty := duty_summary(actor, self.game):
            heading = duty
        elif pair is None and str(actor.status.rank) == "apprentice":
            mentor = self.game.cat_class.all_cats.get(actor.mentor)
            if (
                mentor is not None
                and mentor.status.group_ID == actor.status.group_ID
                and (mentor_duty := duty_summary(mentor, self.game))
            ):
                heading = (
                    f"Your mentor {mentor.name} cannot train with you. {mentor_duty}"
                )
            elif plan is not None:
                heading = (
                    "Your assignment this week: "
                    + plan["focus"]
                    + ". Open This week to see or ask about planned outings."
                )
        self.text((content_x, 390, content_width, 58), heading)
        done = (
            plan["status"] == "completed"
            if plan is not None
            else (actor.history.beginning or {}).get("training_hollow", {}).get("moon")
            == int(self.game.clan.age)
        )
        width = (content_width - 10 * (len(drills) - 1)) // max(1, len(drills))
        for index, (label, path) in enumerate(drills):
            skill = next(
                (
                    s
                    for s in (actor.skills.primary, actor.skills.secondary)
                    if s is not None and s.path == path
                ),
                None,
            )
            replace = (
                skill is None
                and actor.skills.primary is not None
                and actor.skills.secondary is not None
            )
            title = ("Learn " if replace and not weekly else "") + label
            if (
                not weekly
                and replace
                and self.confirm is not None
                and self.confirm[0] == label
            ):
                title = "Confirm " + label
            self.button(
                (content_x + index * (width + 10), 450, width, 30),
                title,
                ("train", label, replace),
                ready
                and not done
                and (
                    plan is None
                    or label == plan["focus"]
                    or plan["leader"] == self.player.ID
                )
                and (skill is None or skill.points < skill.point_range[1]),
            )
        assessment_notice = self.draw_assessment(pair, content_x, content_width)
        explanation = ""
        if done:
            explanation = (
                "Your session is complete for this week. You can stay and watch."
                if plan is not None
                else "Your session is complete for this moon. You can stay and watch."
            )
        elif ready:
            explanation = (
                "Review the planned lesson and expected gains before starting. Existing specialties are kept."
                if plan is not None
                else "Choose one exercise per moon. Learning a new drill can replace your secondary skill."
            )
        details = self.notice or "\n".join(
            line for line in (explanation, assessment_notice) if line
        )
        self.text((content_x, 530, content_width, 80), details)

    def keyboard_controls(self):
        return {
            action: widget
            for widget, action in self.actions.items()
            if widget.visible and widget.is_enabled
        }

    def focus_action(self, action):
        from scripts.game_structure.screen_settings import MANAGER

        controls = self.keyboard_controls()
        previous = controls.get(self.keyboard_choice)
        if previous is not None:
            previous.unselect()
        if self.focus_frame is not None:
            self.focus_frame.kill()
            self.content.remove(self.focus_frame)
            self.focus_frame = None
        focused = controls.get(action)
        self.keyboard_choice = action if focused is not None else None
        if focused is None:
            return
        MANAGER.set_focus_set(focused.get_focus_set())
        focused.select()
        if focused in self.cat_rects:
            import pygame
            import pygame_gui
            from scripts.ui.generate_box import BoxStyles, get_box
            from scripts.ui.scale import ui_scale

            rect = pygame.Rect(self.cat_rects[focused]).inflate(4, 4)
            self.focus_frame = pygame_gui.elements.UIImage(
                ui_scale(rect.copy()),
                get_box(BoxStyles.SELECTION_BOX, rect.size),
                manager=MANAGER,
                container=self.window,
            )
            self.content.append(self.focus_frame)

    def handle_key(self, event):
        import pygame
        from scripts.game_structure.game.settings import game_setting_get

        modifiers = getattr(event, "mod", 0)
        if not game_setting_get("keybinds") or modifiers & (
            pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_GUI
        ):
            return
        if event.key == pygame.K_ESCAPE:
            if self.report_body is not None:
                self.activate(("close-report",))
            elif self.confirm is None:
                self.close()
            else:
                self.confirm, self.notice, self.keyboard_choice = None, "", None
                self.draw()
            return
        controls = self.keyboard_controls()
        if not controls:
            return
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
            order = tuple(controls)
            if self.keyboard_choice in controls:
                offset = -1 if backwards else 1
                index = (order.index(self.keyboard_choice) + offset) % len(order)
            else:
                index = -1 if backwards else 0
            self.focus_action(order[index])
        elif (
            event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
            and self.keyboard_choice in controls
        ):
            self.activate(self.keyboard_choice)
        elif (
            event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN)
            and self.report_body is not None
        ):
            if (bar := self.report_body.scroll_bar) is not None:
                direction = 1 if event.key == pygame.K_PAGEDOWN else -1
                bar.set_scroll_from_start_percentage(
                    bar.start_percentage + direction * bar.visible_percentage
                )

    def handle(self, event):
        import pygame
        import pygame_gui

        if not self.is_current():
            self.close()
            return
        if event.type == pygame.KEYDOWN:
            self.handle_key(event)
        elif event.type == pygame_gui.UI_BUTTON_START_PRESS:
            action = self.actions.get(event.ui_element)
            if action and event.ui_element.is_enabled:
                self.activate(action)

    def activate(self, action):
        from scripts.game_structure.game.settings import game_setting_get

        kind = action[0]
        if (
            kind == "inspect"
            and self.inspected_mentor is action[1]
            and self.report_body is not None
        ):
            self.report_origin = action
            self.focus_action(
                ("close-report",) if game_setting_get("keybinds") else None
            )
            return
        self.keyboard_choice = None
        if kind == "inspect":
            self.inspected_mentor, self.report_origin = action[1], action
            self.keyboard_choice = ("close-report",)
            self.draw()
            return
        if kind == "close-report":
            self.keyboard_choice = self.report_origin
            self.inspected_mentor = self.report_origin = None
            self.draw()
            return
        self.inspected_mentor = self.report_origin = None
        if kind == "close":
            self.close()
            return
        if kind == "page":
            self.page += action[1]
        elif kind == "train":
            _, label, replace = action
            pair, actor = _actor(self.game)
            if pair is not None and training_scheduled(self.game):
                from . import activities

                row = activities.assigned(actor, self.game)
                if row is not None and row["kind"] == "training":
                    if row["focus"] != label:
                        if row["leader"] != self.player.ID:
                            self.notice = "Your mentor has chosen " + row["focus"] + "."
                            self.draw()
                            return
                    try:
                        self.open_lesson(row, focus=label)
                    except (ValueError, RuntimeError) as error:
                        self.notice = str(error)
                        self.draw()
                    return
            if self.discard_changed_confirmation(pair, actor):
                self.draw()
                return
            if replace and (self.confirm is None or self.confirm[0] != label):
                self.confirm = (
                    label,
                    actor,
                    actor.skills.primary,
                    actor.skills.secondary,
                    self.clan.age,
                    pair[0] if pair else None,
                )
                self.notice = (
                    "This will replace "
                    + str(actor.name)
                    + "'s secondary skill. Choose Confirm to continue."
                )
            else:
                changed, self.notice = _provider(self.game, "training-session")(
                    self.game, label, learn=replace
                )
                if changed:
                    self.on_change()
                self.confirm = None
        else:
            self.confirm, self.notice = None, ""
            if kind == "next":
                self.game._wt_apprentice = action[1]
            elif kind == "delegate":
                owner = self.game.cat_class
                target = owner.fetch_cat(action[1])
                if target is not None:
                    changed, self.notice = delegate_assessment(target, self.game, owner)
                    if changed:
                        self.on_change()
            elif kind == "assess":
                actor = self.game.cat_class.fetch_cat(action[1])
                if actor is not None:
                    if actor is self.player and getattr(
                        self.game, "_ww_weekly_loop_enabled", False
                    ):
                        self.open_assessment()
                        return
                    before = len(
                        (actor.history.beginning or {})
                        .get(ASSESSMENT_HISTORY, {})
                        .get("attempts", [])
                    )
                    _, self.notice = _provider(self.game, "assessment")(
                        actor, self.game, manual=True
                    )
                    after = len(
                        (actor.history.beginning or {})
                        .get(ASSESSMENT_HISTORY, {})
                        .get("attempts", [])
                    )
                    if after != before:
                        self.on_change()
        self.draw()


def install_camp(screen_class):

    if screen_class.__dict__.get("_ww_training_hollow_installed", False):
        return
    from scripts.game_structure import game
    from scripts.game_structure.game.settings import game_setting_get
    from integration.core_features.modal import restore_focus

    def close(screen):
        hollow = getattr(screen, "_ww_training_hollow", None)
        screen._ww_training_hollow = None
        if hollow is not None:
            hollow.close()
        button = getattr(screen, "_ww_training_button", None)
        screen._ww_training_button = None
        if button is not None:
            button.kill()

    def bind_window(screen, hollow):
        window = hollow.window
        native_kill = window.kill
        screen._ww_training_hollow = hollow
        from .assessment_ui import open_window as open_assessment

        hollow.open_assessment = lambda: open_assessment(screen, game)

        def open_lesson(row, *, focus=None):
            from .lesson_briefing import open_window

            open_window(
                screen,
                game.cat_class,
                game,
                row,
                focus=focus,
                close_origin=hollow.close,
            )

        hollow.open_lesson = open_lesson

        def kill():
            native_kill()
            if (
                getattr(screen, "_ww_training_hollow", None) is hollow
                and hollow.window is window
            ):
                screen._ww_training_hollow = None
                if game_setting_get("keybinds") and hollow.is_current():
                    restore_focus(screen._ww_training_button or screen.menu_buttons["dens"].parent_button)

        window.kill = kill

    original_enter = screen_class.screen_switches

    @wraps(original_enter)
    def enter(screen, *args, **kwargs):
        close(screen)
        result = original_enter(screen, *args, **kwargs)
        request = game.__dict__.pop("_ww_training_hollow_request", None)
        if request == (game.clan, game.clan.your_cat):
            bind_window(screen, TrainingHollow(game, on_change=screen.save_button.reset_save))
        rect = shortcut_rects(game).get("training")
        if rect is None:
            return result
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.elements.surface_image_button import UISurfaceImageButton
        from scripts.ui.generate_button import ButtonStyles, get_button_dict

        screen._ww_training_button = UISurfaceImageButton(
            ui_scale(pygame.Rect(rect)),
            "Training hollow",
            get_button_dict(ButtonStyles.SQUOVAL, (155, 28)),
            object_id="@buttonstyles_squoval",
        )
        return result

    original_handle = screen_class.handle_event

    @wraps(original_handle)
    def handle(screen, event):
        import pygame
        import pygame_gui

        hollow = getattr(screen, "_ww_training_hollow", None)
        if hollow is not None:
            if hollow.window.alive():
                hollow.handle(event)
                return
            screen._ww_training_hollow = None
        button = getattr(screen, "_ww_training_button", None)
        if button is not None and button.visible and button.is_enabled:
            clicked = (
                event.type == pygame_gui.UI_BUTTON_PRESSED
                and event.ui_element is button
            )
            activated = (
                event.type == pygame.KEYDOWN
                and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
                and game_setting_get("keybinds")
                and button.is_focused
            )
            if (clicked or activated) and current_group(
                game.clan.your_cat, game.clan
            ) is not None:
                bind_window(
                    screen,
                    TrainingHollow(game, on_change=screen.save_button.reset_save),
                )
                return
        return original_handle(screen, event)

    original_exit = screen_class.exit_screen

    @wraps(original_exit)
    def exit_screen(screen, *args, **kwargs):
        close(screen)
        return original_exit(screen, *args, **kwargs)

    original_prepare = getattr(screen_class, "display_change_prepare_rebuild", None)
    original_rebuild = getattr(screen_class, "display_change_rebuild", None)

    def prepare_rebuild(screen, state):
        if original_prepare is not None:
            original_prepare(screen, state)
        hollow = getattr(screen, "_ww_training_hollow", None)
        if hollow is not None and hollow.window.alive() and hollow.is_current():
            from integration.core_features.journal_ui import reading_position

            position = (
                reading_position(hollow.report_body)
                if hollow.report_body is not None
                else None
            )
            state["ww_training_hollow"] = hollow, position
        elif (
            game_setting_get("keybinds")
            and (button := getattr(screen, "_ww_training_button", None)) is not None
        ):
            state["ww_training_button_focus"] = button.is_focused

    def rebuild(screen, state):
        if original_rebuild is None:
            screen.screen_switches()
        else:
            original_rebuild(screen, state)
        saved = state.pop("ww_training_hollow", None)
        if saved is None:
            if state.pop("ww_training_button_focus", False) and game_setting_get(
                "keybinds"
            ):
                restore_focus(screen._ww_training_button)
            return
        hollow, position = saved
        if hollow.is_current():
            hollow.on_change = screen.save_button.reset_save
            hollow.open_window()
            if position is not None and hollow.report_body is not None:
                from integration.core_features.journal_ui import (
                    restore_reading_position,
                )

                restore_reading_position(hollow.report_body, position)
            bind_window(screen, hollow)

    screen_class.screen_switches = enter
    screen_class.handle_event = handle
    screen_class.exit_screen = exit_screen
    screen_class.display_change_prepare_rebuild = prepare_rebuild
    screen_class.display_change_rebuild = rebuild
    screen_class._ww_training_hollow_installed = True
    screen_class._ww_open_training_hollow = lambda screen: bind_window(
        screen, TrainingHollow(game, on_change=screen.save_button.reset_save)
    )

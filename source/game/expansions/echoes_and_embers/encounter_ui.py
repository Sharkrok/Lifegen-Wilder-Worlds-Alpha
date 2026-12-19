from html import escape
from . import intrigue_ui
import json
import logging
from . import (
    vengeance_asylum_handoff,
    encounters,
    mentorship,
    spirit_loss,
    vengeance_escape_ui,
    vengeance_recruitment_ui,
    vengeance_player_origin,
    vengeance_player_asylum,
    vengeance_player_influence,
    vengeance_player_recruiter,
    vengeance_player_plot,
    vengeance_player_office,
    vengeance_player_extra,
    vengeance_player_assault,
    vengeance_player_aid,
)

LOG = logging.getLogger(__name__)


def token(game):
    clan = getattr(game, "clan", None)
    if clan is None:
        return None
    if getattr(game, encounters.FAILED, None) is clan:
        return (id(clan), "recovery")
    player = clan.your_cat
    plan = (player.history.beginning or {}).get("brook_df_encounter", {}).get("pending")
    return (
        (
            intrigue_ui.token(game)
            or vengeance_asylum_handoff.token(game)
            or vengeance_escape_ui.token(game)
            or vengeance_player_origin.token(game)
            or vengeance_player_asylum.token(game)
            or vengeance_player_influence.token(game)
            or vengeance_player_recruiter.token(game)
            or vengeance_player_plot.token(game)
            or vengeance_player_office.token(game)
            or vengeance_player_extra.token(game)
            or vengeance_player_assault.token(game)
            or vengeance_player_aid.token(game)
            or vengeance_recruitment_ui.token(game)
        )
        if plan is None
        else (id(clan), id(player), json.dumps(plan, sort_keys=True))
    )


def worker_busy(screen, game):
    worker = getattr(screen, "events_thread", None)
    return (worker is not None and worker.is_alive()) or getattr(
        game, "_ww_weekly_turn_processing", False
    )


def another_window():
    import pygame_gui
    from scripts.game_structure.screen_settings import MANAGER

    return any(
        isinstance(widget, pygame_gui.elements.UIWindow)
        and widget.alive()
        and widget.visible
        for widget in MANAGER.get_root_container().elements
    )


def button(container, rect, label):
    import pygame
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.generate_button import get_button_dict, ButtonStyles

    images = dict(get_button_dict(ButtonStyles.SQUOVAL, rect[2:]))
    images["selected"] = images["hovered"]
    return UISurfaceImageButton(
        ui_scale(pygame.Rect(rect)),
        label,
        images,
        object_id="@buttonstyles_squoval",
        container=container,
        manager=MANAGER,
    )


def attach(screen, game):
    close(screen)
    screen._ww_embers_dismissed = None
    screen._ww_embers_encounter_entry = button(
        screen.event_screen_container, (61, 635, 150, 30), "Dark Forest"
    )
    refresh(screen, game, automatic=False)


def close(screen):
    current = getattr(screen, "_ww_embers_encounter_window", None)
    if current is not None:
        current.close(dismiss=False)
    entry = getattr(screen, "_ww_embers_encounter_entry", None)
    if entry is not None:
        entry.kill()
        screen._ww_embers_encounter_entry = None


def display_state(screen):
    current = getattr(screen, "_ww_embers_encounter_window", None)
    dismissed = getattr(screen, "_ww_embers_dismissed", None)
    if current is None or not current.same_frame():
        return dismissed, None, None, None
    scrollbar = current.text.scroll_bar
    scroll = scrollbar.start_percentage if scrollbar is not None else None
    focus = current.keyboard_focus, getattr(current.request, "context", None)
    return dismissed, current.value, scroll, focus


def restore_display(screen, game, state):
    if state is None:
        return
    from scripts.game_structure.game.settings import game_setting_get

    dismissed, opened, scroll, focus = state
    value = token(game)
    if value is None:
        return
    if dismissed == value:
        screen._ww_embers_dismissed = dismissed
    if opened != value:
        return
    current = open_window(screen, game)
    if current is None:
        return
    if scroll is not None and current.text.scroll_bar is not None:
        current.text.scroll_bar.set_scroll_from_start_percentage(scroll)
    if game_setting_get("keybinds"):
        action, context = focus
        if context == getattr(current.request, "context", None):
            current.focus_action(action)


def open_window(screen, game):
    if worker_busy(screen, game) or another_window():
        return None
    if getattr(screen, "_ww_embers_encounter_window", None) is not None:
        return None
    value = token(game)
    if value is None:
        return None
    current = EncounterWindow(screen, game, value)
    screen._ww_embers_encounter_window = current
    return current


def refresh(screen, game, automatic=True):
    entry = getattr(screen, "_ww_embers_encounter_entry", None)
    if entry is None:
        return
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None or mentorship.OWNER not in runtime.selected:
        current = getattr(screen, "_ww_embers_encounter_window", None)
        if current is not None:
            current.close(dismiss=False)
        entry.hide()
        return

    if worker_busy(screen, game):
        entry.disable()
        return
    value = token(game)
    current = getattr(screen, "_ww_embers_encounter_window", None)
    if current is not None and not current.same_frame():
        current.close()
        current = None
    if value is None:
        entry.hide()
        return
    entry.show()
    entry.set_text(
        "Recover save"
        if value[-1] == "recovery"
        else "Family escape"
        if vengeance_escape_ui.is_escape(value)
        else "Aid decision"
        if vengeance_player_aid.is_opportunity(value)
        else "Assault decision"
        if vengeance_player_assault.is_opportunity(value)
        else "Revenge opportunity"
        if vengeance_player_extra.is_opportunity(value)
        else "Leadership choice"
        if vengeance_player_office.is_opportunity(value)
        else "Secret plot"
        if vengeance_player_plot.is_opportunity(value)
        else "Gather allies"
        if vengeance_player_recruiter.is_opportunity(value)
        else "Build support"
        if vengeance_player_influence.is_opportunity(value)
        else "Asylum request"
        if vengeance_asylum_handoff.is_response(value)
        else "Asylum plea"
        if vengeance_player_asylum.is_plea(value)
        else "After exile"
        if vengeance_player_origin.is_origin(value)
        else "Alliance offer"
        if vengeance_recruitment_ui.is_offer(value)
        else "Dark Forest"
    )
    if intrigue_ui.is_choice(value):
        entry.set_text("Return home?" if value[2] == "stolen_recovery" else "Clan raid")
    entry.enable()
    if getattr(game, encounters.FAILED, None) is game.clan:
        screen.timeskip_button.disable()
        screen.save_button.unsaved_state.disable()
        screen.save_button.saving_state.disable()
        screen.save_button.saved_state.disable()
    if (
        automatic
        and current is None
        and getattr(screen, "_ww_embers_dismissed", None) != value
    ):
        open_window(screen, game)


def handle(screen, event, game):
    import pygame, pygame_gui

    current = getattr(screen, "_ww_embers_encounter_window", None)
    if current is not None:
        if current.handle(event):
            return True
        if event.type in (
            pygame.KEYDOWN,
            pygame_gui.UI_BUTTON_START_PRESS,
            pygame_gui.UI_BUTTON_PRESSED,
        ):
            return True
    if getattr(game, encounters.FAILED, None) is game.clan:
        from scripts.game_structure.game.settings import game_setting_get

        element = getattr(event, "ui_element", None)
        if (
            event.type
            in (pygame_gui.UI_BUTTON_START_PRESS, pygame_gui.UI_BUTTON_PRESSED)
            and element in (screen.timeskip_button, screen.save_button.unsaved_state)
        ) or (
            event.type == pygame.KEYDOWN
            and (
                event.key == pygame.K_s
                or (event.key == pygame.K_SPACE and game_setting_get("keybinds"))
            )
        ):
            open_window(screen, game)
            return True
    if event.type == pygame_gui.UI_BUTTON_START_PRESS and getattr(
        event, "ui_element", None
    ) is getattr(screen, "_ww_embers_encounter_entry", None):
        open_window(screen, game)
        return True
    return False


class EncounterWindow:
    def __init__(self, host, game, value):
        import pygame
        import pygame_gui
        from scripts.game_structure.game.settings import game_setting_get
        from scripts.ui.windows.window_base_class import GameWindow
        from scripts.ui.scale import ui_scale
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.cat.cats import Cat

        self.host, self.game, self.clan, self.value = host, game, game.clan, value
        self.closed = False
        self.controls = {}
        self.request = None
        self.mode = "choice"
        self.keyboard_focus = None
        message = None
        if getattr(game, encounters.FAILED, None) is game.clan:
            self.mode = "recovery"
        else:
            try:
                if intrigue_ui.is_choice(value):
                    self.mode = value[2]
                    self.request = intrigue_ui.capture(game, value)
                elif vengeance_player_aid.is_opportunity(value):
                    self.mode = "player_aid"
                    self.request = vengeance_player_aid.capture(game, value)
                elif vengeance_player_assault.is_opportunity(value):
                    self.mode = "player_assault"
                    self.request = vengeance_player_assault.capture(game, value)
                elif vengeance_player_extra.is_opportunity(value):
                    self.mode = "player_extra"
                    self.request = vengeance_player_extra.capture(game, value)
                elif vengeance_player_office.is_opportunity(value):
                    self.mode = "player_office"
                    self.request = vengeance_player_office.capture(game, value)
                elif vengeance_player_plot.is_opportunity(value):
                    self.mode = "player_plot"
                    self.request = vengeance_player_plot.capture(game, value)
                elif vengeance_player_recruiter.is_opportunity(value):
                    self.mode = "player_recruiter"
                    self.request = vengeance_player_recruiter.capture(game, value)
                elif vengeance_player_influence.is_opportunity(value):
                    self.mode = "player_influence"
                    self.request = vengeance_player_influence.capture(game, value)
                elif vengeance_asylum_handoff.is_response(value):
                    self.mode = "asylum_response"
                    self.request = vengeance_asylum_handoff.capture(game, value)
                elif vengeance_player_asylum.is_plea(value):
                    self.mode = "player_asylum"
                    self.request = vengeance_player_asylum.capture(game, value)
                elif vengeance_player_origin.is_origin(value):
                    self.mode = "player_origin"
                    self.request = vengeance_player_origin.capture(game, value)
                elif vengeance_recruitment_ui.is_offer(value):
                    self.mode = "recruitment"
                    self.request = vengeance_recruitment_ui.capture(game, value)
                elif vengeance_escape_ui.is_escape(value):
                    self.mode = "escape"
                    self.request = vengeance_escape_ui.capture(game, value)
                else:
                    self.request = encounters.capture(Cat, game)
            except (ValueError, RuntimeError):
                self.mode = "changed"
                message = "This encounter has changed. Close this window and review it again before choosing."
        title = {
            "stolen_recovery": "Return to your original Clan?",
            "clan_raid": "Lead this Clan raid?",
            "recovery": "Reload your last save",
            "changed": "Encounter changed",
            "escape": "Leave the occupied Clan?",
            "player_aid": "Aid decision",
            "player_assault": "Assault decision",
            "player_extra": "Act on this opportunity?",
            "player_office": "A decision for your Clan",
            "player_plot": "Carry out this ambush?",
            "player_recruiter": "Approach this cat?",
            "player_influence": "Approach this official?",
            "asylum_response": "Grant shelter?",
            "player_asylum": "Ask for shelter?",
            "player_origin": "Your next step after exile",
            "recruitment": "Join the proposed alliance?",
        }.get(self.mode, "A spirit beyond the border")
        self.window = GameWindow(ui_scale(pygame.Rect(80, 125, 640, 450)))
        self.heading = pygame_gui.elements.UITextBox(
            f"<b>{escape(title)}</b>",
            ui_scale(pygame.Rect(35, 12, 570, 32)),
            object_id="#text_box_30_horizcenter",
            container=self.window,
            manager=MANAGER,
        )
        self._kill = self.window.kill
        self.window.kill = lambda: self.close()
        process = self.window.process_event
        self.window.process_event = lambda event: (
            True if self.handle(event) else process(event)
        )
        if self.mode == "recovery":
            text = "This Dark Forest story could not finish. Your last save has been kept. Discard the unsaved changes in this session and reload your last save to continue."
            self.controls["reload"] = button(
                self.window, (34, 385, 270, 30), "Reload last save"
            )
            self.controls["close"] = button(self.window, (336, 385, 270, 30), "Close")
        elif self.mode == "changed" or self.request is None:
            self.mode = "changed"
            text = message or "This encounter is no longer waiting for a response."
            self.controls["close"] = button(self.window, (205, 385, 230, 30), "Close")
        elif self.mode in ("stolen_recovery", "clan_raid"):
            text = intrigue_ui.message(self.request, game)
            options = (
                (("return", "Return home"), ("stay", "Stay in this Clan"))
                if self.mode == "stolen_recovery"
                else (("raid", "Lead the raid"), ("cancel", "Call it off"))
            )
            for index, (action, label) in enumerate(options):
                self.controls[action] = button(
                    self.window, (34 + index * 302, 385, 270, 30), label
                )
                if not self.request.eligible and action != "cancel":
                    self.controls[action].disable()
        elif self.mode == "player_aid":
            text = vengeance_player_aid.message(self.request, game)
            options = {
                "petition": (("ask", "Ask for help"), ("wait", "Leave it unasked")),
                "response": (("send", "Send help"), ("refuse", "Refuse the plea")),
                "march": (
                    ("join", "Travel with the force"),
                    ("decline", "Stay in camp"),
                ),
                "battle": (
                    ("join", "Join the relief force"),
                    ("decline", "Sit this battle out"),
                ),
            }[self.request.plan["kind"]]
            for index, (action, label) in enumerate(options):
                self.controls[action] = button(
                    self.window, (34 + index * 302, 385, 270, 30), label
                )
                if action != "wait" and not self.request.eligible:
                    self.controls[action].disable()
        elif self.mode == "player_assault":
            text = vengeance_player_assault.message(self.request, game)
            leading = self.request.player is self.request.villain
            self.controls["launch"] = button(
                self.window,
                (34, 385, 270, 30),
                "Launch the assault" if leading else "Join the assault",
            )
            self.controls["wait" if leading else "decline"] = button(
                self.window,
                (336, 385, 270, 30),
                "Wait until a later moon" if leading else "Sit this battle out",
            )
            if not self.request.eligible:
                self.controls["launch"].disable()
                if not leading:
                    self.controls["decline"].disable()
        elif self.mode == "player_extra":
            text = vengeance_player_extra.message(self.request, game)
            self.controls["proceed"] = button(
                self.window,
                (34, 385, 270, 30),
                "Attempt the theft"
                if self.request.plan["kind"] == "supplies"
                else "Spread the rumour",
            )
            self.controls["wait"] = button(
                self.window, (336, 385, 270, 30), "Leave it alone"
            )
            if not self.request.eligible:
                self.controls["proceed"].disable()
        elif self.mode == "player_office":
            text = vengeance_player_office.message(self.request, game)
            label = (
                "Accept leadership"
                if self.request.plan["kind"] == "succession"
                else "Declare war"
            )
            self.controls["accept"] = button(self.window, (34, 385, 270, 30), label)
            self.controls["wait"] = button(
                self.window, (336, 385, 270, 30), "Wait until a later moon"
            )
            if not self.request.eligible:
                self.controls["accept"].disable()
        elif self.mode == "player_plot":
            text = vengeance_player_plot.message(self.request, game)
            self.controls["ambush"] = button(
                self.window, (34, 385, 270, 30), "Carry out the ambush"
            )
            self.controls["wait"] = button(
                self.window, (336, 385, 270, 30), "Leave it alone"
            )
            if not self.request.eligible:
                self.controls["ambush"].disable()
        elif self.mode == "player_recruiter":
            text = vengeance_player_recruiter.message(self.request, game)
            self.controls["approach"] = button(
                self.window, (34, 385, 270, 30), "Approach them"
            )
            self.controls["wait"] = button(
                self.window, (336, 385, 270, 30), "Leave it alone"
            )
            if not self.request.eligible:
                self.controls["approach"].disable()
        elif self.mode == "player_influence":
            text = vengeance_player_influence.message(self.request, game)
            for index, (action, label) in enumerate(
                (
                    ("service", "Offer service"),
                    ("court", "Court them"),
                    ("wait", "Leave it alone"),
                )
            ):
                self.controls[action] = button(
                    self.window, (25 + index * 200, 385, 190, 30), label
                )
                if action != "wait" and (
                    not self.request.eligible
                    or action == "court"
                    and not self.request.courtable
                ):
                    self.controls[action].disable()
        elif self.mode == "asylum_response":
            text = vengeance_asylum_handoff.message(self.request, game)
            for index, (action, label) in enumerate(
                (("accept", "Grant shelter"), ("refuse", "Refuse the request"))
            ):
                self.controls[action] = button(
                    self.window, (34 + index * 302, 385, 270, 30), label
                )
                if not self.request.eligible:
                    self.controls[action].disable()

        elif self.mode == "player_asylum":
            text = vengeance_player_asylum.message(self.request, game)
            self.controls["ask"] = button(
                self.window, (34, 385, 270, 30), "Make this plea"
            )
            self.controls["wait"] = button(
                self.window, (336, 385, 270, 30), "Leave it unasked"
            )
            if not self.request.eligible:
                self.controls["ask"].disable()
        elif self.mode == "player_origin":
            text = vengeance_player_origin.message(self.request, game)
            for index, (action, label) in enumerate(
                (
                    ("allies", "Gather allies"),
                    ("shelter", "Seek shelter"),
                    ("let_go", "Let revenge go"),
                )
            ):
                self.controls[action] = button(
                    self.window, (25 + index * 200, 385, 190, 30), label
                )
                if action != "let_go" and not self.request.eligible:
                    self.controls[action].disable()
        elif self.mode == "recruitment":
            text = vengeance_recruitment_ui.message(self.request, game)
            self.controls["join"] = button(
                self.window, (34, 385, 270, 30), "Join the alliance"
            )
            self.controls["refuse"] = button(
                self.window, (336, 385, 270, 30), "Refuse the alliance"
            )
            if not self.request.eligible:
                self.controls["join"].disable()
        elif self.mode == "escape":
            text = vengeance_escape_ui.message(self.request, game)
            self.controls["leave"] = button(
                self.window, (34, 385, 270, 30), "Leave with the group"
            )
            from .vengeance_escape import departure_error

            if reason := departure_error(self.request, Cat, game):
                text += " " + reason
                self.controls["leave"].disable()
            self.controls["remain"] = button(
                self.window, (336, 385, 270, 30), "Remain in the Clan"
            )
        else:
            star = self.request.participants[1]
            attackers = self.request.participants[2:]
            names = [str(cat.name) for cat in attackers if cat is not None]
            if len(attackers) == 1:
                obstruction = f"{names[0] if names else 'A Dark Forest cat'} blocks"
            elif not names:
                obstruction = "Two Dark Forest cats block"
            else:
                if len(names) == 1:
                    names.append("another Dark Forest cat")
                obstruction = " and ".join(names) + " block"
            text = (
                "In the Dark Forest, you find "
                + (str(star.name) if star else "an unfamiliar spirit")
                + ", a StarClan spirit who "
                + str(self.request.plan.get("reason", "lost the path back"))
                + ". "
                + obstruction
                + " the way out, claws unsheathed. You can join their attack, or refuse to take part. Refusing may mean retreating unseen or hiding to watch. Either side could be seriously wounded or lose their spirit; if you fight, you will escape alive."
            )
            self.controls["proceed"] = button(
                self.window, (34, 385, 270, 30), "Join the attack"
            )
            self.controls["decline"] = button(
                self.window, (336, 385, 270, 30), "Refuse to join"
            )
        keybinds = game_setting_get("keybinds")
        self.text = pygame_gui.elements.UITextBox(
            "<br>".join(escape(line) for line in text.split("\n")),
            ui_scale(pygame.Rect(20, 55, 600, 290 if keybinds else 310)),
            object_id="#text_box_30_horizleft",
            container=self.window,
            manager=MANAGER,
        )
        if keybinds:
            hint = "Tab or arrows to move. Enter to choose."
            if self.text.scroll_bar is not None:
                hint += " PgUp/PgDn to read."
            pygame_gui.elements.UITextBox(
                hint,
                ui_scale(pygame.Rect(20, 350, 600, 34)),
                object_id="#text_box_22_horizcenter",
                container=self.window,
                manager=MANAGER,
            )

    def same_frame(self):
        if self.closed:
            return False
        if self.game.clan is not self.clan:
            return False
        if self.mode == "recovery":
            return getattr(self.game, encounters.FAILED, None) is self.clan
        return self.request is None or (
            spirit_loss.frame(self.game) == self.request.context
            and token(self.game) == self.value
        )

    def close(self, dismiss=True):
        if self.closed:
            return
        self.closed = True
        if dismiss:
            self.host._ww_embers_dismissed = self.value
        if getattr(self.host, "_ww_embers_encounter_window", None) is self:
            self.host._ww_embers_encounter_window = None
        self._kill()

    def keyboard_controls(self):
        return {
            action: widget
            for action, widget in self.controls.items()
            if widget.is_enabled and widget.visible
        }

    def focus_action(self, action):
        previous = self.controls.get(self.keyboard_focus)
        if previous is not None:
            previous.unselect()
        control = self.keyboard_controls().get(action)
        self.keyboard_focus = action if control is not None else None
        if control is not None:
            control.select()

    def handle_key(self, event):
        import pygame
        from scripts.game_structure.game.settings import game_setting_get

        if getattr(event, "_ww_embers_encounter_key", False):
            return True
        event._ww_embers_encounter_key = True
        if event.key == pygame.K_ESCAPE:
            self.close()
            return True
        if not game_setting_get("keybinds"):
            return True
        if not self.same_frame():
            self.close()
            return True
        order = tuple(self.keyboard_controls())
        if (
            event.key
            in (pygame.K_TAB, pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT)
            and order
        ):
            backwards = event.key in (pygame.K_UP, pygame.K_LEFT) or (
                event.key == pygame.K_TAB
                and getattr(event, "mod", 0) & pygame.KMOD_SHIFT
            )
            if self.keyboard_focus in order:
                index = order.index(self.keyboard_focus) + (-1 if backwards else 1)
            else:
                index = -1 if backwards else 0
            self.focus_action(order[index % len(order)])
        elif (
            event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
            and self.keyboard_focus in order
        ):
            return self.activate(self.keyboard_focus)
        elif (
            event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN)
            and (bar := self.text.scroll_bar) is not None
        ):
            direction = 1 if event.key == pygame.K_PAGEDOWN else -1
            bar.set_scroll_from_start_percentage(
                bar.start_percentage + direction * bar.visible_percentage
            )
        return True

    def handle(self, event):
        import pygame, pygame_gui

        element = getattr(event, "ui_element", None)
        owned = (
            element in self.controls.values()
            or element is self.window.back_button
            or element is self.window
        )
        if self.closed:
            return owned
        if event.type == pygame.KEYDOWN:
            return self.handle_key(event)
        if event.type == pygame_gui.UI_WINDOW_CLOSE and element is self.window:
            self.close()
            return True
        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and element is self.window.back_button
        ):
            self.close()
            return True
        if event.type not in (
            pygame_gui.UI_BUTTON_START_PRESS,
            pygame_gui.UI_BUTTON_PRESSED,
        ):
            return False
        action = next(
            (name for name, widget in self.controls.items() if widget is element), None
        )
        if action is None:
            return False

        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            return True
        return self.activate(action)

    def activate(self, action):
        control = self.controls.get(action)
        if control is None or not control.is_enabled or not control.visible:
            return True
        if action == "close":
            self.close()
            return True
        if not self.same_frame():
            self.close()
            return True
        if action == "reload":
            from scripts.clan import Clan
            from scripts.screens.enums import GameScreen

            self.close(dismiss=False)
            Clan.switch_clans(self.clan.name, save=False)
            self.host.change_screen(GameScreen.START)
            return True
        from scripts.cat.cats import Cat

        try:
            if self.mode in ("stolen_recovery", "clan_raid"):
                intrigue_ui.commit(self.request, action, self.game)
            elif self.mode == "player_aid":
                vengeance_player_aid.commit(self.request, action, self.game)
            elif self.mode == "player_assault":
                vengeance_player_assault.commit(self.request, action, self.game)
            elif self.mode == "player_extra":
                vengeance_player_extra.commit(self.request, action, self.game)
            elif self.mode == "player_office":
                vengeance_player_office.commit(self.request, action, self.game)
            elif self.mode == "player_plot":
                vengeance_player_plot.commit(self.request, action, self.game)
            elif self.mode == "player_recruiter":
                vengeance_player_recruiter.commit(self.request, action, self.game)
            elif self.mode == "player_influence":
                vengeance_player_influence.commit(self.request, action, self.game)
            elif self.mode == "asylum_response":
                vengeance_asylum_handoff.commit(self.request, action, self.game)
            elif self.mode == "player_asylum":
                vengeance_player_asylum.commit(self.request, action, self.game)
            elif self.mode == "player_origin":
                vengeance_player_origin.commit(self.request, action, self.game)
            elif self.mode == "recruitment":
                vengeance_recruitment_ui.commit(self.request, action, self.game)
            elif self.mode == "escape":
                vengeance_escape_ui.commit(self.request, action, self.game)
            else:
                encounters.commit(self.request, action, Cat, self.game)
        except ValueError:
            self.close()
            return True
        except Exception:
            LOG.exception("Dark Forest choice could not finish")
            self.close(dismiss=False)
            open_window(self.host, self.game)
            refresh(self.host, self.game, automatic=False)
            return True
        self.close(dismiss=False)
        self.host.update_display_events_lists()
        self.host.handle_tab_switch(self.host.current_display)
        refresh(self.host, self.game, automatic=False)
        return True

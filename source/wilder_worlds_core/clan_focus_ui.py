from functools import wraps
from html import escape
import sys

from . import clan_focus as rules, feature_ui as ui
from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .patrol_authority import command
from .services import optional_callback


def environment():
    from scripts.cat.cats import Cat
    from scripts.game_structure import game

    return Cat, game


def frame(owner, game):
    return (
        game.clan,
        game.clan.your_cat,
        game._wilder_worlds_runtime,
        current_group(game.clan.your_cat, game.clan),
        command(owner, game),
        rules.tick(game),
    )


def install(cls):
    if cls.__dict__.get("_ww_focus_roles", False):
        return
    owner, game = environment()
    module = sys.modules[cls.__module__]
    native_set, native_switch = module.set_clan_setting, module.switch_clan_setting
    module.get_clan_setting = lambda name: rules.setting(game, name)
    module.set_clan_setting = lambda name, value: (
        None if name in rules.CODES else native_set(name, value)
    )
    module.switch_clan_setting = lambda name: (
        None if name in rules.CODES else native_switch(name)
    )
    module.SelectFocusClansWindow = TargetsWindow
    enter, leave, handle, on_use = (
        cls.screen_switches,
        cls.exit_screen,
        cls.handle_event,
        cls.on_use,
    )
    update = cls.update_buttons

    def snapshot(screen):
        group = current_group(game.clan.your_cat, game.clan)
        screen._ww_focus_frame = frame(owner, game)
        screen._ww_focus_expected = (
            rules.fingerprint(game, group) if group is not None else None
        )
        screen._ww_focus_targets = (
            rules.read(game, group)["targets"] if group is not None else []
        )

    def allowed(screen):
        return (
            screen._ww_focus_frame == frame(owner, game)
            and screen._ww_focus_expected is not None
            and not rules.reason(owner, game, code=screen.active_code)
        )

    def top(screen):
        import i18n

        for key in ("current_focus", "time", "authority"):
            old = screen.focus_information.pop(key, None)
            if old is not None:
                old.kill()
        if screen.focus_text is not None:
            screen.focus_text.kill()
        group = current_group(game.clan.your_cat, game.clan)
        row = (
            rules.read(game, group)
            if group is not None
            else dict(code="business_as_usual", targets=[], changed=None, issuer=None)
        )
        clan = groups(game.clan).get(group)
        name = str(
            getattr(clan, "displayname", None)
            or getattr(clan, "name", "Your residence")
        )
        if clan is not None and not name.endswith("Clan"):
            name += "Clan"
        lines = [
            "<b>"
            + escape(name)
            + ": "
            + escape(i18n.t("settings." + row["code"]))
            + "</b>"
        ]
        if row["targets"]:
            lines.append(
                "Other Clans: "
                + escape(
                    ", ".join(
                        str(groups(game.clan)[key].name) + "Clan"
                        for key in row["targets"]
                        if key in groups(game.clan)
                    )
                )
            )
        issuer = owner.all_cats.get(row["issuer"])
        if row["changed"] == rules.tick(game):
            lines.append(
                "Set this week"
                + (" by " + escape(str(issuer.name)) if issuer is not None else "")
                + "."
            )
        screen.focus_information["current_focus"] = ui.text(
            None, (50, 72, 355, 66), "<br>".join(lines)
        )
        reason = (
            rules.reason(owner, game)
            if group is not None
            else "Your current residence has no Clan priority."
        )
        guidance = reason or (
            "You can replace an unspent deputy order this week."
            if row["changed"] == rules.tick(game)
            else "Choose the Clan’s priority for the coming week. Each Clan keeps its own order and resources."
        )
        screen.focus_information["authority"] = ui.text(
            None, (50, 140, 355, 46), escape(guidance), small=True
        )
        screen.focus_text = ui.text(
            None,
            (92, 214, 272, 30),
            "Review a Clan priority",
            small=True,
            centered=True,
        )

    def buttons(screen):
        update(screen)
        current = (
            rules.read(game)["code"]
            if current_group(game.clan.your_cat, game.clan) is not None
            else None
        )
        if allowed(screen) and (
            screen.active_code != current or screen.active_code in rules.TARGETED
        ):
            screen.save_button.enable()
        else:
            screen.save_button.disable()

    def preview(screen, code):
        if code not in rules.CODES:
            return
        screen.active_code = code
        screen.update_buttons()
        screen.update_visual()
        screen.create_side_info()
        error = rules.reason(owner, game, code=code)
        if error:
            screen.focus_information["authority"].set_text(escape(error))
        else:
            screen.create_top_info()

    def commit(screen):
        from scripts.game_structure.game.switches import Switch, switch_set_value

        if screen._ww_focus_frame != frame(owner, game):
            raise rules.FocusError(
                "Your Clan office changed. Review the current den before issuing an order."
            )
        changed = rules.commit(
            owner,
            game,
            screen.active_code,
            screen._ww_focus_targets,
            screen._ww_focus_expected,
        )
        if changed:
            switch_set_value(Switch.saved_clan, False)
        screen.original_focus_code = rules.read(game)["code"]
        snapshot(screen)
        screen.update_buttons()
        screen.create_top_info()
        return changed

    @wraps(enter)
    def entered(screen, *args, **kwargs):
        snapshot(screen)
        screen._ww_focus_work = {}
        result = enter(screen, *args, **kwargs)
        screen.help_button.set_tooltip(
            "Clan priorities belong to the current Clan. Only its current leader or deputy can change them, once per week; the leader can revise an unspent deputy order. Preview each choice for its effects. Some choices need a working medicine cat or mediator, and food priorities need an enabled food supply. Targeted choices let you select the other Clans."
        )
        provider = optional_callback(game, "native.territory.work")
        if provider is not None:
            for index, action in enumerate(provider()["actions"][:2]):
                control = ui.button(
                    None,
                    (150 + index * 210, 25, 195, 30),
                    "This week" if index == 0 else "Patrol planning",
                )
                screen._ww_focus_work[control] = action["open"]
        return result

    @wraps(leave)
    def left(screen, *args, **kwargs):
        for control in getattr(screen, "_ww_focus_work", {}):
            control.kill()
        screen._ww_focus_work = {}
        return leave(screen, *args, **kwargs)

    @wraps(handle)
    def handled(screen, event):
        import pygame_gui

        if screen._ww_focus_frame != frame(owner, game):
            screen.exit_screen()
            screen.screen_switches()
            return
        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and getattr(event, "ui_element", None) in screen._ww_focus_work
        ):
            screen._ww_focus_work[event.ui_element](screen)
            return
        try:
            return handle(screen, event)
        except rules.FocusError as error:
            screen.focus_information["authority"].set_text(escape(str(error)))
            screen.save_button.disable()

    @wraps(on_use)
    def used(screen):
        if getattr(screen, "_ww_focus_frame", None) != frame(owner, game):
            screen.exit_screen()
            screen.screen_switches()
        return on_use(screen)

    cls.screen_switches, cls.exit_screen, cls.handle_event, cls.on_use = (
        entered,
        left,
        handled,
        used,
    )
    cls.create_top_info, cls.update_buttons, cls.preview_focus = top, buttons, preview
    cls.change_setting, cls.save_focus = commit, commit
    cls._ww_focus_roles = True


def TargetsWindow(*, draft=None):
    import pygame, pygame_gui
    from scripts.screens.enums import GameScreen
    from scripts.ui.scale import ui_scale
    from scripts.ui.windows.window_base_class import GameWindow
    from scripts.game_structure.game.settings import game_setting_get
    from scripts.screens import all_screens

    owner, game = environment()
    screen = all_screens.get_screen(GameScreen.WARRIOR_DEN)

    class Window(GameWindow):
        def __init__(self):
            self.identity = frame(owner, game)
            self.expected = screen._ww_focus_expected
            self.selected_clans = list(
                draft[0] if draft is not None else screen._ww_focus_targets
            )
            self.actions = {}
            self.widgets = []
            super().__init__(ui_scale(pygame.Rect(235, 120, 330, 350)))
            self.draw()

        def capture_display(self):
            return self.selected_clans.copy(), self.save_button.is_enabled

        def draw(self):
            for widget in self.widgets:
                widget.kill()
            self.widgets = []
            self.actions = {}
            self.widgets.append(
                ui.text(
                    self, (15, 10, 290, 36), "<b>Choose other Clans</b>", centered=True
                )
            )
            own = current_group(game.clan.your_cat, game.clan)
            for index, (key, clan) in enumerate(
                (item for item in groups(game.clan).items() if item[0] != own)
            ):
                label = str(getattr(clan, "displayname", None) or clan.name)
                if not label.endswith("Clan"):
                    label += "Clan"
                control = ui.button(
                    self,
                    (20, 60 + index * 42, 280, 34),
                    ui.fitted(label, 260),
                    selected=key in self.selected_clans,
                )
                self.widgets.append(control)
                self.actions[control] = key
            self.save_button = ui.button(
                self,
                (20, 275, 280, 36),
                "Set Clan priority",
                enabled=bool(self.selected_clans),
            )
            self.widgets.append(self.save_button)

        def process_event(self, event):
            if (
                self.identity != frame(owner, game)
                or self.expected != screen._ww_focus_expected
            ):
                self.kill()
                return True
            if (
                event.type == pygame.KEYDOWN
                and event.key == pygame.K_ESCAPE
                and game_setting_get("keybinds")
            ):
                self.kill()
                return True
            if event.type == pygame_gui.UI_BUTTON_START_PRESS:
                control = getattr(event, "ui_element", None)
                if control in self.actions:
                    key = self.actions[control]
                    if key in self.selected_clans:
                        self.selected_clans.remove(key)
                    else:
                        self.selected_clans.append(key)
                    self.draw()
                    return True
                if control is self.save_button and control.is_enabled:
                    try:
                        screen._ww_focus_targets = self.selected_clans.copy()
                        screen.change_setting()
                        self.kill()
                        screen.exit_screen()
                        screen.screen_switches()
                    except rules.FocusError as error:
                        self.save_button.disable()
                        self.set_tooltip(str(error))
                    return True
            return super().process_event(event)

    return Window()

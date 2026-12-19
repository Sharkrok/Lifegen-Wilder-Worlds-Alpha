from html import escape
from functools import wraps
import i18n
import pygame
import pygame_gui
from scripts.game_structure.screen_settings import MANAGER
from scripts.game_structure.game.settings import game_setting_get
from scripts.game_structure.game.switches import Switch, switch_set_value
from scripts.game_structure.game.save_load import read_clans
from scripts.housekeeping.datadir import get_save_dir
from scripts.ui.elements.image_button import UIImageButton
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.generate_button import get_button_dict, ButtonStyles
from scripts.ui.generate_box import get_box, BoxStyles
from scripts.ui.icon import Icon
from scripts.ui.scale import ui_scale
from scripts.events_module.text_adjust import shorten_text_to_fit
from .save_labels import catalogue, label, details
from .save_previews import load
from .saved_portraits import render
from .player_clan import flavor_group

PAGE_SIZE = 3


def clan_name(value):
    return i18n.t("general.clan", name=value.removesuffix("Clan"))


def age_text(info):
    if info is None or info["age"]["moons"] is None:
        return "Clan age unavailable"
    age = info["age"]
    text = i18n.t("general.moons_age", count=age["moons"])
    if age["week"]:
        text += i18n.t(
            "general.weekly_age_suffix",
            weeks=i18n.t("general.weeks_elapsed", count=age["week"]),
        )
    return "Clan age: " + text


def install(owner, game):
    if getattr(owner, "_ww_saved_clan_cards", False):
        raise RuntimeError("Saved Clan cards are already installed")
    native_handle = owner.handle_event
    base = owner.__mro__[1]

    def keep(screen, widget):
        screen._ww_save_widgets.append(widget)
        return widget

    def text(screen, rect, value, *, centered=False, container=None, tooltip=None):
        widget = UITextBoxTweaked(
            escape(value),
            ui_scale(pygame.Rect(rect)),
            manager=MANAGER,
            container=container,
            object_id="#text_box_26_horizcenter"
            if centered
            else "#text_box_26_horizleft",
        )
        if tooltip:
            widget.set_tooltip(tooltip)
        return keep(screen, widget)

    def button(
        screen, rect, value, *, style=ButtonStyles.SQUOVAL, tooltip=None, container=None
    ):
        widget = UISurfaceImageButton(
            ui_scale(pygame.Rect(rect)),
            value,
            get_button_dict(style, rect[2:]),
            object_id="@buttonstyles_" + style.value,
            manager=MANAGER,
            container=container,
            tool_tip_text=tooltip,
        )
        return keep(screen, widget)

    def clear_cards(screen):
        old = getattr(screen, "_ww_card_widgets", ())
        for widget in reversed(old):
            if widget.alive():
                widget.kill()
        previous = {id(widget) for widget in old}
        screen._ww_save_widgets = [
            widget for widget in screen._ww_save_widgets if id(widget) not in previous
        ]
        screen._ww_card_widgets = []

    def portrait(screen, panel, saved, role, x):
        if saved is None:
            text(
                screen, (x + 6, 54, 198, 58), role + "\nNot appointed", container=panel
            )
            return
        surface, notice = render(saved)
        if surface is not None:
            image = keep(
                screen,
                pygame_gui.elements.UIImage(
                    ui_scale(pygame.Rect(x + 3, 52, 52, 52)),
                    pygame.transform.scale(
                        surface, ui_scale(pygame.Rect(0, 0, 52, 52)).size
                    ),
                    manager=MANAGER,
                    container=panel,
                ),
            )
            image.set_tooltip(saved["name"])
        else:
            text(
                screen,
                (x + 5, 61, 45, 40),
                "?",
                centered=True,
                container=panel,
                tooltip=notice,
            )
        name = shorten_text_to_fit(saved["name"], 143, 13)
        text(
            screen,
            (x + 59, 51, 148, 60),
            role + "\n" + name,
            container=panel,
            tooltip=saved["name"] + ("\n" + notice if notice else ""),
        )

    def draw(screen):
        clear_cards(screen)
        before = len(screen._ww_save_widgets)
        screen.clan_buttons = [[] for _ in screen.clan_name]
        screen.delete_buttons = [[] for _ in screen.clan_name]
        screen.your_cat_buttons = [[] for _ in screen.clan_name]
        for index, identifier in enumerate(screen.clan_name[screen.page]):
            screen._ww_saved_previews[identifier] = load(get_save_dir(), identifier)
            info, notice = screen._ww_saved_previews[identifier]
            meta = screen._ww_save_labels[identifier]
            name = clan_name(info["clan_name"] if info else meta["name"])
            if info and info["clan_name"].removesuffix("Clan") != meta[
                "name"
            ].removesuffix("Clan"):
                name += " (" + meta["name"] + ")"
            full = label(name, meta)
            panel = keep(
                screen,
                pygame_gui.elements.UIPanel(
                    ui_scale(pygame.Rect(70, 162 + index * 126, 660, 118)),
                    starting_height=1,
                    manager=MANAGER,
                    object_id="#dark" if game_setting_get("dark mode") else None,
                    margins={"left": 0, "right": 0, "top": 0, "bottom": 0},
                ),
            )

            background = keep(
                screen,
                pygame_gui.elements.UIImage(
                    ui_scale(pygame.Rect(0, 0, 660, 118)),
                    get_box(
                        BoxStyles.SELECTION_BOX,
                        ui_scale(pygame.Rect(0, 0, 660, 118)).size,
                    ),
                    container=panel,
                    manager=MANAGER,
                    starting_height=0,
                ),
            )
            background.disable()
            load_button = button(
                screen,
                (12, 7, 356, 30),
                shorten_text_to_fit(full, 330, 16, "clangen"),
                tooltip=full,
                container=panel,
            )
            screen.clan_buttons[screen.page].append(load_button)
            if game.clan is not None and identifier == game.clan.name or info is None:
                load_button.disable()
            text(screen, (380, 8, 210, 45), age_text(info), container=panel)
            tip = details(identifier, meta) + (
                "<br>" + escape(notice) if notice else ""
            )
            info_button = keep(
                screen,
                UIImageButton(
                    ui_scale(pygame.Rect(599, 9, 25, 25)),
                    "",
                    object_id="#help_button",
                    manager=MANAGER,
                    container=panel,
                    tool_tip_text=tip,
                ),
            )
            screen.your_cat_buttons[screen.page].append(info_button)
            delete = keep(
                screen,
                UIImageButton(
                    ui_scale(pygame.Rect(630, 10, 22, 22)),
                    "",
                    object_id="#exit_window_button",
                    manager=MANAGER,
                    container=panel,
                    tool_tip_text="Delete this saved Clan",
                ),
            )
            if game.clan is not None and identifier == game.clan.name:
                delete.disable()
            screen.delete_buttons[screen.page].append(delete)
            if info:
                for column, role in enumerate(("MC", "Leader", "Deputy")):
                    portrait(
                        screen, panel, info["portraits"][role], role, 12 + column * 212
                    )
            else:
                text(screen, (20, 56, 610, 55), notice, container=panel)
        if not screen.clan_name[screen.page]:
            text(
                screen,
                (95, 210, 610, 100),
                "No saved Clans are available.",
                centered=True,
            )
        screen._ww_card_widgets = screen._ww_save_widgets[before:]
        screen.page_number.set_text(f"{screen.page + 1} / {len(screen.clan_name)}")
        (
            screen.previous_page_button.disable
            if screen.page == 0
            else screen.previous_page_button.enable
        )()
        (
            screen.next_page_button.disable
            if screen.page + 1 == len(screen.clan_name)
            else screen.next_page_button.enable
        )()
        screen._ww_save_focus = None

    def enter(screen):
        if getattr(screen, "_ww_save_widgets", None):
            close(screen)
        base.screen_switches(screen)
        screen.set_bg("default", "mainmenu_bg")
        screen.show_mute_buttons()
        screen._ww_save_widgets, screen._ww_card_widgets = [], []
        screen._ww_delete_confirmation = screen._ww_delete_identity = None
        screen.main_menu = button(screen, (25, 25, 153, 30), "buttons.main_menu")
        _, resident = flavor_group(game.clan) if game.clan is not None else (None, None)
        active_clan = resident or game.clan
        current = (
            clan_name(str(getattr(active_clan, "displayname", active_clan.name)))
            if active_clan is not None
            else "None"
        )
        screen.current_clan = text(
            screen, (80, 86, 640, 48), "Current Clan: " + current, centered=True
        )
        screen.clan_list = read_clans() or []
        switch_set_value(Switch.clan_list, screen.clan_list)
        screen._ww_save_labels = catalogue(get_save_dir(), screen.clan_list)
        screen._ww_saved_previews = {}
        screen._ww_notice = text(screen, (90, 128, 620, 24), "", centered=True)
        screen.clan_name = [
            screen.clan_list[index : index + PAGE_SIZE]
            for index in range(0, len(screen.clan_list), PAGE_SIZE)
        ] or [[]]
        screen.clan_display_names = [
            [screen._ww_save_labels[value]["name"] for value in page]
            for page in screen.clan_name
        ]
        screen.clans_frame = keep(
            screen,
            pygame_gui.elements.UIImage(
                ui_scale(pygame.Rect(60, 151, 680, 390)),
                get_box(BoxStyles.FRAME, ui_scale(pygame.Rect(0, 0, 680, 390)).size),
                manager=MANAGER,
            ),
        )
        screen.clans_frame.disable()
        screen.previous_page_button = button(
            screen,
            (310, 558, 34, 34),
            Icon.ARROW_LEFT,
            style=ButtonStyles.ICON,
            tooltip="Previous page",
        )
        screen.next_page_button = button(
            screen,
            (456, 558, 34, 34),
            Icon.ARROW_RIGHT,
            style=ButtonStyles.ICON,
            tooltip="Next page",
        )
        screen.page_number = text(screen, (346, 556, 108, 38), "", centered=True)
        screen.page = 0
        draw(screen)

    def close(screen):
        window = getattr(screen, "_ww_delete_confirmation", None)
        if window is not None and window.alive():
            window.kill()
        screen._ww_delete_confirmation = None
        for widget in reversed(getattr(screen, "_ww_save_widgets", ())):
            if widget.alive():
                widget.kill()
        screen._ww_save_widgets, screen._ww_card_widgets = [], []
        screen.clan_buttons, screen.delete_buttons, screen.your_cat_buttons = (
            [[]],
            [[]],
            [[]],
        )
        screen.clan_name = [[]]

    @wraps(native_handle)
    def handle(screen, event):
        element = getattr(event, "ui_element", None)
        controls = [
            screen.main_menu,
            screen.next_page_button,
            screen.previous_page_button,
            *screen.clan_buttons[screen.page],
            *screen.delete_buttons[screen.page],
        ]
        if event.type == pygame_gui.UI_BUTTON_START_PRESS and element in controls:
            if not (element.alive() and element.visible and element.is_enabled):
                return
            if element in screen.clan_buttons[screen.page]:
                identifier = screen.clan_name[screen.page][
                    screen.clan_buttons[screen.page].index(element)
                ]
                fresh, _ = load(get_save_dir(), identifier)
                old, _ = screen._ww_saved_previews[identifier]
                if (
                    fresh is None
                    or old is None
                    or fresh["signature"] != old["signature"]
                ):
                    draw(screen)
                    screen._ww_notice.set_text(
                        "This save changed. Review its current information and choose it again."
                    )
                    return
        if (
            event.type == pygame.KEYDOWN
            and game_setting_get("keybinds")
            and not (
                getattr(screen, "_ww_delete_confirmation", None) is not None
                and screen._ww_delete_confirmation.alive()
            )
        ):
            if event.key in (
                pygame.K_LEFT,
                pygame.K_PAGEUP,
                pygame.K_RIGHT,
                pygame.K_PAGEDOWN,
            ):
                direction = -1 if event.key in (pygame.K_LEFT, pygame.K_PAGEUP) else 1
                page = max(0, min(len(screen.clan_name) - 1, screen.page + direction))
                if page != screen.page:
                    screen.page = page
                    draw(screen)
                return
            if event.key in (pygame.K_TAB, pygame.K_UP, pygame.K_DOWN):
                choices = [
                    widget
                    for widget in controls
                    if widget.alive() and widget.visible and widget.is_enabled
                ]
                if choices:
                    current = (
                        choices.index(screen._ww_save_focus)
                        if screen._ww_save_focus in choices
                        else -1
                    )
                    direction = (
                        -1
                        if event.key == pygame.K_UP
                        or event.key == pygame.K_TAB
                        and event.mod & pygame.KMOD_SHIFT
                        else 1
                    )
                    screen._ww_save_focus = choices[
                        (current + direction) % len(choices)
                    ]
                    MANAGER.set_focus_set(screen._ww_save_focus.get_focus_set())
                    screen._ww_save_focus.focus()
                return
            if (
                event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
                and screen._ww_save_focus in controls
            ):
                widget = screen._ww_save_focus
                return handle(
                    screen,
                    pygame.event.Event(
                        pygame_gui.UI_BUTTON_START_PRESS, ui_element=widget
                    ),
                )
        return native_handle(screen, event)

    owner.screen_switches, owner.update_page, owner.exit_screen, owner.handle_event = (
        enter,
        draw,
        close,
        handle,
    )
    owner._ww_saved_clan_cards = True

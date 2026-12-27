from functools import wraps
from . import feature_ui as ui

RECORDS = (
    ("stories", None, "Clan stories", "Personal stories, rumors, investigations and the murder guide."),
    (
        "ww_abilities",
        False,
        "Abilities & skills",
        "Abilities, personality and the full skill guide.",
    ),
    (
        "ww_knowledge",
        False,
        "What you know",
        "Your character’s witnessed discoveries and private knowledge.",
    ),
    ("history", None, "Life history", "Read this cat’s recorded life events."),
    (
        "_ww_life_entry",
        True,
        "Life stories",
        "Browse detailed accounts and their participants.",
    ),
    (
        "_ww_remembrance_entry",
        True,
        "Remembrance",
        "Remember cats whose lives this character knows about.",
    ),
    ("notes", None, "User notes", "Read or edit your notes for this cat."),
    (
        "_ww_notes_import_entry",
        True,
        "Import notes",
        "Review a notes transfer while the notes tab is open.",
    ),
)
BONDS = (
    (
        "_ww_qpr_button",
        True,
        "QPR partnership",
        "Propose or manage a consensual queerplatonic partnership.",
    ),
    (
        "_ww_joining_button",
        True,
        "Cross-Clan bonds",
        "Review your bond, joining trials and witness choices.",
    ),
    (
        "_ww_parentage_button",
        True,
        "Family secrets",
        "Review parentage plans this character knows about.",
    ),
)
CHILDREN = (
    "_ww_abilities_window",
    "_ww_knowledge_window",
    "_ww_life_window",
    "_ww_remembrance_window",
    "_ww_notes_import_window",
    "_ww_qpr_window",
    "_ww_joining_window",
    "_ww_parentage_window",
)


def alive(value):
    window = getattr(value, "window", value)
    return window is not None and window.alive()


def widget(screen, key, attribute):
    return getattr(screen, key, None) if attribute else screen.profile_elements.get(key)


def entries(screen, mode):
    return [
        (key, attribute, label, description)
        for key, attribute, label, description in (
            RECORDS if mode == "records" else BONDS
        )
        if attribute is None
        or (value := widget(screen, key, attribute)) is not None
        and value.alive()
    ]


def launch(screen, game, mode, action):
    import pygame, pygame_gui

    key, attribute = action
    if key == "stories":
        from .story_choices_ui import Stories

        screen._ww_profile_tools = Stories(screen, game)
        return
    if key in ("history", "notes"):
        screen.close_current_tab()
        screen.open_sub_tab = "life events" if key == "history" else "user notes"
        screen.toggle_history_tab(sub_tab_switch=True)
        return
    source = widget(screen, key, attribute)
    if source is None or not source.alive() or not source.is_enabled:
        return
    identity = (
        game.clan,
        game.clan.your_cat,
        screen.the_cat,
        game._wilder_worlds_runtime,
    )
    source.show()
    try:
        screen.handle_event(
            pygame.event.Event(pygame_gui.UI_BUTTON_START_PRESS, ui_element=source)
        )
        child = next(
            (field for field in CHILDREN if alive(getattr(screen, field, None))), None
        )
        if child:
            screen._ww_profile_tool_return = (identity, mode, child)
    finally:
        if source.alive():
            source.hide()


class ProfileTools:
    def __init__(self, screen, game, mode):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow
        from .name_cards import set_context

        self.screen, self.game, self.mode = screen, game, mode
        self.identity = (
            game.clan,
            game.clan.your_cat,
            screen.the_cat,
            game._wilder_worlds_runtime,
        )
        options = entries(screen, mode)
        height = min(600, 178 + len(options) * 84)
        self.window = GameWindow(
            ui_scale(pygame.Rect(75, (700 - height) // 2, 650, height))
        )
        self.actions = {}
        heading = ui.text(
            self.window,
            (22, 6, 590, 42),
            "<b>" + ("Cat records" if mode == "records" else "Bonds & family") + "</b>",
            heading=True,
        )
        set_context(heading, False)
        subject = ui.text(
            self.window, (22, 52, 590, 36), ui.safe(str(screen.the_cat.name))
        )
        set_context(subject, [screen.the_cat])
        panel = ui.panel(self.window, (20, 94, 610, height - 160))
        self.list = ui.scroll(
            panel, (8, 8, 594, height - 178), max(height - 178, len(options) * 84)
        )
        for n, (key, attribute, label, description) in enumerate(options):
            source = widget(screen, key, attribute) if attribute is not None else None
            enabled = source is None or source.is_enabled
            control = ui.button(
                self.list,
                (8, n * 84 + 4, 222, 34),
                label,
                enabled=enabled,
                tooltip=getattr(source, "tool_tip_text", None),
            )
            self.actions[control] = (key, attribute)
            set_context(control, False)
            description = ui.text(
                self.list, (246, n * 84 + 4, 318, 72), ui.safe(description)
            )
            set_context(description, False)
        self.close_button = ui.button(
            self.window, (240, height - 50, 170, 32), "Back to profile"
        )
        self.actions[self.close_button] = ("close", None)

    def close(self):
        if self.window.alive():
            self.window.kill()
        if getattr(self.screen, "_ww_profile_tools", None) is self:
            self.screen._ww_profile_tools = None
        entry = getattr(
            self.screen,
            "_ww_records_entry" if self.mode == "records" else "_ww_bonds_entry",
            None,
        )
        if entry is not None and entry.alive():
            from scripts.game_structure.screen_settings import MANAGER

            MANAGER.set_focus_set(entry.get_focus_set())

    def handle(self, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.settings import game_setting_get

        if self.identity != (
            self.game.clan,
            self.game.clan.your_cat,
            self.screen.the_cat,
            self.game._wilder_worlds_runtime,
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
        action = ui.keyboard(
            event,
            self.actions,
            reveal=lambda control: (
                ui.reveal(self.list, control)
                if control is not self.close_button
                else None
            ),
        )
        if action is None:
            if event.type != pygame_gui.UI_BUTTON_START_PRESS:
                return True
            control = getattr(event, "ui_element", None)
            if control not in self.actions or not control.is_enabled:
                return True
            action = self.actions[control]
        key, attribute = action
        self.close()
        if key == "close":
            return True
        launch(self.screen, self.game, self.mode, action)
        return True


def center_controls(controls, top):
    from scripts.ui.scale import ui_scale_blit, ui_scale_offset

    controls = [item for item in controls if alive(item) and item.visible]
    if not controls:
        return
    gap = ui_scale_offset((6, 0))[0]
    x, y = ui_scale_blit((400, top))
    x -= (sum(item.rect.width for item in controls) + (len(controls) - 1) * gap) // 2
    for item in controls:
        if item.rect.topleft != (x, y):
            item.set_position((x, y))
        x += item.rect.width + gap


def arrange_relations(screen):
    from scripts.ui.generate_button import ButtonStyles
    from . import feature_ui as ui

    entries = []
    for key in ("family_tree_button", "see_relationships_button", "_ww_feelings_button",
                "_ww_bonds_entry", "_ww_flirt_entry"):
        control = getattr(screen, key, None)
        if alive(control) and control.visible:
            entries.append((key, control))
    for index, (key, control) in enumerate(entries):
        style = (ButtonStyles.LADDER_TOP if index == 0 else
                 ButtonStyles.LADDER_BOTTOM if index == len(entries) - 1 else ButtonStyles.LADDER_MIDDLE)
        if getattr(control, "_ww_ladder_style", None) == (style, index):
            continue
        text, enabled = control.text, control.is_enabled
        tooltip = getattr(control, "tool_tip_text", None)
        label = getattr(control, "_ww_profile_tools_label", None)
        control.kill()
        button = ui.button(None, (56, 450 + index * 34, 160, 34), text,
                           enabled=enabled, tooltip=tooltip, style=style)
        button._ww_ladder_style = (style, index)
        if label is not None:
            button._ww_profile_tools_label = label
        setattr(screen, key, button)


def arrange_profile(screen):

    feelings = getattr(screen, "_ww_feelings_button", None)
    if alive(feelings):
        if screen.open_tab == "relations":
            if not feelings.visible:
                feelings.show()
        elif feelings.visible:
            feelings.hide()


    controls = [screen.profile_elements.get(key) for key in
                ("brook_partner_kits", "flirt", "talk", "insult", "ww_spend",
                 "leader_ceremony", "queen", "half_moon", "exile_return", "story")]
    center_controls(controls, 148)
    mark = screen.profile_elements.get("ww_request_mark")
    if alive(mark):
        from integration.core_features.spend_time_ui import mark_request

        mark_request(screen, mark.request_action)


def history_tabs(screen):
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.generate_button import ButtonStyles, get_button_dict
    from scripts.ui.scale import ui_scale
    import pygame

    if getattr(screen.sub_tab_1, "_ww_history_tab", False) and alive(
        getattr(screen, "_ww_records_entry", None)
    ):
        return
    style = ButtonStyles.ICON_TAB_LEFT
    size = (93, 30)
    for index, (field, label, tip) in enumerate((
        ("sub_tab_1", "Life events", "Read this cat's history."),
        ("sub_tab_2", "Notes", "Read and edit your notes."),
        ("_ww_records_entry", "Cat records", "Skills, personal knowledge, life history and notes."),
        ("sub_tab_3", "Timeline", "View milestones in this cat's life."),
        ("sub_tab_4", "Gifts", "See gifts this cat has given or received."),
    )):
        old = getattr(screen, field, None)
        enabled = not alive(old) or old.is_enabled
        if alive(old):
            old.kill()
        tab = UISurfaceImageButton(
            ui_scale(pygame.Rect((705, 458 + index * 33), size)), label,
            get_button_dict(style, size), manager=MANAGER,
            object_id="@buttonstyles_icon_tab_left", text_layer_object_id="@clangen_16",
            tool_tip_text=tip,
        )
        tab._ww_history_tab = True
        if not enabled:
            tab.disable()
        setattr(screen, field, tab)


from .wardrobe import accessory_slots, accessory_plan


def install_accessories(cls):
    if not hasattr(cls, "generate_inventory") or not hasattr(cls, "inventory_display"):
        return
    display, select = cls.inventory_display, cls.generate_inventory
    slots = None

    def plan(cat, item):
        nonlocal slots
        if slots is None:
            from scripts.cat.pelts import Pelt
            from scripts.cat.sprites.load_sprites import sprites

            slots = accessory_slots(sprites, Pelt.collar_accessories)
        return accessory_plan(cat.pelt.accessory, item, slots, cat.pelt.scars)

    @wraps(display)
    def show(screen, cat, accessory, pos_x, pos_y):
        result = display(screen, cat, accessory, pos_x, pos_y)
        button = screen.accessory_buttons[str(accessory) + "_select"]
        after, hint = plan(cat, accessory)
        button.set_tooltip(str(screen.get_acc_name(accessory)) + "\n" + hint)
        if after is None:
            button.disable()
        return result

    @wraps(select)
    def choose(screen, value, pos_x, pos_y):
        from scripts.game_structure.game.switches import Switch, switch_set_value

        if not 0 <= value < len(screen.accessories_list):
            return
        cat, item = screen.the_cat, screen.accessories_list[value]
        after, _ = plan(cat, item)
        if after is None:
            return
        pelt = cat.pelt
        before, inventory = pelt.accessory, list(pelt.inventory)
        try:
            for worn in (*before, item):
                if worn not in pelt.inventory:
                    pelt.inventory.append(worn)
            if item not in before:
                pelt.accessory = after[:-1]
            result = select(screen, value, pos_x, pos_y)
            switch_set_value(Switch.saved_clan, False)
            return result
        except Exception:
            pelt.accessory, pelt.inventory = before, inventory
            raise

    cls.inventory_display, cls.generate_inventory = show, choose


def install(cls, game):
    if cls.__dict__.get("_ww_profile_tools_installed", False):
        return
    build, clear, leave, use, event = (
        cls.build_profile,
        cls.clear_profile,
        cls.exit_screen,
        cls.on_use,
        cls.handle_event,
    )
    prepare, rebuild = cls.display_change_prepare_rebuild, cls.display_change_rebuild

    def close(screen):
        popup = getattr(screen, "_ww_profile_tools", None)
        if popup is not None:
            popup.close()
        screen._ww_profile_tool_return = None
        for name in ("_ww_records_entry", "_ww_bonds_entry"):
            control = getattr(screen, name, None)
            if control is not None:
                control.kill()
            setattr(screen, name, None)

    def sync(screen):
        for key, attribute, _, _ in (*RECORDS, *BONDS):
            if attribute is None:
                continue
            source = widget(screen, key, attribute)
            if source is not None and source.alive():
                focused = source.is_focused
                if source.visible:
                    source.hide()
                if focused:
                    from scripts.game_structure.screen_settings import MANAGER

                    entry = getattr(
                        screen,
                        "_ww_records_entry"
                        if key in {row[0] for row in RECORDS}
                        else "_ww_bonds_entry",
                        None,
                    )
                    if entry is not None:
                        MANAGER.set_focus_set(entry.get_focus_set())
        arrange_profile(screen)
        if getattr(game, "_echoes_profile_context", None) is not None:
            close(screen)
            if screen.open_tab == "relations":
                arrange_relations(screen)
            return
        records = getattr(screen, "_ww_records_entry", None)
        if screen.open_tab == "history":
            history_tabs(screen)
        elif records is not None:
            records.kill()
            screen._ww_records_entry = None
        bonds = getattr(screen, "_ww_bonds_entry", None)
        options = entries(screen, "bonds")
        if screen.open_tab == "relations" and options:
            label = options[0][2] if len(options) == 1 else "Bonds & family"
            if bonds is None:
                screen._ww_bonds_entry = ui.button(None, (234, 497, 172, 32), label)
            elif getattr(bonds, "_ww_profile_tools_label", None) != label:
                bonds.set_text(label)
            bonds = screen._ww_bonds_entry
            bonds._ww_profile_tools_label = label
            enabled = (
                len(options) > 1
                or widget(screen, options[0][0], options[0][1]).is_enabled
            )
            bonds.enable() if enabled else bonds.disable()
        elif bonds is not None:
            bonds.kill()
            screen._ww_bonds_entry = None
        if screen.open_tab == "relations":
            arrange_relations(screen)

    relations = cls.toggle_relations_tab

    @wraps(relations)
    def toggle_relations_tab(screen, *args, **kwargs):
        result = relations(screen, *args, **kwargs)
        sync(screen)
        return result

    cls.toggle_relations_tab = toggle_relations_tab

    @wraps(build)
    def build_profile(screen, *args, **kwargs):
        close(screen)
        result = build(screen, *args, **kwargs)
        if getattr(game, "_ww_roster_profile_view", None) and not getattr(game, "_echoes_profile_context", None):
            from scripts.screens.enums import GameScreen
            from .clan_roster import profile_neighbors

            if game.last_screen_forProfile == GameScreen.LIST and screen.the_cat is not None:
                neighbors = profile_neighbors(game, screen.the_cat, game.cat_class)
                if neighbors is not None:
                    screen.next_cat, screen.previous_cat = neighbors
                    screen.update_previous_next_cat_buttons()
        sync(screen)
        return result

    @wraps(clear)
    def clear_profile(screen, *args, **kwargs):
        close(screen)
        return clear(screen, *args, **kwargs)

    @wraps(leave)
    def exit_screen(screen, *args, **kwargs):
        close(screen)
        return leave(screen, *args, **kwargs)

    @wraps(use)
    def on_use(screen, *args, **kwargs):
        result = use(screen, *args, **kwargs)
        sync(screen)
        pending = getattr(screen, "_ww_profile_tool_return", None)
        if pending and not alive(getattr(screen, pending[2], None)):
            screen._ww_profile_tool_return = None
            if pending[0] == (
                game.clan,
                game.clan.your_cat,
                screen.the_cat,
                game._wilder_worlds_runtime,
            ):
                from scripts.game_structure.screen_settings import MANAGER

                entry = getattr(
                    screen,
                    "_ww_records_entry"
                    if pending[1] == "records"
                    else "_ww_bonds_entry",
                    None,
                )
                if entry is not None and entry.alive():
                    MANAGER.set_focus_set(entry.get_focus_set())
        return result

    @wraps(event)
    def handle(screen, ev):
        import pygame
        from integration.core_features.journal_ui import entry_pressed

        popup = getattr(screen, "_ww_profile_tools", None)
        if popup is not None and popup.window.alive():
            return popup.handle(ev)
        from scripts.game_structure.game.switches import Switch, switch_get_value

        if switch_get_value(Switch.window_open) or any(
            alive(getattr(screen, key, None)) for key in CHILDREN
        ):
            result = event(screen, ev)
            sync(screen)
            return result
        for mode, field in (
            ("records", "_ww_records_entry"),
            ("bonds", "_ww_bonds_entry"),
        ):
            if entry_pressed(ev, getattr(screen, field, None)):
                options = entries(screen, mode)
                if mode == "bonds" and len(options) == 1:
                    launch(screen, game, mode, options[0][:2])
                    return True
                if mode == "records" and screen.open_tab != "history":
                    screen.toggle_history_tab()
                sync(screen)
                screen._ww_profile_tools = ProfileTools(screen, game, mode)
                return True
        result = event(screen, ev)
        sync(screen)
        return result

    @wraps(prepare)
    def save_display(screen, state):
        popup = getattr(screen, "_ww_profile_tools", None)
        if popup is not None and popup.window.alive():
            state["ww_profile_tools"] = (popup.identity, popup.mode)
            popup.close()
        return prepare(screen, state)

    @wraps(rebuild)
    def restore_display(screen, state):
        result = rebuild(screen, state)
        sync(screen)
        saved = state.get("ww_profile_tools")
        if saved and saved[0] == (
            game.clan,
            game.clan.your_cat,
            screen.the_cat,
            game._wilder_worlds_runtime,
        ):
            screen._ww_profile_tools = ProfileTools(screen, game, saved[1])
        return result

    (
        cls.build_profile,
        cls.clear_profile,
        cls.exit_screen,
        cls.on_use,
        cls.handle_event,
    ) = build_profile, clear_profile, exit_screen, on_use, handle
    cls.display_change_prepare_rebuild, cls.display_change_rebuild = (
        save_display,
        restore_display,
    )
    install_accessories(cls)
    from .wardrobe import install_profile
    install_profile(cls, game)
    cls._ww_profile_tools_installed = True

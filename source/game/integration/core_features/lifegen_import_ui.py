
from functools import wraps
from html import escape
from pathlib import Path
from queue import Queue, Empty
from threading import Thread
import sys
import pygame
import pygame_gui
from scripts.game_structure.game.settings import game_setting_get
from scripts.game_structure.screen_settings import MANAGER
from scripts.housekeeping.datadir import get_save_dir
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.elements.image_vertical_scrollbar import UIImageVerticalScrollBar
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from scripts.ui.scale import ui_scale, ui_scale_value
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from .modal import suspend_parents, resume_parents
from pygame_gui.windows import UIFileDialog
from . import lifegen_import as transfer, lifegen_import_native as native
from . import lifegen_import_recovery as recovery


def capture_path_focus(entry):
    if entry.is_focused:
        return entry.edit_position, list(entry.select_range)
    return None


def restore_path_focus(entry, focus):
    if focus is not None and entry.is_enabled:
        entry.ui_manager.set_focus_set(entry)
        entry.edit_position, entry.select_range = focus
        entry.redraw()


class _SaveFileDialogFrame(GameWindow):


    def __init__(self, rect, manager, **window_options):
        super().__init__(rect, click_outside_to_close=False)


class _SaveFileList(pygame_gui.elements.UISelectionList):
    def set_item_list(self, new_item_list):

        self.list_item_height = ui_scale_value(20)
        self.scroll_bar_width = ui_scale_value(20) + 4
        rows = [
            (item[0] if isinstance(item, tuple) else item, '#saved_clan')
            for item in new_item_list
        ]
        super().set_item_list(rows)
        self._use_native_scrollbar()

    def set_dimensions(self, dimensions, clamp_to_container=False):
        super().set_dimensions(dimensions, clamp_to_container)
        self._use_native_scrollbar()

    def update(self, time_delta):
        super().update(time_delta)
        for button in self.item_list_container.elements:
            shape = button.drawable_shape
            filename = button.text
            width = button.rect.width - 2 * (
                button.border_width + button.shadow_width + ui_scale_value(4)
            )
            if getattr(button, '_ww_filename_layout', None) == (shape, button.font, width, filename):
                continue

            label = filename
            if button.font.size(label)[0] > width:
                low, high = 0, len(label)
                while low < high:
                    middle = (low + high + 1) // 2
                    if button.font.size(label[:middle] + '...')[0] <= width:
                        low = middle
                    else:
                        high = middle - 1
                label = label[:low] + '...'
            tooltip = escape(filename) if label != filename else None
            button.set_tooltip(tooltip, wrap_width=ui_scale_value(440))
            if shape.theming['text'] != label:


                state = shape.active_state.state_id
                button.text = label
                button.rebuild()
                button.text = filename
                shape = button.drawable_shape
                shape.set_active_state(state)
                button.on_fresh_drawable_shape_ready()
            button._ww_filename_layout = (shape, button.font, width, filename)

    def _use_native_scrollbar(self):
        bar = self.scroll_bar
        if bar is None or isinstance(bar, UIImageVerticalScrollBar):
            return
        bar.kill()


        self.scroll_bar = UIImageVerticalScrollBar(
            bar.relative_rect.copy(), bar.visible_percentage,
            manager=self.ui_manager, container=self.list_and_scroll_bar_container,
            anchors=bar.anchors, visible=bar.visible,
        )
        self.scroll_bar.set_visible_percentage(bar.visible_percentage)
        self.scroll_bar.set_container_this_will_scroll(self.item_list_container)
        self.join_focus_sets(self.scroll_bar)

    def select_with_key(self, key):
        if not self.item_list:
            return None
        last = len(self.item_list) - 1
        current = next((index for index, item in enumerate(self.item_list) if item['selected']), None)
        if key == pygame.K_HOME or current is None and key == pygame.K_DOWN:
            index = 0
        elif key == pygame.K_END or current is None:
            index = last
        else:
            index = max(0, min(last, current + (1 if key == pygame.K_DOWN else -1)))
        if current != index:
            if current is not None:
                self.mark_selection(self.item_list[current], False)
            self.mark_selection(self.item_list[index], True)
        rail = self.scroll_bar
        if rail is not None:
            top = index / len(self.item_list)
            bottom = (index + 1) / len(self.item_list)
            rail.set_scroll_from_start_percentage(min(top, max(rail.start_percentage, bottom - rail.visible_percentage)))
        return self.item_list[index]['text']

    @staticmethod
    def mark_selection(item, selected):
        item['selected'] = selected
        widget = item['button_element']
        if widget is not None:
            if selected:
                widget.select()
            else:
                widget.unselect()


class SaveFileDialog(UIFileDialog, _SaveFileDialogFrame):
    def __init__(self, owner, title, initial_path, *, selection=None):
        self.copy_window = owner
        self.hidden_parent = suspend_parents(owner)
        try:
            super().__init__(
                ui_scale(pygame.Rect(85, 80, 630, 530)), MANAGER,
                allowed_suffixes={'.json'}, allow_existing_files_only=True,
                initial_file_path=initial_path,
            )
        except BaseException:
            resume_parents(self.hidden_parent)
            raise

        pygame_gui.elements.UITextBox(
            title, ui_scale(pygame.Rect(38, 7, 550, 34)),
            object_id='#text_box_34_horizcenter', manager=MANAGER, container=self,
        )
        for control in (self.home_button, self.parent_directory_button,
                        self.refresh_button, self.ok_button, self.cancel_button):
            control.kill()
        self.delete_button.hide()
        self.home_button = button((14, 47, 85, 30), 'Home', self)
        self.parent_directory_button = button((108, 47, 85, 30), 'Up', self)
        self.refresh_button = button((202, 47, 95, 30), 'Refresh', self)
        if game_setting_get('keybinds'):
            pygame_gui.elements.UITextBox(
                'Tab: Path or list. Arrows: Move. Enter: Open.',
                ui_scale(pygame.Rect(305, 44, 302, 34)), object_id='#text_box_22_horizleft',
                manager=MANAGER, container=self,
            )
        self.ok_button = button((342, 484, 120, 30), 'Select', self)
        self.cancel_button = button((477, 484, 120, 30), 'Cancel', self)
        if not self._validate_file_path(self.current_file_path):
            self.ok_button.disable()

        self.file_path_text_line.set_relative_position(ui_scale(pygame.Rect(14, 86, 0, 0)).topleft)
        self.file_path_text_line.set_dimensions(ui_scale(pygame.Rect(0, 0, 596, 30)).size)
        self.file_selection_list.kill()
        if selection is not None and not any(selection == name for name, _ in self.current_file_list):
            selection = None
        self.file_selection_list = _SaveFileList(
            ui_scale(pygame.Rect(14, 125, 596, 346)), self.current_file_list,
            manager=self.ui_manager, container=self, object_id='#file_display_list',
            anchors={'left': 'left', 'right': 'right', 'top': 'top', 'bottom': 'bottom'},
            default_selection=selection,
        )
        if game_setting_get('keybinds'):
            self.ui_manager.set_focus_set(self.file_selection_list)

    def _process_mini_file_operation_button_events(self, event):
        if getattr(event, 'ui_element', None) is not self.delete_button:
            super()._process_mini_file_operation_button_events(event)

    def process_event(self, event):
        if event.type == pygame.KEYDOWN and game_setting_get('keybinds') and self.handle_key(event.key):
            return True
        return super().process_event(event)

    def handle_key(self, key):
        entry = self.file_path_text_line
        listing = self.file_selection_list
        if key == pygame.K_ESCAPE:
            self.kill()
            self.copy_window.dialog = None
        elif key == pygame.K_TAB:
            self.ui_manager.set_focus_set(listing if entry.is_focused else entry)
        elif entry.is_focused:
            return False
        elif key in (pygame.K_UP, pygame.K_DOWN, pygame.K_HOME, pygame.K_END):
            name = listing.select_with_key(key)
            if name is not None:
                self._process_file_list_events(pygame.event.Event(
                    pygame_gui.UI_SELECTION_LIST_NEW_SELECTION, ui_element=listing, text=name,
                ))
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.ok_button.is_enabled:
                self._process_ok_cancel_events(pygame.event.Event(pygame_gui.UI_BUTTON_PRESSED, ui_element=self.ok_button))
            else:
                name = listing.get_single_selection()
                if name is not None and (Path(self.current_directory_path) / name).is_dir():
                    self._process_file_list_events(pygame.event.Event(
                        pygame_gui.UI_SELECTION_LIST_DOUBLE_CLICKED_SELECTION, ui_element=listing, text=name,
                    ))
        elif key == pygame.K_BACKSPACE:
            self._process_mini_file_operation_button_events(pygame.event.Event(
                pygame_gui.UI_BUTTON_PRESSED, ui_element=self.parent_directory_button,
            ))
        else:
            return False
        return True

    def capture_display(self):
        scrollbar = self.file_selection_list.scroll_bar
        return {
            'directory': Path(self.current_directory_path),
            'path': Path(self.current_file_path) if self.current_file_path else None,
            'selection': self.file_selection_list.get_single_selection(),
            'draft': self.file_path_text_line.get_text(),
            'focus': capture_path_focus(self.file_path_text_line),
            'select_enabled': self.ok_button.is_enabled,
            'scroll': scrollbar.start_percentage if scrollbar is not None else None,
        }

    def restore_display(self, view):
        scrollbar = self.file_selection_list.scroll_bar
        if view['scroll'] is not None and scrollbar is not None:
            scrollbar.set_scroll_from_start_percentage(view['scroll'])
        self.file_path_text_line.set_text(view['draft'])
        if not view['select_enabled']:
            self.ok_button.disable()
        restore_path_focus(self.file_path_text_line, view['focus'])

    def kill(self):
        super().kill()
        resume_parents(self.hidden_parent)
        self.hidden_parent = []
        owner = self.copy_window
        if owner.dialog is self and owner.alive() and owner.browse.is_enabled and game_setting_get('keybinds'):
            self.ui_manager.set_focus_set(owner.browse)


class ImportWindow(GameWindow):
    def __init__(self, owner, *, allow_lifegen_import=True, display_view=None):
        super().__init__(ui_scale(pygame.Rect(65, 75, 670, 550)), click_outside_to_close=False)
        self.owner = owner
        self.allow_lifegen_import = allow_lifegen_import
        self.state = 'select'
        self.plan = None
        self.area = None
        self.dialog = None
        self.messages = Queue()
        self.widgets = []
        self.actions = {}
        heading = 'Import LifeGen Save' if allow_lifegen_import else 'Copy Wilder Worlds Save'
        self.heading = self.text((20, 12, 620, 42), heading, '#text_box_30_horizcenter')
        self.instructions = self.text((20, 55, 620, 48), 'Choose the Clan header file beside its save folder. Your original save stays unchanged.')
        if allow_lifegen_import:
            self.lifegen_mode = self.action((25, 108, 295, 30), 'Import LifeGen', 'mode_lifegen')
            self.wilder_mode = self.action((335, 108, 295, 30), 'Copy Wilder Worlds', 'mode_wilder')
        self.source_kind = 'lifegen' if allow_lifegen_import else 'wilder-worlds-copy'
        offset = 0 if allow_lifegen_import else -42
        self.path = pygame_gui.elements.UITextEntryLine(ui_scale(pygame.Rect(25, 150 + offset, 475, 35)), manager=MANAGER, container=self)
        self.widgets.append(self.path)
        self.browse = self.action((510, 152 + offset, 130, 30), 'Browse', 'browse')
        details = ('Choose the save type above, then browse to your Clan header file. The separate copy will be checked before it becomes playable.'
                   if allow_lifegen_import else
                   'Copy a Clan created in Wilder Worlds with this same expansion selection. This does not import base-LifeGen saves or change expansions. Choose its Clan header file, then Review save. Create copy is enabled only after the save checks; your original stays separate.')
        self.details = self.text((20, 195 + offset, 620, 195 - offset), details)
        status = 'Select a save to begin.' if allow_lifegen_import else 'Select a Wilder Worlds save to begin.'
        self.status = self.text((20, 395, 620, 60), status)
        self.review_button = self.action((30, 480, 180, 30), 'Review save', 'review')
        label = 'Import copy' if allow_lifegen_import else 'Create copy'
        self.import_button = self.action((235, 480, 180, 30), label, 'import')
        self.close_button = self.action((440, 480, 180, 30), 'Close', 'close')
        self.import_button.disable()
        self.sync_modes()
        self.copy_available = True
        if not allow_lifegen_import:
            from scripts.game_structure import game
            from wilder_worlds_core.import_profiles import profile
            try:
                profile(game._wilder_worlds_runtime, source_kind='wilder-worlds-copy')
            except ValueError:
                self.copy_available = False
                self.path.disable()
                self.browse.disable()
                self.review_button.disable()
                self.instructions.set_text('Copy Save is unavailable for this expansion selection.')
                self.details.set_text('A copy needs a verified save check for the selected expansions.')
                self.status.set_text('')
        if display_view is not None:
            self.restore_display(display_view)
        elif self.copy_available:
            self.scan_recovery()

    def capture_display(self):
        return {
            'path': self.path.get_text(),
            'focus': capture_path_focus(self.path),
            'browse_focus': self.browse.is_focused,
            'source_kind': self.source_kind,
            'state': self.state,
            'plan': self.plan,
            'result': getattr(self, 'result', None),
            'details': self.details.html_text,
            'status': self.status.html_text,
            'dialog': self.dialog.capture_display() if self.dialog is not None and self.dialog.alive() else None,
        }

    def restore_display(self, view):
        self.set_source_kind(view['source_kind'])
        self.path.set_text(view['path'])
        self.state, self.plan = view['state'], view['plan']
        self.details.set_text(view['details'])
        self.status.set_text(view['status'])
        if self.state == 'ready':
            self.import_button.enable()
        elif self.state == 'complete':
            self.result = view['result']
            for widget in (self.path, self.browse, self.review_button):
                widget.disable()
        self.sync_modes()
        if view['dialog'] is not None:
            picker = view['dialog']
            path = picker['path']
            valid_path = picker['select_enabled'] and path is not None and path.is_file()
            self.open_dialog(str(path if valid_path else picker['directory']), selection=picker['selection'])
            self.dialog.restore_display(picker)
        elif view['browse_focus'] and self.browse.is_enabled:
            self.ui_manager.set_focus_set(self.browse)
        else:
            restore_path_focus(self.path, view['focus'])

    def open_dialog(self, path, *, selection=None):
        title = ('Choose a Wilder Worlds Clan save' if self.source_kind == 'wilder-worlds-copy'
                 else 'Choose a LifeGen Clan save')
        self.dialog = SaveFileDialog(self, title, path, selection=selection)

    def sync_modes(self):
        if not self.allow_lifegen_import:
            return
        for widget, kind in ((self.lifegen_mode, 'lifegen'), (self.wilder_mode, 'wilder-worlds-copy')):
            if self.busy or self.state == 'complete' or self.source_kind == kind:
                widget.disable()
            else:
                widget.enable()

    def set_source_kind(self, kind):
        if kind != 'wilder-worlds-copy' and not (self.allow_lifegen_import and kind == 'lifegen'):
            raise ValueError('Unsupported save operation')
        if self.busy or self.state == 'complete':
            return
        self.source_kind = kind
        self.plan = None
        self.state = 'select'
        copying = kind == 'wilder-worlds-copy'
        self.heading.set_text('Copy Wilder Worlds Save' if copying else 'Import LifeGen Save')
        self.import_button.set_text('Create copy' if copying else 'Import copy')
        self.import_button.disable()
        self.details.set_text('Copy a Wilder Worlds save into a separate Clan, keeping its cats, histories and saved progress.' if copying else
                              'Import an unmodified LifeGen save into a separate Clan. Choose Copy Wilder Worlds for a Wilder Worlds save.')
        self.status.set_text('Review the selected save before creating a copy.' if copying else 'Select a LifeGen save to begin.')
        self.sync_modes()

    @property
    def busy(self):
        return self.state in ('reviewing', 'importing')

    def text(self, rect, value, theme='#text_box_22_horizcenter'):
        widget = pygame_gui.elements.UITextBox(escape(value), ui_scale(pygame.Rect(rect)), manager=MANAGER, container=self, object_id=theme)
        self.widgets.append(widget)
        return widget

    def action(self, rect, label, key):
        if key == 'browse':
            images = dict(get_button_dict(ButtonStyles.SQUOVAL, rect[2:]))
            images['selected'] = images['hovered']
            widget = UISurfaceImageButton(
                ui_scale(pygame.Rect(rect)), label, images, manager=MANAGER,
                container=self, object_id='@buttonstyles_squoval',
            )
        else:
            widget = button(rect, label, self)
        self.widgets.append(widget)
        self.actions[widget] = key
        return widget

    def scan_recovery(self):
        root = Path(get_save_dir())
        self.recovery_results = []
        for area in sorted(root.glob('.import-*')):
            if not area.is_dir():
                continue
            try:
                result = recovery.reconcile(root, area)
            except (OSError, ValueError, KeyError, TypeError):
                result = dict(status='needs_review', changed=False)
            self.recovery_results.append(result)
        pending = [r for r in self.recovery_results if r['status'] != 'committed']
        if pending:
            if any(row['status']=='possibly_active' for row in pending):
                message='An earlier import or copy may still be running. Its files have been kept.'
            elif any(row['status'] in ('conflict','needs_review') for row in pending):
                message='An earlier import or copy needs review because its saved data could not be verified. Existing files have been kept.'
            else:
                message='An unfinished import or copy is separate from playable Clans. Select its original save to start a new checked copy.'
            self.status.set_text(escape(message))

    def set_busy(self, state, message):
        self.state = state
        self.status.set_text(escape(message))
        self.sync_modes()
        for widget in (self.path, self.browse, self.review_button, self.import_button, self.close_button, self.back_button):
            if widget is not None:
                widget.disable()

    def launch(self, operation):
        def run():
            try:
                self.messages.put(('result', operation()))
            except Exception as error:
                self.messages.put(('error', str(error)))
        self.task = Thread(target=run, daemon=True)
        self.task.start()

    def begin_review(self):
        if not self.copy_available:
            return
        selected = self.path.get_text().strip()
        self.plan = None
        self.set_busy('reviewing', 'Reading and checking the complete save…')
        destination = Path(get_save_dir())
        copying = self.source_kind == 'wilder-worlds-copy'

        def operation():
            path = transfer.direct(selected)
            if not path.is_file() or not path.name.endswith('clan.json'):
                raise ValueError('Choose the Clan header ending in clan.json.')
            if copying and not self.allow_lifegen_import:
                from scripts.game_structure import game
                from wilder_worlds_core.import_profiles import profile

                expected = profile(game._wilder_worlds_runtime, source_kind='wilder-worlds-copy')
                return transfer.review_wilder_worlds_copy(
                    path.parent, path.name[:-9], destination, copy_profile=expected,
                )
            if copying:
                return transfer.review_wilder_worlds_copy(path.parent, path.name[:-9], destination)
            return transfer.review(path.parent, path.name[:-9], destination)
        self.launch(operation)

    def begin_import(self):
        if self.plan is None or self.state != 'ready':
            return
        plan = self.plan
        if plan.source_kind != self.source_kind:
            self.plan = None
            self.state = 'select'
            self.import_button.disable()
            self.status.set_text('Choose the save operation and review this save again.')
            return
        commit = transfer.commit_wilder_worlds_copy if plan.source_kind == 'wilder-worlds-copy' else transfer.commit_import
        self.set_busy('importing', 'Copying the save and retaining the complete original…')
        def operation():
            self.area = transfer.stage(plan)
            self.messages.put(('progress', 'Checking that the copied save opens correctly. This may take several minutes…'))
            return commit(plan, self.area, lambda working, save_id: native.validate(working, save_id, executable=Path(sys.executable)))
        self.launch(operation)

    def poll(self):
        while True:
            try:
                kind, value = self.messages.get_nowait()
            except Empty:
                return
            if kind == 'progress':
                self.status.set_text(escape(value))
                continue
            previous = self.state
            for widget in (self.path, self.browse, self.review_button, self.close_button, self.back_button):
                if widget is not None:
                    widget.enable()
            if kind == 'error':
                self.state = 'held'
                self.plan = None
                self.import_button.disable()
                self.status.set_text(escape(('Copy not completed. ' if self.source_kind == 'wilder-worlds-copy' else 'Import not completed. ') + value))
            elif previous == 'reviewing':
                self.plan = value
                self.state = 'ready'
                source_label = 'Wilder Worlds' if value.source_kind == 'wilder-worlds-copy' else 'LifeGen'
                self.details.set_text(escape(f'Clan: {value.clan_name}\nSource: {source_label}\nRoster: {len(value.cat_ids)} cats\nA separate save will be created.\nYour original save stays unchanged.').replace('\n', '<br>'))
                self.status.set_text('Review complete. Create the separate copy when you are ready.')
                self.import_button.enable()
            else:
                self.state = 'complete'
                self.result = value
                self.path.disable()
                self.browse.disable()
                self.review_button.disable()
                self.import_button.disable()
                clans = self.refresh_clans()
                import i18n
                from wilder_worlds_core.save_labels import catalogue, label
                row = catalogue(get_save_dir(), clans)[self.plan.destination_id]
                name = label(i18n.t('general.clan', name=row['name']), row)
                self.details.set_text(escape(f'In Switch Clan: {name}\nThe separate copy is ready to play.').replace('\n', '<br>'))
                self.status.set_text('Copy complete. Find the new Clan in Switch Clan. Your original save is unchanged.' if self.source_kind == 'wilder-worlds-copy' else
                                     'Import complete. Find the new Clan in Switch Clan. Your original save is unchanged.')
            self.sync_modes()

    def refresh_clans(self):
        from scripts.game_structure.game.save_load import read_clans
        from scripts.game_structure.game.switches import Switch, switch_set_value
        clans = read_clans()
        switch_set_value(Switch.clan_list, clans)
        if clans:
            self.owner.switch_clan_button.enable()
        return clans

    def handle_key(self, key):
        if self.busy or self.dialog is not None and self.dialog.alive():
            return
        if key == pygame.K_ESCAPE:
            self.kill()
        elif key == pygame.K_TAB and self.browse.is_enabled:
            self.ui_manager.set_focus_set(self.path if self.browse.is_focused else self.browse)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.browse.is_enabled and self.browse.is_focused:

            pygame.event.post(pygame.event.Event(pygame_gui.UI_BUTTON_START_PRESS, ui_element=self.browse))

    def process_event(self, event):
        if self.busy:
            return True
        if event.type == pygame_gui.UI_FILE_DIALOG_PATH_PICKED and event.ui_element is self.dialog:
            self.path.set_text(event.text)
            self.plan = None
            self.state = 'select'
            self.import_button.disable()
            self.dialog = None
            return True
        if event.type == pygame_gui.UI_TEXT_ENTRY_CHANGED and event.ui_element is self.path and not self.busy:
            self.plan = None
            self.state = 'select'
            self.import_button.disable()
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            key = self.actions.get(event.ui_element)
            if self.busy:
                return True
            if key == 'browse':
                if self.copy_available and (self.dialog is None or not self.dialog.alive()):
                    save_root = Path(get_save_dir())
                    browse_root = save_root.parent if self.allow_lifegen_import else save_root
                    initial_path = self.path.get_text().strip() or str(browse_root)
                    self.open_dialog(initial_path)
                return True
            if key == 'review':
                self.begin_review()
                return True
            if key in ('mode_lifegen', 'mode_wilder'):
                self.set_source_kind('lifegen' if key == 'mode_lifegen' else 'wilder-worlds-copy')
                return True
            if key == 'import':
                self.begin_import()
                return True
            if key == 'close':
                self.kill()
                return True
        return super().process_event(event)

    def update(self, time_delta):
        super().update(time_delta)
        if hasattr(self, 'messages'):
            self.poll()
        browse = getattr(self, 'browse', None)
        if browse is not None and browse.is_enabled and browse.is_focused != browse.is_selected:
            if browse.is_focused:
                browse.select()
            else:
                browse.unselect()

    def kill(self):
        if getattr(self, 'busy', False):
            return
        dialog = getattr(self, 'dialog', None)
        self.dialog = None
        if dialog is not None and dialog.alive():
            dialog.kill()
        if hasattr(self, 'owner'):
            self.owner._ww_import_window = None
        super().kill()


def install_start(cls, *, allow_lifegen_import=True):
    if cls.__dict__.get('_ww_import_installed', False):
        return
    original_enter, original_event, original_exit = cls.screen_switches, cls.handle_event, cls.exit_screen
    original_display_save = cls.display_change_save
    original_display_rebuild = getattr(cls, 'display_change_rebuild', None)

    @wraps(original_enter)
    def enter(owner, *args, **kwargs):
        old = getattr(owner, '_ww_import_button', None)
        if old is not None:
            old.kill()
        result = original_enter(owner, *args, **kwargs)
        from scripts.ui.elements.surface_image_button import UISurfaceImageButton
        from scripts.ui.generate_button import get_button_dict, ButtonStyles
        if not allow_lifegen_import:
            from scripts.game_structure import game
            from wilder_worlds_core.import_profiles import profile
            try:
                profile(game._wilder_worlds_runtime, source_kind='wilder-worlds-copy')
            except ValueError:
                owner._ww_import_button = None
                return result
        label = 'Import / Copy Saves' if allow_lifegen_import else 'Copy WW save'
        owner._ww_import_button = UISurfaceImageButton(ui_scale(pygame.Rect(70, 15, 200, 30)), label, get_button_dict(ButtonStyles.MAINMENU, (200, 30)), object_id='@buttonstyles_mainmenu', manager=MANAGER, anchors={'top_target': getattr(owner,'_ww_character_button',None) or getattr(owner,'campaign_button',None) or owner.new_clan_button})
        owner._ww_import_button.set_tooltip('Review and copy a supported saved Clan; the original stays separate.' if allow_lifegen_import else 'Make a separate copy of a Wilder Worlds Clan with the same expansions.')
        owner.settings_button.set_anchors({'top_target': owner._ww_import_button})
        if not allow_lifegen_import:
            offset = ui_scale(pygame.Rect(70, 15, 200, 30)).topleft
            owner.settings_button.set_relative_position(offset)
            owner.quit.set_relative_position(offset)
            return result
        if getattr(owner, 'campaign_button', None) is not None:
            owner.continue_button.set_relative_position(ui_scale(pygame.Rect(70, 280, 200, 30)).topleft)

        for key in ('switch_clan_button', 'new_clan_button', 'campaign_button', '_ww_character_button', '_ww_import_button', 'settings_button', 'quit'):
            widget = getattr(owner, key, None)
            if widget is not None:
                widget.set_relative_position(ui_scale(pygame.Rect(70, 10, 200, 30)).topleft)
        if getattr(owner, 'event_edit', None) is not None:
            owner.event_edit.set_anchors({'top_target': owner.settings_button})
            owner.event_edit.set_relative_position(ui_scale(pygame.Rect(300, 10, 200, 30)).topleft)
        return result

    @wraps(original_event)
    def handle(owner, event):
        window = getattr(owner, '_ww_import_window', None)
        if window is not None:
            if event.type == pygame.KEYDOWN and game_setting_get('keybinds'):
                window.handle_key(event.key)
            return
        if (event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element is not None
                and event.ui_element is getattr(owner, '_ww_import_button', None) and not owner.error_open):
            owner._ww_import_window = ImportWindow(owner, allow_lifegen_import=allow_lifegen_import)
            return
        return original_event(owner, event)

    @wraps(original_exit)
    def leave(owner, *args, **kwargs):
        window = getattr(owner, '_ww_import_window', None)
        if window is not None:
            if window.busy:
                raise RuntimeError('An import is still running.')
            window.kill()
        widget = getattr(owner, '_ww_import_button', None)
        if widget is not None:
            widget.kill()
            owner._ww_import_button = None
        return original_exit(owner, *args, **kwargs)

    @wraps(original_display_save)
    def display_save(owner):
        state = original_display_save(owner)
        window = getattr(owner, '_ww_import_window', None)
        if window is not None:
            state['ww_save_copy'] = window.capture_display()
        return state

    def display_rebuild(owner, state):
        if original_display_rebuild is None:
            owner.screen_switches()
        else:
            original_display_rebuild(owner, state)
        view = state.get('ww_save_copy')
        if view is not None:
            owner._ww_import_window = ImportWindow(owner, allow_lifegen_import=allow_lifegen_import,
                                                   display_view=view)

    @property
    def display_change_blocked(owner):
        window = getattr(owner, '_ww_import_window', None)
        return window is not None and window.busy

    cls.screen_switches, cls.handle_event, cls.exit_screen = enter, handle, leave
    cls.display_change_save = display_save
    cls.display_change_rebuild = display_rebuild
    cls.display_change_blocked = display_change_blocked
    cls._ww_import_installed = True

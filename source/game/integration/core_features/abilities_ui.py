
from dataclasses import dataclass
from functools import wraps
from html import escape
import pygame
import pygame_gui
from scripts.cat_relations.enums import RelTier
from scripts.events_module.text_adjust import shorten_text_to_fit
from scripts.game_structure import game
from scripts.game_structure.game.settings import game_setting_get
from scripts.game_structure.game.switches import Switch, switch_get_value
from scripts.game_structure.image_cache import load_image
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.elements.relation_status_fill_bar import UIRelationStatusFillBar
from scripts.ui.elements.relation_status_scale_bar import UIRelationStatusScaleBar
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.generate_box import BoxStyles, get_box
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from scripts.ui.icon import Icon
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from .journal_ui import entry_pressed, keyboard_enabled, reading_position, restore_reading_position
from .modal import restore_focus
from . import abilities, skill_guide


def practice_records(cat):
    from wilder_worlds_core.lesson_progress import practice_records as read
    return read(cat)


@dataclass(frozen=True)
class SkillProfileVisit:
    clan: object
    source: object
    target: object
    guide: tuple


class AbilitiesWindow(GameWindow):
    def __init__(self, owner, *, resume=None):
        super().__init__(ui_scale(pygame.Rect(55, 70, 690, 570)))
        self.owner, self.cat = owner, owner.the_cat
        self.mode, self.page, self.query, self.path = 'Stats', 0, '', None
        self.guide = None
        self.search_frame = self.search = None
        self.widgets, self.actions = [], {}
        if resume is not None:
            self.mode, self.page, self.query, self.path, self.guide, positions, focus = resume
        self.draw()
        if resume is not None:
            text_boxes = (widget for widget in self.widgets if isinstance(widget, UITextBoxTweaked))
            for widget, position in zip(text_boxes, positions):
                restore_reading_position(widget, position)
            self.focus_control(focus)

    def focus_control(self, action):
        controls = self.keyboard_controls()
        control = controls.get(action)
        if control is None:
            return False
        for candidate in controls.values():
            if candidate is not self.search and candidate.is_selected:
                candidate.unselect()
        MANAGER.set_focus_set(control.get_focus_set())
        if control is not self.search:
            control.select()
        return True

    def keyboard_controls(self):
        actions = [(route, widget) for widget, route in self.actions.items() if route != ('close',)]
        if self.search is not None:
            first_content = next(index for index, (route, _) in enumerate(actions) if route[0] != 'mode')
            actions.insert(first_content, (('search',), self.search))
        actions.extend((route, widget) for widget, route in self.actions.items() if route == ('close',))
        return {route: widget for route, widget in actions if widget.visible and widget.is_enabled}

    def focused_action(self):
        return next((route for route, widget in self.keyboard_controls().items() if widget.is_focused), None)

    def display_state(self):
        positions = tuple(reading_position(widget) for widget in self.widgets
                          if isinstance(widget, UITextBoxTweaked))
        return self.mode, self.page, self.query, self.path, self.guide, positions, self.focused_action()

    def text(self, rect, text, *, centered=False):
        widget = UITextBoxTweaked(text, ui_scale(pygame.Rect(rect)), manager=MANAGER, container=self,
            object_id='#text_box_30_horizcenter' if centered else '#text_box_22_horizleft')
        self.widgets.append(widget)
        return widget

    def add_button(self, rect, label, action, tooltip=None, *, style=ButtonStyles.SQUOVAL):
        widget = UISurfaceImageButton(ui_scale(pygame.Rect(rect)), label,
            get_button_dict(style, rect[2:]), manager=MANAGER, container=self,
            object_id=f'@buttonstyles_{style.value}', tool_tip_text=tooltip)
        self.widgets.append(widget); self.actions[widget] = action
        return widget

    def stats(self):
        rows = abilities.rows(self.cat)
        extent = max(4, *(abs(total) for _, _, _, total in rows))
        lower, upper = self.cat.personality.facet_range
        for x, title, scale in (
            (20, 'Abilities', f'Shared scale: -{extent} to +{extent}'),
            (340, 'Personality facets', f'Range: {lower} to {upper}'),
        ):
            size = (310, 336)
            panel = pygame_gui.elements.UIImage(
                ui_scale(pygame.Rect((x, 92), size)), get_box(BoxStyles.ROUNDED_BOX, size),
                manager=MANAGER, container=self)
            panel.disable()
            self.widgets.append(panel)
            self.text((x + 14, 102, 282, 29), f'<b>{title}</b>')
            self.text((x + 14, 129, 282, 29), scale)

        for index, (stat, base, change, total) in enumerate(rows):
            y = 161 + index * 63
            description = abilities.DESCRIPTIONS[stat]
            heading = self.text((34, y, 282, 26), f'<b>{stat.title()}</b>  {total:+}')
            heading.set_tooltip(description)
            gauge = pygame_gui.core.UIContainer(
                ui_scale(pygame.Rect(42, y + 24, 264, 12)), manager=MANAGER, container=self)
            self.widgets.append(gauge)
            position = round(100 * total / extent)
            tier = RelTier.ENJOYS if total > 0 else RelTier.HATES if total < 0 else RelTier.KNOWS_OF
            UIRelationStatusScaleBar(ui_scale(pygame.Rect(0, 0, 264, 12)), tier,
                manager=MANAGER, container=gauge, scale_position=position, tool_tip_text=description)
            self.text((34, y + 35, 282, 26), f'{base} trained, {change:+} personality')

        for index, (facet, description) in enumerate(abilities.FACETS.items()):
            y = 161 + index * 63
            value = getattr(self.cat.personality, facet)
            heading = self.text((354, y, 282, 26), f'<b>{facet.title()}</b>  {value} / {upper}')
            heading.set_tooltip(description)
            fill = 100 * (value - lower) / (upper - lower)
            self.widgets.append(UIRelationStatusFillBar(
                ui_scale(pygame.Rect(362, y + 24, 264, 12)), percent_full=fill,
                manager=MANAGER, container=self, tool_tip_text=description))

        trait = escape(str(self.cat.personality.trait))
        hidden = getattr(self.cat.skills, 'hidden', None)
        background = escape(str(hidden.value)) if hidden is not None else 'None recorded'
        experience = self.text((20, 443, 630, 30), f'<b>Personality:</b> {trait}   <b>Experience:</b> {self.cat.experience}')
        experience.set_tooltip(f'Overall experience has a cap of {self.cat.experience_levels_range["master"][1]}. Each specialty has its own skill points. In experience-based graduation, the mentor normally waits for the prepared level; stricter mentors can set a higher assessment goal. Training results show that goal.')
        knowledge = self.text((20, 477, 630, 30), f'<b>Background knowledge:</b> {background}')
        knowledge.set_tooltip('This can affect events that require a hidden skill.')

    def draw(self, *, keep_search=False):
        from scripts.cat.skills import SkillPath, Skill, CatSkills
        retained = (self.search_frame, self.search) if keep_search else ()
        for widget in self.widgets:
            if widget not in retained:
                widget.kill()
        self.widgets, self.actions = list(retained), {}
        if not keep_search:
            self.search_frame = self.search = None
        title = 'Abilities - ' + str(self.cat.name)
        caption = shorten_text_to_fit(title, 600, 16, font_type='resources/fonts/NotoSans-Bold.ttf')
        heading = self.text((20, 5, 630, 35), '<b>' + escape(caption) + '</b>', centered=True)
        if caption != title:
            heading.set_tooltip(escape(title))
        tabs = (('Stats', ButtonStyles.MENU_LEFT), ('This Cat', ButtonStyles.MENU_MIDDLE),
                ('All Skills', ButtonStyles.MENU_RIGHT))
        for index, (mode, style) in enumerate(tabs):
            control = self.add_button((20 + index * 210, 45, 210, 30), mode, ('mode', mode), style=style)
            if self.mode == mode: control.disable()
        self.add_button((510, 515, 140, 30), 'Close', ('close',))
        if self.mode == 'Stats':
            self.stats()
            return
        if self.mode == 'Recall':
            from wilder_worlds_core.lesson_progress import recall_offer

            offer = recall_offer(self.cat, game, self.path)
            if offer is None:
                self.text((20, 110, 630, 90), 'This skill is no longer available to recall this week.')
            else:
                details = 'Recall ' + escape(Skill.short_strings.get(self.path, self.path.name)) + f' with {offer["points"]} earned points.'
                if offer["replaces"]:
                    details += '<br>Your current secondary skill will be recorded and can be recalled in a later week.'
                else:
                    details += '<br>This will fill your empty secondary skill slot.'
                self.text((25, 110, 620, 115), details)
                self.add_button((20, 245, 300, 35), 'Recall skill', ('confirm_recall', self.path, tuple(offer.items())))
            self.add_button((330, 245, 320, 35), 'Back to skills', ('mode', 'This Cat'))
            return
        if self.mode == 'Cats':
            from scripts.cat.cats import Cat
            rows = skill_guide.matching(Cat.all_cats.values(), self.path)
            rows.extend(cat for cat in Cat.all_cats.values()
                        if cat not in rows and not cat.faded and cat.moons >= 0
                        and self.path.name in practice_records(cat))
            rows.sort(key=lambda cat: (str(cat.name).casefold(), str(cat.ID)))
            self.page = min(self.page, max(0, (len(rows) - 1) // 7))
            self.text((20, 80, 630, 45), '<b>' + escape(self.path.name.replace('_', ' ').title()) + f'</b> - {len(rows)} recorded cats, including interests and deceased cats.')
            for index, cat in enumerate(rows[self.page * 7:self.page * 7 + 7]):
                skills = [s for s in (cat.skills.primary, cat.skills.secondary) if s and s.path == self.path]
                detail = '; '.join(('Interest' if s.interest_only else f'Stage {s.tier}') + f' ({s.points} points)' for s in skills)
                practiced = practice_records(cat).get(self.path.name)
                if practiced:
                    detail += ('; ' if detail else '') + f'Lesson practice {practiced["points"]}/{practiced["skill_cap"]}'
                label = str(cat.name) + (' [deceased]' if cat.dead else '') + ' - ' + detail
                caption = shorten_text_to_fit(label, 606, 16, font_type='clangen')
                self.add_button((20, 130 + index * 50, 630, 40), caption, ('cat', cat.ID), label)
            self.add_button((20, 515, 140, 30), 'Back to Guide', ('back',))
            self.pagination(len(rows), 7)
            return
        if self.search is None:
            self.search_frame = pygame_gui.elements.UIImage(ui_scale(pygame.Rect(20, 85, 138, 34)),
                load_image('resources/images/search_bar.png'), manager=MANAGER, container=self,
                object_id='#search_bar')
            self.search = pygame_gui.elements.UITextEntryLine(ui_scale(pygame.Rect(29, 89, 122, 27)),
                manager=MANAGER, container=self, object_id='#search_entry_box',
                initial_text=self.query, placeholder_text='Search skills')
            self.search.set_tooltip('Search skill families or any progression stage.')
            self.widgets.extend((self.search_frame, self.search))
        if self.mode == 'This Cat':
            native = [s for s in (self.cat.skills.primary, self.cat.skills.secondary) if s]
            paths = [s.path for s in native]
            from wilder_worlds_core.lesson_progress import archived_points
            recorded = set(practice_records(self.cat)) | set(archived_points(self.cat))
            paths.extend(path for path in SkillPath if path not in paths and path.name in recorded)
        else:
            paths = list(SkillPath)
        paths = [p for p in paths if self.query.casefold() in (' '.join(p.value) + ' ' + p.name).casefold()]
        self.page = min(self.page, max(0, (len(paths) - 1) // 3))
        for index, path in enumerate(paths[self.page * 3:self.page * 3 + 3]):
            skill = next((s for s in (self.cat.skills.primary, self.cat.skills.secondary) if s and s.path == path), None)
            title = Skill.short_strings.get(path, path.name).replace('_', ' ').title()
            training = 'the-warriors-path' in getattr(getattr(game, '_wilder_worlds_runtime', None), 'selected', ())
            help_text = skill_guide.practice(path, warrior_training=training) + f' Specialty cap: {Skill.point_range[1]} points. Overall experience cap: {self.cat.experience_levels_range["master"][1]}.'
            from wilder_worlds_core.lesson_progress import recall_offer
            can_recall = self.mode == 'This Cat' and recall_offer(self.cat, game, path) is not None
            self.add_button((20, 125 + index * 125, 475 if can_recall else 630, 30),
                            title + ' - View Cats', ('path', path), help_text)
            if can_recall:
                self.add_button((505, 125 + index * 125, 145, 30), 'Recall skill', ('recall', path))
            text = skill_guide.progression(skill) if skill else skill_guide.stages(path)
            if not skill:
                text += '<br>Trained skill stages: ' + ', '.join(str(lo) + '-' + str(hi) for lo, hi in Skill.tier_ranges) + ' points. This is not one of this cat’s current specialties.'
            practiced = practice_records(self.cat).get(path.name)
            if practiced:
                text += (f'<br>Practice: {practiced["points"]}/{practiced["skill_cap"]} points; '
                         f'{practiced["experience"]}/{practiced["experience_cap"]} practice experience.')
                help_text += ' Practice is saved separately; existing specialties are retained.'
            flags = CatSkills.influence_flags.get(path)
            if flags:
                text += '<br>Mentoring influences: ' + ', '.join(flag.name.lower() for flag in flags) + '.'
            self.text((20, 158 + index * 125, 630, 90), text).set_tooltip(help_text)
        if not paths: self.text((20, 135, 630, 90), 'No matching skill paths. Clear the search to see all paths.')
        self.pagination(len(paths), 3)

    def pagination(self, count, size):
        pages = max(1, (count + size - 1) // size)
        self.text((290, 515, 85, 34), f'{self.page + 1} / {pages}', centered=True)
        back = self.add_button((250, 515, 34, 34), Icon.ARROW_LEFT, ('page', -1), 'Previous page',
                               style=ButtonStyles.ICON)
        forward = self.add_button((380, 515, 34, 34), Icon.ARROW_RIGHT, ('page', 1), 'Next page',
                                  style=ButtonStyles.ICON)
        if self.page == 0: back.disable()
        if self.page + 1 >= pages: forward.disable()

    def back(self):
        if self.mode != 'Cats':
            self.kill()
            return
        self.mode, self.page, self.query = self.guide
        self.draw()
        self.focus_control(('path', self.path))

    def activate(self, action):
        kind = action[0]
        if kind == 'close':
            self.kill()
        elif kind == 'back':
            self.back()
        elif kind == 'mode':
            self.mode, self.page, self.query = action[1], 0, ''
            self.draw()
            if not self.focus_control(('search',)):
                self.focus_control(next(iter(self.keyboard_controls())))
        elif kind == 'page':
            self.page += action[1]
            self.draw(keep_search=self.search is not None)
            if not self.focus_control(action):
                self.focus_control(('page', -action[1]))
        elif kind == 'path':
            self.guide = self.mode, self.page, self.query
            self.path, self.mode, self.page = action[1], 'Cats', 0
            self.draw()
            self.focus_control(('back',))
        elif kind == 'recall':
            self.mode, self.path = 'Recall', action[1]
            self.draw()
        elif kind == 'confirm_recall':
            from wilder_worlds_core.lesson_progress import recall_skill
            recall_skill(self.cat, game, action[1], dict(action[2]))
            self.mode, self.page, self.query = 'This Cat', 0, ''
            self.draw()
        elif kind == 'cat':
            self.owner._ww_open_skill_profile(self, action[1])

    def handle_key(self, event):
        if event.key == pygame.K_ESCAPE:
            if keyboard_enabled(event):
                self.back()
            return True
        if not keyboard_enabled(event):
            return False
        order = tuple(self.keyboard_controls())
        focus = self.focused_action()
        if event.key == pygame.K_TAB:
            direction = -1 if getattr(event, 'mod', 0) & pygame.KMOD_SHIFT else 1
            index = order.index(focus) if focus in order else (-1 if direction > 0 else 0)
            self.focus_control(order[(index + direction) % len(order)])
            return True
        if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN) and focus != ('search',):
            direction = -1 if event.key == pygame.K_PAGEUP else 1
            route = ('page', direction)
            if route in order:
                self.activate(route)
            return True
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and focus in order and focus != ('search',):
            self.activate(focus)
            return True
        return False

    def process_event(self, event):
        if getattr(event, '_ww_abilities_key', False):
            return True
        if event.type == pygame.KEYDOWN and self.handle_key(event):
            event._ww_abilities_key = True
            return True
        if (event.type in (pygame_gui.UI_TEXT_ENTRY_CHANGED, pygame_gui.UI_TEXT_ENTRY_FINISHED)
                and self.search is not None and event.ui_element is self.search):
            query = self.search.get_text()
            if query != self.query:
                self.query, self.page = query, 0
                self.draw(keep_search=True)
            return True
        if event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element in self.actions:
            if event.ui_element.is_enabled:
                self.activate(self.actions[event.ui_element])
            return True
        return super().process_event(event)

    def kill(self):
        owner = getattr(self, 'owner', None)
        current = getattr(owner, '_ww_abilities_window', None) is self
        if current:
            owner._ww_abilities_window = None
        super().kill()
        if current and owner.the_cat is self.cat:
            restore_focus(owner.profile_elements.get('ww_abilities'))


def install(cls):
    if cls.__dict__.get('_ww_abilities_ui_installed', False): return
    original = cls.build_profile
    @wraps(original)
    def build(screen, *args, **kwargs):
        window = getattr(screen, '_ww_abilities_window', None)
        if window is not None: window.kill()
        result = original(screen, *args, **kwargs)
        screen.profile_elements['ww_abilities'] = button((580, 390, 165, 30), 'Abilities & Skills', tooltip='View abilities, personality adjustments, skill progression and skill-family rosters.')
        tooltip = '\n\n'.join(skill_guide.progression(s, html=False) for s in (screen.the_cat.skills.primary, screen.the_cat.skills.secondary) if s)
        screen.profile_elements['cat_info_column2'].set_tooltip(tooltip + '\n\nOpen Abilities & Skills for the full guide and current stages in bold.')
        return result
    cls.build_profile = build
    original_event = cls.handle_event

    def active_visits(screen):
        visits = getattr(screen, '_ww_skill_profile_visits', ())
        if visits and visits[-1].clan is game.clan and visits[-1].target is screen.the_cat:
            return visits
        return ()

    def can_open(cat):
        from scripts.cat.cats import Cat

        return cat is not None and Cat.all_cats.get(cat.ID) is cat and not cat.faded and cat.moons >= 0

    def show_cat(screen, cat):
        if screen.the_cat is not cat:

            screen.next_cat = cat.ID
            original_event(screen, pygame.event.Event(pygame_gui.UI_BUTTON_START_PRESS,
                                                      ui_element=screen.next_cat_button))

    def open_skill_profile(screen, window, identifier):
        from scripts.cat.cats import Cat

        target = Cat.all_cats.get(identifier)
        if (getattr(screen, '_ww_abilities_window', None) is not window or not window.alive()
                or window.cat is not screen.the_cat or not can_open(target)):
            return
        visits = active_visits(screen)
        visit = SkillProfileVisit(game.clan, window.cat, target, window.display_state())
        window.kill()
        show_cat(screen, target)
        if screen.the_cat is target:
            screen._ww_skill_profile_visits = (*visits, visit)

    cls._ww_open_skill_profile = open_skill_profile

    @wraps(original_event)
    def handle(screen, event):
        if getattr(event, '_ww_abilities_key', False):
            return True
        window = getattr(screen, '_ww_abilities_window', None)
        if window is not None:
            if event.type == pygame.KEYDOWN and window.handle_key(event):
                event._ww_abilities_key = True
            return True
        if entry_pressed(event, screen.profile_elements.get('ww_abilities')):
            screen._ww_abilities_window = AbilitiesWindow(screen)
            if event.type == pygame.KEYDOWN:
                event._ww_abilities_key = True
            return True
        visits = active_visits(screen)
        back = (event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element is screen.back_button
                or event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and game_setting_get('keybinds'))
        if visits and back and not switch_get_value(Switch.window_open):
            visit = visits[-1]
            screen._ww_skill_profile_visits = visits[:-1]
            if can_open(visit.source):
                show_cat(screen, visit.source)
                if screen.the_cat is visit.source:
                    view = screen._ww_abilities_window = AbilitiesWindow(screen, resume=visit.guide)
                    if not view.focus_control(('cat', visit.target.ID)):
                        view.focus_control(('back',))
                    if event.type == pygame.KEYDOWN:
                        event._ww_abilities_key = True
                    return True
        result = original_event(screen, event)
        if getattr(screen, '_ww_skill_profile_visits', ()):
            screen._ww_skill_profile_visits = active_visits(screen)
        return result
    cls.handle_event = handle
    original_exit = cls.exit_screen
    @wraps(original_exit)
    def leave(screen, *args, **kwargs):
        window = getattr(screen, '_ww_abilities_window', None)
        if window is not None: window.kill()
        screen._ww_skill_profile_visits = ()
        return original_exit(screen, *args, **kwargs)
    cls.exit_screen = leave

    native_prepare = getattr(cls, 'display_change_prepare_rebuild', None)
    native_rebuild = getattr(cls, 'display_change_rebuild', None)
    if native_prepare is not None and native_rebuild is not None:
        def prepare(screen, state):
            native_prepare(screen, state)
            state['ww_skill_profile_visits'] = active_visits(screen)
            window = getattr(screen, '_ww_abilities_window', None)
            if window is not None and window.alive():
                state['ww_abilities'] = game.clan, window.cat, window.display_state()

        def rebuild(screen, state):
            native_rebuild(screen, state)
            screen._ww_skill_profile_visits = state.get('ww_skill_profile_visits', ())
            screen._ww_skill_profile_visits = active_visits(screen)
            saved = state.get('ww_abilities')
            if saved is not None:
                clan, cat, resume = saved
                if clan is game.clan and cat is screen.the_cat:
                    screen._ww_abilities_window = AbilitiesWindow(screen, resume=resume)

        cls.display_change_prepare_rebuild, cls.display_change_rebuild = prepare, rebuild
    cls._ww_abilities_ui_installed = True

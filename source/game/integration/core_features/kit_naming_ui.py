"""Cat-specific suggestions that fill the native newborn naming entry."""
import pygame
import pygame_gui
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from .names import CATEGORIES, name_ideas
from .modal import suspend_parents,resume_parents


def attach(screen):
    screen._ww_kit_ideas_button = button((100, 285, 140, 30), 'Name ideas')
    refresh(screen)


def refresh(screen):
    entry = getattr(screen, '_ww_kit_ideas_button', None)
    if entry is None:
        return
    close(screen, remove_button=False)
    cat = screen.selected_cat
    if cat is not None and not cat.dead and 'name_entry' in screen.selected_details:
        entry.enable()
    else:
        entry.disable()


def handle(screen, event):
    if event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element is getattr(screen, '_ww_kit_ideas_button', None):
        cat = screen.selected_cat
        if cat is not None and not cat.dead and 'name_entry' in screen.selected_details:
            if getattr(screen, '_ww_kit_ideas_window', None) is None:
                screen._ww_kit_ideas_window = KitNameIdeas(screen, cat)
        return True
    return False


def close(screen, remove_button=True):
    child = getattr(screen, '_ww_kit_ideas_window', None)
    if child is not None:
        child.kill()
    entry = getattr(screen, '_ww_kit_ideas_button', None)
    if remove_button and entry is not None:
        entry.kill()
        screen._ww_kit_ideas_button = None


class KitNameIdeas(GameWindow):
    def __init__(self, owner, cat, *, prefix_limit=11, prefix_validator=None, selection_hint=None, category='Appearance'):
        suspended=suspend_parents(owner)
        try:super().__init__(ui_scale(pygame.Rect(190, 130, 420, 335)))
        except Exception:resume_parents(suspended);raise
        self.suspended=suspended;self.prefix_limit=prefix_limit;self.prefix_validator=prefix_validator
        self.selection_hint=selection_hint or 'Choose an idea, then use the naming screen to make it official.'
        self.owner, self.cat = owner, cat
        self.category = category
        self.ideas = {}
        self.heading = pygame_gui.elements.UITextBox('Kit name ideas', ui_scale(pygame.Rect(15, 10, 390, 35)),
            object_id='#text_box_30_horizcenter', manager=MANAGER, container=self)
        self.filter = pygame_gui.elements.UIDropDownMenu(list(CATEGORIES), self.category,
            ui_scale(pygame.Rect(110, 55, 200, 30)), manager=MANAGER, container=self)
        self.help = pygame_gui.elements.UITextBox('', ui_scale(pygame.Rect(15, 235, 390, 75)),
            object_id='#text_box_30_horizcenter', manager=MANAGER, container=self)
        self.draw()

    def draw(self):
        from scripts.cat.cats import Cat
        from .family_visibility import display_edges
        for widget in self.ideas:
            widget.kill()
        self.ideas = {}
        # Respect the owning entry's limit without truncating family tributes.
        rows=[]
        for idea in name_ideas(self.cat, Cat.all_cats, category=self.category,limit=36,hidden=display_edges(Cat.all_cats)):
            if len(idea.prefix)>self.prefix_limit:continue
            if self.prefix_validator is not None:
                try:self.prefix_validator(idea.prefix)
                except ValueError:continue
            rows.append(idea)
            if len(rows)==6:break
        for index, idea in enumerate(rows):
            widget = button((15 + index % 2 * 200, 100 + index // 2 * 40, 185, 30), idea.name, self, idea.reason)
            self.ideas[widget] = idea
        message = self.selection_hint if rows else 'No unused ideas in this category. Try another filter.'
        if self.category == 'Skills' and self.cat.moons < 1:
            message = 'Skills are not known yet. Try another filter.'
        if self.category == 'Litter story' and not rows:
            message = 'No known pregnancy or birth experience is recorded for this kit.'
        self.help.set_text(message)

    def process_event(self, event):
        if event.type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED and event.ui_element is self.filter:
            if event.text in CATEGORIES:
                self.category = event.text
                self.draw()
            return True
        if event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element in self.ideas:
            # The native screen still owns selection, validation and confirmation.
            if self.owner.selected_cat is self.cat and not self.cat.dead:
                entry = self.owner.selected_details.get('name_entry')
                if entry is not None and entry.alive():
                    entry.set_text(self.ideas[event.ui_element].prefix)
                    callback=getattr(self.owner,'_ww_name_idea_chosen',None)
                    if callback is not None:callback()
            self.kill()
            return True
        return super().process_event(event)

    def kill(self):
        if getattr(getattr(self, 'owner', None), '_ww_kit_ideas_window', None) is self:
            self.owner._ww_kit_ideas_window = None
        super().kill();resume_parents(self.suspended);self.suspended=[]

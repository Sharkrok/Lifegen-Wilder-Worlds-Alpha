from copy import copy, deepcopy
from types import SimpleNamespace as NS
from .ui import GeneWindow, gene_modal
from . import finish_edit as edit, coat_effects as effects

LABELS = {
    "none": "Original finish",
    "smoke": "Smoke",
    "silver_tabby": "Silver tabby",
    "silver_shaded": "Silver shaded",
    "silver_shell": "Silver chinchilla",
    "golden_shaded": "Golden shaded",
    "golden_shell": "Golden chinchilla",
}


class FinishWindow(GeneWindow):
    def __init__(self, cat):
        import pygame
        from scripts.ui.scale import ui_scale

        self.cat = cat
        self.content = []
        self.grid_widgets = []
        self.child = None
        old = effects.record_for(cat)
        self.selected = old.get("finish", "none") if old else "none"
        self.message = "Preview a cosmetic coat finish. Apply changes the loaded cat; use ordinary Save to keep it."
        self.window = gene_modal(ui_scale(pygame.Rect(75, 65, 650, 545)), "Coat finish")
        self.draw()

    def draw(self):
        from scripts.cat.sprites.display_sprites import generate_sprite

        for widget in self.content:
            widget.kill()
        self.content = []
        self.choices = {}
        self.draft = None
        for index, key in enumerate(effects.FINISHES):
            button = self.button((15, 20 + index * 43, 245, 32), LABELS[key])
            self.choices[button] = key
            if key == self.selected:
                button.disable()
        try:
            self.draft = edit.prepare(self.cat, self.selected)
            view = copy(self.cat)
            view.pelt = copy(self.cat.pelt)
            view.history = NS(beginning=deepcopy(self.cat.history.beginning or {}))
            view.history.beginning[effects.KEY] = deepcopy(self.draft["after"])
            self.image((335, 45, 180, 180), generate_sprite(view))
        except ValueError as error:
            self.message = str(error)
        self.text((280, 245, 335, 140), self.message)
        self.apply = self.button((340, 410, 190, 32), "Apply finish")
        if self.draft is None:
            self.apply.disable()
        self.back = self.button((20, 410, 190, 32), "Back")

    def handle(self, event):
        import pygame_gui
        from scripts.cat.cats import Cat
        from scripts.game_structure.game.switches import Switch, switch_set_value

        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            if event.ui_element == self.back:
                self.close()
            elif event.ui_element in self.choices:
                self.selected = self.choices[event.ui_element]
                self.draw()
            elif event.ui_element == self.apply:
                try:
                    edit.commit(self.cat, self.draft, Cat.all_cats)
                    switch_set_value(Switch.saved_clan, False)
                    self.message = "Finish applied. Use ordinary Save to keep it."
                except ValueError as error:
                    self.message = str(error)
                self.draw()
        return True

"""A spirit can be noticed and spoken to without opening a normal cat profile."""

from html import escape

from . import spirit_visits


class Visitor:
    def __init__(self, game, encounter, rect, *, container=None, names=None):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.sprite_button import UISpriteButton
        from scripts.ui.scale import ui_scale
        from scripts.cat.sprites.display_sprites import generate_sprite
        from expansions.echoes_of_the_clans.native_ui import seated_cat
        from .play_options import sprite_tip

        self.player = game.clan.your_cat
        self.spirit, self.memory = encounter
        self.window = None
        self.talk = None
        self.spoken = False
        guest = seated_cat(self.spirit, rect[0] > 360)
        image = generate_sprite(guest, life_state="adult", disable_sick_sprite=True)
        area = ui_scale(pygame.Rect(rect))
        self.sprite = UISpriteButton(
            area, image, mask=pygame.transform.scale(image, area.size), mask_padding=0,
            manager=MANAGER, container=container, starting_height=8, cat_id=self.spirit.ID,
            tool_tip_text=sprite_tip(self.spirit, "Seems to be waiting for you to notice.", names=names),
        )

    def show(self):
        from expansions.echoes_of_the_clans.native_ui import gv_button, gv_text, gv_window
        from scripts.game_structure.game.switches import Switch, switch_set_value

        if self.window:
            self.window.kill()
        name = escape(str(self.spirit.name))
        self.window = gv_window((166, 232, 468, 236), name)
        if self.spoken:
            text = f"“{escape(self.memory['line'])}”"
            self.talk = None
            self.leave = gv_button(self.window, (132, 178, 190, 32), "Say goodbye")
            if self.player.history.beginning is None:
                self.player.history.beginning = {}
            self.player.history.beginning[spirit_visits.MEMORY] = self.memory
            switch_set_value(Switch.saved_clan, False)
        else:
            text = (f"You can see the ground through {name}’s paws. "
                    "No one else seems to notice. A flick of the tail beckons you closer.")
            self.talk = gv_button(self.window, (34, 178, 176, 32), "Talk")
            self.leave = gv_button(self.window, (244, 178, 176, 32), "Look away")
        gv_text(self.window, (23, 50, 408, 118), text)

    def handle(self, game, event):
        import pygame
        import pygame_gui

        control = getattr(event, "ui_element", None)
        if self.window is None and control is not self.sprite.button and control is not self.sprite:
            return False
        if (game.clan.your_cat is not self.player or not spirit_visits.senses(self.player)
                or self.spirit.faded or not self.spirit.dead):
            self.close()
            return True
        back = event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
        if event.type == pygame_gui.UI_BUTTON_PRESSED and control is not None:
            if self.window is None:
                self.show()
            elif control is self.talk:
                self.spoken = True
                self.show()
            elif control is self.leave:
                back = True
        if back and self.window:
            self.window.kill()
            self.window = None
            if self.spoken:
                self.sprite.kill()
        return True

    def close(self):
        if self.window:
            self.window.kill()
            self.window = None
        self.sprite.kill()

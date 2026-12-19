"""Shared native text and button construction for record dialogs."""
from html import escape
import pygame
import pygame_gui
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from .buttons import button
class RecordWidgets:

    def text(self, rect, text, small=False):
        widget = pygame_gui.elements.UITextBox(escape(text).replace('\n', '<br>'), ui_scale(pygame.Rect(rect)), object_id='#text_box_22_horizleft' if small else '#text_box_30_horizleft', manager=MANAGER, container=self)
        self.widgets.append(widget)
        return widget

    def add_button(self, rect, text, tooltip=None):
        widget = button(rect, text, self, tooltip)
        self.widgets.append(widget)
        return widget

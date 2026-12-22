
import pygame

from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.elements.image_button import UIImageButton
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from scripts.ui.scale import ui_scale, ui_scale_value

from .patrol_choices import choices_for, contract


_BUTTONS = {
    'proceed': (433, 30, 'screens.patrol.proceed'),
    'not_proceed': (461, 30, 'screens.patrol.dont_proceed'),
    'antagonize': (490, 36, 'screens.patrol.antagonize'),
}
_REVIEWED_WIDTH = 225


class _PatrolChoiceTooltip:
    def while_hovering(self, time_delta, mouse_pos):
        previous = self.tool_tip
        super().while_hovering(time_delta, mouse_pos)
        tip = self.tool_tip
        if tip is None or tip is previous:
            return

        area = self.ui_manager.get_root_container().get_rect()
        bounds = tip.get_abs_rect().copy()
        bounds.right = self.get_abs_rect().right


        bounds.bottom = area.top + ui_scale_value(_BUTTONS['proceed'][0] - 6)
        bounds.clamp_ip(area)
        tip.set_position(bounds.topleft)


class _SurfaceChoiceButton(_PatrolChoiceTooltip, UISurfaceImageButton):
    pass


class _OtherChoiceButton(_PatrolChoiceTooltip, UIImageButton):
    pass


def _button(route, choice, reviewed):
    y, height, default_text = _BUTTONS[route]
    x, width = (510, _REVIEWED_WIDTH) if reviewed else (550, 172)
    rect = ui_scale(pygame.Rect(x, y, width, height))
    text = choice.label if reviewed and choice else default_text
    tooltip = choice.description if reviewed and choice else None
    if route == 'proceed':
        return _SurfaceChoiceButton(
            rect, text, get_button_dict(ButtonStyles.DROPDOWN, (width, height)),
            object_id='@buttonstyles_dropdown', starting_height=2,
            manager=MANAGER, tool_tip_text=tooltip,
        )
    if route == 'not_proceed':
        return _OtherChoiceButton(rect, text, object_id='#not_proceed_button', starting_height=2,
                                  manager=MANAGER, tool_tip_text=tooltip)
    if reviewed and choice:
        return _SurfaceChoiceButton(
            ui_scale(pygame.Rect(x, y + 3, width, 30)), text,
            get_button_dict(ButtonStyles.SQUOVAL, (width, 30)),
            object_id='@buttonstyles_squoval', sound_id='antagonize',
            manager=MANAGER, tool_tip_text=tooltip,
        )
    return _OtherChoiceButton(rect, text, object_id='#antagonize_button', sound_id='antagonize',
                              manager=MANAGER, tool_tip_text=tooltip)


def show_result_choice(screen, receipt):
    previous = screen.elements['proceed']
    rect = previous.relative_rect.copy()
    if receipt and receipt.get('reviewed'):
        previous.kill()
        control = UISurfaceImageButton(
            rect, receipt['label'], get_button_dict(ButtonStyles.DROPDOWN, (_REVIEWED_WIDTH, 30)),
            object_id='@buttonstyles_dropdown', starting_height=2, manager=MANAGER,
        )
        control.disable()
        screen.elements['proceed'] = control
    else:
        previous.hide()
    screen.elements['not_proceed'].hide()
    return rect


def attach(screen):
    event = screen.patrol_obj.patrol_event
    choices = choices_for(event)
    previously_reviewed = getattr(screen, '_ww_choices_reviewed', False)
    screen._ww_choices_reviewed = all(c.reviewed for c in choices)
    screen._ww_patrol_choices = {c.route: c for c in choices}
    screen._ww_patrol_choice_contract = contract(event)
    screen.patrol_obj._ww_patrol_choice = None
    if not screen._ww_choices_reviewed and not previously_reviewed:
        return
    for route in _BUTTONS:
        choice = screen._ww_patrol_choices.get(route)
        screen.elements[route].kill()
        screen.elements[route] = _button(route, choice, screen._ww_choices_reviewed)
        if choice is None:
            screen.elements[route].hide()


def capture(screen, widget):
    event = screen.patrol_obj.patrol_event
    if getattr(screen, '_ww_patrol_choice_contract', None) != contract(event):
        attach(screen)
        from .patrol_danger_ui import encounter
        encounter(screen)
        return False
    for route, choice in screen._ww_patrol_choices.items():
        if widget is screen.elements.get(route):
            screen.patrol_obj._ww_patrol_choice = choice.receipt(event)
            return True
    return False

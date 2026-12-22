
from html import escape
import logging
import pygame
import pygame_gui
from scripts.game_structure import image_cache
from scripts.game_structure.screen_settings import MANAGER
from scripts.game_structure.game.switches import Switch, switch_get_value
from scripts.ui.generate_box import BoxStyles, get_box
from scripts.ui.scale import ui_scale, ui_scale_value
from .patrol_danger import type_danger, event_danger, rating


PREFIX = 'ww_danger_'
SELECTION_Y = 125


def clear(screen):
    for key in tuple(screen.elements):
        if key.startswith(PREFIX):
            screen.elements.pop(key).kill()


def bar_surface(width, height, danger):

    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    track = (130, 117, 82)
    surface.fill(track)
    inset = max(1, ui_scale_value(2))
    inner = surface.get_rect().inflate(-2 * inset, -2 * inset)
    if danger.score is not None:
        fill = inner.copy()
        fill.width = round(inner.width * danger.score / 100)
        pygame.draw.rect(surface, danger.color, fill)
    else:
        for x in range(inner.left, inner.right, max(4, height)):
            pygame.draw.line(surface, danger.color, (x, inner.bottom - 1),
                             (min(inner.right - 1, x + inner.height - 1), inner.top))
    for part in range(1, 5):
        x = round(width * part / 5)
        pygame.draw.line(surface, track, (x, inner.top), (x, inner.bottom - 1))
    border = image_cache.load_image('resources/images/relations_border_bars.png').convert_alpha()
    surface.blit(pygame.transform.scale(border, surface.get_size()), (0, 0))
    return surface


def add_frame(screen, key, rect):
    panel = pygame_gui.elements.UIImage(
        ui_scale(rect.copy()), get_box(BoxStyles.FRAME, rect.size), manager=MANAGER,
    )
    panel.disable()
    screen.elements[PREFIX + key + '_bg'] = panel


def add_bar(screen, key, title, danger, rect):
    x, y, width, height = rect
    score = '' if danger.score is None else f' · {danger.score}'
    from wilder_worlds_core.feature_ui import inset_surface

    bounds = ui_scale(pygame.Rect(rect))
    panel = pygame_gui.elements.UIImage(bounds, inset_surface(bounds, width), manager=MANAGER)
    panel.disable()
    screen.elements[PREFIX + key + '_bg'] = panel
    label_rect = ui_scale(pygame.Rect(x + 12, y + 4, width - 24, height - 20))
    screen.elements[PREFIX + key + '_label'] = pygame_gui.elements.UILabel(
        label_rect, f'{title}: {danger.label}{score}', object_id='#text_box_22_horizleft', manager=MANAGER,
    )
    image_rect = ui_scale(pygame.Rect(x + 12, y + height - 14, width - 24, 8))
    screen.elements[PREFIX + key + '_bar'] = pygame_gui.elements.UIImage(
        image_rect, bar_surface(image_rect.width, image_rect.height, danger), manager=MANAGER)
    screen.elements[PREFIX + key + '_bar'].disable()


def selection_notice(screen):
    from scripts.game_structure import game
    category=switch_get_value(Switch.patrol_category)
    token={'lifegen':'2','df':'3','date':'4'}.get(category)
    if token is not None and token in switch_get_value(Switch.patrolled):
        period='week' if getattr(game,'_ww_weekly_loop_enabled',False) else 'moon'
        label='Date' if category=='date' else 'Patrol'
        return (f'{label} limit reached this {period}.',f'Available next {period}.')
    team=getattr(screen,'current_patrol',None) or []
    available=getattr(screen,'able_cats',None) or []
    if not team:
        if category == 'date':
            return ('Choose two cats for a date.',) if available else ('No eligible date partners.',)
        return ('Select a patrol team.',) if available else ('No eligible cats for this patrol.',)
    if len(team)<getattr(screen,'min_cats',1):
        if category=='date':return ('Select a date partner.',) if available else ('No eligible date partner.',)
        return (f"Select at least {screen.min_cats} cats.",)
    start=screen.elements.get('patrol_start')
    if start is None or not start.is_enabled:
        return ('Patrol unavailable.','Check the selected cats.')
    return None


def selection(screen):
    if getattr(screen, 'patrol_stage', None) != 'choose_cats':
        return
    category = switch_get_value(Switch.patrol_category)
    notice=selection_notice(screen)
    danger=None if notice else type_danger(screen.patrol_type, category)
    signature=('notice',notice) if notice else ('type',screen.patrol_type,category,danger)
    key=PREFIX+'notice' if notice else PREFIX+'type_bar'
    empty = not getattr(screen, 'current_patrol', None)
    if empty:
        screen.elements['info'].hide()
    if getattr(screen,'_ww_danger_selection',None)==signature and key in screen.elements:return
    clear(screen)
    if 'prey_panel' in screen.elements:
        for key in ('current_prey', 'needed_prey'):
            widget = screen.elements[key]
            widget.set_relative_position((widget.relative_rect.x, ui_scale_value(117 if empty else 105)))
    elif not empty:
        add_frame(screen, 'type', pygame.Rect(507, 98, 260, 62))
    line_y = SELECTION_Y if 'prey_panel' in screen.elements else 112
    if notice:
        bounds = pygame.Rect(33, 98, 260, 62) if empty else pygame.Rect(507, line_y, 260, 34)
        if not empty:
            notice = ('Check the selected cats.',) if len(notice) > 1 else notice
        text_height = 24 if len(notice) == 1 else 39
        rect = ui_scale(bounds.inflate(-16, text_height - bounds.height))
        screen.elements[PREFIX+'notice']=pygame_gui.elements.UITextBox(
            '<br>'.join(escape(line) for line in notice),rect,
            object_id='#text_box_22_horizcenter',manager=MANAGER)
    else:
        value = '' if danger.score is None else f' {danger.score}'
        screen.elements[PREFIX + 'type_label'] = pygame_gui.elements.UILabel(
            ui_scale(pygame.Rect(522, line_y + 5, 132, 24)),
            f'Danger: {danger.label}{value}', object_id='#text_box_22_horizleft', manager=MANAGER)
        rect = ui_scale(pygame.Rect(650, line_y + 12, 100, 10))
        bar = pygame_gui.elements.UIImage(rect, bar_surface(rect.width, rect.height, danger), manager=MANAGER)
        bar.disable()
        screen.elements[PREFIX + 'type_bar'] = bar
    screen._ww_danger_selection = signature



def encounter_ratings(screen):
    from scripts.cat.cats import INJURIES, ILLNESSES, PERMANENT
    from scripts.game_structure import constants
    from .patrol_info import reachable_outcomes
    patrol = screen.patrol_obj
    event = patrol.patrol_event
    conditions = {**INJURIES, **ILLNESSES, **PERMANENT}
    category = switch_get_value(Switch.patrol_category)
    rows = []
    for title, successes, failures in (
            ('Proceed', event.success_outcomes, event.fail_outcomes),
            ('Antagonize', event.antag_success_outcomes, event.antag_fail_outcomes)):
        if title == 'Antagonize' and not successes:
            continue
        try:
            allowed = reachable_outcomes(patrol, successes, failures)
            danger = event_danger(event, screen.patrol_type, allowed,
                category=category, conditions=conditions, groups=constants.INJURY_GROUPS)
        except Exception:
            logging.getLogger(__name__).exception('Patrol danger eligibility unavailable')
            danger = rating(None, 'Current encounter eligibility could not be evaluated.')
        rows.append((title, danger))
    return tuple(rows)


def encounter(screen):
    clear(screen)
    rows = encounter_ratings(screen)
    screen._ww_danger_ratings = rows
    for index, (title, danger) in enumerate(rows):
        from .patrol_choices import for_route
        choice = for_route(screen.patrol_obj.patrol_event, 'proceed' if title == 'Proceed' else 'antagonize')
        if choice and choice.reviewed:
            title = choice.risk_label
        if not title.casefold().endswith(' risk'):
            title += ' risk'
        add_bar(screen, str(index), title, danger, (510, 562 + index * 40, 235, 38))
    return rows

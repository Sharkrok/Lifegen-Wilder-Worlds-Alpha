from copy import copy, deepcopy
from .timeline import birth_moon, recorded_moon
STAGES = ('newborn', 'kitten', 'adolescent', 'young adult', 'adult', 'senior adult', 'senior')
MISSING_CONDITIONS = {'NOTAIL': 'lost their tail', 'HALFTAIL': 'lost their tail', 'NOPAW': 'lost a leg', 'NOLEFTEAR': 'lost an ear', 'NORIGHTEAR': 'lost an ear', 'NOEAR': 'lost an ear'}

def appearance(cat, history, age):
    projected = copy(cat)
    projected.pelt = deepcopy(cat.pelt)
    if age >= cat.moons:
        return projected
    birth = birth_moon(history)
    target = birth + age if birth is not None else None
    events = history.scar_events or []
    conditions = cat.permanent_condition or {}
    kept = []
    for scar in cat.pelt.scars:
        condition = conditions.get(MISSING_CONDITIONS.get(scar), {})
        if condition.get('born_with') is True:
            kept.append(scar)
            continue
        dates = []
        for event in events:
            explicit = event.get('scar') == scar or (isinstance(event.get('scars'), list) and scar in event['scars'])
            unambiguous = len(cat.pelt.scars) == 1 and len(events) == 1
            if explicit or unambiguous:
                dates.append(recorded_moon(event.get('moon')))
        dates.append(recorded_moon(condition.get('moon_start')))
        if target is not None and any((date is not None and date <= target for date in dates)):
            kept.append(scar)
    projected.pelt.scars = kept
    if cat.pelt.paralyzed:
        condition = conditions.get('paralyzed', {})
        start = recorded_moon(condition.get('moon_start'))
        projected.pelt.paralyzed = condition.get('born_with') is True or (target is not None and start is not None and (start <= target))
    return projected

def setup(screen):
    screen.valid_life_stages = list(STAGES)
    screen.displayed_life_stage = STAGES.index(str(screen.the_cat.age))

def preview_cat(screen):
    stage = screen.valid_life_stages[screen.displayed_life_stage]
    cat = screen.the_cat
    age = cat.moons if stage == str(cat.age) else min(cat.moons, cat.age_moons[stage][0])
    return appearance(cat, cat.history, age)

def caption(screen):
    from html import escape
    import pygame
    import pygame_gui
    from scripts.ui.scale import ui_scale
    from scripts.ui.theme import get_text_box_theme
    from scripts.game_structure.screen_settings import MANAGER
    previous = screen.cat_elements.get('ww_age_caption')
    if previous is not None:
        previous.kill()
    stage = screen.valid_life_stages[screen.displayed_life_stage]
    state = 'current stage' if stage == str(screen.the_cat.age) else 'future pose preview' if STAGES.index(stage) > STAGES.index(str(screen.the_cat.age)) else 'earlier stage preview'
    text = stage.capitalize() + ' - ' + state + '<br>Current coat and accessories; this is not a historical portrait.'
    if state == 'earlier stage preview':
        text += '<br>Dated scars and paralysis only, at the start of this age range.'
    screen.cat_elements['ww_age_caption'] = pygame_gui.elements.UITextBox(text, ui_scale(pygame.Rect(135, 505, 530, 60)), object_id=get_text_box_theme('#text_box_22_horizcenter'), manager=MANAGER)

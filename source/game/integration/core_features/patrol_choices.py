from wilder_worlds_core import npc_patrol_narration as _ww_npc_narration
from dataclasses import dataclass, asdict
import hashlib
import json
from .patrol_danger import field
APPROACHES = {'task': ('Task', 'Attempt the immediate task, such as hunting, marking or crossing.'), 'investigate': ('Investigate', 'Observe or examine something to gather information.'), 'help': ('Help', 'Offer aid, protection or an attempted rescue.'), 'talk': ('Talk', 'Ask, explain, reassure or negotiate through conversation.'), 'confront': ('Confront', 'Challenge or oppose; specify whether force is intended.'), 'avoid': ('Avoid', 'Decline this action, keep a distance or withdraw as described.')}
POOLS = ('success_outcomes', 'fail_outcomes', 'antag_success_outcomes', 'antag_fail_outcomes')
PATHS = {'proceed': 'proceed', 'antagonize': 'antag', 'not_proceed': 'decline'}

def _choice_payload(event):
    data = {key: field(event, key, '') for key in ('patrol_id', 'intro_text', 'decline_text')}
    for pool in POOLS:
        data[pool] = [field(row, 'text', '') for row in field(event, pool, ()) or ()]
    return data

def contract(event):
    data = _choice_payload(event)
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=True).encode()).hexdigest()

def _authored_event(event):
    filtered = getattr(event, '_ww_filtered_choice_source', None)
    return filtered[0] if filtered is not None and filtered[1] == contract(event) else event

def apply_outcome_subset(event, pools):
    if not pools:
        return
    for pool, outcomes in pools.items():
        if pool not in POOLS:
            raise ValueError('Unknown patrol outcome pool')
        existing = iter(getattr(event, pool))
        if any((not any((candidate is outcome for candidate in existing)) for outcome in outcomes)):
            raise ValueError('Filtered patrol outcomes must retain their original order')
    source = _choice_payload(_authored_event(event))
    for pool in POOLS:
        source[pool] = [{'text': text} for text in source[pool]]
    for pool, outcomes in pools.items():
        setattr(event, pool, outcomes)
    event._ww_filtered_choice_source = (source, contract(event))

def available_routes(event):
    routes = {'proceed', 'not_proceed'}
    if field(event, 'antag_success_outcomes'):
        routes.add('antagonize')
    return routes

@dataclass(frozen=True)
class Choice:
    key: str
    approach: str
    label: str
    description: str
    route: str
    risk_label: str
    reviewed: bool = True

    def receipt(self, event):
        return dict(asdict(self), event=field(event, 'patrol_id'), contract=contract(event))

def validate(event, definition):
    if definition.get('contract') != contract(event):
        raise ValueError('Event wording changed; review its choices again')
    choices = []
    for row in definition.get('choices', ()):
        choice = Choice(**row)
        if choice.approach not in APPROACHES or choice.route not in PATHS or (not choice.key) or (not isinstance(choice.key, str)) or (not choice.reviewed) or (not choice.description.strip()) or (not choice.label.strip()) or (len(choice.label) > 26) or (not choice.risk_label.strip()) or (len(choice.risk_label) > 15):
            raise ValueError('Known approach, short specific action and explanation required')
        if choice.route == 'proceed' and (not all((field(event, key) for key in POOLS[:2]))):
            raise ValueError('Main action needs native outcome pools')
        if choice.route == 'antagonize' and (not all((field(event, key) for key in POOLS[2:]))):
            raise ValueError('Alternate action needs distinct outcome pools')
        if choice.route == 'not_proceed' and (not field(event, 'decline_text')):
            raise ValueError('Avoidance needs an authored result')
        choices.append(choice)
    if len(choices) < 2 or len({c.key for c in choices}) != len(choices) or len({c.label for c in choices}) != len(choices) or (len({c.route for c in choices}) != len(choices)) or (len({c.risk_label for c in choices}) != len(choices)):
        raise ValueError('Choices need distinct actions and outcome routes')
    if {c.route for c in choices} != available_routes(event):
        raise ValueError('Do not silently remove existing actions during conversion')
    return tuple(choices)

def choices_for(event, definitions=None):
    default_definitions = definitions is None
    if definitions is None:
        from .patrol_choice_content import REVIEWED
        definitions = REVIEWED
    source = _authored_event(event)
    identifier = field(source, 'patrol_id')
    definition = definitions.get((identifier, contract(source)), definitions.get(identifier))
    if default_definitions:
        definition = _ww_npc_narration.definition_for(source, contract, identifier) or definition
    if default_definitions and (not definition):
        definition = getattr(event, '_ww_approach_definition', None)
    if not definition and default_definitions and str(identifier).startswith(('brook_wild_', 'brook_pred_')):
        from wilder_worlds_core.wildlife_choices import definition_for
        definition = definition_for(source, contract, identifier)
    if default_definitions:
        definition = _ww_coastal_patrols.definition_for(source, contract) or definition
    if definition:
        try:
            routes = available_routes(event)
            return tuple((choice for choice in validate(source, definition) if choice.route in routes))
        except (ValueError, TypeError):
            pass
    rows = [Choice('legacy_main', 'legacy', 'Proceed', '', 'proceed', 'Proceed', False), Choice('legacy_avoid', 'legacy', 'Do not proceed', '', 'not_proceed', 'Avoid', False)]
    if field(event, 'antag_success_outcomes'):
        rows.append(Choice('legacy_alternate', 'legacy', 'Antagonize', '', 'antagonize', 'Antagonize', False))
    return tuple(rows)

def for_route(event, route):
    return next((c for c in choices_for(event) if c.route == route), None)

def action_label(event, old_label):
    choice = for_route(event, {'Proceed': 'proceed', 'Antagonize': 'antagonize'}.get(old_label))
    return choice.label if choice else old_label

def recorded_choice(patrol, path):
    receipt = getattr(patrol, '_ww_patrol_choice', None)
    event = patrol.patrol_event
    if isinstance(receipt, dict) and receipt.get('event') == field(event, 'patrol_id') and (receipt.get('contract') == contract(event)) and (PATHS.get(receipt.get('route')) == path):
        return dict(receipt)
    return None
from wilder_worlds_core import coastal_patrols as _ww_coastal_patrols

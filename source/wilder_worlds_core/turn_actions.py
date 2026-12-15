"""Versioned native turn-action limits, without feature registration or execution."""
KEY='ww_turn_action_budgets'
ALLOWED=frozenset(('1','2','3','4'))


def participant_ids(value):
    if not isinstance(value,list) or any(not isinstance(item,str) or not item for item in value):
        raise ValueError('Saved patrol participants need review.')
    return list(value)


def snapshot(categories):
    if not isinstance(categories,list) or any(not isinstance(item,str) or item not in ALLOWED for item in categories):
        raise ValueError('Saved patrol activity needs review.')
    return dict(schema=1,patrol_categories=list(categories))


def restore(data,*,player_id=None):
    if KEY not in data:
        # A recorded date participant already spent that date opportunity.
        # Other missing legacy limits cannot be reconstructed from no record.
        return ['4'] if player_id is not None and player_id in participant_ids(data.get('dated_cats',[])) else []
    value=data[KEY]
    if not isinstance(value,dict) or set(value)!={'schema','patrol_categories'} or type(value.get('schema')) is not int or value['schema']!=1:
        raise ValueError('Saved patrol activity has an unsupported format.')
    return snapshot(value['patrol_categories'])['patrol_categories']

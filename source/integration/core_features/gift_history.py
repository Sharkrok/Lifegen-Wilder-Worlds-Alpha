"""Confirmed gift transfers and a strict gift-only history projection."""
from collections import Counter
import re

def is_gift(row):
    return 'gift_exchange' in row.get('types', ()) or row.get('interaction', {}).get('action') == 'gift'

def inventory(cat):
    return Counter(getattr(cat.pelt, 'inventory', ()))

def record(game, giver, receiver, item, before):
    """Record only a real transfer, after the native action has completed."""
    if before[0][item] - inventory(giver)[item] != 1 or inventory(receiver)[item] - before[1][item] != 1:
        return
    from . import journal
    state = getattr(game.clan, '_ww_journal', None)
    if state is None or state.error:
        return
    with state.lock:
        sequence = int(state.extra.get('interaction_sequence', 0)) + 1
        text = f'{giver.name} gave {receiver.name} a gift: ' + str(item).replace('_', ' ').lower() + '.'
        row = dict(moon=game.clan.age, observed_moon=game.clan.age, interaction_sequence=sequence, category='Gift exchange', text=text, cats=[giver.ID, receiver.ID], actors={c.ID: journal.actor_snapshot(c) for c in (giver, receiver)}, roles={}, types=['interaction_result', 'gift_exchange'], interaction=dict(action='gift', giver=giver.ID, recipient=receiver.ID, item=str(item)), week=journal.calendar_week(game.clan), observed_week=journal.calendar_week(game.clan))
        row['uid'] = journal.digest(['gift_exchange', row])
        state.records[row['uid']] = row
        state.extra['interaction_sequence'] = sequence
        state.dirty = True

def install_journal(module):
    from functools import wraps
    if getattr(module, '_ww_gift_history_view', False):
        return
    native = module.view

    @wraps(native)
    def view(game, cat_id=None, category='All'):
        if category == 'Gifts':
            return tuple((row for row in native(game, cat_id, 'All') if is_gift(row)))
        return native(game, cat_id, category)
    module.view = view
    module._ww_gift_history_view = True

def confirmed_gift(native):
    from functools import wraps
    @wraps(native)
    def give(screen, *args, **kwargs):
        from scripts.game_structure import game
        from . import journal
        if getattr(game.clan, '_ww_journal', None) is None:
            journal.load(game, from_save=False)
        giver, receiver = game.clan.your_cat, screen.selected_cat
        item = screen.selected_accessory
        before = inventory(giver), inventory(receiver)
        result = native(screen, *args, **kwargs)
        record(game, giver, receiver, item, before)
        return result
    return give

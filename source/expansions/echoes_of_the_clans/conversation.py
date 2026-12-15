from .selection import _guard
from .social import effect_text, log_exchange, relationship
from .transaction import changing

def available(report, first, second, action):
    ids = {identifier for group in report['delegations'].values() for identifier in group}
    if report.get('phase') != 'active' or not first or (not second) or (first is second) or first.dead or second.dead or (str(first.ID) not in ids) or (str(second.ID) not in ids) or getattr(first, 'faded', False) or getattr(second, 'faded', False) or (action not in ('talk', 'flirt', 'insult')):
        return False
    if action == 'flirt' and (not (first.is_dateable(second) and second.is_dateable(first))):
        return False
    return not any((row.get('action') == action and row.get('ids') == [str(first.ID), str(second.ID)] for row in report.get('player_interactions', [])))

def converse(owner, game, identifier, target, action, *, expected_clan, expected_tick):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    first = game.clan.your_cat
    second = owner.all_cats.get(target)
    if not available(report, first, second, action):
        return None
    for cat in (first, second):
        groups = [group for group, ids in report['delegations'].items() if str(cat.ID) in ids]
        if len(groups) != 1 or str(cat.status.group_ID) != groups[0] or cat.status.is_outsider:
            raise ValueError('The Gathering conversation participant changed Clans')
    with changing(owner, game):
        changes = {'like': 3, 'trust': 2, 'comfort': 2} if action == 'talk' else {'like': -4, 'trust': -2, 'comfort': -2} if action == 'insult' else {'romance': 3, 'like': 2, 'comfort': 1}
        actual = [relationship(first, second, changes), relationship(second, first, changes)]
        verb = {'talk': 'exchange stories beneath the Great Oak', 'flirt': 'share a flirtatious conversation at the edge of the hollow', 'insult': 'trade sharp words, drawing disapproving glances from nearby delegates'}[action]
        row = dict(ids=[str(first.ID), str(second.ID)], action=action, changes=actual, text=str(first.name) + ' and ' + str(second.name) + ' ' + verb + '. ' + effect_text([str(first.name), str(second.name)], actual))
        from .conversation_replies import reply as _ww_gathering_reply
        _ww_reply = _ww_gathering_reply(owner, game, report, first, second, action)
        if _ww_reply is not None:
            row['dialogue_id'], _ww_line = _ww_reply
            row['text'] += '\n\n' + str(second.name) + ': ' + _ww_line
        log_exchange(first, second, row['text'])
        report.setdefault('player_interactions', []).append(row)
        report.setdefault('social', []).append(row)
    return row

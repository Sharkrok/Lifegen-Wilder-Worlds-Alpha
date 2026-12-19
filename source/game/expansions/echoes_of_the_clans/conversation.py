from wilder_worlds_core.services import optional_callback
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

def topics(report, first, second, *, owner=None, game=None):
    """Only offer a visitor a conversation while both cats are at the Gathering."""
    from wilder_worlds_core.border_greeting import contact
    from wilder_worlds_core.services import rank
    if not available(report, first, second, 'talk') or first.status.group_ID == second.status.group_ID:
        return {}
    options = {'trail': 'Compare hunting tricks', 'company': 'Sit together'}
    previous = contact(first, second) or {}
    trust = getattr(second.relationships.get(first.ID), 'trust', 0)
    if previous.get('response') == 'ignored' or trust < 0:
        options['repair'] = 'Try to clear the air'
    elif first.moons >= 12 and rank(first) in ('warrior', 'deputy', 'leader') and (rank(second) == 'warrior') and (second.moons >= 14):
        options['signal'] = 'Agree on a border signal'
    if game is not None and owner is not None:
        from . import herb_visits
        options.update(herb_visits.options(owner, game, first, second))
        invite = optional_callback(game, 'native.social.border.invite')
        if invite and (label := invite(first, second, game)):
            options['visit'] = label
    return options

def exchange(first, second, topic, week):
    from wilder_worlds_core.border_greeting import CONTACTS, contact
    from wilder_worlds_core.services import history_beginning, rank
    previous = contact(first, second) or {}
    trust = getattr(second.relationships.get(first.ID), 'trust', 0)
    reply = previous.get('response')
    note = dict(home=str(first.status.group_ID), neighbor=str(second.status.group_ID), topic=topic, week=week)
    if reply == 'answered':
        opening = '“I saw your tail before I saw you!”'
    elif reply == 'ignored':
        opening = '“I called to you at the border. Did you hear me?”'
    elif trust < 0:
        opening = '“What is it this time?”'
    elif previous.get('topic') == 'trail':
        opening = '“Have you tried that hunting trick yet?”'
    elif previous.get('topic') == 'company':
        opening = '“I saved you a spot.”'
    elif previous:
        opening = '“There you are! I wondered if you’d come.”'
    else:
        opening = '“Mind if I join you?”'
    if topic == 'repair':
        detail = 'You explain why you kept walking. “I wish you’d told me then.”' if reply == 'ignored' else 'You ask if you can start over. “Give me time.”'
        changes = {'trust': 2}
    elif topic == 'signal':
        detail = 'You agree to flick your tails twice if you meet on the border. “Just a hello. We both stay on our own side.”'
        note['signal'] = week
        changes = {'trust': 3, 'like': 2}
    elif topic == 'trail':
        if trust < 0:
            detail = '“I’ll tell you how I hunt. Where I hunt is my business.”'
        elif previous.get('topic') == 'trail':
            detail = 'You try the crouch together. “Better! This time I barely heard you.”'
        elif 'apprentice' in rank(second):
            detail = '“My mentor says I stalk like a badger. Watch my paws. Am I really that loud?”'
        else:
            detail = '“See how the grass bends? I wait for the wind to rustle it before I move.”'
        changes = {'respect': 2, 'like': 1}
    else:
        if trust < 0:
            detail = 'You sit a tail-length apart. Neither of you moves any closer.'
        elif previous.get('topic') == 'company':
            detail = 'You settle shoulder to shoulder. This time the silence feels easy.'
        else:
            detail = 'You find a quiet spot away from the crowd. “I can hear myself think again.”'
        changes = {'comfort': 2} if trust < 0 else {'comfort': 3, 'like': 2}
    if 'signal' not in note and type(previous.get('signal')) is int and (not reply):
        if 0 <= week - previous['signal'] <= 12:
            note['signal'] = previous['signal']
    book = history_beginning(first).setdefault(CONTACTS, {})
    if not isinstance(book, dict):
        raise ValueError('Your Gathering memories need review.')
    book[str(second.ID)] = note
    return (changes, f'{second.name} turns to you. {opening} {detail}')

def small_talk(first, second, week):
    edge = second.relationships.get(first.ID)
    turn = week // 4 + sum(map(ord, str(second.ID)))
    opening = f'As {first.name} approaches, {second.name} looks up.'
    if getattr(edge, 'trust', 0) < 0:
        opening = f'{second.name} gives {first.name} a wary glance.'
        line = ('I can spare a moment. What did you want to ask?', 'Keep your voice down. I’m trying to listen.')[turn % 2]
    elif getattr(edge, 'comfort', 0) >= 40 or getattr(edge, 'like', 0) >= 40:
        opening = f'{second.name} waves {first.name} over with a flick of the tail.' if turn % 2 else f'{second.name} brightens at the sight of {first.name}.'
        line = ('There you are! Come sit with me. I want to hear how you’ve been.', 'I hoped I’d see you tonight. Tell me what I’ve missed.', 'I saved you a spot. Quick, before someone else squeezes in!', 'I was beginning to think I’d have to wait until next time to see you.')[turn % 4]
    elif first.status.group_ID == second.status.group_ID:
        line = ('Can you see past all those ears? I picked the worst spot in the clearing.', 'If I miss anything, will you tell me on the way home?')[turn % 2]
    else:
        line = ('What’s the walk here like from your camp?', 'You can always tell who’s here for the first time. Look at those wide eyes!', 'Do your apprentices practice what they’ll say at their first Gathering, too?', 'Can you hear the cheering from your camp, or is it too far away?')[turn % 4]
    return f'{opening} “{line}”'

def converse(owner, game, identifier, target, action, *, expected_clan, expected_tick):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    first = game.clan.your_cat
    second = owner.all_cats.get(target)
    topic = None
    if isinstance(action, str) and action.startswith('talk:'):
        topic = action[5:]
        if topic not in topics(report, first, second, owner=owner, game=game):
            return None
        action = 'talk'
    if not available(report, first, second, action):
        return None
    for cat in (first, second):
        groups = [group for group, ids in report['delegations'].items() if str(cat.ID) in ids]
        if len(groups) != 1 or str(cat.status.group_ID) != groups[0] or cat.status.is_outsider:
            raise ValueError('The Gathering conversation participant changed Clans')
    with changing(owner, game):
        changes = {'like': 3, 'trust': 2, 'comfort': 2} if action == 'talk' else {'like': -4, 'trust': -2, 'comfort': -2} if action == 'insult' else {'romance': 3, 'like': 2, 'comfort': 1}
        if topic and topic.startswith('herbs.'):
            from . import herb_visits
            changes, dialogue = herb_visits.exchange(owner, game, first, second, topic)
        elif topic == 'visit':
            invite = optional_callback(game, 'native.social.border.invite')
            changes, dialogue = invite(first, second, game, accept=True)
        elif topic:
            changes, dialogue = exchange(first, second, topic, expected_tick)
        if not topic:
            if action == 'talk':
                dialogue = small_talk(first, second, expected_tick)
            elif action == 'flirt':
                dialogue = f'{first.name} leans in to whisper something to {second.name}. For a moment, the noise of the Gathering fades away.'
            else:
                dialogue = f'{first.name} takes a jab at {second.name} just as the crowd falls quiet. Several heads turn.'
        actual = [relationship(first, second, changes), relationship(second, first, changes)]
        row = dict(ids=[str(first.ID), str(second.ID)], action=action, changes=actual, text=dialogue + ' ' + effect_text([str(first.name), str(second.name)], actual))
        if topic == 'visit':
            row['friend_visit'] = True
        from .conversation_replies import reply as _ww_gathering_reply
        _ww_reply = _ww_gathering_reply(owner, game, report, first, second, action)
        if _ww_reply is not None:
            row['dialogue_id'], _ww_line = _ww_reply
            row['text'] += '\n\n' + str(second.name) + ': ' + _ww_line
        log_exchange(first, second, row['text'])
        report.setdefault('player_interactions', []).append(row)
        report.setdefault('social', []).append(row)
    return row

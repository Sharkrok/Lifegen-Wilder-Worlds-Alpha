from wilder_worlds_core import young_parenthood as _ww_young
from html import escape
import logging
import random
from wilder_worlds_core.services import optional_callback
from . import flirt_drama as rules
from . import native
from .joining_transaction import atomic
KEY = 'ww_flirt_drama'
PENDING = '_ww_flirt_attempt'

def state(player):
    beginning = player.history.beginning or {}
    if KEY in beginning:
        value = rules.validate(beginning[KEY], player.ID)
        if any((event['player'] != player.ID for event in value['flirts'].values())):
            raise ValueError('Flirting history belongs to a different player cat.')
        return value
    return rules.new(player.ID)

def present(game, *cats):
    from scripts.cat.cats import Cat
    if not cats or not native.available(game):
        return False
    if any((cat is None or Cat.all_cats.get(cat.ID) is not cat or cat.dead or cat.faded or (cat.moons < 6) or (not cat.in_camp) or cat.status.is_lost() or cat.status.is_shunned() for cat in cats)):
        return False
    group = cats[0].status.group_ID
    if group is None or any((cat.status.group_ID != group for cat in cats)):
        return False
    away = optional_callback(game, 'native.camp.away_on_journey')
    return away is None or not any((away(cat) for cat in cats))

def snapshot(value, viewer, player):
    relation = viewer.relationships.get(player.ID)
    mates = set(viewer.mate)
    return dict(prior_incidents=sum((row['viewer'] == viewer.ID and row['status'] == 'responded' for row in value['incidents'].values())), trait=str(viewer.personality.trait), native_mate=player.ID in mates and viewer.ID in player.mate, native_multi=len(player.mate) > 1 or len(mates) > 1, committed_elsewhere=bool(mates - {player.ID}), **{name: getattr(relation, name, 0) for name in ('trust', 'comfort', 'romance', 'like', 'respect')})

def _discover(value, viewer, player, at_tick):
    opinion = snapshot(value, viewer, player)
    return rules.discover(value, viewer.ID, player.ID, at_tick, opinion, opinion['native_mate'])

def _adjust(viewer, player, deltas):
    if not deltas:
        return dict(before={}, after={})
    if player.ID not in viewer.relationships:
        viewer.create_one_relationship(player)
    relation = viewer.relationships[player.ID]
    before = {name: getattr(relation, name) for name in deltas}
    for name, amount in deltas.items():
        setattr(relation, name, before[name] + amount)
    return dict(before=before, after={name: getattr(relation, name) for name in deltas})

def _commit(game, player, value, *, discoveries=(), response=None, invitation=None):
    from scripts.game_structure.game.switches import Switch, switch_set_value
    pending = [(cat, value['incidents'][key]) for cat, key in discoveries if key and (not value['incidents'][key]['applied'])]

    def store():
        for cat, row in pending:
            row['native_effects'] = _adjust(cat, player, row['deltas'])
            row['applied'] = True
        if response:
            cat, key, deltas = response
            value['responses'][key]['native_effects'] = _adjust(cat, player, deltas)
        if invitation is not None:
            from scripts.event_class import Single_Event
            game.cur_events_list.append(Single_Event(f'{escape(str(invitation.name))} asks to speak with you in private.', 'relation', invitation.ID))
        player.history.beginning = {**(player.history.beginning or {}), KEY: value}
        switch_set_value(Switch.saved_clan, False)
    affected = [cat for cat, row in pending if row['deltas']]
    if response and response[2]:
        affected.append(response[0])
    if affected or invitation is not None:
        with atomic(game, [player, *affected], rng=random):
            store()
    else:
        store()

def _record(game, player, target, identifier, accepted, source, witnesses):
    tick = native.tick(game)
    value = state(player)
    if identifier in value['flirts']:
        previous = value['flirts'][identifier]
        rules.record(value, identifier, player.ID, target.ID, previous['week'], source, accepted)
        return
    value = rules.record(value, identifier, player.ID, target.ID, tick, source, accepted)
    encounter = value['flirts'][identifier]
    encounter['native_commitments_recorded'] = True
    from scripts.cat.cats import Cat
    for mate_id in player.mate:
        mate = Cat.all_cats.get(mate_id)
        if mate is None or player.ID not in mate.mate or mate.dead or mate.faded:
            continue
        multi = len(player.mate) > 1 or len(mate.mate) > 1
        encounter['boundaries'].setdefault(rules.pair(player.ID, mate_id), dict(kind='nonexclusive' if multi else 'exclusive', source='native_mate', week=tick, mutual=True))
    discoveries = []
    for observer in witnesses:
        value = rules.learn(value, identifier, observer.ID, 'witness', player.ID, tick)
        value, incident = _discover(value, observer, player, tick)
        discoveries.append((observer, incident))
    _commit(game, player, value, discoveries=discoveries)

def executed(game, target, identifier, *, accepted=None, source='auto', witnesses=()):
    player = game.clan.your_cat
    if not present(game, player, target) or not _ww_young.flirt_allowed(player, target):
        raise ValueError('Flirting requires an available native pair.')
    observers = tuple(witnesses)
    if any((observer is player or observer is target for observer in observers)) or not present(game, player, target, *observers):
        raise ValueError('A witness must be present for the encounter.')
    _record(game, player, target, identifier, accepted, source, observers)

def stage(game, profile):
    player, target = (game.clan.your_cat, profile.the_cat)
    setattr(game, PENDING, None)
    if present(game, player, target) and profile.validate_flirt(target, player) and _ww_young.flirt_allowed(player, target):
        setattr(game, PENDING, (game.clan, player, target, native.tick(game)))

def resolve(game, talk, category):
    attempt = getattr(game, PENDING, None)
    setattr(game, PENDING, None)
    if category != 'flirt' or attempt is None:
        return
    clan, player, target, tick = attempt
    if clan is not game.clan or player is not clan.your_cat or target is not talk.the_cat or (talk.dialogue_class.you is not player) or (tick != native.tick(game)) or (not present(game, player, target)):
        return
    try:
        from scripts.cat.cats import Cat
        tags = talk.chosen_text_value.get('tags', ())
        accepted = False if 'reject' in tags else True if 'accept' in tags else None
        identifier = f'manual:{player.ID}:{target.ID}:{tick}'
        value = state(player)
        candidates = {row['target'] for row in value['flirts'].values() if row['week'] == tick}
        candidates.update(player.mate)
        candidates.update((key.split('>', 1)[1] for key in value['agreements'] if key.startswith(player.ID + '>')))
        witnesses = []
        if not player.not_working() and (not target.not_working()):
            for cat_id in sorted(candidates - {player.ID, target.ID}):
                observer = Cat.all_cats.get(cat_id)
                if present(game, player, target, observer) and (not observer.not_working()) and (rules.roll(str(clan.name), identifier, cat_id) < 35):
                    witnesses.append(observer)
        executed(game, target, identifier, accepted=accepted, source='manual', witnesses=witnesses)
    except ValueError as error:
        logging.getLogger(__name__).warning('Flirt history retained for review: %s', error)

def pending(value, viewer):
    return [row for row in value['incidents'].values() if row['viewer'] == viewer.ID and row['status'] == 'pending']

def guard_auto(game, target):
    player = game.clan.your_cat
    value = state(player)
    if rules.pair(player.ID, target.ID) in value['paused']:
        return 'paused'
    if any((row['feeling'] in ('breach', 'hurt') for row in pending(value, target))):
        return 'player_response_required'
    return None

def reveal_to_player(game, target):
    player = game.clan.your_cat
    if not present(game, player, target):
        raise ValueError('This conversation must wait until you are together.')
    value = state(player)
    current = next(iter(pending(value, target)), None)
    if current is not None and (not current['player_known']):
        current['player_known'] = True
        _commit(game, player, value)
    return current

def respond(game, target, incident_id, choice):
    player = game.clan.your_cat
    if not present(game, player, target):
        raise ValueError('This conversation must wait until you are together.')
    value = state(player)
    current = next(iter(pending(value, target)), None)
    if current is None or current['id'] != incident_id:
        raise ValueError('This conversation has already moved on.')
    tick = native.tick(game)
    opinion = snapshot(value, target, player)
    value, deltas = rules.respond(value, incident_id, choice, opinion, tick)
    offer = None
    if choice == 'boundaries':
        value, offer = rules.propose(value, player.ID, target.ID, opinion, tick)
    _commit(game, player, value, response=(target, incident_id, deltas))
    return offer

def negotiate(game, target, kind=None):
    player = game.clan.your_cat
    if not present(game, player, target) or not _ww_young.flirt_allowed(player, target):
        raise ValueError('These cats cannot make a flirting agreement right now.')
    value, tick = (state(player), native.tick(game))
    if kind is None:
        value, answer = rules.propose(value, player.ID, target.ID, snapshot(value, target, player), tick)
    else:
        value = rules.agree(value, player.ID, target.ID, kind, tick)
        answer = kind
    _commit(game, player, value)
    return answer

def _compare_contacts(game, player, value, now, cats):
    recent = {}
    for encounter in value['flirts'].values():
        tick = encounter['week']
        if now - 4 <= tick < now:
            recent.setdefault(tick, {})[encounter['target']] = encounter['id']
    for tick, contacts in sorted(recent.items()):
        targets = sorted(contacts)
        for index, first_id in enumerate(targets):
            for second_id in targets[index + 1:]:
                token = f'{tick}:{first_id}:{second_id}'
                if token in value['conversations'] or rules.roll(game.clan.name, token, now) >= 30:
                    continue
                first, second = (cats.get(first_id), cats.get(second_id))
                if not present(game, first, second):
                    continue
                first_edge = first.relationships.get(second_id)
                second_edge = second.relationships.get(first_id)
                if max(getattr(first_edge, 'trust', 0), getattr(second_edge, 'trust', 0)) < 10:
                    continue
                value = rules.learn(value, contacts[first_id], second_id, 'conversation', first_id, now)
                value = rules.learn(value, contacts[second_id], first_id, 'conversation', second_id, now)
                value, first_incident = _discover(value, first, player, tick)
                value, second_incident = _discover(value, second, player, tick)
                value['conversations'][token] = dict(week=now, actors=[first_id, second_id])
                return (value, ((first, first_incident), (second, second_incident)))
    return (value, ())

def _invitation(game, player, value, now, cats):
    concerns = {}
    for row in value['incidents'].values():
        if row.get('invited_week') == now:
            return None
        if row['status'] == 'pending':
            concerns.setdefault(row['viewer'], row)
    priority = {'breach': 0, 'hurt': 1, 'clarify': 2}
    candidates = [row for row in concerns.values() if row['feeling'] in priority and (not row['player_known']) and ('invited_week' not in row)]
    for row in sorted(candidates, key=lambda item: (priority[item['feeling']], item['week'], item['viewer'])):
        speaker = cats.get(row['viewer'])
        if present(game, player, speaker):
            row['invited_week'] = now
            return speaker
    return None

def advance(game):
    from scripts.cat.cats import Cat
    player = game.clan.your_cat
    if player is None or player.dead or KEY not in (player.history.beginning or {}):
        return
    try:
        now = native.tick(game)
        value, discoveries = _compare_contacts(game, player, state(player), now, Cat.all_cats)
        speaker = _invitation(game, player, value, now, Cat.all_cats)
        if discoveries or speaker is not None:
            _commit(game, player, value, discoveries=discoveries, invitation=speaker)
    except ValueError as error:
        logging.getLogger(__name__).warning('Flirt conversation history retained for review: %s', error)

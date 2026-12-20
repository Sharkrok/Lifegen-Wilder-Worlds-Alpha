from functools import wraps
from threading import RLock
from html import escape
from .death_news import beginning, episode, known, knowledge_groups, player_source, reports, subject, KNOWN
from .transaction import changing
from .state import player_group
from wilder_worlds_core.personal_feed import gathering_source
KEY = 'ww_death_news'
_lock = RLock()

def state(game, *, create=False):
    root = game.clan.your_cat.history.beginning or {}
    value = root.get(KEY)
    if value is None:
        if KEY in root:
            raise ValueError('The saved delayed death news needs review')
        if not create:
            return None
        value = dict(schema=1, pending={}, processed_reports=[])
        beginning(game.clan.your_cat)[KEY] = value
    if not isinstance(value, dict) or type(value.get('schema')) is not int or value['schema'] != 1 or (not isinstance(value.get('pending'), dict)) or (not isinstance(value.get('processed_reports'), list)):
        raise ValueError('The saved delayed death news needs review')
    if any((not isinstance(i, str) or not i for i in value['processed_reports'])) or len(set(value['processed_reports'])) != len(value['processed_reports']):
        raise ValueError('The saved delayed news receipts need review')
    from wilder_worlds_core.death_record_review import token_subject
    for token, row in value['pending'].items():
        if not isinstance(row, dict) or token_subject(token) != row.get('cause') or (not isinstance(row.get('recipients'), list)) or any((not isinstance(i, str) or not i for i in row['recipients'])) or (len(set(row['recipients'])) != len(row['recipients'])):
            raise ValueError('The saved delayed grief recipients need review')
    return value

def meaningful(relation):
    tiers = getattr(relation, 'get_reltype_tiers', None)
    if callable(tiers):
        return any((any((getattr(tier, flag, False) for flag in ('is_extreme_pos', 'is_mid_pos', 'is_extreme_neg', 'is_mid_neg'))) for tier in tiers()))
    return any((abs(getattr(relation, key, 0)) >= 40 for key in ('like', 'romance', 'respect', 'trust', 'comfort')))

def queue(cause, owner, game):
    groups = knowledge_groups(cause, game)
    recipients = [str(cat.ID) for cat in owner.all_cats.values() if not cat.dead and (not cat.status.is_outsider) and (cat.moons >= 1) and (str(cause.ID) in cat.relationships) and meaningful(cat.relationships[str(cause.ID)]) and (not known(cat, cause, game, groups))]
    if not recipients:
        return
    value = state(game, create=True)
    row = value['pending'].setdefault(episode(cause), dict(cause=str(cause.ID), recipients=[]))
    row['recipients'] = sorted(set(row['recipients']) | set(recipients))

def call_native(native, cause, body, owner, game, allowed=None):
    with _lock:
        return _call_native(native, cause, body, owner, game, allowed)

def _call_native(native, cause, body, owner, game, allowed=None):
    changed = []
    groups = knowledge_groups(cause, game)
    try:
        for cat in owner.all_cats.values():
            if cause.ID not in cat.relationships:
                continue
            if allowed is not None and str(cat.ID) not in allowed or not known(cat, cause, game, groups):
                original = cat.relationships
                view = dict(original)
                view.pop(cause.ID, None)
                changed.append((cat, original))
                cat.relationships = view
        return native(cause, body)
    finally:
        for cat, original in changed:
            cat.relationships = original

def install(owner, game):
    if owner.__dict__.get('_ww_echoes_native_grief') is not None:
        return
    native_grief = owner.grief
    native_die = owner.die

    @wraps(native_grief)
    def grief(cause, body):
        if getattr(game, 'clan', None) is None:
            return native_grief(cause, body)
        with _lock, changing(owner, game):
            state(game)
            queue(cause, owner, game)
            return call_native(native_grief, cause, body, owner, game)

    @wraps(native_die)
    def die(cause, body=True, grief_allowed=True):
        if getattr(game, 'clan', None) is not None:
            state(game)
        was_dead = cause.dead
        result = native_die(cause, body=body, grief_allowed=grief_allowed)
        if not was_dead and cause.dead and grief_allowed and (getattr(game, 'clan', None) is not None):
            with _lock, changing(owner, game):
                queue(cause, owner, game)
        return result
    owner.grief = grief
    owner.die = die
    owner._ww_echoes_native_grief = native_grief

def _current_fact(fact, cause):
    if subject(fact) != str(cause.ID):
        return False
    token = fact.get('ww_death_episode')
    if token is not None:
        return token == episode(cause)
    return 'ww_death_episode' not in (cause.history.beginning or {}) and getattr(cause, 'revives', 0) == 0

def news_lead(source, recipient, messenger=None):
    listener = escape(str(recipient.name))
    if source == 'private_message':
        return f'{listener} gets the news in private.'
    if source == 'Gathering':
        return f'Word comes back to {listener} from the Gathering.'
    if source == 'conversation' and messenger is not None:
        return f'{escape(str(messenger.name))} breaks the news to {listener}.'
    return f'{listener} hears what happened.'

def deliver(owner, game, *, event_factory, only=None, recipient_ids=None, process_reports=True):
    native = getattr(owner, '_ww_echoes_native_grief', None)
    if native is None:
        return []
    value = state(game)
    new = []
    for report in reports(game) if process_reports else ():
        if not report.get('delivered') or report.get('superseded'):
            continue
        if value is not None and report['id'] in value['processed_reports']:
            continue
        for fact in report.get('facts', []):
            cause = owner.all_cats.get(subject(fact))
            if cause is None or not cause.dead or (not _current_fact(fact, cause)):
                continue
            value = state(game, create=True)
            for cat in owner.all_cats.values():
                if cat is game.clan.your_cat and (not gathering_source(report, cat, player_group(report))):
                    continue
                if not cat.dead and report.get('delegations', {}).get(str(cat.status.group_ID)):
                    beginning(cat).setdefault(KNOWN, {}).setdefault(episode(cause), dict(source='Gathering', report=report['id']))
        if value is not None:
            value['processed_reports'].append(report['id'])
    if value is None:
        return []
    for token, row in list(value['pending'].items()):
        if only is not None and token not in only:
            continue
        cause = owner.all_cats.get(row['cause'])
        if cause is None or not cause.dead or episode(cause) != token:
            del value['pending'][token]
            continue
        row['recipients'] = [i for i in row['recipients'] if i in owner.all_cats and (not owner.all_cats[i].dead)]
        ready = {i for i in row['recipients'] if known(owner.all_cats[i], cause, game)}
        if recipient_ids is not None:
            ready &= set(recipient_ids)
        if ready:
            counts = {i: len(game.clan.grief_strings.get(i, [])) for i in ready}
            call_native(native, cause, False, owner, game, ready)
            import random
            for identifier in ready:
                cat = owner.all_cats[identifier]
                items = game.clan.grief_strings.get(identifier, [])
                fresh = items[counts[identifier]:]
                del items[counts[identifier]:]
                if not items:
                    game.clan.grief_strings.pop(identifier, None)
                if not cat.status.alive_in_your_cat_group:
                    continue
                for text, actors, kind in fresh:
                    if kind == 'minor':
                        cat.get_new_thought(text, other_cat=cause)
                    else:
                        cat.faith -= round(random.uniform(-1, 0), 2)
                        if known(game.clan.your_cat, cause, game):
                            receipt = (cat.history.beginning or {}).get(KNOWN, {}).get(token, {})
                            source = receipt.get('source')
                            identifiers = list(actors)
                            messenger = None
                            if source in ('conversation', 'private_message') and (cat is game.clan.your_cat or receipt.get('messenger') == game.clan.your_cat.ID):
                                messenger = owner.all_cats.get(receipt.get('messenger'))
                                if messenger is not None and messenger.ID not in identifiers:
                                    identifiers.append(messenger.ID)
                            lead = news_lead(source, cat, messenger)
                            if cat is not game.clan.your_cat and source in ('conversation', 'private_message'):
                                lead = ''
                            elif cat is game.clan.your_cat:
                                if source == 'Gathering':
                                    speaker = player_source(cat, cause, game)
                                    if speaker == cat.ID:
                                        lead = 'You hear the news at the Gathering.'
                                    else:
                                        messenger = owner.all_cats.get(speaker)
                                        if not messenger:
                                            continue
                                        if speaker not in identifiers:
                                            identifiers.append(speaker)
                                        lead = f'{escape(str(messenger.name))} comes straight to you after the Gathering and breaks the news.'
                                elif source in ('conversation', 'private_message'):
                                    if not messenger:
                                        continue
                                    told = any((getattr(item, '_ww_private_death_delivery', None) == token and {cat.ID, messenger.ID, cause.ID} <= set(item.cats_involved) for item in game.cur_events_list))
                                    lead = '' if told else f'{escape(str(messenger.name))} draws you aside to break the news.'
                            event = event_factory(_ww_group_grief.delivery(text, lead + ' ' + text if lead else text, source), ['birth_death', 'relation'], cats_involved=identifiers)
                            event._ww_private_death_delivery = token
                            event._ww_event_unknown_fields = {**(getattr(event, '_ww_event_unknown_fields', None) or {}), 'ww_grief_witnesses': [cat.ID]}
                            if cat is game.clan.your_cat:
                                event._ww_grief_lead = lead
                            game.cur_events_list.append(event)
                            new.append(event)
            row['recipients'] = [i for i in row['recipients'] if i not in ready]
        if not row['recipients']:
            del value['pending'][token]
    return _ww_group_grief.publish(owner, game, new)
from expansions.a_thousand_moons import grouped_grief as _ww_group_grief

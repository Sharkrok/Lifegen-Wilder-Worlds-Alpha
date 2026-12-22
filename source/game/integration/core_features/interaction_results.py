"""Observe committed native interaction boundaries without replaying effects."""
from collections import Counter
from functools import wraps
import logging

from .feelings import METRICS, LABELS
from .journal import calendar_week

logger = logging.getLogger(__name__)


def snapshot(cats):
    opinions, actors = {}, {}
    for key, cat in tuple(cats.items()):
        identifier = str(key)
        actors[identifier] = {
            'name': str(cat.name),
            'inventory': tuple(getattr(getattr(cat, 'pelt', None), 'inventory', ())),
            'mates': tuple(str(i) for i in getattr(cat, 'mate', ())),
            'illnesses': tuple(sorted(getattr(cat, 'illnesses', {}))),
            'injuries': tuple(sorted(getattr(cat, 'injuries', {}))),
        }
        for target_id, record in tuple(cat.relationships.items()):
            if (str(record.cat_from.ID) == identifier and str(record.cat_to.ID) == str(target_id)):
                opinions[(identifier, str(target_id))] = tuple(getattr(record, metric) for metric in METRICS)
    return opinions, actors


def describe(before, after):
    old_opinions, old_actors = before
    new_opinions, new_actors = after
    lines, affected = [], set()
    def name(identifier):
        return new_actors.get(identifier, old_actors.get(identifier, {})).get('name', 'Recorded cat #' + identifier)
    for source, target in sorted(old_opinions.keys() | new_opinions.keys()):
        old, new = old_opinions.get((source, target)), new_opinions.get((source, target))
        if old == new:
            continue
        affected.update((source, target))
        if old is None or new is None:
            detail = 'record removed' if new is None else 'new record: ' + ', '.join(
                f'{label} {value:g}' for label, value in zip(LABELS, new))
        else:
            detail = ', '.join(f'{label} {first:g} to {last:g} ({last-first:+g})'
                               for label, first, last in zip(LABELS, old, new) if first != last)
        lines.append(f'{name(source)} toward {name(target)}: {detail}.')
    for identifier in sorted(old_actors.keys() & new_actors.keys()):
        old, new = old_actors[identifier], new_actors[identifier]
        for key, label in (('inventory', 'Accessory'), ('mates', 'Mate'),
                           ('illnesses', 'Illness'), ('injuries', 'Injury')):
            removed, added = Counter(old[key]) - Counter(new[key]), Counter(new[key]) - Counter(old[key])
            for change, values in (('added', added), ('removed', removed)):
                for value, count in sorted(values.items()):
                    affected.add(identifier)
                    item = name(value) if key == 'mates' else str(value)
                    lines.append(f'{name(identifier)}: {label.lower()} {change}: {item}'
                                 + (f' ({count})' if count > 1 else '') + '.')
    return lines, sorted(affected)


class Boundary:
    def __init__(self, game, cats, label, participants=(), metadata=None):
        self.game, self.cats, self.label = game, cats, label
        self.participants = tuple(str(c.ID) for c in participants if c is not None)
        self.metadata = dict(metadata or {})
        self.outcome = ''
        self.before = None
        self.row_uid = None

    def __enter__(self):
        try:
            self.before = snapshot(self.cats)
        except Exception:
            logger.exception('Interaction result snapshot unavailable')
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if exc_type is not None or self.before is None:
            return False
        try:
            from . import journal
            after = snapshot(self.cats)
            lines, affected = describe(self.before, after)
            journal.capture(self.game)
            state = getattr(self.game.clan, '_ww_journal', None)
            if state is None or state.error:
                return False
            with state.lock:
                sequence = int(state.extra.get('interaction_sequence', 0)) + 1
                title = self.label + (f' ({self.outcome})' if self.outcome else '')
                identifiers = sorted(set(affected) | set(self.participants))
                actors = {i: {'name': after[1].get(i, self.before[1].get(i, {})).get('name', 'Recorded cat #' + i),
                              'pronouns': {}} for i in identifiers}
                row = {'uid': journal.digest(['interaction', self.game.clan.age, sequence]),
                       'moon': self.game.clan.age, 'observed_moon': self.game.clan.age,
                       'week': calendar_week(self.game.clan), 'observed_week': calendar_week(self.game.clan),
                       'category': title, 'text': '\n'.join(lines) or
                       'No changes to recorded feelings, mates, accessories, illnesses or injuries.',
                       'cats': identifiers, 'actors': actors, 'roles': {},
                       'types': ['interaction_result'], 'interaction': dict(self.metadata),
                       'interaction_sequence': sequence}
                state.records[row['uid']] = row
                self.row_uid = row['uid']
                state.extra['interaction_sequence'] = sequence
                state.dirty = True
        except Exception:
            # Observability must never fail a completed native interaction.
            logger.exception('Interaction result could not be recorded')
        return False


def record_scene(function):
    @wraps(function)
    def wrapped(self, current_scene, dialogue_object, cat_dict):
        from scripts.game_structure import game
        from scripts.cat.cats import Cat
        from scripts.game_structure.game.switches import Switch, switch_get_value
        action = switch_get_value(Switch.talk_category)
        label = {'flirt': 'Flirt scene result', 'insult': 'Insult scene result'}.get(action, 'Talk scene result')
        metadata = {'scene': current_scene}
        offer = dialogue_object.get('_ww_social_news')
        if isinstance(offer, dict) and offer.get('menu'):
            metadata['news_menu'] = True
        if isinstance(offer, dict) and isinstance(offer.get('fact'), dict):
            fact = offer['fact']
            if fact.get('uid') and fact.get('private') is False:
                from wilder_worlds_core.social_news import conversation_id
                metadata['news_conversation'] = conversation_id(self.cat, self.you, game, fact)
        if action == 'insult' and dialogue_object.get('insult_withheld') is True:
            label = 'Insult withheld scene result'
            metadata['insult_delivered'] = False
        with Boundary(game, Cat.all_cats, label, (self.you, self.cat), metadata) as boundary:
            result=function(self, current_scene, dialogue_object, cat_dict)
        if action=='insult' and boundary.row_uid is not None:
            try:
                from .repair import capture
                capture(game,self.you,self.cat,boundary.row_uid,current_scene,dialogue_object,cat_dict)
            except (ValueError,KeyError,TypeError,AttributeError,OSError):
                logger.exception('The insult conversation could not be retained for a later apology')
        return result
    return wrapped


def record_action(function):
    @wraps(function)
    def wrapped(self, talk_type=''):
        from scripts.game_structure import game
        actors = (game.clan.your_cat, self.the_cat)
        with Boundary(game, {cat.ID: cat for cat in actors},
                      {'flirt': 'Flirt action result', 'insult': 'Insult action result'}.get(talk_type, 'Talk action result'),
                      actors, {'action': talk_type}) as boundary:
            result=function(self, talk_type)
        if talk_type=='insult' and boundary.row_uid is not None:
            try:
                from .lesson_support import clock
                state=game.clan._ww_journal
                with state.lock:
                    before=boundary.before[0];like,trust=METRICS.index('like'),METRICS.index('trust')
                    friends=all((row:=before.get((str(a.ID),str(b.ID)))) is not None and row[like]>=30 and row[trust]>=30
                        for a,b in (actors,tuple(reversed(actors))))
                    state.records[boundary.row_uid]['insult_context_before']=dict(clock=list(clock(game)),
                        roles={'actor':str(actors[0].ID),'target':str(actors[1].ID)},friends=friends)
                    state.dirty=True
            except Exception:
                logger.exception('Optional apology context could not be retained after the completed insult')
        return result
    return wrapped

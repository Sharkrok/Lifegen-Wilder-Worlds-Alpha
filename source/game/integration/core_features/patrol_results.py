from wilder_worlds_core import df_meetings as _ww_df_meetings
'Archive the results already produced for the native patrol interface.'
from functools import wraps
from html.parser import HTMLParser
import logging
logger = logging.getLogger(__name__)

class NativeText(HTMLParser):

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag in ('br', 'p', 'div'):
            self.parts.append('\n')
        elif tag not in ('a', 'b', 'i', 'u', 'font', 'span', 'strong', 'em'):
            self.parts.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        if tag == 'br':
            return
        if tag in ('p', 'div'):
            self.parts.append('\n')
        elif tag not in ('a', 'b', 'i', 'u', 'font', 'span', 'strong', 'em'):
            self.parts.append('</' + tag + '>')

def native_text(value):
    parser = NativeText()
    parser.feed(value)
    parser.close()
    return ''.join(parser.parts).strip()

def append_result(game, patrol, path, result, participants, roll):
    from . import journal
    if not patrol.patrol_event or not isinstance(result, tuple) or len(result) != 4:
        return None
    narrative, effects, relationships, _art = result
    if not isinstance(narrative, str) or not isinstance(effects, str):
        return None
    if path != 'decline':
        from wilder_worlds_core.relationship_options import remember_patrol
        remember_patrol(getattr(game.clan, 'your_cat', None), participants)
    actors = {str(cat.ID): {'name': str(cat.name), 'pronouns': {}} for cat in participants if cat is not None}
    for group in getattr(patrol, 'new_cats', ()):
        for cat in group if isinstance(group, (list, tuple)) else (group,):
            if hasattr(cat, 'ID'):
                actors[str(cat.ID)] = {'name': str(cat.name), 'pronouns': {}}
    blocks = result_blocks(narrative, effects, relationships, actors, getattr(patrol, '_ww_rogue_track_pending', None))
    journal.capture(game)
    state = getattr(game.clan, '_ww_journal', None)
    if state is None or state.error:
        return None
    with state.lock:
        sequence = int(state.extra.get('interaction_sequence', 0)) + 1
        title = 'Patrol declined' if path == 'decline' else 'Patrol success' if roll is True else 'Patrol failure' if roll is False else 'Patrol completed'
        decision = 'Did not proceed' if path == 'decline' else 'Antagonize' if path == 'antag' else 'Proceed'
        from .patrol_choices import recorded_choice
        choice = recorded_choice(patrol, path)
        if choice and choice['reviewed']:
            decision = choice['label']
        uid = journal.digest(['patrol', game.clan.age, sequence])
        state.records[uid] = {'uid': uid, 'moon': game.clan.age, 'observed_moon': game.clan.age, 'week': journal.calendar_week(game.clan), 'observed_week': journal.calendar_week(game.clan), 'category': title, 'text': decision + '\n\n' + '\n\n'.join(blocks), 'cats': sorted(actors), 'actors': actors, 'roles': {}, 'types': ['patrol_result'], 'interaction_sequence': sequence, 'patrol': {'id': patrol.patrol_event.patrol_id, 'path': path, 'success': None if path == 'decline' else roll}}
        _ww_rogue_tracks.attach(patrol, state.records[uid], _ww_rogue_track_owner, game)
        _ww_border_marks.attach(patrol, state.records[uid])
        _ww_remembrance.attach_patrol(patrol, state.records[uid])
        _ww_patrol_evidence.attach(game, patrol, state.records[uid], participants, _ww_remembrance.public_narrative(patrol, native_text(narrative)), native_text(effects))
        _ww_hub_reports.attach(game, patrol, state.records[uid], participants)
        _ww_archive_patrol_recap(game, state.records[uid], native_text(narrative), participants)
        _ww_attach_dialogue_patrol(game, state.records[uid], participants)
        state.extra['interaction_sequence'] = sequence
        if choice:
            state.records[uid]['patrol']['choice'] = choice
        state.dirty = True
    _ww_completed_rescue(game, patrol, path, uid)
    return uid

def record_roll(function):

    @wraps(function)
    def wrapped(self, *args, **kwargs):
        result = function(self, *args, **kwargs)
        self._ww_patrol_success = result[1]
        return result
    return wrapped

def record_patrol(function):

    @wraps(function)
    def wrapped(self, path='proceed'):
        from scripts.game_structure import game
        clan = game.clan
        participants = tuple(self.patrol_cats)
        _ww_df_meeting = _ww_df_meetings.patrol_context(game, self, participants)
        self._ww_patrol_success = None
        self._ww_patrol_record = None
        self._ww_patrol_rescue_pairs = None
        self._ww_public_patrol_outcome = None
        self._ww_patrol_intro_cast = (self.patrol_event, tuple(getattr(self.patrol_event, 'chosen_lifegen_cats', ()) or ()))
        self._ww_public_patrol_context = _ww_patrol_evidence.context(game, self, participants)
        result = function(self, path)
        result = _ww_border_marks.completed(self, game, _ww_border_marks_owner, path, result)
        result = _ww_remembrance.completed_patrol(self, game, _ww_border_marks_owner, path, result)
        if game.clan is clan:
            try:
                self._ww_patrol_record = append_result(game, self, path, result, participants, self._ww_patrol_success)
            except Exception:
                logger.exception('Completed patrol result could not be archived')
        if game.clan is clan:
            try:
                _ww_df_meetings.patrol_completed(_ww_df_meeting, game, self, path, result, self._ww_patrol_record)
            except Exception:
                logger.exception('Completed Dark Forest meeting evidence could not be retained')
        self._ww_patrol_choice = None
        return _ww_patrol_rescue_details(game, self._ww_patrol_record, result)
    return wrapped
from wilder_worlds_core.rescue_events import completed_patrol as _ww_completed_rescue
from wilder_worlds_core.rescue_events import patrol_details as _ww_patrol_rescue_details
from .camp_visit import archive_patrol_recap as _ww_archive_patrol_recap
from .dialogue_saved_context import attach as _ww_attach_dialogue_patrol
import sys as _ww_war_history_sys
from integration.core_features.dialogue_war_history import install_results
install_results(_ww_war_history_sys.modules[__name__])

def shared_notes(messages, actors):
    names = [actor['name'] for actor in actors.values()]
    distinct = [name for name in names if name and names.count(name) == 1]
    pairs = {}
    for text, owners in messages.items():
        if len(owners) != 1:
            continue
        actor = next(iter(owners))
        if not hasattr(actor, 'ID'):
            continue
        first = str(actor.name)
        if first not in distinct:
            continue
        for second in distinct:
            if first == second:
                continue
            a, b = (first + ' and ' + second + ' ', second + ' and ' + first + ' ')
            if text.startswith(b):
                a, b = (b, a)
            if not text.startswith(a):
                continue
            tail = text[len(a):]
            other = messages.get(b + tail, {})
            if len(other) == 1 and next(iter(other.values())) == second:
                pairs.setdefault(tail, {})[first, second] = text
                break
    for tail, entries in pairs.items():
        group = [name for name in distinct if any((name == first for first, _ in entries))]
        if not all(((second, first) in entries for first, second in entries)):
            continue
        for text in entries.values():
            messages.pop(text)
        if len(entries) == len(group) * (len(group) - 1):
            subject = ', '.join(group[:-1]) + ' and ' + group[-1]
            messages[subject + ' ' + tail] = {}
        else:
            for (first, second), text in entries.items():
                if first < second:
                    messages[text] = {}

def result_blocks(narrative, effects, relationships, actors, tracking):
    messages = {}
    if isinstance(relationships, dict):
        for cat, text in relationships.items():
            if not isinstance(text, str):
                continue
            if hasattr(cat, 'ID'):
                actors[str(cat.ID)] = {'name': str(cat.name), 'pronouns': {}}
            name = str(cat.name) if hasattr(cat, 'name') else 'Clan' if cat == 'clan' else 'Relationship change'
            for part in native_text(text).split('\n\n'):
                part = part.strip()
                if not part:
                    continue
                if tracking:
                    part = part.removesuffix(' (positive effect)').removesuffix(' (negative effect)')
                messages.setdefault(part, {})[cat] = name
    summary = native_text(effects)
    if messages:
        summary = summary.removesuffix('Relationships changed.').strip()
    reflection = tracking.get('_reflection') if isinstance(tracking, dict) else None
    if reflection and messages:
        narrative = tracking.get('_scene', narrative)
        observer = actors.get(str(tracking['observer']))
        if observer and summary == observer['name'] + ' has a claw wound.':
            summary = 'You have a claw wound.'
    blocks = [value for value in (native_text(narrative), summary) if value]
    if reflection and messages:
        return [*blocks, reflection]
    if not tracking:
        shared_notes(messages, actors)
    notes = []
    for message, owners in messages.items():
        if tracking or not owners:
            notes.append(message)
            continue
        names = list(owners.values())
        if len(names) == 1 and message.startswith(names[0] + ' '):
            notes.append(message)
            continue
        label = names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]
        notes.append(label + ': ' + message)
    if notes:
        blocks.append((' ' if tracking else '\n').join(notes))
    return blocks
from wilder_worlds_core import patrol_evidence as _ww_patrol_evidence
from wilder_worlds_core import hub_reports as _ww_hub_reports
from wilder_worlds_core import border_marks as _ww_border_marks
from scripts.cat.cats import Cat as _ww_border_marks_owner
from wilder_worlds_core import remembrance as _ww_remembrance
from scripts.cat.cats import Cat as _ww_rogue_track_owner
from wilder_worlds_core import rogue_tracks as _ww_rogue_tracks

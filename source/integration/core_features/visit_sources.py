
from copy import deepcopy
from . import activity_stories, journal, kit_play, lesson_support as social
from .activity_supplies import scope
from wilder_worlds_core import knowledge_receipts as receipts
from wilder_worlds_core.clan_relations import groups


def import_stories(value, game):
    from .activity_supplies import state_key
    saved = social.state(game)
    imported = {story.get('origin_story') for story in value['stories'].values()}
    for group in groups(game.clan):
        if state_key(game, activity_stories.KEY, group) not in saved.extra:
            continue
        source = activity_stories.data(game, group)
        for uid, original in source['stories'].items():
            if uid in imported:
                continue
            story = dict(deepcopy(original), origin_story=uid, resource_group=group,
                source_clock=deepcopy(source['receipts']['events'][uid]['clock']))
            event = receipts.record(value['receipts'], 'story_saved',
                dict(actor=story['listener'], target=story['owner']), list(social.clock(game)),
                'completed', [story['owner']], metadata=story)
            value['stories'][event['uid']] = story
            imported.add(uid)


def validate_sources(value, game):
    for story in value['stories'].values():
        if 'origin_story' not in story:
            continue
        source_store = activity_stories.data(game, story['resource_group'])
        source = source_store['stories'].get(story['origin_story'])
        original = {key: item for key, item in story.items() if key not in ('origin_story', 'resource_group', 'source_clock')}
        if (source != original or story['source_clock'] != source_store['receipts']['events'][story['origin_story']]['clock']):
            raise ValueError('A visit story lost its original firsthand account.')
    for event in value['receipts']['events'].values():
        if event['kind'] != 'childhood_play_verified':
            continue
        meta = event['metadata']
        source_store = kit_play.data(game)
        original = source_store['kit_memories'].get(meta.get('source_memory'))
        if (original is None or journal.digest(original) != meta.get('source_digest')
                or meta.get('source_clock') != source_store['receipts']['events'][meta['source_memory']]['clock']):
            raise ValueError('A recalled childhood game lost its actual play record.')


def remembered(value, game, one, two, kind):
    result = []
    for memory in kit_play.remembered(game, one, two, kind):
        uid = memory['uid']
        original = {key: item for key, item in memory.items() if key != 'uid'}
        known = next((event for event in value['receipts']['events'].values()
            if event['kind'] == 'childhood_play_verified' and event['metadata'].get('source_memory') == uid), None)
        if known is None:
            source = kit_play.data(game)['receipts']['events'][uid]
            known = receipts.record(value['receipts'], 'childhood_play_verified',
                dict(actor=str(one.ID), target=str(two.ID)), list(social.clock(game)), 'verified',
                [str(one.ID), str(two.ID)], metadata=dict(source_memory=uid, source_digest=journal.digest(original),
                    source_clock=deepcopy(source['clock'])))
        result.append(dict(memory, uid=known['uid']))
    return result


def public_patrols(game):
    runtime = game._wilder_worlds_runtime
    if ('beyond-the-borders.report-expeditions' not in runtime.capabilities
            or scope(game) != '1'):
        return []
    from . import expedition_records
    try:
        rows = expedition_records.rows(game.clan, social.clock(game)[1], canonical=True)
    except ValueError:
        return []
    return [dict(id=row['id'], status=row['status'], revision=row['revision'])
            for row in rows if row['status'] == 'in_progress']


def declined_comfort(game, saved, extra, record, one, two):
    from types import SimpleNamespace
    from . import lesson_dialogue as writing
    bank = writing.candidates()
    options = [key for key, row in bank.items()
        if row['route'] == 'comfort_declined' and row.get('guard') == 'actual_decline']
    staged = SimpleNamespace(lock=saved.lock, records=saved.records, extra=extra, dirty=saved.dirty)
    chosen = writing.select(game, staged, dict(kind='social_action', uid=record['uid'],
        sequence=record['interaction_sequence'], action='comfort', accepted=False), one, two, options)
    if chosen:
        record.update(text=chosen['text'], writing_dialogue=chosen)
    return record['text']

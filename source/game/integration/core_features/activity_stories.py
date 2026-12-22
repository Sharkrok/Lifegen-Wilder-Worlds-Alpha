
from copy import deepcopy
from . import journal, lesson_support as social
from .activity_supplies import home, state_key
from wilder_worlds_core import knowledge_receipts as receipts

KEY = 'ww_activity_stories'


def data(game,group=None):
    saved = social.state(game)
    old = saved.extra.get(state_key(game, KEY,group))
    if old is None:
        return dict(schema=1, clan=str(game.clan.name), receipts=receipts.fresh(game.clan.name), stories={})
    if (not isinstance(old, dict) or old.get('schema') != 1 or old.get('clan') != str(game.clan.name)
            or not isinstance(old.get('stories'), dict)):
        raise ValueError('The saved firsthand stories need review.')
    value = deepcopy(old)
    value['receipts'] = receipts.read(value['receipts'], game.clan.name)
    from .camp_activities import data as resources
    events = resources(game,group)['receipts']['events']
    for uid, story in value['stories'].items():
        event = value['receipts']['events'].get(uid)
        source = events.get(story.get('source'))
        row = saved.records.get(story.get('source'))
        if (not event or event['kind'] != 'story_saved' or story != event['metadata']
                or not source or source['kind'] != 'camp_activity_result'
                or journal.digest(source) != story.get('source_digest') or not row
                or set(source['roles'].values()) != {story.get('owner'), story.get('listener')}):
            raise ValueError('A saved story lost its actual shared activity.')
    return value


def save_activity_story(game, saved, one, two, row, native):
    if (native['metadata'].get('accepted') is not True
            or not social.willing(one, two, 'save_activity_story', list(social.clock(game)), game.clan.name)):
        return
    value = data(game)
    story = dict(owner=str(two.ID), listener=str(one.ID), source=row['uid'], source_digest=journal.digest(native),
        action=native['metadata']['activity'], facts=deepcopy(native['metadata']['facts']), home=home(game), account=row['text'])
    event = receipts.record(value['receipts'], 'story_saved', dict(actor=str(one.ID), target=str(two.ID)),
        list(social.clock(game)), 'completed', [str(two.ID)], metadata=story)
    value['stories'][event['uid']] = story
    saved.extra[state_key(game, KEY)] = value

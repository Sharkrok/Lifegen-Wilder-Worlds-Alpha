
from copy import deepcopy
from dataclasses import replace
from wilder_worlds_core import event_receipts as receipts
from wilder_worlds_core.hearing_jurisdiction import current_group
from . import camp_work, lesson_support as social, spend_time

KEY = 'ww_family_materials'


def context(game):
    stamp = spend_time.calendar(game)
    group = current_group(game.clan.your_cat, game.clan)
    if group is None:
        raise ValueError('Choose family members in their current Clan.')
    return social.state(game), stamp, group


def data(game):
    saved, stamp, group = context(game)
    old = saved.extra.get(camp_work.storage_key(KEY, group))
    if old is None:
        value = dict(schema=1, clan=str(game.clan.name), group=group,
                     receipts=receipts.fresh(game.clan.name))
    else:
        if (not isinstance(old, dict) or old.get('schema') != 1
                or old.get('clan') != str(game.clan.name) or old.get('group') != group):
            raise ValueError('The saved family bedding supplies need review.')
        value = deepcopy(old)
        value['receipts'] = receipts.read(value['receipts'], game.clan.name)
    work = camp_work.CampWork.load(saved, stamp, group)
    value['materials'] = dict(moss=work.moss, branches=work.branches)
    return value


def store(game, value):
    saved, _, group = context(game)
    if value['group'] != group:
        raise ValueError('The family supply plan belongs to another Clan.')
    saved.extra[camp_work.storage_key(KEY, group)] = {
        key: deepcopy(raw) for key, raw in value.items() if key != 'materials'}


def record(value, game, one, two, kind, before, after, **metadata):
    return receipts.record(value['receipts'], kind,
        dict(actor=str(one.ID), target=str(two.ID)), list(social.clock(game)),
        'completed', [str(one.ID), str(two.ID)], metadata=dict(
            group=value['group'], materials_delta={key: delta for key, delta in dict(moss=after.moss-before.moss,
            branches=after.branches-before.branches).items() if delta}, before=before.encode(),
            after=after.encode(), **metadata))


def perform(value, game, one, two, action):
    if action != 'gather':
        raise ValueError('Choose a family bedding-material trip.')
    saved, stamp, group = context(game)
    before = camp_work.CampWork.load(saved, stamp, group)
    invitation = spend_time.Invitation.open(game, two if game.clan.your_cat is one else one)
    after, _, _ = before.apply(invitation, 'gather', material_route='mixed')
    source = record(value, game, one, two, 'materials_gathered', before, after)
    saved.extra[camp_work.storage_key(camp_work.KEY, group)] = after.encode()
    value['materials'] = dict(moss=after.moss, branches=after.branches)
    return dict(material_source=source['uid'], materials_delta=source['metadata']['materials_delta'])


def material_change(value, game, one, two, delta, kind, **metadata):
    if delta != {'moss': -1} or kind != 'family_nest_moss_used':
        raise ValueError('A family nest uses exactly one gathered moss bundle.')
    saved, stamp, group = context(game)
    before = camp_work.CampWork.load(saved, stamp, group)
    if before.moss < 1:
        raise ValueError('Gather a moss bundle before preparing this nest.')
    after = replace(before, moss=before.moss-1)
    source = record(value, game, one, two, kind, before, after, **metadata)
    saved.extra[camp_work.storage_key(camp_work.KEY, group)] = after.encode()
    value['materials']['moss'] = after.moss
    return source


def fresh_moss(game):
    saved, stamp, group = context(game)
    return camp_work.CampWork.load(saved, stamp, group).gathered_tick == stamp.tick


def events(game, group):
    saved = social.state(game)
    old = saved.extra.get(camp_work.storage_key(KEY, group))
    if old is None:
        return {}
    if old.get('group') != group or old.get('clan') != str(game.clan.name):
        raise ValueError('The family nest lost its Clan supply record.')
    return receipts.read(old['receipts'], game.clan.name)['events']


from dataclasses import replace
from . import camp_work, lesson_support as social, spend_time
from wilder_worlds_core.hearing_jurisdiction import current_group


def scope(game, group=None):
    from wilder_worlds_core.clan_relations import groups
    group = current_group(game.clan.your_cat, game.clan) if group is None else str(group)
    if group not in groups(game.clan):
        raise ValueError('Choose companions in their current Clan.')
    return group


def state_key(game, key, group=None):
    return camp_work.storage_key(key, scope(game, group))


def native(game, group=None):
    return camp_work.CampWork.load(social.state(game), spend_time.calendar(game), scope(game, group))


def read(game, value, group=None):
    work = native(game, group)
    value['materials'].update(moss=work.moss, branches=work.branches)
    value['facilities']['den'] = dict(inspected=work.den != 'unchecked',
        drafty=None if work.den == 'unchecked' else work.den == 'drafty')
    return value


def material_change(value, game, one, two, delta, kind, **details):
    from .camp_activities import event
    before = native(game)
    if (set(delta)-set(value['materials']) or any(type(amount) is not int for amount in delta.values())
            or any(value['materials'][key]+amount < 0 for key, amount in delta.items())):
        raise ValueError('Those materials are no longer available.')
    after = replace(before, moss=before.moss+delta.get('moss', 0), branches=before.branches+delta.get('branches', 0))
    if after.moss < 0 or after.branches < 0:
        raise ValueError('The shared camp supplies changed. Review the task again.')
    source = event(value, game, one, two, kind, dict(materials_delta=delta,
        native_group=scope(game), native_before=before.encode(), native_after=after.encode(), **details))
    saved = social.state(game)
    saved.extra[state_key(game, camp_work.KEY)] = after.encode()
    for key, amount in delta.items():
        value['materials'][key] += amount
    if kind == 'materials_gathered':
        saved.extra[state_key(game, camp_work.KEY)] = replace(after, gathered_tick=spend_time.calendar(game).tick).encode()
    return source


def store(game, value, key, group=None):
    work = native(game, group)
    den = value['facilities']['den']
    status = 'unchecked' if not den['inspected'] else 'drafty' if den['drafty'] else 'patched'
    bedding_moon = work.bedding_moon
    if status == 'patched' and any(event['kind'] == 'bedding_completed'
            and event['clock'] == list(social.clock(game)) for event in value['receipts']['events'].values()):
        bedding_moon = spend_time.calendar(game).moon
    saved = social.state(game)
    saved.extra[state_key(game, camp_work.KEY, group)] = replace(work, den=status, bedding_moon=bedding_moon).encode()
    saved.extra[state_key(game, key, group)] = value


def gather_reason(game):
    return native(game).reason('gather', spend_time.calendar(game))


def scene(game):
    result = social.scene(game)
    result['biome'] = camp_work.biome(game, spend_time.Invitation.open(game, game.clan.your_cat))
    return result


def home(game):
    return dict(group=scope(game), biome=scene(game)['biome'])


def site_id(game, kind):
    from .journal import digest
    return digest([kind, str(game.clan.name), home(game)])


def has_water(game):
    return camp_work.invitation_pool(game, spend_time.Invitation.open(game, game.clan.your_cat)) is not None

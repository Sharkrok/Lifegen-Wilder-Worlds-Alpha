from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.services import rank, history_beginning
from .state import current, read, player_group, living_player_group
from .transaction import changing
from .social import social
from .leaders import prepare_choice as prepare_leader_choice

def tick(game):
    weekly = getattr(game, '_ww_weekly_loop_enabled', False)
    clock = getattr(game.clan, '_ww_weekly_clock', None) if weekly else None
    if weekly and clock is None:
        raise ValueError('The active Gathering weekly clock is missing')
    return Calendar.load(game.clan.age, clock).tick

def _ids(values):
    if not isinstance(values, list) or any((not isinstance(i, str) or not i for i in values)) or len(set(values)) != len(values):
        raise ValueError('The saved Gathering selection identities need review')
    return values

def selected(report):
    selection = report.get('selection')
    if not isinstance(selection, dict):
        raise ValueError('The saved Gathering selection needs review')
    result = {}
    members = set()
    for group, info in selection.items():
        if not isinstance(group, str) or not group or (not isinstance(info, dict)):
            raise ValueError('Invalid Gathering group')
        required = _ids(info.get('required'))
        chosen = _ids(info.get('chosen'))
        authority = _ids(info.get('authority'))
        bundles = info.get('bundles')
        capacity = info.get('capacity')
        if type(capacity) is not int or capacity < 0 or (not isinstance(bundles, list)) or (not set(authority) <= set(required)):
            raise ValueError('The saved Gathering delegation limits need review')
        mentors = set()
        all_ids = set(required)
        ids = list(required)
        for bundle in bundles:
            if not isinstance(bundle, dict):
                raise ValueError('The saved mentor group needs review')
            mentor = bundle.get('mentor')
            children = _ids(bundle.get('ids'))
            if not isinstance(mentor, str) or mentor in mentors or (not children) or (children[0] != mentor) or set(children) & all_ids:
                raise ValueError('The saved Gathering mentor groups overlap')
            mentors.add(mentor)
            all_ids.update(children)
            if mentor in chosen:
                ids.extend(children)
        if not set(chosen) <= mentors or len(ids) > capacity or set(ids) & members:
            raise ValueError('The saved Gathering delegation exceeds its limits')
        members.update(ids)
        result[group] = ids
    return result

def _guard(owner, game, identifier, expected_clan, expected_tick, *, allow_pending=False):
    if game.clan is not expected_clan or type(expected_tick) is not int or tick(game) != expected_tick:
        raise ValueError('The active Gathering changed. Reopen the delegation.')
    report = current(game, identifier)
    pending = (read(game) or {}).get('pending', {})
    retained = allow_pending and report is not None and (pending.get('moon') == report.get('moon')) and (pending.get('report_id', report.get('id')) == report.get('id')) and (not report.get('delivered'))
    adopted = report is not None and report.get('retained_visit') == {'schema': 1, 'moon': report.get('moon')} and (report.get('visit_version') == 1) and (not report.get('delivered')) and (report.get('phase') in ('invitation', 'active', 'farewell', 'completed'))
    if report is None or (report.get('moon') != game.clan.age and (not retained) and (not adopted)) or report.get('mc_id', str(game.clan.your_cat.ID)) != str(game.clan.your_cat.ID):
        raise ValueError('The Gathering choice belongs to another meeting')
    if owner.all_cats.get(str(game.clan.your_cat.ID)) is not game.clan.your_cat:
        raise ValueError('The active Gathering player changed')
    if 'player_group' in report and report.get('phase') in ('selection', 'invitation', 'active', 'farewell') and (player_group(report) != living_player_group(game)):
        raise ValueError('The player is no longer part of this Gathering delegation')
    return report

def adopt(owner, game, identifier, *, expected_clan, expected_tick, den_choice=None):
    report = _guard(owner, game, identifier, expected_clan, expected_tick, allow_pending=True)
    if report.get('visit_version') or report.get('delivered'):
        return report
    if report.get('selection'):
        raise ValueError('Unversioned Gathering delegate choices need review before adoption')
    fixed = {}
    attendance = report.get('attendance', {})
    if not isinstance(attendance, dict) or set(attendance) != set(report.get('delegations', {})):
        raise ValueError('Legacy Gathering attendance needs review')
    for group, rows in attendance.items():
        if not isinstance(rows, list) or any((not isinstance(row, dict) or not isinstance(row.get('id'), str) or (not isinstance(row.get('name'), str)) or (not isinstance(row.get('role'), str)) for row in rows)) or [row['id'] for row in rows] != report['delegations'][group]:
            raise ValueError('Legacy Gathering attendance and saved delegates disagree')
        fixed[group] = dict(required=list(report['delegations'][group]), chosen=[], bundles=[], capacity=len(rows), authority=[row['id'] for row in rows if row['role'] in ('leader', 'deputy')])
    selected(dict(selection=fixed))
    with changing(owner, game):
        report.update(visit_version=1, mc_id=str(game.clan.your_cat.ID), selection=fixed, selection_pending=False, selection_committed=True, phase=('active' if report.get('resolved') else 'invitation') if report.get('attended') else 'absent')
        report['retained_visit'] = {'schema': 1, 'moon': report['moon']}
        for rows in report.get('attendance', {}).values():
            for row in rows:
                cat = owner.fetch_cat(row['id'])
                if cat:
                    history_beginning(cat)['gathering_last_attended'] = max(int(history_beginning(cat).get('gathering_last_attended', -10000)), report['moon'])
        prepare_leader_choice(report, game, den_choice)
    if report['phase'] == 'absent':
        from .optional_stories import meeting
        meeting(owner, game, report)
    return report

def _authority(report, game):
    player = game.clan.your_cat
    group = player_group(report)
    if group is None or group != living_player_group(game) or str(player.ID) not in report['selection'].get(group, {}).get('authority', []) or (rank(player) not in ('leader', 'deputy')):
        raise ValueError('The player can no longer choose this delegation')

def toggle(owner, game, identifier, mentor, *, expected_clan, expected_tick):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    selected(report)
    _authority(report, game)
    if report.get('phase') != 'selection' or report.get('selection_committed'):
        raise ValueError('The Gathering selection is already closed')
    group = player_group(report)
    info = report['selection'][group]
    bundle = next((row for row in info['bundles'] if row['mentor'] == mentor), None)
    if bundle is None:
        raise ValueError('This Gathering mentor group is unavailable')
    if mentor not in info['chosen'] and len(selected(report)[group]) + len(bundle['ids']) > info['capacity']:
        return False
    with changing(owner, game):
        if mentor in info['chosen']:
            info['chosen'].remove(mentor)
        else:
            info['chosen'].append(mentor)
    return True

def _commit(report, owner, game, rng, *, generate_social, den_choice, duty_active):
    if report.get('selection_committed'):
        return report
    from .attendance import available
    delegations = selected(report)
    attendance = {}
    for group, identifiers in delegations.items():
        rows = []
        for identifier in identifiers:
            cat = owner.all_cats.get(identifier)
            if cat is None or str(cat.status.group_ID) != group or (not available(cat, game.clan.age, duty_active=duty_active)):
                raise ValueError('A chosen Gathering delegate is no longer available')
            rows.append(dict(id=identifier, name=str(cat.name), role=rank(cat)))
        attendance[group] = rows
    report['attendance'] = attendance
    report['delegations'] = delegations
    player_clan = player_group(report)
    report['attended'] = player_clan is not None and str(game.clan.your_cat.ID) in delegations.get(player_clan, [])
    for identifiers in delegations.values():
        for identifier in identifiers:
            history_beginning(owner.all_cats[identifier])['gathering_last_attended'] = report['moon']
    report.update(selection_committed=True, selection_pending=False, phase='invitation' if report['attended'] else 'absent')
    if report['attended']:
        contacts = [identifier for group, ids in delegations.items() if group != player_clan for identifier in ids]
        read(game)['pending'] = dict(moon=report['moon'], report_id=report['id'], contact_id=rng.choice(contacts) if contacts else None, choices=['listen', 'mediate', 'speak', 'auto'])
        report['resolved'] = False
    else:
        report['resolved'] = True
    from .expedition_news import offer_commission, publish as publish_expedition_news
    publish_expedition_news(owner, game, report)
    if generate_social:
        social(owner, game, report, rng)
    from .disclosures import prepare_extensions
    prepare_extensions(report, owner, game)
    prepare_leader_choice(report, game, den_choice)
    if report['phase'] == 'absent':
        from .patrol_agendas import prepare as prepare_agendas
        prepare_agendas(owner, game, report)
        from .optional_stories import meeting
        meeting(owner, game, report)
    offer_commission(owner, game, report, rng)
    from wilder_worlds_core.leadership_challenge import gathering as review_leadership_challenges
    review_leadership_challenges(owner, game, report)
    return report

def prepare(owner, game, identifier, *, expected_clan, expected_tick, rng, den_choice=None, duty_active=None, check_world=None):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    if report.get('visit_version') == 1:
        return report
    selected(report)
    with changing(owner, game, rng=rng, check_world=check_world):
        report.update(visit_version=1, mc_id=str(game.clan.your_cat.ID))
        pending = str(game.clan.your_cat.ID) in report['selection'].get(player_group(report), {}).get('authority', [])
        report['selection_pending'] = pending
        report['phase'] = 'selection' if pending else 'invitation' if report.get('attended') else 'absent'
        if not pending:
            _commit(report, owner, game, rng, generate_social=False, den_choice=den_choice, duty_active=duty_active)
    return report

def commit(owner, game, identifier, *, expected_clan, expected_tick, rng, den_choice=None, duty_active=None):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    if report.get('selection_committed'):
        return report
    selected(report)
    _authority(report, game)
    if report.get('phase') != 'selection':
        raise ValueError('This Gathering is not awaiting delegate selection')
    with changing(owner, game, rng=rng):
        return _commit(report, owner, game, rng, generate_social=True, den_choice=den_choice, duty_active=duty_active)

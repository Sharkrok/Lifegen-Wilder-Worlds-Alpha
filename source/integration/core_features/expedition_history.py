
from integration.quarter_moon.clock import Calendar
from wilder_worlds_core import expedition_archive
from wilder_worlds_core.hearing_jurisdiction import current_group

from .expedition_records import validate_namespace, weekly_view


def accessible(world):
    return (hasattr(world, expedition_archive.FIELD)
            and current_group(world.your_cat, world) == '1')


def _receipt(receipts, kind, identifier):
    value = receipts.get(f'{kind}:{identifier}')
    if not isinstance(value, dict):
        return None
    digest = value.get('digest')
    if isinstance(digest, str) and len(digest) == 64 and all(c in '0123456789abcdef' for c in digest):
        return value
    return None


def _public_sources(store, ledger, now):
    from expansions.beyond_the_borders.report_expeditions import _report

    sources = {}
    for report in store['reports']:
        moon = report.get('moon')
        meeting = report.get('native_meeting_id')
        if type(moon) is not int or moon < 0 or meeting != f'native-gathering:{moon}':
            continue
        tick = Calendar(moon).tick
        if (tick > now or ('clock_unit' in report
                and (report['clock_unit'] != 'weeks' or report.get('tick') != tick))
                or _receipt(ledger['receipts'], 'gathering', meeting) is None):
            continue
        for source in report['actionable_reports']:
            if source.get('public') is not True:
                continue
            source = _report(source)
            issue, clan = source['issue'], source['clan']
            incident = store.get('native_incidents', {}).get(issue)
            location = source['location']
            if (not incident or incident['id'] != issue or incident['reporter'] != clan
                    or incident['location'] != location or source['id'] != f'{meeting}:{issue}'
                    or (location != f'border:{clan}' and (clan != '1'
                        or location != f'native-event:{issue}' or not incident.get('native_event_id')))):
                continue
            key = (meeting, source['id'], clan)
            if key in sources:
                raise ValueError('Duplicate public expedition report')
            sources[key] = tick, source
    return sources


def _attempts(lead, ledger, now):
    recorded = []
    for attempt in lead['attempts']:
        identifier, started = attempt['id'], attempt['started']
        receipt = _receipt(ledger['receipts'], 'expedition_start', identifier)
        assignment = receipt.get('assignment', {}) if receipt is not None else {}
        if (type(started) is not int or not 0 <= started <= now
                or assignment.get('lead') != lead['id'] or assignment.get('location') != lead['location']
                or assignment.get('attempt') != identifier or assignment.get('party') != attempt['party']):
            raise ValueError('Expedition departure evidence is missing')
        result = attempt.get('result')
        if result is not None:
            tick, text = result['tick'], result['text']
            if (type(tick) is not int or not started <= tick <= now or not isinstance(text, str)
                    or not text.strip() or result['status'] not in ('completed', 'unfinished', 'follow_up')
                    or _receipt(ledger['receipts'], 'expedition_result', result['receipt']) is None):
                raise ValueError('Expedition return evidence is missing')
            result = dict(tick=tick, text=text, status=result['status'])
        recorded.append(dict(started=started, result=result))
    return recorded


def _external_result(lead, store, now):
    action = lead.get('external_resolution')
    if not isinstance(action, dict) or not action.get('id'):
        return None
    incident = store['native_incidents'][lead['issue']]
    if (action != incident.get('world_resolution') or lead.get('external_reviewed') != action['id']
            or type(action.get('tick')) is not int or not 0 <= action['tick'] <= now):
        return None
    text = action.get('text')
    return text if isinstance(text, str) and text.strip() else None


def rows(world):
    from expansions.beyond_the_borders import report_host

    if not accessible(world):
        return []
    try:
        value = weekly_view(validate_namespace(getattr(world, expedition_archive.FIELD)))
        now = Calendar.load(world.age, getattr(world, '_ww_weekly_clock', None)).tick
        store = value['store']
        ledger = report_host.state(store, value['save_id'], value['player_clan'])
        if ledger['tick'] > now:
            raise ValueError('Saved report dates are ahead of the current week')
        sources = _public_sources(store, ledger, now)
        result = []
        for lead in ledger['leads'].values():
            linked = [sources.get((row['gathering'], row['report'], row['clan'])) for row in lead['sources']]
            if not linked or any(item is None or item[1]['issue'] != lead['issue']
                                 or item[1]['location'] != lead['location'] for item in linked):
                continue
            tick, source = max(linked, key=lambda item: item[0])
            facts = list(dict.fromkeys(fact for _, report in linked for fact in report['facts']))
            attempts = _attempts(lead, ledger, now)
            expires = lead['expires']
            if type(expires) is not int or expires <= tick:
                raise ValueError('Expedition deadline needs review')
            expired = lead['status'] == 'expired' or (lead['status'] == 'available' and now >= expires)
            result.append(dict(id=lead['id'], tick=tick, title=source['title'],
                               location=source.get('location_name', source['location']),
                               objective=source['objective'], facts=facts, attempts=attempts,
                               expired=expired, external_result=_external_result(lead, store, now)))
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise ValueError('These saved expedition reports need review before they can be displayed.') from error
    return sorted(result, key=lambda row: (-row['tick'], row['title'], row['id']))


def live_rows(state, clock, fetch_cat, journal_records):
    from expansions.beyond_the_borders.patrol_expeditions import FAMILIES, dispatch_moon, reports
    from expansions.beyond_the_borders.patrol_receipts import patrol_names

    records = state.get('patrols', {}).get('records', {})
    result = []
    for report in reports(state, clock):
        source = records[report['source']]
        family = FAMILIES[report['kind']]
        attempts = []
        for key in report['attempts']:
            attempt = records[key]
            returned = attempt.get('outcome')
            tick = Calendar(attempt['moon'], attempt['week']).tick
            delegate = attempt.get('expedition_delegate')
            identifiers = [*attempt['cats'], delegate] if delegate else attempt['cats']
            names = patrol_names(identifiers, returned, journal_records, fetch_cat)
            stage = report['stage'] if key == report['attempt'] else report['kind']
            attempts.append(dict(started=tick, leader=names[attempt['expedition_leader']],
                                 party=[names[identifier] for identifier in attempt['cats']],
                                 delegate=names.get(delegate),
                                 objective=FAMILIES[stage]['objective'],
                                 result=dict(tick=tick, text=returned['narrative']) if returned else None))
        origin = 'outing' if source['kind'] == 'life' else report['origin']
        result.append(dict(id='live:' + report['source'], tick=Calendar(source['moon'], source['week']).tick,
                           title=family['title'], origin=origin,
                           location=report['location'],
                           objective=family['objective'] + '.', facts=[source['outcome']['narrative']],
                           attempts=attempts, external_result=None, expired=clock.moon > dispatch_moon(source)))
    return result


def clan_reports(game, fetch_cat):
    world = game.clan
    if current_group(world.your_cat, world) is None:
        return [], ''
    reports = []
    errors = []
    try:
        reports.extend(rows(world))
    except ValueError as error:
        errors.append(str(error))
    runtime = getattr(game, '_wilder_worlds_runtime', None)
    capability = 'beyond-the-borders.team-read'
    if runtime is not None and capability in runtime.capabilities:
        try:
            state = runtime.get(capability)()
            clock = Calendar.load(world.age, getattr(world, '_ww_weekly_clock', None))
            history = getattr(getattr(world, '_ww_journal', None), 'records', {})
            reports.extend(live_rows(state, clock, fetch_cat, history))
        except ValueError:
            errors.append('Current expedition reports need review before they can be displayed.')
    reports.sort(key=lambda row: (-row['tick'], row['title'], row['id']))
    return reports, '\n'.join(errors)

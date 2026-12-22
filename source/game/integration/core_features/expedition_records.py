
from copy import deepcopy
from uuid import uuid4

KEY = 'ww_clan_expeditions'
TIMING = {'schema':1,'unit':'weeks','conversion':'legacy-moons-v1'}


def _verify_legacy(value):

    def fail():raise ValueError('Untagged expedition records are not a verified native moon ledger.')
    if (type(value.get('schema')) is not int or value['schema']!=1 or value.get('player_clan')!='1'
            or not isinstance(value.get('save_id'),str) or not value['save_id']):fail()
    store=value['store'];reports=store['reports'];meetings={}
    for report in reports:
        if not isinstance(report,dict):fail()
        moon=report.get('moon');ident=report.get('native_meeting_id')
        if type(moon) is not int or moon<0 or ident!='native-gathering:'+str(moon) or ident in meetings:fail()
        if 'clock_unit' in report or not isinstance(report.get('actionable_reports'),list):fail()
        meetings[ident]=moon
    from expansions.beyond_the_borders import report_host
    incidents=store.get('native_incidents',{})
    if not isinstance(incidents,dict):fail()
    for ident,row in incidents.items():
        if (not isinstance(row,dict) or row.get('id')!=ident or row.get('kind') not in ('fox','badger','fallen_tree','boundary_dispute')
                or not isinstance(row.get('reporter'),str) or row.get('location')!='border:'+row['reporter']):fail()
    if report_host.KEY not in store:
        if meetings or incidents:fail()
        return
    ledger=report_host.state(store,value['save_id'],'1')
    meeting=ledger.get('meeting')
    if meeting:
        if (meeting.get('id') not in meetings or meeting.get('tick')!=meetings[meeting['id']]
                or meeting.get('next_tick')!=meeting['tick']+1):fail()
    elif ledger['leads'] or ledger['receipts'] or ledger['effects'] or ledger['tick']!=0 or incidents:fail()
    for row in ledger['leads'].values():
        incident=incidents.get(row.get('issue'))
        if (not incident or row.get('location')!=incident['location'] or row.get('gathering') not in meetings
                or row.get('expires')!=meetings[row['gathering']]+1):fail()
        for source in row.get('sources',[]):
            if source.get('gathering') not in meetings or source.get('report')!=source['gathering']+':'+incident['id']:fail()
    for key,row in ledger['receipts'].items():
        kind,separator,ident=key.partition(':')
        if not separator or kind not in ('gathering','expedition_start','expedition_result'):fail()
        if kind=='gathering':
            if ident not in meetings:fail()
        elif len(ident)!=32 or any(c not in '0123456789abcdef' for c in ident):fail()
        digest=row.get('digest')
        if not isinstance(digest,str) or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):fail()


def weekly_view(value):





    planned=deepcopy(value)
    timing=planned.get('timing')
    if 'timing' in planned:
        if not isinstance(timing,dict) or timing!=TIMING or type(timing.get('schema')) is not int:
            raise ValueError('Expedition timing needs a supported versioned migration.')
        return planned
    try:_verify_legacy(planned)
    except (KeyError,TypeError,AttributeError):
        raise ValueError('Untagged expedition records are not a verified native moon ledger.') from None
    def convert(row,key):
        if key not in row:return
        number=row[key]
        if type(number) is not int or number<0:raise ValueError('Invalid saved expedition timestamp: '+key)
        row[key]=number*4
    from expansions.beyond_the_borders import report_host
    if report_host.KEY in planned['store']:
        ledger=report_host.state(planned['store'],planned['save_id'],planned['player_clan'])
        convert(ledger,'tick')
        if ledger.get('meeting'):
            convert(ledger['meeting'],'tick');convert(ledger['meeting'],'next_tick')
        for lead in ledger['leads'].values():
            convert(lead,'expires')
            for attempt in lead.get('attempts',[]):
                convert(attempt,'started')
                if attempt.get('result'):convert(attempt['result'],'tick')
        planned['store'][report_host.KEY]=ledger
    for incident in planned['store'].get('native_incidents',{}).values():
        convert(incident,'created');convert(incident,'resolved_tick')
    planned['timing']=deepcopy(TIMING)
    return planned


def commit(clan,value):
    target=namespace(clan)
    if target is None or target['save_id']!=value['save_id']:
        raise ValueError('The expedition save changed before commit.')
    target.clear();target.update(value)


def migrate_timing(clan):

    value=namespace(clan)
    if value is None:return False
    planned=weekly_view(value)
    changed=planned!=value
    if changed:commit(clan,planned)
    return changed


def restore(clan, data):

    if KEY in data:
        setattr(clan, KEY, deepcopy(data[KEY]))
    elif hasattr(clan, KEY):
        delattr(clan, KEY)


def export(clan, data):
    if hasattr(clan, KEY):
        data[KEY] = deepcopy(getattr(clan, KEY))


def namespace(clan, *, create=False):
    value = getattr(clan, KEY, None)
    if not hasattr(clan, KEY):
        if not create:
            return None
        value = dict(schema=1, save_id=uuid4().hex, player_clan='1', store={'reports': []})
        setattr(clan, KEY, value)
    return validate_namespace(value)


def validate_namespace(value):
    if (not isinstance(value, dict) or type(value.get('schema')) is not int or value['schema'] != 1
            or not isinstance(value.get('save_id'), str) or not value['save_id']
            or value.get('player_clan') != '1' or not isinstance(value.get('store'), dict)
            or not isinstance(value['store'].get('reports'), list)):
        raise ValueError('These saved expedition records cannot be edited by this version.')
    return value


def context(clan, receipt, *, report=None):





    value = namespace(clan)
    if value is None or receipt.get('save_id') != value['save_id']:
        raise ValueError('The expedition receipt belongs to a different Clan save.')
    clans = {str(other.group_ID): other for other in clan.all_other_clans}
    if len(clans) != len(clan.all_other_clans) or '1' in clans:
        raise ValueError('Ambiguous native Clan identities.')
    result = dict(store=value['store'], receipt=receipt, player_clan='1', clans=clans)
    if report is not None:
        if not any(saved is report for saved in value['store']['reports']):
            raise ValueError('The actual saved Gathering report is required.')
        result['report'] = report
    return result


def rows(clan, tick, *, canonical=False):
    from expansions.beyond_the_borders import report_host
    value = namespace(clan)
    if value is None:
        return []
    if canonical:value=weekly_view(value)
    ledger = report_host.state(value['store'], value['save_id'], '1')
    from expansions.beyond_the_borders.report_expeditions import _context
    _context(ledger, tick)
    result = []
    for lead in ledger['leads'].values():
        status = lead['status']
        if status == 'available' and tick >= lead['expires']:
            status = 'expired'
        attempts = lead.get('attempts', [])
        outcome = attempts[-1].get('result') if attempts else None
        result.append(dict(id=lead['id'], title=lead['title'], location=lead.get('location_name',lead['location']),
            objective=lead['objective'], facts=deepcopy(lead['facts']), status=status,
            requirements=deepcopy(lead.get('requirements', {})),
            outcome=outcome['text'] if outcome else None, revision=lead['revision']))
    return sorted(result, key=lambda row: (row['status'] != 'available', row['title'], row['id']))

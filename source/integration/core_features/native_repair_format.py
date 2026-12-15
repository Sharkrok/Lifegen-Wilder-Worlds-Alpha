"""Native relationship-repair request identity; no editor operation schemas."""
from copy import deepcopy
from .record_json import encode,decode,identifier,clan_name
from .journal import digest

def validate(data):
    if not isinstance(data,dict) or not clan_name(data.get('clan')) or data.get('origin')!='native_interaction_check' or type(data.get('request_sequence')) is not int or data['request_sequence']<0:
        raise ValueError('Unsupported native relationship repair request.')
    if set(data)-{'schema','clan','origin','request_sequence','operations'} or ('schema' in data and (type(data['schema']) is not int or data['schema']!=1)):
        raise ValueError('Native relationship repair request fields need review.')
    operations=data.get('operations')
    if not isinstance(operations,list) or len(operations)!=1:raise ValueError('A native relationship repair needs exactly one reviewed request.')
    op=operations[0]
    if (not isinstance(op,dict) or set(op)!={'id','kind','cat_id','clan_moon'} or not identifier(op.get('id')) or op.get('kind')!='repair_interactions' or not identifier(op.get('cat_id')) or type(op.get('clan_moon')) is not int or op['clan_moon']<0):
        raise ValueError('Malformed native relationship repair operation.')
    return data

def referenced(data):validate(data);return {data['operations'][0]['cat_id']}

def imported(data,moon,source_hash):
    validate(data)
    if type(moon) is not int or moon<0:raise ValueError('Invalid repair observation moon.')
    result=dict(data=deepcopy(data),imported_moon=moon,source_sha256=source_hash)
    # Keep existing native request identities compatible with saved receipts.
    result['uid']=digest(['legacy_queue',data])
    return result

def validate_collection(data,clan):
    if not isinstance(data,dict) or type(data.get('schema')) is not int or data['schema']!=1 or data.get('clan')!=clan or not isinstance(data.get('queues'),list):raise ValueError('Unsupported native repair request collection.')
    seen=set()
    for row in data['queues']:
        if not isinstance(row,dict):raise ValueError('Malformed native repair source.')
        validate(row.get('data'))
        if (row['data']['clan']!=clan or row.get('uid')!=digest(['legacy_queue',row['data']]) or row['uid'] in seen or type(row.get('imported_moon')) is not int or row['imported_moon']<0 or not isinstance(row.get('source_sha256'),str) or len(row['source_sha256'])!=64):raise ValueError('Native repair source identity differs.')
        week=row.get('imported_week')
        if week is not None and (type(week) is not int or not 0<=week<4):raise ValueError('Native repair observation week needs review.')
        seen.add(row['uid'])
    return data

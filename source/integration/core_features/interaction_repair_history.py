"""Read-only joined relationship repair history; no queue handlers."""
from copy import deepcopy
from . import native_interaction_repair as runtime

def read(game):
    result={}
    for rows,location in ((game.clan._ww_journal.records.values(),'journal'),(runtime.read(game)['records'],'interaction recovery')):
        for row in rows:
            if not set(row.get('types',[]))&{'interaction_repair','legacy_queue_repair'}:continue
            runtime.validate(row) if runtime.native(row) else runtime.validate_passive(row,game.clan.name)
            if row['queue_repair']['source_queue']['data']['clan']!=game.clan.name:raise ValueError('Repair history belongs to another Clan.')
            uid=row['uid']
            if uid in result and result[uid]['record']!=row:raise ValueError('The journal and retained repair copy differ. Both are preserved.')
            if uid not in result:result[uid]=dict(record=deepcopy(row),kind='repair',locations=[])
            if location not in result[uid]['locations']:result[uid]['locations'].append(location)
    return sorted(result.values(),key=lambda entry:(entry['record']['moon'],entry['record']['interaction_sequence'],entry['record']['uid']),reverse=True)

def inspect(entry,cats,moon):
    row=entry['record']
    status='Later-save record; viewing only.' if row['moon']>moon else 'Recorded interaction repair.' if 'journal' in entry['locations'] else 'Interaction recovery copy only; application is unconfirmed.'
    return dict(status=status,current=None)

def changes(entry):return deepcopy(entry['record']['queue_repair']['changes'])

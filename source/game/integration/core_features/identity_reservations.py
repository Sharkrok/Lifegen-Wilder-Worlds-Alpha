"""Persistent reference namespace; reserved IDs do not represent living/faded cats."""
from . import record_json as queue
from .notes_transfer import identifier

FILENAME='ww-identity-reservations.json'


def read(folder,clan):
    path=folder/FILENAME
    try:
        if not path.exists():return dict(schema=1,clan=clan,ids=[])
        data=queue.decode(path.read_bytes())
        if (not isinstance(data,dict) or type(data.get('schema')) is not int or data['schema']!=1
                or data.get('clan')!=clan or not isinstance(data.get('ids'),list)
                or any(not identifier(i) for i in data['ids']) or len(data['ids'])!=len(set(data['ids']))):
            raise ValueError('Unsupported identity reservation data.')
        return data
    except (OSError,ValueError) as exc:raise ValueError('Reserved cat identities need review before allocating another ID.') from exc


def keep(game,ids):
    from scripts.game_structure.game.save_load import safe_save
    from .journal import journal_path
    folder=journal_path(game).parent;before=read(folder,game.clan.name)
    ids=set(ids)
    if any(not identifier(i) for i in ids):raise ValueError('An imported reference ID is invalid.')
    after=dict(before,ids=sorted(set(before['ids'])|ids))
    if after!=before:
        safe_save(folder/FILENAME,queue.encode(after),check_integrity=True)
        if read(folder,game.clan.name)!=after:raise ValueError('Reference reservations could not be verified. No cat was added.')
    return set(after['ids'])

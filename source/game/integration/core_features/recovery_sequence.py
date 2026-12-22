"""Reserve recovery sequences above validated retained bookkeeping."""
from .journal import digest


def number(value):
    if type(value) is not int or value < 0:
        raise ValueError('Journal sequence metadata needs review before recovery.')
    return value


def counters(state):
    return dict(interaction=number(state.extra.get('interaction_sequence',0)),
                health=number(state.extra.get('health_sequence',0)),
                records={uid:number(row.get('interaction_sequence',0)) for uid,row in state.records.items()})


def floor(state):
    values=counters(state)
    return max(values['interaction'],values['health'],max(values['records'].values(),default=0))


def stamp(state):return digest(counters(state))


def next_sequence(state,document):
    return max(floor(state),max((number(row['interaction_sequence']) for row in document['records']),default=0))+1


def pending(state,tip):
    return tip is not None and number(tip['interaction_sequence'])>floor(state)

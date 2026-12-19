
from collections import Counter
from dataclasses import dataclass

from wilder_worlds_core.hearing_jurisdiction import FOUNDING_GROUP, disclosure_groups


_UNSCOPED = object()


def identifier(value):
    if type(value) in (str, int) and str(value):
        return str(value)
    return None


def reveal_knowledge(reveal):
    public = reveal if type(reveal) is bool else reveal.get('to_clan') if isinstance(reveal, dict) else None
    public = public if type(public) is bool else None
    values = reveal.get('aware_individuals', []) if isinstance(reveal, dict) else []
    aware = tuple(sorted({i for value in values if (i := identifier(value)) is not None})) if isinstance(values, list) else ()
    return public, aware


def killer_living(cat):
    return (cat is not None and not cat.dead and not getattr(cat, 'faded', False)
            and str(cat.status.rank) != 'unknown')


def disclosed(record, viewer_id, killer_id):
    public, aware = reveal_knowledge(record.get('revealed'))
    viewer = identifier(viewer_id)
    return public is True or viewer is not None and (viewer in aware or viewer == identifier(killer_id))


def knowledge_status(record, viewer_id, killer_id):
    public, _ = reveal_knowledge(record.get('revealed'))
    if public is True:
        return 'Known to the Clan.'
    if disclosed(record, viewer_id, killer_id):
        return ('Known to your cat; not known to the Clan.' if public is False else
                'Known to your cat; Clan discovery is not recorded.')
    return ''


def safe_deaths(deaths, murder_history, viewer_id):
    if not deaths:
        return deaths
    records = murder_history.get('is_victim', []) if isinstance(murder_history, dict) else []
    result = []
    for death in deaths:
        hidden = any((type(record.get('moon')) is not int or record.get('moon') < 0 or record.get('moon') == death.get('moon'))
                     and not disclosed(record, viewer_id, record.get('murderer'))
                     for record in records if isinstance(record, dict))
        text = death.get('text')
        text = text[0] if isinstance(text, list) and text else text
        if hidden and text != 'multi_lives':
            result.append({**death, 'text': 'm_c died.', 'involved': None, '_ww_hidden_murder': True})
        else:
            result.append(dict(death))
    return result


@dataclass(frozen=True)
class MurderCase:
    killer: str
    victim: str
    moon: int | None
    occurrence: int
    clan_knows: bool | None
    aware: tuple

    def known_to(self, viewer_id):
        viewer = identifier(viewer_id)
        return self.clan_knows is True or viewer is not None and (viewer == self.killer or viewer in self.aware)


def cases(histories, *, group=_UNSCOPED):

    merged = {}
    for owner, history in histories.items():
        owner = identifier(owner)
        if owner is None or not isinstance(history, dict):
            continue
        for role in ('is_murderer', 'is_victim'):
            counts = Counter()
            records = history.get(role, [])
            if not isinstance(records, list):
                continue
            for record in records:
                if not isinstance(record, dict):
                    continue
                killer = owner if role == 'is_murderer' else identifier(record.get('murderer'))
                victim = identifier(record.get('victim')) if role == 'is_murderer' else owner
                if killer is None or victim is None:
                    continue
                moon = record.get('moon')
                moon = moon if type(moon) is int and moon >= 0 else None
                base = (killer, victim, moon)
                counts[base] += 1
                key = (*base, counts[base])
                status, aware = merged.setdefault(key, [None, set()])
                reveal = record.get('revealed')
                public, witnesses = reveal_knowledge(reveal)
                if group is not _UNSCOPED and public is True:
                    try:
                        disclosed_to = (FOUNDING_GROUP,) if reveal is True else disclosure_groups(reveal)
                        public = group in disclosed_to
                    except ValueError:
                        public = None
                if public is True:
                    status = True
                elif public is False and status is None:
                    status = False
                aware.update(witnesses)
                merged[key][0] = status
    rows = [MurderCase(*key, status, tuple(sorted(aware))) for key, (status, aware) in merged.items()]
    return tuple(sorted(rows, key=lambda row: (row.moon is None, -(row.moon or 0), row.killer, row.victim, row.occurrence)))


def visible(rows, viewer_id, *, spoilers=False, category='All'):
    rows = rows if spoilers else tuple(row for row in rows if row.known_to(viewer_id))
    if category == 'Clan-known':
        return tuple(row for row in rows if row.clan_knows is True)
    if category == 'Unrevealed':
        return tuple(row for row in rows if row.clan_knows is False)
    if category == 'Unknown':
        return tuple(row for row in rows if row.clan_knows is None)
    return tuple(rows)

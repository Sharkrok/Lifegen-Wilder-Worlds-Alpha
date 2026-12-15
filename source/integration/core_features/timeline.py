"""Chronological views of recorded native history, without inferred event dates."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Milestone:
    moon: int | None
    category: str
    text: str
    involved: str | None = None
    week: int | None = None


def recorded_moon(value):
    return value if type(value) is int and value >= 0 else None


def birth_moon(history):
    beginning = history.beginning or {}
    tick = recorded_birth_tick(beginning)
    if tick is not None:
        return tick // 4
    moon = recorded_moon(beginning.get('moon'))
    age = recorded_moon(beginning.get('age'))
    if moon is None:
        return None
    if beginning.get('clan_born') is True:
        return moon
    return moon - age if age is not None else None


def recorded_birth_tick(beginning):
    from .kit_chronology import marker
    try:
        kit=marker(beginning)
        if kit is not None:return kit['tick']
    except ValueError:pass
    record = beginning.get('ww_weekly_player_birth') if isinstance(beginning, dict) else None
    if (isinstance(record, dict) and type(record.get('schema')) is int and record['schema'] == 1
            and type(record.get('tick')) is int and record['tick'] >= 0):
        return record['tick']
    return None


def disclosed(record, viewer_id, perpetrator_id):
    from .murders import disclosed as known
    return known(record, viewer_id, perpetrator_id)


def milestones(cat, history, viewer_id=None, group_names=None):
    """Source text stays unmodified. Formatting and escaping belong to the view."""
    rows = []
    def add(moon, category, text, involved=None, week=None):
        if isinstance(text, str) and text.strip():
            rows.append(Milestone(recorded_moon(moon), category, text,
                                  str(involved) if involved is not None else None, week))
    beginning = history.beginning or {}
    birth_tick = recorded_birth_tick(beginning)
    if birth_tick is not None:
        moon, week = divmod(birth_tick, 4)
        add(moon, 'Birth', 'm_c was born in the Clan.', week=week)
    elif beginning:
        kind = 'Birth' if beginning.get('clan_born') is True else 'First record'
        text = 'm_c was born in the Clan.' if kind == 'Birth' else 'm_c was first recorded.'
        age = recorded_moon(beginning.get('age'))
        if kind != 'Birth' and age is not None:
            text = f'm_c was first recorded at {age} moons old.'
        if beginning.get('encountered') is True:
            text = 'You encountered m_c.'
        add(beginning.get('moon'), kind, text)
    app = history.app_ceremony or {}
    if app:
        honor = app.get('honor')
        age = recorded_moon(app.get('graduation_age'))
        text = 'm_c completed apprenticeship' + (f' at {age} moons old' if age is not None else '') + '.'
        if isinstance(honor, str) and honor:
            text += f' Recognized for {honor}.'
        add(app.get('moon'), 'Graduation', text)
    from .murders import safe_deaths
    for kind, entries in (('Scar', history.scar_events or []), ('Death / life loss', safe_deaths(history.died_by or [], history.murder, viewer_id))):
        for event in entries:
            moon, text = event.get('moon'), event.get('text')
            hidden = False
            if isinstance(text, list):
                text = text[0] if text else None
            if kind == 'Death / life loss':
                hidden = bool(event.get('_ww_hidden_murder'))
                if hidden:
                    text = 'A death or life loss was recorded. Its cause is not known to you.'
                elif text == 'multi_lives':
                    text = 'An additional life was lost in this event; no separate cause was recorded.'
            add(moon, kind, text, event.get('involved') if not (kind == 'Death / life loss' and hidden) else None)
    for kind, records in (history.mentor_influence or {}).items():
        if not isinstance(records, dict):
            continue
        for mentor_id, record in records.items():
            phrases = record.get('strings', [])
            if isinstance(phrases, list):
                text = ', '.join(p for p in phrases if isinstance(p, str))
                add(record.get('moon'), f'Mentor influence ({kind})', text, mentor_id)
    if isinstance(history.lead_ceremony, str):
        add(None, 'Leader ceremony', history.lead_ceremony)
    if isinstance(history.afterlife_acceptance, str):
        add(None, 'Afterlife account', history.afterlife_acceptance)
    for record in cat.status.group_history:
        rank, group = record.get('rank'), record.get('group')
        if rank is not None:
            residence = (group_names or {}).get(str(group), 'Unknown residence')
            text = f'Recorded role: {rank}. Residence: {residence}.'
            duration = recorded_moon(record.get('moons_as'))
            if duration is not None:
                text += f' Recorded duration: {duration} moons.'
            add(record.get('moon'), 'Role / residence', text)
    for role, records in (history.murder or {}).items():
        if role not in ('is_murderer', 'is_victim'):
            continue
        for record in records:
            perpetrator = cat.ID if role == 'is_murderer' else record.get('murderer')
            if not disclosed(record, viewer_id, perpetrator):
                continue
            if role == 'is_murderer':
                add(record.get('moon'), 'Known murder', 'm_c killed r_c.', record.get('victim'))
            else:
                add(record.get('moon'), 'Known murder', 'm_c was killed by r_c.', perpetrator)
    # Preserve multiple lives lost at the same moon, including multi_lives rows;
    # do not deduplicate these into one life or assign unsupported life numbers.
    return tuple(sorted(rows, key=lambda row: (row.moon is None, row.moon or 0, row.category)))


def periods(rows, birth, current_moon):
    dated = [row.moon for row in rows if row.moon is not None]
    anchor = birth if birth is not None else (min(dated) // 12 * 12 if dated else 0)
    end = max([current_moon, anchor, *dated])
    return tuple((start, min(start + 11, end)) for start in range(anchor, end + 1, 12))

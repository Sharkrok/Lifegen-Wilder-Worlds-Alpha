
from html import escape
from .selection import _guard


def record(owner, game, identifier, source, *, expected_clan, expected_tick):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    journal = game.clan._ww_journal
    row = journal.records.get(source)
    attendees = {key for ids in report['delegations'].values() for key in ids}
    if (report.get('phase') != 'active' or not row or row.get('family_names', {}).get('stage') != 'gathering_introduce'
            or 'family_names' not in row.get('types', ()) or not set(row['cats']) <= attendees
            or str(game.clan.your_cat.ID) not in row['roles'].values()):
        raise ValueError('The family introduction needs its actual attending cats and conversation.')
    if any(item.get('family_source') == source for item in report.get('social', ())):
        return
    report.setdefault('social', []).append(dict(ids=list(row['cats']), action='family_introduction',
        text=row['text'], family_source=source))
    report['summary'] += '<br><br>' + escape(row['text']).replace('\n', '<br>')

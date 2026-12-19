
from types import SimpleNamespace


def api(game):
    runtime = getattr(game, '_wilder_worlds_runtime', None)
    needed = {'echoes-of-the-clans.current-report', 'echoes-of-the-clans.family-introduction'}
    if runtime is None or not needed <= runtime.capabilities:
        return None
    return SimpleNamespace(gv_active=lambda game: runtime.get('echoes-of-the-clans.current-report')(),
        gv_ids=lambda report: {str(key) for ids in report['delegations'].values() for key in ids})


def meeting(game):
    provider = api(game)
    if provider is None:
        return None
    report = provider.gv_active(game)
    player = game.clan.your_cat
    if (report and report.get('phase') == 'active' and report.get('attended') is True
            and str(player.ID) in provider.gv_ids(report)
            and str(player.status.group_ID) == report.get('player_group', '1')):
        return report
    return None


def record(game, report, row):
    from .spend_time import calendar
    return game._wilder_worlds_runtime.get('echoes-of-the-clans.family-introduction')(
        report['id'], row['uid'], expected_clan=game.clan, expected_tick=calendar(game).tick)

"""Shared turn isolation and precise saved-clock context for transferred edits."""
from contextlib import contextmanager
from copy import deepcopy
from functools import wraps
from integration.quarter_moon.clock import Calendar


def context_snapshot(game):
    raw=getattr(game.clan,'_ww_weekly_clock',None)
    Calendar.load(game.clan.age,raw)
    return dict(moon=game.clan.age,clock=deepcopy(raw))


def record_date(row):
    moon=row.get('moon');week=row.get('week')
    if type(moon) is not int or moon<0 or week is not None and (type(week) is not int or not 0<=week<4):
        raise ValueError('A transferred record has an invalid saved date.')
    # An old moon-only record remains imprecise; do not invent a source week.
    return moon,-1 if week is None else week


def future(game,row):
    clock=Calendar.load(game.clan.age,getattr(game.clan,'_ww_weekly_clock',None))
    return record_date(row)>(clock.moon,clock.week)


def imported_future(game,row):
    return future(game,dict(moon=row.get('imported_moon'),week=row.get('imported_week')))


@contextmanager
def locked(game):
    from integration.quarter_moon.acute_boundary import world_lock
    lock=world_lock(game)
    if not lock.acquire(blocking=False):
        raise ValueError('Wait for the current turn to finish before reviewing or applying transferred edits.')
    try:
        if any(getattr(game,key,False) for key in ('_ww_weekly_turn_processing','_ww_acute_boundary_processing')):
            raise ValueError('Wait for the current turn to finish before reviewing or applying transferred edits.')
        if any(getattr(game,key,False) for key in ('_ww_weekly_turn_failed','_ww_weekly_migration_failed','_ww_acute_boundary_failed')):
            raise ValueError('Reload the Clan before reviewing or applying transferred edits.')
        context_snapshot(game)
        yield
    finally:lock.release()


def action(function):
    @wraps(function)
    def guarded(game,*args,**kwargs):
        with locked(game):return function(game,*args,**kwargs)
    return guarded

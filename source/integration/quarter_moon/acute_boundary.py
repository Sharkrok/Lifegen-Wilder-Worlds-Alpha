"""Resolve registered urgent onset after actions, without advancing the calendar."""
import sys
import threading

_creation_lock=threading.Lock()


def world_lock(game):
    value=getattr(game,'_ww_native_action_lock',None)
    if value is None:
        with _creation_lock:
            value=getattr(game,'_ww_native_action_lock',None)
            if value is None:value=threading.RLock();game._ww_native_action_lock=value
    return value


def settle(game,*,saving=False):
    """Return handled count, or None when a native weekly action owns the world."""
    from . import native_health
    if saving and any(getattr(game,name,False) for name in ('_ww_acute_boundary_failed','_ww_weekly_turn_failed','_ww_weekly_migration_failed')):
        from scripts.game_structure.game.switches import Switch,switch_set_value
        switch_set_value(Switch.saved_clan,False)
        raise RuntimeError('Health or weekly processing did not finish. Reload the Clan before saving.')
    clan=getattr(game,'clan',None)
    if (clan is None or not native_health.enabled(game) or not getattr(game,'_ww_weekly_loop_enabled',False)
            or getattr(game,'_ww_weekly_active_clan_id',None)!=id(clan)):
        return 0
    from scripts.game_structure.game.switches import Switch,switch_get_value
    from scripts.screens.enums import GameScreen
    if switch_get_value(Switch.cur_screen) in (GameScreen.START,GameScreen.MAKE_CLAN,GameScreen.SWITCH_CLAN,GameScreen.SETTINGS,GameScreen.EVENT_EDIT):return 0
    preview=sys.modules.get('integration.core_features.kit_preview')
    if getattr(preview,'_active',False):return 0
    if getattr(game,'_ww_acute_boundary_processing',False):return 0
    if getattr(game,'_ww_weekly_turn_processing',False):return None
    if threading.current_thread() is not threading.main_thread():return None
    lock=world_lock(game)
    if not lock.acquire(blocking=False):return None
    try:
        if getattr(game,'_ww_weekly_turn_processing',False):return None
        if getattr(game,'_ww_weekly_turn_failed',False) or getattr(game,'_ww_acute_boundary_failed',False):return 0
        pending=getattr(game,'_ww_pending_acute',[])
        scan=(getattr(game,'_ww_acute_scan_needed',True) or getattr(game,'_ww_acute_scanned_clan_id',None)!=id(clan))
        if not pending and not scan:return 0
        from scripts.cat.cats import Cat
        onsets=[]
        # Reconstruct from durable episode metadata; a volatile tuple can refer
        # to a detached preview or disappear when loading another save.
        for identifier,cat in Cat.all_cats.items():
            if cat.dead or cat.faded:continue
            for kind,rows,catalog in (('illness',cat.illnesses,native_health.ILLNESSES),('injury',cat.injuries,native_health.INJURIES)):
                for name,row in rows.items():
                    profile=catalog.get(name)
                    if profile is None or not profile.urgent:continue
                    meta=native_health.metadata(row)
                    course=native_health.Recovery.load(meta['recovery'])
                    if course.kind!=kind or course.name!=name or course.severity!=row['severity']:
                        raise ValueError('The urgent condition and saved episode disagree.')
                    if not meta['onset_resolved']:onsets.append((identifier,kind,name))
        game._ww_pending_acute=list(onsets)
        game._ww_acute_scan_needed=False;game._ww_acute_scanned_clan_id=id(clan)
        if not onsets:return 0
        from integration.core_features.journal import capture
        from scripts.game_structure.game.switches import Switch,switch_set_value
        game._ww_acute_boundary_processing=True
        try:
            capture(game)
            native_health.advance_health(game,[])
            capture(game)
            switch_set_value(Switch.saved_clan,False)
        except Exception:
            game._ww_acute_boundary_failed=True;game._ww_acute_scan_needed=True
            raise
        finally:game._ww_acute_boundary_processing=False
        return len(onsets)
    finally:lock.release()

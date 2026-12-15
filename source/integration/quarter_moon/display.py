"""Native profile text: retain lunar ages and expose their weekly remainder."""
from .clock import Calendar
from .native_health import KEY,enabled,metadata,tick
from .recovery import Recovery


def age_suffix(cat):
    value=getattr(cat,'_ww_weekly_age',None)
    if cat.dead or cat.moons<0 or value is None:return ''
    week=Calendar.load(cat.moons,value).week
    if not week:return ''
    import i18n
    return i18n.t('general.weekly_age_suffix',weeks=i18n.t('general.weeks_elapsed',count=week))


def condition_state(game,cat,name):
    if not enabled(game):return None
    row=cat.illnesses.get(name,cat.injuries.get(name))
    if row is None or KEY not in row:return None
    value=Recovery.load(metadata(row)['recovery'])
    if value.name!=name:raise ValueError('Condition display identity mismatch')
    if tick(game)<value.onset:raise ValueError('Condition display precedes its onset')
    return value,row[KEY]


def condition_elapsed(game,cat,name,fallback):
    pair=condition_state(game,cat,name)
    if pair is None:return fallback
    import i18n
    return i18n.t('general.weeks_elapsed',count=tick(game)-pair[0].onset)


def permanent_details(game,cat,name,fallback):
    from .native_health import PERMANENT_KEY,permanent_metadata
    row=cat.permanent_condition.get(name)
    if not enabled(game) or row is None or PERMANENT_KEY not in row:return fallback
    current=tick(game);value=permanent_metadata(row,current=current)
    import i18n
    return i18n.t('general.weekly_permanent_elapsed',weeks=i18n.t('general.weeks_elapsed',count=current-value['tick']))


def condition_caption(game,cat,name,fallback):
    pair=condition_state(game,cat,name)
    if pair is None:return fallback
    state,meta=pair
    if not state.catalog[name].urgent or not meta['onset_resolved']:return fallback
    import i18n
    return i18n.t('general.acute_recovery_caption',condition=fallback)

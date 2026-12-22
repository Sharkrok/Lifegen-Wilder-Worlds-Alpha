"""Exact dates for weekly kit proposals; legacy moon-only dates stay imprecise."""
from integration.quarter_moon.clock import Calendar
from integration.quarter_moon.persistence import CAT_KEY
from .legacy_kit_chronology import LegacyChronology,KEY as LEGACY_KEY

KEY='ww_weekly_kit_birth'
GESTATION_WEEKS=9


def clock(game):
    return Calendar.load(game.clan.age,getattr(game.clan,'_ww_weekly_clock',None))


def marker(beginning):
    value=beginning.get(KEY) if isinstance(beginning,dict) else None
    if value is None:return None
    if (not isinstance(value,dict) or set(value)!={'schema','tick','conception_tick'}
            or type(value['schema']) is not int or value['schema']!=1
            or type(value['tick']) is not int or type(value['conception_tick']) is not int
            or value['tick']-value['conception_tick']!=GESTATION_WEEKS
            or beginning.get('moon')!=value['tick']//4):
        raise ValueError('The kit birth and conception dates disagree.')
    return value


def legacy_marker(beginning):
    if not isinstance(beginning,dict) or LEGACY_KEY not in beginning:return None
    if KEY in beginning:raise ValueError('Exact and legacy kit chronology cannot be combined.')
    value=LegacyChronology.load(beginning[LEGACY_KEY])
    if beginning.get('moon')!=value.birth_moon:
        raise ValueError('The original legacy birth moon changed.')
    return value


def validate(kit,history,moon,week=None):
    beginning=history.get('beginning',{})
    legacy=legacy_marker(beginning)
    if legacy is not None:
        if week is None or CAT_KEY not in kit:
            raise ValueError('The legacy proposal needs its recorded weekly age context.')
        actual=Calendar.load(kit['moons'],kit[CAT_KEY])
        if actual!=legacy.age(Calendar(moon,week).tick):
            raise ValueError('The legacy proposal age differs from its reviewed weekly clock.')
        return None
    value=marker(beginning)
    if value is None:
        if beginning.get('moon')!=moon-kit['moons']:
            raise ValueError('The kit birth moon and saved age disagree.')
        return None
    if week is None:raise ValueError('The weekly kit record has no saved week.')
    saved=Calendar(moon,week)
    age=Calendar.load(kit['moons'],kit.get(CAT_KEY))
    if CAT_KEY not in kit or saved.tick-value['tick']!=age.tick:
        raise ValueError('The kit weekly birth date and saved age disagree.')
    return value


def elapsed(entry,moon,week=0):
    value=validate(entry['kit'],entry['history'],entry['moon'],entry.get('week'))
    if value is None:
        legacy=legacy_marker(entry['history'].get('beginning',{}))
        if legacy is not None:
            now=Calendar(moon,week)
            if Calendar(entry['moon'],entry['week']).tick>now.tick:
                raise ValueError('A proposal from a later week is protected.')
            return legacy.age(now.tick,for_creation=True)
        if entry['moon']>moon:raise ValueError('A proposal from a later save is protected.')
        result=Calendar(moon-entry['history']['beginning']['moon'])
    else:
        now=Calendar(moon,week)
        if Calendar(entry['moon'],entry['week']).tick>now.tick:
            raise ValueError('A proposal from a later week is protected.')
        ticks=now.tick-value['tick']
        if ticks<0:raise ValueError('The kit birth is after the current week.')
        result=Calendar(*divmod(ticks,4))
    if result.moon>5:raise ValueError('This proposal is outside the zero-to-five-moon creation range.')
    return result


def request_kwargs(beginning,game):
    legacy=legacy_marker(beginning)
    if legacy is not None:return dict(tick=clock(game).tick,legacy_chronology=legacy.encode())
    value=marker(beginning)
    return dict(tick=clock(game).tick,birth_tick=value['tick'],conception_tick=value['conception_tick']) if value is not None else {}


def date(tick):
    moon,week=divmod(tick,4)
    return f'Moon {moon}, week {week+1}'


def age_text(age):
    result=f"{age.moon} {'moon' if age.moon==1 else 'moons'}"
    if age.week:result+=f", {age.week} {'week' if age.week==1 else 'weeks'}"
    return result


def dates(beginning):
    legacy=legacy_marker(beginning)
    if legacy is not None:return legacy.dates()
    value=marker(beginning)
    if value is None:return f"Birth: Moon {beginning['moon']}. Birth week unrecorded."
    return f"Birth: {date(value['tick'])}. Conception: {date(value['conception_tick'])}."

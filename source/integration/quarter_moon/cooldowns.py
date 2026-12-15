"""Audited native reproductive cooldown, expressed as an absolute weekly deadline.

The existing birth_cooldown field remains rounded-up moons for native eligibility
checks. Its deadline is stored separately so a mid-moon save loses no weeks.
Activity budgets and other expansion timers are not covered by this adapter.
"""
from .clock import integer
from .native_health import enabled,tick

KEY='ww_weekly_birth_cooldown'


def validate(value):
    if not isinstance(value,dict) or set(value)!={'schema','due','last_tick'} or type(value['schema']) is not int or value['schema']!=1:
        raise ValueError('Unknown weekly birth cooldown schema')
    integer(value['due'],'birth cooldown deadline');integer(value['last_tick'],'birth cooldown tick')
    return dict(value)


def restore(cat,data):
    cat._ww_weekly_birth_cooldown=validate(data[KEY]) if KEY in data else None


def save(cat,data):
    value=getattr(cat,'_ww_weekly_birth_cooldown',None)
    if value is not None:data[KEY]=validate(value)
    return data


def set_birth(game,cat,moons):
    if not enabled(game):
        cat.birth_cooldown=moons;return
    integer(moons,'native birth cooldown')
    current=tick(game)
    cat._ww_weekly_birth_cooldown=dict(schema=1,due=current+moons*4,last_tick=current)
    cat.birth_cooldown=moons


def advance_birth(game,cat):
    if not enabled(game):
        cat.birth_cooldown-=1;return
    remaining,value=next_birth(game,cat)
    cat.birth_cooldown=remaining;cat._ww_weekly_birth_cooldown=value


def next_birth(game,cat):
    current=tick(game);value=getattr(cat,'_ww_weekly_birth_cooldown',None)
    if value is None:
        # Migration preserves every remaining native moon, starting now.
        integer(cat.birth_cooldown,'native birth cooldown')
        return cat.birth_cooldown,dict(schema=1,due=current+cat.birth_cooldown*4,last_tick=current)
    value=validate(value)
    if current<value['last_tick']:raise ValueError('Birth cooldown belongs to a later weekly save')
    expected=max(0,(value['due']-value['last_tick']+3)//4)
    if cat.birth_cooldown!=expected:raise ValueError('Native birth cooldown changed outside its weekly adapter')
    if getattr(cat,'dead',False) or getattr(cat,'faded',False):
        # Native dead/faded cats do not spend reproductive cooldown. Move the
        # absolute deadline with the paused clock, preserving the native value.
        value['due']+=current-value['last_tick']
        value['last_tick']=current
        return cat.birth_cooldown,value
    remaining=max(0,(value['due']-current+3)//4)
    value['last_tick']=current
    return remaining,value


def enable_for_checks(game,cats):
    if getattr(game,'_ww_quarter_moon_diagnostic',False) is not True or not enabled(game):
        raise ValueError('Birth cooldown checks require an isolated weekly build')
    actors=list(cats);planned=[]
    # Validate the whole migration before writing the first record.
    for cat in actors:
        integer(cat.birth_cooldown,'native birth cooldown')
        value=getattr(cat,'_ww_weekly_birth_cooldown',None)
        if value is not None:validate(value)
        planned.append((cat,*next_birth(game,cat)))
    for cat,remaining,value in planned:
        cat.birth_cooldown=remaining;cat._ww_weekly_birth_cooldown=value

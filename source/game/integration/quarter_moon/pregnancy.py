"""Weekly gestation milestones using native litter creation and childbirth."""
from dataclasses import replace
from functools import wraps
from .clock import integer
from .native_health import enabled,tick,KEY as HEALTH_KEY,metadata
from .recovery import Recovery

KEY='ww_weekly_gestation'


def state(row,current):
    value=row.get(KEY)
    if KEY in row and value is None:raise ValueError('The saved weekly gestation is empty')
    if value is None:
        moons=integer(row['moons'],'legacy gestation moons')
        elapsed=min(8,moons*4)
        if elapsed>current:raise ValueError('Pregnancy predates the calendar')
        return dict(schema=1,onset=current-elapsed,last_tick=current,guessed=moons>=1)
    if (not isinstance(value,dict) or set(value)!={'schema','onset','last_tick','guessed'}
            or type(value['schema']) is not int or value['schema']!=1 or type(value['guessed']) is not bool):
        raise ValueError('Unknown weekly gestation schema')
    integer(value['onset'],'gestation onset');integer(value['last_tick'],'gestation tick')
    if not value['onset']<=value['last_tick']<=current:raise ValueError('Invalid gestation timeline')
    return dict(value)


def install(owner,game):
    original=owner.handle_zero_moon_pregnant
    @wraps(original)
    def conceive(cat,other_cat=None,clan=None):
        clan=game.clan if clan is None else clan
        from wilder_worlds_core import weekly_litters

        if clan is game.clan and weekly_litters.defer_monthly(game, cat, other_cat):
            return
        before=set(clan.pregnancy_data)
        result=original(cat,other_cat,clan)
        if enabled(game):
            current=tick(game)
            for identifier in set(clan.pregnancy_data)-before:
                clan.pregnancy_data[identifier][KEY]=dict(schema=1,onset=current,last_tick=current,guessed=False)
        return result
    owner.handle_zero_moon_pregnant=staticmethod(conceive)
    original_age=owner.handle_pregnancy_age
    owner.handle_pregnancy_age=staticmethod(lambda clan:None if enabled(game) else original_age(clan))
    original_having=owner.handle_having_kits
    @wraps(original_having)
    def having(cat,clan):
        # Weekly dispatcher owns existing pregnancies. Monthly native calls
        # remain responsible for conception probability and adoption incidence.
        if enabled(game) and cat.ID in clan.pregnancy_data:return
        return original_having(cat,clan)
    owner.handle_having_kits=staticmethod(having)


def advance(game,owner,cats):
    if not enabled(game):raise ValueError('Weekly health must be enabled first')
    current=tick(game)
    from wilder_worlds_core import weekly_litters

    weekly_litters.resolve(game, owner, cats)
    planned = []
    for identifier,row in game.clan.pregnancy_data.items():
        value=state(row,current)
        if current-value['last_tick']>1:raise ValueError('Gestation skipped a weekly step')
        planned.append((identifier,row,value))
    for identifier,row,value in planned:
        cat=cats.get(identifier)
        if cat is None:raise ValueError('Pregnancy has no matching cat')
        if cat.dead:
            del game.clan.pregnancy_data[identifier];continue
        elapsed=current-value['onset'];value['last_tick']=current
        row[KEY]=value;row['moons']=elapsed//4
        if elapsed>=4 and not value['guessed']:
            owner.handle_one_moon_pregnant(cat,game.clan)
            value['guessed']=True
            # The native milestone deliberately increases pregnancy severity.
            injury=cat.injuries.get('pregnant')
            if injury and HEALTH_KEY in injury:
                meta=metadata(injury);course=Recovery.load(meta['recovery'])
                meta['recovery']=replace(course,severity=injury['severity']).encode()
        if elapsed >= 9:
            if "ww_unconfirmed_visit" in row:
                row["ww_private_visit_family"] = row.pop("ww_unconfirmed_visit")
            before = set(cats)
            owner.handle_two_moon_pregnant(cat, game.clan)
            if row.get("second_parent") and identifier not in game.clan.pregnancy_data:
                from wilder_worlds_core.family_reputation import birth

                birth(game, cats, cat, row, [kit for key, kit in cats.items() if key not in before])

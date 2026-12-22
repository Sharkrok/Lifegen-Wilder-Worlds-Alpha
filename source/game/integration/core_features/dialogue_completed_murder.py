"""Read supported completed cases for dialogue; never repair or write histories."""
from .murders import cases,identifier


def _records(history,role):
    value=history.get(role,[]) if isinstance(history,dict) else []
    return tuple(row for row in value if isinstance(row,dict)) if isinstance(value,list) else ()


def _record_valid(row,killer,victim):
    for field,expected in (('murderer',killer),('victim',victim)):
        if field in row and identifier(row[field])!=expected:return False
    if any(field in row and row[field] is not True for field in ('success','completed')):return False
    if any(row.get(field) is True for field in ('alleged','allegation')):return False
    return row.get('kind') not in ('allegation','attempt','rumor','report')


def _death_rows(cat,moon):
    rows=getattr(getattr(cat,'history',None),'died_by',None)
    if not isinstance(rows,list):return ()
    result=[]
    for row in rows:
        if not isinstance(row,dict) or type(row.get('moon')) is not int or row['moon']!=moon:continue
        text=row.get('text')
        if not (isinstance(text,str) and text.strip() or isinstance(text,list) and any(isinstance(s,str) and s.strip() for s in text)):continue
        if row.get('involved') is not None and identifier(row['involved']) is None:continue
        result.append(row)
    return tuple(result)


def _supported(case,registry,histories,inventory,current):
    if (type(case.moon) is not int or not 0<=case.moon<=current or type(case.occurrence) is not int
            or case.occurrence<1 or case.killer==case.victim):return False
    killer,victim=registry.get(case.killer),registry.get(case.victim)
    if (killer is None or victim is None or str(getattr(killer,'ID',None))!=case.killer
            or str(getattr(victim,'ID',None))!=case.victim):return False
    deaths=_death_rows(victim,case.moon)
    claims=[row for row in inventory if row.victim==case.victim and row.moon==case.moon]
    # A single death cannot establish two competing perpetrators or occurrences.
    if not deaths or len(claims)>len(deaths):return False
    all_k=[row for row in _records(histories.get(case.killer),'is_murderer') if identifier(row.get('victim'))==case.victim]
    all_v=_records(histories.get(case.victim),'is_victim')
    k=[row for row in all_k if type(row.get('moon')) is int and row['moon']==case.moon]
    v=[row for row in all_v if identifier(row.get('murderer'))==case.killer and type(row.get('moon')) is int and row['moon']==case.moon]
    n=case.occurrence
    paired=len(k)>=n and len(v)>=n
    if paired:records=(k[n-1],v[n-1])
    elif len(k)>=n and not all_v:records=(k[n-1],)
    elif len(v)>=n and not all_k:records=(v[n-1],)
    else:return False
    if not all(_record_valid(row,case.killer,case.victim) for row in records):return False
    explicit=sum(identifier(row.get('involved'))==case.killer for row in deaths)
    unspecified=sum(row.get('involved') is None for row in deaths)
    # A legacy single mirror needs an independently recorded killer-linked death.
    return explicit>=n or paired and explicit+unspecified>=n


def supported_cases(killer,clan,registry):
    """Require death support and coherent mirrors before dialogue asserts killing.

    A matching pair plus a dated native death can support old records lacking an
    involved-cat ID. A lone legacy mirror requires that independent ID. Missing
    victim/death data and conflicting identities, dates or occurrences refuse;
    a currently revived victim can still have a supported historical death.
    """
    if (killer is None or clan is None or type(getattr(clan,'age',None)) is not int
            or clan.age<0 or registry.get(str(getattr(killer,'ID',None))) is not killer):return ()
    from wilder_worlds_core.faded_dialogue import evidence_registry
    registry = evidence_registry(killer, clan, registry)
    try:
        histories={i:getattr(getattr(cat,'history',None),'murder',None) for i,cat in tuple(registry.items())
                   if cat is not None and str(getattr(cat,'ID',None))==i}
        inventory=cases(histories)
        return tuple(row for row in inventory if row.killer==str(killer.ID)
                     and _supported(row,registry,histories,inventory,clan.age))
    except (AttributeError,KeyError,TypeError,ValueError,OSError):return ()


def install(module):
    """Use the supported historical pair in both native relationship branches."""
    if getattr(module,'_ww_supported_murder_pairs',False):return
    from contextvars import ContextVar
    from functools import wraps
    cache=ContextVar('ww_dialogue_supported_pair_cases',default=None)
    def matches(killer,victim):
        from scripts.game_structure import game
        registry=module.Cat.all_cats
        if (killer is None or victim is None or killer is victim
                or any(getattr(cat,'faded',False) or registry.get(str(getattr(cat,'ID',None))) is not cat
                       for cat in (killer,victim))):return False
        values=cache.get();key=str(killer.ID)
        if values is None:allowed=frozenset(row.victim for row in supported_cases(killer,game.clan,registry))
        else:
            if key not in values:values[key]=frozenset(row.victim for row in supported_cases(killer,game.clan,registry))
            allowed=values[key]
        return str(victim.ID) in allowed
    native=module.choose_random_cats
    @wraps(native)
    def choose(*args,**kwargs):
        rows=kwargs.get('rel_block',args[1] if len(args)>1 else None)
        paired=any(isinstance(row,dict) and isinstance(row.get('relationship'),(list,tuple))
                   and any(tag in ('victim/murderer','murderer/victim') for tag in row['relationship'])
                   for row in rows or ())
        if not paired:return native(*args,**kwargs)
        token=cache.set({})
        try:return native(*args,**kwargs)
        finally:cache.reset(token)
    module._ww_dialogue_murder_pair=matches
    module.choose_random_cats=choose
    module._ww_supported_murder_pairs=True

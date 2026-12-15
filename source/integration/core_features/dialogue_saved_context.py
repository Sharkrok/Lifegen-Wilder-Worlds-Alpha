
from contextvars import ContextVar
from functools import wraps
import logging

from wilder_worlds_core import clan_wars, hearing_jurisdiction
from wilder_worlds_core.clan_relations import FOUNDING_GROUP

logger=logging.getLogger(__name__)
_CACHE=ContextVar('ww_saved_dialogue_context',default=None)
FIELD='saved_dialogue_context'
SUPPORTED=frozenset({'recent_war_patrol_return','all_public_parents_away','away_from_camp','in_camp'})


def participant_pool(alias, spec, relationships, candidates, player, speaker):
    if relationships or spec or alias not in ('y_c', 't_c'):
        return candidates
    # The player and speaker already have their parts. They still need to
    # pass the scene's checks. Keep the full pool when standing can roll
    # chance, or a later shuffle would draw from a different sequence.
    chosen = player if alias == 'y_c' else speaker
    if chosen is None:
        return candidates
    present = False
    for cat in candidates:
        if cat.status.is_shunned():
            return candidates
        if cat is chosen:
            present = True
    return [chosen] if present else []


def clock(game):
    from integration.quarter_moon.clock import Calendar,integer
    moon=integer(game.clan.age,'dialogue Clan moon')
    if getattr(game,'_ww_weekly_loop_enabled',False):
        return ['week',Calendar.load(moon,getattr(game.clan,'_ww_weekly_clock',None)).tick]
    return ['moon',moon]


def member(cat, group=FOUNDING_GROUP):
    status=getattr(cat,'status',None)
    return (group is not None and str(getattr(status,'group_ID',None)) == group
            and hearing_jurisdiction.member(cat, group)
            and not status.is_lost(group) and not status.is_exiled(group))


def away(game,cat):
    from wilder_worlds_core.services import optional_callback

    if not cat.in_camp:
        return True
    traveling = optional_callback(game, 'native.camp.away_on_journey')
    return traveling is not None and traveling(cat)


def patrol_context(game,participants,path,registry):
    if path not in ('proceed','antag'):
        return None
    world = game.clan
    group = hearing_jurisdiction.current_group(world.your_cat, world)
    war = clan_wars.active(world, group)
    if war is None:
        return None
    party = {}
    for cat in participants:
        identifier = str(cat.ID)
        if registry.get(identifier) is not cat:
            raise ValueError('Patrol participant is not the current saved cat')
        party[identifier] = cat
    returned = [identifier for identifier, cat in party.items()
                if member(cat, group) and not away(game, cat)]
    if not returned:
        return None
    return dict(schema=1, clock=clock(game), clan=str(world.name), group_id=group,
                participants=list(party), returned=returned, enemy_group_id=war.opponent)


def attach(game, row, participants):

    from scripts.cat.cats import Cat
    from scripts.game_structure.game.switches import Switch, switch_get_value

    patrol = row['patrol']
    if switch_get_value(Switch.patrol_category) != 'clangen' or type(patrol['success']) is not bool:
        return
    try:
        data = patrol_context(game, participants, patrol['path'], Cat.all_cats)
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        logger.exception('Saved dialogue patrol context unavailable')
        return
    if data is not None:
        patrol['dialogue_context'] = data


def returned_ids(game):
    world = game.clan
    group = hearing_jurisdiction.current_group(world.your_cat, world)
    war = clan_wars.active(world, group)
    if war is None:
        return frozenset()
    state=getattr(game.clan,'_ww_journal',None)
    if state is None or state.error:return frozenset()
    now=clock(game);result=set()
    for uid,row in tuple(state.records.items()):
        if (not isinstance(row,dict) or row.get('uid')!=uid or not isinstance(row.get('types'),list)
                or 'patrol_result' not in row['types']):continue
        patrol=row.get('patrol')
        if not isinstance(patrol,dict) or patrol.get('path') not in ('proceed','antag'):continue
        data=patrol.get('dialogue_context')
        if (not isinstance(data,dict) or type(data.get('schema')) is not int or data['schema']!=1
                or data.get('clock')!=now or data.get('clan')!=str(game.clan.name)
                or data.get('group_id')!=group or data.get('enemy_group_id')!=war.opponent
                or type(row.get('moon')) is not int or type(row.get('observed_moon')) is not int
                or row['moon']!=game.clan.age or row['observed_moon']!=game.clan.age
                or not isinstance(data.get('clock'),list) or len(data['clock'])!=2
                or type(data['clock'][1]) is not int):continue
        party,returned=data.get('participants'),data.get('returned')
        if (not isinstance(party,list) or not party or not all(isinstance(i,str) for i in party)
                or len(set(party))!=len(party) or not isinstance(returned,list)
                or not all(isinstance(i,str) for i in returned) or len(set(returned))!=len(returned)
                or not isinstance(row.get('cats'),list) or not all(isinstance(i,str) for i in row['cats'])
                or not set(returned)<=set(party) or not set(party)<=set(row['cats'])):continue
        result.update(returned)
    return frozenset(result)


def matches(spec,cat,game,registry):
    if not isinstance(spec,dict) or set(spec)-SUPPORTED or any(value is not True for value in spec.values()):return False
    cache=_CACHE.get()
    if cache is None:cache={}
    try:
        if registry.get(str(cat.ID)) is not cat:return False
        world = game.clan
        group = hearing_jurisdiction.current_group(world.your_cat, world)
        if spec and not member(cat, group):
            return False
        if (spec.get('in_camp') or spec.get('all_public_parents_away')
                or spec.get('recent_war_patrol_return')) and away(game, cat):
            return False
        if spec.get('away_from_camp') and not away(game,cat):return False
        if spec.get('all_public_parents_away'):
            from .family_visibility import public_parents
            key=('parents_away',str(cat.ID))
            if key not in cache:
                parents={str(i) for i in public_parents(cat) if i is not None}
                resolved=[registry.get(i) for i in parents]
                cache[key]=bool(resolved) and all(member(parent, group) and away(game,parent) for parent in resolved)
            if not cache[key]:return False
        if spec.get('recent_war_patrol_return'):
            if 'returned' not in cache:cache['returned']=returned_ids(game)
            if str(cat.ID) not in cache['returned']:return False
        return True
    except (OSError,ValueError,TypeError,AttributeError,KeyError):
        return False


def install_selector(module):
    if getattr(module,'_ww_saved_dialogue_context',False):return
    native_choose,native_validate=module.choose_random_cats,module._validate_cat
    @wraps(native_validate)
    def validate(abbrev,blocks,possible,your_cat,the_cat):
        result=native_validate(abbrev,blocks,possible,your_cat,the_cat)
        block=blocks.get(abbrev,{})
        if FIELD not in block:return result
        from scripts.game_structure import game
        anchor=your_cat if abbrev=='y_c' else the_cat if abbrev=='t_c' else None
        if anchor is not None:result=[cat for cat in result if cat is anchor]
        return [cat for cat in result if matches(block[FIELD],cat,game,module.Cat.all_cats)]
    @wraps(native_choose)
    def choose(*args,**kwargs):
        token=_CACHE.set({})
        try:return native_choose(*args,**kwargs)
        finally:_CACHE.reset(token)
    module._validate_cat,module.choose_random_cats=validate,choose
    module._ww_saved_dialogue_context=True


def offscreen_role(abbrev, blocks):

    if not abbrev.startswith('r_c:'):
        return False
    from .dialogue_known_victim import offscreen_role as case_reference
    if case_reference(abbrev, blocks):
        return True
    spec = blocks.get(abbrev, {}).get(FIELD)
    return isinstance(spec, dict) and spec.get('away_from_camp') is True


def install_patrol(module):
    if getattr(module,'_ww_dialogue_patrol_context',False):return
    native=module.append_result
    @wraps(native)
    def append(game,patrol,path,result,participants,roll):
        uid=native(game,patrol,path,result,participants,roll)
        if uid is None:return uid
        try:
            from scripts.cat.cats import Cat
            data=patrol_context(game,participants,path,Cat.all_cats)
            state=getattr(game.clan,'_ww_journal',None)
            if data is not None and state is not None and not state.error:
                with state.lock:
                    row=state.records.get(uid)
                    if isinstance(row,dict) and isinstance(row.get('patrol'),dict):
                        row['patrol']['dialogue_context']=data
                        state.dirty=True
        except Exception:

            logger.exception('Saved dialogue patrol context unavailable')
        return uid
    module.append_result=append
    module._ww_dialogue_patrol_context=True

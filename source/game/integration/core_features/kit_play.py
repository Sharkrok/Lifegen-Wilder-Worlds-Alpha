
from copy import deepcopy
from dialogue.nursery_games import PROPS, MOVES
from . import journal, lesson_support as social
from wilder_worlds_core import knowledge_receipts as core
from wilder_worlds_core.hearing_jurisdiction import current_group

KEY = 'ww_kit_play'


def fresh(clan):
    return dict(schema=1, clan=str(clan), receipts=core.fresh(clan), kit_memories={})


def data(game):
    saved = social.state(game)
    old = saved.extra.get(KEY)
    if old is None:
        return fresh(game.clan.name)
    if (not isinstance(old, dict) or old.get('schema') != 1 or old.get('clan') != str(game.clan.name)
            or not isinstance(old.get('kit_memories'), dict)):
        raise ValueError('The saved childhood games need review. Their original records are preserved.')
    value = deepcopy(old)
    value['receipts'] = core.read(value['receipts'], game.clan.name)
    for uid, memory in value['kit_memories'].items():
        event = value['receipts']['events'].get(uid)
        row = saved.records.get(uid)
        if (not isinstance(memory, dict) or not event or event['kind'] != 'kit_play_completed'
                or memory != event['metadata'] or memory.get('game') not in PROPS
                or (memory['game'] in MOVES and (memory.get('move') not in MOVES[memory['game']]
                    or memory.get('prop') != PROPS[memory['game']]))
                or (memory['game'] == 'leaf' and type(memory.get('found')) is not bool)
                or len(memory.get('ages', {})) != 2
                or not all(type(age) is int and 1 <= age < 6 for age in memory['ages'].values())
                or memory.get('supervisor_age', 0) < 12 or memory.get('supervisor') not in event['observers']
                or set(memory['ages']) != set(event['roles'].values())
                or not row or row.get('roles') != event['roles'] or row.get('types') != ['kit_play']
                or row.get('kit_play', {}).get('event') != uid):
            raise ValueError('A childhood memory lost its actual supervised game.')
    return value


def event(value, game, one, two, kind, metadata=None, *, outcome='completed', sources=(), observers=None):
    return core.record(value['receipts'], kind, dict(actor=str(one.ID), target=str(two.ID)),
        list(social.clock(game)), outcome,
        [str(one.ID), str(two.ID)] if observers is None else observers, sources=sources, metadata=metadata)


def home(game):
    return dict(clan=str(game.clan.name), group=current_group(game.clan.your_cat, game.clan))


def supervisors(game):
    runtime = game._wilder_worlds_runtime
    duty = runtime.get('the-warriors-path.duty-active') if 'the-warriors-path.duty-active' in runtime.capabilities else None
    from scripts.cat.cats import Cat
    return [c for c in Cat.all_cats.values() if c.moons >= 12 and social.present(game, c)
            and not c.not_working() and (duty is None or not duty(c, game))]


def kit_reason(game, one, two, kind='stone'):
    import i18n
    from wilder_worlds_core.services import rank
    if (one is not game.clan.your_cat or one is two
            or not all(1 <= c.moons < 6 and rank(c) == "kitten" for c in (one, two))):
        return 'Choose two kits old enough to play in camp.'
    if (getattr(game, '_ww_weekly_turn_processing', False)
            or getattr(game, '_echoes_profile_context', None) is not None):
        return 'Wait until both kits are back in camp and the week has finished.'
    if i18n.config.get('locale') != 'en':
        return 'Kit games are currently available in English only.'
    if not all(social.present(game, c) for c in (one, two)):
        return 'Both kits need to be in camp to play.'
    social.state(game)
    if not supervisors(game):
        return 'An available adult must supervise this game.'
    if not all(str(b.ID) in a.relationships for a, b in ((one, two), (two, one))):
        return 'The relationship records need review.'
    if kind not in PROPS:
        return 'Choose a camp game.'
    stamp = list(social.clock(game))
    last = social.ledger(game)['last'].get(str(one.ID))
    if last is not None and core.tick(last) >= core.tick(stamp):
        return 'You’ve used Spend Time this week. You can play together next week.'
    pair = dict(actor=str(one.ID), target=str(two.ID))
    for entry in data(game)['receipts']['events'].values():
        if (entry['kind'] == 'kit_play_declined' and entry['roles'] == pair
                and core.tick(entry['clock']) == core.tick(stamp)):
            return f'{two.name} would rather rest. You can still ask another kit.'
    if kind == 'branch':
        if min(one.moons, two.moons) < 3:
            return 'Both kits need to be at least three moons old to try the twig.'
        if any(c.not_working() or bool(c.pelt.paralyzed) for c in (one, two)):
            return 'Climbing the twig would be too difficult. Try the pebble game instead.'
    return ''


def remembered(game, one, two, kind):
    if min(one.moons, two.moons) < 6:
        return []
    value = data(game)
    now = list(social.clock(game))
    pair = {str(one.ID), str(two.ID)}
    return [dict(uid=uid, **row) for uid, row in value['kit_memories'].items()
            if set(row['ages']) == pair and row['home'] == home(game) and row['game'] == kind
            and core.tick(value['receipts']['events'][uid]['clock']) < core.tick(now)
            and (kind != 'branch' or row.get('breaker') == str(two.ID))]


def kit_play(game,one,two,kind,*,checkpoint=None,draw=None,move=None):
    error=kit_reason(game,one,two,kind)
    if error:raise ValueError(error)
    from scripts.cat.cats import Cat
    from .lesson_support import transaction
    supervisor=supervisors(game)[0]
    from dialogue import nursery_games as games
    def operation(value,saved):
        accepted=social.willing(one,two,'kit_play',list(social.clock(game)),game.clan.name)
        if accepted:
            broken=kind=='branch' and (draw('branch_break') if draw else int(journal.digest([str(two.ID),list(social.clock(game)),'branch'])[:8],16)/0xffffffff)<.75
            details=dict(game=kind,ages={str(one.ID):one.moons,str(two.ID):two.moons},home=home(game),location='nursery_edge',
                supervisor=str(supervisor.ID),supervisor_age=supervisor.moons,prop=games.PROPS[kind],
                breaker=str(two.ID) if broken else None,returned_safely=True,injury_awarded=False,romance_awarded=False)
            pair = set(details["ages"])
            past = [entry for entry in value["kit_memories"].values()
                    if entry["game"] == kind and set(entry["ages"]) == pair]
            if kind in games.MOVES:
                if move not in games.MOVES[kind]:
                    raise ValueError("Choose how you want to play.")
                draw_id = games.leaf_draw(game, one, two, social.clock(game)) if kind == 'leaf' else None
                text, facts = games.new_game(two, kind, move, past, draw_id)
                details.update(facts)
            else:
                text = games.describe(two, kind, True, broken, past)
            proof=event(value,game,one,two,'kit_play_completed',details,observers=[str(one.ID),str(two.ID),str(supervisor.ID)])
            value['kit_memories'][proof['uid']]=details
            for a,b in ((one,two),(two,one)):a.relationships[str(b.ID)].like+=1;a.relationships[str(b.ID)].trust+=1
        else:
            proof=event(value,game,one,two,'kit_play_declined',dict(game=kind),outcome='declined')
            text = games.describe(two, kind, False, False, [])
        row=dict(uid=proof['uid'],moon=game.clan.age,observed_moon=game.clan.age,category='Kit play',text=text,
            cats=[str(one.ID),str(two.ID)],actors={str(c.ID):journal.actor_snapshot(c) for c in (one,two)},roles=proof['roles'],types=['kit_play'])
        row['kit_play']=dict(event=proof['uid'],clock=list(social.clock(game)),accepted=accepted)
        saved.records[row['uid']]=row
        if accepted:
            budget=social.ledger(game);budget['last'][str(one.ID)]=list(social.clock(game));saved.extra[social.KEY]=budget
        return dict(accepted=accepted,text=text,uid=row['uid'])
    return transaction(game,one,two,operation,checkpoint,namespace=KEY,reader=data)

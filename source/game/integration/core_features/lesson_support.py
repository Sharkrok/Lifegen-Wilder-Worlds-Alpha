
from copy import deepcopy
import random

from . import journal, spend_time

KEY = spend_time.KEY


def clock(game):
    return 'week', spend_time.calendar(game).tick


def state(game):
    return spend_time.state(game)


def ledger(game):
    return deepcopy(spend_time.ledger(state(game)))


def away(game, cat):
    from wilder_worlds_core.services import optional_callback

    traveling = optional_callback(game, 'native.camp.away_on_journey')
    return not cat.in_camp or traveling is not None and traveling(cat)


def present(game, cat):
    from scripts.cat.cats import Cat
    from wilder_worlds_core.hearing_jurisdiction import current_group, member, shunned

    group = current_group(game.clan.your_cat, game.clan)
    return (cat is not None and Cat.all_cats.get(str(cat.ID)) is cat and group is not None
            and member(cat, group) and not cat.dead and not cat.faded
            and not cat.status.is_lost(group) and not shunned(cat, group) and not away(game, cat))


def available(game, one, two):
    import i18n

    try:
        saved = state(game)
    except ValueError:
        return None
    if (one is two or i18n.config.get('locale') != 'en' or saved.clan != str(game.clan.name)
            or getattr(game, '_ww_weekly_turn_processing', False)
            or getattr(game, '_echoes_profile_context', None) is not None):
        return None
    runtime = game._wilder_worlds_runtime
    duty = runtime.get('the-warriors-path.duty-active') if 'the-warriors-path.duty-active' in runtime.capabilities else None
    for cat in (one, two):
        if not present(game, cat) or cat.moons < 6 or duty is not None and duty(cat, game):
            return None
    return saved


def reason(game, one, two, action):
    if one is not game.clan.your_cat:
        return 'Choose the current player and their companion.'
    return spend_time.reason(game, spend_time.Invitation.open(game, two), action)


def leader(game):
    from scripts.cat.cats import Cat
    from wilder_worlds_core.hearing_jurisdiction import current_group, official

    return official(Cat, game.clan, current_group(game.clan.your_cat, game.clan), 'leader')


def context(game, one, two):
    from wilder_worlds_core.hearing_jurisdiction import current_group

    return journal.digest(dict(clock=clock(game), group=current_group(game.clan.your_cat, game.clan),
        actor=str(one.ID), target=str(two.ID), cats=[cat.get_save_dict() for cat in (one, two)],
        relationships=[one.relationships[str(two.ID)].to_dict(), two.relationships[str(one.ID)].to_dict()],
        beginning=[cat.history.beginning for cat in (one, two)], ledger=ledger(game)))


def willing(one, two, action, stamp, clan):
    relation = two.relationships[str(one.ID)]
    chance = max(.1, min(.95, .65 + (relation.like + relation.trust) / 500))
    if action == "kit_play":
        from dialogue.nursery_games import chance_to_play
        chance = chance_to_play(two, relation, chance)
    seed = journal.digest([clan, str(one.ID), str(two.ID), action, stamp])
    return random.Random(seed).random() < chance


def scene(game):
    stamp = list(clock(game))
    from wilder_worlds_core.weekly_weather import current
    from wilder_worlds_core.hearing_jurisdiction import current_group
    from wilder_worlds_core.clan_relations import groups
    group=current_group(game.clan.your_cat,game.clan);observation=current(game,group)
    territory=groups(game.clan).get(group)
    kind=observation['kind'] if observation is not None else None
    weather={'fair':'sun','cloud':'cloud','rain':'rain','snow':'snow','freeze':'freeze'}.get(kind,'unknown')
    if observation is not None and observation.get('wind')=='gusts' and kind in ('fair','cloud'):weather='wind'
    return dict(clock=stamp,season=str(game.clan.current_season).lower(),
        biome=str(getattr(territory,'override_biome',None) or getattr(territory,'biome','')).lower(),
        weather=weather,observation=deepcopy(observation),local_time='unspecified',
        origin='observed_weekly_camp_weather',old_native_weather_api_claimed=False)


def transaction(game,one,two,operation,checkpoint=None,*,namespace=KEY,reader=None):
    saved=state(game)
    with saved.lock:
        before=saved.extra,saved.records,saved.dirty
        histories=[(c.history,c.history.beginning) for c in (one,two)]
        relations=[(r,r._like,r._trust,r.no_longer_neutral,r.log)
            for a,b in ((one,two),(two,one)) if (r:=a.relationships.get(str(b.ID))) is not None]
        weekly=[(r,hasattr(r,'_ww_weekly_social'),deepcopy(getattr(r,'_ww_weekly_social',None)))
            for r,*_ in relations]
        marker=object()
        native=[(cat,{key:deepcopy(getattr(cat,key)) if hasattr(cat,key) else marker
            for key in ('in_camp','did_activity','experience')}) for cat in (one,two)]
        nutrition=[]
        pile=getattr(game.clan,'freshkill_pile',None)
        for cat in (one,two):
            value=getattr(pile,'nutrition_info',{}).get(str(cat.ID))
            if value is not None:nutrition.append((value,deepcopy(vars(value))))
        try:
            saved.extra=deepcopy(saved.extra);saved.records=dict(saved.records)
            for history,beginning in histories:history.beginning=deepcopy(beginning)
            for r,*_ in relations:r.no_longer_neutral=list(r.no_longer_neutral);r.log=list(r.log)
            if reader is None:raise ValueError('Choose a lesson record reader.')
            value=reader(game);result=operation(value,saved)
            saved.extra[namespace]=value;saved.dirty=True
            if checkpoint:checkpoint()
            from scripts.game_structure.game.switches import Switch,switch_set_value
            switch_set_value(Switch.saved_clan,False)
            return result
        except Exception:
            saved.extra,saved.records,saved.dirty=before
            for history,beginning in histories:history.beginning=beginning
            for r,like,trust,neutral,log in relations:
                r._like,r._trust,r.no_longer_neutral,r.log=like,trust,neutral,log
            for r,existed,progress in weekly:
                if existed:r._ww_weekly_social=progress
                elif hasattr(r,'_ww_weekly_social'):del r._ww_weekly_social
            for cat,values in native:
                for key,old in values.items():
                    if old is marker:
                        if hasattr(cat,key):delattr(cat,key)
                    else:setattr(cat,key,old)
            for obj,values in nutrition:vars(obj).clear();vars(obj).update(values)
            raise

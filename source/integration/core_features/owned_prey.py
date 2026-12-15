
from copy import deepcopy


def validate_items(value):

    from .journal import digest
    from wilder_worlds_core.knowledge_receipts import tick
    expected={};eaten=set()
    for event in sorted(value['receipts']['events'].values(),key=lambda row:row['sequence']):
        kind=event['kind'];meta=event['metadata']
        if kind=='individual_prey_caught':
            uid=digest(['individual_catch',event['uid']])
            if uid in expected or meta.get('species') not in ('mouse','fish') or meta.get('catcher')!=event['roles'].get('target') or meta.get('native_food_units')!=1.0:
                raise ValueError('An individual catch has an invalid producer receipt.')
            expected[uid]=dict(id=uid,species=meta['species'],owner=meta['catcher'],caught_by=event['uid'],
                produced=1.0,remaining=1.0,expires=(tick(event['clock'])//4+4)*4,location='camp',reserved=None)
        elif kind in ('owned_prey_reserved','owned_prey_released','owned_prey_consumed','owned_prey_spoiled'):
            item=expected.get(meta.get('item'))
            if item is None or event['roles'].get('target')!=item['owner']:
                raise ValueError('An owned portion lost its actual catcher.')
            if kind=='owned_prey_reserved':
                if item['reserved'] is not None or item['remaining']!=1.0 or tick(event['clock'])>=item['expires'] or not isinstance(meta.get('session'),str):
                    raise ValueError('This mouse is unavailable for a new shared meal.')
                item.update(reserved=meta['session'],location='conversation')
            elif kind=='owned_prey_released':
                if item['reserved']!=meta.get('session'):raise ValueError('A food reservation lost its conversation.')
                item.update(reserved=None,location='camp')
            elif kind=='owned_prey_consumed':
                token=(meta.get('session'),meta.get('eater'),meta.get('item'))
                if (item['reserved']!=meta.get('session') or token in eaten or meta.get('eater') not in event['roles'].values()
                        or meta.get('amount')!=.5 or item['remaining']<.5 or tick(event['clock'])>=item['expires']
                        or meta.get('native',{}).get('native_debit')!=.5):
                    raise ValueError('A shared meal lacks an exact, unused native portion.')
                item['remaining']=round(item['remaining']-.5,2);eaten.add(token)
            else:
                if tick(event['clock'])<item['expires'] or meta.get('amount')!=item['remaining'] or item['remaining']<=0:
                    raise ValueError('A spoilage receipt does not match an expired portion.')
                item['remaining']=0.0
    if value['prey']!=expected:raise ValueError('Saved catches do not match their production, reservation and consumption receipts.')


def pile(amount=0,bucket=4):
    from scripts.clan_resources.freshkill import FreshkillPile
    class OwnedPortion(FreshkillPile):
        @property
        def active_pile_key(self):return self.PLAYER_CLAN_KEY
    contents=FreshkillPile._empty_sub_pile()
    result=OwnedPortion({FreshkillPile.PLAYER_CLAN_KEY:contents})
    if amount:
        result.add_freshkill(amount,apply_outsider_yield=False)
        if bucket!=4:
            result.active_pile['expires_in_4']-=amount
            result.active_pile['expires_in_'+str(bucket)]+=amount
    return result


def produce():
    value=pile();before=value.total_amount;value.add_freshkill(1.0,apply_outsider_yield=False)
    if round(value.total_amount-before,2)!=1.0:raise ValueError('The native catch portion was not produced once.')
    return dict(unit='native_simulation_food_units',amount=1.0,original_bucket='expires_in_4',
        native_add_completed=True,ordinary_patrol_probability_claimed=False)


def consume(game,cat,amount,bucket):
    from scripts.clan_resources.freshkill import PREY_REQUIREMENT
    if type(amount) not in (int,float) or not 0<amount<=1 or round(amount,2)!=amount:
        raise ValueError('A bounded finite portion is required.')
    portion=pile(amount,bucket);before=portion.total_amount
    original=getattr(game.clan,'freshkill_pile',None)
    nutrition=getattr(original,'nutrition_info',{}).get(str(cat.ID))
    prior=deepcopy(vars(nutrition)) if nutrition is not None else None
    marker=object();old=getattr(game,'_ww_weekly_resource_feeding',marker)
    try:
        starting=nutrition.current_score if nutrition is not None else None
        if nutrition is None:portion.remove_freshkill(amount)
        else:
            portion.nutrition_info[str(cat.ID)]=nutrition;portion.is_manual_feeding=True
            game._ww_weekly_resource_feeding=True
            portion._FreshkillPile__feed_individual(cat,amount*4,PREY_REQUIREMENT[cat.status.rank])
        spent=round(before-portion.total_amount,2)
        if spent!=amount:raise ValueError('The native meal did not debit exactly its owned portion.')
        return dict(native_debit=spent,nutrition_before=starting,
            nutrition_after=nutrition.current_score if nutrition is not None else None,
            new_nutrition_baseline_created=False,extra_metabolic_intervals=0)
    except Exception:
        if nutrition is not None:vars(nutrition).clear();vars(nutrition).update(prior)
        raise
    finally:
        if old is marker:
            if hasattr(game,'_ww_weekly_resource_feeding'):delattr(game,'_ww_weekly_resource_feeding')
        else:game._ww_weekly_resource_feeding=old

"""Weekly native feeding; retain native rationing, priorities and nutrition."""
from functools import wraps
from .clock import Calendar

def active(game):
    return getattr(game, '_ww_weekly_turn_processing', False) is True

def feed_amount(game, value):
    return value / 4 if getattr(game, '_ww_weekly_resource_feeding', False) else value

def install(owner, game):
    original = owner.time_skip

    @wraps(original)
    def monthly(pile, *args, **kwargs):
        if active(game):
            return
        return original(pile, *args, **kwargs)
    owner.time_skip = monthly

def advance(game, cats, *, age_prey=True):
    if not active(game):
        raise ValueError('Feeding requires a weekly turn')
    pile = game.clan.freshkill_pile
    if pile is None or game.clan.game_mode not in ('expanded', 'cruel season'):
        return
    import i18n
    relevant = [cat for cat in cats.values() if cat.status.alive_in_your_cat_group]
    calendar = Calendar.load(game.clan.age, game.clan._ww_weekly_clock)
    if age_prey and calendar.week == 0:
        previous = 0
        for key in ("expires_in_4", "expires_in_3", "expires_in_2", "expires_in_1"):
            value = pile.active_pile[key]
            pile.active_pile[key] = previous
            previous = value
            if key == 'expires_in_1' and value > 0:
                _ww_food.note(game, 'spoiled', value, i18n.t('hardcoded.expired_prey', count=round(value, 2)))
        pile.update_total_amount()
    before = pile.total_amount
    pile.living_cats = relevant
    pile.timeskip_feed = True
    pile.already_fed = []
    game._ww_weekly_resource_feeding = True
    try:
        pile.feed_cats(list(relevant))
    finally:
        game._ww_weekly_resource_feeding = False
        pile.timeskip_feed = False
    pile._update_needed_food(relevant)
    pile.update_total_amount()
    _ww_food.note(game, 'eaten', before - pile.total_amount, i18n.t('hardcoded.consumed_prey', count=round(before - pile.total_amount, 3)))

def install_condition(owner, game):
    original = owner.handle_nutrient

    @wraps(original)
    def nutrient(*args, **kwargs):
        if active(game) and (not getattr(game, '_ww_weekly_nutrition_processing', False)):
            return
        start = len(getattr(game, "cur_events_list", ()))
        result = original(*args, **kwargs)
        patient = args[0] if args else kwargs.get("cat")
        if getattr(patient, "dead", False):
            from wilder_worlds_core.event_records import share_clinic_loss
            share_clinic_loss(game, patient, start)
        return result
    owner.handle_nutrient = staticmethod(nutrient)

def feeding_rank(cat):
    """Use a kit's age for food needs without changing its outsider rank."""
    rank = cat.status.rank
    if rank.is_baby() or cat.moons >= 6:
        return rank
    from scripts.cat.enums import CatRank
    return CatRank.NEWBORN if cat.moons == 0 else CatRank.KITTEN

def feeding_queens(living_cats, *, game=None):
    from wilder_worlds_core.kit_care import feeding_carer
    living_cats = list(living_cats)
    kits = [cat for cat in living_cats if cat.status.alive_in_your_cat_group and cat.moons < 6]
    independent = list(kits)
    queens = {}
    for kit in kits:
        if kit.moons >= 3:
            continue
        managed, carer = feeding_carer(kit, living_cats, game=game)
        parents = [carer] if carer is not None else []
        if not managed:
            for identifier in kit.get_parents():
                parent = kit.fetch_cat(identifier)
                if parent is not None and parent.status.alive_in_your_cat_group:
                    parents.append(parent)
        if not parents:
            continue
        parent = parents[0] if len(parents) != 2 or parents[0].gender == 'female' or all((cat.gender == 'male' for cat in parents)) else parents[1]
        queens.setdefault(parent.ID, []).append(kit)
        independent.remove(kit)
    return (queens, independent)
from wilder_worlds_core import prey_balance as _ww_food

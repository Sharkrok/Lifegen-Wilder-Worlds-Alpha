from copy import deepcopy
from functools import wraps
from contextlib import nullcontext
from math import isfinite
from wilder_worlds_core.residence_resources import PREFIX, JOURNEY_PREFIX, _LOADING, _SCOPE, _FEEDING, feeding_roster, HerbLog, HerbLogEntry, install_herbs, journey_key, key, medical_scope, owned, patrol_scope, resource_scope, resource_pair, reviewed, visible_herb_log

def install(herbs, prey, status, game, *, saved_flag=(lambda: None, lambda value: None)):
    if herbs.__dict__.get('_ww_residence_resources', False):
        return
    install_herbs(herbs, game)
    original_outside_prey = prey._is_mc_outside

    def outside_prey():
        return _SCOPE.get()[1] is not None if _SCOPE.get() is not None else original_outside_prey()
    original_prey = prey.__init__

    @wraps(original_prey)
    def prey_init(self, pile=None):
        from .residence_food import validate as validate_food
        validate_food(pile or {})
        reviewed(pile or {})
        token = _LOADING.set(True)
        try:
            original_prey(self, pile)
        finally:
            _LOADING.reset(token)

    def active_pile(self):
        from .residence_food import ensure
        identifier = key(game)
        ensure(self, identifier, game, saved_flag)
        return self.pile[identifier]
    original_membership = status.alive_in_your_cat_group.fget

    def same_group(self):
        scope = _SCOPE.get()
        if scope is not None and scope[3] is not None:
            return any((self is cat.status for cat in scope[3]))
        partition = getattr(game, '_ww_journey_resource_member', None)
        if partition is not None:
            decision = partition(self, scope[0] if scope is not None else key(game))
            if decision is not None:
                return decision
        if scope is not None:
            if scope[0] == 'player_clan':
                return self.alive_in_player_clan
            group, identifier = resource_pair(scope[0])
            if group is not None:
                return self.group_ID == group
            player = scope[2]
            if player is None:
                player = getattr(getattr(game, 'clan', None), 'your_cat', None)
            return player is not None and player.ID == identifier and (self is player.status)
        player = getattr(getattr(game, 'clan', None), 'your_cat', None)
        if player is None or player.dead:
            return original_membership(self)
        if player.status.group_ID is None:
            return self is player.status
        return self.group_ID == player.status.group_ID and self.group == player.status.group
    original_needed = prey.amount_food_needed

    @wraps(original_needed)
    def needed(self):
        from scripts.cat.cats import Cat
        from wilder_worlds_core.read_queries import scope
        membership = getattr(game, '_ww_journey_membership_scope', nullcontext)
        with scope(game), membership():
            roster = _FEEDING.get()
            self.living_cats = [cat for cat in (Cat.all_cats.values() if roster is None else roster) if cat.status.alive_in_your_cat_group]
            with feeding_roster(self.living_cats):
                return original_needed(self)
    prey.__init__ = prey_init
    prey._is_mc_outside = staticmethod(outside_prey)
    prey.active_pile_key = property(lambda self: key(game))
    prey.active_pile = property(active_pile)
    prey.amount_food_needed = needed
    if hasattr(prey, 'feed_cats'):
        _share_meal_demand(prey, game)
    status.alive_in_your_cat_group = property(same_group)
    herbs._ww_residence_resources = True

def _share_meal_demand(prey, game):
    from contextvars import ContextVar
    meal = ContextVar('ww_meal', default=None)
    feed = prey.feed_cats
    calculate = prey.amount_food_needed

    @wraps(feed)
    def feed_cats(pile, *args, **kwargs):
        token = meal.set({} if getattr(game, '_ww_weekly_resource_feeding', False) else None)
        try:
            return feed(pile, *args, **kwargs)
        finally:
            meal.reset(token)

    @wraps(calculate)
    def amount_food_needed(pile):
        current = meal.get()
        if current is None:
            return calculate(pile)
        if current.get('pile') is not pile or current['roster'] is not _FEEDING.get() or current['residence'] is not _SCOPE.get():
            value = calculate(pile)
            current.update(pile=pile, roster=_FEEDING.get(), residence=_SCOPE.get(), value=value)
        return current['value']
    prey.feed_cats = feed_cats
    prey.amount_food_needed = amount_food_needed

def install_outcomes(owner, game=None):
    if owner.__dict__.get('_ww_patrol_resource_origins', False):
        return

    def wrap(original, field):

        @wraps(original)
        def apply(outcome, patrol, *args, **kwargs):
            context = getattr(patrol, '_ww_territory_route', None)
            if context is None or not getattr(outcome, field, None):
                return original(outcome, patrol, *args, **kwargs)
            sampling = nullcontext()
            if field == 'herbs' and 'random_herbs' in outcome.herbs and (context.get('category') == 'clangen') and (context.get('residence', {}).get('kind') == 'foreign' or context.get('kind') == 'med' and context.get('site', {}).get('biome')):
                from .herbs import habitat_herbs
                from .residence_harvest import habitat
                biome = context.get('biome') or context['site'].get('biome')
                if not biome:
                    raise ValueError('Herb gathering needs this route’s recorded habitat.')
                site = dict(context['site'], biome=biome)
                sampling = habitat(game, site, habitat_herbs(site, game.clan.herb_supply.base_herb_list))
            with resource_scope(game, context), sampling:
                return original(outcome, patrol, *args, **kwargs)
        return apply
    owner._handle_herbs = wrap(owner._handle_herbs, 'herbs')
    owner._handle_prey = wrap(owner._handle_prey, 'prey')
    owner._ww_patrol_resource_origins = True

def age_inactive_prey(pile, *, lunar_boundary, include_active=False):
    if not lunar_boundary:
        return
    reviewed(pile.pile)
    active = pile.active_pile_key
    updates = {}
    for identifier, stock in pile.pile.items():
        if identifier == active and (not include_active) or (identifier != pile.PLAYER_CLAN_KEY and (not owned(identifier))):
            continue
        if set(stock) != {'expires_in_1', 'expires_in_2', 'expires_in_3', 'expires_in_4'} or any((type(value) not in (int, float) or not isfinite(value) or value < 0 for value in stock.values())):
            raise ValueError('Inactive residence prey stock needs review.')
        updates[identifier] = dict(expires_in_4=0, expires_in_3=stock['expires_in_4'], expires_in_2=stock['expires_in_3'], expires_in_1=stock['expires_in_2'])
    for identifier, update in updates.items():
        pile.pile[identifier].clear()
        pile.pile[identifier].update(update)

def install_weekly(module, owner=None):
    if getattr(module, '_ww_residence_expiration', False):
        return
    original = module.advance

    @wraps(original)
    def advance(game, cats):
        if not module.active(game):
            raise ValueError('Feeding requires a weekly turn')
        from .residence_provisioning import outside_groups, households
        outsiders = outside_groups(owner, game) if owner is not None else []
        from .residence_feeding import groups, feed
        rows = groups(owner, game) if owner is not None else None
        pile = game.clan.freshkill_pile
        if pile is not None and game.clan.game_mode in ('expanded', 'cruel season'):
            from integration.quarter_moon.clock import Calendar
            clock = Calendar.load(game.clan.age, getattr(game.clan, '_ww_weekly_clock', None))
            expired = pile.active_pile['expires_in_1'] if clock.week == 0 else 0
            age_inactive_prey(pile, lunar_boundary=clock.week == 0, include_active=True)
            pile.update_total_amount()
            if expired > 0:
                import i18n
                _ww_food.note(game, 'spoiled', expired, i18n.t('hardcoded.expired_prey', count=round(expired, 2)))
        households(game, outsiders)
        if rows is not None:
            if pile is None or game.clan.game_mode not in ('expanded', 'cruel season'):
                return
            return feed(original, game, rows)
        return original(game, cats, age_prey=False)

    def feed_residence(game, cats, context):
        with resource_scope(game, context):
            return original(game, cats, age_prey=False)
    module.advance = advance
    module.feed_residence = feed_residence
    module._ww_residence_expiration = True
from wilder_worlds_core.residence_resources import _FEEDING
from wilder_worlds_core import prey_balance as _ww_food

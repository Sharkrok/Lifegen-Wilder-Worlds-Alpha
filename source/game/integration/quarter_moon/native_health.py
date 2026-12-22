"""Weekly condition adapters retaining native healing and consequence events."""
from copy import deepcopy
from functools import wraps
from math import expm1, log1p, isfinite
import hashlib, json, random
from .clock import Calendar
from .health import ILLNESSES, INJURIES, validate_catalog
from .recovery import Recovery
KEY = 'ww_weekly_recovery'
PERMANENT_KEY = 'ww_weekly_permanent_onset'

def enabled(game):
    return getattr(game, '_ww_weekly_health_enabled', False) is True

def tick(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick

def supported(game, cat=None):
    from scripts.cat import cats as native
    amount = native.get_amount_cat_for_one_medic(game.clan)
    if cat is None:
        capacity = native.medicine_cats_can_cover_clan(native.Cat.all_cats.values(), amount)
    else:
        from scripts.conditions import amount_clanmembers_covered
        from wilder_worlds_core.medical_care import supported as residence_supported
        capacity = residence_supported(native.Cat, game, cat, amount_clanmembers_covered, amount)
    permission = getattr(game, '_ww_campaign_care', None)
    return capacity and (cat is None or permission is None or permission(cat.ID))

def course_probability(monthly, old_duration, new_duration):
    """Preserve native course risk when its recovery window is retimed.

    Chronic/no-expiry conditions retain a monthly hazard over four weeks.
    Acute onset is evaluated separately once per episode, not by this function.
    """
    if type(monthly) not in (int, float) or not 0 <= monthly <= 1:
        raise ValueError('Invalid native condition probability')
    if monthly == 1:
        return 1.0
    scale = max(1, old_duration) / new_duration if new_duration is not None else 0.25
    if scale <= 0:
        raise ValueError('Invalid native condition interval')
    return -expm1(log1p(-monthly) * scale)

def attach(game, cat, kind, name, row, *, legacy=False):
    catalog = ILLNESSES if kind == 'illness' else INJURIES
    if name not in catalog:
        raise ValueError('Unreviewed weekly condition: ' + name)
    current = tick(game)
    raw = {k: v for k, v in row.items() if k != KEY}
    seed = json.dumps([cat.ID, kind, name, current, raw], sort_keys=True, default=str).encode()
    quantile = int.from_bytes(hashlib.sha256(seed).digest()[:2], 'big')
    value = Recovery(kind, name, row['severity'], current, current, quantile)
    old_duration = row['duration']
    if type(old_duration) not in (int, float) or not isfinite(old_duration) or old_duration < 0:
        raise ValueError('Invalid legacy condition duration')
    if legacy:
        from fractions import Fraction
        beginning = row.get('moon_start')
        if type(beginning) is not int or beginning < 0 or beginning > game.clan.age:
            raise ValueError('The existing condition start date needs review before weekly migration')
        elapsed = max(0, current - beginning * 4)
        progress = min(Fraction(1), Fraction(elapsed) / (Fraction(str(old_duration)) * 4)) if old_duration else Fraction(1)
        value = Recovery(kind, name, row['severity'], beginning * 4, current, quantile, progress)
    row[KEY] = dict(schema=1, recovery=value.encode(), native_duration_moons=old_duration, onset_resolved=legacy, last_outcome_tick=None)
    if catalog[name].urgent and (not legacy):
        pending = getattr(game, '_ww_pending_acute', None)
        if pending is None:
            pending = []
            game._ww_pending_acute = pending
        pending.append((cat.ID, kind, name))
    return row[KEY]

def metadata(row):
    value = row.get(KEY)
    if not isinstance(value, dict) or set(value) != {'schema', 'recovery', 'native_duration_moons', 'onset_resolved', 'last_outcome_tick'} or type(value['schema']) is not int or (value['schema'] != 1) or (type(value['native_duration_moons']) not in (int, float)) or (not isfinite(value['native_duration_moons'])) or (value['native_duration_moons'] < 0) or (type(value['onset_resolved']) is not bool) or (value['last_outcome_tick'] is not None and (type(value['last_outcome_tick']) is not int or value['last_outcome_tick'] < 0)):
        raise ValueError('The saved weekly condition metadata needs review')
    Recovery.load(value['recovery'])
    from .exposure import receipt
    receipt(row)
    return value

def permanent_metadata(row, *, current=None):
    value = row[PERMANENT_KEY]
    if not isinstance(value, dict) or set(value) != {'schema', 'tick'} or type(value['schema']) is not int or (value['schema'] != 1) or (type(value['tick']) is not int) or (value['tick'] < 0) or (current is not None and value['tick'] > current):
        raise ValueError('The saved permanent-condition acquisition week needs review')
    return value

def step(game, cat, kind, name):
    from wilder_worlds_core.recovery_care import record_week, units_for_week
    if not getattr(game, '_ww_weekly_health_processing', False):
        return True
    selected = getattr(game, '_ww_weekly_health_selection', None)
    if selected is not None and (kind, name) not in selected:
        return True
    records = cat.illnesses if kind == 'illness' else cat.injuries
    row = records.get(name)
    if row is None:
        return True
    meta = metadata(row) if KEY in row else attach(game, cat, kind, name, row, legacy=True)
    state = Recovery.load(meta['recovery'])
    current = tick(game)
    if state.kind != kind or state.name != name or state.severity != row['severity']:
        raise ValueError('The weekly condition identity or severity changed without a reviewed transition')
    if name == 'pregnant':
        return True
    acute = state.catalog[name].urgent
    onset = acute and (not meta['onset_resolved'])
    if meta['last_outcome_tick'] == current:
        return True
    if current < state.last_tick:
        raise ValueError('The condition belongs to a later weekly save')
    if current == state.last_tick and (not onset):
        return True
    care = supported(game, cat)
    if state.catalog[name].mode == 'exposure':
        from .exposure import supported as exposure_supported
        from scripts.cat.cats import Cat
        care = exposure_supported(game, cat, Cat, current)
    recent_care = 0
    if current > state.last_tick:
        care_units = units_for_week(game, cat, current, row) if state.duration(care) is not None else 0
        recent_care = record_week(row, current, care_units)
        state = state.advance(current, supported=care, complication=bool(row.get('complication')), care_units=care_units)
        meta['recovery'] = state.encode()
    row['event_triggered'] = False
    meta['last_outcome_tick'] = current
    cat.healed_condition = False
    mortality = row.get('mortality', 0)
    if type(mortality) not in (int, float) or mortality < 0:
        raise ValueError('Invalid native mortality denominator')
    if cat.status.is_leader and mortality:
        mortality = max(1, int(mortality * 0.7))
    probability = 0 if not mortality else 1 / mortality
    if kind == 'injury' and name == 'shivering':
        from wilder_worlds_core.cold_recovery import mild
        if mild(cat, row, game):
            probability = 0
    permission = getattr(game, '_ww_campaign_mortality', None)
    if permission is not None and (not permission(cat.ID)):
        probability = 0
    short_window = name == WATER_INJURY or row.get(WATER_RELATED) is True or name in ('heat stroke', 'heat exhaustion')
    protected_weeks = 2 if short_window else 4 if kind == 'illness' and state.severity == 'minor' else 0
    grace = current - state.onset < protected_weeks
    recovered = state.recovered and state.duration(care) is not None and (not row.get('complication'))
    if grace:
        probability = 0
    elif acute and (not short_window):
        probability = probability if onset else 0
    else:
        probability = course_probability(probability, meta['native_duration_moons'], state.duration(care))
    if not grace:
        meta['onset_resolved'] = True
    if recovered and (short_window or recent_care or state.catalog[name].mode == 'exposure'):
        from wilder_worlds_core.recovery_history import record as record_recovery
        record_recovery(cat, game, state)
        cat.healed_condition = True
        return False
    probability /= 1 + recent_care / 20
    if probability and random.random() < probability:
        if cat.status.is_leader:
            _ww_leader_counter(cat, game).remaining -= 1
            if kind == 'illness':
                cat.leader_death_heal = True
        cat.die()
        return False
    if recovered:
        from wilder_worlds_core.recovery_history import record as record_recovery
        record_recovery(cat, game, state)
        cat.healed_condition = True
        return False
    return None

def risk_hit(cat, condition, chance):
    from scripts.game_structure import game
    if not enabled(game) or not getattr(game, '_ww_weekly_health_processing', False):
        return not int(random.random() * chance)
    row = cat.illnesses.get(condition, cat.injuries.get(condition))
    if row is None or KEY not in row:
        return random.random() < course_probability(1 / chance, 1, None)
    meta = metadata(row)
    value = Recovery.load(meta['recovery'])
    if condition == WATER_INJURY and tick(game) <= value.onset:
        return False
    return random.random() < course_probability(1 / chance, meta['native_duration_moons'], value.duration(supported(game, cat)))

def install(owner, game):
    if getattr(owner, '_ww_weekly_health_installed', False):
        raise ValueError('Weekly health adapters already installed')
    for kind, method, field in [('illness', 'get_ill', 'illnesses'), ('injury', 'get_injured', 'injuries')]:
        original = getattr(owner, method)

        def wrap_acquire(original, kind, field):

            @wraps(original)
            def acquire(cat, name, *args, **kwargs):
                from wilder_worlds_core.clinical_incidents import acquisition_allowed
                if kind == 'illness' and (not acquisition_allowed(cat, name)):
                    return None
                before = getattr(cat, field).get(name)
                if enabled(game) and name not in (ILLNESSES if kind == 'illness' else INJURIES):
                    raise ValueError('Unreviewed weekly condition: ' + name)
                result = original(cat, name, *args, **kwargs)
                row = getattr(cat, field).get(name)
                if enabled(game) and row is not None and (row is not before):
                    attach(game, cat, kind, name, row)
                return result
            return acquire
        setattr(owner, method, wrap_acquire(original, kind, field))
    original_permanent = owner.get_permanent_condition

    @wraps(original_permanent)
    def acquire_permanent(cat, name, *args, **kwargs):
        before = cat.permanent_condition.get(name)
        result = original_permanent(cat, name, *args, **kwargs)
        row = cat.permanent_condition.get(name)
        clan = getattr(game, 'clan', None)
        player = getattr(clan, 'your_cat', None)
        if enabled(game) and row is not None and (row is not before) and (row.get('born_with') is False) and (clan is not None) and (player is not None) and (owner.all_cats.get(player.ID) is player) and (cat.ID in clan.clan_cats) and (owner.all_cats.get(cat.ID) is cat):
            row[PERMANENT_KEY] = dict(schema=1, tick=tick(game))
        return result
    owner.get_permanent_condition = acquire_permanent
    for kind, method in [('illness', 'moon_skip_illness'), ('injury', 'moon_skip_injury')]:
        original = getattr(owner, method)

        def wrap_step(original, kind):

            @wraps(original)
            def condition_step(cat, name):
                return step(game, cat, kind, name) if enabled(game) else original(cat, name)
            return condition_step
        setattr(owner, method, wrap_step(original, kind))
    owner._ww_weekly_health_installed = True

def enable_for_checks(game):
    if getattr(game, '_ww_quarter_moon_diagnostic', False) is not True:
        raise ValueError('Weekly health diagnostics require an isolated private build')
    from scripts.cat import cats as native
    validate_catalog(native.ILLNESSES, native.INJURIES, native.PERMANENT)
    Calendar.load(game.clan.age, game.clan._ww_weekly_clock)
    planned = []
    for cat in native.Cat.all_cats.values():
        for kind, records in [('illness', cat.illnesses), ('injury', cat.injuries)]:
            for name, row in records.items():
                if KEY in row:
                    metadata(row)
                    continue
                detached = deepcopy(row)
                attach(game, cat, kind, name, detached, legacy=True)
                planned.append((row, detached[KEY]))
    for row, value in planned:
        row[KEY] = value
    game._ww_weekly_health_enabled = True

def advance_health(game, cats):
    if not enabled(game):
        raise ValueError('Weekly health diagnostics are not enabled')
    from .exposure import clinic_visible, group_recovery_notices, prepare, routine_recovery
    from wilder_worlds_core.medical_care import residents
    from wilder_worlds_core.recovery_notices import capture as capture_recovery, combine as combine_recovery, hide_remote_notices
    cats = list(cats)
    prepare(game, cats)
    from scripts.events_module.short.condition_events import Condition_Events
    from scripts.game_structure.game.switches import Switch, switch_set_value
    from scripts.cat.cats import Cat
    from scripts.event_class import Single_Event
    from scripts.events_module.text_adjust import adjust_list_text
    recoveries = {}

    def process(cat, selection=None):
        if cat.dead or not (cat.illnesses or cat.injuries):
            return
        recovery_before = capture_recovery(game, cat)
        from integration.core_weekly_boundary import visible, retain
        witnessed = visible(game, cat, Cat.all_cats)
        event_start = len(game.cur_events_list)
        herb_start = len(game.herb_events_list)
        population = residents(Cat, game, cat) if witnessed else ()
        clinic_local = witnessed and clinic_visible(game, population)
        game._ww_weekly_health_selection = selection
        switch_set_value(Switch.skip_conditions, [])
        illness_event = None
        previous_illnesses = set(cat.illnesses)
        previous_injuries = set(cat.injuries)
        previous_permanent = set(cat.permanent_condition)
        previous_scars = tuple(cat.pelt.scars)
        if cat.illnesses:
            lives = _ww_leader_counter(cat, game).remaining
            text, participants = Condition_Events.handle_already_ill(cat)
            if text:
                types = ['health']
                if cat.dead or _ww_leader_counter(cat, game).remaining != lives:
                    types.append('birth_death')
                illness_event = Single_Event(text, types, cat_dict=participants)
                game.cur_events_list.append(illness_event)
        if not cat.dead and cat.injuries:
            Condition_Events.handle_already_injured(cat)
        combine_recovery(game, cat, recovery_before, event_start, herb_start)
        if not witnessed:
            retain(game, cat, event_start, herb_start)
            return
        if not clinic_local:
            hide_remote_notices(game, cat, event_start, herb_start)
            return
        recovery = None
        if len(game.cur_events_list) == event_start + 1 and len(game.herb_events_list) == herb_start + 1 and (set(cat.permanent_condition) == previous_permanent) and (tuple(cat.pelt.scars) == previous_scars):
            event = game.cur_events_list[event_start]
            injury = illness_event is None
            previous = previous_injuries if injury else previous_illnesses
            recovery = routine_recovery(cat, previous, event, game.herb_events_list[herb_start], injury=injury)
        if recovery is not None:
            from wilder_worlds_core.event_records import clan_announcement
            clan_announcement(event, game, str(cat.status.group_ID))
            clinic = tuple(sorted((resident.ID for resident in population)))
            recoveries.setdefault((clinic, recovery[1]), []).append((event, cat, herb_start))
    game._ww_weekly_health_processing = True
    try:
        for cat in list(cats):
            process(cat)
        count = 0
        while getattr(game, '_ww_pending_acute', []):
            pending = game._ww_pending_acute
            game._ww_pending_acute = []
            for identifier, kind, name in pending:
                cat = Cat.all_cats.get(identifier)
                if cat is not None:
                    process(cat, {(kind, name)})
                count += 1
                if count > max(100, len(Cat.all_cats) * 100):
                    raise ValueError('Acute condition processing did not stabilize')
        group_recovery_notices(game.cur_events_list, game.herb_events_list, recoveries, adjust_list_text, Single_Event)
    finally:
        game._ww_weekly_health_processing = False
        game._ww_weekly_health_selection = None
        switch_set_value(Switch.skip_conditions, [])

def advance_health_for_checks(game, cats):
    if getattr(game, '_ww_quarter_moon_diagnostic', False) is not True:
        raise ValueError('Health-only advancement is restricted to diagnostics')
    return advance_health(game, cats)
from wilder_worlds_core.leader_lives import counter as _ww_leader_counter, notice as _ww_leader_notice
WATER_INJURY = 'water in their lungs'
WATER_RELATED = 'ww_water_related'

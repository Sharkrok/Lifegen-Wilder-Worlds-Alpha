from copy import deepcopy
import random
from integration.quarter_moon.clock import Calendar
from . import mentorship
from .training_rules import brook_df_patrol_complete
from wilder_worlds_core import patrol_dispatch
MARKER = '_ww_embers_training_busy'
RECEIPT = '_ww_embers_training_result'

def context(patrol, game, owner):
    from scripts.game_structure.game.switches import Switch, switch_get_value
    cat = patrol_dispatch.actor(patrol, game)
    mentorship.require(switch_get_value(Switch.patrol_category) == 'df', 'The patrol category changed')
    mentorship.require(mentorship.OWNER in game._wilder_worlds_runtime.selected, 'Ember training is unavailable')
    mentorship.require(not getattr(game, '_ww_weekly_turn_processing', False), 'Wait for the weekly turn to finish')
    team = tuple(patrol.patrol_cats)
    mentorship.require(cat in team and len(team) == len({c.ID for c in team}) and all((owner.all_cats.get(c.ID) is c for c in team)), 'The training party changed')
    return (id(game.clan), id(cat), id(game._wilder_worlds_runtime), frozenset(game._wilder_worlds_runtime.selected), Calendar.load(game.clan.age, getattr(game.clan, '_ww_weekly_clock', None)), id(patrol.patrol_event), tuple((id(c) for c in team)))

def progress(cat):
    value = (cat.history.beginning or {}).get('brook_df_training', {})
    mentorship.require(isinstance(value, dict), 'Dark Forest training history needs review')
    done = value.get('completed_patrols', 0)
    successes = cat.df_patrols
    mentorship.require(type(done) is int and done >= 0 and (type(successes) is int) and (successes >= 0), 'Dark Forest training counts need review')
    return max(done, successes)

def complete(patrol, receipt, owner, game):
    from scripts.cat.enums import CatGroup
    from scripts.game_structure.game.switches import Switch, switch_get_value, switch_set_value
    from wilder_worlds_core.life_events import brook_record_life
    mentorship.require(context(patrol, game, owner) == receipt['context'], 'The completed training context changed; reload the last save')
    cats = mentorship.population(owner)
    snapshots = [(cat, cat.graduated_df, cat.df_mentor, cat.df_apprentices, list(cat.df_apprentices), cat.history.beginning, deepcopy(cat.history.beginning)) for cat in cats]
    events = game.cur_events_list
    clan = game.clan
    prior_events = list(events)
    flag = switch_get_value(Switch.saved_clan)
    rng = random.getstate()

    def change(trainee, mentor, roster, dark_group, clan, record):
        if mentor not in mentorship.candidates(trainee, owner, game, dark_group):
            return False
        return mentorship.brook_dark_change(trainee, mentor, roster, dark_group, clan, record)
    from wilder_worlds_core import accessory_milestones as _ww_gifts
    _ww_gift_before = _ww_gifts.snapshot(cats)
    _ww_graduations = [(cat, cat.graduated_df, owner.fetch_cat(cat.df_mentor) if cat.df_mentor else None) for cat, before in receipt['trainees']]
    try:
        texts = [brook_df_patrol_complete(patrol, cat, owner, game, before, brook_record_life, change, CatGroup.DARK_FOREST) for cat, before in receipt['trainees']]
        for _ww_graduating, _ww_was_graduated, _ww_living_mentor in _ww_graduations:
            if not _ww_was_graduated and _ww_graduating.graduated_df:
                _ww_gifts.mentor_gift(_ww_graduating, _ww_living_mentor, None, game, dark=True)
        text = ' '.join((value for value in texts if value))
        mentorship.require(context(patrol, game, owner) == receipt['context'], 'The completed training context changed')
        from .shared_training import remember as _ww_remember_training
        _ww_remember_training(patrol, receipt, owner, game, progress(receipt['cat']))
        from .waking import after_patrol
        _waking_note = after_patrol(patrol, receipt, game)
        if _waking_note:
            text = (text + ' ' + _waking_note).strip()
        switch_set_value(Switch.saved_clan, False)
        raw = receipt['native_result']
        result = (raw[0] + '<br><br>' + text, *raw[1:]) if text else raw
        receipt.update(state='done', result=result)
        return result
    except BaseException:
        _ww_gifts.restore(_ww_gift_before)
        for cat, graduated, mentor, original, members, history, backup in snapshots:
            cat.graduated_df = graduated
            cat.df_mentor = mentor
            original[:] = members
            cat.df_apprentices = original
            if isinstance(history, dict):
                history.clear()
                history.update(backup)
            cat.history.beginning = history
        events[:] = prior_events
        if game.clan is clan:
            game.cur_events_list = events
        random.setstate(rng)
        if game.clan is clan:
            switch_set_value(Switch.saved_clan, flag)
        raise

def determine(patrol, game, owner, native, antagonize=False, chosen_lifegen_cats=()):
    from scripts.cat.enums import CatGroup
    from scripts.game_structure.game.switches import Switch, switch_get_value
    receipt = getattr(patrol, RECEIPT, None)
    selected = mentorship.OWNER in game._wilder_worlds_runtime.selected
    if receipt is None and (not selected or switch_get_value(Switch.patrol_category) != 'df'):
        return native(antagonize, chosen_lifegen_cats)
    mentorship.require(not getattr(game, MARKER, False), 'Dark Forest training is already resolving')
    current = context(patrol, game, owner)
    decision = (antagonize, tuple(chosen_lifegen_cats))
    if receipt is not None:
        mentorship.require(current == receipt['context'] and decision == receipt['decision'], 'The training result belongs to another context; reload the last save')
        mentorship.require(receipt['state'] in ('pending', 'done'), 'The native patrol did not finish; reload the last save before continuing')
        if receipt['state'] == 'done':
            return receipt['result']
    else:
        cat = patrol_dispatch.actor(patrol, game)
        trainees = patrol_dispatch.training_cats(patrol, game)
        for trainee in trainees:
            mentorship.require(not trainee.dead and mentorship.present(trainee, CatGroup.DARK_FOREST), 'This cat cannot train in the Dark Forest')
            progress(trainee)
        invitees = [c for c in patrol.patrol_cats if c is not cat and (not c.dead) and (not c.joined_df)]
        receipt = dict(context=current, decision=decision, state='executing', cat=cat, trainees=tuple(((trainee, dict(successes=trainee.df_patrols, invitees=invitees if trainee is cat else [])) for trainee in trainees)))
        setattr(patrol, RECEIPT, receipt)
    setattr(game, MARKER, True)
    try:
        if receipt['state'] == 'executing':
            try:
                result = native(antagonize, chosen_lifegen_cats)
                mentorship.require(isinstance(result, tuple) and len(result) == 4 and isinstance(result[0], str), 'The native patrol result needs review')
                receipt.update(state='pending', native_result=result)
            except BaseException:
                receipt['state'] = 'failed'
                raise
        return complete(patrol, receipt, owner, game)
    finally:
        delattr(game, MARKER)

def profile(text, cat):
    from scripts.cat.cats import Cat
    from scripts.cat.enums import CatGroup
    from .profile_roles import profile as role_profile
    return role_profile(text, cat, Cat.all_cats, CatGroup.DARK_FOREST, progress)

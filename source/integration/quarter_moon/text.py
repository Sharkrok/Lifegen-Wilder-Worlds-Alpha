"""Reviewed current-turn text; lunar Gatherings, ages and histories stay lunar."""
from copy import deepcopy
from functools import wraps

HEALTH_TABLES=('ILLNESS_HEALED_STRINGS','INJURY_HEALED_STRINGS','ILLNESS_DEATH_STRINGS',
               'INJURY_DEATH_STRINGS','ILLNESS_RISK_STRINGS','INJURY_RISK_STRINGS')
KEYS={
 'screens.events.timeskip_button':'general.weekly_turn_button',
 'screens.events.no_events':'general.weekly_no_events',
 'screens.mediation.cant_work':'general.weekly_mediator_cant_work',
 'screens.mediation.already_worked':'general.weekly_mediator_worked',
 'screens.mediation.pair_already_mediated':'general.weekly_pair_mediated',
}


def current_turn_phrase(value):
    if isinstance(value,str):return value.replace('this moon','this week').replace('This moon','This week')
    if isinstance(value,list):return [current_turn_phrase(item) for item in value]
    if isinstance(value,dict):return {key:current_turn_phrase(item) for key,item in value.items()}
    return value


def period_messages(game,value):
    if not getattr(game,'_ww_weekly_loop_enabled',False):return value
    import i18n
    return current_turn_phrase(value) if i18n.config.get('locale')=='en' else value


def install_condition(owner,game):
    original=owner.rebuild_strings;cached={};previous=None
    @wraps(original)
    def rebuild():
        nonlocal previous,cached
        original()
        locale=owner.current_loaded_lang
        weekly=getattr(game,'_ww_weekly_health_enabled',False) is True
        if previous is None or previous[0]!=locale:
            cached={name:deepcopy(getattr(owner,name)) for name in HEALTH_TABLES}
        if previous!=(locale,weekly):
            for name,value in cached.items():
                setattr(owner,name,current_turn_phrase(value) if weekly and locale=='en' else deepcopy(value))
        previous=(locale,weekly)
    owner.rebuild_strings=staticmethod(rebuild)


def install_i18n(i18n, game):
    original = i18n.t

    @wraps(original)
    def translate(key, *args, **kwargs):
        if getattr(game, "_ww_weekly_loop_enabled", False):
            key = KEYS.get(key, key)
            if key == "windows.freshkill_pile_tooltip" and i18n.config.get("locale") == "en":
                pile = game.clan.freshkill_pile
                need = pile.needed_prey or pile.amount_food_needed()
                stock = f"{pile.total_amount:.3f}".rstrip("0").rstrip(".")
                return (f"<b>Prey:</b> {stock} pieces"
                        f"   <b>Need per week:</b> {need / 4:g}"
                        f"   <b>Per moon:</b> {need:g}")
            if key == "hardcoded.consumed_prey" and i18n.config.get("locale") == "en":
                used = kwargs["count"]
                unit = "piece" if used == 1 else "pieces"
                return f"The Clan ate {used:g} {unit} of prey this week."
        return original(key, *args, **kwargs)

    i18n.t = translate

from .clinical_incidents import acquire, HEAT_ILLNESSES, heat_illness_active
from .hearing_jurisdiction import current_group, member
from .services import optional_callback


HEAT_TEXT = {
    "heat stroke": "{name} develops heat stroke during the heatwave and needs rest in a cool, sheltered place.",
    "heat exhaustion": "The heatwave leaves {name} suffering from heat exhaustion and needing a cool place to rest.",
    "dehydrated": "{name} becomes dehydrated during the heatwave and needs water and rest.",
}


def _present_during_heatwave(cat, disaster, owner, game):
    clan = game.clan
    duration = disaster.get("duration")
    if type(duration) is not int or duration <= 0:
        return False
    weather = (
        (getattr(clan, "disaster", None), getattr(clan, "disaster_moon", None)),
        (
            getattr(clan, "second_disaster", None),
            getattr(clan, "second_disaster_moon", None),
        ),
    )
    if not any(
        name == "Heatwave" and type(phase) is int and 0 < phase <= duration
        for name, phase in weather
    ):
        return False
    if (
        cat is None
        or owner.all_cats.get(str(cat.ID)) is not cat
        or cat.dead
        or getattr(cat, "faded", False)
        or cat.moons < 6
    ):
        return False
    group = current_group(clan.your_cat, clan)
    if group is None or not member(cat, group) or cat.status.is_lost(group):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    return away is None or not away(cat)


def acquire_disaster(
    cat, name, disaster, owner, game, event_factory, *, illnesses, injuries
):

    if disaster.get("event") == "Wildfire":
        from .fire_context import collateral_allowed

        if not collateral_allowed(cat, owner, game):
            return None
        prior = name in cat.injuries or name in cat.illnesses
        result = acquire(
            cat,
            name,
            None,
            illnesses=illnesses,
            injuries=injuries,
            allow_additional=False,
        )
        if not prior and name in cat.injuries:
            cat.history.add_possible_history(
                name,
                death_text=f"{cat.name} died from burns sustained during the wildfire.",
            )
            game.cur_events_list.insert(
                0,
                event_factory(
                    f"{cat.name} escapes the wildfire with burns and needs care.",
                    "health",
                    cat.ID,
                ),
            )
        return result
    if name == "small cuts" and disaster.get("event") in (
        "Earthquake",
        "Hydrothermal Explosions",
    ):
        name = "small cut"
    if disaster.get("event") != "Heatwave":
        return acquire(cat, name, None, illnesses=illnesses, injuries=injuries)
    if name not in HEAT_TEXT or not _present_during_heatwave(
        cat, disaster, owner, game
    ):
        return None
    if name in HEAT_ILLNESSES and heat_illness_active(cat):
        return None
    records = cat.illnesses if name in illnesses else cat.injuries
    if name in records:
        return None
    options = (
        dict(allow_additional=False)
        if name == "dehydrated" and heat_illness_active(cat)
        else {}
    )
    result = acquire(cat, name, None, illnesses=illnesses, injuries=injuries, **options)
    if name in records:
        game.cur_events_list.insert(
            0, event_factory(HEAT_TEXT[name].format(name=cat.name), "health", cat.ID)
        )
    return result


def defer_heat_death(cat, disaster, owner, game, event_factory, *, illnesses, injuries):

    if disaster.get("event") != "Heatwave":
        return False
    acquire_disaster(
        cat,
        "heat stroke",
        disaster,
        owner,
        game,
        event_factory,
        illnesses=illnesses,
        injuries=injuries,
    )
    return True

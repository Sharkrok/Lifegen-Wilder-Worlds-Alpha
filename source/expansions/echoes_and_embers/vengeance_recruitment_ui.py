import json
from . import mentorship, vengeance_origin, vengeance_recruitment
from . import vengeance_clans as vclans


def token(game):
    clan = getattr(game, "clan", None)
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if clan is None or runtime is None or mentorship.OWNER not in runtime.selected:
        return None
    player = clan.your_cat
    for villain in game.cat_class.all_cats_list:
        registry = vengeance_origin.registry(villain, clan.age)
        if registry is None:
            continue
        for key, state in sorted(registry["campaigns"].items()):
            plan = state.get("pending_player_recruitment")
            if isinstance(plan, dict) and plan.get("player_id") == player.ID:
                return (
                    id(clan),
                    id(player),
                    "recruitment",
                    str(villain.ID),
                    key,
                    json.dumps(plan, sort_keys=True),
                )
    return None


def is_offer(value):
    return value is not None and len(value) > 2 and value[2] == "recruitment"


def capture(game, value):
    from scripts.cat.cats import Cat

    mentorship.require(
        is_offer(value) and token(game) == value, "The recruitment offer changed"
    )
    return vengeance_recruitment.capture(Cat.fetch_cat(value[3]), value[4], Cat, game)


def message(request, game):
    if not request.eligible:
        return "This alliance offer no longer applies to your current circumstances. You can refuse it to clear the request."
    state = vengeance_origin.registry(request.villain, game.clan.age)["campaigns"][
        request.trial_key
    ]
    return (
        f"{request.villain.name} offers you power and a new home if you help overthrow {vclans.name(state, game)}Clan. "
        "You have not agreed. Joining records your allegiance to this conspiracy; it does not move you or change your Clan membership. "
        "You can join, refuse this alliance, or close this window to decide later."
    )


def commit(request, choice, game):
    from scripts.cat.cats import Cat

    return vengeance_recruitment.commit(request, choice, Cat, game)

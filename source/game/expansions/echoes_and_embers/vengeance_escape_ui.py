import json
from . import mentorship, vengeance_origin, vengeance_escape
from . import vengeance_clans as vclans


def token(game):
    clan = getattr(game, "clan", None)
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if clan is None or runtime is None or mentorship.OWNER not in runtime.selected:
        return None
    player = clan.your_cat
    from scripts.cat.cats import Cat

    for villain in sorted(Cat.all_cats.values(), key=lambda c: str(c.ID)):
        registry = vengeance_origin.registry(villain, clan.age)
        if registry is None:
            continue
        for trial_key, state in sorted(registry["campaigns"].items()):
            if (
                state["stage"] != "occupation"
                or vclans.officer(state, Cat, game) is not villain
            ):
                continue
            pending = state.get("pending_escape_choices", {})
            if not isinstance(pending, dict):
                raise ValueError("The pending family escape choices need review")
            for key, plan in sorted(pending.items()):
                if not isinstance(plan, dict):
                    continue
                companions = plan.get("companion_ids", [])
                if player.ID != plan.get("fugitive_id") and not (
                    isinstance(companions, list) and player.ID in companions
                ):
                    continue
                return (
                    id(clan),
                    id(player),
                    "escape",
                    str(villain.ID),
                    trial_key,
                    key,
                    json.dumps(plan, sort_keys=True),
                )
    return None


def is_escape(value):
    return value is not None and len(value) > 2 and value[2] == "escape"


def capture(game, value):
    from scripts.cat.cats import Cat

    mentorship.require(
        is_escape(value) and token(game) == value, "The proposed family escape changed"
    )
    return vengeance_escape.capture(
        Cat.all_cats[value[3]], value[4], value[5], Cat, game
    )


def message(request, game):
    names = ", ".join(str(cat.name) for cat in request.cats)
    fugitive = request.cats[0]
    text = (
        str(fugitive.name)
        + " is preparing to flee the occupied Clan. The proposed group is: "
        + names
        + ". You are part of this group. If you leave, you'll travel together at night and live as loners. "
        + "If you remain, this proposed escape will not go ahead. You can close this window to decide later."
    )
    if request.deputy in request.cats:
        text += " The deputy will also leave their office."
    care = request.plan.get("dependent_care", {})
    if care.get("dependents"):
        text += " Dependent kits travel with their actual parent, or remain with another present parent who can care for them."
    if game.clan.your_cat.moons < 6:
        text += " You are too young to travel alone. This choice follows your family’s escape; it does not make you the organizer."
    return text


def commit(request, decision, game):
    from scripts.cat.cats import Cat

    return vengeance_escape.commit(request, decision, Cat, game)

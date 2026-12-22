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
    from wilder_worlds_core.litter_news import joined_names
    from wilder_worlds_core.refuge_family import parents

    player = game.clan.your_cat
    fugitive = request.cats[0]
    others = [str(c.name) for c in request.cats if c is not player and c is not fugitive]
    if player is fugitive:
        text = "You know a way out of camp. If you leave tonight, you could be over the border by dawn."
    elif player.moons < 6:
        carriers = request.plan.get("dependent_care", {}).get("dependents", {}).get(player.ID, [])
        adult = next((c for c in request.cats if c.ID in carriers), fugitive)
        others = [str(c.name) for c in request.cats if c is not player and c is not adult]
        text = f"“Keep your voice down, little one.” {adult.name} bends close. “I can carry you out tonight. We won’t be coming back.”"
    else:
        text = f"{fugitive.name} glances over one shoulder. “I’m getting out of here tonight. Will you come with me?”"
    if others:
        text += f" {joined_names(others)} will come too."
    roster = getattr(player, "all_cats", {})
    for key in request.plan.get("dependent_care", {}).get("staying", []):
        kit = roster.get(key)
        if kit is None or kit.dead or kit.moons >= 6:
            continue
        visible = parents(kit, player)
        carers = [str(c.name) for i, c in roster.items()
                  if i in visible and c not in request.cats and not c.dead and c.moons >= 12
                  and vclans.member(c, request.plan["home_group"]) and vclans.on_site(c, game)
                  and not c.not_working()]
        company = f" with {joined_names(carers)}" if carers else " in the nursery"
        text += f" {kit.name} will stay{company}."
    if len(request.cats) == 1:
        text += "\n\nIf you go, you’ll live as a loner."
    else:
        text += "\n\nIf you go, you’ll live as loners. If you stay, you’ll all spend tonight in camp."
    if request.deputy in request.cats:
        text += " The Clan will need a new deputy if you go."
    return text


def commit(request, decision, game):
    from scripts.cat.cats import Cat

    return vengeance_escape.commit(request, decision, Cat, game)

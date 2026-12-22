from contextvars import ContextVar
from functools import wraps
from wilder_worlds_core import border_apprentice, border_courier, border_greeting
from wilder_worlds_core.hearing_jurisdiction import member, official
from wilder_worlds_core.player_clan import belonged_to_clan
from wilder_worlds_core.services import patrol_supporting_cats
from .moonplace_guidance import ghost_visitors
from .realm_outings import border_contact, clan_spirit, watch_plan
from .residence import history_only

_SCOPE = ContextVar("ww_patrol_location_actors", default=None)


def fits(cat, context, owner, alias=None, *, spec=None, world=None):
    if (
        cat is None
        or owner.all_cats.get(getattr(cat, "ID", None)) is not cat
        or history_only(cat)
    ):
        return False
    residence = context.get("residence")
    site = context["site"]
    spec = spec or {}
    if office := spec.get("ww_office"):
        group = (
            site.get("neighbor")
            if spec.get("ww_border_neighbor")
            else (residence or {}).get("group", "1")
        )
        if world is None or official(owner, world, group, office) is not cat:
            return False
    if spec.get("ww_border_neighbor") is True:
        return (
            site["category"] == "border"
            and site.get("kind") == "clan"
            and member(cat, site.get("neighbor"))
        )
    if spec.get("ww_clan_spirit") is True:
        return site["category"] == "camp" and clan_spirit(
            cat, world, (residence or {}).get("group", "1")
        )
    if spec.get("ww_former_starclan_friend") is True:
        group = (residence or {}).get("group", "1")
        return (
            site["category"] == "camp"
            and cat.dead
            and str(cat.status.group) == "starclan"
            and belonged_to_clan(cat, group)
        )
    if spec.get("ww_outer_contact") is True:
        group = residence["group"] if residence is not None else "1"
        return (
            group is not None
            and site["category"] == "border"
            and site.get("kind") == "outer"
            and not cat.dead
            and cat.status.is_outsider
            and cat.status.is_near(group)
            and not cat.status.is_exiled(group)
        )
    if site["category"] == "realm_border":
        return border_contact(cat, site["id"], site.get("realm_contact"))
    if site["category"] == "realm_watch":
        return any(
            cat is contact for contact in context["watch"]["cast"].get(alias, ())
        )
    if site["category"] == "realm_guidance":
        return any(cat is visitor for visitor in context["moonplace_visitors"])
    if residence is not None and residence["kind"] != "home":
        if cat.dead != (residence["kind"] == "realm"):
            return False
        if cat.status.group_ID == residence["group"] and residence["group"] is not None:
            return True
        return False
    if cat.dead:
        return False
    if cat.status.alive_in_player_clan:
        return bool(cat.in_camp)
    if site["category"] != "border":
        return False
    if site.get("kind") == "clan":
        return not cat.status.is_outsider and str(cat.status.group_ID) == site.get(
            "neighbor"
        )
    if site.get("kind") == "outer":
        return (
            cat.status.is_outsider
            and cat.status.is_near("1")
            and not cat.status.is_exiled("1")
        )
    return False


def install(module):
    if getattr(module, "_ww_patrol_actor_pools", False):
        return
    original = module._validate_cat

    @wraps(original)
    def validate(alias, blocks, possible, your_cat, the_cat):
        scope = _SCOPE.get()
        if scope is not None and alias.startswith("r_c:"):
            context, team = scope
            possible = [
                cat
                for cat in possible
                if not any(cat is participant for participant in team)
                and fits(
                    cat,
                    context,
                    module.Cat,
                    alias,
                    spec=blocks[alias],
                    world=module.game.clan,
                )
            ]
        return original(alias, blocks, possible, your_cat, the_cat)

    module._validate_cat = validate
    module._ww_patrol_actor_pools = True


def choose(patrol, event, **kwargs):
    from scripts.events_module import filter_random_cats as native

    context = getattr(patrol, "_ww_territory_route", None)
    if context is None:
        return native.choose_random_cats(**kwargs)
    token = _SCOPE.set((context, tuple(patrol.patrol_cats)))
    try:
        result = native.choose_random_cats(**kwargs)
        if result:
            event._ww_location_actors = {
                key: cat for key, cat in result.items() if key.startswith("r_c:")
            }
        return result
    finally:
        _SCOPE.reset(token)


def recheck(patrol, owner, game):
    if border_greeting.authored(patrol.patrol_event):
        border_greeting.checked_friend(patrol, game, owner)
        return
    if border_apprentice.authored(patrol.patrol_event):
        border_apprentice.check(patrol, game, owner)
        return
    if border_courier.authored(patrol.patrol_event):
        return
    actors = getattr(patrol.patrol_event, "_ww_location_actors", {})
    expected = patrol_supporting_cats(actors)
    actual = patrol.patrol_event.chosen_lifegen_cats
    blocks = getattr(patrol.patrol_event, "lifegen_cat_constraints", None) or {}
    context = patrol._ww_territory_route
    if context["site"]["category"] == "realm_border" and len(expected) != 1:
        raise ValueError("The afterlife crossing needs its original supporting cat.")
    if context["site"]["category"] == "realm_guidance":
        visitors = ghost_visitors(owner, game, context["player_ref"])
        if len(expected) != 1 or not any(
            expected[0] is visitor for visitor in visitors
        ):
            raise ValueError("The recorded Moonplace visitor is no longer available.")
    if context["site"]["category"] == "realm_watch":
        original = context["watch"]
        current = watch_plan(
            game,
            owner.all_cats,
            context["player_ref"],
            context["former_clan"][0],
            site_id=context["site"]["id"],
        )
        if (
            current is None
            or current["event"] != original["event"]
            or actors.keys() != original["cast"].keys()
            or current["recognition"] != original["recognition"]
            or any(
                not any(
                    cat is candidate for candidate in current["cast"].get(alias, ())
                )
                for alias, cat in actors.items()
            )
        ):
            raise ValueError("The former Clan visit cast changed before its outcome.")
    if (
        len(expected) != len(actual)
        or any(left is not right for left, right in zip(expected, actual))
        or any(
            not fits(
                cat,
                context,
                owner,
                alias,
                spec=blocks.get(alias),
                world=getattr(game, "clan", None),
            )
            for alias, cat in actors.items()
        )
    ):
        raise ValueError(
            "The location encounter participants changed before its outcome."
        )

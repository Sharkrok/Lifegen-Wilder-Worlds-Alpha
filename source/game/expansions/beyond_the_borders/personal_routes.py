from copy import deepcopy
from . import flood_routes

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.outsider_regions import location, same_region
from .moonplace_guidance import ghost_visitors
from .patrol_locations import site_fits
from .realm_outings import former_clan, watch_plan
from .residence import history_only, independent, meeting_clans, read as read_residence


GROUPED_OUTSIDERS = frozenset(("household", "loner_group", "rogue_group"))


def realm_outing_player_available(owner, game):
    try:
        return read_residence(owner, game)["kind"] == "realm"
    except ValueError:
        return False


def date_player_available(owner, game):
    player = game.clan.your_cat
    if player is None or player.moons < 14:
        return False
    try:
        residence = read_residence(owner, game)
    except ValueError:
        return False
    if residence["kind"] == "outside":
        if independent(residence):
            if not meeting_clans(residence, player):
                return False
        elif residence["group_type"] not in GROUPED_OUTSIDERS:
            return False
    return PersonalRoutes.present(player, player, residence)


def dateable(cat, player, residence, *, site=None):
    if independent(residence):
        if (
            cat is player
            or cat.dead
            or player.dead
            or getattr(cat, "faded", False)
            or not cat.status.is_outsider
            or cat.status.group_ID is not None
            or cat.status.group
            or not cat.in_camp
            or cat.not_working()
            or not same_region(cat, player)
        ):
            return False
        shared = meeting_clans(residence, cat)
        if not shared or (
            site is not None
            and (
                site["category"] != "meeting" or site.get("meeting_clan") not in shared
            )
        ):
            return False
        return cat.is_dateable(player, _ww_local_outsider=True)
    if not PersonalRoutes.present(cat, player, residence):
        return False
    if residence["kind"] == "realm":
        return (
            cat is not player
            and cat.dead
            and player.dead
            and str(cat.status.group) == residence["group_type"]
            and (site is None or site["category"] == "realm")
            and cat.is_dateable(player, _ww_local_realm=True)
        )
    if residence["kind"] != "outside":
        return cat.is_dateable(player)
    if (
        player.dead
        or cat.dead
        or residence["group"] is None
        or residence["group_type"] not in GROUPED_OUTSIDERS
        or not player.status.is_outsider
        or not cat.status.is_outsider
        or player.status.group_ID != residence["group"]
        or cat.status.group_ID != residence["group"]
        or str(player.status.group) != residence["group_type"]
        or str(cat.status.group) != residence["group_type"]
    ):
        return False
    return cat.is_dateable(player, _ww_local_outsider=True)


def date_candidate(cat, owner, game):
    player = game.clan.your_cat
    if player is None or owner.all_cats.get(cat.ID) is not cat:
        return False
    try:
        residence = read_residence(owner, game)
    except ValueError:
        return False
    return dateable(cat, player, residence)


class PersonalRoutes:
    def __init__(self, host, slots):
        self.host, self.slots = host, slots

    def sites(self, kind, *, team=()):
        state = self.host.read()
        sites = [
            site for site in state["sites"].values()
            if site_fits(site, kind)
            and not flood_routes.restriction(self.host.game, state, site)
        ]
        scope = state.get("residence_scope")
        if scope and scope.get("kind") == "outside":
            place = location(self.host.game.clan.your_cat)
            sites = [site for site in sites if not site.get("region") or place and site["region"] == place[0]]
        if kind == "date" and scope and independent(scope):
            player = self.host.game.clan.your_cat
            residence = read_residence(self.host.owner, self.host.game)
            if (
                len(team) != 2
                or team[0] is not player
                or self.host.owner.all_cats.get(team[1].ID) is not team[1]
            ):
                return []
            sites = [
                site
                for site in sites
                if dateable(team[1], player, residence, site=site)
            ]
        if kind == "date":
            from wilder_worlds_core.dream_dates import SITE, available

            if available(self.host.game, self.host.owner, team, self.slots()):
                sites.append(
                    dict(id=SITE, name="Dark Forest dream (Night)", category="dream")
                )
        return deepcopy(sites)

    @staticmethod
    def present(cat, player, residence):
        if history_only(cat) or cat.dead != player.dead:
            return False
        if residence["kind"] == "home":
            return (
                cat.status.alive_in_player_clan
                and bool(cat.in_camp)
                and not cat.not_working()
            )
        if cat.status.group_ID != residence["group"]:
            return False
        if residence["group"] is None and cat is not player:
            return False
        if residence["kind"] == "outside" and not same_region(cat, player):
            return False
        return (
            residence["kind"] == "realm" or bool(cat.in_camp) and not cat.not_working()
        )

    def recheck(self, context, cats):
        game, owner = self.host.game, self.host.owner
        player = game.clan.your_cat
        if (
            player is not context["player_ref"]
            or read_residence(owner, game) != context["residence"]
        ):
            raise ValueError(
                "The player or residence changed before this outing finished."
            )
        cats = list(cats)
        residence = context["residence"]
        npc = context.get("npc_dispatch", False)
        focal = context.get("focal_ref", player)
        if residence["kind"] == "outside" and context["site"].get("region"):
            place = location(focal)
            if not place or context["site"]["region"] != place[0]:
                raise ValueError("The outing location is now in another region.")
        if (
            sorted(cat.ID for cat in cats) != sorted(context["cat_ids"])
            or any(owner.all_cats.get(cat.ID) is not cat for cat in cats)
            or not self.present(focal, focal, residence)
        ):
            raise ValueError("An outing participant is no longer available here.")
        if npc:
            from wilder_worlds_core.patrol_dispatch import preview

            if (
                context["category"] != "date"
                or focal.ID != context["cat_ids"][0]
                or not any(cat is focal for cat in cats)
            ):
                raise ValueError("The selected NPC outing leader changed.")
            preview(
                game,
                owner,
                [focal, *(cat for cat in cats if cat is not focal)],
                "date",
                check_activity=False,
            )
        elif context["category"] == "date" and any(
            not dateable(cat, player, residence, site=context["site"])
            for cat in cats
            if cat is not player
        ):
            raise ValueError("A date partner is no longer eligible.")
        if (
            context.get("former_clan") is not None
            and former_clan(game, player) != context["former_clan"]
        ):
            raise ValueError("The former Clan changed before this outing finished.")

    def prepare(self, expected, site_id, cats, category):
        if category not in ("lifegen", "date"):
            raise ValueError("Choose a personal outing or date category.")
        game, clan = self.host.game, self.host.game.clan
        if getattr(game, "_ww_weekly_loop_enabled", False) is not True or getattr(
            game, "_ww_weekly_turn_processing", False
        ):
            raise ValueError(
                "Wait for the current weekly turn before choosing a destination."
            )
        state = self.host.read()
        if state != expected:
            raise ValueError("Territory changed. Choose the destination again.")
        from wilder_worlds_core.dream_dates import SITE, prepare as prepare_dream

        if site_id == SITE:
            if category != "date":
                raise ValueError("Choose a date before entering this dream.")
            return {
                "dream_date": prepare_dream(game, self.host.owner, cats, self.slots())
            }
        kind = "life" if category == "lifegen" else "date"
        site = state["sites"].get(site_id)
        if (
            site is None
            or not site_fits(site, kind)
            or flood_routes.restriction(self.host.game, state, site)
        ):
            raise ValueError("Choose a discovered location for this outing.")
        cats = list(cats)
        if any(
            not isinstance(getattr(cat, "ID", None), str)
            or self.host.owner.all_cats.get(cat.ID) is not cat
            for cat in cats
        ) or len({cat.ID for cat in cats}) != len(cats):
            raise ValueError("Choose distinct registered outing participants.")
        player = clan.your_cat
        residence = read_residence(self.host.owner, game)
        npc = category == "date" and player not in cats
        focal = cats[0] if cats else player
        scope = state.get("residence_scope")
        if residence["kind"] != "home" and (
            not isinstance(scope, dict)
            or scope.get("kind") != residence["kind"]
            or scope.get("group") != residence["group"]
            or independent(residence)
            and scope.get("wanderer") != residence["player"]
        ):
            raise ValueError(
                "This territory needs the living player in its own Clan. Other residences need their matching map."
            )
        if npc:
            from wilder_worlds_core.patrol_dispatch import preview

            preview(game, self.host.owner, cats, "date")
        elif not cats or cats[0] is not player:
            raise ValueError("The outing must include the current player first.")
        if focal.moons < (1 if category == "lifegen" else 14) or not self.present(
            focal, focal, residence
        ):
            raise ValueError("The player is unavailable for this outing.")
        if residence["kind"] == "outside" and site.get("region"):
            place = location(focal)
            if not place or site["region"] != place[0]:
                raise ValueError("Travel to this region before arranging an outing there.")
        slots = self.slots()
        if not isinstance(slots, list) or any(
            not isinstance(value, str) or value not in ("1", "2", "3", "4")
            for value in slots
        ):
            raise ValueError("Weekly patrol activity records need review.")
        if not npc and ("2" if category == "lifegen" else "4") in slots:
            raise ValueError("This outing opportunity has already been used this week.")
        if category == "lifegen":
            if len(cats) != 1:
                raise ValueError("A personal outing uses the player alone.")
        else:
            if residence["kind"] in ("outside", "realm") and len(cats) != 2:
                raise ValueError("Choose one partner for a date in this residence.")
            if not 2 <= len(cats) <= 3:
                raise ValueError("Choose one or two partners for this date.")
            for partner in cats[1:]:
                if partner.ID in {
                    str(value) for value in game.dated_cats
                } or not dateable(partner, focal, residence, site=site):
                    raise ValueError(
                        "A selected date partner is unavailable or ineligible."
                    )
        clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
        neighbor = None
        if site["category"] == "border" and site.get("kind") == "clan":
            neighbor = groups(clan).get(site["neighbor"])
            if neighbor is None or site["neighbor"] == residence["group"]:
                raise ValueError("The selected neighboring Clan identity needs review.")
        context = dict(
            site=deepcopy(site),
            kind=kind,
            category=category,
            cat_ids=tuple(cat.ID for cat in cats),
            neighbor=neighbor,
            frame=self.host.frame(),
            revision=state["revision"],
            tick=clock.tick,
            player_ref=player,
            focal_ref=focal,
            npc_dispatch=npc,
            residence=residence,
            residence_scope=deepcopy(scope),
        )
        if category == "lifegen" and residence["kind"] == "foreign":
            biome = site.get("biome")
            context["biome"] = (
                biome
                if biome and biome != "unknown"
                else state.get("ecology", {}).get("biome")
            )
        if category == "lifegen" and (
            residence["group_type"] == "starclan" or site["category"] == "realm_watch"
        ):
            context["former_clan"] = former_clan(game, player)
        if site["category"] == "realm_watch":
            former = context.get("former_clan")
            if former is None or former[0] != site.get("realm_contact"):
                raise ValueError("The outing needs its recorded former Clan.")
            context["watch"] = watch_plan(
                game, self.host.owner.all_cats, player, former[0], site_id=site["id"]
            )
            if context["watch"] is None:
                raise ValueError("The outing needs an available living contact.")
        if site["category"] == "realm_guidance":
            context["moonplace_visitors"] = ghost_visitors(
                self.host.owner, game, player
            )
            if not context["moonplace_visitors"]:
                raise ValueError(
                    "The Moonplace outing needs a recorded visitor this week."
                )
        return context

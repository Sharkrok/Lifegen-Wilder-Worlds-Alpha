from wilder_worlds_core.clan_foundation import calendar_moon
from wilder_worlds_core.record_copy import copy_records as deepcopy
from wilder_worlds_core.record_copy import copy_json_record
import json
import marshal
import pickle

from wilder_worlds_core.services import rank
from wilder_worlds_core import read_queries
from .territory_records import prepare, validate
from .geography import build as geography
from .patrol_expeditions import COMMISSION_REQUESTS
from integration.quarter_moon.clock import Calendar


KEY = "brook_pois"
COMMISSION_CHANCE = 4
COMMISSION_FAMILIES = tuple(COMMISSION_REQUESTS)


def fingerprint(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


class TerritoryHost:
    def __init__(self, owner, game, *, saved_flag):
        if (
            not isinstance(saved_flag, tuple)
            or len(saved_flag) != 2
            or not all(callable(f) for f in saved_flag)
        ):
            raise ValueError(
                "Territory host needs explicit saved-flag get/set adapters"
            )
        self.owner, self.game = owner, game
        self.get_saved, self.set_saved = saved_flag
        self._publishing = False
        self._read_snapshot = None

    def cats(self):
        cats = list(self.owner.all_cats_list)
        seen = set()
        for cat in cats:
            if (
                not isinstance(cat.ID, str)
                or not cat.ID
                or cat.ID in seen
                or self.owner.all_cats.get(cat.ID) is not cat
            ):
                raise ValueError(
                    "Territory requires consistent registered cat identities"
                )
            seen.add(cat.ID)
        return cats

    def frame(self):
        clan = self.game.clan
        return (
            clan,
            clan.name,
            clan.age,
            deepcopy(getattr(clan, "_ww_weekly_clock", None)),
        )

    def read(self):
        return read_queries.derived(
            self.game, ("territory", id(self)), self._read_inputs, self._read
        )

    def _read_inputs(self):
        clan = self.game.clan
        records = []
        for cat in self.cats():
            beginning = cat.history.beginning
            if beginning is not None and not isinstance(beginning, dict):
                raise ValueError("Native history beginning needs review")
            records.append(
                (cat.ID, id(cat), None if beginning is None else beginning.get(KEY))
            )
        return (
            str(clan.name),
            str(clan.biome),
            clan.age,
            getattr(clan, "_ww_weekly_clock", None),
            [(str(cat.group_ID), str(cat.name)) for cat in clan.all_other_clans],
            records,
        )

    def _read(self):
        clan = self.game.clan
        records = []
        for cat in self.cats():
            beginning = cat.history.beginning
            if beginning is not None and not isinstance(beginning, dict):
                raise ValueError("Native history beginning needs review")
            if beginning is not None and KEY in beginning:
                value = beginning[KEY]
                if not isinstance(value, dict):
                    raise ValueError("Saved territory record needs review")
                records.append(value)
        clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
        groups = [("1", str(clan.name))] + [
            (str(c.group_ID), str(c.name)) for c in clan.all_other_clans
        ]
        # Automatic crews run synchronously. Published maps are replaced as a
        # unit. Reuse the validated bytes only while every holder still has
        # that exact record, and recheck the full contents before publication.
        batch = read_queries.patrol_batch()
        key = ("published", self)
        frame = (id(clan), str(clan.name), str(clan.biome), clan.age, clock.week, groups)
        if batch is not None and not self._publishing:
            cached = batch.get(key)
            if (cached and cached[0] == frame and len(cached[1]) == len(records)
                    and all(a is b for a, b in zip(cached[1], records))):
                return pickle.loads(cached[2])

        # Compare every replica, including nested changes at the same revision.
        # These bytes are only compared in memory, never loaded or saved.
        signature = marshal.dumps(
            (str(clan.name), str(clan.biome), clan.age, clock.week, groups, records)
        )
        previous = self._read_snapshot
        if previous is not None and previous[0] is clan and previous[1] == signature:
            if batch is not None:
                batch[key] = frame, records, previous[2]
            return pickle.loads(previous[2])
        state = prepare(
            str(clan.name), str(clan.biome), clan.age, records, week=clock.week
        )
        borders = geography(str(clan.name), groups, state.get("borders"))
        state["borders"] = borders
        active = set()
        for route in borders["groups"]["1"]["routes"]:
            key = "border_" + (route["neighbor"] or route["kind"])
            active.add(key)
            label = (
                borders["groups"][route["neighbor"]]["name"]
                if route["neighbor"]
                else "outer territory"
                if route["kind"] == "outer"
                else "inner passage"
            )
            name = route["direction"] + " border - " + label
            if key not in state["sites"]:
                state["sites"][key] = dict(
                    id=key,
                    name=name,
                    category="border",
                    art=None,
                    biome=str(clan.biome).lower(),
                    discovered=True,
                    available=True,
                    found_moon=clan.age,
                    source="established Clan border",
                    visits=[],
                )
            state["sites"][key].update(route)
            state["sites"][key].update(name=name, available=True)
        for key, site in state["sites"].items():
            if site["category"] == "border" and key not in active:
                site["available"] = False
        validate(state)
        self._read_snapshot = (clan, signature, pickle.dumps(state, protocol=5))
        if batch is not None:
            batch[("published", self)] = frame, records, self._read_snapshot[2]
        return state

    def same_frame(self, frame):
        now = self.frame()
        return now[0] is frame[0] and now[1:] == frame[1:]

    def holders(self):
        cats = self.cats()
        clan = self.game.clan
        values = [clan.your_cat, clan.leader]
        values += [
            cat
            for cat in cats
            if cat.status.alive_in_player_clan and rank(cat) == "medicine cat"
        ]
        result = {}
        for cat in values:
            if cat is None:
                continue
            if self.owner.all_cats.get(cat.ID) is not cat:
                raise ValueError("A territory save holder is no longer registered")
            result[cat.ID] = cat
        if not result:
            raise ValueError("No native territory save holder is available")
        return list(result.values())

    def commit(self, expected, proposed):

        if self._publishing:
            raise ValueError("Territory publication is already active")
        frame = self.frame()
        current = self.read()
        reviewed = fingerprint(expected)
        if fingerprint(current) != reviewed:
            raise ValueError("Territory changed; reopen the current map")
        clock = Calendar.load(
            self.game.clan.age, getattr(self.game.clan, "_ww_weekly_clock", None)
        )
        proposed = copy_json_record(validate(proposed, current_tick=clock.tick))
        from .patrol_receipts import preserve as preserve_patrols

        preserve_patrols(current, proposed)
        if proposed["clan"] != current["clan"]:
            raise ValueError("Territory proposal belongs to another Clan")
        if not current["sites"].keys() <= proposed["sites"].keys():
            raise ValueError("Territory proposals cannot erase saved locations")
        if proposed.get("borders") != current["borders"]:
            raise ValueError("Territory proposal changes the reviewed geography")
        known = {
            "version",
            "clan",
            "revision",
            "sites",
            "used",
            "journal",
            "primary_sacred",
            "borders",
            "last_scout",
            "processed_moon",
            "used_weeks",
            "patrols",
        }
        for key in current.keys() - known:
            if key not in proposed or fingerprint(current[key]) != fingerprint(
                proposed[key]
            ):
                raise ValueError("Territory proposal changes an unknown saved field")
        site_fields = {
            "id",
            "name",
            "category",
            "art",
            "biome",
            "discovered",
            "available",
            "found_moon",
            "source",
            "visits",
            "quest",
            "realm",
            "kind",
            "neighbor",
            "direction",
        }
        for identifier, site in current["sites"].items():
            for key in site.keys() - site_fields:
                target = proposed["sites"][identifier]
                if key not in target or fingerprint(site[key]) != fingerprint(
                    target[key]
                ):
                    raise ValueError("Territory proposal changes unknown location data")

        # The current map already includes the default locations. It cannot
        # lose any here, so only the discovery dates still need checking.
        if any(
            site.get("found_moon") is not None and site["found_moon"] > clock.moon
            for site in proposed["sites"].values()
        ):
            raise ValueError("Territory discovery is ahead of the saved world")
        proposed["revision"] = current["revision"] + 1
        # Each holder needs a separate map. Encode the patrol history once
        # and unpack a fresh copy for each of them.
        packed = pickle.dumps(proposed, protocol=5)
        holders = self.holders()
        originals, updates = [], []
        for cat in holders:
            history = cat.history
            original = history.beginning
            if original is not None and not isinstance(original, dict):
                raise ValueError("Territory holder history needs review")
            update = dict(original) if original is not None else {}
            prior = update.get(KEY)
            if prior is not None and not isinstance(prior, dict):
                raise ValueError("Territory holder record needs review")
            if prior is not None and prior.get("clan") != current["clan"]:
                archive = update.get("brook_pois_archived", [])
                if not isinstance(archive, list):
                    raise ValueError("Archived territory records need review")
                archive = list(archive)
                update["brook_pois_archived"] = archive
                if prior not in archive:
                    archive.append(deepcopy(prior))
            update[KEY] = pickle.loads(packed)
            originals.append((history, original))
            updates.append((history, update))
        saved = self.get_saved()
        self._publishing = True
        try:
            if not self.same_frame(frame) or fingerprint(self.read()) != reviewed:
                raise ValueError(
                    "The active world changed before territory publication"
                )
            for history, update in updates:
                history.beginning = update
            from wilder_worlds_core.resource_reads import home_sites

            sites = home_sites()
            if sites is not None:
                sites.clear()
            self.set_saved(False)
            if not self.same_frame(frame):
                raise ValueError(
                    "The active world changed during territory publication"
                )
        except BaseException:
            for history, original in originals:
                history.beginning = original
            self.set_saved(saved)
            raise
        finally:
            self._publishing = False
        return proposed


def register(core, *, owner, game):

    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from .herbs import habitat_herbs
    from scripts.clan_resources.herb.herb_supply import HerbSupply
    from scripts.clan_resources.freshkill import FreshkillPile
    from scripts.cat.status import Status
    from .residence_resources import install as install_resources

    install_resources(
        HerbSupply,
        FreshkillPile,
        Status,
        game,
        saved_flag=(
            lambda: switch_get_value(Switch.saved_clan),
            lambda value: switch_set_value(Switch.saved_clan, value),
        ),
    )
    from .residence_resources import medical_scope

    game._ww_medical_resource_scope = lambda patient: medical_scope(game, patient)
    from .residence_herbs import install as install_herb_care
    from integration.quarter_moon import resources as weekly_resources
    from .residence_resources import install_weekly

    install_weekly(weekly_resources, owner)
    host = TerritoryHost(
        owner,
        game,
        saved_flag=(
            lambda: switch_get_value(Switch.saved_clan),
            lambda value: switch_set_value(Switch.saved_clan, value),
        ),
    )
    from .residence import read as read_residence

    core.provide(
        "beyond-the-borders",
        "beyond-the-borders.residence-read",
        lambda: read_residence(owner, game),
    )
    from .residence_maps import ResidenceMaps

    residence_maps = ResidenceMaps(host)
    core.provide(
        "beyond-the-borders", "beyond-the-borders.territory-read", residence_maps.read
    )
    from .joining_routes import choose as joining_location

    core.provide(
        "beyond-the-borders",
        "beyond-the-borders.joining-location",
        lambda leader, task: joining_location(residence_maps, game, leader, task),
    )
    from .territory_overview import build as territory_overview

    core.provide(
        "beyond-the-borders",
        "beyond-the-borders.territory-overview",
        lambda: territory_overview(game.clan, host.read(), read_residence(owner, game)),
    )
    game._ww_ensure_residence_ecology = residence_maps.ensure_ecology
    install_herb_care(HerbSupply, game=game, maps=residence_maps, cats=owner)
    core.provide(
        "beyond-the-borders",
        "beyond-the-borders.residence-map-read",
        residence_maps.read,
    )
    from .residence_harvest import sites as herb_sites

    core.provide(
        "beyond-the-borders",
        "beyond-the-borders.herb-sites",
        lambda collector, base: herb_sites(
            residence_maps, owner, game, collector, base
        ),
    )
    core.provide(
        "beyond-the-borders",
        "beyond-the-borders.residence-map-commit",
        residence_maps.commit,
    )
    core.provide(
        "beyond-the-borders",
        "beyond-the-borders.territory-commit",
        residence_maps.commit,
    )
    core.provide(
        "beyond-the-borders", "beyond-the-borders.habitat-herbs", habitat_herbs
    )
    import random
    from scripts.event_class import Single_Event
    from .territory_actions import TerritoryActions
    from .territory_details import read as location_details
    from scripts.clan_resources.herb.herb import HERBS
    from wilder_worlds_core.herb_habitats import rarity

    actions = TerritoryActions(
        host,
        rng=random,
        event_factory=Single_Event,
        describe=lambda state, site: location_details(owner, game, state, site),
        herb_pool=lambda site: [
            herb
            for herb in habitat_herbs(site, HERBS)
            if rarity(HERBS[herb], site["biome"], game.clan.current_season) > 0
        ],
    )
    from .residence_actions import ResidenceActions

    residence_actions = ResidenceActions(actions, residence_maps)
    core.provide(
        "beyond-the-borders",
        "beyond-the-borders.territory-available",
        residence_actions.available,
    )
    core.provide(
        "beyond-the-borders",
        "beyond-the-borders.territory-action",
        residence_actions.perform,
    )
    core.provide(
        "beyond-the-borders",
        "beyond-the-borders.territory-action-available",
        residence_actions.available_action,
    )
    from .patrol_locations import PatrolRoutes
    from .residence_maps import ResidenceRouteHost

    route_host = ResidenceRouteHost(residence_maps)
    routes = PatrolRoutes(
        route_host,
        residence_actions.available,
        residence=lambda: read_residence(owner, game),
    )
    from .leader_reports import Reports

    Reports(owner, game, routes).register()
    from wilder_worlds_core.services import register_optional_callbacks
    from .medicine_routes import gathering_locations
    from .territory_ui import open_from_hub
    from .flood_routes import report as river_report
    from scripts.clan_package.settings import get_clan_setting

    register_optional_callbacks(
        game,
        {
            "native.territory.open_map": open_from_hub,
            "weather.river_report": lambda value, group: river_report(
                game, value, group, residence_maps.read,
                enabled=get_clan_setting("disasters"),
            ),
            "medicine.herb.routes": lambda herb, info: gathering_locations(
                routes, herb, info
            ),
            "native.family.border-site": lambda neighbor: next(
                ({"id": site["id"], "name": site["name"]}
                 for site in routes.read()["sites"].values()
                 if site.get("category") == "border" and site.get("available")
                 and site.get("kind") == ("clan" if neighbor else "outer")
                 and site.get("neighbor") == neighbor), None
            ),
        },
    )
    core.provide("beyond-the-borders", "beyond-the-borders.patrol-read", host.read)
    core.provide("beyond-the-borders", "beyond-the-borders.team-read", routes.read)
    core.provide("beyond-the-borders", "beyond-the-borders.patrol-sites", routes.sites)
    core.provide(
        "beyond-the-borders", "beyond-the-borders.patrol-prepare", routes.prepare
    )
    from .personal_routes import PersonalRoutes

    personal = PersonalRoutes(route_host, lambda: switch_get_value(Switch.patrolled))
    core.provide(
        "beyond-the-borders", "beyond-the-borders.personal-prepare", personal.prepare
    )
    core.provide(
        "beyond-the-borders", "beyond-the-borders.personal-read", personal.host.read
    )
    core.provide(
        "beyond-the-borders", "beyond-the-borders.personal-sites", personal.sites
    )
    from .patrol_execution import PatrolExecution
    from .patrol_expeditions import gathering_reports, source_report
    from integration.core_features.patrol_results import native_text

    def summarize(patrol, path, result):
        if not isinstance(result, tuple) or len(result) != 4:
            raise ValueError("Native patrol result shape needs review")
        narrative, effects, relationships, _art = result
        if not isinstance(narrative, str) or not isinstance(effects, str):
            raise ValueError("Native patrol result text needs review")
        lines = []
        if isinstance(relationships, dict):
            for actor, value in relationships.items():
                if not isinstance(value, str):
                    raise ValueError("Native patrol relationship result needs review")
                name = str(actor.name) if hasattr(actor, "name") else str(actor)
                lines.append(name + ": " + native_text(value))
        elif relationships != []:
            raise ValueError("Native patrol relationship result shape needs review")
        context = patrol._ww_territory_route
        report = source_report(
            patrol.patrol_event.patrol_id,
            context["kind"],
            path,
            context["site"].get("neighbor"),
        )
        return dict(
            narrative=native_text(narrative),
            effects=native_text(effects),
            relationships="\n".join(lines),
            success=None
            if path == "decline"
            else getattr(patrol, "_ww_patrol_success", None),
            journal=getattr(patrol, "_ww_patrol_record", None),
            expedition_report=report if narrative.strip() else None,
        )

    def outcome_host(context):
        if context.get("residence_scope") is not None:
            bound = residence_maps.bind()
            if bound.read().get("residence_scope") != context.get("residence_scope"):
                raise ValueError("The outing residence map changed before its outcome.")
            return bound
        return host

    execution = PatrolExecution(
        host,
        summarize,
        host_for=outcome_host,
        pending_states=lambda: residence_maps.ledger()["maps"].values(),
    )

    def expedition_gathering_reports(groups, clock):
        snapshots = {"1": host.read()} if "1" in groups else {}
        if groups - {"1"}:
            world = str(game.clan.name)
            for state in residence_maps.ledger()["maps"].values():
                scope = state["residence_scope"]
                if (
                    scope["kind"] == "foreign"
                    and scope["world"] == world
                    and scope["group"] in groups
                ):
                    snapshots[scope["group"]] = state
        return {
            group: gathering_reports(state, clock) for group, state in snapshots.items()
        }

    def commission_shared_border(group, meeting, delegates, rng):
        from wilder_worlds_core import clan_relations, clan_wars
        from .patrol_receipts import commission

        residence = read_residence(owner, game)
        if residence["kind"] not in ("home", "foreign") or residence["group"] != group:
            return None
        clan = game.clan
        clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
        with execution.saving():
            bound = residence_maps.bind()
            state = bound.read()
            records = state.get("patrols", {}).get("records", {})
            if any(row.get("meeting") == meeting for row in records.values()):
                return None
            recent = {
                row["site"]
                for row in records.values()
                if row["kind"] == "gathering" and clock.moon - row["moon"] < 3
            }
            sites = []
            for site in state["sites"].values():
                neighbor = site.get("neighbor")
                if (
                    site["id"] not in recent
                    and neighbor in delegates
                    and neighbor != group
                    and site["category"] == "border"
                    and site.get("kind") == "clan"
                    and site["discovered"]
                    and site["available"]
                    and clan_relations.score(clan, group, neighbor) >= 6
                    and not clan_wars.at_war_with(clan, group, neighbor)
                ):
                    sites.append(site)
            if not sites or rng.randrange(COMMISSION_CHANCE):
                return None
            site = rng.choice(sites)
            family = rng.choice(COMMISSION_FAMILIES)
            speaker, listener = delegates[site["neighbor"]]
            request, action = COMMISSION_REQUESTS[family]
            request = f"{speaker['name']} turns to {listener['name']}. “{request}”"
            text = (
                f"{request} To {action}, pick your team and open Expeditions "
                f"under Patrols. Choose {site['name']} in moon "
                f"{calendar_moon(clan, clock.moon + 1)}."
            )
            ids = [speaker["id"], listener["id"]]
            proposed, key = commission(
                state,
                site=site["id"],
                neighbor=site["neighbor"],
                meeting=meeting,
                cats=ids,
                narrative=request,
                clock=clock,
                family=family,
            )
            bound.commit(state, proposed)
            return dict(
                group=site["neighbor"],
                key="expedition-commission|" + group + "|" + key,
                text=text,
                ids=ids,
                moon=clock.moon,
            )

    core.provide(
        "beyond-the-borders", "beyond-the-borders.patrol-execute", execution.run
    )
    core.provide(
        "beyond-the-borders",
        "beyond-the-borders.expedition-depart",
        execution.depart_expedition,
    )
    core.provide(
        "beyond-the-borders",
        "beyond-the-borders.expedition-gathering-reports",
        expedition_gathering_reports,
    )
    core.provide(
        "beyond-the-borders",
        "beyond-the-borders.gathering-commission",
        commission_shared_border,
    )
    core.provide(
        "beyond-the-borders", "beyond-the-borders.patrol-flush", execution.flush
    )
    core.provide(
        "beyond-the-borders", "beyond-the-borders.patrol-saving", execution.saving
    )

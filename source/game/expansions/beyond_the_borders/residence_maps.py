from wilder_worlds_core.record_copy import copy_json_record as deepcopy
from wilder_worlds_core.record_copy import copy_records
import json
import pickle

from integration.quarter_moon.clock import Calendar
from .moonplace_guidance import GHOST_SITE, ghost_visitors
from .realm_outings import (
    DARK_FOREST_ELDER_PREFIX,
    REALM_BORDERS,
    WATCH_PREFIXES,
    border_contact,
    border_event,
    former_clan,
    watch_plan,
)
from .residence import independent, meeting_clans, read as residence
from .territory_records import validate
from .territory_native import fingerprint
from .patrol_receipts import preserve


KEY = "ww_residence_maps"

# A location belongs to the surrounding region; the map itself remains owned
# by the cat's actual residence. Routes use the existing weekly outing system.
OUTSIDE_REGIONS = (
    ("City", "camp6", (
        ("city_alleyway", "Old Quarter alleyways", "refuge", "Narrow passages between old brick buildings have sheltered corners and plenty of mouse trails.", "Unfamiliar cats sometimes guard the entrances."),
        ("city_market", "Market district", "landmark", "Twoleg stalls leave crumbs and scattered feathers after the crowds have gone.", "Busy footsteps and dogs make the market dangerous during daylight."),
        ("city_restaurant", "Restaurant row", "landmark", "Food scents drift from the back doors and draw small animals to the rubbish bins.", "Stay away from swinging doors and hot waste."),
        ("city_mall", "Abandoned shopping mall", "refuge", "Empty shop fronts and sheltered service corridors offer shade and places to hide.", "Broken glass and unstable debris litter the entrances."),
        ("city_railway", "Railway district", "landmark", "Gravel banks and overgrown sidings offer hunting ground beside abandoned buildings.", "Active tracks and passing monsters are dangerous."),
        ("city_rooftops", "Rooftop district", "scenic", "Low adjoining roofs offer a view of the streets and the birds nesting on nearby ledges.", "Steep drops and loose tiles are dangerous."),
        ("city_park", "Riverside park", "scenic", "Trees and scrub edge the Twoleg paths. Birds feed in the open grass beside the river.", "Dogs roam the paths when the park is busy."),
        ("city_warehouse", "Warehouse district", "refuge", "Loading yards and forgotten storage sheds provide quiet hiding places after dark.", "Heavy doors and moving monsters can block an escape."),
    )),
    ("Twolegplace", "camp6", (
        ("twoleg_backyards", "Backyard gardens", "scenic", "Hedges connect a string of familiar gardens where house mice and birds feed.", "Some gardens belong to territorial cats or dogs."),
        ("twoleg_park", "Play park", "scenic", "Mown grass, bushes and climbing frames stand near a row of Twoleg dens.", "Young Twolegs and their dogs are often here during daylight."),
        ("twoleg_hideaway", "Garden hideaway", "refuge", "A sheltered gap beneath a shed offers a quiet place for a cat to rest.", "Twolegs occasionally disturb the shed."),
    )),
    ("Carrionplace", "camp6", (
        ("carrion_shipping", "Shipping lot", "landmark", "Crates and containers break up the open ground, where mice shelter beneath pallets.", "Moving machinery and shifting cargo are dangerous."),
        ("carrion_trash", "Trash heap", "landmark", "Rats and insects shelter among the refuse, and the air carries the smell of old food.", "Sharp scraps and contaminated food can cause injury or illness."),
        ("carrion_wreckage", "Wreckage", "refuge", "Overgrown piles of rusting metal provide narrow hollows and hidden routes.", "Unstable wreckage and jagged metal require careful footing."),
    )),
    ("Farm", "camp7", (
        ("farm_pasture", "Pasture", "scenic", "Tall grass and field edges provide cover for voles and small birds.", "Livestock may startle and there is little cover in the middle of a field."),
        ("farm_hayloft", "Hayloft", "refuge", "Dry hay and rafters make a warm shelter where barn mice are plentiful.", "The loft has high drops and shifting bales."),
        ("farm_shelter", "Derelict shelter", "refuge", "An unused outbuilding gives cats shelter and access to the nearby fields.", "Loose boards and occasional visits from farm dogs require care."),
    )),
)


class ResidenceMaps:
    def __init__(self, home):
        self.home = home
        self._publishing = False

    def scope(self):
        row = residence(self.home.owner, self.home.game)
        return dict(
            version=1,
            world=str(self.home.game.clan.name),
            kind=row["kind"],
            group=row["group"],
            group_type=row["group_type"],
            wanderer=row["player"] if row["group"] is None else None,
        )

    @staticmethod
    def identity(scope):
        return json.dumps(scope, sort_keys=True, separators=(",", ":"))

    def ledger(self):
        clock = Calendar.load(
            self.home.game.clan.age,
            getattr(self.home.game.clan, "_ww_weekly_clock", None),
        )
        values = []
        for cat in self.home.cats():
            beginning = cat.history.beginning
            if beginning is not None and not isinstance(beginning, dict):
                raise ValueError("Residence map holder history needs review.")
            if beginning is None or KEY not in beginning:
                continue
            value = beginning[KEY]
            if (
                not isinstance(value, dict)
                or type(value.get("version")) is not int
                or value["version"] != 1
                or type(value.get("revision")) is not int
                or value["revision"] < 0
                or not isinstance(value.get("maps"), dict)
            ):
                raise ValueError("Saved residence map ledger needs review.")
            values.append(value)
        signature = pickle.dumps((clock.tick, values), protocol=5)
        previous = getattr(self, "_ledger_snapshot", None)
        if (
            previous is not None
            and previous[0] is self.home.game.clan
            and previous[1] == signature
        ):
            return deepcopy(previous[2])
        for value in values:
            for key, state in value["maps"].items():
                validate(state, current_tick=clock.tick)
                from .residence_ecology import review as review_ecology

                review_ecology(state)
                scope = state.get("residence_scope")
                if (
                    not isinstance(scope, dict)
                    or type(scope.get("version")) is not int
                    or scope["version"] != 1
                    or scope.get("kind") not in ("foreign", "outside", "realm")
                    or key != self.identity(scope)
                    or state["clan"] != key
                ):
                    raise ValueError("Saved residence map identity needs review.")
            fingerprint(value)
        if not values:
            return dict(version=1, revision=0, maps={})
        latest = max(value["revision"] for value in values)
        candidates = [value for value in values if value["revision"] == latest]
        if len({fingerprint(value) for value in candidates}) != 1:
            raise ValueError("Conflicting residence map replicas need review.")
        result = copy_records(candidates[0])
        self._ledger_snapshot = (self.home.game.clan, signature, deepcopy(result))
        return result

    def read(self, subject=None):
        if subject is None or subject is self.home.game.clan.your_cat:
            return self._read(self.scope())
        if self.home.owner.all_cats.get(str(subject.ID)) is not subject:
            raise ValueError("The territory subject is not registered in this world.")
        from wilder_worlds_core.hearing_jurisdiction import current_group

        group = current_group(subject, self.home.game.clan)
        if group == "1":
            return self.home.read()
        if group is None:
            raise ValueError("No recorded Clan territory belongs to this subject.")
        return self._read(
            dict(
                version=1,
                world=str(self.home.game.clan.name),
                kind="foreign",
                group=group,
                group_type="other_clan",
                wanderer=None,
            )
        )

    def ensure_ecology(self):

        from scripts.game_structure import constants
        from .residence_ecology import propose
        from .residence_feeding import groups

        if self._publishing:
            raise ValueError("Residence ecology publication is already active.")
        expected = self.ledger()
        ledger = deepcopy(expected)
        frame = self.home.frame()
        game = self.home.game
        player = game.clan.your_cat
        supported = {
            name
            for name, row in constants.CONFIG["clan_resources"]["herbs"].items()
            if isinstance(row, dict) and game.clan.current_season.casefold() in row
        }
        scopes = {}
        for context, residents in groups(self.home.owner, game):
            if context["category"] in ("clangen", "journey"):
                continue
            row = context["residence"]
            scope = dict(
                version=1,
                world=str(game.clan.name),
                kind=row["kind"],
                group=row["group"],
                group_type=row["group_type"],
                wanderer=row.get("player") if row["group"] is None else None,
            )
            scopes[self.identity(scope)] = scope

        for native in game.clan.all_other_clans:
            if game.used_group_IDs.get(str(native.group_ID)) != "other_clan":
                raise ValueError("Generated terrain needs an actual neighboring Clan.")
            scope = dict(
                version=1,
                world=str(game.clan.name),
                kind="foreign",
                group=str(native.group_ID),
                group_type="other_clan",
                wanderer=None,
            )
            scopes[self.identity(scope)] = scope
        for identity, scope in sorted(scopes.items()):
            original = self._read(scope)
            proposed = propose(original, supported)
            if proposed != original:
                proposed["revision"] = original["revision"] + 1
                ledger["maps"][identity] = proposed
        if ledger == expected:
            return ledger
        ledger["revision"] += 1
        updates = []
        for cat in self.home.holders():
            original = cat.history.beginning
            value = dict(original) if original is not None else {}
            value[KEY] = deepcopy(ledger)
            updates.append((cat.history, original, value))
        saved = self.home.get_saved()
        self._publishing = True
        try:
            if (
                not self.home.same_frame(frame)
                or game.clan.your_cat is not player
                or self.ledger() != expected
            ):
                raise ValueError("World changed before ecology publication.")
            for history, original, value in updates:
                history.beginning = value
            self.home.set_saved(False)
            if not self.home.same_frame(frame) or game.clan.your_cat is not player:
                raise ValueError("World changed during ecology publication.")
        except BaseException:
            for history, original, value in updates:
                history.beginning = original
            self.home.set_saved(saved)
            raise
        finally:
            self._publishing = False
        return deepcopy(ledger)

    def _read(self, scope):
        if scope["world"] != str(self.home.game.clan.name):
            raise ValueError("The residence map belongs to another world.")
        if scope["kind"] == "home":
            return self.home.read()
        key = self.identity(scope)
        state = self.ledger()["maps"].get(key)
        if state is None:
            state = dict(
                version=1,
                clan=key,
                revision=0,
                residence_scope=scope,
                sites={},
                used={},
                journal=[],
                primary_sacred=None,
            )
        else:
            state = copy_records(state)
        clock = Calendar.load(
            self.home.game.clan.age,
            getattr(self.home.game.clan, "_ww_weekly_clock", None),
        )
        labels = {
            "household": "Household surroundings",
            "rogue_group": "Rogue group surroundings",
            "loner_group": "Loner group surroundings",
            "": "Current surroundings",
            "starclan": "StarClan",
            "dark_forest": "Dark Forest",
            "unknown_residence": "Unknown residence",
        }
        if scope["kind"] == "foreign":
            native = next(
                clan
                for clan in self.home.game.clan.all_other_clans
                if str(clan.group_ID) == scope["group"]
            )
            name = str(native.name)
            if not name.endswith("Clan"):
                name += "Clan"
            label, category = name + " camp paths", "camp"
            biome = str(getattr(native, "biome", None) or "unknown").lower()
        else:
            label = labels[scope["group_type"]]
            category = "realm" if scope["kind"] == "realm" else "outside"
            biome = "afterlife" if scope["kind"] == "realm" else "unknown"

        def add(identifier, name, category, *, site_biome=None, **extra):
            if identifier not in state["sites"]:
                state["sites"][identifier] = dict(
                    id=identifier,
                    name=name,
                    category=category,
                    art=None,
                    biome=site_biome or biome,
                    discovered=True,
                    available=True,
                    found_moon=clock.moon,
                    found_week=clock.week,
                    source="current native residence",
                    visits=[],
                    **extra,
                )

        add("residence", label, category)
        if scope["kind"] == "outside":
            from wilder_worlds_core.outsider_regions import REGIONS

            for region, habitat, locations in OUTSIDE_REGIONS:
                if region not in REGIONS[scope["group_type"]]:
                    continue
                for identifier, name, kind, description, danger in locations:
                    add(identifier, name, kind, site_biome="plains", region=region,
                        habitat_camp=habitat, description=description, terrain=[danger])
            game = self.home.game
            player = game.clan.your_cat
            active = set()
            if player.status.group_ID == scope["group"] and str(player.status.group) == scope["group_type"] and not player.dead:
                current = residence(self.home.owner, game)
                from wilder_worlds_core.clan_relations import groups

                for group in meeting_clans(current, player):
                    clan = groups(game.clan)[group]
                    name = str(getattr(clan, "displayname", None) or clan.name).removesuffix("Clan") + "Clan"
                    active.add(group)
                    add("contact_" + group, name + " border", "clan_contact", contact_clan=group,
                        description="Follow the paths to the Clan scent line and approach cats who patrol the boundary.")
            for site in state["sites"].values():
                if site["category"] == "clan_contact":
                    site["available"] = site["contact_clan"] in active
        if scope["kind"] == "realm" and scope["group_type"] == "starclan":
            game = self.home.game
            guide = game.clan.your_cat
            visitors = (
                ghost_visitors(self.home.owner, game, guide)
                if guide is not None and guide.status.group_ID == scope["group"]
                else ()
            )
            if visitors:
                add(GHOST_SITE, "Visit the Moonpool", "realm_guidance")
            if GHOST_SITE in state["sites"]:
                state["sites"][GHOST_SITE]["available"] = bool(visitors)
                if state["sites"][GHOST_SITE]["name"] == "Visit the Moonplace":
                    state["sites"][GHOST_SITE]["name"] = "Visit the Moonpool"
        if scope["kind"] == "realm" and scope["group_type"] in WATCH_PREFIXES:
            game = self.home.game
            player = game.clan.your_cat
            target = (
                former_clan(game, player)
                if player is not None
                and player.dead
                and (player.status.group_ID == scope["group"])
                else None
            )
            active = set()
            if target and watch_plan(game, self.home.owner.all_cats, player, target[0]):
                group, _, name = target
                identifier = WATCH_PREFIXES[scope["group_type"]] + group
                label = (
                    "Look in on " + str(name) + "Clan"
                    if scope["group_type"] == "starclan"
                    else "Visit " + str(name) + "Clan camp"
                )
                add(identifier, label, "realm_watch", realm_contact=group)
                active.add(identifier)
                elder_site = DARK_FOREST_ELDER_PREFIX + group
                if watch_plan(
                    game, self.home.owner.all_cats, player, group, site_id=elder_site
                ):
                    add(
                        elder_site,
                        str(name).removesuffix("Clan") + "Clan elders' den",
                        "realm_watch",
                        realm_contact=group,
                    )
                    active.add(elder_site)
            for identifier, site in state["sites"].items():
                if site["category"] == "realm_watch":
                    site["available"] = identifier in active
        if scope["kind"] == "realm" and scope["group_type"] in REALM_BORDERS:
            game = self.home.game
            player = game.clan.your_cat
            identifier, destination, name = REALM_BORDERS[scope["group_type"]]
            groups = [
                key
                for key, value in game.used_group_IDs.items()
                if value == destination
            ]
            if len(groups) == 1:
                add(identifier, name, "realm_border", realm_contact=groups[0])
            if identifier in state["sites"]:
                site = state["sites"][identifier]
                site["available"] = (
                    len(groups) == 1
                    and site["realm_contact"] == groups[0]
                    and player is not None
                    and player.status.group_ID == scope["group"]
                    and border_event(identifier, str(player.status.rank)) is not None
                    and any(
                        border_contact(cat, identifier, groups[0])
                        for cat in self.home.cats()
                    )
                )
        elif scope["kind"] == "foreign":
            add("training_ground", "Training ground", "training")
            borders = self.home.read()["borders"]
            active = set()
            for route in borders["groups"][scope["group"]]["routes"]:
                identifier = "border_" + (route["neighbor"] or route["kind"])
                active.add(identifier)
                neighbor = route["neighbor"]
                target = (
                    borders["groups"][neighbor]["name"]
                    if neighbor
                    else (
                        "outer territory"
                        if route["kind"] == "outer"
                        else "inner passage"
                    )
                )
                name = route["direction"] + " border - " + target
                add(identifier, name, "border", **route)
                state["sites"][identifier].update(route, name=name, available=True)
            for identifier, site in state["sites"].items():
                if site["category"] == "border" and identifier not in active:
                    site["available"] = False
        elif independent(scope):
            game, owner = self.home.game, self.home.owner
            player = game.clan.your_cat
            active = set()
            if (
                player is not None
                and player.ID == scope["wanderer"]
                and not player.dead
                and not getattr(player, "faded", False)
                and player.status.group_ID is None
            ):
                current = residence(owner, game)
                clans = {"1": getattr(game.clan, "displayname", None) or game.clan.name}
                clans.update(
                    (str(other.group_ID), other.name)
                    for other in game.clan.all_other_clans
                )
                for group in meeting_clans(current, player):
                    name = str(clans[group])
                    if not name.endswith("Clan"):
                        name += "Clan"
                    active.add(group)
                    add(
                        "meeting_" + group,
                        "Paths near " + name,
                        "meeting",
                        meeting_clan=group,
                    )
            for site in state["sites"].values():
                if site["category"] == "meeting":
                    site["available"] = site["meeting_clan"] in active
        return validate(state, current_tick=clock.tick)

    def commit(self, expected, proposed):
        return self._commit(
            expected, proposed, scope=self.scope(), player=self.home.game.clan.your_cat
        )

    def _commit(self, expected, proposed, *, scope, player, bound=False):
        if self._publishing:
            raise ValueError("Residence map publication is already active.")
        if scope["kind"] == "home":
            return self.home.commit(expected, proposed)
        frame = self.home.frame()
        current = self._read(scope)
        if fingerprint(current) != fingerprint(expected):
            raise ValueError("Residence map changed; reopen the current map.")
        clock = Calendar.load(
            self.home.game.clan.age,
            getattr(self.home.game.clan, "_ww_weekly_clock", None),
        )
        proposed = copy_records(validate(proposed, current_tick=clock.tick))
        if (
            proposed["clan"] != current["clan"]
            or proposed.get("residence_scope") != scope
        ):
            raise ValueError("Residence map proposal belongs to another residence.")
        preserve(current, proposed)
        if not current["sites"].keys() <= proposed["sites"].keys():
            raise ValueError("Residence maps cannot erase saved locations.")
        from .residence_ecology import review as review_ecology, resident_known

        review_ecology(proposed)
        revealed = [
            key
            for key, site in current["sites"].items()
            if not site["discovered"] and proposed["sites"][key]["discovered"]
        ]
        scouting = proposed.get("last_scout") != current.get("last_scout")
        if revealed or scouting:
            receipts = [
                (token, row)
                for token, row in proposed.get("used_weeks", {}).items()
                if token not in current.get("used_weeks", {})
                and row.get("action") == "scout"
            ]
            if (
                not scouting
                or current.get("last_scout") == clock.moon
                or proposed.get("last_scout") != clock.moon
                or len(revealed) > 1
                or len(receipts) != 1
            ):
                raise ValueError(
                    "Residence scouting needs one current lunar activity receipt."
                )
            token, receipt = receipts[0]
            from .territory_surveys import receipt_actor, actor_token

            actor_id = receipt_actor(token, receipt)
            actor = self.home.owner.all_cats.get(actor_id)
            if (
                actor is None
                or token
                != (
                    actor_token(clock.tick, actor, receipt["period"])
                    if "period" in receipt
                    else str(clock.tick) + "|" + actor_id
                )
                or actor.dead
                or str(actor.status.group) != scope["group_type"]
                or actor.status.group_ID != scope["group"]
                or scope["group"] is None
                and actor is not player
                or receipt.get("moon") != clock.moon
                or receipt.get("week") != clock.week
                or receipt.get("discovered") != (revealed[0] if revealed else None)
            ):
                raise ValueError(
                    "Residence scouting actor/date/discovery receipt changed."
                )
        for key in current.keys() - {
            "revision",
            "sites",
            "used",
            "used_weeks",
            "journal",
            "patrols",
            "last_scout",
        }:
            if proposed.get(key) != current[key]:
                raise ValueError("Residence map proposal changes retained metadata.")
        for key, site in current["sites"].items():
            target = proposed["sites"][key]
            allowed = {"visits"}
            if key in revealed:
                if (
                    not resident_known(current, site)
                    or target.get("found_moon") != clock.moon
                    or target.get("found_week") != clock.week
                    or target.get("discovery_source") != "territory scouting"
                ):
                    raise ValueError(
                        "Residence discovery needs its generated habitat and current date."
                    )
                allowed |= {
                    "discovered",
                    "found_moon",
                    "found_week",
                    "discovery_source",
                }
            if any(
                target.get(field) != site.get(field)
                for field in set(site) | set(target)
                if field not in allowed
            ):
                raise ValueError(
                    "Residence map proposal changes retained location metadata."
                )
            if target["visits"][: len(site["visits"])] != site["visits"]:
                raise ValueError("Residence map proposal erases saved visits.")
        ledger = self.ledger()
        proposed["revision"] = current["revision"] + 1
        ledger["maps"][self.identity(scope)] = deepcopy(proposed)
        ledger["revision"] += 1
        updates = []
        for cat in self.home.holders():
            original = cat.history.beginning
            value = dict(original) if original is not None else {}
            value[KEY] = deepcopy(ledger)
            updates.append((cat.history, original, value))
        saved = self.home.get_saved()
        self._publishing = True
        try:
            if (
                not self.home.same_frame(frame)
                or self.home.game.clan.your_cat is not player
                or not bound
                and self.scope() != scope
                or fingerprint(self._read(scope)) != fingerprint(expected)
            ):
                raise ValueError("The current residence changed before publication.")
            for history, _, update in updates:
                history.beginning = update
            self.home.set_saved(False)
            if (
                not self.home.same_frame(frame)
                or self.home.game.clan.your_cat is not player
                or not bound
                and self.scope() != scope
            ):
                raise ValueError("The current residence changed during publication.")
        except BaseException:
            for history, original, _ in updates:
                history.beginning = original
            self.home.set_saved(saved)
            raise
        finally:
            self._publishing = False
        return deepcopy(proposed)

    def bind(self):

        scope = self.scope()
        if scope["kind"] == "home":
            return self.home
        return BoundResidenceMap(self, scope, self.home.game.clan.your_cat)


class BoundResidenceMap:
    def __init__(self, maps, scope, player):
        self.maps, self.scope, self.player = maps, deepcopy(scope), player
        self.game, self.owner = maps.home.game, maps.home.owner
        self.origin_frame = maps.home.frame()

    def frame(self):
        return self.maps.home.frame()

    def same_frame(self, frame):
        return (
            self.maps.home.same_frame(frame)
            and self.maps.home.same_frame(self.origin_frame)
            and self.game.clan.your_cat is self.player
            and self.owner.all_cats.get(self.player.ID) is self.player
        )

    def read(self):
        if not self.same_frame(self.origin_frame):
            raise ValueError(
                "The outing world or player changed before its receipt was saved."
            )
        return self.maps._read(self.scope)

    def commit(self, expected, proposed):
        if not self.same_frame(self.origin_frame):
            raise ValueError(
                "The outing world or player changed before its receipt was saved."
            )
        return self.maps._commit(
            expected, proposed, scope=self.scope, player=self.player, bound=True
        )


class ResidenceRouteHost:
    def __init__(self, maps):
        self.maps = maps
        self.game, self.owner = maps.home.game, maps.home.owner

    def read(self):
        return self.maps.read()

    def frame(self):
        return self.maps.home.frame()

    def same_frame(self, frame):
        return self.maps.home.same_frame(frame)

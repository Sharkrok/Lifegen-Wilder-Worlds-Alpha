from functools import wraps

from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .services import optional_callback
from . import river_events


REQUIREMENTS = {}
for _kind, _ids in {
    "river": (
        "gen_death_drown_any1",
        "gen_death_war_multi1",
        "gen_death_river_multiriver2",
        "gen_death_drown_multi2",
        "gen_death_drown_multi2_murder",
        "gen_death_prankgonewrong_any1",
        "multi_injury_multiwaterinthelungs1",
        "multi_misc_any_adultsavingkitapprentice1",
    ),
    "stream": ("gen_death_murder_multikit1",),
    "ice": (
        "gen_death_murder_leafbareice1",
        "gen_death_drown_leafbare1",
        "gen_death_drown_leafbarekit1",
    ),
    "iced_pond": ("gen_death_drown_multi1", "fst_injury_shivering_multiapprentice1"),
    "flood": ("gen_death_flood_multilead1", "multi_death_massdeath_flood1"),
    "bog": ("gen_death_drownedinabog",),
    "any": (
        "gen_death_drown_anylead1",
        "gen_death_murder_anyleader4",
        "gen_death_drownedbyaduck",
        "gen_injury_drownedbyaduck",
    ),
    "sea": (
        "bch_death_drown_any1",
        "bch_death_poison_any1",
        "bch_death_drown_any2",
        "bch_death_abyss_any1",
        "bch_death_drown_any3",
        "bch_death_murder_cliffdrop1",
        "bch_death_murder_cliffdrop2",
        "bch_death_murder_anyleader1",
        "bch_injury_waterinlungs_anyapp1",
        "bch_injury_crackedpads_anyapprentice1",
        "bch_injury_bruises_anymultitraitapprentice1",
        "bch_injury_bruises_multimultitraitapprentice1",
        "bch_injury_dehydrated_anyapprentice1",
        "bch_injury_waterinlungs_multikit1",
        "bch_injury_shivering_multiapprentice2",
        "bch_injury_bruises_kit1",
        "bch_injury_bruises_multicamp1multitraitkit1",
        "bch_injury_waterinlungs_any1",
        "bch_injury_war_savedenemy1",
        "bch_misc_herb_leafbareflooddestruction1",
        "bch_new_cat_saviour_drowning2",
    ),
}.items():
    REQUIREMENTS.update(dict.fromkeys(_ids, _kind))

_BODIES = frozenset(
    ("river", "stream", "pond", "lake", "sea", "ocean", "large_pool", "channel", "bog")
)
_FRESH_WATER = frozenset(("river", "stream", "pond", "lake", "large_pool", "channel"))


_COLD_DURATION = {"Terrible Cold": 2, "Great Blizzard": 3}


def announced_cold(clan):
    if clan is None:
        return False
    for name, elapsed in (
        ("disaster", "disaster_moon"),
        ("second_disaster", "second_disaster_moon"),
    ):
        duration = _COLD_DURATION.get(getattr(clan, name, None))
        phase = getattr(clan, elapsed, None)
        if duration is not None and type(phase) is int and 0 < phase <= duration:
            return True
    for name in ("primary_disaster", "secondary_disaster"):
        event = getattr(clan, name, None)
        phase, duration = (
            getattr(event, "current_duration", None),
            getattr(event, "duration", None),
        )
        if (
            getattr(event, "event", None) in _COLD_DURATION
            and type(phase) is int
            and type(duration) is int
            and 0 < phase < duration
        ):
            return True
    return False


def compatible(required, body):
    return (
        required == "any"
        and body in _BODIES
        or required == body
        or required == "sea"
        and body == "ocean"
        or required == "stream"
        and body == "river"
    )


def _declared(values):
    if not isinstance(values, (list, tuple)):
        return set()
    return {
        row["kind"].casefold()
        for row in values
        if isinstance(row, dict)
        and row.get("significant") is True
        and isinstance(row.get("kind"), str)
        and row["kind"].casefold() in _BODIES
    }


def _scope_matches(snapshot, world, subject, group):
    scope = snapshot.get("residence_scope")
    if scope is None:
        return group == "1" and snapshot.get("clan") == str(world.name)
    if not isinstance(scope, dict):
        return False
    if scope.get("world") != str(world.name):
        return False
    if group is not None:
        return scope.get("kind") == "foreign" and scope.get("group") == group
    return (
        scope.get("kind") == "outside"
        and scope.get("group") == subject.status.group_ID
        and (scope.get("group") is not None or scope.get("wanderer") == str(subject.ID))
    )


def _map(game, subject, group, residence):
    if (
        residence is not None
        and residence.group == group
        and residence.present(subject)
    ):
        return residence.map
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None:
        return {}
    capability = "beyond-the-borders.residence-map-read"
    if capability not in runtime.capabilities:
        return {}
    from .resource_reads import home_sites

    # Camp water and weather checks need the sites, never the patrol archive.
    cache = home_sites() if group == "1" else None
    key = (id(game.clan), getattr(game.clan, "name", None), getattr(game.clan, "age", None))
    if cache is not None and key in cache:
        return cache[key]
    try:
        snapshot = runtime.get(capability)(subject)
        if not _scope_matches(snapshot, game.clan, subject, group):
            return {}
        if cache is not None:
            cache[key] = snapshot
        return snapshot
    except (ValueError, KeyError, TypeError, AttributeError):
        return {}


def facts(game, subject, *, residence=None):

    world = game.clan
    group = current_group(subject, world)
    territory = groups(world).get(group)
    snapshot = _map(game, subject, group, residence)
    biome = str(
        getattr(territory, "biome", "") or snapshot.get("ecology", {}).get("biome", "")
    ).casefold()
    override = getattr(territory, "override_biome", None)
    active_biome = str(override or biome).casefold()
    bodies = set()
    if active_biome == biome:
        bodies.update(_declared(getattr(territory, "significant_water", ())))
        from .wildlife_habitats import profile

        camp = profile(biome, getattr(territory, "camp_bg", ""))
        if camp is not None and camp["water"]:
            bodies.add(camp["water"])
    if active_biome == "beach":
        bodies.add("sea")
    if active_biome == "wetlands":
        bodies.add("bog")
    sites = snapshot.get("sites", {})
    if isinstance(sites, dict):
        for site in sites.values():
            if (
                not isinstance(site, dict)
                or not site.get("discovered")
                or not site.get("available")
                or active_biome
                and str(site.get("biome", "")).casefold() != active_biome
            ):
                continue
            body = site.get("water_body")
            if isinstance(body, str) and site.get("significant_water") is True:
                bodies.add(body.casefold())

        if river_events.mapped_river(sites, biome=active_biome or None):
            bodies.add("river")
        if river_events.mapped_stream(sites, biome=active_biome or None):
            bodies.add("stream")
    return bodies, territory is not None and river_events.announced_flood(territory)


def supports(required, water):
    bodies, flood = water
    if required == "freshwater":
        return bool(bodies & _FRESH_WATER)
    if required == "flood":
        return flood
    if flood and required in ("river", "stream", "any"):
        return True
    return any(compatible(required, body) for body in bodies)


def drinking_source(game, subject):

    group = current_group(subject, game.clan)
    territory = groups(game.clan).get(group)
    if territory is None:
        return None
    biome = str(
        getattr(territory, "override_biome", None) or getattr(territory, "biome", "")
    ).casefold()
    mapped = _map(game, subject, group, None)
    sites = mapped.get("sites", {})
    if isinstance(sites, dict):
        for identifier, site in sorted(sites.items()):
            if (
                not isinstance(identifier, str)
                or not isinstance(site, dict)
                or site.get("discovered") is not True
                or site.get("available") is not True
                or str(site.get("biome", "")).casefold() != biome
            ):
                continue
            kind = site.get("kind")
            if kind is None and site.get("id") == "well" and site.get("art") == "well":
                kind = "well"
            if kind is None and site.get("id") == "spring":
                kind = "spring"
            body = site.get("water_body")
            if (
                site.get("category") == "water"
                and kind in ("well", "spring")
                or site.get("significant_water") is True
                and body in _FRESH_WATER
            ):
                return dict(
                    world=str(game.clan.name),
                    group=group,
                    biome=biome,
                    kind=kind,
                    body=body,
                    site=identifier,
                    name=str(site.get("name") or identifier),
                )
    freshwater = sorted(facts(game, subject)[0] & _FRESH_WATER)
    if freshwater:
        return dict(
            world=str(game.clan.name),
            group=group,
            biome=biome,
            kind="declared_water",
            body=freshwater[0],
            site=None,
            name=freshwater[0].replace("_", " "),
        )
    return None


def allowed(event, subject, game, *, residence=None):
    required = REQUIREMENTS.get(
        getattr(event, "event_id", event if isinstance(event, str) else "")
    )
    if required is None:
        return True
    if subject is None or subject.dead or getattr(subject, "faded", False):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    if away is not None and away(subject):
        return False
    if required in ("ice", "iced_pond"):
        territory = groups(game.clan).get(current_group(subject, game.clan))
        return announced_cold(territory) and supports(
            "pond" if required == "iced_pond" else "freshwater",
            facts(game, subject, residence=residence),
        )
    return supports(required, facts(game, subject, residence=residence))


def install_execute(owner, game):
    if owner.__dict__.get("_ww_geographic_water", False):
        return
    native = owner.execute_event

    @wraps(native)
    def execute(self, *args, **kwargs):
        if not allowed(
            self,
            getattr(self, "main_cat", None),
            game,
            residence=kwargs.get("injury_residence"),
        ):
            return None
        return native(self, *args, **kwargs)

    owner.execute_event = execute
    owner._ww_geographic_water = True

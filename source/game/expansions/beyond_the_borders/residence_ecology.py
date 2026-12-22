from copy import deepcopy
import hashlib
import json

VERSION = 1
SOURCE = "Wilder Worlds generated residence ecology v1"
BIOMES = frozenset(("forest", "beach", "plains", "mountainous", "desert", "wetlands"))
LAYOUT = (
    ("ground", "Local shelter paths", "camp"),
    ("water", "Local waterside", "water"),
    ("scenic", "Local open ground", "scenic"),
)


def identity_seed(scope):
    return hashlib.sha256(
        json.dumps(scope, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def review(state, supported=None):
    """Validate generated ownership/provenance without changing saved data."""
    ecology = state.get("ecology")
    if ecology is None:
        if any(
            site.get("source") == SOURCE or "ecology_version" in site
            for site in state["sites"].values()
        ):
            raise ValueError(
                "Generated residence habitat is missing its ecology record."
            )
        return
    if (
        not isinstance(ecology, dict)
        or type(ecology.get("version")) is not int
        or ecology["version"] != VERSION
        or ecology.get("biome") not in BIOMES
        or ecology.get("source") != SOURCE
        or ecology.get("basis")
        not in ("saved known habitat", "generated world terrain")
    ):
        raise ValueError("Saved residence ecology needs review.")
    scope = state.get("residence_scope")
    if (
        not isinstance(scope, dict)
        or scope.get("kind") not in ("foreign", "outside")
        or ecology.get("seed") != identity_seed(scope)
    ):
        raise ValueError(
            "Generated residence ecology identity/provenance needs review."
        )
    if supported is not None and ecology["biome"] not in supported:
        raise ValueError("Saved residence ecology has unsupported native biome rules.")
    for suffix, label, category in LAYOUT:
        identifier = "world_ecology_" + suffix
        site = state["sites"].get(identifier)
        if (
            not isinstance(site, dict)
            or site.get("id") != identifier
            or site.get("source") != SOURCE
            or site.get("category") != category
            or type(site.get("ecology_version")) is not int
            or site["ecology_version"] != VERSION
            or site.get("resident_known") is not True
            or site.get("biome") != ecology["biome"]
            or type(site.get("discovered")) is not bool
            or type(site.get("available")) is not bool
        ):
            raise ValueError(
                "Generated residence habitat provenance needs review: " + identifier
            )
        if site["discovered"] and (
            site.get("discovery_source") != "territory scouting"
            or type(site.get("found_moon")) is not int
            or type(site.get("found_week")) is not int
        ):
            raise ValueError("Generated habitat discovery receipt needs review.")
    expected = {"world_ecology_" + suffix for suffix, label, category in LAYOUT}
    if any(
        identifier not in expected
        and (site.get("source") == SOURCE or "ecology_version" in site)
        for identifier, site in state["sites"].items()
    ):
        raise ValueError("Unrecognized generated habitat identity needs review.")


def propose(state, supported):
    scope = state["residence_scope"]
    if scope["kind"] not in ("foreign", "outside"):
        return deepcopy(state)
    allowed = sorted(BIOMES.intersection(supported))
    if not allowed:
        raise ValueError("Residence ecology needs supported native biome rules.")
    current = state.get("ecology")
    review(state, allowed)
    if current is not None:
        return deepcopy(state)
    result = deepcopy(state)
    seed = identity_seed(scope)
    known = {
        site["biome"].casefold()
        for site in state["sites"].values()
        if not site.get("region") and site["biome"].casefold() not in ("unknown", "afterlife")
    }
    if known - set(allowed):
        raise ValueError(
            "Authored residence habitat has unsupported native biome rules."
        )
    choices = sorted(known) or allowed
    selected = choices[int(seed[:16], 16) % len(choices)]
    result["ecology"] = dict(
        version=VERSION,
        biome=selected,
        source=SOURCE,
        seed=seed,
        basis="saved known habitat" if known else "generated world terrain",
    )
    for suffix, label, category in LAYOUT:
        identifier = "world_ecology_" + suffix
        if identifier in result["sites"]:
            raise ValueError(
                "Generated residence habitat identity conflicts with a retained site."
            )
        result["sites"][identifier] = dict(
            id=identifier,
            name=label,
            category=category,
            biome=selected,
            art=None,
            discovered=False,
            available=True,
            visits=[],
            source=SOURCE,
            ecology_version=VERSION,
            resident_known=True,
        )
    return result


def resident_known(state, site):
    review(state)
    ecology = state.get("ecology")
    return (
        isinstance(ecology, dict)
        and ecology.get("version") == VERSION
        and ecology.get("source") == SOURCE
        and site.get("source") == SOURCE
        and site.get("ecology_version") == VERSION
        and site.get("resident_known") is True
        and site.get("biome") == ecology.get("biome")
    )


def ensure(game):
    provider = getattr(game, "_ww_ensure_residence_ecology", None)
    if provider is None:
        raise ValueError(
            "Residence ecology provider is unavailable during world creation."
        )
    return provider()

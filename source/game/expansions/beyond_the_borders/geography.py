from wilder_worlds_core.record_copy import copy_records as deepcopy
import hashlib
import random


COMPASS = (
    "North",
    "Northeast",
    "East",
    "Southeast",
    "South",
    "Southwest",
    "West",
    "Northwest",
)


def build(clan, groups, previous=None):
    pairs = list(groups)
    if (
        not isinstance(clan, str)
        or not clan
        or not pairs
        or any(
            not isinstance(key, str) or not key or not isinstance(name, str) or not name
            for key, name in pairs
        )
        or len({key for key, _ in pairs}) != len(pairs)
        or "1" not in dict(pairs)
        or dict(pairs)["1"] != clan
    ):
        raise ValueError("Territory geography needs unique actual Clan identities")
    labels = {
        key: name if name.endswith("Clan") else name + "Clan" for key, name in pairs
    }
    old = previous if previous is not None else {}
    if old and (
        type(old.get("version")) is not int
        or old["version"] != 1
        or not isinstance(old.get("ring"), list)
        or not isinstance(old.get("groups"), dict)
        or any(not isinstance(key, str) or not key for key in old["ring"])
        or len(set(old["ring"])) != len(old["ring"])
        or set(old["ring"]) != set(old["groups"])
    ):
        raise ValueError("Saved territory geography needs review")
    ring = [key for key in old.get("ring", ["1"]) if key in labels]
    newcomers = sorted(set(labels) - set(ring))
    seed = int.from_bytes(
        hashlib.sha256((clan + "|territory").encode()).digest()[:8], "big"
    )
    random.Random(seed).shuffle(newcomers)
    ring += newcomers
    result = deepcopy(old)
    result.update(version=1, ring=ring, groups={})
    retired = result.setdefault("retired_groups", {})
    if not isinstance(retired, dict):
        raise ValueError("Retired geography records need review")
    for key in set(old.get("groups", {})) - set(labels):
        retired[key] = deepcopy(old["groups"][key])
    for index, key in enumerate(ring):
        angle = index * 360 / len(ring)
        neighbors = list(
            dict.fromkeys(
                (ring[(index - 1) % len(ring)], ring[(index + 1) % len(ring)])
            )
        )
        neighbors = [other for other in neighbors if other != key]
        direction = lambda degrees: COMPASS[round(degrees / 45) % 8]
        routes = [
            dict(
                kind="clan",
                neighbor=other,
                direction=direction(angle + (-90 if n == 0 else 90)),
            )
            for n, other in enumerate(neighbors)
        ]
        routes += [
            dict(kind="outer", neighbor=None, direction=direction(angle)),
            dict(kind="inner", neighbor=None, direction=direction(angle + 180)),
        ]
        prior = old.get("groups", {}).get(key, {})
        if not isinstance(prior, dict):
            raise ValueError("Saved Clan geography needs review")
        prior_routes = prior.get("routes", [])
        if not isinstance(prior_routes, list) or any(
            not isinstance(row, dict) for row in prior_routes
        ):
            raise ValueError("Saved border routes need review")
        merged = []
        for route in routes:
            matches = [
                row
                for row in prior_routes
                if (row.get("kind"), row.get("neighbor"))
                == (route["kind"], route["neighbor"])
            ]
            if len(matches) > 1:
                raise ValueError("Duplicate saved border routes need review")
            row = deepcopy(matches[0]) if matches else {}
            row.update(route)
            merged.append(row)
        info = deepcopy(prior)
        retired_routes = info.setdefault("retired_routes", [])
        if not isinstance(retired_routes, list):
            raise ValueError("Retired border routes need review")
        active = {(row["kind"], row["neighbor"]) for row in routes}
        for row in prior_routes:
            if (
                row.get("kind"),
                row.get("neighbor"),
            ) not in active and row not in retired_routes:
                retired_routes.append(deepcopy(row))
        info.update(name=labels[key], angle=angle, neighbors=neighbors, routes=merged)
        result["groups"][key] = info
    return result

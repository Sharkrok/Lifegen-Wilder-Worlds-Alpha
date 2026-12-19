from hashlib import sha256
import json


NATURAL_CAMPS = {
    "Forest": ("camp1", "camp2", "camp3", "camp6"),
    "Plains": ("camp1", "camp2", "camp3", "camp10"),
    "Mountainous": ("camp1", "camp2", "camp4", "camp6"),
    "Beach": ("camp1", "camp2", "camp4", "camp5"),
}
BIOMES = frozenset((*NATURAL_CAMPS, "Desert", "Wetlands"))
ECOLOGY_SOURCE = "Wilder Worlds generated residence ecology v1"


def _pick(seed, key, values):
    digest = sha256((seed + "|" + key).encode()).digest()
    return values[int.from_bytes(digest[:8], "big") % len(values)]


def _latest(rows):
    if not rows:
        return {}
    latest = max(revision for revision, value in rows)
    candidates = [value for revision, value in rows if revision == latest]
    if len({json.dumps(value, sort_keys=True) for value in candidates}) != 1:
        raise ValueError("Conflicting saved neighboring Clan habitats need review")
    return candidates[0]


def recorded(world, owner):

    groups = {
        str(clan.group_ID): str(clan.name).removesuffix("Clan")
        for clan in world.all_other_clans
    }
    residences, landscapes = [], []
    for cat in owner.all_cats.values():
        beginning = cat.history.beginning
        if not isinstance(beginning, dict):
            continue
        ledger = beginning.get("ww_residence_maps")
        if (
            isinstance(ledger, dict)
            and ledger.get("version") == 1
            and type(ledger.get("revision")) is int
            and ledger["revision"] >= 0
            and isinstance(ledger.get("maps"), dict)
        ):
            value = {}
            for identity, state in ledger["maps"].items():
                if not isinstance(state, dict):
                    continue
                scope, ecology = state.get("residence_scope"), state.get("ecology")
                if (
                    not isinstance(scope, dict)
                    or scope.get("version") != 1
                    or scope.get("world") != str(world.name)
                    or scope.get("kind") != "foreign"
                    or scope.get("group_type") != "other_clan"
                    or scope.get("group") not in groups
                    or identity
                    != json.dumps(scope, sort_keys=True, separators=(",", ":"))
                    or state.get("clan") != identity
                    or not isinstance(ecology, dict)
                    or ecology.get("version") != 1
                    or ecology.get("source") != ECOLOGY_SOURCE
                ):
                    continue
                seed = sha256(identity.encode()).hexdigest()
                biome = str(ecology.get("biome", "")).capitalize()
                if ecology.get("seed") == seed and biome in BIOMES:
                    value[scope["group"]] = dict(biome=biome, seed=seed)
            residences.append((ledger["revision"], value))
        state = beginning.get("brook_pois")
        if (
            not isinstance(state, dict)
            or state.get("version") != 1
            or state.get("clan") != str(world.name)
            or type(state.get("revision")) is not int
            or state["revision"] < 0
        ):
            continue
        borders = state.get("borders", {})
        land = borders.get("landscape") if isinstance(borders, dict) else None
        if (
            not isinstance(land, dict)
            or land.get("schema") != 1
            or not isinstance(land.get("seed"), str)
            or not land["seed"]
            or not isinstance(land.get("groups"), dict)
        ):
            continue
        value = {}
        for group, row in land["groups"].items():
            label = borders.get("groups", {}).get(group, {}).get("name")
            if (
                group not in groups
                or not isinstance(row, dict)
                or str(label).removesuffix("Clan") != groups[group]
            ):
                continue
            biome = str(row.get("biome", "")).capitalize()
            if biome in BIOMES:
                value[group] = dict(biome=biome, seed=land["seed"])
        landscapes.append((state["revision"], value))
    result = _latest(landscapes)
    for group, value in _latest(residences).items():
        if group in result and result[group]["biome"] != value["biome"]:
            raise ValueError("Saved Clan landscape and residence ecology disagree")
        result[group] = value
    return result


def ensure(world, owner, *, saved=None):

    clans = {str(clan.group_ID): clan for clan in world.all_other_clans}
    if len(clans) != len(world.all_other_clans) or "1" in clans:
        raise ValueError("Neighboring habitats require unique actual Clan identities")
    rows = {}
    if saved is not None:
        for row in saved:
            if not isinstance(row, dict):
                continue
            group = str(row.get("group_ID"))
            if group in clans and row.get("name") == clans[group].name:
                if group in rows:
                    raise ValueError(
                        "Duplicate saved neighboring Clan habitat identity"
                    )
                rows[group] = row
    proposed = {}
    for group, clan in clans.items():
        row = rows.get(group, {})
        values = {
            key: row.get(key, getattr(clan, key, None)) for key in ("biome", "camp_bg")
        }
        if any(
            value is not None and not isinstance(value, str)
            for value in values.values()
        ):
            raise ValueError("Saved neighboring biome or camp needs review")
        proposed[group] = values
    history = (
        recorded(world, owner)
        if any(not all(row.values()) for row in proposed.values())
        else {}
    )
    life = getattr(world, "_ww_neighbor_life", None)
    seed = life.get("save_id") if isinstance(life, dict) else None
    seed = (
        seed
        if isinstance(seed, str) and seed
        else str(world.name) + "|neighbor habitats"
    )
    for group, values in proposed.items():
        known = history.get(group, {})
        identity = group + "|" + str(clans[group].name)
        if not values["biome"]:
            values["biome"] = known.get("biome") or _pick(
                seed, identity + "|biome", tuple(NATURAL_CAMPS)
            )
        if not values["camp_bg"]:
            camps = sorted(NATURAL_CAMPS.get(values["biome"], ("camp1",)))
            values["camp_bg"] = _pick(
                known.get("seed", seed), identity + "|camp", camps
            )
    changed = False
    for group, values in proposed.items():
        for key, value in values.items():
            if getattr(clans[group], key, None) != value:
                setattr(clans[group], key, value)
                changed = True
    return changed


def restore(world, data, owner):

    return ensure(world, owner, saved=data.get("other_clans", ()))

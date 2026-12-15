_LENGTH_PREFIXES = {"long", "short"}
_WIDTH_OR_MARKING_SUFFIXES = {
    "belly",
    "chest",
    "eye",
    "eyes",
    "mask",
    "patch",
    "spot",
    "spots",
}


def compatible(prefix, suffix, names):
    if not prefix or not suffix:
        return True
    left, right = prefix.casefold(), suffix.casefold()
    if left in right or right in left or left + right in names["inappropriate_names"]:
        return False
    joined = left[-2:] + right[:2]
    if any(joined[i] == joined[i + 1] == joined[i + 2] for i in range(len(joined) - 2)):
        return False
    if prefix in names["animal_prefixes"] and suffix in names["animal_suffixes"]:
        return False
    return left not in _LENGTH_PREFIXES or right not in _WIDTH_OR_MARKING_SUFFIXES


def _pick(preferred, ordinary, fits, choose, recent, default):

    if not preferred and not ordinary:
        return default
    first = choose(preferred or ordinary)
    if first not in recent and fits(first):
        return first
    usable = []
    for pool in (preferred, ordinary) if preferred is not ordinary else (preferred,):
        valid = [part for part in pool if fits(part)]
        fresh = [part for part in valid if part not in recent]
        if fresh:
            return choose(fresh)
        usable.extend(valid)

    return choose(usable) if usable else first


def choose_prefix(name, pool, choose, recent):
    value = _pick(
        pool,
        name.names_dict["normal_prefixes"],
        lambda part: compatible(part, name.suffix, name.names_dict),
        choose,
        recent if recent is not None else (),
        "Fern",
    )
    if recent is not None:
        recent.append(value)
        del recent[:-8]
    return value


def choose_suffix(name, pool, choose):
    return _pick(
        pool,
        name.names_dict["normal_suffixes"],
        lambda part: compatible(name.prefix, part, name.names_dict),
        choose,
        (),
        "fur",
    )


def repair_generated_suffix(cat, biome):
    name = cat.name
    if not compatible(name.prefix, name.suffix, name.names_dict):
        name.give_suffix(cat.pelt.name, biome, cat.pelt.tortie_pattern)

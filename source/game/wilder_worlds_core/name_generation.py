from contextvars import ContextVar
from copy import deepcopy
from functools import wraps


BONDED = {"Jaguar": "undi", "Serv": "al", "Malach": "ite", "Val": "kyrie"}
STEMS = {ending: beginning for beginning, ending in BONDED.items()}


def permitted(part, kind, options):
    return part not in options.get("skip_" + kind, ()) and (
        not options.get("only_" + kind) or part in options.get(kind, ())
    )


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
    if prefix.capitalize() in BONDED or right in STEMS:
        return BONDED.get(prefix.capitalize()) == right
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
    options = settings()
    if name.suffix in STEMS:
        return STEMS[name.suffix]
    # A coat or eye name can come from outside the ordinary list. Make sure
    # the new cat can still receive an ending when only a few are allowed.
    endings = None
    if name.suffix is None and (options.get("only_suffixes") or options.get("skip_suffixes")):
        endings = available(name.names_dict, "suffixes", options)

    def fits(part):
        if part in BONDED and not permitted(BONDED[part], "suffixes", options):
            return False
        if endings:
            return any(compatible(part, word, name.names_dict) for word in endings)
        return compatible(part, name.suffix, name.names_dict)

    from .saved_names import preferred
    theme, ordinary = pools(name.names_dict, pool, "prefixes", options)
    value = _pick(
        preferred(name, "prefixes", ordinary, theme, options, recent or ()), ordinary,
        fits,
        choose,
        recent if recent is not None else (),
        "Fern",
    )
    if recent is not None:
        recent.append(value)
        del recent[:-8]
    return value


def choose_suffix(name, pool, choose):
    if name.prefix in BONDED:
        return BONDED[name.prefix]
    from .saved_names import preferred
    options = settings()
    theme, ordinary = pools(name.names_dict, pool, "suffixes", options)
    return _pick(
        preferred(name, "suffixes", ordinary, theme, options), ordinary,
        lambda part: compatible(name.prefix, part, name.names_dict),
        choose,
        (),
        "fur",
    )


def repair_generated_suffix(cat, biome):
    name = cat.name
    if not compatible(name.prefix, name.suffix, name.names_dict):
        name.give_suffix(cat.pelt.name, biome, cat.pelt.tortie_pattern)


POOL = "ww cat names"


def parts(value, prefix):
    result = []
    for word in value.split(","):
        word = word.strip()
        if not word:
            continue
        if not word.isalpha() or len(word) > 16:
            raise ValueError("Use letters only, up to 16 per name part. Separate entries with commas.")
        word = word.capitalize() if prefix else word.lower()
        if word not in result:
            result.append(word)
    return result


KINDS = {"prefixes": "Beginnings", "suffixes": "Endings", "clans": "Clan names", "visitors": "Outsiders"}
VISITOR_POOLS = ("silly_names", "human_names", "loner_names", "normal_prefixes")
# The four lists are independent. A banned warrior prefix can still be a loner's name.
BIOMES = {
    "Forest": ("Oakmoss, Hazelnut, Shagbark", "bough, frond, burr", "Thicket, Bramblewood", "Fiddlehead, Fir Cone"),
    "Beach": ("Seaglass, Rockpool, Saltwind", "tide, spray, ripple", "Driftwood, Shoal", "Skipjack, Sea Foam"),
    "Plains": ("Bluestem, Ryegrass, Wildoat", "tuft, plume, breeze", "Tallgrass, Barley", "Haystack, Tumbleweed"),
    "Mountainous": ("Snowmelt, Fellstone, Scree", "crag, peak, ridge", "Highpass, Cragside", "Switchback, Little Cairn"),
    "Wetlands": ("Rushlight, Cottongrass, Bogbean", "fen, reed, wisp", "Marshlight, Stillwater", "Puddle Duck, Skipper"),
    "Desert": ("Sunstone, Sandburr, Drywash", "dune, thorn, shale", "Saltflat, Dustfall", "Sidewinder, Prickly Pear"),
}
_DRAFT = ContextVar("new_clan_names", default=None)


def during_setup(method):
    @wraps(method)
    def run(screen, *args, **kwargs):
        from .starting_preferences_ui import normal

        if not normal():
            return method(screen, *args, **kwargs)
        from . import neighbor_setup
        origin = neighbor_setup.draft.set(screen)
        token = _DRAFT.set(getattr(screen, "_ww_names", {}))
        try:
            return method(screen, *args, **kwargs)
        finally:
            _DRAFT.reset(token)
            neighbor_setup.draft.reset(origin)
    return run


def apply_starting():
    from scripts.clan_package.settings import set_clan_setting

    if _DRAFT.get():
        set_clan_setting(POOL, deepcopy(_DRAFT.get()))


def settings():
    if _DRAFT.get() is not None:
        return _DRAFT.get()
    # Name() also runs while the settings module itself is loading.
    import sys

    reader = getattr(sys.modules.get("scripts.clan_package.settings"), "get_clan_setting", None)
    value = reader(POOL) if reader else None
    return value if isinstance(value, dict) else {}


def parse(value, kind):
    if kind != "visitors":
        result = parts(value, kind != "suffixes")
        if kind == "clans":
            result = [word.removesuffix("clan") for word in result]
            if any(len(word) > 11 or not word.isascii() for word in result):
                raise ValueError("Use up to 11 letters from A to Z before Clan.")
            if any(not word or word == "Clan" for word in result):
                raise ValueError("Enter the part before Clan, like Willow.")
        return list(dict.fromkeys(result))
    result = {}
    for word in value.split(","):
        word = " ".join(word.split())
        if not word:
            continue
        if (len(word) > 32 or not word[0].isalpha() or
                not all(c.isalpha() or c in " .’-'" for c in word)):
            raise ValueError("Use a name like Dusty or Mrs. Moss, up to 32 characters.")
        result.setdefault(word.casefold(), word)
    return list(result.values())


def _filter(original, kind, options):
    """Keep native duplicates for their weights. Never modify the shared dictionaries."""
    if not isinstance(options, dict):
        return original
    extra, skip = options.get(kind, []), options.get("skip_" + kind, [])
    only = options.get("only_" + kind) is True
    if not extra and not skip and not only:
        return original
    if not all(isinstance(values, list) and all(isinstance(s, str) for s in values)
               for values in (extra, skip)):
        return original
    try:
        extra = parse(", ".join(extra), kind)
    except ValueError:
        return original
    blocked = {word.casefold() for word in skip}
    base = [] if only else [word for word in original if word.casefold() not in blocked]
    known = {word.casefold() for word in base} | blocked
    return base + [word for word in extra if word.casefold() not in known]


def pools(names, preferred, kind, options=None):
    ordinary = names["normal_" + kind]
    if options is None:
        options = settings()
    base = available(names, kind, options)
    if base is ordinary or not base:
        return preferred, ordinary
    if preferred is ordinary or options.get("only_" + kind):
        return base, base
    blocked = {s.casefold() for s in options.get("skip_" + kind, [])}
    return [s for s in preferred if s.casefold() not in blocked], base


def clan_pool(names):
    return names["normal_prefixes"] + names["clan_prefixes"]


def choose_clan(names, used, choose, options=None):
    if options is None:
        options = settings()
    taken = {str(name).casefold() for name in used}
    original = clan_pool(names)
    pool = _filter(original, "clans", options)
    # Old saves can already have more neighbors than the current creation limit.
    for candidates in (pool, _filter(original, "clans", {"skip_clans": options.get("skip_clans", [])}), original):
        free = [word for word in candidates if word.casefold() not in taken]
        if free:
            return choose(free)
    # Even an imported save using every bundled name must finish loading.
    suffix = 2
    while f"fern{suffix}" in taken:
        suffix += 1
    return f"Fern{suffix}"


def visitor_pool(names, category, options=None, *, cat=None):
    if options is None:
        options = settings()
    base = names[category]
    pool = _filter(base, "visitors", options)
    pool = pool or available(names, "visitors", options) or base or ["Dusty"]
    if getattr(cat, "pelt", None) is None:
        return pool
    from .saved_names import extra_weight, resemblances
    import sys
    constants = sys.modules.get("scripts.game_structure.constants")
    eyes = not constants or constants.CONFIG["cat_name_controls"]["allow_eye_names"]
    matches = resemblances(cat, visitors=True, eyes=eyes)
    additions = [word for word, match in matches.items() if word in pool
                 for _ in range(extra_weight(match))]
    return pool + additions if additions else pool


def available(names, kind, options):
    if kind == "visitors":
        base = [name for key in VISITOR_POOLS for name in names[key]]
    elif kind == "clans":
        base = clan_pool(names)
    else:
        base = names["normal_" + kind]
    words = _filter(base, kind, options)
    if kind == "prefixes" and (options.get("only_suffixes") or options.get("skip_suffixes")):
        return [s for s in words if s not in BONDED or permitted(BONDED[s], "suffixes", options)]
    if kind == "suffixes" and (options.get("only_prefixes") or options.get("skip_prefixes")):
        return [s for s in words if s not in STEMS or permitted(STEMS[s], "prefixes", options)]
    return words


def validate(names, options, *, saved_clans=()):
    choices = {}
    for kind, title in KINDS.items():
        extra = {s.casefold() for s in options.get(kind, ())}
        skip = {s.casefold() for s in options.get("skip_" + kind, ())}
        if extra & skip:
            raise ValueError(f"{title} has an entry on both lists. Remove it from one.")
        choices[kind] = available(names, kind, options)
        count = len({s.casefold() for s in choices[kind]})
        if not count:
            raise ValueError(f"{title} is empty. Add a name or allow the usual names.")
        if kind == "prefixes" and not any(word.isascii() and len(word) <= 11 for word in choices[kind]):
            raise ValueError("Leave a beginning up to 11 letters from A to Z for the kit name dice.")
        if kind == "clans" and count < 6:
            raise ValueError("Leave at least six different Clan names for your Clan and its neighbors.")
    taken = {str(word).casefold() for word in saved_clans}
    if taken and all(word.casefold() in taken for word in choices["clans"]):
        raise ValueError("All of these Clan names are already in your saves. Add a new one for the dice.")
    for prefix in sorted(set(choices["prefixes"])):
        if not any(compatible(prefix, suffix, names) for suffix in choices["suffixes"]):
            raise ValueError(f"No ending fits {prefix}. Add another ending or skip that beginning.")


def kit_pool(names, cat=None):
    normal = names["normal_prefixes"]
    _, allowed = pools(names, normal, "prefixes")
    usable = [word for word in allowed if word.isascii() and len(word) <= 11] or normal
    if cat is None:
        return usable
    from .saved_names import preferred
    from types import SimpleNamespace
    seed = SimpleNamespace(cat=cat, names_dict=names, suffix=None)
    return [word for word in preferred(seed, "prefixes", usable, usable, settings())
            if word in usable] or usable


def distinguish_kit(kit, litter, choose):
    used = {cat.name.prefix.casefold() for cat in litter if cat.name.prefix}
    name = kit.name
    if not name.prefix or name.prefix.casefold() not in used:
        return
    # An intentionally short list can run out. A repeat is better than stalling a birth.
    names = name.names_dict
    _, allowed = pools(names, names["normal_prefixes"], "prefixes")
    free = [word for word in allowed if word.casefold() not in used]
    if free:
        from .saved_names import preferred
        ranked = preferred(name, "prefixes", free, free, settings())
        name.prefix = choose([word for word in ranked if word in free] or free)
        if not compatible(name.prefix, name.suffix, names):
            name.suffix = choose_suffix(name, names["normal_suffixes"], choose)


def editor(screen, *, starting=False):
    from .name_editor import open_editor

    return open_editor(screen, starting=starting)

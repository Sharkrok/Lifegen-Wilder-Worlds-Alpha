from collections import defaultdict
from functools import lru_cache

from .name_collection import PREFIXES, SUFFIXES, VISITORS, PAIRS, RENAMED


def expand(names):
    from .name_generation import BONDED
    beginnings = tuple(dict.fromkeys(row[0] for row in RENAMED if row[1] is not None))
    endings = tuple(dict.fromkeys(row[1] for row in RENAMED if row[1]))
    for key, words in (("normal_prefixes", PREFIXES + tuple(BONDED) + beginnings),
                       ("normal_suffixes", SUFFIXES + tuple(BONDED.values()) + endings),
                       ("loner_names", VISITORS)):
        pool = names[key]
        known = {s.casefold() for s in pool}
        for word in words:
            if word.casefold() not in known:
                pool.append(word)
                known.add(word.casefold())


def traits(cat):
    pelt = getattr(cat, "pelt", None)
    skills = getattr(cat, "skills", None)
    paths = tuple(getattr(getattr(getattr(skills, slot, None), "path", None), "name", "")
                  for slot in ("primary", "secondary"))
    personality = getattr(getattr(cat, "personality", None), "trait", "")
    return (getattr(pelt, "colour", None), getattr(pelt, "name", None),
            getattr(pelt, "eye_colour", None), paths, str(personality))


@lru_cache(maxsize=1)
def index():
    result = defaultdict(list)
    for left, right, favorite, examples in PAIRS:
        for colour, pattern, eye, skills, trait in examples:
            row = (left, right, favorite, colour, pattern, eye, skills, trait)
            result["prefix", left].append(row)
            for kind, value in (("colour", colour), ("pattern", pattern), ("eye", eye),
                                ("trait", trait), *(("skill", skill) for skill in skills)):
                if value:
                    result[kind, value].append(row)
    return result


@lru_cache(maxsize=1)
def renamed_index():
    result = defaultdict(list)
    for row in RENAMED:
        left, right, colour, pattern = row[:4]
        if right is None:
            result["visitor", colour].append(row)
            continue
        if colour:
            result["coat", colour].append(row)
        else:
            result["pattern", pattern].append(row)
        if right:
            result["prefix", left].append(row)
    return result


def resemblances(cat, *, prefix=None, ending=None, eyes=True, visitors=False):
    colour, pattern, eye, skills, trait = traits(cat)
    pelt = cat.pelt
    pools = renamed_index()
    if visitors:
        examples = pools.get(("visitor", colour), ())
    elif prefix is not None:
        examples = pools.get(("prefix", prefix), ())
    else:
        examples = (*pools.get(("coat", colour), ()), *pools.get(("pattern", pattern), ()))
    result = {}
    for left, right, coat, fur, gaze, paths, nature, length, patches, white in examples:
        if ending and right and ending != right:
            continue
        if coat and colour != coat:
            continue
        if not coat and (not fur or fur != pattern or not eyes or not gaze or gaze != eye):
            continue
        look = (3 * bool(coat) + 2 * bool(fur and pattern == fur)
                + int(bool(eyes and gaze and eye == gaze))
                + int(bool(length and length == getattr(pelt, "length", None)))
                + int(bool(patches and patches == getattr(pelt, "tortie_colour", None)))
                + int(bool(white and white == getattr(pelt, "white_patches", None))))
        talent = len(set(paths).intersection(skills))
        character = int(bool(nature and trait == nature))
        part = right if prefix is not None else left
        result[part] = max(result.get(part, ()), (look, talent, character))
    return result


def extra_weight(match):
    if not match:
        return 0
    look, talent, character = match
    return 10 * (look - 2) + 4 * talent + 2 * character


def candidates(cat, names, *, prefix=None, eyes=True):
    colour, pattern, eye, skills, trait = traits(cat)
    if not eyes:
        eye = None
    palette = set(names.get("colour_prefixes", {}).get(colour, ()))
    iris = set(names.get("eye_prefixes", {}).get(eye, ()))
    markings = set(names.get("pelt_suffixes", {}).get(pattern, ()))
    if pattern in ("Tortie", "Calico"):
        base = getattr(cat.pelt, "tortie_pattern", None)
        markings.update(names.get("tortie_pelt_suffixes", {}).get(base, ()))
    pools = index()
    if prefix is None:
        keys = [("colour", colour), ("eye", eye), ("pattern", pattern)]
        if not any(pools.get(key) for key in keys):
            keys += [("skill", s) for s in skills] + [("trait", trait)]
    else:
        keys = [("prefix", prefix)]
    results = {}
    for key in keys:
        for left, right, favorite, coat, fur, gaze, paths, nature in pools.get(key, ()):
            look = (4 * (left in palette) + 3 * (left in iris) + 3 * (right in markings)
                    + 3 * (colour == coat and bool(coat)) + 2 * (pattern == fur and bool(fur))
                    + (eye == gaze and bool(gaze)))
            talent = sum(1 for s in skills if s and s in paths)
            character = int(bool(nature) and trait == nature)
            score = (look, talent, character, favorite)
            if (left, right) not in results or score > results[left, right]:
                results[left, right] = score
    return results, palette | iris, markings


def preferred(name, kind, ordinary, fallback, options, recent=()):
    from .name_generation import compatible, BONDED, STEMS, permitted
    cat = getattr(name, "cat", None)
    if cat is None or not getattr(cat, "pelt", None):
        return fallback
    prefix = kind == "prefixes"
    import sys
    constants = sys.modules.get("scripts.game_structure.constants")
    eyes = not constants or constants.CONFIG["cat_name_controls"]["allow_eye_names"]
    fixed = None if prefix else name.prefix
    pairs, colours, markings = candidates(cat, name.names_dict, prefix=fixed, eyes=eyes)
    bonuses = resemblances(cat, prefix=fixed, ending=name.suffix if prefix else None, eyes=eyes)
    allowed = set(ordinary)
    blocked = set(options.get("skip_" + kind, ()))
    direct = colours if prefix else markings
    if not options.get("only_" + kind):
        allowed.update(direct)
    ranks = {part: (3, 0, 0, 0) for part in direct if part in allowed and part not in blocked}
    for (left, right), rank in pairs.items():
        part = left if prefix else right
        if not rank[0] and not rank[1] and not rank[2] and not rank[3]:
            continue
        if part not in allowed or part in blocked or not compatible(left, right, name.names_dict):
            continue
        if prefix and name.suffix and name.suffix != right:
            continue
        ranks[part] = max(rank, ranks.get(part, ()))
    for part, match in bonuses.items():
        if part in allowed and part not in blocked:
            ranks[part] = max((*match, 1), ranks.get(part, ()))
    if prefix:
        for word, ending in BONDED.items():
            if not permitted(ending, "suffixes", options):
                ranks.pop(word, None)
    else:
        for ending in STEMS:
            ranks.pop(ending, None)
    if not ranks:
        return fallback
    fresh = {k: v for k, v in ranks.items() if k not in recent}
    ranked = sorted(fresh or ranks, key=lambda k: (-ranks[k][0], -ranks[k][1], -ranks[k][2], -ranks[k][3], k))
    best = ranks[ranked[0]]
    top = [part for part in ranked if ranks[part][:3] == best[:3]]
    if best[0]:
        matches = [word for word in ranked if ranks[word][0] >= min(3, best[0])]
        if prefix:
            coat = getattr(cat.pelt, "colour", None)
            matches = [word for word in matches if word not in BONDED or
                       any(coat == row[3] for row in index()["prefix", word])]
        if matches:
            top = [word for word in top if word in matches]
            weighted = []
            for word in matches:
                look, talent, character, favorite = ranks[word]
                weight = 1 + 6 * (look - min(3, best[0])) + 3 * bool(talent) + 2 * character + favorite
                weighted.extend([word] * (weight + extra_weight(bonuses.get(word))))
            return top * 4 + weighted
    return top + [part for part in top if ranks[part][3]] * 2

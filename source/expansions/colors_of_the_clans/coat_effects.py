from copy import deepcopy


TEXTURES = ("none", "cornish", "devon", "selkirk", "wirehair", "sphynx", "lykoi")

KEY = "wilder_worlds_coat_effects"
MODEL = "wilder-worlds-coat-effects-v1"
FINISHES = (
    "none",
    "silver_tabby",
    "smoke",
    "silver_shaded",
    "silver_shell",
    "golden_shaded",
    "golden_shell",
)


def validate(record):
    if (
        not isinstance(record, dict)
        or record.get("schema") != 1
        or record.get("model") != MODEL
    ):
        raise ValueError("Unsupported coat appearance record; preserve unchanged")
    if record.get("finish", "none") not in FINISHES:
        raise ValueError("Unsupported coat finish")
    if record.get("texture", "none") not in TEXTURES:
        raise ValueError("Unsupported coat texture")
    return record


def record_for(cat):

    history = getattr(cat, "history", None)
    beginning = getattr(history, "beginning", None) or {}
    record = beginning.get(KEY)
    if record is None:
        return None
    try:
        return validate(record)
    except ValueError:
        return None


def set_finish(cat, finish):

    from wilder_worlds_core.services import history_beginning

    history = history_beginning(cat)
    old = history.get(KEY)
    if old is not None:
        validate(old)
    record = deepcopy(old) if old else {"schema": 1, "model": MODEL}
    record["finish"] = finish
    validate(record)
    history[KEY] = record
    return deepcopy(record)


def coat_layer(sprites, cat, key):

    original = sprites.sprites[key]
    record = record_for(cat)
    finish = record.get("finish", "none") if record else "none"
    if finish == "none":
        return original

    pattern = next(
        (
            p
            for p in sorted(sprites.PELT_DATA["spritesheet"], key=len, reverse=True)
            if key.startswith(p)
        ),
        None,
    )
    if pattern is None:
        return original
    pose = next(
        (
            str(i)
            for i in range(len(sprites.POSE_DATA["poses"]) - 1, -1, -1)
            if key.endswith(str(i)) and key[len(pattern) : -len(str(i))].isupper()
        ),
        None,
    )
    if pose is None:
        return original
    colour = key[len(pattern) : -len(pose)]

    if colour == "WHITE":
        return original

    if finish.startswith("golden") and colour in (
        "GINGER",
        "CREAM",
        "PALEGINGER",
        "DARKGINGER",
        "SIENNA",
        "GOLDEN",
    ):
        return original
    cache = getattr(sprites, "_ww_finish_cache", None)
    if cache is None:
        from collections import OrderedDict

        sprites._ww_finish_cache = cache = OrderedDict()
    identity = (key, finish, getattr(sprites, "_ww_lilac_palette", None))
    if identity in cache:
        cache.move_to_end(identity)
        return cache[identity]
    result = _finish(sprites, original, pattern, colour, pose, finish)
    cache[identity] = result
    if len(cache) > 1024:
        cache.popitem(last=False)
    return result


def _finish(sprites, original, pattern, colour, pose, finish):

    white = sprites.sprites["colours_singleWHITE" + pose]
    golden_colour = (
        "CREAM"
        if colour in ("GREY", "PALEGREY", "LILAC", "FAWN", "CREAM")
        else "GOLDEN"
    )
    ground = (
        sprites.sprites["colours_single" + golden_colour + pose]
        if finish.startswith("golden")
        else white
    )
    smoke = sprites.sprites["colours_smokeBLACK" + pose]
    spine = sprites.sprites["colours_singlestripeBLACK" + pose]
    masks = [
        sprites.sprites[sprites.WHITE_LITTLE_DATA["spritesheet"] + name + pose]
        for name in ("BIB", "BELLY")
    ]
    masks.append(
        sprites.sprites[sprites.WHITE_MID_DATA["spritesheet"] + "BEARD" + pose]
    )
    result = original.copy()
    for x in range(original.get_width()):
        for y in range(original.get_height()):
            old = original.get_at((x, y))
            if not old.a:
                continue
            pos = (x, y)
            pale = ground.get_at(pos)

            if not pale.a:
                pale = (
                    (232, 228, 220, 255)
                    if not finish.startswith("golden")
                    else (220, 174, 105, 255)
                )
            s, d = smoke.get_at(pos), spine.get_at(pos)
            mantle = max(0.0, min(1.0, (78 - sum(s[:3]) / 3) / 52)) if s.a else 0.4
            dorsal = max(0.0, min(1.0, (40 - sum(d[:3]) / 3) / 32)) if d.a else 0.0
            ventral = max(mask.get_at(pos).a for mask in masks) / 255

            strength = {
                "silver_tabby": 0.18,
                "smoke": 0.12,
                "silver_shaded": 0.24,
                "silver_shell": 0.32,
                "golden_shaded": 0.24,
                "golden_shell": 0.32,
            }[finish]
            exposure = (
                (0.4 + 0.6 * (1 - mantle))
                if finish == "smoke"
                else (0.7 + 0.3 * (1 - dorsal))
            )
            strength *= exposure * (1 - 0.35 * ventral)
            rgb = tuple(
                round(old[c] * (1 - strength) + pale[c] * strength) for c in range(3)
            )
            result.set_at(pos, (*rgb, old.a))
    return result

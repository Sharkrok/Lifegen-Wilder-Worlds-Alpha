from copy import deepcopy
from types import SimpleNamespace


def render(saved):
    from scripts.cat.cats import Cat
    from scripts.cat.enums import CatAge, CatGroup
    from scripts.cat.pelts import Pelt
    from scripts.cat.sprites.display_sprites import generate_sprite
    from scripts.cat.sprites.load_sprites import sprites
    from scripts.game_structure import screen_settings

    data = saved["body"]
    try:
        moons = data["moons"]
        if type(moons) is not int or moons < 0:
            return None, "This cat has not been born yet."
        poses = {
            key: data[source]
            for key, source in (
                ("newborn", "sprite_newborn"),
                ("kitten", "sprite_kitten"),
                ("adolescent", "sprite_adolescent"),
                ("adult", "sprite_adult"),
                ("senior", "sprite_senior"),
                ("para_adult", "sprite_para_adult"),
            )
        }
        if any(
            not isinstance(pose, str) or pose not in sprites.POSE_DATA["poses"]
            for pose in poses.values()
        ):
            return None, "The saved portrait is unavailable in this build."
        poses.update(
            {
                "young adult": poses["adult"],
                "senior adult": poses["adult"],
                "para_young": "para_young0",
            }
        )

        pelt = Pelt.__new__(Pelt)
        for target, source in (
            ("name", "pelt_name"),
            ("colour", "pelt_color"),
            ("length", "pelt_length"),
            ("eye_colour", "eye_colour"),
            ("eye_colour2", "eye_colour2"),
            ("white_patches", "white_patches"),
            ("white_patches_tint", "white_patches_tint"),
            ("tortie_base", "tortie_base"),
            ("tortie_colour", "tortie_color"),
            ("tortie_marking", "tortie_marking"),
            ("tortie_pattern", "tortie_pattern"),
            ("vitiligo", "vitiligo"),
            ("points", "points"),
            ("skin", "skin"),
            ("tint", "tint"),
            ("reverse", "reverse"),
        ):
            setattr(pelt, target, deepcopy(data[source]))
        pelt._accessory = tuple(data.get("accessory") or ())
        pelt._inventory = deepcopy(data.get("inventory") or [])
        pelt._scars = tuple(data.get("scars") or ())
        pelt._paralyzed = data["paralyzed"]
        pelt.opacity = data.get("opacity", 100)
        pelt.cat_sprites = poses
        pelt.screen_scale = screen_settings.screen_scale
        pelt.rebuild_sprite = False
        state = saved["state"]
        group = {
            "2": CatGroup.STARCLAN,
            "3": CatGroup.DARK_FOREST,
            "4": CatGroup.UNKNOWN_RESIDENCE,
        }.get(state["group"], CatGroup.PLAYER_CLAN)
        age = next(
            (
                stage
                for stage, bounds in Cat.age_moons.items()
                if bounds[0] <= moons <= bounds[1]
            ),
            CatAge.SENIOR,
        )
        view = SimpleNamespace(
            ID=saved["ID"],
            pelt=pelt,
            age=age,
            dead=state["dead"],
            status=SimpleNamespace(group=group),
            prevent_fading=True,
            not_working=lambda: False,
            history=SimpleNamespace(
                beginning=deepcopy(saved["history"].get("beginning"))
            ),
        )

        return generate_sprite(view, disable_sick_sprite=True), ""
    except (ValueError, TypeError, KeyError, AttributeError, IndexError):
        return None, "The saved portrait is unavailable in this build."

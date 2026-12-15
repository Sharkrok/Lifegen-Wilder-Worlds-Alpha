BASE_COLOURS = frozenset({"CINNAMON", "FAWN"})


def pink_lilac(sprites):

    for sheet in sprites.PELT_DATA["spritesheet"]:
        for index in range(len(sprites.POSE_DATA["poses"])):
            key = sheet + "LILAC" + str(index)
            original = sprites.sprites[key]
            surface = original.copy()
            for x in range(surface.get_width()):
                for y in range(surface.get_height()):
                    colour = original.get_at((x, y))
                    if not colour.a:
                        continue
                    rgb = (colour.r, colour.g, colour.b)

                    weight = min(1.0, max(0.0, (250 - max(rgb)) / 30)) * min(
                        1.0, min(rgb) / 45
                    )
                    shifted = tuple(
                        max(0, min(255, value + round(offset * weight)))
                        for value, offset in zip(rgb, (4, -3, 6))
                    )
                    surface.set_at((x, y), (*shifted, colour.a))
            sprites.sprites[key] = surface
    sprites._ww_lilac_palette = "lilac-pink-v1"


def palette_manifest(path=None):
    import json
    from pathlib import Path

    path = Path(path) if path is not None else Path("sprites/ww-colors-atlases.json")
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data.get("atlases"), dict):
        raise ValueError("Optional artwork needs an atlas mapping")
    return data


def register_pigments(owner, data=None):

    data = palette_manifest() if data is None else data
    colours = frozenset(data.get("registered_pigments", ()))
    if colours - BASE_COLOURS:
        raise ValueError("Unsupported added base pigment")
    required = {
        sheet + colour
        for sheet in owner.pattern_sprite_names.values()
        if sheet is not None
        for colour in colours
    }
    if not required <= data.get("atlases", {}).keys():
        raise ValueError("Added pigment is missing a native pattern atlas")
    for colour in sorted(colours):
        if colour not in owner.all_pelt_colours:
            owner.all_pelt_colours.append(colour)
    owner._ww_inherited_pigments = colours


def install_artwork(owner, *, share_identical=False):
    native = owner.load_all

    def load(self, *args, **kwargs):
        native(self, *args, **kwargs)

        self._ww_finish_cache = None
        self._ww_texture_masks = None
        self._ww_authored_folds = None
        self._ww_authored_fold_points = None
        import base64
        import io
        import pygame

        data = palette_manifest()
        if not data:
            return
        adjustments = data.get("palette_adjustments", [])
        if set(adjustments) - {"lilac-pink-v1"}:
            raise ValueError("Unknown native palette adjustment")
        if data.get("poses") and data["poses"] != self.POSE_DATA["poses"]:
            raise ValueError("Optional artwork pose order differs from native artwork")
        owned = getattr(self, "_ww_colour_keys", set())
        pending = {}
        shared = set()
        for name, encoded in data["atlases"].items():
            atlas = pygame.image.load(
                io.BytesIO(base64.b64decode(encoded, validate=True))
            ).convert_alpha()
            if atlas.get_size() != (150, 450):
                raise ValueError("Unexpected optional atlas dimensions")
            for i in range(len(self.POSE_DATA["poses"])):
                key = name + str(i)
                cell = atlas.subsurface((i % 3 * 50, i // 3 * 50, 50, 50)).copy()
                if not pygame.mask.from_surface(cell, threshold=0).count():
                    raise ValueError("Optional artwork pose is empty: " + key)
                if key in self.sprites and key not in owned:
                    existing = self.sprites[key]
                    if (
                        not share_identical
                        or existing.get_size() != cell.get_size()
                        or pygame.image.tobytes(existing, "RGBA")
                        != pygame.image.tobytes(cell, "RGBA")
                    ):
                        raise ValueError(
                            "Optional artwork would overwrite native sprite: " + key
                        )
                    shared.add(key)
                    continue
                pending[key] = cell

        self.sprites.update(pending)
        owned.update(pending)
        self._ww_colour_keys = owned
        self._ww_colour_shared_keys = frozenset(shared)
        if "lilac-pink-v1" in adjustments:
            pink_lilac(self)
        for colour, info in data.get("colour_metadata", {}).items():
            reference = info["tint_reference"]
            for tints in (self.cat_tints, self.white_patches_tints):
                if reference in tints.get("colour_groups", {}):
                    tints["colour_groups"][colour] = tints["colour_groups"][reference]

    owner.load_all = load

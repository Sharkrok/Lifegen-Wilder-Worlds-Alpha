import os

import ujson
import i18n


class Herb:
    def __init__(self, herb_name):
        self.name: str = herb_name
        self._herb_dict: dict = HERBS.get(self.name, {})

        self._display_dict = self._herb_dict.get("display", {})

        self.expiration: int = self._herb_dict.get("expiration", 1)

    @property
    def singular_display(self):
        return i18n.t(
            f"conditions.herbs.{self.name}",
            count=1,
        )

    @property
    def plural_display(self):
        return i18n.t(
            f"conditions.herbs.{self.name}",
            count=2,
        )

    def get_rarity(self, biome, season) -> int:
        """
        returns rarity of the herb within clan's current biome and season
        """
        return _ww_native_herb_rarity(self._herb_dict, biome, season)


with open(
    os.path.normpath("resources/dicts/herb_info.json"), "r", encoding="utf-8"
) as read_file:
    HERBS = ujson.loads(read_file.read())

from wilder_worlds_core.herb_habitats import rarity as _ww_native_herb_rarity

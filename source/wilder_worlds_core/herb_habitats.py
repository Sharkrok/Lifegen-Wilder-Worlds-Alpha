from copy import deepcopy


COUNTERPARTS = {"desert": "plains", "wetlands": "forest"}


def rarities(info):
    result = deepcopy(info.get("rarity", {}))
    for biome, counterpart in COUNTERPARTS.items():
        if biome not in result and counterpart in result:
            result[biome] = deepcopy(result[counterpart])
    return result


def rarity(info, biome, season):
    return rarities(info).get(str(biome).casefold(), {}).get(str(season).casefold(), 0)

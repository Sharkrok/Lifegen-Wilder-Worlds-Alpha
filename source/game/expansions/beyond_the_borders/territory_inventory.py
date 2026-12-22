def collect(supply, herb, amount, *, key=None):
    if type(amount) is not int or amount < 0 or herb not in supply.base_herb_list:
        raise ValueError("Invalid Clan territory herb collection")
    groups = supply._collected_groups
    key = supply.PLAYER_CLAN_KEY if key is None else key
    if (
        not isinstance(groups, dict)
        or key not in groups
        or not isinstance(groups[key], dict)
    ):
        raise ValueError("Native Clan herb collection bucket needs review")
    stock = groups[key]
    current = stock.get(herb, 0)
    if type(current) is not int or current < 0:
        raise ValueError("Native Clan herb stock needs review")
    if amount:
        stock[herb] = current + amount

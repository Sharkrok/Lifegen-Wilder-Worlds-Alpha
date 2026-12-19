from . import cross_clan_records as records


def born(cat, info, lookup):
    required = {"mother_id", "father_id", "known_to_clans"}
    if (
        not isinstance(info, dict)
        or not required <= set(info)
        or "schema" in info
        or "version" in info
        or type(info["known_to_clans"]) is not bool
    ):
        raise ValueError("Incomplete saved cross-Clan ancestry")
    parents = []
    for key in ("mother_id", "father_id"):
        identifier = info[key]
        if not isinstance(identifier, str) or not identifier:
            raise ValueError("Unsupported ancestry parent")
        parent = lookup(identifier)
        if parent is None:
            raise ValueError("Missing ancestry parent")
        parents.append(parent)
    if parents[0].ID == parents[1].ID or str(cat.ID) in (parents[0].ID, parents[1].ID):
        raise ValueError("Ancestry parent identities contradict the kit")
    native = [getattr(cat, "parent1", None), getattr(cat, "parent2", None)]
    if any(not isinstance(value, str) or not value for value in native) or set(
        native
    ) != {parent.ID for parent in parents}:
        raise ValueError("Native parents disagree with retained cross-Clan ancestry")
    pair = records.find(*parents)
    if pair is None or str(cat.ID) not in pair.get("kit_ids", []):
        raise ValueError("Ancestry kit is absent from its saved pair")
    if info["known_to_clans"] != pair["revealed"]:
        raise ValueError("Kit knowledge disagrees with the current pair disclosure")
    births = pair.get("ww_cross_births", {})
    if not isinstance(births, dict) or any(
        not isinstance(row, dict) or not isinstance(row.get("kit_ids"), list)
        for row in births.values()
    ):
        raise ValueError("Unsupported retained family births")
    receipts = [row for row in births.values() if str(cat.ID) in row["kit_ids"]]
    if len(receipts) > 1:
        raise ValueError("One kit is assigned to multiple births")
    modern = {"mother_group", "father_group", "pair_key", "kit_ids"}
    if not modern.intersection(info):
        if receipts:
            raise ValueError("A modern birth receipt lacks complete kit ancestry")
        return pair
    if not modern <= set(info):
        raise ValueError("Incomplete modern cross-Clan ancestry")
    for key in ("mother_group", "father_group"):
        if not isinstance(info[key], str) or not info[key]:
            raise ValueError("Unsupported conception Clan")
    if info["mother_group"] == info["father_group"]:
        raise ValueError("Cross-Clan conception groups are identical")
    kits = info["kit_ids"]
    if (
        not isinstance(kits, list)
        or not kits
        or any(not isinstance(value, str) or not value for value in kits)
        or len(set(kits)) != len(kits)
        or str(cat.ID) not in kits
    ):
        raise ValueError("Unsupported ancestry litter")
    if info["pair_key"] != pair["key"]:
        raise ValueError("Ancestry pair identity disagrees with the parents")
    if any(
        identifier not in pair.get("kit_ids", []) or lookup(identifier) is None
        for identifier in kits
    ):
        raise ValueError("Ancestry litter disagrees with the saved pair")
    if receipts:
        row = receipts[0]
        if (
            row["mother_id"] != info["mother_id"]
            or row["father_id"] != info["father_id"]
            or row["kit_ids"] != kits
        ):
            raise ValueError("Birth receipt disagrees with ancestry identities")
        for custody in (row.get("custody"), row.get("later_custody")):
            if custody is not None:
                if not isinstance(custody, dict) or any(
                    custody.get(key) != info[key]
                    for key in ("mother_group", "father_group")
                ):
                    raise ValueError("Birth receipt disagrees with conception Clans")
    if "custody_destination" in info:
        destination = info["custody_destination"]
        if not isinstance(destination, str) or destination not in (
            info["mother_group"],
            info["father_group"],
        ):
            raise ValueError("Unsupported historical custody placement")

    return pair


def pair_kits(pair, lookup):
    for identifier in pair.get("kit_ids", []):
        cat = lookup(identifier)
        if cat is None:
            raise ValueError("Missing saved family kit")
        beginning = cat.history.beginning
        if not isinstance(beginning, dict) or "brook_cross_parentage" not in beginning:
            raise ValueError("Pair kit lacks its retained ancestry")
        actual = born(cat, beginning["brook_cross_parentage"], lookup)
        if actual["key"] != pair["key"]:
            raise ValueError("Kit belongs to a different saved family")

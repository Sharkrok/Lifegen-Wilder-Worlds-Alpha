def reconcile(status, game):
    clan = getattr(game, "clan", None)
    if clan is None:
        return False
    primary = getattr(clan, "medicine_cat", None)
    owner = getattr(game, "cat_class", None)
    candidates = [primary] if primary is not None else []
    if owner is not None:
        candidates.extend(owner.all_cats.get(key) for key in clan.med_cat_list)
    departing = next(
        (cat for cat in candidates if cat is not None and cat.status is status), None
    )
    if departing is None:
        return False
    if (
        departing.status.alive_in_player_clan
        and str(departing.status.rank) == "medicine cat"
    ):
        return False
    clan.remove_med_cat(departing)
    from scripts.game_structure.game.switches import Switch, switch_set_value

    switch_set_value(Switch.saved_clan, False)
    return True


def restore_primary(cat, game):

    clan = getattr(game, "clan", None)
    owner = getattr(game, "cat_class", None)
    if (
        clan is None
        or owner is None
        or owner.all_cats.get(getattr(cat, "ID", None)) is not cat
        or clan.medicine_cat is not None
        or cat.dead
        or cat.faded
        or not cat.status.alive_in_player_clan
        or str(cat.status.rank) != "medicine cat"
    ):
        return False
    clan.add_cat(cat)
    clan.new_medicine_cat(cat)
    from scripts.game_structure.game.switches import Switch, switch_set_value

    switch_set_value(Switch.saved_clan, False)
    return True


KEY = "ww_medicine_offices"


def eligible(clan, owner):
    result = {}
    for identifier, cat in owner.all_cats.items():
        if not isinstance(identifier, str) or identifier != str(cat.ID):
            raise ValueError("Medicine office identities need review")
        if (
            not cat.dead
            and not getattr(cat, "faded", False)
            and cat.status.alive_in_player_clan
            and str(cat.status.rank) == "medicine cat"
        ):
            result[identifier] = cat
    return result


def primary_id(clan, eligible):
    primary = getattr(clan, "medicine_cat", None)
    if primary is None:
        return None
    identifier = str(primary.ID)
    if eligible.get(identifier) is not primary:
        raise ValueError("Primary medicine office needs review")
    return identifier


def review_record(record, clan, owner):
    actual = eligible(clan, owner)
    primary = primary_id(clan, actual)
    if (
        not isinstance(record, dict)
        or type(record.get("schema")) is not int
        or record["schema"] != 1
        or record.get("primary") != primary
        or not isinstance(record.get("medics"), list)
        or any(not isinstance(value, str) or not value for value in record["medics"])
        or len(record["medics"]) != len(set(record["medics"]))
        or set(record["medics"]) != set(actual)
        or primary is not None
        and (not record["medics"] or record["medics"][0] != primary)
    ):
        raise ValueError("Saved medicine office roster needs review")
    return record


def save_record(clan, owner):

    from copy import deepcopy

    original = getattr(clan, "_ww_medicine_office_record", None)
    result = deepcopy(original) if isinstance(original, dict) else {}
    synchronize(clan, owner, clan.med_cat_list)
    result.update(
        schema=1,
        primary=primary_id(clan, eligible(clan, owner)),
        medics=list(clan.med_cat_list),
    )
    review_record(result, clan, owner)
    if clan.med_cat_number != len(clan.med_cat_list):
        raise ValueError("Medicine office count needs review")
    return result


def created(cats, owner, game):

    clan = getattr(game, "clan", None)
    if clan is None:
        return
    for cat in cats:
        if (
            owner.all_cats.get(cat.ID) is cat
            and not cat.dead
            and not cat.faded
            and not getattr(cat, "example", False)
            and cat.status.alive_in_player_clan
            and str(cat.status.rank) == "medicine cat"
            and cat.ID not in clan.med_cat_list
        ):
            clan.new_medicine_cat(cat)


def restore_record(record, clan, owner):

    from copy import deepcopy

    if record is not None and (
        not isinstance(record, dict) or record.get("schema", 1) != 1
    ):
        raise ValueError("Saved medicine office roster version needs review")
    result = deepcopy(record) if record is not None else {}
    preferred = result.get("medics", clan.med_cat_list)
    if not isinstance(preferred, list):
        preferred = clan.med_cat_list
    synchronize(clan, owner, preferred)
    result.update(schema=1, primary=primary_id(clan, eligible(clan, owner)),
                  medics=list(clan.med_cat_list))
    review_record(result, clan, owner)
    clan.med_cat_list[:] = result["medics"]
    clan.med_cat_number = len(result["medics"])
    clan._ww_medicine_office_record = result
    return result



def synchronize(clan, owner, preferred):
    actual = eligible(clan, owner)
    primary = getattr(clan.medicine_cat, "ID", None)
    order = [primary, *preferred, *clan.clan_cats, *actual]
    identifiers = list(dict.fromkeys(value for value in order
                                     if isinstance(value, str) and value in actual))
    clan.med_cat_list[:] = identifiers
    clan.med_cat_number = len(identifiers)
    clan.medicine_cat = actual[identifiers[0]] if identifiers else None

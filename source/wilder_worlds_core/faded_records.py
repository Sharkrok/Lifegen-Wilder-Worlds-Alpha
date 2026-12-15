import re


def parse_ids(value):
    if not isinstance(value, str):
        raise ValueError("Unsupported archived cat listing")
    values = value.split(",") if value else []
    if any(
        re.fullmatch(r"[0-9]{1,80}", identifier) is None for identifier in values
    ) or len(set(values)) != len(values):
        raise ValueError("Invalid or duplicated archived cat identity")
    return values


def ordered_ids(values):
    values = list(values)
    if any(not isinstance(value, str) or not value for value in values):
        raise ValueError("Unsupported archived cat identity")
    parse_ids(",".join(values))
    return sorted(values, key=lambda identifier: (len(identifier), identifier))

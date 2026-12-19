from .faded_records import parse_ids


def restore(saved, registered, current):
    identifiers = parse_ids(saved)
    if (
        not isinstance(current, list)
        or len(current) != len(set(current))
        or set(current) != set(identifiers)
        or any(identifier not in registered for identifier in identifiers)
    ):
        raise ValueError("The loaded Clan roster identities changed")

    current[:] = identifiers

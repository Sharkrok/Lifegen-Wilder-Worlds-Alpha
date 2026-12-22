from .faded_records import parse_ids


def restore(saved, registered, current, *, generated_guides=(), archived_ids=()):
    identifiers = parse_ids(saved)
    archived = set(archived_ids)
    identifiers = [identifier for identifier in identifiers if identifier in registered or identifier not in archived]
    generated = list(generated_guides)
    if any(not isinstance(identifier, str) for identifier in generated):
        raise ValueError("Invalid replacement guide identity")
    identifiers = parse_ids(",".join(identifiers + generated))
    if (
        not isinstance(current, list)
        or len(current) != len(set(current))
        or set(current) != set(identifiers)
        or any(identifier not in registered for identifier in identifiers)
    ):
        raise ValueError("The loaded Clan roster identities changed")

    current[:] = identifiers

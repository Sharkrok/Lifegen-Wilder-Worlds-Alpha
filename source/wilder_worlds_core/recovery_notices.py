from copy import deepcopy


def _conditions(cat):
    return (
        {
            name: (row.get("severity"), row.get("complication"))
            for name, row in cat.illnesses.items()
        },
        {
            name: (row.get("severity"), row.get("complication"))
            for name, row in cat.injuries.items()
        },
    )


def capture(game, cat):
    from .leader_lives import counter

    return dict(
        conditions=_conditions(cat),
        permanent=deepcopy(cat.permanent_condition),
        scars=tuple(cat.pelt.scars),
        lives=counter(cat, game).remaining if cat.status.is_leader else None,
    )


def combine(game, cat, before, event_start, herb_start):

    from .leader_lives import counter

    if (
        cat.dead
        or before["permanent"] != cat.permanent_condition
        or before["scars"] != tuple(cat.pelt.scars)
        or before["lives"]
        != (counter(cat, game).remaining if cat.status.is_leader else None)
    ):
        return False
    current = _conditions(cat)
    resolved = []
    for previous, remaining in zip(before["conditions"], current):
        if remaining.keys() - previous.keys():
            return False
        if any(previous[name] != signature for name, signature in remaining.items()):
            return False
        resolved.extend(previous.keys() - remaining.keys())
    if len(resolved) < 2 or "grief stricken" in resolved:
        return False
    events = game.cur_events_list[event_start:]
    notices = game.herb_events_list[herb_start:]
    if (
        not events
        or len(notices) != len(resolved)
        or any(not isinstance(notice, str) for notice in notices)
    ):
        return False
    first = events[0]
    metadata = getattr(first, "_ww_event_unknown_fields", {})
    roles = {}
    for event in events:
        if (
            event.types != ["health"]
            or event.cats_involved != [cat.ID]
            or not isinstance(event.text, str)
            or type(event.cat_dict) is not dict
            or getattr(event, "_ww_event_unknown_fields", {}) != metadata
            or getattr(event, "_ww_unresolved_cat_dict", {})
        ):
            return False
        if any(actor is not cat for actor in event.cat_dict.values()):
            return False
        roles.update(event.cat_dict)
    messages = [event.text.strip() for event in events]
    if " ".join(messages) != " ".join(str(notice).strip() for notice in notices):
        return False
    text = "<br>".join(messages)
    first.text = text
    first.cat_dict.update(roles)

    first._ww_combined_recovery = True
    game.cur_events_list[event_start:] = [first]
    log = game.herb_events_list
    replace = getattr(log, "replace_notice", log.__setitem__)
    replace(herb_start, text)
    del log[herb_start + 1 :]
    return True

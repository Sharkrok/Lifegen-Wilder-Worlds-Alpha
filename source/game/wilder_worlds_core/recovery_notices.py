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

# Scar rolls can leave a lasting injury even when the original wound
# doesn't list that outcome. Keep the wound-specific lines where we have them.
_SCAR_TEXT = {
    "weak leg": "m_c still limps on one leg.",
    "twisted leg": "One of m_c's legs has healed at an odd angle.",
    "lost a leg": "m_c is learning to walk on three legs.",
    "lost their tail": "m_c is getting used to balancing without a full tail.",
    "one bad eye": "m_c can barely see out of one eye.",
    "failing eyesight": "m_c is having more and more trouble seeing.",
    "blind": "m_c can no longer see.",
    "partial hearing loss": "m_c has trouble hearing quiet sounds.",
    "deaf": "m_c can no longer hear.",
    "damaged throat": "m_c's voice still sounds rough.",
}


def permanent_text(strings, injury, condition, locale):
    lines = strings.get(injury, {}).get(condition)
    if lines:
        return lines
    if locale != "en":
        raise KeyError(condition)
    if injury == "cat bite" and condition == "weak leg":
        return ["The bite has healed, but m_c still has trouble putting weight on one leg."]
    return [_SCAR_TEXT[condition]]


def birth_text(patient, cats, text, locale):
    if locale != "en":
        return text
    from .parentage_visibility import display_blood

    # A recovery alone doesn't tell the Clan who the kits belong to.
    start = patient.injuries["recovering from birth"].get("moon_start")
    if start is not None:
        for kit in cats.values():
            if patient.ID not in (kit.parent1, kit.parent2):
                continue
            beginning = getattr(kit.history, "beginning", None) or {}
            news = beginning.get("ww_litter_news") or {}
            if (
                news.get("kind") == "birth"
                and news.get("moon") == start
                and patient.ID in news.get("parents", ())
                and kit.ID in news.get("members", ())
                and "brook_secret_birth" not in beginning
                and patient.ID in display_blood(kit)
            ):
                return text
    return "m_c has regained {PRONOUN/m_c/poss} strength."


def hide_remote_notices(game, patient, event_start, herb_start):
    # The other Clan still gets treatment. Only its routine medical updates
    # stay out of our feed. A death has its own reporting rules.
    def private(event):
        if getattr(event, "types", None) != ["health"]:
            return False
        actors = getattr(event, "cat_dict", None) or {}
        if "m_c" in actors:
            return actors["m_c"] is patient
        return getattr(event, "cats_involved", [])[:1] == [patient.ID]

    del game.herb_events_list[herb_start:]
    events = game.cur_events_list
    events[event_start:] = [event for event in events[event_start:] if not private(event)]

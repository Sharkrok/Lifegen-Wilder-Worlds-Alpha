from collections import Counter

WITNESS = "interwoven_private_witness"
COUPLE = "interwoven_private_couple"
ACTOR = "interwoven_private_actor"
RESCUE_KINDS = frozenset(("enemy_rescue_secret_romance", "cross_clan_rescue_affection"))
OUTSIDER_KINDS = frozenset(
    (
        "outsider_mates",
        "outsider_mate_ended",
        "outsider_mate_meeting",
        "cross_clan_manual_mate_ended",
    )
)
WITNESS_KINDS = frozenset(
    (
        "cross_clan_secret_meeting_discovered",
        "cross_clan_witness_kept_secret",
        "cross_clan_gathering_suspicion",
        "local_mate_suspicion",
        "local_mate_discovery",
    )
)


def private_tag(kind, details):
    if kind == "private_family_question":
        return ACTOR
    if kind == "weekly_private_meeting" and details.get("meeting_succeeded") is False:
        return ACTOR
    if kind in OUTSIDER_KINDS:
        return COUPLE
    if kind in RESCUE_KINDS:
        return COUPLE
    if kind in WITNESS_KINDS:
        return WITNESS
    if kind in (
        "secret_cross_clan_mates",
        "local_romantic_meeting",
        "weekly_private_meeting",
        "weekly_private_departure",
    ) or (
        kind == "cross_clan_secret_meeting" and details.get("known_to_clans") is False
    ):
        return COUPLE
    return None


def audience(tag, identifiers):
    if tag == ACTOR:
        return identifiers[:1]
    if tag == WITNESS:
        return identifiers[2:] if len(identifiers) == 3 else ()
    return identifiers if len(identifiers) == 2 else ()


def _legacy_tag(text):

    if not isinstance(text, str):
        return None
    if " meeting secretly at the border. For now, only the witness knows;" in text or (
        " chooses to keep " in text and "'s meetings secret." in text
    ):
        return WITNESS
    if " Their meeting remains secret." in text or text.endswith(
        (
            "secret cross-Clan mates, keeping their bond from both Clans.",
            'presses close. "Let’s keep it between us for now."',
        )
    ):
        return COUPLE
    return None


def _visible(text, types, identifiers, viewer):
    if ACTOR in types:
        tag = ACTOR
    elif WITNESS in types:
        tag = WITNESS
    elif COUPLE in types:
        tag = COUPLE
    else:
        tag = (
            _legacy_tag(text)
            if {"relation", "other_clans", "misc"} <= set(types)
            else None
        )
    return tag is None or (
        viewer is not None and str(viewer.ID) in audience(tag, identifiers)
    )


def visible_event(event, viewer):
    return _visible(event.text, event.types, event.cats_involved, viewer)


def visible_journal(row, viewer):
    return _visible(row["text"], row.get("types", ()), row.get("cats", ()), viewer)


def visible_history(row, viewer):
    if not isinstance(row, dict):
        return True
    tag = private_tag(row.get("kind"), row.get("details") or {})
    return tag is None or (
        viewer is not None and str(viewer.ID) in audience(tag, row.get("involved", ()))
    )


def courtship_log_line(story, changes):
    labels = {
        "like": "affection",
        "respect": "respect",
        "trust": "trust",
        "comfort": "comfort",
        "romance": "romantic interest",
    }
    effects = ", ".join(
        f"{labels[name]} {delta:+}" for name, delta in changes.items() if delta
    )
    return story + (" " + effects + "." if effects else "")


def visible_relationship_log(relationship, viewer):
    first, second = relationship.cat_from, relationship.cat_to
    participants = {str(first.ID), str(second.ID)}
    if viewer is not None and str(viewer.ID) in participants:
        return list(relationship.log)

    private = Counter()
    beginning = first.history.beginning or {}
    rows = beginning.get("brook_life_events", ()) if isinstance(beginning, dict) else ()
    for row in rows:
        if not isinstance(row, dict) or row.get(
            "kind"
        ) not in RESCUE_KINDS | OUTSIDER_KINDS | {
            "cross_clan_secret_meeting",
            "weekly_private_meeting",
        }:
            continue
        text, identifiers, details = (
            row.get(field) for field in ("text", "involved", "details")
        )
        if (
            not isinstance(text, str)
            or not isinstance(identifiers, list)
            or set(identifiers) != participants
            or not isinstance(details, dict)
            or (
                row["kind"]
                not in RESCUE_KINDS | OUTSIDER_KINDS | {"weekly_private_meeting"}
                and details.get("known_to_clans") is not False
            )
        ):
            continue
        if row["kind"] in OUTSIDER_KINDS:
            if details.get("private") is True:
                private[text.rstrip()] += 1
            continue
        if row["kind"] in RESCUE_KINDS:
            actual = details.get("relationship_changes", {}).get(str(first.ID), {})
            private[courtship_log_line(text.rstrip(), actual)] += 1
            continue
        if row["kind"] == "weekly_private_meeting":
            story = details.get("relationship_story")
            if isinstance(story, str):
                actual = details.get("relationship_changes", {}).get(str(first.ID), {})
                private[courtship_log_line(story, actual)] += 1
            continue
        story, separator, _ = text.partition(" Their meeting remains secret.")
        if separator:
            actual = details.get("relationship_changes", {}).get(str(first.ID), {})
            private[courtship_log_line(story.rstrip(".") + ".", actual)] += 1

    visible = []
    for line in relationship.log:
        if private[line]:
            private[line] -= 1
        else:
            visible.append(line)
    return visible

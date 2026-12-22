from collections import Counter
from wilder_worlds_core.social_residence import HOME_REACTION, MOVING_ON

WITNESS = "interwoven_private_witness"
COUPLE = "interwoven_private_couple"
ACTOR = "interwoven_private_actor"
HOUSEHOLD = "interwoven_private_mates"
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


def mate_ids(cat, game, owner, *, editable=False, former=False):
    from wilder_worlds_core.relationship_knowledge import visible_mates

    known = visible_mates(cat, game, owner, former=former)
    return [
        identifier for identifier in known
        if (not editable or identifier in cat.mate)
        and (other := owner.all_cats.get(identifier)) is not None
        and not getattr(other, "faded", False)
    ]


def known_mates(cat, *, editable=False, former=False):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game

    return mate_ids(cat, game, Cat, editable=editable, former=former)


def known_offspring(parent, partner=None):
    from integration.core_features.family_visibility import display_blood_parents, display_edges, family_inheritance
    from scripts.cat.cats import Cat

    children = family_inheritance(parent).get_children()
    if not children:
        return []
    hidden = display_edges(Cat.all_cats)
    result = []
    for identifier in children:
        child = Cat.fetch_cat(identifier)
        if not isinstance(child, Cat):
            continue
        parents = (*display_blood_parents(child, hidden), *child.adoptive_parents)
        if parent.ID in parents and (partner is None or partner.ID in parents):
            result.append(child)
    return result


def private_tag(kind, details):
    if kind == "cross_clan_mate_reaction":
        return HOME_REACTION
    if kind == "private_mate_reaction":
        return HOUSEHOLD
    if kind == "private_family_question":
        return ACTOR
    if kind == "weekly_private_meeting" and details.get("meeting_succeeded") is False:
        return ACTOR
    if kind == "cross_clan_first_encounter":
        return COUPLE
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
    if tag == HOME_REACTION:
        return identifiers[:2] if len(identifiers) == 3 else ()
    if tag == HOUSEHOLD:
        return identifiers if len(identifiers) == 3 else ()
    if tag == ACTOR:
        return identifiers[:1]
    if tag == WITNESS:
        return identifiers[2:] if len(identifiers) == 3 else ()
    return identifiers if len(identifiers) == 2 else ()


def _encounter(text):
    # A first encounter belongs to the two cats. Older saves omitted the
    # audience tag but retained both Clan labels and the original scene.
    if not isinstance(text, str) or "Clan and " not in text or text.count(" of ") < 2:
        return False
    from .courtship_scenes import ENCOUNTERS, wording

    return any("Clan " + wording(scene) + end in text
               for scene in ENCOUNTERS for end in (".", " in "))


def _legacy_tag(text):

    if not isinstance(text, str):
        return None
    if _encounter(text):
        return COUPLE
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
    if MOVING_ON in types or (
        "relation" in types and text == "m_c will always love r_c, but has decided to move on."
    ):
        from scripts.cat.cats import Cat
        from scripts.game_structure import game
        from .company_confidences import mate_known

        if viewer is None or len(identifiers) != 2:
            return False
        first, second = (Cat.all_cats.get(key) for key in identifiers)
        return first is not None and second is not None and mate_known(first, second, viewer, Cat, game)
    if HOME_REACTION in types:
        tag = HOME_REACTION
    elif HOUSEHOLD in types:
        tag = HOUSEHOLD
    elif ACTOR in types:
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
    from wilder_worlds_core.relationship_accounts import visible_relationship_log as personal_log

    first, second = relationship.cat_from, relationship.cat_to
    participants = {str(first.ID), str(second.ID)}
    if viewer is not None and str(viewer.ID) in participants:
        return personal_log(relationship, viewer)

    private = Counter()
    beginning = first.history.beginning or {}
    rows = beginning.get("brook_life_events", ()) if isinstance(beginning, dict) else ()
    for row in rows:
        if not isinstance(row, dict) or row.get(
            "kind"
        ) not in RESCUE_KINDS | OUTSIDER_KINDS | {
            "cross_clan_secret_meeting",
            "cross_clan_first_encounter",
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
                not in RESCUE_KINDS | OUTSIDER_KINDS | {"weekly_private_meeting", "cross_clan_first_encounter"}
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
        if row["kind"] == "cross_clan_first_encounter":
            story = details.get("relationship_story")
            if not isinstance(story, str):
                # Before relationship_story was retained, the same sentence
                # was logged without the two Clan labels.
                from .courtship_scenes import ENCOUNTERS, wording
                scene = details.get("scene")
                if scene in ENCOUNTERS:
                    words = wording(scene)
                    _, sep, tail = text.partition("Clan " + words)
                    if sep:
                        ending = words + tail.rstrip().removesuffix(" An unexpected attraction lingers after they part.")
                        story = next((line.split(ending)[0] + ending for line in relationship.log
                                      if isinstance(line, str) and ending in line), None)
            if isinstance(story, str):
                actual = details.get("relationship_changes", {}).get(str(first.ID), {})
                private[courtship_log_line(story, actual)] += 1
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
    return personal_log(relationship, viewer, visible)

from copy import deepcopy
from hashlib import sha256
from html import unescape
import re

from .hearing_jurisdiction import current_group, member
from .leader_event_deaths import misleading_outsider_notice
from .services import optional_callback

FIELD = "ww_leader_event_audience"
PRIVATE = "ww_private_leader_life"
READER = "native.leader.private-notice-visible"
LEGACY_PRIVATE = re.compile(
    r"During a private meeting near the border, .+ tells .+ that .+ "
    r"lost (?:one life|[2-9] lives) from .+\. .+ survived, and asks that the news stay between them\."
)


def text(value):
    return (
        "\n".join(value)
        if isinstance(value, list) and all(isinstance(p, str) for p in value)
        else value
    )


def annotate(source, event, owner, game):
    # A surviving leader's life count and a secret killing have their own audiences.
    losses = getattr(source, "_ww_life_changes", {})
    if (losses and all(change.get("after") == 0 for change in losses.values())
            and set(getattr(source, "sub_type", ()) or ()) <= {"old_age", "war", "mass_death"}
            and "murder" not in str(source.event_id).lower()
            and "lost" not in (getattr(source, "tags", ()) or ())):
        from .event_records import share_death_scene

        share_death_scene(game, event, [owner.all_cats.get(key) for key in losses])

    cat = source.main_cat
    if getattr(source, "event_id", None) in {
        "gen_misc_any_leader2", "gen_misc_murderreveal_leader", "gen_misc_murderreveal_any13",
        "gen_misc_hiddenmurderreveal_medcat1",
    }:
        from .event_records import clan_announcement
        from .hearing_jurisdiction import official

        speaker = source.random_cat if source.event_id == "gen_misc_hiddenmurderreveal_medcat1" else cat
        group = current_group(speaker, game.clan)
        if group and any(official(owner, game.clan, group, role) is speaker for role in ("leader", "deputy")):
            clan_announcement(event, game, group)
    if (
        cat is None
        or owner.all_cats.get(str(cat.ID)) is not cat
        or cat.dead
        or source.r_c
        or source.random_cat is not None
        or source.victim_cat is not None
        or source.new_cats
        or source.multi_cat_objects
        or set(event.cats_involved) != {cat.ID}
    ):
        return
    changes = getattr(source, "_ww_life_changes", {})
    row = changes.get(cat.ID)
    if (
        set(changes) != {cat.ID}
        or not row
        or row.get("leader") is not True
        or row.get("recorded") is not True
        or type(row.get("before")) is not int
        or type(row.get("after")) is not int
        or not 0 < row["after"] < row["before"] <= 9
    ):
        return
    group, rendered = current_group(cat, game.clan), text(event.text)
    if group is None or not isinstance(rendered, str):
        return
    readers = sorted(str(c.ID) for c in owner.all_cats.values() if member(c, group))
    extra = getattr(event, "_ww_event_unknown_fields", {})
    event._ww_event_unknown_fields = {
        **extra,
        FIELD: dict(
            schema=1,
            source=str(source.event_id),
            subject=str(cat.ID),
            readers=readers,
            text_sha256=sha256(rendered.encode("utf-8")).hexdigest(),
        ),
    }


def permitted(value, rendered, viewer):
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "source", "subject", "readers", "text_sha256"}
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or any(
            not isinstance(value[k], str) or not value[k] for k in ("source", "subject")
        )
        or not isinstance(value["readers"], list)
        or not value["readers"]
        or any(not isinstance(i, str) or not i for i in value["readers"])
        or len(value["readers"]) != len(set(value["readers"]))
        or not isinstance(rendered, str)
        or value["text_sha256"] != sha256(rendered.encode("utf-8")).hexdigest()
    ):
        return False
    return viewer is not None and str(viewer.ID) in value["readers"]


def visible(rendered, extra, game):
    viewer = game.clan.your_cat
    if FIELD in extra and not permitted(extra[FIELD], rendered, viewer):
        return False
    if (
        PRIVATE in extra
        or isinstance(rendered, str)
        and LEGACY_PRIVATE.fullmatch(rendered.strip())
    ):
        provider = optional_callback(game, READER)
        return bool(
            provider is not None and provider(rendered, extra.get(PRIVATE), viewer)
        )
    return True


def legacy_counter(event, game):

    if "birth_death" not in event.types or FIELD in getattr(
        event, "_ww_event_unknown_fields", {}
    ):
        return False
    from scripts.cat.cats import Cat
    from .leader_privacy import foreign

    cat = getattr(event, "cat_dict", {}).get("m_c")
    identifiers = getattr(event, "cats_involved", ())
    if cat is None and len(identifiers) == 1:
        cat = Cat.all_cats.get(str(identifiers[0]))
    if cat is None or not foreign(cat, game):
        return False
    return counter_suffix(text(event.text))


def counter_suffix(rendered):

    if not isinstance(rendered, str):
        return False
    plain = unescape(re.sub(r"<[^>]*>", "", rendered)).strip()
    import i18n

    for count in range(1, 10):
        suffix = i18n.t("cat.history.leader_lives_left_sc", count=count)
        if plain == suffix or plain.endswith(" " + suffix):
            return True
    return False


def public_news(event):
    # A saved notice can have its audience attached before its text is rebuilt.
    extra = getattr(event, "_ww_event_unknown_fields", None) or {}
    if FIELD in extra or PRIVATE in extra:
        return False
    rendered = text(getattr(event, "text", None))
    if not isinstance(rendered, str) or not rendered.strip():
        return False
    return not (
        LEGACY_PRIVATE.fullmatch(rendered.strip())
        or "birth_death" in (getattr(event, "types", None) or ())
        and counter_suffix(rendered)
    )


def visible_event(event, game):
    return (
        not misleading_outsider_notice(event)
        and not legacy_counter(event, game)
        and visible(
            text(event.text), getattr(event, "_ww_event_unknown_fields", {}), game
        )
    )


def visible_journal(row, game):

    from types import SimpleNamespace
    from scripts.cat.cats import Cat
    from .journal_readers import can_read

    if not can_read(row, game.clan.your_cat):
        return False

    subject = Cat.all_cats.get(str(row.get("roles", {}).get("m_c")))
    event = SimpleNamespace(
        text=row["text"],
        types=row.get("types", ()),
        cat_dict={"m_c": subject},
        cats_involved=row.get("cats", ()),
        _ww_event_unknown_fields=row,
    )
    return visible_event(event, game)


def archive(events, rows, clan=None):
    from .journal_readers import remember
    from .nursery_patrols import duplicate, young
    sources = [e for e in events if isinstance(text(e.text), str)]
    if len(sources) != len(rows):
        raise ValueError("The native leader-news journal boundary changed")
    for event, row in zip(sources, rows):
        extra = getattr(event, "_ww_event_unknown_fields", {})
        viewer = getattr(clan, "your_cat", None)
        if young(viewer) and duplicate(event.types, extra, event.text):
            row["ww_nursery_viewer"] = str(viewer.ID)
        for field in (FIELD, PRIVATE, "ww_faith_viewer", "ww_outing_kind"):
            if field in extra:
                row[field] = deepcopy(extra[field])
        if row.get("category") == "Event" and clan is not None:
            remember(event, row, clan)

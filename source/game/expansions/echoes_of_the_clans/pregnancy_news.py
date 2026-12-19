from copy import deepcopy

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.hearing_jurisdiction import current_group

FIELD = "ww_public_pregnancy"


def tick(clan):
    return Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None)).tick


def public(event):
    kinds = getattr(event, "types", ())
    return (
        "birth_death" in kinds
        and not any("private" in str(kind) for kind in kinds)
        and not getattr(event, "_brook_private_news", False)
        and not getattr(event, "_ww_private_death_delivery", None)
    )


def valid(value, current):
    return (
        isinstance(value, dict)
        and set(value) == {"schema", "subject", "group", "onset"}
        and type(value["schema"]) is int
        and value["schema"] == 1
        and isinstance(value["subject"], str)
        and bool(value["subject"])
        and isinstance(value["group"], str)
        and bool(value["group"])
        and type(value["onset"]) is int
        and 0 <= value["onset"] <= current
    )


def annotate(event, owner, game, clan):

    if clan is not game.clan or not public(event):
        return
    subject = getattr(event, "cat_dict", {}).get("m_c")
    identifier = str(getattr(subject, "ID", subject))
    cat = owner.all_cats.get(identifier)
    if (
        cat is None
        or identifier not in clan.pregnancy_data
        or identifier not in event.cats_involved
    ):
        return
    group = current_group(cat, clan)
    if group is None:
        return
    extra = getattr(event, "_ww_event_unknown_fields", {})
    event._ww_event_unknown_fields = {
        **extra,
        FIELD: dict(schema=1, subject=identifier, group=group, onset=tick(clan)),
    }


def _text(event):
    value = event.text
    return (
        "\n".join(part for part in value if isinstance(part, str))
        if isinstance(value, list)
        else value
    )


def archive(events, rows, cats, clan):

    sources = [event for event in events if isinstance(_text(event), str)]
    if len(sources) != len(rows):
        raise ValueError("The native pregnancy journal boundary changed.")
    current = tick(clan)
    for event, row in zip(sources, rows):
        value = getattr(event, "_ww_event_unknown_fields", {}).get(FIELD)
        if value is None or not public(event):
            continue
        if not valid(value, current):
            raise ValueError("The public pregnancy source needs review.")
        if (
            row["text"] != _text(event)
            or row.get("roles", {}).get("m_c") != value["subject"]
            or value["subject"] not in row["cats"]
            or value["subject"] not in cats
        ):
            raise ValueError("The public pregnancy subject changed.")
        row[FIELD] = deepcopy(value)


def live_rows(owner, game):

    rows = []
    for event in tuple(getattr(game, "cur_events_list", ())):
        if FIELD not in getattr(event, "_ww_event_unknown_fields", {}) or not public(
            event
        ):
            continue
        subject = getattr(event, "cat_dict", {}).get("m_c")
        row = dict(
            text=_text(event),
            types=list(event.types),
            cats=list(event.cats_involved),
            roles={"m_c": str(getattr(subject, "ID", subject))},
        )
        archive([event], [row], owner.all_cats, game.clan)
        rows.append(row)
    return rows


def collect(owner, game, facts, announced):
    journal = getattr(game.clan, "_ww_journal", None)
    if journal is None or journal.error:
        return
    current = tick(game.clan)
    with journal.lock:
        rows = (*journal.records.values(), *live_rows(owner, game))
        for row in rows:
            value = row.get(FIELD)
            if value is None:
                continue
            if not valid(value, current):
                raise ValueError("The saved public pregnancy notice needs review.")
            identifier, group, onset = (
                value[key] for key in ("subject", "group", "onset")
            )
            kinds = row.get("types", ())
            if (
                "birth_death" not in kinds
                or any("private" in str(kind) for kind in kinds)
                or row.get("roles", {}).get("m_c") != identifier
                or identifier not in row.get("cats", ())
            ):
                continue
            cat = owner.all_cats.get(identifier)
            pregnancy = game.clan.pregnancy_data.get(identifier)
            gestation = (
                pregnancy.get("ww_weekly_gestation")
                if isinstance(pregnancy, dict)
                else None
            )
            if (
                cat is None
                or cat.dead
                or getattr(cat, "faded", False)
                or current_group(cat, game.clan) != group
                or not isinstance(gestation, dict)
                or gestation.get("onset") != onset
            ):
                continue
            key = f"public_pregnancy|{identifier}|{onset}"
            if key in announced:
                continue
            text = f"{cat.name} is expecting kits."
            if not any(
                fact["group"] == group
                and fact["text"] == text
                and identifier in fact.get("ids", ())
                for fact in facts
            ):
                facts.append(
                    dict(
                        group=group,
                        text=text,
                        key=key,
                        ids=[identifier],
                        moon=game.clan.age,
                    )
                )
            announced.append(key)

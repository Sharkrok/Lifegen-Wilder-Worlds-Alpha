from copy import deepcopy
from html import escape
from .hearing_jurisdiction import current_group, member
from .services import optional_callback
from integration.quarter_moon.clock import Calendar

VISIBILITY = "hub_report"
WEATHER = "ww_weekly_weather"
LABELS = {
    "fair": ("Fair", "Dry paths"),
    "cloud": ("Cloudy", "Dry paths"),
    "rain": ("Rain", "Wet ground"),
    "snow": ("Snow", "Frozen ground"),
    "freeze": ("Freezing", "Icy ground"),
}


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def weather(game):
    from .weekly_weather import current

    try:
        row = current(game, current_group(game.clan.your_cat, game.clan))
    except ValueError:
        return "<b>Weather</b><br>Record unavailable"
    if row is None:
        return "<b>Weather</b><br>Not recorded yet"
    kind, ground = LABELS[row["kind"]]
    if row.get("wind") in ("breeze", "gusts"):
        kind += " • " + ("breezy" if row["wind"] == "breeze" else "gusty")
    return "<b>Weather</b><br>" + kind + "<br>" + ground


def weather_event(event):
    return isinstance(getattr(event, "_ww_event_unknown_fields", {}).get(WEATHER), dict)


def recipients(group, owner, game):
    away = optional_callback(game, "native.camp.away_on_journey")
    return [
        str(cat.ID)
        for cat in owner.all_cats.values()
        if member(cat, group) and cat.in_camp and not (away and away(cat))
    ]


def attach(game, patrol, record, participants, *, owner=None):

    if owner is None:
        from scripts.cat.cats import Cat as owner
    from .patrol_evidence import review

    public = record["patrol"].get("public_report")
    observers = [str(cat.ID) for cat in participants]
    metadata = dict(
        schema=1, observers=observers, activity=None, delivered_tick=tick(game)
    )
    binding = getattr(patrol, "_ww_week_activity", None)
    if isinstance(binding, dict):
        metadata["activity"] = binding.get("id")
    if public is not None:
        review(public)
        from .coastal_patrols import body_report

        if public["public"] or body_report(public):
            metadata["observers"] = list(
                dict.fromkeys(observers + recipients(public["group"], owner, game))
            )
    record["patrol"][VISIBILITY] = metadata


def receive_returned(game, owner):

    state = getattr(game.clan, "_ww_journal", None)
    if state is None or state.error or state.save_error:
        return
    from .patrol_evidence import review

    now = tick(game)
    audiences = {}
    for record in state.records.values():
        patrol = record.get("patrol", {})
        public = patrol.get("public_report")
        if (
            not isinstance(public, dict)
            or public.get("moon", -1) * 4 + public.get("week", -1) != now - 1
        ):
            continue
        review(public)
        from .coastal_patrols import body_report

        if not public["public"] and not body_report(public):
            continue
        group = public["group"]
        if group not in audiences:
            audiences[group] = recipients(group, owner, game)
        people = audiences[group]
        if not people:
            continue
        metadata = patrol.get(VISIBILITY)
        if metadata is None:
            metadata = dict(
                schema=1,
                observers=[cat["id"] for cat in public["participants"]],
                activity=None,
            )
            patrol[VISIBILITY] = metadata
        metadata["observers"] = list(dict.fromkeys(metadata["observers"] + people))
        metadata["delivered_tick"] = now
        state.dirty = True
    from .border_reports import receive_returned as receive_border_accounts

    receive_border_accounts(owner, game)


def known(row, viewer):
    metadata = row.get("patrol", {}).get(VISIBILITY)
    if metadata is None:
        public = row.get("patrol", {}).get("public_report")
        if not isinstance(public, dict):
            return False
        from .patrol_evidence import review

        try:
            review(public)
        except ValueError:
            return False
        party = {cat["id"] for cat in public["participants"]}
        return str(viewer.ID) in party and party.issubset(row.get("cats", ()))
    return (
        isinstance(metadata, dict)
        and type(metadata.get("schema")) is int
        and metadata["schema"] == 1
        and isinstance(metadata.get("observers"), list)
        and str(viewer.ID) in metadata["observers"]
    )


def date(when, precision="week"):
    return (
        "Moon "
        + str(when // 4)
        + (
            ", Week " + str(when % 4 + 1)
            if precision == "week"
            else " · week not recorded"
        )
    )


def reports(game):

    state = getattr(game.clan, "_ww_journal", None)
    if state is None:
        return []
    if state.error or state.save_error:
        raise ValueError(
            "Patrol reports are unavailable until the saved Journal is recovered."
        )
    viewer = game.clan.your_cat
    rows = []
    for uid, row in state.records.items():
        if (
            not isinstance(row.get("patrol"), dict)
            or "patrol_result" not in row.get("types", ())
            or not known(row, viewer)
        ):
            continue
        patrol = row.get("patrol", {})
        stamp = patrol.get("clock")
        precision = "week"
        if stamp is None and type(row.get("moon")) is int:
            if type(row.get("week")) is int and 0 <= row["week"] < 4:
                stamp = ["week", row["moon"] * 4 + row["week"]]
            else:
                stamp = ["moon", row["moon"]]
        if (
            not isinstance(stamp, list)
            or len(stamp) != 2
            or stamp[0] not in ("week", "moon")
            or type(stamp[1]) is not int
            or stamp[1] < 0
            or not isinstance(row.get("text"), str)
        ):
            continue
        when = stamp[1] if stamp[0] == "week" else stamp[1] * 4
        if stamp[0] == "moon":
            precision = "moon"
        if when > tick(game):
            continue
        metadata = patrol.get(VISIBILITY) or {}
        public = patrol.get("public_report")
        public = public if isinstance(public, dict) else {}
        text = row["text"]
        cats = list(row.get("cats", ()))
        if public and str(viewer.ID) not in {
            cat["id"] for cat in public.get("participants", ())
        }:
            from .coastal_patrols import body_report
            from .patrol_evidence import review
            from .patrol_accounts import text as report_text

            if public.get("public") is not True and not body_report(public):
                continue
            review(public)
            text = report_text(public)
            if body_report(public):
                cats = [public["coastal_body_recovery"]["victim"]]
        rows.append(
            dict(
                uid=uid,
                tick=when,
                precision=precision,
                title=row.get("category", "Patrol report"),
                text=text,
                cats=cats,
                native_id=patrol.get("id"),
                activity=metadata.get("activity"),
                destination=dict(name=public["territory"])
                if public.get("territory")
                else None,
                sequence=row.get("interaction_sequence", 0),
            )
        )
    from .border_reports import hub_rows

    rows.extend(hub_rows(game))
    callback = optional_callback(game, "native.hub.patrol-reports")
    scheduled = callback() if callback else ()
    linked = {row["activity"] for row in rows if row["activity"]}
    for report in scheduled:
        if report["activity"] in linked:
            continue
        matches = [
            row
            for row in rows
            if row["tick"] == report["tick"]
            and row["native_id"] == report.get("native_id")
            and set(report["cats"]).issubset(row["cats"])
        ]
        if len(matches) == 1:
            continue
        rows.append(report)
    return sorted(
        rows, key=lambda row: (-row["tick"], -row.get("sequence", 0), row["uid"])
    )


def categorize(screen, game, owner):

    stamp = (id(game.clan), str(game.clan.your_cat.ID))
    if getattr(screen, "_ww_hub_viewpoint", None) != stamp:
        screen._ww_hub_viewpoint = stamp
        screen._ww_hub_report_views = {}
    cache = screen._ww_hub_report_views
    from scripts.event_class import Single_Event
    from integration.core_features.patrol_results import native_text

    views = []
    current = []
    error = ""
    try:
        rows = reports(game)
    except ValueError as exc:
        rows = []
        error = str(exc)
    run = getattr(screen, "_ww_moon_run", None)
    first_tick = tick(game)
    if run and run.current(game) and run.weeks:
        first_tick = run.start
    handled = {row["activity"] for row in rows if row.get("activity")}
    for row in rows:
        heading = (
            date(row["tick"], row.get("precision", "week")) + " · " + str(row["title"])
        )
        destination = row.get("destination")
        if isinstance(destination, dict) and destination.get("name"):
            heading += " · " + destination["name"]
        text = (
            "<b>"
            + escape(heading)
            + "</b><br><br>"
            + escape(native_text(row["text"])).replace("\n", "<br>")
        )
        entry = cache.get(row["uid"])
        if entry is None or entry.text != text:
            entry = Single_Event(text, ["patrol"], row["cats"])
            cache[row["uid"]] = entry
            entry._ww_hub_report_uid = row["uid"]
        views.append(entry)
        if row["tick"] >= first_tick and row.get("precision", "week") == "week":
            current.append(entry)
    live_patrols = []
    for event in screen.all_events:
        metadata = getattr(event, "_ww_event_unknown_fields", {})
        if metadata.get("ww_weekly_activity") in handled or "patrol" in event.types:
            live_patrols.append(event)
    filters = getattr(screen, "selected_fave_filter", ())
    if filters:
        levels = {
            int(key[-1])
            for key in filters
            if key.startswith("fave_group_") and key[-1:] in ("1", "2", "3")
        }
        cats = {
            str(cat.ID)
            for cat in owner.all_cats.values()
            if getattr(cat, "favourite", None) in levels
        }
        if "yourcat_filter" in filters:
            cats.add(str(game.clan.your_cat.ID))
        current = [event for event in current if cats.intersection(event.cats_involved)]

    def ordinary(event):
        return not weather_event(event) and all(
            event is not report for report in live_patrols
        )

    screen.all_events = [
        event for event in screen.all_events if ordinary(event)
    ] + current
    screen.misc_events = [event for event in screen.misc_events if ordinary(event)]
    screen.patrol_events = views
    alert = getattr(screen, "alert", {}).get("patrols")
    if alert is not None:
        if views:
            alert.show()
        else:
            alert.hide()
    if not screen.patrol_events:
        empty = "No patrol reports have reached you yet. Completed outings will appear here."
        if optional_callback(game, "native.hub.patrol-reports"):
            empty = "No patrol reports have reached you yet. Scheduled outings are available through Clan activities."
        screen.patrol_events = [Single_Event(error or empty, ["patrol"])]

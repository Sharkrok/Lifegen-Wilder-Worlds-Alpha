from copy import copy, deepcopy
from html import escape
from .hearing_jurisdiction import current_group, member
from .services import optional_callback
from .patrol_evidence import can_share
from . import nursery_patrols, personal_feed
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
    from .read_queries import scope

    away = optional_callback(game, "native.camp.away_on_journey")
    viewer = game.clan.your_cat
    with scope(game):
        return [
            str(cat.ID)
            for cat in owner.all_cats.values()
            if (cat is not viewer or nursery_patrols.young(cat))
            and member(cat, group) and cat.in_camp and not (away and away(cat))
        ]


def observe_injured_return(public, metadata, game, owner, *, when=None):
    viewer = game.clan.your_cat
    if not public.get("returned_injuries"):
        return
    previous = metadata.get("injured_return")
    if previous:
        return
    away = optional_callback(game, "native.camp.away_on_journey")
    presence = optional_callback(game, "native.camp.physical-presence")
    if (current_group(viewer, game.clan) != public["group"]
            or viewer.ID in {cat["id"] for cat in public["participants"]}
            or getattr(viewer, "moons", 0) < 2 or not viewer.in_camp
            or away and away(viewer) or presence is not None and not presence()(viewer)):
        return
    injuries = public["returned_injuries"]
    if when is not None:
        injuries = {
            i: [name for name in names if name in getattr(cat, "injuries", {})]
            for i, names in injuries.items() if (cat := owner.all_cats.get(i)) is not None
            and member(cat, public["group"]) and cat.in_camp
        }
        injuries = {i: names for i, names in injuries.items() if names}
    if injuries:
        metadata["injured_return"] = dict(viewer=viewer.ID, tick=tick(game) if when is None else when,
                                          cats=list(injuries), injuries=deepcopy(injuries))


def attach(game, patrol, record, participants, *, owner=None):

    if owner is None:
        from scripts.cat.cats import Cat as owner
    from .patrol_evidence import review

    public = record["patrol"].get("public_report")
    observers = [str(cat.ID) for cat in participants]
    metadata = dict(
        schema=1, observers=observers, participants=list(observers),
        activity=None, delivered_tick=tick(game)
    )
    binding = getattr(patrol, "_ww_week_activity", None)
    if isinstance(binding, dict):
        metadata["activity"] = binding.get("id")
    if public is not None:
        review(public)
        observe_injured_return(public, metadata, game, owner)
        if can_share(public):
            metadata["observers"] = list(
                dict.fromkeys(observers + recipients(public["group"], owner, game))
            )
    nursery_patrols.remember(metadata, metadata["observers"], owner)
    record["patrol"][VISIBILITY] = metadata


def receive_returned(game, owner):

    state = getattr(game.clan, "_ww_journal", None)
    if state is None or state.error or getattr(state, "save_error", ""):
        return
    from .patrol_evidence import review

    now = tick(game)
    audiences = {}
    for record in state.records.values():
        patrol = record.get("patrol")
        if not isinstance(patrol, dict):
            continue
        public = patrol.get("public_report")
        if (
            not isinstance(public, dict)
            or public.get("moon", -1) * 4 + public.get("week", -1) != now - 1
        ):
            continue
        try:
            review(public)
        except ValueError:
            continue
        metadata = patrol.get(VISIBILITY)
        if isinstance(metadata, dict):
            before = deepcopy(metadata.get("injured_return"))
            observe_injured_return(public, metadata, game, owner, when=now)
            if before != metadata.get("injured_return"):
                state.dirty = True
        if not can_share(public):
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
        nursery_patrols.remember(metadata, people, owner)
        metadata["delivered_tick"] = now
        state.dirty = True
    from .border_reports import receive_returned as receive_border_accounts

    receive_border_accounts(owner, game)


def known(row, viewer):
    patrol = row.get("patrol")
    if not isinstance(patrol, dict):
        return False
    metadata = patrol.get(VISIBILITY)
    public = patrol.get("public_report")
    if metadata is None or (isinstance(public, dict) and not can_share(public)):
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


def participated(row, viewer):
    patrol = row.get("patrol", {})
    public = patrol.get("public_report")
    if str(viewer.ID) not in row.get("cats", ()):
        return False
    if public is None:
        saved = patrol.get(VISIBILITY)
        if not isinstance(saved, dict):
            return False
        crew = saved.get("participants", saved.get("observers"))
        return personal_feed.valid_attendance(crew) and str(viewer.ID) in crew
    from .patrol_evidence import review

    try:
        review(public)
    except ValueError:
        return False
    return any(cat["id"] == str(viewer.ID) for cat in public["participants"])


def reports(game, *, memories=False):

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
            or (not memories and not participated(row, viewer))
        ):
            continue
        patrol = row.get("patrol", {})
        source = patrol.get("public_report")
        if isinstance(source, dict) and source.get("group") is not None:
            if str(source["group"]) != current_group(viewer, game.clan) and str(viewer.ID) not in row.get("cats", ()):
                continue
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
        if public and isinstance(public.get("outcome"), str) and public["outcome"].strip():
            from .patrol_accounts import on_patrol

            text = on_patrol(public, viewer)
        elif patrol.get("path") and "\n\n" in text:
            text = text.split("\n\n", 1)[1].split("\n\nRelationships changed.", 1)[0]
        cats = list(row.get("cats", ()))
        if public and str(viewer.ID) not in {
            cat["id"] for cat in public.get("participants", ())
        }:
            from .coastal_patrols import body_report
            from .patrol_evidence import review
            from .patrol_accounts import text as report_text

            if not can_share(public):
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
                title="Your patrol",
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
        if (str(viewer.ID) not in report["cats"]
                and not report["uid"].startswith("departure|")):
            continue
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
    rows.sort(key=lambda row: (-row["tick"], -row.get("sequence", 0), row["uid"]))
    return nursery_patrols.hub(rows, game, memories=memories)


def local_feed(screen, game, owner, events):
    try:
        from expansions.echoes_of_the_clans import feed_attendance
    except ImportError:
        feed_attendance = None

    viewer = game.clan.your_cat
    try:
        saved = feed_attendance.read(game) if feed_attendance else None
        reports = saved.get("reports", []) if saved else []
    except ValueError:
        reports = []
    report_texts = {row.get("feed_text") for row in reports if isinstance(row.get("feed_text"), str)}
    local, gatherings, keys = [], [], []
    from .df_meetings import audience
    impressions = set()
    delivered = set()
    for event in events:
        event = personal_feed.clan_report(event)
        private = audience(event, viewer)
        if private is not None:
            if private:
                local.append(event)
            continue
        fields = getattr(event, "_ww_event_unknown_fields", None) or {}
        if fields.get("ww_weekly_activity") and fields.get("ww_outing_kind") in (
            "border", "hunting", "training", "med"
        ):
            continue
        if nursery_patrols.young(viewer) and nursery_patrols.duplicate(
                event.types, getattr(event, "_ww_event_unknown_fields", {}), event.text):
            continue
        if "faith" in event.types:
            witness = getattr(event, "_ww_event_unknown_fields", {}).get("ww_faith_viewer")
            if witness is not None and str(witness) != str(viewer.ID):
                continue
            if witness is None and viewer.ID not in event.cats_involved:
                continue
        try:
            if not feed_attendance and (
                getattr(event, "gathering_report_id", None)
                or "gathering_report_id" in getattr(event, "_ww_event_unknown_fields", {})
            ):
                continue
            tag = feed_attendance.identity(event) if feed_attendance else None
            if tag or (isinstance(event.text, str) and event.text in report_texts):
                report = feed_attendance.report_for_event(game, event, reports=reports)
                if report:
                    key = (str(viewer.ID), report["id"])
                    if key not in keys:
                        event = personal_feed.gathering(event, report, viewer, feed_attendance.player_group(report))
                        if event is None:
                            continue
                        event = nursery_patrols.event_view(event, game, impressions, gathering=True)
                        if event is None:
                            continue
                        gatherings.append(event)
                        keys.append(key)
                        local.append(event)
                # A legacy bulletin may have no tag. Matching text alone
                # cannot establish delivery to this player.
                continue
        except ValueError:
            continue
        event = personal_feed.for_viewer(event, viewer, owner)
        if event is None:
            continue
        event = nursery_patrols.event_view(event, game, impressions)
        if event is None:
            continue
        chat = personal_feed.camp_exchange(getattr(event, "_ww_event_unknown_fields", {}) or {})
        if chat and chat["listener"] == viewer.ID:
            if chat["source"] in delivered:
                continue
            delivered.add(chat["source"])
            event = copy(event)
            event.types = [kind for kind in event.types if kind != "interaction"]
        local.append(event)
    now = tick(game)
    run = getattr(screen, "_ww_moon_run", None)
    start = run.start if run and run.current(game) and run.weeks else now
    for row in personal_feed.conversations(game, owner, start, now):
        if row["source"] in delivered:
            continue
        from scripts.event_class import Single_Event

        item = Single_Event(escape(row["text"], quote=False), ["relation"], row["cats"])
        item._ww_heard_patrol = row["patrol"]
        local.append(item)
    from .play_options import _enabled

    if _enabled("broader clan news") and not nursery_patrols.young(viewer):
        from scripts.event_class import Single_Event

        for words, ids in personal_feed.camp_roundup(viewer, owner, start, now):
            local.append(Single_Event(words, ["misc", "relation"], ids))
    local = personal_feed.deduplicate_announcements(local, owner)
    local.extend(injured_returns(game, start, now, local, owner))
    screen.gathering_events = gatherings
    screen._ww_gathering_keys = frozenset(keys)
    alert = screen.alert.get("gatherings")
    if alert is not None:
        if screen._ww_gathering_keys.difference(getattr(screen, "_ww_read_gatherings", ())):
            alert.show()
        else:
            alert.hide()
    from .clan_alerts import collect

    return collect(screen, game, local, now)


def injured_returns(game, start, now, feed=(), owner=None):
    from .death_episodes import saved, token
    from .event_records import PUBLIC_DEATH
    from .patrol_accounts import text as account
    from .patrol_evidence import review
    from .litter_news import joined_names

    state = getattr(game.clan, "_ww_journal", None)
    if state is None or state.error or getattr(state, "save_error", ""):
        return []
    viewer = game.clan.your_cat
    results = []
    # Link a public summary to the precise patrol and death episode. A second
    # patrol on the same border, or a private journal entry, is not evidence.
    losses = {}
    for index, event in enumerate(feed):
        fields = getattr(event, "_ww_event_unknown_fields", {}) or {}
        if not (PUBLIC_DEATH in fields or getattr(event, "_ww_public_projection", False)):
            continue
        for uid in event.cats_involved:
            cat = owner.all_cats.get(uid)
            if cat and cat.dead and ("death", token(cat)) in personal_feed.outcome_keys(event, owner):
                losses[uid, (saved(cat) or {}).get("tick")] = index
    for record in state.records.values():
        patrol = record.get("patrol")
        if not isinstance(patrol, dict):
            continue
        metadata = patrol.get(VISIBILITY)
        if not isinstance(metadata, dict):
            continue
        seen = metadata.get("injured_return")
        public = patrol.get("public_report")
        if (losses and isinstance(public, dict) and isinstance(public.get("fallen"), list)
                and type(public.get("moon")) is int and type(public.get("week")) is int
                and public.get("group") == str(viewer.status.group_ID)):
            when = public["moon"] * 4 + public["week"]
            try:
                review(public)
                shareable = can_share(public)
                narrative = account(public) if shareable and known(record, viewer) else None
            except (KeyError, TypeError, ValueError):
                shareable = False
            if shareable:
                from .event_parties import patrol_loss

                for uid in public["fallen"]:
                    index = losses.pop((uid, when), None)
                    if index is None:
                        continue
                    view = copy(feed[index])
                    view.text = patrol_loss(view.text, public)
                    if narrative and narrative not in view.text:
                        view.text = narrative + "<br>" + view.text
                        view.cats_involved = list(dict.fromkeys([
                            *view.cats_involved, *(c["id"] for c in public["participants"])
                        ]))
                    feed[index] = view
        if (not isinstance(seen, dict) or seen.get("viewer") != viewer.ID
                or type(seen.get("tick")) is not int or not start <= seen["tick"] <= now
                or not isinstance(public, dict) or not public.get("returned_injuries")):
            continue
        try:
            review(public)
        except ValueError:
            continue
        from scripts.event_class import Single_Event

        injured = seen.get("cats")
        if (not personal_feed.valid_attendance(injured) or not injured
                or not set(injured) <= set(public["returned_injured"])):
            continue
        injuries = seen.get("injuries", public["returned_injuries"])
        if (not isinstance(injuries, dict) or not set(injured) <= injuries.keys()
                or any(not personal_feed.valid_attendance(injuries[i]) or not injuries[i]
                       or not set(injuries[i]) <= set(public["returned_injuries"][i]) for i in injured)):
            continue
        descriptions = []
        returned_tick = public["moon"] * 4 + public["week"]
        for cat in public["participants"]:
            if cat["id"] in injured:
                wounds = joined_names([injury_words(name) for name in injuries[cat["id"]]])
                name = escape(cat["name"])
                descriptions.append(f"{name} returns from patrol with {wounds}."
                                    if seen["tick"] == returned_tick else f"You notice {name} in camp with {wounds}.")
        if (can_share(public) and known(record, viewer)
                and public["group"] == str(viewer.status.group_ID)):
            try:
                summary = account(public)
            except (KeyError, TypeError, ValueError):
                summary = None
            if summary and not any(summary in row.text for row in feed if isinstance(row.text, str)):
                descriptions.insert(0, summary + "<br>")
        description = " ".join(descriptions)
        item = Single_Event(description, ["health"], [viewer.ID, *injured])
        item._ww_event_origin = dict(tick=seen["tick"], groups=[public["group"]])
        results.append(item)
    return results


def injury_words(name):
    labels = {
        "claw-wound": "a claw wound", "bite-wound": "a bite wound", "cat bite": "a cat bite",
        "beak bite": "a beak wound", "snake bite": "a snake bite", "rat bite": "a rat bite",
        "tick bites": "tick bites", "blood loss": "blood loss", "broken jaw": "a broken jaw",
        "broken bone": "a broken bone", "mangled leg": "a mangled leg",
        "dislocated joint": "a dislocated joint", "joint pain": "painful joints",
        "sprain": "a sprain", "mangled tail": "a mangled tail", "bruises": "bruises",
        "cracked pads": "cracked pads", "sore": "sore muscles", "scrapes": "scrapes",
        "small cut": "a small cut", "torn pelt": "a torn pelt", "torn ear": "a torn ear",
        "frostbite": "frostbite", "water in their lungs": "water in their lungs",
        "burn": "a burn", "severe burn": "a severe burn", "shock": "signs of shock",
        "lingering shock": "lingering shock", "shivering": "shivering",
        "dehydrated": "signs of dehydration", "head damage": "a head injury",
        "concussion": "a head injury with dizziness", "envenomated": "a venomous sting or bite",
        "damaged eyes": "injured eyes", "quilled by a porcupine": "porcupine quills in their fur",
        "broken back": "a broken back", "poisoned": "signs of poisoning", "bee sting": "a bee sting",
        "headache": "a headache", "severe headache": "a severe headache", "sore throat": "a sore throat",
    }
    return escape(labels.get(name, name.replace("-", " ")))


def patrol_alert(screen, viewer, displayed):
    """Keep the patrol tab's unread marker in sync with the reports opened."""
    viewpoint = getattr(screen, "_ww_hub_viewpoint", viewer.ID)
    if getattr(screen, "_ww_patrol_alert_viewpoint", None) != viewpoint:
        screen._ww_patrol_alert_viewpoint = viewpoint
        screen._ww_seen_patrol_reports = set()

    def identity(event):
        uid = getattr(event, "_ww_hub_report_uid", None)
        if uid:
            return ("report", uid)
        if getattr(event, "_ww_heard_patrol", False):
            return ("heard", event.text, tuple(event.cats_involved or ()))
        return None

    available = {key for event in screen.patrol_events if (key := identity(event)) is not None}
    if screen.current_display == "patrols":
        # Opening the category acknowledges its badge, including reports on later pages.
        screen._ww_seen_patrol_reports.update(available)
    screen._ww_seen_patrol_reports.intersection_update(available)
    alert = getattr(screen, "alert", {}).get("patrols")
    if alert is not None:
        if available - screen._ww_seen_patrol_reports:
            alert.show()
        else:
            alert.hide()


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
    heard = [item for item in screen.all_events if getattr(item, "_ww_heard_patrol", False)]
    screen.patrol_events = heard + views
    if hasattr(screen, "current_display"):
        patrol_alert(screen, game.clan.your_cat, ())
    if not screen.patrol_events:
        empty = "No patrol reports have reached you yet. Completed outings will appear here."
        if optional_callback(game, "native.hub.patrol-reports"):
            empty = "No patrol reports have reached you yet. Scheduled outings are available through Clan activities."
        if nursery_patrols.young(game.clan.your_cat):
            empty = "You can look back on what you heard in Nursery Life under Memories."
        screen.patrol_events = [Single_Event(error or empty, ["patrol"])]

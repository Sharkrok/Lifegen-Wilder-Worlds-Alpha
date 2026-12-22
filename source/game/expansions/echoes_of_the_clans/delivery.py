from html import escape

from .state import news_summary, operational_summary, read
from .transaction import changing
from .feed_attendance import can_hear, matches, returning_cat, tag


def deliver(owner, game, *, event_factory, record):
    value = read(game)
    if value is None or not value.get("reports"):
        return []
    with changing(owner, game):
        return _deliver(owner, game, record, event_factory, value)


def _deliver(owner, game, record, event_factory, state):
    if state is None or not state.get("reports"):
        return []
    new = []
    eligible = [
        r
        for r in state["reports"]
        if r.get("flow_version") == 2
        and (not r.get("delivered"))
        and r.get("resolved")
        and (game.clan.age >= r["delivery_moon"])
    ]
    latest = max(eligible, key=lambda r: (r["delivery_moon"], r["moon"]), default=None)
    for report in eligible:
        if report is not latest:
            report.update(delivered=True, superseded=True)
    for report in state["reports"]:
        if (
            report.get("flow_version") != 2
            or report.get("delivered")
            or (not report.get("resolved"))
            or (game.clan.age < report["delivery_moon"])
        ):
            continue
        from .optional_stories import meeting

        meeting(owner, game, report)
        from .disclosures import occupation_callback

        occupation_callback(game, "resolve", report)
        prefix = (
            "You attend the full-moon Gathering. "
            if report["attended"]
            else "The delegates return from the full-moon Gathering. "
        )
        outcome = "<br><br>" + report["outcome"] if report.get("outcome") else ""
        from .territorial import patrol_digest

        patrol_text, _ = patrol_digest(game, report)
        operational = "<br><br>".join(
            part for part in (operational_summary(report), patrol_text) if part
        )
        if operational.startswith("<b>"):
            prefix_for_feed = prefix.rstrip() + "<br><br>"
        else:
            prefix_for_feed = prefix
        text = prefix_for_feed + operational if operational else ""
        retained_text = prefix + report["summary"] + outcome
        ids = [i for group in report["delegations"].values() for i in group]
        previous_text = prefix + news_summary(report) + outcome
        existing = [
            event
            for event in game.cur_events_list
            if matches(event, report["id"], (text, previous_text, retained_text))
        ]
        heard = can_hear(game, report)
        if not report["attended"]:
            source = returning_cat(game, owner, report) if heard else None
            heard = source is not None
            if heard:
                report["return_speaker"], report["return_voice"] = source
            report["heard_return"] = heard
        if not heard:
            text = ""
        if not text:
            for event in existing:
                game.cur_events_list.remove(event)
        elif not existing:
            event = event_factory(text, ["other_clans", "misc"], cats_involved=ids)
            tag(event, report["id"])
            new.append(event)
        else:
            for event in existing:
                event.text = text
                tag(event, report["id"])
        report["feed_text"] = text
        from .feed_attendance import heard_exchanges

        for social in heard_exchanges(game, report) if heard else ():
            diplomatic = social in report.get("diplomatic_outcomes", ())
            types = (
                ["other_clans", "relation"]
                if diplomatic
                else ["interaction", "relation"]
            )
            participants = list(social["ids"])
            viewer = game.clan.your_cat.ID
            words = escape(social["text"])
            if viewer not in participants:
                participants.append(viewer)
                words = ("You hear voices rising above the crowd. " if not diplomatic
                         else "You listen as the Clans speak. ") + words
            event = event_factory(words, types, cats_involved=participants)
            # A diplomatic exchange may be the only public item from this meeting.
            if diplomatic and not report["feed_text"]:
                tag(event, report["id"])
                report["feed_text"] = event.text
            new.append(event)
        for life in report.get("life_events", []):
            cats = [owner.fetch_cat(i) for i in life["ids"]]
            record(
                [c for c in cats if c],
                report["moon"],
                game.clan.name,
                life["kind"],
                life["text"],
                {"gathering_id": report["id"]},
            )
        report["delivered"] = True
    game.cur_events_list[:0] = new
    from .grief import deliver as deliver_grief

    return new + deliver_grief(owner, game, event_factory=event_factory)

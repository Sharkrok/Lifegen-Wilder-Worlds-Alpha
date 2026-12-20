from copy import copy
from html import escape

from . import social_news


ATTENDANCE = "ww_ceremony_attendees"
BIRTH_ATTENDANCE = "ww_birth_attendees"


def valid_attendance(ids):
    return (isinstance(ids, list) and all(isinstance(i, str) and i for i in ids)
            and len(set(ids)) == len(ids))


def camp_exchange(fields):
    for key in ("ww_camp_news", "ww_nursery_births"):
        if key in fields:
            row = fields[key]
            if (isinstance(row, dict)
                    and all(isinstance(row.get(k), str) and row[k] for k in ("speaker", "listener", "source"))
                    and row["speaker"] != row["listener"]):
                return row
            return {}
    return None


def previous_birth(event, mother):
    from .birth_accounts import KEY

    origin = getattr(event, "_ww_event_origin", None)
    if not isinstance(origin, dict) or type(origin.get("tick")) is not int:
        return None
    records = (social_news.history(mother) or {}).get(KEY)
    if not isinstance(records, dict):
        return None
    for uid, row in records.items():
        if (isinstance(row, dict) and row.get("kind") == "nursery_birth"
                and row.get("tick") == origin["tick"] and row.get("mother") == mother.ID
                and valid_attendance(row.get("members")) and row["members"]
                and all(i in event.cats_involved for i in row["members"])
                and valid_attendance(row.get("witnesses")) and social_news.seal(row) == uid):
            return row["witnesses"]
    return None


def witnessed(event, viewer):
    fields = getattr(event, "_ww_event_unknown_fields", {}) or {}
    actor = str(viewer.ID)
    if "gathering" in event.types or "patrol" in event.types:
        return False
    if hasattr(event, "_ww_alert_viewer") and event._ww_alert_viewer != actor:
        return False
    if "ww_forest_viewer" in fields:
        return fields["ww_forest_viewer"] == actor
    if "ww_private_thought" in fields:
        return fields["ww_private_thought"] == actor and actor in (event.cats_involved or ())
    if "ww_grief_witnesses" in fields:
        ids = fields["ww_grief_witnesses"]
        return valid_attendance(ids) and actor in ids and actor in event.cats_involved
    if BIRTH_ATTENDANCE in fields:
        ids = fields[BIRTH_ATTENDANCE]
        return valid_attendance(ids) and actor in ids and actor in event.cats_involved
    if ATTENDANCE in fields:
        ids = fields[ATTENDANCE]
        return valid_attendance(ids) and actor in ids
    if "ww_weather_viewer" in fields:
        return fields["ww_weather_viewer"] == actor
    if "ww_faith_viewer" in fields:
        return fields["ww_faith_viewer"] == actor
    if actor not in (event.cats_involved or ()):
        return False
    chat = camp_exchange(fields)
    if chat is not None:
        if not chat or actor not in (chat["speaker"], chat["listener"]):
            return False
        if "viewpoint" in chat:
            return actor == chat["viewpoint"]
        if not isinstance(event.text, str):
            return False
        if "You tell " in event.text:
            return actor == chat["speaker"]
        return " tells you," in event.text and actor == chat["listener"]
    for key, parts in (
        ("ww_relationship_celebrations", ("first", "second", "subject")),
        ("ww_relationship_patrol_memories", ("first", "second", "third")),
        ("ww_shared_loss_conversations", ("first", "second")),
    ):
        if key in fields:
            row = fields[key]
            return isinstance(row, dict) and any(row.get(k) == actor for k in parts)
    roles = {**(getattr(event, "_ww_unresolved_cat_dict", None) or {}),
             **(getattr(event, "cat_dict", None) or {})}
    if "birth_death" in event.types and hasattr(roles.get("m_c"), "ID"):
        present = previous_birth(event, roles["m_c"])
        if present is not None:
            return actor in present
    if "y_c" in roles:
        return str(getattr(roles["y_c"], "ID", roles["y_c"])) == actor
    if "alert" in event.types and len(event.cats_involved) > 1 and not hasattr(event, "_ww_alert_viewer"):
        return False
    if roles:
        return any(
            str(getattr(cat, "ID", cat)) == actor
            for role, cat in roles.items()
            if role in ("y_c", "m_c", "r_c", "s_c", "p_l", "app", "mentor")
            or isinstance(role, str) and role.startswith(("r_c:", "app:", "p_c:"))
        )
    return True


def for_viewer(event, viewer):
    memory = getattr(event, "_ww_short_remembrance", None)
    if memory is not None:
        from .remembrance import short_public_narrative

        try:
            original = short_public_narrative(event)
        except ValueError:
            return None
        if memory["actor"] != viewer.ID:
            event = copy(event)
            event.text = original
            event.cats_involved = list(memory["participants"])
            del event._ww_short_remembrance
    if not witnessed(event, viewer):
        return None
    return event


def gathering_source(report, viewer, group):
    if report.get("mc_id", viewer.ID) != viewer.ID:
        return None
    party = report.get("delegations", {}).get(group, ())
    if report.get("attended", viewer.ID in party):
        return viewer.ID if viewer.ID in party else None
    if viewer.ID in party:
        return None
    speaker = report.get("return_speaker")
    if (report.get("heard_return") is True and isinstance(speaker, str) and speaker
            and speaker in party and speaker != viewer.ID):
        return speaker
    return None


RETURN_WORDS = {
    "guarded": "You catch up with {name} at the entrance. “All right. I’ll tell you what was said at the Gathering. Then I’m going to bed.”",
    "close": "“Still awake?” {name} curls up beside you. You tuck your paws under your chest and listen to what you missed at the Gathering.",
    "quiet": "{name} waits for the others to pass. “Can we sit somewhere quiet? I want to tell you about the Gathering.”",
    "blunt": "“You’ll want to hear this.” {name} stops you on the way to your nest and gets straight to the news from the Gathering.",
    "wry": "“You picked quite a night to stay home.” {name} sits down to tell you about the Gathering.",
    "plain": "“How was the Gathering?” you ask. {name} stretches out stiff legs and settles down to tell you.",
}


def gathering(event, report, viewer, group):
    speaker = gathering_source(report, viewer, group)
    if not speaker:
        return None
    if speaker == viewer.ID:
        return event
    name = next((cat.get("name") for cat in report.get("attendance", {}).get(group, ())
                 if cat.get("id") == speaker), None)
    if not name or not isinstance(event.text, str):
        return None
    view = copy(event)
    words = event.text.removeprefix("The delegates return from the full-moon Gathering.").lstrip().removeprefix("<br><br>")
    voice = report.get("return_voice")
    lead = RETURN_WORDS.get(voice, RETURN_WORDS["plain"]) if isinstance(voice, str) else RETURN_WORDS["plain"]
    view._ww_returning_delegate = (speaker, escape(name))
    view.text = lead.format(name=escape(name)) + "<br><br>" + words
    view.cats_involved = list(dict.fromkeys([speaker, *event.cats_involved]))
    return view


def conversations(game, owner, start, now):
    viewer = game.clan.your_cat
    ledger = social_news.ledger(viewer)
    seen = set()
    for row in reversed(ledger["talks"] if ledger else ()):
        when = row.get("tick")
        if (row.get("listener") != viewer.ID or type(when) is not int
                or not start <= when <= now):
            continue
        fact = row.get("fact")
        speaker = row.get("speaker")
        name = row.get("speaker_name")
        if (not isinstance(speaker, str) or not speaker or speaker == viewer.ID
                or not isinstance(fact, dict) or not isinstance(fact.get("origin"), dict)
                or not isinstance(name, str) or not name
                or not social_news.valid(fact, game, owner, historical=True)
                or fact["tick"] > when or fact["uid"] in seen
                or row.get("id") != f"{when}|{speaker}|{viewer.ID}|{fact['uid']}"
                or not social_news.knows(viewer, fact["uid"])):
            continue
        book = social_news.book(viewer)
        entry = (book or {}).get("known", {}).get("news:" + fact["uid"])
        sources = entry.get("sources") if isinstance(entry, dict) else None
        key = "conversation:" + speaker + ":" + fact["uid"]
        source = sources.get(key) if isinstance(sources, dict) else None
        chain = row.get("chain")
        if (not isinstance(source, dict) or source.get("method") != social_news.METHOD
                or source.get("speaker") != speaker or source.get("listener") != viewer.ID
                or source.get("heard_tick") != when or source.get("fact") != fact
                or not isinstance(chain, list) or chain != source.get("chain")
                or not all(isinstance(cat, str) and cat for cat in chain)
                or not chain or chain[-1] != speaker or chain[:-1] != fact.get("chain", [])
                or viewer.ID in chain or len(set(chain)) != len(chain)):
            continue
        words = row.get("heard_words") or row.get("spoken")
        if not isinstance(words, str) or not words.strip():
            continue
        seen.add(fact["uid"])
        yield dict(
            text=f'{name} told you, “{words.strip()}”',
            cats=[speaker, viewer.ID],
            patrol=fact["kind"] == "patrol",
            source=fact["uid"],
        )

from copy import copy
from html import escape

from . import relationship_accounts, social_news


ATTENDANCE = "ww_ceremony_attendees"
BIRTH_ATTENDANCE = "ww_birth_attendees"


def valid_attendance(ids):
    return (isinstance(ids, list) and all(isinstance(i, str) and i for i in ids)
            and len(set(ids)) == len(ids))


def clan_report(event):
    """An announcement in camp is news, even if an older save labelled it a patrol."""
    from .event_records import valid_origin

    fields = getattr(event, "_ww_event_unknown_fields", {}) or {}
    if (set(event.types) == {"misc", "patrol"}
            and valid_attendance(fields.get(ATTENDANCE))
            and valid_origin(getattr(event, "_ww_event_origin", None))
            and not fields.get("ww_weekly_activity") and not fields.get("ww_outing_kind")):
        event = copy(event)
        event.types = ["misc"]
    return event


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
    if "birth_death" in event.types:
        from .afterlife_notices import is_rollcall
        if is_rollcall(getattr(event, "text", None)):
            return False
    if hasattr(event, "_ww_alert_viewer") and event._ww_alert_viewer != actor:
        return False
    if "ww_private_thought" in fields:
        roles = {**(getattr(event, "_ww_unresolved_cat_dict", None) or {}),
                 **(getattr(event, "cat_dict", None) or {})}
        thinker = roles.get("y_c")
        private_misc = event.types == ["misc"] and str(getattr(thinker, "ID", thinker)) == actor
        return (("interaction" in event.types or private_misc)
                and fields["ww_private_thought"] == actor and actor in (event.cats_involved or ()))
    if "ww_forest_viewer" in fields:
        return fields["ww_forest_viewer"] == actor
    if "ww_grief_witnesses" in fields:
        ids = fields["ww_grief_witnesses"]
        return valid_attendance(ids) and actor in ids and actor in event.cats_involved
    if "ww_clinic_witnesses" in fields:
        ids = fields["ww_clinic_witnesses"]
        return valid_attendance(ids) and set(ids) <= set(event.cats_involved) and actor in ids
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
    if "ww_camp_story_witnesses" in fields:
        row = fields["ww_camp_story_witnesses"]
        if not isinstance(row, dict):
            return False
        people, audience = row.get("actors"), row.get("witnesses")
        sizes = (3, 4, 5) if row.get("story_game") is True else (2, 3)
        return (valid_attendance(people) and len(people) in sizes and valid_attendance(audience)
                and set(people) <= set(audience) <= set(event.cats_involved) and actor in audience)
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
    owner = relationship_accounts.decision_owner(event.types, getattr(event, "text", None), roles)
    if owner is not None:
        return actor == owner
    if "interaction" in event.types and not getattr(event, "_ww_rescue_fresh", False):
        from .relationship_occasions import earlier_thought

        pair = {role: cat for role, cat in roles.items() if role != "y_c"}
        owner = earlier_thought(event.text, pair)
        if owner is not None:
            return actor == owner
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


def public_loss(cat):
    """Describe this loss without publishing private history, witnesses or a killer."""
    import re
    from .death_episodes import saved

    name = escape(str(cat.name))
    unknown = f"{name} has died. No one has told you how."
    rows = getattr(cat.history, "died_by", None)
    if not isinstance(rows, (list, tuple)) or not rows or not isinstance(rows[-1], dict):
        return unknown
    last = rows[-1]
    when = (saved(cat) or {}).get("tick")
    if when is not None and last.get("moon") != when // 4:
        return unknown
    murder = getattr(cat.history, "murder", None) or {}
    if not isinstance(murder, dict):
        return unknown
    for crime in murder.get("is_victim", ()) or ():
        if not isinstance(crime, dict) or crime.get("moon", last.get("moon")) != last.get("moon"):
            continue
        revealed = crime.get("revealed")
        if isinstance(revealed, dict) and revealed.get("to_clan") is True:
            return f"{name} was murdered."
        return unknown

    text = last.get("text")
    if not isinstance(text, str):
        return unknown
    if text.startswith("conditions.pregnancy.kitting_death"):
        return f"{name} died while giving birth."
    condition = re.fullmatch(r"m_c died from an injury or illness \(([^()]+)\)\.?", text)
    if condition:
        from scripts.cat.cats import ILLNESSES, INJURIES

        cause = condition[1]
        if cause in ILLNESSES:
            return f"{name} died of {escape(cause)}."
        if cause in INJURIES:
            return f"{name} died from injuries ({escape(cause)})."

    # Only copy a self-contained account. Other records can contain private
    # names, unreplaced story tokens, or an account of a different cat.
    sentence = text.removeprefix("m_c ").rstrip(".")
    if re.fullmatch(
        r"(?:was killed in (?:a border ambush by|a battle with)|died of wounds from a fight with) "
        r"[\w’' -]{1,50}Clan", sentence
    ):
        return f"{name} {escape(sentence)}."
    if re.fullmatch(
        r"(?:was killed|died) (?:in (?:a border ambush by a hostile Clan|a battle with a warring Clan)"
        r"|by an invading rogue|of (?:an injury|injuries) inflicted by (?:an enemy warrior|an invading rogue|a (?:fox|dog|badger))"
        r"|of (?:starvation|old age|frostbite)|from a red fox bite"
        r"|after a small injury progressed to something worse)", sentence
    ):
        return f"{name} {sentence}."
    if sentence == "died to wounds inflicted by a hostile Clan":
        return f"{name} died of wounds from a fight with another Clan."
    if re.match(r"^died of frostbite after searching for [a-z -]+ in leaf-bare$", sentence):
        return f"{name} {sentence}."
    try:
        from expansions.echoes_of_the_clans.disclosures import history_cause
    except ImportError:
        return unknown
    cause = history_cause(cat, last)
    if cause in ("old age", "starvation", "greencough", "whitecough", "yellowcough", "redcough"):
        return f"{name} died of {cause}."
    if cause == "drowning":
        return f"{name} drowned."
    return f"{name} died from {escape(cause)}." if cause else unknown


def public_clan_news(event, viewer, owner=None):
    from .event_records import PUBLIC_INJURIES, VISIBLE_INJURIES, valid_origin, valid_public_injuries
    from .hearing_jurisdiction import member
    from .litter_news import joined_names
    from .death_episodes import saved, token
    from .parentage_visibility import public_blood

    fields = getattr(event, "_ww_event_unknown_fields", {}) or {}
    kinds = set(event.types)
    if (kinds & {"patrol", "gathering", "interaction", "faith"}
            or any("private" in kind for kind in kinds)
            or getattr(event, "_brook_private_news", False)
            or any(key in fields for key in ("ww_private_thought", "ww_forest_viewer", "ww_leader_event_audience",
                                             "ww_private_leader_life", "ww_grief_witnesses", "ww_clinic_witnesses"))
            or camp_exchange(fields) is not None
            or hasattr(event, "_ww_alert_viewer")):
        return None
    origin = getattr(event, "_ww_event_origin", None)
    group = str(getattr(getattr(viewer, "status", None), "group_ID", ""))
    if not valid_origin(origin) or group not in origin["groups"] or not member(viewer, group):
        return None
    if origin["groups"] == [group] and ("ceremony" in kinds or (not event.cats_involved and kinds <= {"misc", "health", "alert", "other_clans"})):
        return event
    pregnancy = fields.get("ww_public_pregnancy")
    if isinstance(pregnancy, dict) and pregnancy.get("group") == group and pregnancy.get("subject") in event.cats_involved:
        return event
    injuries = fields.get(PUBLIC_INJURIES)
    if "health" in kinds and "birth_death" not in kinds and valid_public_injuries(injuries, event.cats_involved, origin["groups"]):
        cats = getattr(owner, "all_cats", getattr(type(viewer), "all_cats", {}))
        local = [row for row in injuries if row["group"] == group and row["id"] in cats]
        if local:
            view = copy(event)
            view.text = " ".join(f'{escape(str(cats[row["id"]].name))} has '
                                 f'{joined_names(list(dict.fromkeys(VISIBLE_INJURIES[name] for name in row["injuries"])))}.'
                                 for row in local)
            view.cats_involved = [row["id"] for row in local]
            view.cat_dict = {}
            view._ww_unresolved_cat_dict = {}
            view._ww_event_unknown_fields = {ATTENDANCE: [viewer.ID]}
            return view
    if "birth_death" not in kinds:
        return None
    from .afterlife_notices import is_rollcall

    rollcall = is_rollcall(event.text)
    cats = getattr(owner, "all_cats", getattr(type(viewer), "all_cats", {}))
    births, deaths = {}, []
    for identifier in dict.fromkeys(event.cats_involved):
        cat = cats.get(identifier)
        if cat is None:
            continue
        if cat.dead:
            try:
                death = saved(cat)
            except ValueError:
                continue
            if str(cat.status.get_last_living_group()) != group:
                continue
            when = death.get("tick") if death else None
            if (when == origin["tick"] or rollcall and (
                    type(when) is int and 0 <= origin["tick"] - when <= 4
                    or when is None and 0 <= getattr(cat, "dead_for", 2) <= 1)):
                deaths.append(cat)
            continue
        if rollcall or not member(cat, group):
            continue
        history = getattr(getattr(cat, "history", None), "beginning", None) or {}
        litter = history.get("ww_litter_news")
        if (isinstance(litter, dict) and litter.get("moon") == origin["tick"] // 4
                and isinstance(litter.get("members"), list) and identifier in litter["members"]
                and litter.get("kind") in ("birth", "adoption", "arrival")):
            key = (litter["kind"], tuple(i for i in litter["members"] if isinstance(i, str)))
            births.setdefault(key, []).append(cat)
    if not births and not deaths:
        return None
    notices, participants = [], []
    for (kind, _), kits in births.items():
        names = joined_names([escape(str(cat.name)) for cat in kits])
        litter = kits[0].history.beginning["ww_litter_news"]
        parent_ids = litter.get("parents" if kind == "birth" else "carers")
        if not isinstance(parent_ids, list):
            parent_ids = []
        if kind == "birth":
            parent_ids = [uid for uid in parent_ids if all(uid in public_blood(kit) for kit in kits)]
        parents = [cats[i] for i in parent_ids if isinstance(i, str) and i in event.cats_involved
                   and i in cats and member(cats[i], group)]
        if kind == "birth" and parents:
            family = joined_names([escape(str(cat.name)) for cat in parents])
            notices.append(f"{family} {'has' if len(parents) == 1 else 'have'} welcomed {names} to the nursery.")
        elif kind == "adoption" and parents:
            family = joined_names([escape(str(cat.name)) for cat in parents])
            notices.append(f"{family} {'has' if len(parents) == 1 else 'have'} adopted {names}.")
        else:
            notices.append(f"{names} {'has' if len(kits) == 1 else 'have'} been welcomed into the nursery.")
        participants.extend(parents + kits)
    if deaths:
        notices.extend(public_loss(cat) for cat in deaths)
    view = copy(event)
    view.text = " ".join(notices)
    view.cats_involved = list(dict.fromkeys(cat.ID for cat in participants + deaths))
    view.cat_dict = {}
    view._ww_unresolved_cat_dict = {}
    view._ww_event_unknown_fields = {ATTENDANCE: [viewer.ID]}
    view._ww_public_projection = True
    view._ww_public_outcomes = {
        ("litter", tuple(sorted(members)), origin["tick"] // 4) for _, members in births
    } | {("death", token(cat)) for cat in deaths}
    return view


def for_viewer(event, viewer, owner=None):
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
        event = public_clan_news(event, viewer, owner)
        if event is None:
            return None
    # Only a battle report this viewer received can replace a separate death notice.
    fields = getattr(event, "_ww_event_unknown_fields", {}) or {}
    from .event_records import PUBLIC_DEATH
    if owner and PUBLIC_DEATH in fields and len(event.cats_involved) == 1:
        from .death_episodes import token

        cat = owner.all_cats.get(event.cats_involved[0])
        if cat and cat.dead and fields[PUBLIC_DEATH] == token(cat):
            # The death notice may have been created before history was written.
            event = copy(event)
            lead, _, memory = event.text.partition("<br>")
            context = public_loss(cat)
            if lead.endswith("the clearing falls silent."):
                context += " " + lead
            event.text = context + ("<br>" + memory if memory else "")
    casualties = fields.get("ww_battle_deaths")
    if owner and isinstance(casualties, list) and casualties and "other_clans" in event.types:
        from .death_episodes import token

        losses = set()
        for row in casualties:
            identifier = row.get("id") if isinstance(row, dict) else None
            if not isinstance(identifier, str) or identifier not in event.cats_involved:
                continue
            cat = owner.all_cats.get(identifier)
            if cat and cat.dead:
                try:
                    if row.get("episode") == token(cat):
                        losses.add(("death", row["episode"]))
                except ValueError:
                    continue
        if losses:
            event = copy(event)
            event._ww_public_outcomes = losses
            if "birth_death" not in event.types:
                event.types = [*event.types, "birth_death"]
    if "relation" in event.types or "ceremony" in event.types:
        original = getattr(event, "text", None)
        words = relationship_accounts.account(original) if "relation" in event.types else original
        words = relationship_accounts.interaction_view(words, event, viewer, owner)
        if words != original:
            event = copy(event)
            event.text = words
    return event


def camp_roundup(viewer, owner, start, now):
    """Read ordinary camp scenes without adding the player to their witnesses."""
    from .camp_life import KIND
    from .hearing_jurisdiction import member
    from .personal_history import WITNESSES

    group = str(viewer.status.group_ID)
    if viewer.dead or not member(viewer, group):
        return
    for cat in owner.all_cats.values():
        if cat is viewer or not member(cat, group):
            continue
        book = getattr(getattr(cat, "history", None), "beginning", None) or {}
        rows = book.get("brook_life_events") if isinstance(book, dict) else None
        if not isinstance(rows, list):
            continue
        for row in rows[-32:]:
            if not isinstance(row, dict) or row.get("kind") != KIND:
                continue
            info = row.get("details")
            if not isinstance(info, dict) or info.get("group") != group:
                continue
            when = info.get("ww_tick")
            ids = info.get("actors")
            if (type(when) is not int or not start <= when <= now
                    or info.get("topic") not in ("company", "grooming", "competition", "peer", "herbs")
                    or not valid_attendance(ids) or len(ids) != 2 or ids[0] != cat.ID
                    or viewer.ID in ids or ids != row.get("involved")
                    or row.get(WITNESSES) != dict(schema=1, ids=ids)
                    or not isinstance(row.get("text"), str)):
                continue
            other = owner.all_cats.get(ids[1])
            if other is not None and other is not cat and member(other, group):
                yield escape(row["text"].strip(), quote=False), list(ids)


def outcome_keys(event, owner):
    """Identify the same public death or litter across separate news accounts."""
    from .event_records import PUBLIC_DEATH, valid_origin
    from .death_episodes import saved, token

    projected = getattr(event, "_ww_public_outcomes", None)
    if projected is not None:
        return projected
    kinds = set(event.types)
    origin = getattr(event, "_ww_event_origin", None)
    if "birth_death" not in kinds or kinds & {"relation", "interaction", "patrol"} or not valid_origin(origin):
        return set()
    if any("private" in kind for kind in kinds) or getattr(event, "_brook_private_news", False):
        return set()
    fields = getattr(event, "_ww_event_unknown_fields", {}) or {}
    if any(key in fields for key in ("ww_private_leader_life", "ww_grief_witnesses", "ww_private_thought")):
        return set()
    if fields.get(PUBLIC_DEATH):
        return {("death", fields[PUBLIC_DEATH])}
    keys = set()
    for identifier in event.cats_involved:
        cat = owner.all_cats.get(identifier)
        if cat is None:
            continue
        if cat.dead and BIRTH_ATTENDANCE not in fields and "observed_change" not in kinds:
            try:
                death = saved(cat)
            except ValueError:
                continue
            if death and death.get("tick") == origin["tick"]:
                keys.add(("death", token(cat)))
            continue
        history = getattr(getattr(cat, "history", None), "beginning", None) or {}
        row = history.get("ww_litter_news")
        if (isinstance(row, dict) and row.get("kind") in ("birth", "arrival", "adoption")
                and row.get("moon") == origin["tick"] // 4 and isinstance(row.get("members"), list)
                and identifier in row["members"] and all(isinstance(i, str) for i in row["members"])):
            keys.add(("litter", tuple(sorted(row["members"])), row["moon"]))
    return keys


def deduplicate_announcements(events, owner):
    from .event_records import PUBLIC_DEATH

    def generic(event):
        return (getattr(event, "_ww_public_projection", False)
                or PUBLIC_DEATH in (getattr(event, "_ww_event_unknown_fields", {}) or {}))

    covered = set()
    reactions = {}
    for event in events:
        fields = getattr(event, "_ww_event_unknown_fields", {}) or {}
        if not generic(event):
            covered.update(outcome_keys(event, owner))
        elif PUBLIC_DEATH in fields and isinstance(event.text, str):
            aside = event.text.partition("<br>")[2]
            if aside:
                reactions[("death", fields[PUBLIC_DEATH])] = aside
    result = []
    seen = set(covered)
    for event in events:
        if generic(event):
            keys = outcome_keys(event, owner)
            if keys and keys <= seen:
                continue
            seen.update(keys)
        elif reactions and "birth_death" in event.types and isinstance(event.text, str):
            # Preserve the player's memory alongside the scene, without changing saved text.
            lines = [reactions.pop(key) for key in sorted(outcome_keys(event, owner)) if key in reactions]
            if lines:
                event = copy(event)
                event.text = "<br>".join([event.text.rstrip(), *dict.fromkeys(lines)])
        result.append(event)
    return result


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
                or fact["uid"] in seen):
            continue
        source = social_news.heard_source(viewer, row)
        if source is None:
            continue
        words = row.get("heard_words") or row.get("spoken")
        if not isinstance(words, str) or not words.strip():
            continue
        text = f'{name} told you, “{words.strip()}”'
        if fact.get("topic") == "before_council":
            origin = fact["origin"]
            if (origin.get("player") != viewer.ID or origin.get("voter") != speaker
                    or not fact["private"] or row.get("pledged") is not True
                    or source.get("pledged") is not True or words != fact["statement"]):
                continue
            text = f'You said, “{fact["source_text"]}”\n\n{name} replied, “{words.strip()}”'
            row = dict(row, heard_words=text)
        seen.add(fact["uid"])
        yield dict(
            text=text,
            cats=[speaker, viewer.ID],
            names=social_news.heard_cast(row, owner.all_cats),
            patrol=fact["kind"] == "patrol",
            source=fact["uid"],
        )

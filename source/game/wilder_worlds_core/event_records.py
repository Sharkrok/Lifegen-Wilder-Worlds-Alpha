from pathlib import Path
from copy import deepcopy
from collections import Counter
import hashlib, json

KNOWN = frozenset(("text", "types", "cats_involved", "cat_dict"))
ARCHIVE = "ww-event-records.json"


MOON_FEED = "ww_skip_moon"


ORIGIN = "ww_event_origin"
VIEWPOINT = "ww_alert_viewer"
PUBLIC_INJURIES = "ww_public_injuries"
PUBLIC_DEATH = "ww_public_death"

# These describe injuries that other cats can see, without revealing who caused them.
VISIBLE_INJURIES = {
    "claw-wound": "claw wounds", "bite-wound": "a bite wound", "cat bite": "a bite wound",
    "beak bite": "a puncture wound", "snake bite": "swelling around a bite wound",
    "rat bite": "a bite wound", "broken jaw": "a swollen, injured jaw",
    "broken bone": "a badly injured limb", "mangled leg": "a badly injured leg",
    "dislocated joint": "a swollen joint and an uneven stride", "sprain": "a sprained limb",
    "mangled tail": "an injured tail", "bruises": "bruising", "cracked pads": "split paw pads",
    "scrapes": "fresh scrapes", "small cut": "a cut", "torn pelt": "a torn patch of skin",
    "torn ear": "a torn ear", "frostbite": "cold-damaged skin", "burn": "a burn",
    "severe burn": "severe burns", "damaged eyes": "an injured eye",
    "quilled by a porcupine": "quills lodged in their skin", "broken back": "difficulty moving after a back injury",
    "bee sting": "a swollen sting", "blood loss": "a bleeding wound", "head damage": "a head injury",
    "concussion": "a head injury with dizziness", "envenomated": "a venomous sting or bite",
}


def weekly_prompt(event, actor, tick, action, recap):
    fields = dict(getattr(event, "_ww_event_unknown_fields", None) or {})
    fields["ww_weekly_prompt"] = dict(actor=actor, tick=tick, action=action, recap=recap)
    event._ww_event_unknown_fields = fields


def current_prompt(event, actor, tick):
    fields = getattr(event, "_ww_event_unknown_fields", None) or {}
    prompt = fields.get("ww_weekly_prompt")
    if (isinstance(prompt, dict) and prompt.get("actor") == actor
            and prompt.get("tick") == tick and isinstance(prompt.get("recap"), str)):
        return prompt
    return None


def finish_prompt(game, actor, tick, action, text=None):
    from html import escape

    for event in getattr(game, "cur_events_list", ()):
        prompt = current_prompt(event, actor, tick)
        if prompt and prompt.get("action") == action:
            event.text = escape(prompt["recap"] if text is None else text)
            event._ww_event_unknown_fields.pop("ww_weekly_prompt")


def valid_public_injuries(rows, participants, groups):
    return (isinstance(rows, list) and bool(rows)
            and all(isinstance(row, dict) and set(row) == {"id", "group", "injuries"}
                    and isinstance(row["id"], str) and row["id"] in participants
                    and isinstance(row["group"], str) and row["group"] in groups
                    and isinstance(row["injuries"], list) and bool(row["injuries"])
                    and all(isinstance(name, str) and name in VISIBLE_INJURIES for name in row["injuries"])
                    and len(row["injuries"]) == len(set(row["injuries"])) for row in rows)
            and len(rows) == len({row["id"] for row in rows}))


def visible_health(event, game, owner):
    origin = getattr(event, "_ww_event_origin", None)
    if not valid_origin(origin) or "health" not in event.types or "birth_death" in event.types:
        return
    from .hearing_jurisdiction import current_group

    earlier = set()
    for notice in getattr(game, "cur_events_list", ()):
        previous = getattr(notice, "_ww_event_origin", None)
        rows = (getattr(notice, "_ww_event_unknown_fields", {}) or {}).get(PUBLIC_INJURIES)
        if (valid_origin(previous) and previous["tick"] == origin["tick"]
                and valid_public_injuries(rows, notice.cats_involved, previous["groups"])):
            earlier.update((row["id"], name) for row in rows for name in row["injuries"])
    observations = []
    for identifier in dict.fromkeys(event.cats_involved):
        cat = owner.all_cats.get(identifier)
        group = current_group(cat, game.clan)
        if group not in origin["groups"] or not getattr(cat, "in_camp", False):
            continue
        injuries = [name for name, case in getattr(cat, "injuries", {}).items()
                    if name in VISIBLE_INJURIES and isinstance(case, dict)
                    and case.get("moon_start") == game.clan.age and case.get("event_triggered") is True
                    and (identifier, name) not in earlier]
        if injuries:
            observations.append(dict(id=identifier, group=group, injuries=injuries))
    if observations:
        fields = dict(getattr(event, "_ww_event_unknown_fields", None) or {})
        fields[PUBLIC_INJURIES] = observations
        event._ww_event_unknown_fields = fields


def at_meeting(game, group):
    from .hearing_jurisdiction import current_group

    world = getattr(game, "clan", None)
    viewer = getattr(world, "your_cat", None)
    if group is not None and viewer is not None and current_group(viewer, world) == str(group):
        return viewer
    return None


def clan_announcement(event, game, group):
    from .personal_feed import ATTENDANCE

    viewer = at_meeting(game, group)
    if viewer is not None and hasattr(event, "cats_involved"):
        fields = dict(getattr(event, "_ww_event_unknown_fields", None) or {})
        people = fields.get(ATTENDANCE, event.cats_involved) or ()
        fields[ATTENDANCE] = list(dict.fromkeys(i for i in (*people, viewer.ID) if isinstance(i, str) and i))
        event._ww_event_unknown_fields = fields
    return event


def camp_announcement(event, game, group, *, public=False):
    from .services import optional_callback

    viewer = at_meeting(game, group)
    away = optional_callback(game, "native.camp.away_on_journey")
    presence = optional_callback(game, "native.camp.physical-presence")
    if viewer is not None and (
        public or viewer.ID in event.cats_involved
        or getattr(viewer, "moons", 0) >= 2
        and getattr(viewer, "in_camp", False)
        and not (away and away(viewer))
        and (presence is None or presence()(viewer))
    ):
        clan_announcement(event, game, group)
    return stamp(event, game, [str(group)])


def valid_viewpoint(raw):
    viewer = raw.get(VIEWPOINT)
    return (
        isinstance(viewer, str) and bool(viewer.strip())
        and isinstance(raw.get("types"), (list, tuple))
        and isinstance(raw.get("cats_involved"), (list, tuple))
        and viewer in raw["cats_involved"]
        and (
            "alert" in raw["types"]
            # The weekly recap is personal even though it appears in Miscellaneous.
            or (tuple(raw["types"]) == ("misc",) and raw["cats_involved"][0] == viewer
                and valid_origin(raw.get(ORIGIN)))
        )
    )


def valid_origin(value):
    return (
        isinstance(value, dict)
        and set(value) == {"tick", "groups"}
        and type(value["tick"]) is int
        and value["tick"] >= 0
        and isinstance(value["groups"], list)
        and all(isinstance(group, str) and group for group in value["groups"])
        and len(value["groups"]) == len(set(value["groups"]))
    )


def stamp(event, game, groups):
    from integration.quarter_moon.clock import Calendar

    world = getattr(game, "clan", None)
    if type(getattr(world, "age", None)) is int:
        clock = Calendar.load(world.age, getattr(world, "_ww_weekly_clock", None))
        event._ww_event_origin = dict(tick=clock.tick, groups=sorted(set(groups)))
    return event


def clan_notice(event, game, group=None):
    if group is None:
        from .hearing_jurisdiction import current_group

        group = current_group(game.clan.your_cat, game.clan)
    kinds = getattr(event, "types", None) or ()
    if "ceremony" in kinds or not getattr(event, "cats_involved", ()):
        clan_announcement(event, game, group)
    return stamp(event, game, [str(group)] if group is not None else [])


def announce_newcomers(source, event, owner, game):
    from .hearing_jurisdiction import current_group

    viewer = game.clan.your_cat
    group = current_group(viewer, game.clan)
    if group is None or any("private" in kind for kind in event.types):
        return
    if viewer.ID in event.cats_involved:
        from .personal_feed import witnessed

        if witnessed(event, viewer):
            return
    newcomers = {cat.ID: cat for block in source.new_cats if isinstance(block, list) for cat in block
                 if cat is not None and owner.all_cats.get(cat.ID) is cat
                 and cat.ID in event.cats_involved and current_group(cat, game.clan) == group}
    announce_arrival(game, newcomers.values())


def announce_arrival(game, cats):
    from html import escape
    from .hearing_jurisdiction import current_group
    from .litter_news import joined_names
    from scripts.event_class import Single_Event

    viewer = getattr(game.clan, 'your_cat', None)
    group = current_group(viewer, game.clan) if viewer is not None else None
    if group is None:
        return
    reported = {identifier for event in game.cur_events_list
                for identifier in getattr(event, '_ww_public_arrival_ids', ())}
    newcomers = {cat.ID: cat for cat in cats if cat is not viewer and cat.ID not in reported
                 and current_group(cat, game.clan) == group}
    if not newcomers:
        return
    names = joined_names([escape(str(cat.name)) for cat in newcomers.values()])
    text = f"{names} {'has' if len(newcomers) == 1 else 'have'} been welcomed into the Clan."
    notice = Single_Event(text, ["misc"], list(newcomers))
    notice._ww_public_arrival_ids = list(newcomers)
    clan_announcement(notice, game, group)
    stamp(notice, game, [group])
    game.cur_events_list.append(notice)


def share_death_scene(game, event, victims):
    """Deliver the original public account only to the Clan that lost these cats."""
    from .death_episodes import saved

    origin = getattr(event, "_ww_event_origin", None)
    if (not victims or not valid_origin(origin) or len(origin["groups"]) != 1
            or "birth_death" not in event.types
            or set(event.types) - {"birth_death", "misc", "health", "other_clans"}
            or getattr(event, "_ww_event_unknown_fields", None)
            or getattr(event, "_brook_private_news", False)):
        return
    group = origin["groups"][0]
    viewer = at_meeting(game, group)
    if viewer is None or viewer.dead or viewer.ID in event.cats_involved:
        return
    for cat in victims:
        if (cat is None or not cat.dead or cat.ID not in event.cats_involved
                or str(cat.status.get_last_living_group()) != group
                or (saved(cat) or {}).get("tick") != origin["tick"]):
            return
    clan_announcement(event, game, group)


def share_clinic_loss(game, cat, start):
    if not getattr(cat, "dead", False):
        return
    for event in game.cur_events_list[start:]:
        if (getattr(event, "cat_dict", None) or {}).get("m_c") is cat:
            share_death_scene(game, event, [cat])


def announce_death(game, cat, group):
    from html import escape
    from .death_episodes import saved, token

    viewer = at_meeting(game, group)
    events = getattr(game, "cur_events_list", None)
    if viewer is None or viewer is cat or viewer.dead or events is None:
        return
    death = saved(cat)
    if death is None:
        return
    key = token(cat)
    if any((getattr(event, "_ww_event_unknown_fields", {}) or {}).get(PUBLIC_DEATH) == key
           for event in events):
        return
    from scripts.event_class import Single_Event

    name = escape(str(cat.name))
    text = f"{name} has died."
    if getattr(viewer, "in_camp", False):
        # A public reaction can be seen in camp even when the circumstances
        # of the death and individual cats' private grief are unknown.
        text = f"The Clan gathers to mourn {name}. For a moment, the clearing falls silent."
        notice_only = text
        from .affectionate_gifts import public_parents
        from .personal_friend_stories import KEY

        family = public_parents(viewer)
        history = getattr(getattr(viewer, "history", None), "beginning", None) or {}
        stories = history.get(KEY, {})
        bond = stories.get(cat.ID) if isinstance(stories, dict) else None
        if cat.ID in getattr(viewer, "mate", ()):
            text += " You look for your mate in the crowd before you remember."
        elif cat.ID in family:
            text += f" For a heartbeat you want to go and tell {name} how much this hurts."
        elif viewer.ID in public_parents(cat):
            text += " You try to remember the last thing you said to your kit."
        elif family.intersection(public_parents(cat)):
            text += " You listen for your sibling’s voice among the others."
        elif isinstance(bond, dict) and bond.get("tradition") and not bond.get("closed"):
            text += (" You had a story saved up for next moon. Now you can’t remember how it ends."
                     if bond["tradition"] == "quick_joke" else
                     " You find yourself leaving room beside you in your usual spot.")
        elif getattr(getattr(viewer, "relationships", {}).get(cat.ID), "like", 0) >= 25:
            memories = (
                f"You keep expecting to hear {name} calling your name.",
                f"You turn to make room for {name} beside you.",
                f"You wish you’d known it was your last chance to speak to {name}.",
                f"For a moment, a flick of a tail in the crowd looks just like {name}’s.",
            )
            # Vary the memory within a busy week without changing simulation rolls.
            losses = sum(PUBLIC_DEATH in (getattr(e, "_ww_event_unknown_fields", {}) or {})
                         for e in events)
            text += " " + memories[losses % len(memories)]
        if text != notice_only:
            text = notice_only + "<br>" + text[len(notice_only):].strip()
    notice = Single_Event(text, ["birth_death"], [cat.ID])
    notice._ww_event_unknown_fields = {PUBLIC_DEATH: key}
    clan_announcement(notice, game, group)
    events.append(stamp(notice, game, [group]))


def finish_clan_arrival(cat, children, already_member, owner, game):
    from .relationship_options import retire_unmet_arrival

    if already_member or not cat.status.alive_in_player_clan or game.clan is None:
        return
    arrivals = [cat, *(owner.all_cats[identifier] for identifier in children if identifier in owner.all_cats)]
    for newcomer in arrivals:
        retire_unmet_arrival(newcomer, owner.all_cats, game.clan.your_cat)
        if not getattr(newcomer, "thought", None) and getattr(newcomer, "moons", 0) >= 6:
            newcomer.thought = "Is trying to remember which den is which"
    announce_arrival(game, arrivals)


def capture_origin(event, owner, game):
    # A healer or visiting relative can be named in another Clan's private news.
    # For those stories it is the subject's home that matters.
    viewer = getattr(getattr(getattr(game, "clan", None), "your_cat", None), "ID", None)
    if viewer and "alert" in (getattr(event, "types", None) or ()) and viewer in event.cats_involved:
        event._ww_alert_viewer = viewer
    bindings = getattr(event, "cat_dict", None) or {}
    subject = bindings.get("m_c")
    kinds = getattr(event, "types", ()) or ()
    if subject is not None and any(k in kinds for k in ("health", "birth_death", "ceremony")):
        people = [subject]
    else:
        cats = getattr(owner, "all_cats", {})
        people = [cats.get(str(getattr(i, "ID", i))) for i in (getattr(event, "cats_involved", None) or ())]
    groups = set()
    for cat in people:
        status = getattr(cat, "status", None)
        if getattr(cat, "dead", False):
            group = getattr(status, "get_last_living_group", lambda: None)()
        else:
            group = getattr(status, "group_ID", None)
        if group is not None:
            groups.add(str(group))
    if people:
        stamp(event, game, groups)
        visible_health(event, game, owner)


def _valid_feed(feed):
    if not isinstance(feed, dict) or set(feed) != {"schema", "player", "clan", "start", "past"}:
        return False
    if (
        type(feed["schema"]) is not int or feed["schema"] != 1
        or type(feed["start"]) is not int or feed["start"] < 0
        or not all(isinstance(feed[k], str) and feed[k] for k in ("player", "clan"))
        or not isinstance(feed["past"], list) or len(feed["past"]) > 3
    ):
        return False
    for week in feed["past"]:
        if not isinstance(week, list):
            return False
        for row in week:
            if not isinstance(row, dict) or not KNOWN.issubset(row):
                return False
            if not isinstance(row["text"], str) and not (
                isinstance(row["text"], list) and all(isinstance(s, str) for s in row["text"])
            ):
                return False
            if not all(isinstance(row[key], list) for key in ("types", "cats_involved")):
                return False
            if not all(isinstance(kind, str) for kind in row["types"]):
                return False
            if not isinstance(row["cat_dict"], dict) or not all(
                isinstance(cat, str) for cat in (*row["cat_dict"].values(), *row["cats_involved"])
            ):
                return False
    return True


def _at_current_week(feed, clan):
    from integration.quarter_moon.clock import Calendar

    player = getattr(clan, "your_cat", None)
    if player is None or feed["player"] != player.ID or feed["clan"] != clan.name:
        return False
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    return clock.tick == feed["start"] + len(feed["past"]) + 1


def _save_feed(archive, clan):
    # Other versions can leave fields here. Only replace a recap we understand.
    if MOON_FEED in archive and not _valid_feed(archive[MOON_FEED]):
        return
    archive.pop(MOON_FEED, None)
    feed = getattr(clan, "_ww_loaded_moon_feed", None)
    active = getattr(clan, "_ww_moon_view", None)
    run = active() if active else None
    if run is not None:
        feed = run.saved_feed(clan)
    if feed and _valid_feed(feed) and _at_current_week(feed, clan):
        archive[MOON_FEED] = feed


def _nursery_event(row, involved):
    if (not isinstance(row, dict) or type(row.get("tick")) is not int or row["tick"] < 0
            or not isinstance(involved, list) or not isinstance(row.get("actor"), str)
            or not row["actor"] or row["actor"] not in involved):
        return False
    if set(row) == {"actor", "tick", "opportunity"}:
        return row["opportunity"] is True
    return (
        set(row) == {"actor", "tick", "scene", "source", "participants", "learned"}
        and isinstance(row["scene"], str) and bool(row["scene"])
        and isinstance(row["participants"], list)
        and row["actor"] in row["participants"]
        and all(isinstance(uid, str) and uid and uid in involved for uid in row["participants"])
        and all(v is None or isinstance(v, str) and v for v in (row["source"], row["learned"]))
    )


def _participants(raw):
    cats = raw.get("cats_involved")
    return (
        isinstance(cats, list) and bool(cats)
        and all(isinstance(uid, str) and uid.strip() for uid in cats)
        and len(set(cats)) == len(cats)
    )


def _kit_care_event(raw):
    care = raw.get("ww_dependent_kit_care")
    if (not isinstance(care, dict) or set(care) not in ({"tick", "carer", "kits", "kind"},
                                                       {"tick", "carer", "kits", "kind", "mother", "reason"})
            or type(care["tick"]) is not int or care["tick"] < 0
            or not isinstance(care["kits"], list) or not care["kits"]
            or raw.get("types") != ["misc", "relation"] or not _participants(raw)):
        return False
    if "mother" in care:
        return (care["kind"] == "family" and care["reason"] in ("prey", "patrol")
                and raw["cats_involved"] == [care["carer"], *care["kits"], care["mother"]])
    if care["kind"] in ("family", "nursery"):
        return raw["cats_involved"] == [care["carer"], *care["kits"]]
    return (care["kind"] in ("housefolk", "unavailable")
            and care["carer"] is None and raw["cats_involved"] == care["kits"])


def _rescue_event(raw):
    rescue = raw.get("ww_newborn_rescue")
    if (not isinstance(rescue, dict)
            or set(rescue) != {"source", "carer", "kits", "kind", "introduced"}
            or type(rescue["introduced"]) is not bool
            or not _participants(raw)
            or rescue["source"] not in (
                "birth_no_parents", "birth_alone", "birth_one_parent", "birth_two_parents",
                "birth_one_adoptive_parent", "birth_two_adoptive_parents",
                "birth_one_parent_outsider", "birth_two_parent_outsiders",
                "birth_two_kittypet_parents", "birth_two_rogue_parents",
                "birth_two_loner_parents", "birth_mixed_outsider_parents",
            )):
        return False
    if not rescue["introduced"] and rescue["source"] != "birth_alone":
        return False
    if rescue["kind"] == "housefolk":
        return (not rescue["introduced"] and rescue["carer"] is None
                and rescue["kits"] == raw["cats_involved"])
    return (rescue["kind"] in ("family", "nursery")
            and (not rescue["introduced"] or rescue["kind"] == "nursery")
            and isinstance(rescue["kits"], list) and bool(rescue["kits"])
            and [rescue["carer"], *rescue["kits"]] == raw["cats_involved"])


def _pregnancy_event(raw):
    news = raw.get("ww_public_pregnancy")
    bindings = raw.get("cat_dict")
    kinds = raw.get("types")
    return (
        isinstance(news, dict) and set(news) == {"schema", "subject", "group", "onset"}
        and type(news["schema"]) is int and news["schema"] == 1
        and type(news["onset"]) is int and news["onset"] >= 0
        and isinstance(news["group"], str) and bool(news["group"].strip())
        and isinstance(kinds, list) and "birth_death" in kinds
        and all(isinstance(kind, str) and "private" not in kind for kind in kinds)
        and isinstance(bindings, dict) and bindings.get("m_c") == news["subject"]
        and _participants(raw) and news["subject"] in raw["cats_involved"]
    )


def _camp_scene(raw):
    row = raw.get("ww_camp_story_witnesses")
    if (not isinstance(row, dict) or set(row) != {"actors", "witnesses"}
            or raw.get("types") != ["misc", "relation"] or not _participants(raw)):
        return False
    witnesses = row["witnesses"]
    actors = row["actors"]
    return (witnesses == raw["cats_involved"] and isinstance(actors, list)
            and len(actors) in (2, 3) and len(actors) + 1 == len(witnesses)
            and all(isinstance(key, str) for key in actors)
            and len(set(actors)) == len(actors) and set(actors) < set(witnesses))


def _player_ceremony(raw):
    row = raw.get("ww_player_ceremony")
    origin = raw.get(ORIGIN)
    if (not isinstance(row, dict) or raw.get("types") != ["alert", "ceremony"]
            or not _participants(raw) or not valid_origin(origin)
            or set(row) != {"schema", "source", "source_sha256", "group", "mentor", "speaker"}):
        return False
    digest = row["source_sha256"]
    return (type(row["schema"]) is int and row["schema"] == 1
            and isinstance(row["source"], str) and bool(row["source"].strip())
            and isinstance(digest, str) and len(digest) == 64
            and all(c in "0123456789abcdef" for c in digest)
            and row["group"] in origin["groups"]
            and all(row[k] is None or row[k] in raw["cats_involved"] for k in ("speaker", "mentor")))


def _activity_fields(raw):
    key = raw.get("ww_weekly_activity")
    if not isinstance(key, str) or not _participants(raw):
        return set()
    parts = key.split("|")
    if len(parts) == 5 and parts[0] == "mentor_cover":
        _, tick, pupil, supervisor, index = parts
        if (not tick.isascii() or not tick.isdecimal() or pupil == supervisor
                or pupil not in raw["cats_involved"] or supervisor not in raw["cats_involved"]):
            return set()
        # The last field is the plan number, just as for a scheduled patrol.
        parts = ["planned_patrol", tick, pupil, index]
    if len(parts) != 4:
        return set()
    source, tick, group, serial = parts
    if not (tick.isascii() and tick.isdecimal() and group.strip() and serial.strip()):
        return set()
    if source == "personal_activity":
        crew = raw["cats_involved"]
        if (serial not in ("dawn", "daytime", "dusk", "night")
                or group not in crew and group != "npc:" + ",".join(sorted(crew))):
            return set()
    elif source == "weekly_activity":
        if serial not in raw["cats_involved"]:
            return set()
    elif (source not in ("planned_patrol", "remaining_patrol", "report_followup")
          or not serial.isascii() or not serial.isdecimal()):
        return set()
    # A mentor's progress report links the assignment without an outing kind.
    if "ww_outing_kind" not in raw:
        return {"ww_weekly_activity"} if raw.get("types") == ["patrol"] else set()
    if (raw.get("types") == ["misc", "relation"]
            and raw["ww_outing_kind"] in ("training", "hunting", "border", "med", "camp", "rest", "meeting")):
        return {"ww_weekly_activity", "ww_outing_kind"}
    return set()


def _camp_exchange(raw):
    keys = {"ww_camp_news", "ww_nursery_births"}.intersection(raw)
    if (len(keys) != 1 or not _participants(raw) or not isinstance(raw.get("text"), str)
            or not isinstance(raw.get("types"), (tuple, list)) or "interaction" not in raw["types"]):
        return set()
    row = raw[next(iter(keys))]
    if not isinstance(row, dict) or set(row) != {"speaker", "listener", "source", "viewpoint"}:
        return set()
    source = row["source"]
    pair = (row["speaker"], row["listener"])
    if (not isinstance(source, str) or len(source) != 64
            or any(c not in "0123456789abcdef" for c in source)
            or pair[0] == pair[1] or row["viewpoint"] not in pair
            or not all(i in raw["cats_involved"] for i in pair)):
        return set()
    return keys


def _outdoor_fields(raw):
    from .outdoor_incidents import SCENES

    accepted = set()
    for field in ("ww_outdoor_incident", "ww_outdoor_companion_incident"):
        row = raw.get(field)
        if not isinstance(row, dict) or not _participants(raw):
            continue
        required = {"episode", "source", "source_hash", "actor", "companion", "reported_tick", "outing"}
        if not required <= row.keys() or row.keys() - required - {
            "ground_conditions", "argument_opponent", "war_opponent", "lesson", "survived"
        }:
            continue
        if not all(isinstance(row[key], str) and row[key] for key in ("episode", "source", "source_hash", "actor")):
            continue
        if ((row["source"], row["source_hash"]) not in SCENES
                or row["actor"] not in raw["cats_involved"]
                or row["companion"] is not None and row["companion"] not in raw["cats_involved"]
                or type(row["reported_tick"]) is not int or row["reported_tick"] < 0
                or not isinstance(row["outing"], dict)):
            continue
        accepted.add(field)
    return accepted


def _weekly_prompt_record(raw):
    prompt = raw.get("ww_weekly_prompt")
    if not isinstance(prompt, dict) or set(prompt) != {"actor", "tick", "action", "recap"}:
        return False
    if (type(prompt["tick"]) is not int or prompt["tick"] < 0
            or not isinstance(prompt["recap"], str) or not prompt["recap"].strip()
            or not isinstance(prompt["action"], str) or not _participants(raw)):
        return False
    cats = raw["cats_involved"]
    if prompt["actor"] not in cats:
        return False
    action = prompt["action"]
    kinds = raw.get("types")
    if action == "moonplace":
        return kinds == ["health"] and len(cats) == 1
    if action == "circle" or (action.startswith("visit:") and action[6:].strip()):
        return kinds == ["misc"] and len(cats) == 1
    if len(cats) != 2:
        return False
    if action.startswith("family:") and action[7:].strip():
        return kinds == ["relation", "misc"]
    if prompt["actor"] != cats[0]:
        return False
    if action == "sneak":
        return kinds == ["relation"]
    return action == "camp-invite|" + cats[1] and kinds == ["misc", "relation"]


def review_for_game(game):

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    providers = []
    if runtime is not None:
        for owner in sorted(runtime.selected):
            key = owner + ".event-fields"
            if key in runtime.capabilities:
                providers.append(runtime.get(key))

    def review(raw):
        accepted = _camp_exchange(raw)
        if ("ww_hideaway_receipt" in raw and raw.get("types") == ["alert"]
                and valid_viewpoint(raw) and valid_origin(raw.get(ORIGIN))
                and raw["cats_involved"] == [raw[VIEWPOINT]] and raw.get("cat_dict") == {}
                and isinstance(raw.get("text"), str) and raw["text"].strip()
                and raw["ww_hideaway_receipt"] == f"hideaway|{raw[ORIGIN]['tick']}|{raw[VIEWPOINT]}"):
            accepted.add("ww_hideaway_receipt")
        if "ww_camp_story_witnesses" in raw and _camp_scene(raw):
            accepted.add("ww_camp_story_witnesses")
        if "ww_player_ceremony" in raw and _player_ceremony(raw):
            accepted.add("ww_player_ceremony")
        origin = raw.get(ORIGIN)
        kinds = raw.get("types")
        if _weekly_prompt_record(raw):
            accepted.add("ww_weekly_prompt")
        # A personal recap can describe two other cats without listing the
        # observer as one of the participants in their conversation.
        if (kinds == ["relation"] and _participants(raw) and len(raw["cats_involved"]) == 2
                and valid_origin(origin) and raw.get("cat_dict") == {}
                and isinstance(raw.get(VIEWPOINT), str) and raw[VIEWPOINT].strip()
                and isinstance(raw.get("text"), str) and raw["text"].strip()):
            accepted.add(VIEWPOINT)
        if (_participants(raw) and valid_origin(origin) and isinstance(kinds, list) and "health" in kinds
                and "birth_death" not in kinds
                and valid_public_injuries(raw.get(PUBLIC_INJURIES), raw["cats_involved"], origin["groups"])):
            accepted.add(PUBLIC_INJURIES)
        if "ww_outdoor_incident" in raw or "ww_outdoor_companion_incident" in raw:
            accepted.update(_outdoor_fields(raw))
        if "ww_private_thought" in raw and _participants(raw):
            roles = raw.get("cat_dict")
            ids = raw["cats_involved"]
            if isinstance(roles, dict) and isinstance(raw.get("text"), str) and raw["text"].strip():
                relation = (set(roles) == {"m_c", "r_c"} and len(ids) == 2
                            and roles["m_c"] != roles["r_c"] and all(key in ids for key in roles.values())
                            and raw["ww_private_thought"] in ids
                            and raw.get("types") == ["relation", "interaction"])
                reflection = (raw.get("types") == ["misc"] and 1 <= len(ids) <= 3
                              and raw["ww_private_thought"] == roles.get("y_c")
                              and all(isinstance(uid, str) for uid in roles.values())
                              and set(roles.values()) == set(ids)
                              and set(roles) == {"y_c", *(f"r_c:{i}" for i in range(len(ids) - 1))})
                if relation or reflection:
                    accepted.add("ww_private_thought")
        if (isinstance(raw.get("ww_forest_viewer"), str) and raw["ww_forest_viewer"].strip()
                and isinstance(raw.get("text"), str) and raw["text"]):
            accepted.add("ww_forest_viewer")
        from .personal_feed import ATTENDANCE, BIRTH_ATTENDANCE, valid_attendance

        if ("ww_clinic_witnesses" in raw and raw.get("types") == ["health"]
                and _participants(raw) and len(raw["cats_involved"]) <= 2
                and raw["ww_clinic_witnesses"] == raw["cats_involved"][:1]
                and isinstance(raw.get("text"), str) and raw["text"].strip()):
            accepted.add("ww_clinic_witnesses")

        birth = raw.get(BIRTH_ATTENDANCE)
        if (birth and valid_attendance(birth) and len(birth) <= 2
                and isinstance(raw.get("types"), (list, tuple)) and "birth_death" in raw["types"]
                and isinstance(raw.get("cats_involved"), (list, tuple))
                and all(i in raw["cats_involved"] for i in birth)
                and isinstance(raw.get("cat_dict"), dict)
                and birth == [raw["cat_dict"].get(k) for k in ("m_c", "r_c")[:len(birth)]]):
            accepted.add(BIRTH_ATTENDANCE)

        if valid_attendance(raw.get(ATTENDANCE)):
            accepted.add(ATTENDANCE)
        death = raw.get(PUBLIC_DEATH)
        subjects = raw.get("cats_involved")
        if (isinstance(death, str) and raw.get("types") == ["birth_death"]
                and isinstance(subjects, list) and len(subjects) == 1
                and isinstance(subjects[0], str) and death.startswith(subjects[0] + "@")
                and death.removeprefix(subjects[0] + "@").isdecimal()
                and valid_origin(raw.get(ORIGIN))):
            accepted.add(PUBLIC_DEATH)
        if _rescue_event(raw):
            accepted.add("ww_newborn_rescue")
        if _kit_care_event(raw):
            accepted.add("ww_dependent_kit_care")
        friendly = raw.get("ww_friendly_patrol_report")
        if (isinstance(friendly, str) and raw.get("types") == ["relation", "alert"]
                and _participants(raw)):
            parts = friendly.split("|")
            if (len(parts) == 3 and parts[0] == "friendly_patrol_report"
                    and parts[1].isdecimal() and parts[2] == raw["cats_involved"][0]):
                accepted.add("ww_friendly_patrol_report")
        if runtime is not None:
            if "echoes-of-the-clans" in runtime.selected and _pregnancy_event(raw):
                accepted.add("ww_public_pregnancy")
            if "the-warriors-path" in runtime.selected:
                accepted.update(_activity_fields(raw))
        if "ww_weekly_weather" in raw:
            from .weekly_weather import valid_observation
            row = raw["ww_weekly_weather"]
            if isinstance(row, dict) and valid_observation(row, row.get("group"), row.get("tick")):
                accepted.add("ww_weekly_weather")
                viewer = raw.get("ww_weather_viewer")
                if isinstance(viewer, str) and viewer.strip():
                    accepted.add("ww_weather_viewer")
        if _nursery_event(raw.get("ww_childhood_moments"), raw.get("cats_involved")):
            accepted.add("ww_childhood_moments")
        if (runtime is not None and "echoes-of-the-clans" in runtime.selected
                and isinstance(raw.get("gathering_report_id"), str)
                and raw["gathering_report_id"].strip()):
            accepted.add("gathering_report_id")
        for provider in providers:
            values = provider(raw)
            if (
                not isinstance(values, (set, frozenset))
                or not values <= set(raw) - KNOWN
            ):
                raise ValueError(
                    "Owned event field reviewer returned an invalid result"
                )
            accepted.update(values)
        return accepted

    return review


def unrecognized(raw, field_review):
    # An unfamiliar field can belong to an expansion or a newer save format.
    # Keep the original row available rather than dropping data we cannot read.
    extra = set(raw) - KNOWN - (field_review(raw) if field_review is not None else set())
    if valid_viewpoint(raw):
        extra.discard(VIEWPOINT)
    if valid_origin(raw.get(ORIGIN)):
        extra.discard(ORIGIN)
    return extra


def read_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return deepcopy(default)
    except (OSError, UnicodeError, ValueError) as error:
        raise RuntimeError(
            "Saved event data needs review before saving this Clan."
        ) from error


def read_rows(folder):
    rows = read_json(Path(folder) / "events.json", [])
    if not isinstance(rows, list):
        raise RuntimeError("Saved event feed needs review before saving this Clan.")
    return rows


def read_archive(folder):
    path = Path(folder) / ARCHIVE
    value = read_json(path, {"schema": 1, "records": {}})
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("records"), dict)
    ):
        raise RuntimeError("Saved event archive needs review before saving this Clan.")
    if any(
        not isinstance(row, dict) or "payload" not in row
        for row in value["records"].values()
    ):
        raise RuntimeError(
            "Saved event archive records need review before saving this Clan."
        )
    return value


def context(clan):
    clock = getattr(clan, "_ww_weekly_clock", None)
    return {
        "clan": clan.name,
        "observed_moon": clan.age,
        "observed_week": clock.get("week") if isinstance(clock, dict) else None,
    }


def collect(rows, events, clan, *, field_review=None):
    if len(rows) != len(events):
        raise RuntimeError("Event preservation needs one result per source row.")
    counts = Counter()
    result = {}
    observed = context(clan)
    for raw, event in zip(rows, events):
        reasons = []
        if event is None:
            reasons.append("unsupported-record")
        elif isinstance(raw, dict):
            if unrecognized(raw, field_review):
                reasons.append("unrecognized-fields")
            if getattr(event, "_ww_unresolved_cat_dict", None):
                reasons.append("unresolved-participants")
        if not reasons:
            continue
        encoded = json.dumps(
            raw, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        )
        counts[encoded] += 1
        key = json.dumps(
            [observed, encoded, counts[encoded]],
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        uid = hashlib.sha256(key.encode("utf-8")).hexdigest()
        result[uid] = {
            "payload": deepcopy(raw),
            "observed": deepcopy(observed),
            "reasons": reasons,
        }
    return result


def loaded(folder, rows, events, clan, *, field_review=None):
    feed = read_archive(folder).get(MOON_FEED)
    clan._ww_moon_view = None
    clan._ww_loaded_moon_feed = feed if _valid_feed(feed) else None
    pending = deepcopy(getattr(clan, "_ww_event_pending_records", {}))
    pending.update(collect(rows, events, clan, field_review=field_review))
    clan._ww_event_pending_records = pending


def prepare(folder, events, clan, *, field_review=None):
    read_rows(folder)
    archive = read_archive(folder)
    rows = [event.to_dict() for event in events]
    archive["records"].update(deepcopy(getattr(clan, "_ww_event_pending_records", {})))
    archive["records"].update(collect(rows, events, clan, field_review=field_review))
    _save_feed(archive, clan)
    return rows, archive if MOON_FEED in archive or archive["records"] or (
        Path(folder) / ARCHIVE
    ).exists() else None


def preflight(folder):
    read_rows(folder)
    read_archive(folder)


def unsupported_fields(folder, cat_ids, *, field_review=None):
    result = []
    from .historical_cats import HistoricalCats

    historical = HistoricalCats(folder)

    def known(identifier):
        if str(identifier) in cat_ids:
            return True
        try:
            return historical.get(identifier) is not None
        except (ValueError, TypeError, KeyError, OSError):
            return False

    def inspect(raw, prefix):
        if (
            not isinstance(raw, dict)
            or "text" not in raw
            or not isinstance(raw["text"], (str, list))
            or (
                isinstance(raw["text"], list)
                and any(not isinstance(part, str) for part in raw["text"])
            )
        ):
            result.append(prefix + ".unsupported-record")
            return
        result.extend(
            prefix + "." + str(key) for key in sorted(unrecognized(raw, field_review))
        )
        bindings = raw.get("cat_dict") or {}
        if isinstance(bindings, dict):
            result.extend(
                prefix + ".cat_dict." + str(role)
                for role, key in bindings.items()
                if not known(key)
            )

    for index, raw in enumerate(read_rows(folder)):
        inspect(raw, "events." + str(index))
    archive = read_archive(folder)
    known_keys = {"schema", "records"}
    if _valid_feed(archive.get(MOON_FEED)):
        known_keys.add(MOON_FEED)
        for week, rows in enumerate(archive[MOON_FEED]["past"]):
            for index, raw in enumerate(rows):
                inspect(raw, f"moon_feed.{week}.{index}")
    result.extend("archive." + key for key in sorted(set(archive) - known_keys))
    for key, row in archive["records"].items():
        prefix = "archive." + key[:12]
        result.extend(
            prefix + "." + str(name)
            for name in sorted(set(row) - {"payload", "observed", "reasons"})
        )
        observed = row.get("observed")
        reasons = row.get("reasons")
        if (
            len(key) != 64
            or any(c not in "0123456789abcdef" for c in key)
            or not isinstance(observed, dict)
            or set(observed) != {"clan", "observed_moon", "observed_week"}
            or not isinstance(observed.get("clan"), str)
            or not observed["clan"]
            or type(observed.get("observed_moon")) is not int
            or observed["observed_moon"] < 0
            or observed.get("observed_week") is not None
            and (
                type(observed["observed_week"]) is not int
                or not 0 <= observed["observed_week"] < 4
            )
            or not isinstance(reasons, list)
            or not reasons
            or any(
                reason
                not in (
                    "unsupported-record",
                    "unrecognized-fields",
                    "unresolved-participants",
                )
                for reason in reasons
            )
        ):
            result.append(prefix + ".unsupported-envelope")
        inspect(row["payload"], prefix)
    return sorted(set(result))

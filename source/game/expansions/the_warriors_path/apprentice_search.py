"""A friend at the camp entrance, after the apprentice's duties are done."""

from copy import deepcopy
from html import escape
import random
from typing import NamedTuple

from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.leadership_journey import change, savepoint
from wilder_worlds_core.services import history_beginning, rank, skill_paths

from . import activities, time_slots

KEY = "ww_apprentice_search"


class Invitation(NamedTuple):
    tick: int
    group: str
    actor: str
    friend: str
    missing: str
    mentor: str | None
    period: str
    can_fetch: bool


def _memory(cat):
    record = (getattr(getattr(cat, "history", None), "beginning", None) or {}).get(KEY)
    return record if isinstance(record, dict) else {}


def offer(owner, game):
    from .activity_native import free_outing_error

    actor = game.clan.your_cat
    if actor is None or rank(actor) != "apprentice" or actor.moons < 6:
        return
    cats = owner.all_cats
    group = current_group(actor, game.clan)
    if not group or cats.get(actor.ID) is not actor or _memory(actor):
        return
    if not activities.fit(actor, group, game):
        return
    mentor = cats.get(actor.mentor)
    friends, peers = [], []
    for cat in cats.values():
        if cat is actor or cat is mentor or current_group(cat, game.clan) != group:
            continue
        if cat.moons < 6 or rank(cat) not in ("warrior", "apprentice"):
            continue
        bond = cat.relationships.get(actor.ID)
        trusted = getattr(bond, "trust", 0) >= 20 and getattr(bond, "like", 0) >= 20
        if (trusted or rank(cat) == "apprentice") and activities.fit(cat, group, game):
            if trusted:
                friends.append(cat)
            if rank(cat) == "apprentice":
                peers.append(cat)
    if not friends or not peers:
        return
    friends.sort(key=lambda cat: (-cat.relationships[actor.ID].trust, cat.ID))
    peers.sort(key=lambda cat: cat.ID)
    week = activities.current(game)
    if not week:
        return
    last_duty = max(
        (time_slots.PERIODS.index(row["period"]) for row in week["plans"]
         if actor.ID in row["participants"] and not row.get("optional")
         and row["status"] == "completed"),
        default=-1,
    )
    for period in ("dusk", "night"):
        if time_slots.PERIODS.index(period) <= last_duty:
            continue
        if free_outing_error(owner, game, [actor], "general", period):
            continue
        for friend in friends:
            if time_slots.departure_error(friend, period, game):
                continue
            missing = next((cat for cat in peers if cat is not friend
                            and not time_slots.departure_error(cat, period, game)), None)
            if missing is None:
                continue
            available = (
                mentor is not None and rank(mentor) in activities.WARRIORS
                and activities.fit(mentor, group, game)
                and not time_slots.departure_error(mentor, period, game)
            )
            return Invitation(activities.tick(game), group, actor.ID, friend.ID,
                              missing.ID, actor.mentor, period, available)


def choose(owner, game, invitation, choice, *, rng=random):
    if (not isinstance(invitation, Invitation) or invitation != offer(owner, game)
            or choice not in ("fetch", "trail", "back")
            or choice == "fetch" and not invitation.can_fetch):
        raise activities.ActivityError("Things have changed at camp. Check your plans again.")
    cats = owner.all_cats
    actor, friend, missing = (cats[i] for i in (invitation.actor, invitation.friend, invitation.missing))
    mentor = cats.get(invitation.mentor)
    team = [actor, friend]
    if choice == "fetch":
        team.append(mentor)
    key = f"apprentice_search|{invitation.tick}|{actor.ID}"
    with savepoint(owner, game, rng, participants=team, history_participants=(),
                   journal_readonly=("records", "snapshot", "backup")):
        found = False
        if choice == "back":
            text = (
                f'You steer {friend.name} back through the thorns. "We can get a patrol to look." '
                f'You wait together while the patrol heads out. Before long, {missing.name} '
                'pads in through the other entrance, a wad of wet moss under one paw.'
            )
        else:
            if choice == "fetch":
                text = f'{mentor.name} listens, then noses a fern aside. "Look here. See the bent stems?" '
            else:
                text = f"You slip out with {friend.name}. A line of crushed ferns leads toward the stream. "
            odds = 0.70 if choice == "fetch" else 0.40
            if any("TRACKER" in skill_paths(cat) for cat in team):
                odds += 0.20
            found = rng.random() < odds
            if found:
                team.append(missing)
                text += (
                    f'You hear a sneeze. There’s {missing.name}, belly deep in a bramble patch. '
                    '"I was trying to get out without anyone seeing." It takes a while to '
                    'pick the thorns out, but you all make it home together.'
                )
            else:
                text += (
                    f'The scent ends at the water. Back in camp, you show the next patrol '
                    f'where you lost the trail. They find {missing.name} sheltering under the far bank.'
                )
            if choice == "fetch":
                change(mentor, actor, (("trust", 2),),
                       f"{actor.name} came straight to me when {missing.name} didn't show up.")
        change(friend, actor, (("trust", 2),),
               f"{actor.name} took me seriously when I was worried about {missing.name}.")
        names = {cat.ID: str(cat.name) for cat in team}
        row = dict(
            id=key, receipt_version=1, source_id=key, tick=invitation.tick, revision=0,
            group=invitation.group, leader=actor.ID, decided_by=actor.ID,
            participants=list(names), mentors={}, requests={}, names=names,
            period=invitation.period, kind="lifegen", focus="Looking for " + str(missing.name),
            status="completed", native_patrol=key, summary=escape(text), private=True,
        )
        value = deepcopy(activities.current(game))
        time_slots.check_personal(row, value["tick"])
        value.setdefault("personal_outings", []).append(row)
        time_slots.validate(value)
        history_beginning(actor)[KEY] = dict(
            invitation._asdict(), choice=choice, found=found, name=str(missing.name),
        )
        activities._write(game, value)
    return key, text


def lesson_note(row, game):
    record = _memory(game.clan.your_cat)
    return record.get("note") if record.get("lesson") == row["id"] else None


def after_lesson(row, owner, game):
    actor = game.clan.your_cat
    record = _memory(actor)
    if (not record or record.get("lesson") or record.get("actor") != actor.ID
            or row["kind"] not in ("training", "hunting", "border")
            or row["status"] != "completed" or type(record.get("tick")) is not int
            or row["tick"] <= record["tick"] or record.get("choice") not in ("trail", "back", "fetch")
            or not isinstance(record.get("name"), str) or type(record.get("found")) is not bool
            or row["group"] != record.get("group") or current_group(actor, game.clan) != row["group"]
            or rank(actor) != "apprentice" or not actor.mentor
            or row["mentors"].get(actor.ID) != actor.mentor or record.get("mentor") != actor.mentor):
        return
    mentor = owner.all_cats.get(actor.mentor)
    if (current_group(mentor, game.clan) != row["group"] or rank(mentor) not in activities.WARRIORS
            or not {actor.ID, mentor.ID}.issubset(row["participants"])):
        return
    from scripts.event_class import Single_Event

    if record["choice"] == "fetch":
        intro = f'On the way back, {mentor.name} asks if you remember looking for {record["name"]}.'
    else:
        intro = f'Walking back together, you tell {mentor.name} what happened with {record["name"]}.'
    if record["choice"] == "back":
        reply = "Two more missing apprentices wouldn’t have helped. You were right to get a patrol."
    elif record["found"]:
        reply = "What gave it away, the ferns or the sneeze? Next time I’ll hide and you can find me."
    else:
        reply = "You knew exactly where you lost the scent. That gave the patrol a place to start."
    if record["choice"] == "trail":
        reply += " And next time, wake me up before you go."
    note = f'{intro} "{reply}"'
    game.cur_events_list.append(Single_Event(escape(note), ["misc", "relation"], [actor.ID, mentor.ID]))
    record.update(lesson=row["id"], note=note)

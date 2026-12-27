"""Which young Clanmates will share a secret, and who might let it slip."""
from html import escape
from random import Random

from dialogue.voices import voice
from wilder_worlds_core import outing_memories
from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.leadership_journey import change
from wilder_worlds_core.read_queries import scope
from wilder_worlds_core.services import optional_callback, rank
from . import activities, time_slots

LIMIT = 2


def young(cat):
    return cat.moons >= 2 and (rank(cat) == "kitten" or activities.apprentice(cat))


def bond(actor, other):
    """Kinship helps, but both cats must actually like and trust each other."""
    if other is actor or not young(other):
        return 0
    first = actor.relationships.get(other.ID)
    second = other.relationships.get(actor.ID)
    if first is None or second is None:
        return 0
    if any(min(edge.like, edge.trust, edge.comfort) < 0 for edge in (first, second)):
        return 0
    strength = min(edge.like + edge.trust + edge.comfort // 2 for edge in (first, second))
    sibling = actor.is_sibling(other)
    if min(first.like, second.like) < (10 if sibling else 20) or strength < (30 if sibling else 40):
        return 0
    return min(120, strength) + 15 * sibling


def attitude(cat):
    trait = str(cat.personality.trait).lower()
    types = voice(trait)
    if trait in ("strict", "responsible", "righteous") or types & {"honest", "disciplined", "loyal"}:
        return "dutiful"
    if trait in ("rebellious", "troublesome", "unruly", "sneaky") or types & {"bold", "playful", "proud"}:
        return "daring"
    if types & {"wise", "shy", "insecure", "compassionate"}:
        return "wary"
    return "curious"


def peers(owner, game):
    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    for key in actor.relationships:
        cat = owner.all_cats.get(key)
        if member(cat, group) and (strength := bond(actor, cat)):
            yield cat, strength


def friends(owner, game, period):
    from .secret_outings import reason

    actor = game.clan.your_cat
    with scope(game):
        if reason(owner, game, None, period):
            return []
        refused = refusals(game)
        return [(cat, actor.is_sibling(cat)) for cat, _ in
                sorted(peers(owner, game), key=lambda pair: -pair[1])
                if cat.ID not in refused and not reason(owner, game, None, period, cat=cat)]


WHEN = {"dawn": "at dawn", "daytime": "after sunrise", "dusk": "at dusk", "night": "tonight"}


def invitation_words(sender, actor, period, rng):
    when = WHEN[period]
    lines = {
        "daring": [
            "“Bet I can get past the guard without so much as a whisker twitching. Want to sneak out with me {when}?”",
            "“What if we went on our own patrol {when}? We could be out of camp and back before anyone missed us.”",
        ],
        "dutiful": [
            "“I know we ought to ask first. But if we slipped just past the entrance {when}, who would it hurt?”",
            "“Promise you won’t laugh? Just once I want to leave camp without being told where to put my paws. Come with me {when}?”",
        ],
        "wary": [
            "“I nearly went out on my own. Then I heard something and ran all the way back to my nest. Would you sneak out with me {when}?”",
            "“Would you sneak out with me {when}? I’ll go first if you keep watch. We can turn back whenever you want.”",
        ],
        "curious": [
            "“I found a gap in the thorns. I can smell water on the other side. Want to slip out and see where it leads {when}?”",
            "“Do you ever wonder what the patrols leave out of their stories? Let’s sneak out {when} and see for ourselves.”",
        ],
    }[attitude(sender)]
    if actor.is_sibling(sender):
        lines.append("“You’re the only one I’d trust to cover my tracks. Let’s sneak out {when}, just like we always talk about.”")
    if rank(sender) == "kitten":
        lines.append("“I’ve been practicing my hunting crouch under the nests. Want to see if we can creep out of camp {when}?”")
    else:
        lines.append("“My mentor always turns back just when the trail gets interesting. Will you sneak out with me {when}?”")
    return rng.choice(lines).format(when=when)


def _experiences(value):
    memories = value.get("secret_experiences")
    if isinstance(memories, list):
        for m in memories:
            if (isinstance(m, dict) and type(m.get("tick")) is int
                    and isinstance(m.get("actor"), str) and isinstance(m.get("peer"), str)
                    and m.get("outcome") in ("caught", "safe", "reported")
                    and 0 <= value["tick"] - m["tick"] <= 3):
                yield m


def remember(value, actor, companions, outcome, place=None, *, trail=None):
    # Only the cats who shared this confidence remember how it went.
    now = value["tick"]
    memories = [m for m in _experiences(value) if now - m["tick"] < 3]
    for cat in companions:
        outing_memories.remember(actor, cat, now, outcome, place, trail=trail)
        memories.append(dict(actor=actor.ID, peer=cat.ID, tick=now, outcome=outcome))
    value["secret_experiences"] = memories


def recent(value, actor, peer):
    for row in reversed(list(_experiences(value))):
        if row["actor"] == actor.ID and row["peer"] == peer.ID:
            return row["outcome"]


def reluctant(past, style):
    return past == "reported" or (past == "caught" and style in ("dutiful", "wary"))


def follow_up(owner, game, previous):
    """A quiet exchange on returning to the weekly routine, once per trip."""
    from scripts.event_class import Single_Event

    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    row = next((r for r in previous.get("personal_outings", ())
                if r["kind"] == "sneaking" and r.get("private") and r["status"] == "completed"
                and r["leader"] == actor.ID and r["group"] == group
                and r["tick"] == activities.tick(game) - 1), None)
    if not row:
        return

    def here(cat):
        return (member(cat, group) and cat.in_camp and not cat.status.is_shunned(group)
                and not cat.illnesses and not cat.not_working() and not activities._away(cat, game))

    if not here(actor):
        return
    rng = Random(row["id"] + "|afterwards")
    companions = [owner.all_cats.get(key) for key in row["participants"] if key != actor.ID]
    friends = [cat for cat in companions if here(cat)]
    key = row.get("told_by")
    teller = owner.all_cats.get(key) if isinstance(key, str) else None
    if row.get("caught_by") and teller is not actor and here(teller):
        speaker = teller
        text = (f"“I’d tell again,” {speaker.name} whispers when you’re alone. “What was I supposed to do if you didn’t come back?”"
                if attitude(speaker) == "dutiful" else
                f"{speaker.name} edges up to you. “Are you still angry I told? I kept thinking, what if you couldn’t find the way back?”")
    elif friends:
        speaker = rng.choice(friends)
        name = speaker.name
        careful = attitude(speaker) in ("dutiful", "wary")
        if row.get("caught_by"):
            if careful:
                text = f"“Don’t ask me to sneak out again,” {name} murmurs. “I still jump every time someone calls my name.”"
            else:
                text = rng.choice([
                    f"{name} leans close. “Try walking toward the entrance.” You take two steps. Three heads turn. “See? They’re still watching us.”",
                    f"“I’ve found out how to get everyone’s attention,” {name} whispers. “All I have to do is look as if I’m leaving camp.”",
                ])
        elif careful:
            text = f"“I thought you’d laugh if I said I was scared,” {name} whispers. “Were you?” You remember how loud your own pawsteps sounded outside camp."
        elif row["focus"] == "secret patrol":
            text = f"“Our patrol ought to give a report,” {name} breathes into your ear. “All quiet. No sign of a single warrior who knows we went.”"
        elif actor.is_sibling(speaker):
            text = f"{name} noses a burr toward you. “Found this in my nest. Do you think we brought it back with us?” You tuck it out of sight just in case."
        else:
            text = f"“Close your eyes,” {name} whispers. “Can you still picture the way back to camp?” You trace the first bend in the trail with a claw."
    else:
        return
    event = Single_Event(escape(text, quote=False), ["misc"], [actor.ID, speaker.ID])
    event._ww_alert_viewer = actor.ID
    game.cur_events_list.append(event)


def offer(owner, game):
    from .secret_outings import eligible, reason

    actor = game.clan.your_cat
    if (not eligible(actor, game) or not young(actor)
            or not optional_callback(game, "native.territory.open_map")):
        return
    value = activities.current(game)
    if not value:
        return
    now = value["tick"]
    last = value.get("secret_invite", {})
    if last.get("actor") == actor.ID and last["tick"] >= now - 1:
        return
    # Check the shared slot below. A lesson later in the day is not an absence now.
    rng = Random(f"{game.clan.name}|whisper|{actor.ID}|{now}")
    choices = []
    with scope(game):
        periods = [p for p in time_slots.PERIODS if not reason(owner, game, None, p, planning=True)]
        if not periods:
            return
        for cat, strength in peers(owner, game):
            style = attitude(cat)
            last_trip = recent(value, actor, cat)
            if reluctant(last_trip, style):
                continue
            chance = {"daring": 25, "curious": 13, "wary": 5, "dutiful": 2}[style]
            if last_trip == "safe":
                chance += 8
            if rng.randrange(100) >= chance + (strength - 30) // 6:
                continue
            free = [p for p in periods if not reason(owner, game, None, p, cat=cat, planning=True)]
            if free:
                choices.append((cat, free))
    if not choices:
        return
    from scripts.event_class import Single_Event

    sender, free = rng.choice(choices)
    period = rng.choice(free)
    words = invitation_words(sender, actor, period, rng)
    if recent(value, actor, sender) == "safe" and rng.random() < .5:
        when = WHEN[period]
        words = f"“Remember how we got back without anyone noticing? Think we could do it again {when}?”"
    invite = dict(actor=actor.ID, sender=sender.ID, tick=now, period=period, words=words, status="pending")
    activities._write(game, dict(value, secret_invite=invite))
    text = f"{sender.name} waits until you’re alone and whispers, {words}"
    from wilder_worlds_core.camp_social_invites import REPLY_HINT
    from wilder_worlds_core.childhood import SECRET_HINT

    from wilder_worlds_core.event_records import weekly_prompt

    hint = SECRET_HINT if rank(actor) == "kitten" else REPLY_HINT
    event = Single_Event(escape(text, quote=False) + hint, ["relation"], [actor.ID, sender.ID])
    event._ww_alert_viewer = actor.ID
    weekly_prompt(event, actor.ID, now, "sneak", f"{sender.name} asked you to sneak out of camp together.")
    game.cur_events_list.append(event)


def pending(owner, game):
    from .secret_outings import eligible, reason

    actor = game.clan.your_cat
    if not eligible(actor, game):
        return None
    value = activities.current(game)
    row = value and value.get("secret_invite")
    if not row or row["tick"] != value["tick"] or row["actor"] != actor.ID or row["status"] != "pending":
        return None
    sender = owner.all_cats.get(row["sender"])
    if (member(sender, current_group(actor, game.clan)) and bond(actor, sender)
            and not reason(owner, game, None, row["period"])
            and not reason(owner, game, None, row["period"], cat=sender)):
        return row


def reply(owner, game, invite, tell):
    from integration.quarter_moon.acute_boundary import world_lock
    from scripts.event_class import Single_Event
    from .activity_native import dirty
    from .secret_outings import lookout

    with world_lock(game):
        if not invite or invite != pending(owner, game):
            raise activities.ActivityError("That invitation is no longer open.")
        actor = game.clan.your_cat
        sender = owner.all_cats[invite["sender"]]
        value = dict(activities.current(game))
        ids = [actor.ID, sender.ID]
        if tell:
            rng = Random(f"tell|{sender.ID}|{invite['tick']}")
            adult, _ = lookout(owner, game, actor, current_group(actor, game.clan), None, invite["period"], rng)
            if not adult:
                raise activities.ActivityError("You can’t find an adult to tell just now.")
            ids.append(adult.ID)
            text = (f"You tell {adult.name} about the plan to sneak out. “I’ll keep an eye on {sender.name}.” "
                    f"Later, {sender.name} brushes past you. “I thought I could trust you.”")
            change(sender, actor, (("trust", -4),), f"{actor.name} told {adult.name} about my plan to sneak out.")
            remember(value, actor, [sender], "reported")
            value["secret_watch"] = {**value.get("secret_watch", {}), sender.ID: invite["tick"] + 1}
        else:
            text = (f"“I’m staying in camp,” you whisper. {sender.name} glances at the entrance. "
                    "“All right. It wouldn’t be much fun on my own.”")
        value["secret_invite"] = dict(invite, status="reported" if tell else "declined")
        activities._write(game, value)
        from wilder_worlds_core.event_records import finish_prompt

        finish_prompt(game, actor.ID, invite["tick"], "sneak")
        event = Single_Event(escape(text, quote=False), ["relation"], ids)
        event._ww_alert_viewer = actor.ID
        game.cur_events_list.append(event)
        dirty()
        return text


def refusals(game):
    value = activities.current(game)
    row = value.get("secret_refusals", {})
    return row.get("cats", ()) if row.get("tick") == value["tick"] and row["actor"] == game.clan.your_cat.ID else ()


def ask(owner, game, period, selected):
    """Only asking commits the secret. A refusal never sends the player out alone."""
    if not selected:
        return []
    if len(set(selected)) != len(selected) or len(selected) > LIMIT:
        raise activities.ActivityError("Choose up to two different companions.")
    candidates = {cat.ID: cat for cat, _ in friends(owner, game, period)}
    if any(key not in candidates for key in selected):
        raise activities.ActivityError("Your companions have changed. Check who’s free before you leave.")
    value = activities.current(game)
    actor = game.clan.your_cat
    invitation = pending(owner, game)
    party = [candidates[key] for key in selected]
    for cat in party:
        if invitation and invitation["sender"] == cat.ID and invitation["period"] == period:
            continue
        style = attitude(cat)
        willingness = {"daring": 88, "curious": 65, "wary": 37, "dutiful": 14}[style]
        rng = Random(f"{game.clan.name}|ask|{actor.ID}|{cat.ID}|{value['tick']}")
        past = recent(value, actor, cat)
        if past == "safe":
            willingness += 10
        if not reluctant(past, style) and rng.randrange(100) < willingness + bond(actor, cat) // 5:
            continue
        from .activity_native import dirty

        refusal = dict(tick=value["tick"], actor=actor.ID, cats=[*refusals(game), cat.ID])
        activities._write(game, dict(value, secret_refusals=refusal))
        dirty()
        words = ("“We’re supposed to stay in camp. I might tell.”"
                 if style == "dutiful" else "“What if we can’t get back? Please don’t go.”")
        if past == "reported":
            words = "“You told on me the last time I trusted you. Why would I go with you now?”"
            memory = outing_memories.read(actor, cat)
            if (memory and memory["outcome"] == "reported"
                    and memory.get("answer") in ("story_outing_sorry", "story_outing_safety")):
                words = "“I know why you told. I’m still not ready to sneak out with you.”"
        elif reluctant(past, style):
            words = "“We’ve only just got them off our backs. I’m not risking it again.”"
        raise activities.ActivityError(f"{cat.name} backs away. {words}")
    return party


def informer(owner, game, actor, party, period, rng):
    """A peer has to know about this plan, either firsthand or by noticing the departure."""
    group = current_group(actor, game.clan)
    known = refusals(game)
    possible = []
    for cat in owner.all_cats.values():
        if (cat is actor or not member(cat, group) or not young(cat) or cat in party
                or not cat.in_camp or cat.illnesses or cat.not_working()
                or activities._away(cat, game) or time_slots.occupant(cat, period, game)
                or activities.presence_assignment(cat, game)[0]):
            continue
        if cat.ID in known:
            possible.append(cat)
        elif attitude(cat) in ("dutiful", "wary") and rng.random() < (0.09 + .05 * len(party)):
            possible.append(cat)
    rng.shuffle(possible)
    for cat in possible:
        chance = .78 if attitude(cat) == "dutiful" else .34
        if rng.random() < chance:
            return cat, cat.ID in known
    return None, False

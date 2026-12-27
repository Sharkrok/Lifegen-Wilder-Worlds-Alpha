from copy import deepcopy
from hashlib import sha256
import json

from wilder_worlds_core import social_news
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import optional_callback, register_optional_callbacks
from . import activities, time_slots

META = "_ww_social_news"
KINDS = frozenset(("training", "hunting", "border", "med"))
PERIODS = {
    "dawn": "at dawn",
    "daytime": "during the day",
    "dusk": "at dusk",
    "night": "at night",
}


def available(speaker, player, owner, game, *, shared_lesson=False):
    check = social_news.can_meet if shared_lesson else social_news.eligible
    if not check(speaker, player, owner, game):
        return False
    group = current_group(player, game.clan)
    if current_group(speaker, game.clan) != group:
        return False
    departed = activities.active_outside(game)

    return all(
        getattr(cat, "in_camp", False)
        and cat.ID not in departed
        and not activities._away(cat, game)
        for cat in (speaker, player)
    )


def physical_presence(owner, game):
    departed = activities.active_outside(game)
    return lambda cat: (
        owner.all_cats.get(cat.ID) is cat
        and not cat.dead
        and not cat.faded
        and getattr(cat, "in_camp", False)
        and cat.ID not in departed
        and not activities._away(cat, game)
    )


def ticket(speaker, player, owner, game, row):
    if (
        not available(speaker, player, owner, game)
        or row["group"] != current_group(player, game.clan)
        or speaker.ID not in row["participants"]
        or row["status"] != "planned"
        or row["kind"] not in KINDS
        or row.get("private")
        or not activities.live(row, owner, game)
    ):
        return None

    source = dict(
        world=id(game.clan),
        world_name=str(game.clan.name),
        player=player.ID,
        speaker=speaker.ID,
        tick=activities.tick(game),
        row=deepcopy(row),
    )
    return dict(
        schema=1,
        plan=row["id"],
        revision=row["revision"],
        group=row["group"],
        tick=source["tick"],
        speaker=speaker.ID,
        listener=player.ID,
        signature=sha256(
            json.dumps(source, sort_keys=True, allow_nan=False).encode()
        ).hexdigest(),
    )


def offer(speaker, player, owner, game):
    value = activities.current(game)
    if value is None or not available(speaker, player, owner, game):
        return None
    rows = sorted(
        value["plans"],
        key=lambda row: (time_slots.PERIODS.index(row["period"]), row["id"]),
    )
    return next(
        (
            value
            for row in rows
            if (value := ticket(speaker, player, owner, game, row)) is not None
        ),
        None,
    )


def resolve(speaker, player, owner, game, offered):
    if not isinstance(offered, dict):
        return None
    try:
        row = activities.plan(game, offered.get("plan"), offered.get("revision"))
    except activities.ActivityError:
        return None
    return row if ticket(speaker, player, owner, game, row) == offered else None


def choice(text, destination):
    return dict(text=text, next_scene=destination)


def description(speaker, player, owner, row):
    from wilder_worlds_core.litter_news import joined_names

    leader = row["leader"]
    together = player.ID in row["participants"]
    subject = "We’re" if together else "I’m"
    task = {
        "training": "sparring" if row["focus"].lower() == "sparring" else "practicing " + row["focus"].lower(),
        "hunting": "going hunting",
        "border": "checking the border",
        "med": "looking for herbs",
    }[row["kind"]]
    if row.get("report_order"):
        task = "going back to check what the patrol found"
    elif row["kind"] == "training" and row["focus"].lower() == "training progress check":
        task = "heading out for a training check"
    others = joined_names([
        str(owner.all_cats[identifier].name)
        for identifier in row["participants"]
        if identifier not in (speaker.ID, player.ID, leader)
    ])
    company = " with " + others if others else ""
    text = f"{subject} {task} {PERIODS[row['period']]}{company}."
    if leader == player.ID:
        text += " I'll follow your lead."
    elif leader != speaker.ID:
        text += f" {owner.all_cats[leader].name} is taking us out." if others or together else f" {owner.all_cats[leader].name} is taking me."
    elif len(row["participants"]) > 1:
        text += " I’ll lead the way."
    if row.get("report_order"):
        text += " [" + row["focus"] + "]"
    return text


def field_advice(speaker, row):
    """One short exchange per plan. Reopening it leaves the simulation RNG alone."""
    from dialogue.voices import temperament

    focus = row["focus"].lower()
    if row.get("report_order"):
        pairs = (
            ("I want to see what’s changed since the last patrol came through.", "How can you tell?",
             "Start at the edge. If we all crowd round the first print we find, we’ll leave a dozen more on top of it."),
            ("I’ll ask where the first patrol stood. It’s easy to miss something if you only look from one side.", "Where would you stand?",
             "Downwind, a little way off. I want to know what’s there before anything catches my scent."))
    elif row["kind"] == "hunting":
        pairs = (
            ("I’m going to keep an ear out for mice. Sometimes all you hear is a seed cracking.", "How close can you get?",
             "Closer if you keep your weight on your haunches. A mouse can feel a heavy pawstep before it hears one."),
            ("I’m hoping for a bird. See how the wind keeps ruffling your whiskers?", "Does that help?",
             "If I can feel it on my nose, it’s carrying my scent away from whatever’s in front of me."),
        )
        if len(row["participants"]) > 1:
            pairs += (
                ("I want to try hunting in pairs. One cat waits while the other circles round.", "Who gets the pounce?",
                 "Whoever the prey runs to. The hardest part is staying still when your paws are itching to give chase."),
            )
    elif row["kind"] == "border":
        pairs = (
            ("I want to check for tracks alongside the scent marks.", "What are you looking for?",
             "Which way the pawprints point. A cat can walk right along our border without ever setting paw across it."),
            ("I’ll check the ground where the paths meet before anyone puts down a fresh mark.", "Why wait?",
             "Once it smells of us, it’s harder to tell who else has been there. I’d like to know which scents are fresh."))
    elif row["kind"] == "med":
        pairs = (
            ("I want to see which of the young plants have taken root.", "Will you bring them back?",
             "If there are only a few, I’ll leave them. I’d rather know where to find a whole patch next moon."),
            ("I’m taking a broad leaf to wrap round the small stuff.", "Won’t it come undone?",
             "Fold the sides in first. Here, try it with this bit of moss. See? You can pick it up without spilling anything."))
    elif focus == "sparring":
        pairs = (
            ("I’m going to watch the paws instead of the teeth this time.", "What can you tell from that?",
             "If a cat shifts their weight off one forepaw, that’s usually the one about to box your ears."),
            ("I want to try getting out from under a heavier cat.", "How would you do it?",
             "Wait until they lean forward, then twist. I’d rather find out whether it works with everyone’s claws sheathed."))
    elif "progress" in focus or "assessment" in focus:
        pairs = (
            ("I want to see how much of the lesson sticks when nobody’s giving hints.", "What if someone gets stuck?",
             "Give them a moment. Sometimes they’ve seen something the rest of us missed."),
            ("It’s hard to show what you know with another cat watching every pawstep.", "What helps?",
             "One thing at a time. Get the first part right and the rest usually comes back to you."))
    else:
        pairs = (
            ("I like to watch a whole lesson through once before anyone explains it.", "What do you notice?",
             "The little things. Where a cat looks before they move, or how they use their tail to keep their balance."),
            ("I want to slow things down today. It’s easy to get something right once by luck.", "And after that?",
             "Try it again without anyone prompting you. That’s when you find out which bits you remember."))
    index = sum(map(ord, speaker.ID)) + row["tick"]
    opening, question, reply = pairs[index % len(pairs)]
    if temperament(speaker) == "wry" and row["kind"] == "hunting":
        reply += " And if you see me come back with a mouthful of leaves, forget I said any of that."
    return opening, question, reply


def company(speaker, player, owner, row, previous):
    from dialogue.voices import disposition, temperament

    others = [owner.all_cats[uid] for uid in row["participants"] if uid != speaker.ID]
    if not others:
        return None
    if disposition(speaker, player) in ("guarded", "hostile"):
        return "I’m happy to tell you where I’m going. You can ask the others how they feel about it."
    for cat in others:
        if row.get("mentors", {}).get(cat.ID) == speaker.ID:
            if cat is player:
                return "I’ll let you go first for a change. If you’re unsure, look back. I’ll be right there."
            return f"I want to give {cat.name} a chance to take the lead for a little while. Remind me if I start doing all the talking."
        if row.get("mentors", {}).get(speaker.ID) == cat.ID:
            if cat is player:
                return "Will you let me try on my own first? I’ll ask if I need help. I promise."
            return f"I hope {cat.name} lets me try a few things on my own. It’s hard to think with my mentor breathing down my neck."
    voice = temperament(speaker)
    for cat in others:
        if cat is player:
            continue
        feeling = disposition(speaker, cat)
        if feeling in ("hostile", "guarded"):
            if voice == "quiet":
                return f"I might hang back a bit. {cat.name} and I seem to rub each other’s fur the wrong way."
            return f"If {cat.name} and I can agree on which way to go, I’ll call that a good start."
        if feeling in ("close", "friendly", "devoted"):
            if voice == "wry":
                return f"I’m glad {cat.name}’s coming. If I trip over my own paws, at least I’ll know who’s laughing."
            return f"All {cat.name} has to do is flick an ear. We can go quite a way without saying a word."
    if player.ID in row["participants"]:
        if any(p["tick"] == row["tick"] - 1 and p["status"] == "completed" and not p.get("private")
               and p["group"] == row["group"] and p["kind"] == row["kind"]
               and {speaker.ID, player.ID} <= set(p["participants"]) for p in previous):
            return "We were out together last week, too. Shall we swap places this time? I’d like to see what you could see."
        if disposition(speaker, player) in ("close", "devoted", "friendly"):
            return "I was hoping we’d get a chance to talk. Walk with me for a bit when we set off?"
        return "Give me a flick of your tail if I get too far ahead. I never notice until I turn round."
    name = others[0].name
    return (f"I’m hoping to get a word with {name} on the way. It’s a little easier away from camp."
            if voice == "quiet" else f"I might walk beside {name} for a while. I’m curious what they’ll notice first.")


def open_topic(speaker, player, owner, game, offered):
    row = resolve(speaker, player, owner, game, offered)
    if row is None:
        return dict(
            block={
                META: dict(activity=deepcopy(offered)),
                "intro": [
                    "Plans have changed since we last spoke. [See This week for the new plans.]"
                ],
            },
            actors=[],
        )
    existing = activities.assigned(player, game, row["period"])
    replacement = (
        existing is not None
        and existing["id"] != row["id"]
        and existing["status"] == "planned"
    )
    error = activities.request_error(owner, game, row)
    answer = row["requests"].get(player.ID)
    confirmed = (
        answer is not None
        and answer["status"] == "approved"
        and player.ID in row["participants"]
    )
    text = description(speaker, player, owner, row)
    if confirmed:
        text += " I'll see you then."
    choices = {
        "route": choice("Where are we going?" if player.ID in row["participants"] else "Where are you going?", "route"),
        "later": choice("I’ll let you get ready.", "later"),
    }
    if not error and not confirmed and not (answer and answer["status"] == "declined"):
        choices = {
            "ask": choice(
                "I'll be there."
                if player.ID in row["participants"]
                else "Could I join you?",
                "permission" if replacement else "answer",
            ),
            **choices,
        }
    elif answer and answer["status"] == "declined":
        text += " [" + answer["text"] + "]"
    elif error and not activities.outing_age_error(player):
        text += " [" + error + "]"
    where = (row.get("destination") or {}).get("name")
    leader = owner.all_cats[row["leader"]]
    solo = len(row["participants"]) == 1
    if where:
        route = ("I’m heading to " if solo else "We’re heading to ") + where + "."
    elif row["kind"] == "training":
        route = "I’ll be in the training hollow." if solo else "We’ll be in the training hollow."
    elif leader is player:
        route = "I was hoping you’d tell me. You’re leading us out."
    elif leader is not speaker:
        route = f"I’ll have to ask {leader.name} which way we’re going before we leave."
    else:
        route = "I haven’t picked a route yet. I want to see which way the wind’s blowing first."
    authorities = [leader]
    if (
        activities.apprentice(player)
        and (mentor := owner.all_cats.get(player.mentor)) is not None
    ):
        authorities = list({cat.ID: cat for cat in (mentor, leader)}.values())
    if replacement:
        from wilder_worlds_core.litter_news import joined_names

        names = joined_names([str(cat.name) for cat in authorities])
        permission = (
            f"[This would replace your {existing['focus']} duty {PERIODS[row['period']]}. "
            f"You can switch if {names} {'agrees' if len(authorities) == 1 else 'agree'}.]"
        )
    else:
        permission = "[Confirm that you want to ask to join this group.]"
    opening, question, detail = field_advice(speaker, row)
    crew = company(speaker, player, owner, row, activities.current(game).get("previous", ()))
    follow = {"plan": choice("What will you try first?", "plan")}
    if crew:
        follow["crew"] = choice("How’s everyone getting on?", "crew")
    follow["return"] = choice("Remind me who’s going?", "intro")
    follow["later"] = choices["later"]
    block = {
        META: dict(activity=deepcopy(offered), activity_answered=False),
        "intro": [text],
        "intro_choices": choices,
        "permission": [permission],
        "permission_choices": {
            "confirm": choice("Ask to switch duties.", "answer"),
            "keep": choice("Stick with my duty.", "later"),
        },
        "route": [route],
        "route_choices": follow,
        "plan": [opening],
        "plan_choices": {"detail": choice(question, "detail"),
                         **{k: v for k, v in follow.items() if k != "plan"}},
        "detail": [detail],
        "detail_choices": {k: v for k, v in follow.items() if k != "plan"},
        "answer": ["Let me see who’s coming."],
        "answer_choices": {
            "weekly": choice("Open This week", "weekly"),
            "thanks": choice("Thanks for listening.", "later"),
        },
        "later": ["See you around camp."],
        "weekly": ["[Review your activities before leaving camp.]"],
    }
    if crew:
        block["crew"] = [crew]
        block["crew_choices"] = {k: v for k, v in follow.items() if k != "crew"}
    if confirmed:
        block["intro_choices"]["weekly"] = choice("Open This week", "weekly")
    return dict(
        block=block,
        actors=list(
            dict.fromkeys([*row["participants"], *(cat.ID for cat in authorities)])
        ),
    )


def act(speaker, player, owner, game, destination, block, *, requester=None):

    meta = block[META]
    if meta.get("activity_answered") or destination in ("later", "weekly"):
        return
    offered = meta.get("activity")
    row = resolve(speaker, player, owner, game, offered)
    if row is None:
        text = "Plans have changed since we last spoke. [See This week for the new plans.]"
        # The original party and route can no longer be discussed or joined.
        for scene in ("intro", "route", "plan", "detail", "crew", "permission", "answer"):
            if scene in block:
                block[scene] = [text]
                block[scene + "_choices"] = {"weekly": choice("Open This week", "weekly")}
        return
    if destination != "answer":
        return
    if requester is None:
        from .activity_native import request

        requester = lambda identifier, revision: request(
            identifier, revision, owner=owner, game=game
        )
    try:
        answer = requester(row["id"], row["revision"])
    except activities.ActivityError as error:
        block["answer"] = [str(error)]
    else:
        block["answer"] = ["[" + answer["text"] + "]"]
        meta["activity_answered"] = True


def register(game, owner):
    from .assessment_conversation import register as register_assessment_conversations

    register_assessment_conversations(game, owner)
    if optional_callback(game, "native.social.activity.offer") is not None:
        return
    register_optional_callbacks(
        game,
        {
            "native.camp.physical-presence": lambda: physical_presence(owner, game),
            "native.social.activity.present": lambda speaker, player: available(
                speaker, player, owner, game
            ),
            "native.social.activity.offer": lambda speaker, player: offer(
                speaker, player, owner, game
            ),
            "native.social.activity.open": lambda speaker, player, offered: open_topic(
                speaker, player, owner, game, offered
            ),
            "native.social.activity.act": lambda speaker, player, destination, block: (
                act(speaker, player, owner, game, destination, block)
            ),
            "native.social.activity.review": lambda screen, offered: review(
                screen, owner, game, offered
            ),
        },
    )


def review(screen, owner, game, offered):

    row = activities.plan(game, offered["plan"], offered["revision"])
    if (
        row["tick"] != offered["tick"]
        or row["group"] != offered["group"]
        or row["group"] != current_group(game.clan.your_cat, game.clan)
        or game.clan.your_cat.ID != offered["listener"]
        or offered["speaker"] not in row["participants"]
        or row.get("private")
    ):
        raise activities.ActivityError(
            "This plan has changed. Review the current activities from camp."
        )
    from .den_work import handoff

    handoff(
        screen, "activities", owner=owner, game=game, plan=(row["id"], row["revision"])
    )

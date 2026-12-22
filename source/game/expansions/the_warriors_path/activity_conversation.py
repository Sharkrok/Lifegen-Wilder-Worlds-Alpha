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
        "later": choice("I'll let you get ready.", "later"),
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
    elif error and player.moons >= 6:
        text += " [" + error + "]"
    where = (row.get("destination") or {}).get("name")
    route = (
        "We're heading to " + where + "."
        if where
        else (
            "We'll be in the training hollow."
            if row["kind"] == "training"
            else "We haven't picked a route yet."
        )
    )
    leader = owner.all_cats[row["leader"]]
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
        "route_choices": {"return": choice("Remind me who’s going?", "intro")},
        "answer": ["Let me see who’s coming."],
        "answer_choices": {
            "weekly": choice("Open This week", "weekly"),
            "thanks": choice("Thanks for listening.", "later"),
        },
        "later": ["See you around camp."],
        "weekly": ["[Review your activities before leaving camp.]"],
    }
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
        block[destination] = [text]
        block["intro"] = [text]
        block.get("intro_choices", {}).pop("ask", None)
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

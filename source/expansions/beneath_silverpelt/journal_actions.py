from dataclasses import replace
from html import escape

from . import actions
from .availability import remains_with_party, journey_group
from .journeys import (
    JourneyEngine,
    party_problem,
    party_roster,
    medicine_training,
    career_receiver_available,
    TrainingUnavailable,
)
from wilder_worlds_core.services import rank


def labeled(cats):
    result = {}
    for cat in cats:
        base = str(cat.name) + " (" + rank(cat) + ")"
        label = base
        number = 2
        while label in result:
            label = base + " (" + str(number) + ")"
            number += 1
        result[label] = str(cat.ID)
    return result


def journey_details(owner, world, active):
    stage, quest = active["stage"], active["quest"]
    titles = {
        "preparing": "Preparing at camp",
        "outward": "Traveling to " + quest["destination"],
        "trial": "At " + quest["destination"],
        "returning": "Returning to camp",
        "watching": "Back at camp",
    }
    travelers = []
    saved_names = active.get("names")
    for ident in active["party"]:
        cat = owner.fetch_cat(ident)
        if cat is None:
            name = saved_names.get(ident) if isinstance(saved_names, dict) else None
            label = (
                name if isinstance(name, str) and name else "Unknown traveler"
            ) + " (whereabouts unknown)"
        else:
            label = str(cat.name)
            if not remains_with_party(cat, world, active):
                label += " (no longer with the party)"
        travelers.append(label)
    lines = [
        "<b>" + escape(titles[stage]) + "</b>",
        "Journey party: "
        + escape(", ".join(travelers) if travelers else "No travelers recorded."),
    ]
    if stage == "trial":
        lines += [
            "Obstacle: " + escape(quest["obstacle"]),
            "Proposed approach: " + escape(quest["solution"]),
        ]
        choice = active.get("trial_choice")
        if choice == "careful":
            lines.append("The party is taking time to investigate safely.")
        elif choice == "press":
            lines.append("The party has chosen to act on the signs.")
    elif stage == "returning" and active.get("aborted"):
        lines.append("The party is returning with the task unfinished.")
    elif stage in ("returning", "watching") and type(active.get("success")) is bool:
        result = next(
            (
                row["text"]
                for row in reversed(active["journal"])
                if row.get("kind") == "prophecy_trial_result"
                and row.get("private_to") is None
                and isinstance(row.get("text"), str)
                and row["text"]
            ),
            None,
        )
        if result is None:
            result = (
                "The party completed the trial."
                if active["success"]
                else "The party could not complete the trial."
            )
        lines.append(escape(result))
    if stage == "watching":
        lines.append("The Clan is watching for the prophecy’s outcome.")
    return lines


def draw(view):
    view.requests = {}
    view.party_labels = {}
    view.dream_targets = {}
    view.party_list = view.dream_list = None
    active = view.snapshot["active"]
    if not active:
        view.body = view.text(
            (20, 91, 650, 180),
            "There is no unfinished prophecy. Earlier calls remain in Past prophecies.",
        )
        return
    owner, game = view.owner, view.game
    stage = active["stage"]
    receiver = owner.fetch_cat(active["receiver"])
    lines = [
        "<b>" + escape(active["quest"]["title"]) + "</b>",
        escape(active["quest"]["objective"]),
        "Receiver: " + escape(str(receiver.name) if receiver else "Unknown"),
    ]
    gift = active.get("gift") or {}
    if gift:
        bearer = owner.fetch_cat(gift.get("cat"))
        lines.append(
            "Gift: "
            + escape(
                {
                    "life_guard": "Starbound life",
                    "dreamwalking": "Dreamwalking",
                    "truthsense": "Sense for deceit",
                }.get(gift.get("kind"), "Unknown")
            )
            + " - "
            + escape(str(bearer.name) if bearer else "Unknown")
        )
    if active.get("contact_blocked"):
        lines.append("The path to StarClan is silent.")
    if stage != "calling":
        lines.extend(journey_details(owner, game.clan, active))
    mentor = None
    training_reason = ""
    if active.get("role_choice"):
        mentor, training_reason = medicine_training(
            receiver, owner, game, journey_group(game.clan, active)
        )
        lines.append(
            "Medicine training: " + escape(training_reason)
            if training_reason
            else "Medicine mentor: " + escape(str(mentor.name))
        )
    if view.notice:
        lines.append(escape(view.notice))
    view.body = view.text(
        (20, 91, 650, 108 if stage == "calling" else 184), "<br>".join(lines)
    )

    def bind(action, label, rect, *, target_id=None, enabled=True, tooltip=None):
        request = None
        if enabled and view.execute is not None:
            try:
                request = actions.capture(owner, game, action, target_id=target_id)
            except actions.BusyAction:
                view.notice = "Wait for the weekly turn to finish."
        if request is not None:
            view.requests[action] = request
        view.button(
            rect, label, "do:" + action, enabled=request is not None, tooltip=tooltip
        )

    if active.get("role_choice"):
        row = 208 if stage == "calling" else 285
        bind(
            "healer",
            "Learn medicine",
            (20, row, 250, 35),
            enabled=mentor is not None,
            tooltip=training_reason or "Train with " + str(mentor.name) + ".",
        )
        bind(
            "warrior",
            "Continue as a warrior"
            if receiver and rank(receiver) == "warrior"
            else "Keep warrior training",
            (290, row, 250, 35),
            enabled=career_receiver_available(
                receiver, owner, journey_group(game.clan, active)
            ),
        )
    elif stage == "calling":
        engine = JourneyEngine(view.snapshot, view.selected, game)
        pool, home = party_roster(owner, game.clan, active)
        view.party_labels = labeled(pool)
        if view.party_draft is not None and view.party_draft[0] == active["id"]:
            selected_ids = view.party_draft[1]
        else:
            selected_ids = {
                str(cat.ID) for cat in engine.party(owner, game, engine.current)
            }
        selected = [
            label for label, ident in view.party_labels.items() if ident in selected_ids
        ]
        instructions = "Choose 2-4 travelers, with at least one aged 12 moons or older."
        if home is not None:
            instructions += (
                "<br>Staying at camp to provide care: " + escape(str(home.name)) + "."
            )
        view.text((20, 200, 650, 64), instructions)
        view.party_list = view.selection(
            (20, 264, 650, 170), view.party_labels, multi=True, selected=selected
        )
        bind("accept", "Prepare journey", (20, 455, 205, 35))
        bind("cautious", "Prepare cautiously", (240, 455, 205, 35))
        bind("decline", "Leave unanswered", (460, 455, 205, 35))
    elif stage == "trial":
        if not active.get("trial_choice"):
            bind("press", "Act on the signs", (20, 285, 205, 35))
            bind("careful", "Investigate safely", (240, 285, 205, 35))
        bind("return", "Turn toward home", (460, 285, 205, 35))
    elif stage == "preparing":
        bind("return", "Cancel journey", (20, 285, 230, 35))
    elif stage == "outward":
        bind("return", "Turn toward home", (20, 285, 230, 35))
    if stage != "calling":
        bearer = owner.fetch_cat(gift.get("cat"))
        if (
            gift.get("kind") == "dreamwalking"
            and gift.get("ended") is None
            and bearer
            and not bearer.dead
            and not getattr(bearer, "faded", False)
        ):
            view.dream_targets = {"Visit StarClan": "starclan"}
            familiar = [
                cat
                for cat in owner.all_cats_list
                if str(cat.ID) in bearer.relationships
                and cat is not bearer
                and not cat.dead
                and not getattr(cat, "faded", False)
                and not (cat.history.beginning or {}).get("brook_soul_lost")
            ]
            view.dream_targets.update(labeled(familiar))
            view.text(
                (20, 329, 650, 48),
                "Dreamwalking - "
                + escape(str(bearer.name))
                + (
                    " has already walked in a dream this moon."
                    if gift["used"].get("dream") == view.clock.moon
                    else ": choose StarClan or one familiar cat."
                ),
            )
            view.dream_list = view.selection(
                (20, 379, 430, 145), view.dream_targets, selected=("Visit StarClan",)
            )
            if gift["used"].get("dream") != view.clock.moon:
                bind("dream", "Begin dream", (470, 415, 200, 35), target_id="starclan")
    if view.execute is None:
        view.text((20, 540, 500, 35), "Journey controls are unavailable in this view.")
    elif view.notice == "Wait for the weekly turn to finish.":
        view.text((20, 540, 500, 35), escape(view.notice))


def handle(view, action):
    request = view.requests.get(action)
    if request is None:
        return
    if action in ("accept", "cautious"):
        selected = (
            view.party_list.get_multi_selection() if view.party_list else []
        ) or []
        if any(label not in view.party_labels for label in selected):
            view.notice = "The selected party has changed. Choose the travelers again."
            return
        selected_ids = tuple(view.party_labels[label] for label in selected)
        pool, _ = party_roster(view.owner, view.game.clan, view.snapshot["active"])
        party = [cat for cat in pool if str(cat.ID) in selected_ids]
        if len(party) != len(selected_ids):
            view.notice = "One or more selected cats are no longer able to travel."
            return
        view.notice = party_problem(party)
        if view.notice:
            return
        request = replace(request, party_ids=selected_ids)
    elif action == "dream":
        label = view.dream_list.get_single_selection() if view.dream_list else None
        if label not in view.dream_targets:
            view.notice = "Choose a dream destination first."
            return
        request = replace(request, target_id=view.dream_targets[label])
    try:
        result = view.execute(request)
        view.notice = (
            ""
            if result
            else "That choice is unavailable. Review the party, mentor or gift before trying again."
        )
    except actions.BusyAction:
        view.notice = "Wait for the weekly turn to finish."
    except actions.StaleAction as error:
        view.notice = str(error)
    except TrainingUnavailable as error:
        view.notice = str(error)
    except (ValueError, RuntimeError):
        view.notice = "The action could not be recorded. This world needs review before you continue."

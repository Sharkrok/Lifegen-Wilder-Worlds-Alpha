"""The visit clock moves with exchanges. Opening a menu never spends time."""
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import history_beginning

HOURS = ("Dusk", "Last light", "Nightfall", "Moonrise", "Moonhigh", "Past moonhigh",
         "The moon sinks", "First birdsong", "Dawn")


def hour(saved):
    return min(8, saved.get("elapsed", 0) + (2 if saved["context"]["night"] else 0))


def advance(saved):
    saved["elapsed"] = saved.get("elapsed", 0) + 1


def night_booking(game, first, second):
    if "the-warriors-path" in game._wilder_worlds_runtime.selected:
        from expansions.the_warriors_path.time_slots import occupant
        return any(occupant(cat, "night", game) for cat in (first, second))
    from .private_visits import current
    return any(row["period"] == "night" and row["status"] != "cancelled" and
               {row["leader"], row["partner"]}.intersection((first.ID, second.ID))
               for row in (current(game) or {}).get("rows", ()))


def over(saved, *, after=0):
    return hour(saved) + after >= (2 if saved.get("return_by_night") else 8)


def topic_participants(owner, row, choice):
    """Only a mid-visit question can be rolled back without touching the other cats."""
    saved = row.get("meeting_session")
    if not saved or saved.get("phase") != "conversation" or not choice:
        return None
    if choice.startswith("topic:") or (choice in ("ask_more", "topic_listen") and not over(saved, after=1)):
        return tuple(owner.all_cats[key] for key in (row["leader"], row["partner"]) if key in owner.all_cats)
    return None


def record_changes(saved, changes):
    net = saved.setdefault("visit_changes", {})
    for cat_id, change in changes.items():
        record = net.setdefault(cat_id, {})
        for key, amount in change.items():
            record[key] = record.get(key, 0) + amount


def topic_turn(saved, choice, first, second):
    from .visit_topics import exchange
    from .courtship_controller import _opinions, _apply

    if choice.startswith("topic:"):
        if saved.get("question") or saved["scene"]["id"] == "pause":
            raise ValueError("Finish the current exchange first.")
        topic = choice.partition(":")[2]
        question = exchange(topic, saved, second, first)
        if not saved.get("answered") and not saved.get("prompt_logged"):
            saved.setdefault("exchange", []).append(saved["scene"]["prompt"].format(partner=str(second.name)))
            saved["prompt_logged"] = True
        saved["question"] = question
        saved.setdefault("topics", []).append(topic)
        saved.setdefault("exchange", []).append(question["prompt"])
        saved.pop("latest", None)
    elif choice in ("ask_more", "topic_listen") and saved.get("question"):
        question = saved.pop("question")
        if choice == "ask_more":
            label = question["label"]
            line = question["answer"]
            if label.endswith("?"):
                line = f"“{label}”\n\n{line}"
            elif label.endswith("."):
                line = f"“{label[:-1]},” you say.\n\n{line}"
            stat = "trust" if question["topic"] in ("family", "recent", "faith") else "like"
        else:
            line = ("You give a little nod and let the silence rest between you.",
                    "You listen until the last word has died away, your tail curled over your paws.",
                    f"You settle beside {second.name}. For a while you’re content just to listen.")[len(saved["topics"]) % 3]
            stat = "comfort"
        saved["latest"] = line.strip()
        saved["exchange"].append(saved["latest"])
        # Keep longer scenes from becoming a repeatable source of relationship gains.
        if len(saved["topics"]) <= 2:
            opinions = _opinions(first, second)
            opinions[1][stat] = min(100, opinions[1][stat] + 1)
            record_changes(saved, _apply(first, second, opinions, "talk quietly away from camp"))
        advance(saved)
    else:
        raise ValueError("That question has already been answered.")
    saved["revision"] += 1


def return_home(saved, owner, game, first, second, row, rng):
    """Each Clan can notice an absence, never the other visitor's identity."""
    from dialogue.voices import temperament
    from .joining_native import _credit_exchange, _event
    from .weekly_meetings import present
    from html import escape

    tick = saved["context"]["tick"]
    late = max(0, hour(saved) - 5)
    lines = []
    for tired, other in ((first, second), (second, first)):
        group = current_group(tired, game.clan)
        history = history_beginning(tired)
        previous = history.get("ww_short_night") or {}
        repeated = 0 <= tick - previous.get("tick", -100) <= 4 and previous.get("late")
        loss = min(8, 1 + late * 2 + (1 if repeated else 0))
        if previous.get("tick") == tick:
            loss = min(8, previous["cost"] + loss)
        state = history["ww_short_night"] = dict(tick=tick, cost=loss, late=late)
        if group is None or rng.random() >= min(.97, .10 + .27 * late + (.15 if repeated else 0)):
            continue
        witnesses = [cat for cat in owner.all_cats.values()
                     if cat is not tired and cat is not other and cat.moons >= 6
                     and current_group(cat, game.clan) == group and tired.ID in cat.relationships
                     and present(cat, owner, game)]
        if not witnesses:
            continue
        observer = max(witnesses, key=lambda c: (
            c.ID == previous.get("witness"), c.ID == saved["context"].get("guard"),
            abs(c.relationships[tired.ID].like)))
        state["witness"] = observer.ID
        suspicious = late and (repeated or late >= 2 or temperament(observer) == "blunt")
        words = ("I checked your nest twice. Where have you been?" if suspicious else
                 "I can hardly see your eyes. Did you get any sleep?" if late else
                 "That’s the third time you’ve yawned. Go and find your nest.")
        if repeated and suspicious:
            words = "Out late again? What’s keeping you away from camp?"
        account = f"{observer.name} catches {tired.name} yawning at the camp entrance. “{words}”"
        if suspicious:
            _credit_exchange(tired, observer, account, {}, dict(trust=-late))
        _event(game, [tired, observer], "weekly_private_departure", escape(account),
               dict(private=True, known_to_clans=False, ww_tick=tick, late_return=True,
                    witness=observer.ID, suspicion=bool(suspicious)), clan_group=group,
               key=row["id"] + "|return|" + str(tired.ID))
        if tired is first:
            lines.append(f"{observer.name} catches you yawning at the camp entrance. “{words}”")
    return lines

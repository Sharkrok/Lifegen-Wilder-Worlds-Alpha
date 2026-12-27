"""How patrol partners handle a disagreement or a shared hunting signal."""
from itertools import combinations

from dialogue.voices import temperament, voice
from wilder_worlds_core import personal_friend_stories as stories
from expansions.beyond_the_borders.expedition_planning import conflict


def _disputes(cats, owner, game, week, truces=()):
    """Only the two opponents carry an argument into the field."""
    from wilder_worlds_core import camp_conflicts, knowledge_receipts

    # Both sources date arguments by week. The agreement covers everything
    # through that week, without closing a separate request for an apology.
    def covered(first, second, tick):
        return any(tick <= story["last_tick"] and (
            (first == actor.ID and second == other.ID)
            or (second == actor.ID and first == other.ID)
        ) for actor, other, story in truces)

    ids = {c.ID for c in cats}
    for cat in cats:
        history = getattr(getattr(cat, "history", None), "beginning", None) or {}
        records = history.get(camp_conflicts.ACCOUNTS, {})
        if not isinstance(records, dict):
            continue
        for uid, row in records.items():
            if not isinstance(row, dict) or type(row.get("tick")) is not int or not 0 <= week - row["tick"] < 4:
                continue
            participants = row.get("participants")
            if (isinstance(participants, list) and len(participants) == 3 and participants[1] == cat.ID
                    and participants[2] in ids and not covered(cat.ID, participants[2], row["tick"])
                    and camp_conflicts.confirmed(uid, row, owner, game)):
                return cat, owner.all_cats[participants[2]]
    journal = getattr(game.clan, "_ww_journal", None)
    saved = getattr(journal, "extra", {}).get("ww_relationship_repair")
    if not isinstance(saved, dict) or not isinstance(saved.get("causes"), dict) or not saved["causes"]:
        return None
    # This is the existing repair ledger. Never settle it by rolling a patrol.
    from integration.core_features import repair

    try:
        # Avoid copying the full repair history for unrelated patrols. Only
        # the validated ledger can establish that a cause is still open.
        crew = {str(c.ID): c for c in cats}
        ledger = None
        for uid, row in saved["causes"].items():
            proof = saved["receipts"]["events"][row["event"]]
            first, second = (crew.get(proof["roles"][role]) for role in ("actor", "target"))
            if first is None or second is None or first is second:
                continue
            tick = knowledge_receipts.tick(proof["clock"])
            if covered(first.ID, second.ID, tick) or not 0 <= week - tick < (2 if row.get("minor") else 4):
                continue
            if ledger is None:
                ledger = repair.data(game)
            if any(key == uid for key, _ in repair.unresolved(ledger, first, second)):
                return first, second
    except (ValueError, KeyError, TypeError):
        # A damaged optional record is not evidence of a dispute.
        return None


def _unfinished(player, other, week):
    if not getattr(player, "history", None) or other.ID in getattr(player, "mate", ()):
        return None
    row = stories.read(player, other)
    if (not row or row["kind"] != "rivalry" or not row["last_tick"] <= week <= row["next_tick"] + 4
            or ((row.get("resolved") or row.get("closed")) and not row.get("signal"))):
        return None
    return row


def _penalty(other, story):
    if story.get('closed') or story.get('resolved'):
        return 0
    intent = story.get("intent")
    tags = voice(getattr(getattr(other, "personality", None), "trait", ""))
    cost = {"story_rival_space": 7, "story_rival_pushback": 12,
            "story_rival_listen": 5, "story_rival_apology": 4}.get(intent, 9)
    if tags & {"disciplined", "loyal", "wise"}:
        cost -= 3
    elif tags & {"abrasive", "bloodthirsty", "dark_minded"}:
        cost += 2
    if story.get("signal"):
        cost -= 4
    if story.get("duty"):
        cost += -3 if story["duty"]["worked"] else 2
    return max(1, min(15, cost))


def challenge(patrol, chance, updates, details, context, *, owner=None, game=None):
    cats = getattr(patrol, "patrol_cats", ())
    player, week, _ = getattr(patrol, "_ww_team_context", (None, 0, None))
    patrol._ww_rift = patrol._ww_disagree = None
    patrol._ww_truces = []
    if chance <= 0:
        return chance, updates, details, context
    tired = []
    for cat in cats:
        state = (getattr(getattr(cat, "history", None), "beginning", None) or {}).get("ww_short_night")
        if state and state["tick"] + 1 == week:
            tired.append(state["cost"])
            updates += (f"\n{cat.name} struggles to keep their eyes open." if state["cost"] >= 5
                        else f"\n{cat.name} stifles a yawn as the patrol sets out.")
    chance = max(0, chance - min(10, sum(tired)))
    # A real, recent disagreement takes priority over an incidental trait clash.
    if any(c is player for c in cats):
        for other in cats:
            if other is player:
                continue
            story = _unfinished(player, other, week)
            if story and story.get("truce"):
                if week < story["next_tick"]:
                    patrol._ww_truces.append((player, other, story))
            elif story and patrol._ww_disagree is None:
                patrol._ww_disagree = (player, other)
                patrol._ww_rift = story
        if patrol._ww_rift:
            other = patrol._ww_disagree[1]
            cost = _penalty(other, patrol._ww_rift)
            if cost:
                updates += f"\nYou and {other.name} are still wary of each other’s signals."
            return max(0, chance - cost), updates, details, context
    dispute = None
    if owner and game and len(cats) > 1:
        dispute = _disputes(cats, owner, game, week, patrol._ww_truces)

    def protected(a, b):
        return any((a is player and b is other) or (b is player and a is other)
                   for _, other, _ in patrol._ww_truces)

    pair = dispute or next(((a, b) for a, b in combinations(cats, 2)
                            if not protected(a, b) and conflict(a, b)), None)
    if pair is not None:
        patrol._ww_disagree = pair
        chance = max(0, chance - (11 if dispute else 9))
        updates += "\nConflicting patrolmates hesitate over each other’s signals."
    return chance, updates, details, context


def _work_together(patrol, actor, other, story, worked, change, *, renewed=False):
    _, week, kind = patrol._ww_team_context
    style = temperament(other)
    name = str(other.name)
    if truce := story.get("truce"):
        if truce["last"] == week:
            return ""
        if renewed:
            if worked:
                reply = {
                    "quiet": f"{name} barely looks at you, but when you glance back, you see the answering flick of a tail.",
                    "blunt": f"“I’m still cross with you,” {name} mutters. “I can watch your back and be cross at the same time.”",
                    "wry": f"“We never promised to like each other,” {name} whispers. You have to duck your head to hide a grin.",
                    "plain": f"“We can finish arguing in camp.” {name} falls into step beside you.",
                }
                lines = ("After your latest quarrel, you wonder if the truce still holds. " + reply[style],)
            else:
                lines = (
                    f"“What happened to our truce?” {name} asks. You had been so busy going over the argument in your head that you missed the signal.",
                    f"You catch yourself waiting for {name} to snap at you again. By the time you remember your truce, you’ve lost sight of each other.",
                )
        elif worked:
            lines = (
                f"{name} waits for you at the entrance. “Still a truce?” You touch noses and set off side by side.",
                f"One glance from {name} and you know to stop. You hold still until a whisker twitches to wave you on.",
                f"You take the lead. For once, you don’t have to look back to be sure {name} is there.",
            )
        else:
            lines = (
                f"You and {name} start in opposite directions. Before either of you can snap, you remember your truce and double back.",
                f"“I thought you meant wait.” {name} sighs. “Let’s start again.”",
            )
        scene = lines[truce["patrols"] % len(lines)]
        if worked:
            for a, b in ((actor, other), (other, actor)):
                change(a, b, (("respect", 1), ("trust", 1)), scene)
        progress = dict(last=week, patrols=truce["patrols"] + 1, worked=truce["worked"] + int(worked))
        story["truce"] = progress
        stories.store(actor, other, story)
        return scene
    signal = story.get("signal") and story.get("intent") != "story_rival_space"
    prior = story.get("duty")
    apart = story.get("intent") == "story_rival_space" and week < story["next_tick"]
    reply = None
    if signal:
        start = f"You look toward {name} and give the ear flick you agreed on. Wait for me."
    elif prior:
        from wilder_worlds_core.rival_talk import patrol_again

        start, reply = patrol_again(other, prior, worked, apart=apart)
    elif apart:
        start = (f"You and {name} keep a few tail-lengths apart. "
                 "You can give each other room and still keep watch.")
    elif story.get("intent") == "story_rival_apology":
        start = f"You meant your apology. Now, with {name} beside you, you have a chance to show it."
    elif story.get("intent") == "story_rival_pushback":
        start = f"Your last argument with {name} is still fresh in your mind when you hear your names called together."
    else:
        start = f"You and {name} exchange an uneasy glance as the patrol gathers."
    if kind == "hunting":
        cue = "A twitch of your tail warns {cat} to stay down." if worked else "You both creep toward the same patch of cover."
    else:
        cue = "You draw {cat}’s attention to a fresh trail crossing the border." if worked else "You go to check a scent just as {cat} doubles back."
    if worked:
        response = {
            "quiet": "For an instant you think {cat} will ignore you. Then you catch a small nod.",
            "blunt": "“Good eye,” {cat} murmurs. You turn in surprise. “Well, it was.”",
            "wry": "“Don’t look so surprised,” {cat} whispers. “I do listen to you sometimes.”",
            "plain": "“I’ll watch your back,” {cat} promises. For once, you believe it.",
        }
        changes = (("respect", 2), ("trust", 1))
    else:
        response = {
            "quiet": "{cat} draws away. You wish you’d agreed on a signal before you left.",
            "blunt": "“Make up your mind!” {cat} hisses. Your ears burn.",
            "wry": "“Right. Shall we try that again with our eyes open?” Neither of you laughs.",
            "plain": "“I thought you were waiting for me,” {cat} mutters. You thought the same thing.",
        }
        changes = (("comfort", -1),) if style == "quiet" else (("trust", -1),)
    # Describe the departure before the main encounter, which may end back in camp.
    if signal:
        cue = "{cat} waits." if worked else "{cat} has already turned away."
        if worked:
            reply = "When you draw level, {cat} gives you the same little flick in return."
        else:
            reply = "You’ll have to make sure you’re both looking next time."
    scene = start + " " + (cue + " " + (reply or response[style])).format(cat=name)
    for first, second in ((actor, other), (other, actor)):
        change(first, second, changes, scene)
    # Preserve both the promised time apart and the existing conversation stage.
    duty = dict(week=week, kind=kind, worked=worked, signal=bool(signal))
    if prior:
        duty["previous"] = prior["worked"]
    stories.store(actor, other, dict(story, duty=duty, signal=False))
    return scene


def account(patrol, result, change):
    outcome = getattr(patrol, "_ww_team_success", None)
    if outcome is None or not result or not isinstance(result[0], str):
        return result
    pair = getattr(patrol, "_ww_disagree", None)
    cats = patrol.patrol_cats
    if truces := getattr(patrol, "_ww_truces", ()):
        # A different pair can be at odds on the same patrol. Remember every
        # agreement, but tell only one interaction alongside the hunt report.
        handled = False
        for actor, other, story in truces:
            renewed = bool(pair and ((pair[0] is actor and pair[1] is other)
                                     or (pair[1] is actor and pair[0] is other)))
            handled |= renewed
            if any(c.dead or getattr(c, "faded", False)
                   or getattr(getattr(c, "status", None), "alive_in_player_clan", True) is False
                   for c in (actor, other)):
                continue
            line = _work_together(patrol, actor, other, story, outcome, change, renewed=renewed)
            if (not pair or renewed) and line:
                result = (line + " " + result[0], *result[1:])
                pair = (actor, other)
        if handled or not getattr(patrol, "_ww_disagree", None):
            return result
    if not pair:
        if len(cats) != 2 or not getattr(patrol, "_ww_pair_hunt", False):
            return result
        pair = cats
    a, b = pair
    if a.dead or b.dead or any(getattr(cat, "faded", False) for cat in pair):
        return result
    if getattr(patrol, "_ww_rift", None):
        if any(getattr(getattr(cat, "status", None), "alive_in_player_clan", True) is False for cat in pair):
            return result
        line = _work_together(patrol, a, b, patrol._ww_rift, outcome, change)
        return (line + " " + result[0], *result[1:]) if line else result
    player = getattr(patrol, "_ww_team_context", (None,))[0]
    partner = b if a is player else a if b is player else None
    after = ""
    if getattr(patrol, "_ww_disagree", None):
        if partner is not None:
            if outcome:
                line = f"You nearly ignore {partner.name}’s warning. At the last moment you stop and catch the scent too."
                after = f" “You were right,” you tell {partner.name} on the way back."
            else:
                line = f"You wait for {partner.name} to take the lead. Too late, you realize they’re waiting for you."
        elif outcome:
            line = f"{a.name} starts to object, then follows {b.name}’s signal instead."
            after = f" “You saw it before I did,” {a.name} admits on the way back."
        else:
            line = f"{b.name} waits for a signal that never comes."
            after = f" “I thought you were going ahead,” {a.name} snaps. Neither speaks on the way home."
        if outcome:
            for first, second in ((a, b), (b, a)):
                change(first, second, (("respect", 2), ("trust", 1)), line + after)
    elif outcome:
        line = (f"You wait for a flick of {partner.name}’s ear before you move." if partner is not None else
                f"{a.name} holds still until a flick of {b.name}’s ear gives the signal to move.")
    else:
        line = (f"You take a step just as {partner.name} signals to wait." if partner is not None else
                f"{a.name} takes a step just as {b.name} signals to wait.")
        after = f" “Next time, watch my ears,” {(partner or b).name} mutters."
    return (line + " " + result[0] + after, *result[1:])

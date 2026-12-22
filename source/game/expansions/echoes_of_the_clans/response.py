from .state import read, player_group, living_player_group
from .selection import _guard
from .transaction import changing
from .disclosures import auto, _decide, review
from .social import effect_text, log_exchange, relationship
from .clan_relations import change as change_clan_relations
from wilder_worlds_core.services import rank
from wilder_worlds_core.clan_relations import groups as registered_clans


def delegate(owner, game, report, identifier):
    cat = owner.all_cats.get(identifier)
    groups = [
        group for group, ids in report["delegations"].items() if identifier in ids
    ]
    if (
        cat is None
        or cat.dead
        or getattr(cat, "faded", False)
        or cat.status.is_outsider
        or len(groups) != 1
        or groups[0] not in registered_clans(game.clan)
        or str(cat.status.group_ID) != groups[0]
    ):
        return None
    return cat


def speaker(owner, game, report):
    from .leaders import attending_officials

    for row in attending_officials(report, player_group(report)):
        cat = delegate(owner, game, report, row.get("id"))
        if cat is not None and rank(cat) == row["role"]:
            return cat
    return None


def disputes(owner, game, report):

    from .social import BORDER_QUARREL

    pending = (read(game) or {}).get("pending") or {}
    target = delegate(owner, game, report, pending.get("contact_id"))
    if target is None:
        return []
    result = []
    player = game.clan.your_cat
    for index, row in enumerate(report.get("social", ())):
        ids = row.get("ids", ()) if isinstance(row, dict) else ()
        if (
            not isinstance(row, dict)
            or row.get("topic") != BORDER_QUARREL
            or not isinstance(ids, (list, tuple))
            or len(ids) != 2
            or any(not isinstance(identifier, str) for identifier in ids)
            or len(set(ids)) != 2
            or target.ID not in ids
            or player.ID in ids
        ):
            continue
        other = delegate(
            owner,
            game,
            report,
            next(identifier for identifier in ids if identifier != target.ID),
        )
        if other is None or str(other.status.group_ID) == str(target.status.group_ID):
            continue
        token = f"{report['id']}|border_quarrel|{index}|{target.ID}|{other.ID}"
        result.append(dict(token=token, target=target, other=other))
    return result


def options(owner, game, report):
    player = game.clan.your_cat
    if delegate(owner, game, report, str(player.ID)) is not player or str(
        player.status.group_ID
    ) != player_group(report):
        return []
    choices = [("listen", "Listen", None)]
    pending = (read(game) or {}).get("pending") or {}
    visitor = delegate(owner, game, report, pending.get("contact_id"))
    if visitor is not None and str(visitor.status.group_ID) != player_group(report):
        choices.append(("listen", f"Invite {visitor.name} to sit with you", "sit|" + str(visitor.ID)))
    for row in disputes(owner, game, report):
        choices.append(
            (
                "mediate",
                f"Calm {row['target'].name} after the border argument",
                row["token"],
            )
        )
    if speaker(owner, game, report) is player:
        choices.append(("speak", "Speak for the Clan", None))
    return choices


def resolve(
    owner, game, identifier, action, *, expected_clan, expected_tick, rng, context=None
):
    report = _guard(
        owner, game, identifier, expected_clan, expected_tick, allow_pending=True
    )
    if action not in ("listen", "mediate", "speak", "auto"):
        raise ValueError("Unsupported Gathering response")
    review(report)
    saved = read(game)
    pending = saved.get("pending")
    if pending is None:
        return False
    if (
        pending.get("report_id", report["id"]) != report["id"]
        or pending["moon"] != report["moon"]
    ):
        raise ValueError("The pending response belongs to another Gathering")
    if report.get("resolved"):
        with changing(owner, game):
            saved.pop("pending", None)
        return False
    player = game.clan.your_cat
    group = player_group(report)
    if group is None or group != living_player_group(game):
        raise ValueError("The Gathering player is unavailable")
    if report.get("visit_version") == 1 and (
        report.get("phase") not in ("invitation", "active", "farewell")
        or not report.get("selection_committed")
    ):
        raise ValueError("This Gathering is not ready for a response")
    contact = pending.get("contact_id")
    if contact is not None:
        groups = [
            group
            for group, ids in report.get("delegations", {}).items()
            if contact in ids
        ]
        if len(groups) != 1 or groups[0] == group:
            raise ValueError("The saved Gathering contact is not a visiting delegate")
        target = owner.all_cats.get(contact)
        if (
            target is not None
            and not target.dead
            and (target.status.is_outsider or str(target.status.group_ID) != groups[0])
        ):
            raise ValueError("The visiting Gathering contact changed Clans")
    if action != "auto" and not any(
        choice == action and token == context
        for choice, label, token in options(owner, game, report)
    ):
        raise ValueError(
            "This Gathering response is unavailable in the current situation"
        )
    if action == "auto" and context is not None:
        raise ValueError(
            "An automatic Gathering response cannot borrow a manual context"
        )
    with changing(owner, game, rng=rng):
        return _resolve(action, owner, game, rng, context=context)


def _speech(report, mc, target, success):
    """Respond to a public headline without repeating a private explanation."""
    from wilder_worlds_core.gathering_privacy import visible_facts

    home = player_group(report)
    subjects = set()
    warriors = set()
    for fact in visible_facts(report):
        if fact.get("group") != home or not fact.get("text"):
            continue
        key = fact.get("key")
        if not isinstance(key, str):
            continue
        parts = key.split("|")
        if parts[0] == "rank" and len(parts) == 4:
            if parts[1] != str(mc.ID):
                subjects.add(parts[2])
                if parts[2] == 'warrior':
                    warriors.add(parts[1])
        elif parts[0] in ("death", "prey", "herb", "litter"):
            subjects.add(parts[0])

    if "death" in subjects:
        line = "Before we go on, will you keep a moment of silence with us for those we've lost?"
        answer = "Of course. Take all the time you need." if success else "I wish you'd told us sooner."
        crowd = "One by one, the cats bow their heads." if success else "A few whispers break the silence."
    elif "prey" in subjects:
        line = "Our fresh-kill pile is empty. Has anyone else seen the prey move on?"
        answer = "I'll ask our hunters what they've seen." if success else "Are you asking where we hunt?"
        crowd = "Several hunters step forward to compare notes." if success else "Nobody offers an answer."
    elif "herb" in subjects:
        line = "We're short of herbs. Where have you had luck finding them?"
        answer = "Let's compare notes before we leave." if success else "We'll need what we find for our own Clan."
        crowd = "A murmur of agreement runs through the clearing." if success else "The question hangs in the air."
    elif "litter" in subjects:
        line = "We've got little ones in the nursery. Wait till they hear how many cats cheered for them!"
        answer = "Let's give them something to hear from here!" if success else "You'll wake every kit in the forest."
        crowd = "A cheer swells from the back of the crowd." if success else "Only a few cats call out."
    elif "warrior" in subjects:
        line = "Help me welcome our newest warrior!" if len(warriors) == 1 else "Help me welcome our new warriors!"
        answer = "I'll lend you my voice!" if success else "Once was enough for me."
        crowd = "The clearing fills with cheers." if success else "The cheering quickly dies away."
    elif "apprentice" in subjects:
        line = "We've held an apprentice ceremony. Any advice for a cat just starting out?"
        answer = "Keep an eye on your mentor's tail and you'll never get lost." if success else "Isn't that what mentors are for?"
        crowd = "An elder calls out, \"Eat before you leave camp!\"" if success else "Nobody speaks up."
    elif report["moon"] % 2:
        line = "We know each other's scents along the border. Tonight I'd like us to learn each other's names."
        answer = "Then come sit with us when you're done." if success else "I know your name well enough."
        crowd = "Cats shuffle over to make room for their neighbors." if success else "A few cats look away."
    else:
        line = "Before we head home, let's give the younger cats a chance to ask a question."
        answer = "I wish someone had done that at my first Gathering." if success else "We're going to be here till dawn."
        crowd = "Several voices pipe up at once." if success else "A few tails twitch impatiently."

    reaction = f'{target.name} replies, "{answer}"' if target is not None else crowd
    return f'{mc.name} addresses the Clans. "{line}" {reaction}'


def _listen(report, mc, target, invited):
    if target is None:
        return f"{mc.name} settles near the front. From here, even the quietest speaker is easy to hear."
    bond = target.relationships.get(mc.ID)
    trust, like = getattr(bond, "trust", 0), getattr(bond, "like", 0)
    close = trust >= 35 and like >= 25
    wary = trust < 0 or like < 0
    if invited:
        if wary:
            answer = f'{target.name} leaves a little space between them. "Just until the leaders finish."'
        elif close:
            answer = f'{target.name} presses close. "I thought you were never going to ask!"'
        else:
            answer = f'{target.name} settles in. "Thanks. All I could see back there was ears."'
        return f'{mc.name} shifts over. "Want to sit here?" {answer}'
    if wary:
        return f'“Shh,” {target.name} whispers. {mc.name} settles down to listen.'
    if close:
        return (f'“Save me a spot next time?” {target.name} whispers. '
                f'“Only if you get here before my paws go numb,” {mc.name} whispers back.')
    if report["moon"] % 2:
        return (f'{target.name} leans toward {mc.name}. “Did you catch that last bit?” '
                '“No. Someone was whispering in my ear.”')
    return (f'“Can you hear from here?” {target.name} asks. '
            f'{mc.name} nods. “Come a little closer.”')


def _mediate(mc, target, other, success):
    opening = (f'{mc.name} catches up with {target.name}. “The border will still be there '
               f'tomorrow. Can you and {other.name} leave it till then?”')
    if success:
        return f'{opening} {target.name} lets out a long breath. “All right. It can wait.”'
    return f'{opening} “Easy for you to say,” {target.name} snaps. “I’m not finished.” {mc.name} steps back.'


def _resolve(action, owner, game, rng, *, context=None):
    state = read(game)
    pending = state.get("pending")
    if not pending:
        return False
    report = next(
        (r for r in state["reports"] if r.get("id") == pending.get("report_id")), None
    )
    if report is None:
        report = next(
            (r for r in reversed(state["reports"]) if r["moon"] == pending["moon"]),
            None,
        )
    if report is None:
        return False
    if report.get("resolved"):
        state.pop("pending", None)
        return False
    if action == "auto":
        auto(report, owner, game)
    else:
        for row in report.get("disclosures", []):
            if row["decision"] is None:
                _decide(report, row["key"], False)
    mc = game.clan.your_cat
    target = owner.fetch_cat(pending.get("contact_id"))
    if target is not None and (target.dead or getattr(target, "faded", False)):
        target = None
    if action == "auto":
        available = disputes(owner, game, report)
        action = (
            "mediate"
            if available and getattr(mc.personality, "sociability", 8) >= 10
            else "listen"
        )
        context = available[0]["token"] if action == "mediate" else None
    dispute = (
        next(
            (row for row in disputes(owner, game, report) if row["token"] == context),
            None,
        )
        if action == "mediate"
        else None
    )
    if action == "mediate" and dispute is None:
        raise ValueError("The recorded Gathering argument changed")
    success = rng.random() < min(
        0.95,
        max(
            0.15,
            0.45
            + getattr(mc.personality, "sociability", 8) / 40
            - getattr(mc.personality, "aggression", 8) / 100,
        ),
    )
    invited = action == "listen" and context is not None
    if action == "listen":
        text = _listen(report, mc, target, invited)
    elif action == "mediate":
        text = _mediate(mc, target, dispute["other"], success)
    else:
        text = _speech(report, mc, target, success)
    actual = []
    if target is not None:
        changes = (
            {"like": 3, "trust": 2, "comfort": 4}
            if invited
            else {"like": 4, "trust": 3, "respect": 2}
            if action == "listen" or success
            else {"like": -2, "trust": -1}
        )
        actual = [relationship(mc, target, changes), relationship(target, mc, changes)]
        text += " " + effect_text([str(mc.name), str(target.name)], actual)
        delta = change_clan_relations(
            game,
            player_group(report),
            str(target.status.group_ID),
            1 if action == "listen" or success else -1,
        )
        text += (
            " Clan relations "
            + (
                "improve"
                if delta > 0
                else "worsen"
                if delta < 0
                else "remain unchanged at their limit"
            )
            + "."
        )
        log_exchange(mc, target, text)
    ids = [str(mc.ID)] + ([str(target.ID)] if target else [])
    if dispute is not None:
        ids.append(str(dispute["other"].ID))
        report["response_context"] = dict(
            token=context, topic="border_quarrel", ids=[target.ID, dispute["other"].ID]
        )
    report.update(
        resolved=True,
        outcome=text,
        response_action=action,
        response_changes=actual,
        response_ids=ids,
    )
    state.pop("pending", None)
    return True

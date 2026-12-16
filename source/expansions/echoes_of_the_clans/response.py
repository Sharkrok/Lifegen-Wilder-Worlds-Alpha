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
        text = f"{mc.name} finds a spot near the front and listens as the Clans speak."
        if target is not None:
            bond = target.relationships.get(mc.ID)
            close = getattr(bond, "trust", 0) >= 35 and getattr(bond, "like", 0) >= 25
            wary = getattr(bond, "trust", 0) < 0 or getattr(bond, "like", 0) < 0
            if invited:
                answer = (
                    "I was hoping you'd ask. Scoot over!" if close
                    else "Just until the leaders finish speaking." if wary
                    else "Thanks. I couldn't see a thing from back there."
                )
                text = f'{mc.name} shifts over. "Want to sit here?" {target.name} settles beside them. "{answer}"'
            else:
                answer = (
                    "Save me a spot next time, will you?" if close
                    else "Quiet. I'm trying to listen." if wary
                    else "Can you hear from here?"
                )
                text = f'{mc.name} listens to the leaders. {target.name} leans over and whispers, "{answer}"'
                if not wary:
                    text += ' "Of course," ' + str(mc.name) + ' whispers back.'

    elif action == "mediate":
        other = dispute["other"]
        text = f"{mc.name} approaches {target.name} after the border argument with {other.name} and asks them to let the matter rest for the Gathering. "
        text += (
            f'"Fine," {target.name} mutters. "It can wait until morning."'
            if success
            else f'"You didn\'t hear what they said," {target.name} snaps. {mc.name} steps back.'
        )
    else:
        text = f"{mc.name} speaks for the Clan. "
        if target is not None:
            text += (
                f'{target.name} dips their head. "I\'ll remember what you said."'
                if success
                else f'{target.name} flicks an ear. "Is that how your Clan sees it?"'
            )
        else:
            text += (
                "The delegates respond with respect."
                if success
                else "The blunt account receives a cool response."
            )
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

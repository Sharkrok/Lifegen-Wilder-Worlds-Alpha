from wilder_worlds_core.hearing_jurisdiction import member, current_group
from wilder_worlds_core.services import optional_callback, rank
from . import (
    mentorship,
    spirit_loss,
    vengeance_clans as clans,
    vengeance_aid_travel as petition,
)

POINTER = "brook_vengeance_relief_trip"
AWAY = frozenset(("outward", "ready", "returning"))


def read(state, row, game):
    force = row.get("force")
    if force is None:
        return None
    now = petition.tick(game)
    mentorship.require(
        isinstance(force, dict)
        and force.get("version") == 1
        and force.get("id") == petition.identity(state, row) + ":force"
        and force.get("group") == row["destination_group"]
        and force.get("stage") in ("preparing", *AWAY, "home", "ended")
        and isinstance(force.get("roster"), list)
        and all(isinstance(i, str) for i in force["roster"])
        and len(force["roster"]) == len(set(force["roster"]))
        and isinstance(force.get("participation"), dict),
        "The saved relief party needs review",
    )
    for actor, choice in force["participation"].items():
        mentorship.require(
            isinstance(actor, str)
            and isinstance(choice, dict)
            and choice.get("choice") in ("join", "decline")
            and type(choice.get("tick")) is int
            and 0 <= choice["tick"] <= now,
            "The relief travel decision needs review",
        )
    dates = [force.get(k) for k in ("created_tick", "leg_tick", "last_tick")]
    mentorship.require(
        all(type(n) is int for n in dates)
        and 0 <= dates[0] <= dates[1] <= dates[2] <= now,
        "The relief journey chronology needs review",
    )
    return force


def active(state):
    return any(
        isinstance(row.get("force"), dict) and row["force"].get("stage") in AWAY
        for row in state.get("aid_requests", ())
    )


def present(cat, owner, game):
    linked = petition.linked(cat, owner, game, pointer_key=POINTER)
    if linked is None:
        return False
    state, row = linked
    force = read(state, row, game)
    mentorship.require(
        force is not None and cat.ID in force["roster"], "The relief traveler changed"
    )
    return bool(
        force["stage"] in AWAY
        and not cat.dead
        and not cat.faded
        and member(cat, force["group"])
    )


def fighter(cat):
    return (
        cat is not None
        and cat.moons >= 12
        and rank(cat) in ("warrior", "deputy", "leader")
    )


def eligible(cat, group, owner, game):
    away = optional_callback(game, "native.camp.away_on_journey")
    return bool(
        fighter(cat)
        and owner.all_cats.get(cat.ID) is cat
        and member(cat, group)
        and not cat.faded
        and not spirit_loss.lost(cat)
        and not cat.status.is_shunned(group)
        and cat.in_camp
        and petition.fit(cat, game)
        and not (away and away(cat))
    )


def survivors(force, owner):
    return [
        owner.all_cats[i]
        for i in force["roster"]
        if i in owner.all_cats
        and member(owner.all_cats[i], force["group"])
        and not owner.all_cats[i].faded
        and not spirit_loss.lost(owner.all_cats[i])
    ]


def notice(state, row, cats, game, kind, text, record, *, at_home=False):
    force = read(state, row, game)
    group = force["group"] if at_home else state["home_group"]
    record(
        cats,
        game.clan.age,
        str(clans.clans(game)[group].name),
        kind,
        text,
        dict(
            event_group=group,
            force_id=force["id"],
            roster=list(force["roster"]),
            tick=petition.tick(game),
            private_to_conspirators=False,
        ),
    )


def offer(state, row, player, owner, game):
    force = read(state, row, game)
    return bool(
        force
        and force["stage"] == "preparing"
        and player.ID not in force["participation"]
        and eligible(player, force["group"], owner, game)
    )


def prepare(state, row, destination, owner, game, record):

    force = read(state, row, game)
    now = petition.tick(game)
    player = game.clan.your_cat
    if force is None:
        group = clans.group(destination, game)
        candidates = [c for c in owner.all_cats_list if eligible(c, group, owner, game)]
        candidates.sort(key=lambda c: (rank(c) != "deputy", -c.experience, c.ID))
        npcs = [c for c in candidates if c is not player]
        roster = [c.ID for c in npcs[: min(5, max(1, len(candidates) // 2))]]
        force = row["force"] = dict(
            version=1,
            id=petition.identity(state, row) + ":force",
            group=group,
            stage="preparing",
            roster=roster,
            original_roster=list(roster),
            issued_by=row.get("reply_by"),
            participation={},
            created_tick=now,
            leg_tick=now,
            last_tick=now,
            withdrawals={},
        )
    if force["stage"] != "preparing":
        return force["stage"] == "ready"

    for identifier in list(force["roster"]):
        cat = owner.all_cats.get(identifier)
        declined = force["participation"].get(identifier, {}).get("choice") == "decline"
        if (
            cat is None
            or not member(cat, force["group"])
            or not fighter(cat)
            or cat.faded
            or spirit_loss.lost(cat)
            or declined
        ):
            force["roster"].remove(identifier)
            force["withdrawals"][identifier] = dict(
                tick=now, reason="declined" if declined else "unavailable"
            )
    if offer(state, row, player, owner, game):
        if not state.get("pending_player_aid"):
            from .vengeance_player_aid import propose
            from .vengeance_secrecy import tell

            tell(
                state,
                owner.all_cats.get(row.get("reply_by")),
                [player],
                owner,
                game,
                source="relief_orders",
            )
            propose(
                state,
                player,
                "march",
                destination,
                game,
                petitioner=owner.all_cats[row["petitioner_id"]],
                request=row,
            )
        return False
    if not force["roster"]:
        candidates = [
            c
            for c in owner.all_cats_list
            if c is not player
            and c.ID not in force["participation"]
            and eligible(c, force["group"], owner, game)
        ]
        candidates.sort(key=lambda c: (rank(c) != "deputy", -c.experience, c.ID))
        force["roster"] = [
            c.ID for c in candidates[: min(5, max(1, len(candidates) // 2))]
        ]
        if force["roster"]:
            force.setdefault("replans", []).append(
                dict(tick=now, roster=list(force["roster"]))
            )
    cats = survivors(force, owner)
    if not cats or any(not eligible(c, force["group"], owner, game) for c in cats):
        return False
    from .vengeance_secrecy import tell

    tell(
        state,
        owner.all_cats.get(row.get("reply_by")),
        cats,
        owner,
        game,
        source="relief_orders",
    )
    force.update(stage="outward", departed_tick=now, leg_tick=now, last_tick=now)
    force["commander"] = min(
        cats, key=lambda c: (rank(c) != "deputy", -c.experience, c.ID)
    ).ID
    for cat in cats:
        if cat.history.beginning is None:
            cat.history.beginning = {}
        cat.history.beginning[POINTER] = dict(
            villain_id=state["villain_id"],
            trial_key=state["trial_key"],
            id=petition.identity(state, row),
        )
    names = ", ".join(str(c.name) for c in cats)
    commander = owner.all_cats[force["commander"]]
    notice(
        state,
        row,
        cats,
        game,
        "vengeance_relief_departure",
        f"The relief party leaves camp to aid the occupied Clan: {names}. {commander.name} leads them. Their journey takes at least a week; the battle has not begun.",
        record,
        at_home=True,
    )
    return False


def choose(state, row, player, choice, owner, game):
    force = read(state, row, game)
    mentorship.require(
        choice in ("join", "decline") and offer(state, row, player, owner, game),
        "The relief journey opportunity changed",
    )
    force["participation"][player.ID] = dict(choice=choice, tick=petition.tick(game))
    if choice == "join" and player.ID not in force["roster"]:
        force["roster"].append(player.ID)
    if choice == "decline" and player.ID in force["roster"]:
        force["roster"].remove(player.ID)


def ready(state, row, game):
    force = read(state, row, game)
    return bool(force and force["stage"] == "ready")


def fighters(state, row, owner, game):
    force = read(state, row, game)
    return (
        [c for c in survivors(force, owner) if fighter(c) and petition.fit(c, game)]
        if force and force["stage"] == "ready"
        else []
    )


def commander(state, row, owner, game, *, allowed=None):
    force = read(state, row, game)
    cats = fighters(state, row, owner, game)
    if allowed is not None:
        cats = [c for c in cats if any(c is value for value in allowed)]
    return next((c for c in cats if c.ID == force.get("commander")), None) or (
        min(cats, key=lambda c: (rank(c) != "deputy", -c.experience, c.ID))
        if cats
        else None
    )


def returning(state, row, game, *, reason):
    force = read(state, row, game)
    if force is None or force["stage"] not in ("preparing", "outward", "ready"):
        return
    now = petition.tick(game)
    force.update(
        stage="ended" if force["stage"] == "preparing" else "returning",
        leg_tick=now,
        last_tick=now,
        return_reason=reason,
    )


def advance(state, owner, game, record):
    now = petition.tick(game)
    changed = False
    for row in state.get("aid_requests", ()):
        force = read(state, row, game)
        if (
            force is None
            or force["stage"] not in ("preparing", *AWAY)
            or force["last_tick"] == now
        ):
            continue
        force["last_tick"] = now
        changed = True
        if state["stage"] != "occupation" or row["stage"] in (
            "cancelled",
            "liberated",
            "defeated",
        ):
            returning(
                state,
                row,
                game,
                reason="battle_finished"
                if row["stage"] in ("liberated", "defeated")
                else "occupation_ended",
            )
        if force["stage"] in ("preparing", "ended"):
            continue
        cats = survivors(force, owner)
        if not cats:
            force.update(stage="ended", ended_reason="no_survivors")
            continue
        if now <= force["leg_tick"]:
            continue
        if force["stage"] == "outward":
            if not all(petition.fit(c, game) for c in cats):
                continue
            force.update(stage="ready", leg_tick=now)
            notice(
                state,
                row,
                cats,
                game,
                "vengeance_relief_arrival",
                ", ".join(str(c.name) for c in cats)
                + " reach the occupied territory. The relief party waits to join the resistance; no battle has begun.",
                record,
            )
        elif force["stage"] == "returning":
            if not any(petition.fit(c, game) for c in cats):
                continue
            force.update(stage="home", leg_tick=now)
            notice(
                state,
                row,
                cats,
                game,
                "vengeance_relief_home",
                ", ".join(str(c.name) for c in cats)
                + " return to their own Clan after the relief expedition, helping any wounded companions home.",
                record,
                at_home=True,
            )
    return changed

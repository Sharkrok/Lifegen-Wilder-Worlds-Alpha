from . import vengeance_clans as vclans
from copy import deepcopy
from . import mentorship, spirit_loss, vengeance_assault


def valid_player(player):
    return not player.dead and not player.faded and not spirit_loss.lost(player)


def validate_plan(state, plan, field, game):
    mentorship.require(
        isinstance(plan, dict)
        and isinstance(plan.get("id"), str)
        and isinstance(plan.get("player_id"), str)
        and plan.get("trial_key") == state["trial_key"]
        and type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and type(plan.get("revision", 0)) is int
        and plan.get("revision", 0) >= 0,
        "The preserved control proposal needs review",
    )

    def ids(name):
        value = plan.get(name)
        mentorship.require(
            isinstance(value, list)
            and all(isinstance(i, str) and i for i in value)
            and len(value) == len(set(value)),
            "The preserved force identity needs review",
        )

    if field == "pending_npc_assault" or field == "pending_player_assault":
        mentorship.require(
            plan["id"] == state["trial_key"] + ":player-assault:" + str(plan["moon"])
            and plan.get("villain_id", state["villain_id"]) == state["villain_id"]
            and plan.get("role", "leader")
            == ("leader" if plan["player_id"] == state["villain_id"] else "ally"),
            "The preserved assault identity needs review",
        )
        ids("attackers")
        ids("defenders")
    else:
        mentorship.require(
            plan.get("kind") in ("petition", "response", "march", "battle")
            and isinstance(plan.get("petitioner_id"), str)
            and isinstance(plan.get("destination_group"), str)
            and isinstance(plan.get("destination_name"), str)
            and plan["id"]
            == state["trial_key"]
            + ":player-aid:"
            + plan["kind"]
            + ":"
            + str(plan["moon"])
            + ":"
            + plan["destination_group"]
            + ":"
            + plan["petitioner_id"],
            "The preserved aid identity needs review",
        )
        if plan["kind"] != "petition":
            mentorship.require(
                type(plan.get("request_moon")) is int
                and state["started_moon"] <= plan["request_moon"] <= game.clan.age,
                "The preserved aid date needs review",
            )
        if plan["kind"] == "battle":
            ids("loyal")
            ids("occupiers")


def prepare(state, field, plan, villain, owner, game):
    from . import vengeance_pending as pending
    from . import vengeance_player_assault as assault, vengeance_player_aid as aid

    player = game.clan.your_cat
    validate_plan(state, plan, field, game)
    mentorship.require(
        isinstance(plan.get("id"), str)
        and plan.get("trial_key") == state["trial_key"]
        and type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age,
        "The control handoff proposal needs review",
    )
    if field == "pending_player_assault":
        if state["stage"] != "assault_ready":
            return None, "stage_changed_needs_review"
        attackers, defenders = assault.sides(state, owner, game)
        if valid_player(player) and any(c["id"] == player.ID for c in attackers):
            fresh = dict(
                plan,
                player_id=player.ID,
                villain_id=villain.ID,
                role="leader" if player is villain else "ally",
                attackers=pending.membership(
                    plan["attackers"], [c["id"] for c in attackers]
                ),
                defenders=pending.membership(
                    plan["defenders"], [c["id"] for c in defenders]
                ),
                clan_name=str(vclans.name(state, game)),
            )
            if set(fresh["attackers"]) != set(plan["attackers"]) or set(
                fresh["defenders"]
            ) != set(plan["defenders"]):
                pending.retire_assault_cache(
                    state, owner, game, "control_and_force_changed"
                )
            return fresh, "fresh_player_consent"
        queue = "pending_npc_assault"
    else:
        if (
            state["stage"] != "occupation"
            or vclans.officer(state, owner, game) is not villain
            or villain.dead
        ):
            return None, "stage_changed_needs_review"
        mentorship.require(
            plan.get("kind") in ("petition", "response", "march", "battle"),
            "The aid handoff kind needs review",
        )
        destinations = [
            c
            for c in vclans.destinations(state, game)
            if vclans.group(c, game) == plan["destination_group"]
        ]
        mentorship.require(
            len(destinations) <= 1, "The neighboring Clan identity is duplicated"
        )
        destination = destinations[0] if destinations else None
        row = aid.request_for(state, plan) if plan["kind"] != "petition" else None
        fresh = None
        if destination and valid_player(player):
            if (
                plan["kind"] == "response"
                and row
                and row["stage"] == "pending"
                and "accepted" not in row
            ):
                leaders = [
                    c
                    for c in owner.all_cats_list
                    if not c.dead
                    and str(c.status.group_ID) == plan["destination_group"]
                    and str(c.status.rank) == "leader"
                ]
                if leaders == [player]:
                    fresh = dict(
                        plan,
                        player_id=player.ID,
                        destination_name=str(destination.name),
                    )
            elif (
                plan["kind"] == "march"
                and row
                and row["stage"] == "pending"
                and row.get("accepted") is True
            ):
                from . import vengeance_relief_travel as force

                if force.offer(state, row, player, owner, game):
                    fresh = dict(
                        plan,
                        player_id=player.ID,
                        destination_name=str(destination.name),
                        force_id=row["force"]["id"],
                        force_roster=list(row["force"]["roster"]),
                    )
            elif (
                plan["kind"] == "battle"
                and row
                and row["stage"] == "pending"
                and row.get("accepted") is True
            ):
                loyal, occupiers = aid.parties(
                    state, owner, destination, game, request=row
                )
                if player in loyal:
                    fresh = dict(
                        plan,
                        player_id=player.ID,
                        destination_name=str(destination.name),
                        loyal=pending.membership(plan["loyal"], [c.ID for c in loyal]),
                        occupiers=pending.membership(
                            plan["occupiers"], [c.ID for c in occupiers]
                        ),
                    )
                    if set(fresh["loyal"]) != set(plan["loyal"]) or set(
                        fresh["occupiers"]
                    ) != set(plan["occupiers"]):
                        pending.retire_aid_cache(
                            state, row, owner, game, "control_and_force_changed"
                        )
        if fresh is not None:
            return fresh, "fresh_player_consent"
        queue = "pending_npc_aid"
    mentorship.require(queue not in state, "Another preserved NPC intent needs review")
    revision = plan.get("revision", 0)
    mentorship.require(
        type(revision) is int and revision >= 0, "The handoff revision needs review"
    )
    state[queue] = dict(
        id=plan["id"] + ":handoff:" + str(revision),
        proposal=deepcopy(plan),
        queued_moon=game.clan.age,
    )
    return None, "queued_npc_intent"


def intent(state, field, game):
    row = state.get(field)
    if row is None:
        return None
    mentorship.require(
        isinstance(row, dict)
        and isinstance(row.get("id"), str)
        and isinstance(row.get("proposal"), dict)
        and type(row.get("queued_moon")) is int
        and state["started_moon"] <= row["queued_moon"] <= game.clan.age,
        "The retained NPC intent needs review",
    )
    plan = row["proposal"]
    validate_plan(state, plan, field, game)
    revision = plan.get("revision", 0)
    mentorship.require(
        plan["moon"] <= row["queued_moon"], "The NPC intent predates its proposal"
    )
    mentorship.require(
        type(revision) is int
        and revision >= 0
        and row["id"] == plan.get("id", "") + ":handoff:" + str(revision)
        and plan.get("trial_key") == state["trial_key"],
        "The retained NPC intent identity changed",
    )
    return row


def finish(state, row, disposition, game):
    state.setdefault("npc_handoff_results", {})[row["id"]] = dict(
        proposal_id=row["proposal"]["id"],
        original_player_id=row["proposal"]["player_id"],
        moon=game.clan.age,
        disposition=disposition,
    )


def renewed(state, field, source):
    if field in state:
        state[field].update(
            revision=source["proposal"].get("revision", 0) + 1,
            source_handoff_id=source["id"],
        )


def advance_assault(villain, key, owner, game, rng, *, record=None):
    from . import (
        vengeance_direct as direct,
        vengeance_player_assault as assault,
        vengeance_pending as pending,
    )

    state = vengeance_assault.owned(villain, key, owner, game)
    row = intent(state, "pending_npc_assault", game)
    if row is None:
        return False
    mentorship.require(
        state["stage"] == "assault_ready", "The preserved assault stage changed"
    )
    mentorship.require(
        not any(
            state.get(k)
            for k in (
                "pending_player_recruitment",
                "pending_player_recruiter",
                "pending_player_extra",
            )
        ),
        "Another pending decision needs handoff before this assault",
    )

    def operation(state, owner, game, rng, callback):
        row = state.pop("pending_npc_assault")
        plan = row["proposal"]
        attackers, defenders = assault.sides(state, owner, game)
        if row["id"] in state.get("npc_handoff_results", {}):
            return True
        if villain.dead:
            state.update(stage="ended", last_moon=game.clan.age)
            finish(state, row, "owner_unavailable", game)
            return True
        if len(attackers) < 2 or not defenders:
            pending.retire_assault_cache(
                state, owner, game, "handoff_force_unavailable"
            )
            state.update(stage="defeated", last_moon=game.clan.age)
            finish(state, row, "insufficient_forces", game)
            return True
        if set(c["id"] for c in attackers) != set(plan["attackers"]) or set(
            c["id"] for c in defenders
        ) != set(plan["defenders"]):
            pending.retire_assault_cache(state, owner, game, "handoff_force_changed")
        if valid_player(game.clan.your_cat) and any(
            c["id"] == game.clan.your_cat.ID for c in attackers
        ):
            assault.propose(state, villain, attackers, defenders, game)
            renewed(state, "pending_player_assault", row)
            finish(state, row, "player_consent_required", game)
            return True
        mentorship.require(
            direct.rules.assault_step(
                state, attackers, defenders, owner, game, rng, callback
            ),
            "The NPC assault did not finish",
        )
        state = vengeance_assault.owned(villain, key, owner, game)
        finish(state, row, "npc_assault_resolved", game)
        return True

    return direct.run(villain, key, owner, game, rng, operation, record=record)


def advance_petition(villain, key, owner, game, rng, *, record=None):
    from . import vengeance_occupation as occupation, vengeance_player_aid as aid

    state = vengeance_assault.owned(villain, key, owner, game)
    row = intent(state, "pending_npc_aid", game)
    if row is None or row["proposal"].get("kind") != "petition":
        return False

    def operation(state, owner, game, rng, callback):
        row = state.pop("pending_npc_aid")
        plan = row["proposal"]
        if row["id"] in state.get("npc_handoff_results", {}):
            return True
        petitioner = owner.all_cats.get(plan["petitioner_id"])
        matches = [
            c
            for c in vclans.destinations(state, game)
            if vclans.group(c, game) == plan["destination_group"]
        ]
        mentorship.require(
            len(matches) <= 1, "The neighboring Clan identity is duplicated"
        )
        from .vengeance_aid_travel import can_depart

        eligible = bool(
            petitioner
            and valid_player(petitioner)
            and can_depart(petitioner, state, owner, game)
            and petitioner.moons >= 6
            and petitioner.ID not in {state["villain_id"], *state["recruit_ids"]}
            and str(petitioner.personality.trait).lower()
            in ("compassionate", "righteous", "loyal")
            and matches
            and not any(
                r["petitioner_id"] == petitioner.ID
                for r in state.get("aid_requests", [])
            )
        )
        if not eligible:
            finish(state, row, "petition_no_longer_available", game)
            return True
        if petitioner is game.clan.your_cat:
            aid.propose(
                state, petitioner, "petition", matches[0], game, petitioner=petitioner
            )
            renewed(state, "pending_player_aid", row)
            finish(state, row, "player_consent_required", game)
            return True
        from .vengeance_aid_travel import depart

        depart(state, petitioner, matches[0], owner, game, callback)
        state["last_moon"] = game.clan.age
        finish(state, row, "npc_petition_queued", game)
        return True

    return occupation.run(villain, key, owner, game, rng, operation, record=record)


def advance_aid(villain, key, owner, game, rng, *, record=None):
    from . import (
        vengeance_aid as aid,
        vengeance_occupation as occupation,
        vengeance_player_aid as choice,
        vengeance_pending as pending,
    )

    state = vengeance_assault.owned(villain, key, owner, game)
    row = intent(state, "pending_npc_aid", game)
    if row is None or row["proposal"].get("kind") == "petition":
        return False

    def operation(state, owner, game, rng, callback):
        row = state.pop("pending_npc_aid")
        plan = row["proposal"]
        if row["id"] in state.get("npc_handoff_results", {}):
            return True
        request = choice.request_for(state, plan)
        if request is None or request["stage"] != "pending":
            finish(state, row, "request_no_longer_pending", game)
            return True
        if plan["kind"] == "battle":
            destinations = [
                c
                for c in vclans.destinations(state, game)
                if vclans.group(c, game) == plan["destination_group"]
            ]
            mentorship.require(
                len(destinations) <= 1, "The neighboring Clan identity is duplicated"
            )
            if destinations:
                loyal, occupiers = choice.parties(
                    state, owner, destinations[0], game, request=request
                )
                if set(c.ID for c in loyal) != set(plan["loyal"]) or set(
                    c.ID for c in occupiers
                ) != set(plan["occupiers"]):
                    pending.retire_aid_cache(
                        state, request, owner, game, "handoff_force_changed"
                    )
        aid.rules.brook_vengeance_aid(
            state, owner, game, rng, callback, selected=request
        )
        state = vengeance_assault.owned(villain, key, owner, game)
        renewed(state, "pending_player_aid", row)
        finish(
            state,
            row,
            "player_consent_required"
            if "pending_player_aid" in state
            else "npc_aid_processed",
            game,
        )
        return True

    controller = (
        aid
        if any(r["stage"] == "pending" for r in state.get("aid_requests", []))
        else occupation
    )
    return controller.run(villain, key, owner, game, rng, operation, record=record)

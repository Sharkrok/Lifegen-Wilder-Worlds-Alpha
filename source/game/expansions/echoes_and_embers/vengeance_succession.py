from . import vengeance_clans as vclans
from copy import deepcopy
from contextlib import contextmanager
import random

from wilder_worlds_core import leadership_journey as journey
from wilder_worlds_core.hearing_jurisdiction import official
from . import mentorship

FIELD = "succession_journey"


@contextmanager
def story_history(cat):

    from .vengeance_origin import KEY

    original = cat.history.beginning
    registry = original[KEY]
    yield
    updated = cat.history.beginning
    if updated is not original:
        original.clear()
        original.update(updated)
        original[KEY] = registry
        cat.history.beginning = original


def read(state, game):
    row = state.get(FIELD)
    if row is None:
        return None
    mentorship.require(
        isinstance(row, dict)
        and row.get("schema") == 1
        and row.get("actor_id") == state["villain_id"]
        and row.get("group") == state.get("foreign_group")
        and type(row.get("approved_tick")) is int
        and 0 <= row["approved_tick"] <= journey.tick(game)
        and row.get("approved_by") in ("player", "npc")
        and type(row.get("declare_after_arrival")) is bool,
        "The saved succession journey needs review",
    )
    if row["approved_by"] == "player":
        decision = state.get("player_office_decisions", {}).get(
            row.get("decision_id"), {}
        )
        mentorship.require(
            decision.get("player_id") == state["villain_id"]
            and decision.get("kind") == "succession"
            and decision.get("choice") == "accept"
            and decision.get("player_approved") is True,
            "The succession journey needs its accepted leadership decision",
        )
    return row


def approve(state, cat, game, *, decision=None, declare=False):
    mentorship.require(
        state["stage"] == "awaiting_foreign_succession"
        and str(cat.ID) == state["villain_id"],
        "The succession opportunity changed",
    )
    existing = read(state, game)
    if existing is not None:
        return existing
    mentorship.require(
        cat is not game.clan.your_cat or decision is not None,
        "The player must accept leadership before making this journey",
    )
    row = dict(
        schema=1,
        actor_id=str(cat.ID),
        group=state["foreign_group"],
        approved_tick=journey.tick(game),
        approved_by="player" if decision else "npc",
        declare_after_arrival=bool(declare and decision is None),
    )
    if decision is not None:
        row["decision_id"] = decision["id"]
    state[FIELD] = row
    return row


def ready(state, game):
    return (
        state["stage"] == "awaiting_foreign_succession"
        and read(state, game) is not None
        and not any(
            key.startswith(("pending_player_", "pending_npc_")) for key in state
        )
    )


def resume(state, cat, owner, game, record, *, rng=random):
    row = read(state, game)
    if row is None:
        return False
    group = row["group"]
    if (
        not journey.vacant(owner, game, group)
        or official(owner, game.clan, group, "deputy") is not cat
        or not journey.eligible(cat, group, game)
    ):
        state.setdefault("retired_succession_journeys", []).append(
            dict(
                journey=deepcopy(row),
                tick=journey.tick(game),
                reason="succession_changed",
            )
        )
        del state[FIELD]
        state["stage"] = "infiltrating"
        return True
    if cat is game.clan.your_cat and row["approved_by"] != "player":
        from .vengeance_player_office import propose

        state.setdefault("retired_succession_journeys", []).append(
            dict(
                journey=deepcopy(row),
                tick=journey.tick(game),
                reason="player_consent_required",
            )
        )
        del state[FIELD]
        propose(state, cat, "succession", game)
        return True
    from .vengeance_foreign import grant_leadership
    from .vengeance_foreign_rules import vfp_declare_war
    from wilder_worlds_core.leader_lives import counter

    with journey.savepoint(owner, game, rng), story_history(cat):
        if not grant_leadership(cat, owner, game, rng=rng):
            return False
        lives = counter(cat, game).remaining
        deferred = bool(cat.history.beginning.get("brook_prophecy_pending_lives"))
        state.update(
            stage="foreign_leader",
            foreign_leadership_moon=int(game.clan.age),
            last_moon=int(game.clan.age),
        )
        row.update(
            completed_tick=journey.tick(game),
            lives_received=lives,
            contact_deferred=deferred,
        )
        text = (
            f"{cat.name} takes leadership of their adopted Clan after making the leadership journey. "
            "The sacred place is silent; they must lead with one life while the ceremony waits for contact with StarClan."
            if deferred
            else f"{cat.name} returns from the leadership journey with {lives} lives and takes leadership of their adopted Clan."
        )
        record(
            [cat],
            game.clan.age,
            vclans.name(state, game),
            "vengeance_foreign_succession",
            text,
            dict(
                foreign_group=group,
                predecessor_id=state.get("plot_victim"),
                nine_lives=lives,
                lives_received=lives,
                contact_deferred=deferred,
                ww_tick=journey.tick(game),
            ),
        )
        if cat is game.clan.your_cat:
            from .vengeance_player_office import propose

            propose(state, cat, "war", game)
        elif row["declare_after_arrival"]:
            vfp_declare_war(state, cat, game, record)
    return True

from . import mentorship, vengeance_assault

FIELDS = (
    "pending_npc_assault",
    "pending_npc_aid",
    "pending_npc_recruitment",
    "pending_npc_asylum",
    "pending_npc_infiltration",
    "pending_npc_office",
    "pending_npc_extra",
)


def jobs(state, game):
    result = []
    for field in FIELDS:
        row = state.get(field)
        if row is None:
            continue
        mentorship.require(
            isinstance(row, dict) and isinstance(row.get("proposal"), dict),
            "The pending intent needs review",
        )
        plan = row["proposal"]
        moon = plan.get("moon")
        queued = row.get("queued_moon")
        mentorship.require(
            type(moon) is int
            and state["started_moon"] <= moon <= game.clan.age
            and type(queued) is int
            and moon <= queued <= game.clan.age
            and isinstance(row.get("id"), str),
            "The pending intent chronology needs review",
        )
        result.append((moon, field, row["id"]))
    pending = state.get("pending_escape_choices", {})
    mentorship.require(
        isinstance(pending, dict), "The pending family choices need review"
    )
    for key, plan in pending.items():
        mentorship.require(
            isinstance(plan, dict)
            and type(plan.get("moon")) is int
            and state["started_moon"] <= plan["moon"] <= game.clan.age,
            "The pending escape chronology needs review",
        )
        if plan.get("control_id") is None:
            result.append((plan["moon"], "pending_escape_choices", key))
    return sorted(result)


def dispatch(villain, key, owner, game, rng, *, record=None):
    state = vengeance_assault.owned(villain, key, owner, game)
    ready = jobs(state, game)
    if not ready:
        return None
    field = ready[0][1]
    if field == "pending_escape_choices":
        from .vengeance_escape_lifecycle import advance

        if advance(villain, key, owner, game, record=record):
            return True
        # A sick traveller or a booked night can delay one household for weeks.
        # Leave their choice in place while other Clan business continues.
        field = next((job[1] for job in ready if job[1] != "pending_escape_choices"), None)
        if field is None:
            return None
    if field == "pending_npc_assault":
        from .vengeance_handoff import advance_assault as advance
    elif field == "pending_npc_aid":
        from .vengeance_handoff import advance_aid, advance_petition

        advance = (
            advance_petition
            if state[field]["proposal"].get("kind") == "petition"
            else advance_aid
        )
    else:
        from . import (
            vengeance_recruitment_handoff,
            vengeance_asylum_handoff,
            vengeance_infiltration_handoff,
            vengeance_office_handoff,
            vengeance_extra_handoff,
        )

        advance = {
            "pending_npc_recruitment": vengeance_recruitment_handoff.advance,
            "pending_npc_asylum": vengeance_asylum_handoff.advance,
            "pending_npc_infiltration": vengeance_infiltration_handoff.advance,
            "pending_npc_office": vengeance_office_handoff.advance,
            "pending_npc_extra": vengeance_extra_handoff.advance,
        }[field]
    return advance(villain, key, owner, game, rng, record=record)

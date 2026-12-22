from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.services import rank
from . import vengeance_origin, vengeance_clans, vengeance_secrecy


def context(actor, destination, owner, game):
    origin = current_group(actor, game.clan)
    if (
        actor is not game.clan.your_cat
        or owner.all_cats.get(actor.ID) is not actor
        or origin is None
        or destination == origin
        or destination not in groups(game.clan)
    ):
        return None
    active = []
    for ruler in owner.all_cats.values():
        if ruler.dead or ruler.faded or rank(ruler) != "leader":
            continue
        registry = vengeance_origin.registry(ruler, game.clan.age)
        if registry is None:
            continue
        for key, state in registry["campaigns"].items():
            if (
                state["stage"] != "occupation"
                or ruler.dead
                or ruler.faded
                or rank(ruler) != "leader"
                or not member(ruler, state["home_group"])
                or vengeance_clans.officer(state, owner, game) is not ruler
            ):
                continue
            active.append((ruler, key, state))
    if any(state["home_group"] == destination for _, _, state in active):
        return None
    matches = []
    for ruler, key, state in active:
        if ruler is actor or state["home_group"] != origin or not member(actor, origin):
            continue
        knowledge = vengeance_secrecy.read(state, game)
        if knowledge is None or actor.ID not in knowledge["known"]:
            continue
        matches.append(
            dict(
                actor=actor.ID,
                origin=origin,
                destination=destination,
                ruler=ruler.ID,
                occupation=knowledge["id"],
            )
        )
    if len(matches) > 1:
        raise ValueError(
            "The Clan has conflicting occupation records. Its original history has been preserved."
        )
    return matches[0] if matches else None


def disclose(actor, leader, proof, identifier, owner, game, *, escort_id=None):

    from wilder_worlds_core.hearing_jurisdiction import official
    from .vengeance_aid_travel import tick

    destination = proof.get("destination") if isinstance(proof, dict) else None
    if (
        not isinstance(identifier, str)
        or not identifier
        or context(actor, destination, owner, game) != proof
        or owner.all_cats.get(getattr(leader, "ID", None)) is not leader
        or official(owner, game.clan, destination, "leader") is not leader
        or not vengeance_clans.on_site(leader, game)
    ):
        raise ValueError(
            "The private refuge conversation changed. Review the receiving leader again."
        )
    ruler = owner.all_cats[proof["ruler"]]
    registry = vengeance_origin.registry(ruler, game.clan.age)
    matches = [
        state
        for state in registry["campaigns"].values()
        if (state.get("secrecy") or {}).get("id") == proof["occupation"]
    ]
    if len(matches) != 1:
        raise ValueError("The occupation behind this refuge request changed.")
    state = matches[0]
    receipt = dict(
        id=identifier,
        actor=actor.ID,
        leader=leader.ID,
        origin=proof["origin"],
        destination=destination,
        occupation=proof["occupation"],
        tick=tick(game),
        audience=[actor.ID, leader.ID],
        public=False,
    )
    if escort_id is not None:
        from wilder_worlds_core import allegiance, refuge_escort

        row = allegiance.read(actor)["application"]
        if (
            not row
            or row["id"] != identifier
            or row["task"] != "shelter"
            or row["parent_escort"] != escort_id
            or [cat.ID for cat in refuge_escort.party(actor, destination, owner, game)]
            != [escort_id]
        ):
            raise ValueError("The accompanying parent is no longer available.")
        receipt["audience"].append(escort_id)
    ledger = state.setdefault("refuge_requests", {})
    if not isinstance(ledger, dict):
        raise ValueError("The saved private refuge requests need review.")
    ledger_key = identifier + "|leader:" + leader.ID
    previous = ledger.get(ledger_key)
    if previous is None and ledger.get(identifier, {}).get("leader") == leader.ID:
        previous = ledger[identifier]
    if previous is not None:
        if {k: v for k, v in previous.items() if k != "tick"} != {
            k: v for k, v in receipt.items() if k != "tick"
        }:
            raise ValueError(
                "This private refuge request already has a different account."
            )
        return dict(previous)
    vengeance_secrecy.tell(state, actor, [leader], owner, game, source="petition")
    ledger[ledger_key] = receipt
    return dict(receipt)


def inform_family(actor, listeners, proof, owner, game):
    if context(actor, proof.get("destination"), owner, game) != proof:
        raise ValueError(
            "The occupation behind this private family conversation changed."
        )
    if (
        not listeners
        or len({cat.ID for cat in listeners}) != len(listeners)
        or any(
            owner.all_cats.get(cat.ID) is not cat
            or not member(cat, proof["origin"])
            or cat.ID == proof["ruler"]
            or not vengeance_clans.on_site(cat, game)
            for cat in listeners
        )
    ):
        raise ValueError("The actual family conversation participants changed.")
    registry = vengeance_origin.registry(owner.all_cats[proof["ruler"]], game.clan.age)
    states = [
        state
        for state in registry["campaigns"].values()
        if (state.get("secrecy") or {}).get("id") == proof["occupation"]
    ]
    if len(states) != 1:
        raise ValueError("The occupation record behind the family request changed.")
    vengeance_secrecy.tell(states[0], actor, listeners, owner, game, source="petition")
    return dict(
        speaker=actor.ID,
        listeners=[cat.ID for cat in listeners],
        occupation=proof["occupation"],
    )

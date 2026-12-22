from copy import deepcopy
import random

from .services import history_beginning, rank
from .hearing_jurisdiction import current_group

KEY = "ww_refuge_parent_escort"
APPRENTICES = frozenset(
    (
        "apprentice",
        "medicine cat apprentice",
        "mediator apprentice",
        "queen's apprentice",
    )
)


def is_kit(actor):
    # The native profile opens Leave Clan at one moon.
    return rank(actor) == "kitten" and 1 <= actor.moons < 6


def required(actor):
    return rank(actor) in APPRENTICES or is_kit(actor)


def options(actor, owner, game):
    from . import allegiance, refuge_family

    group = current_group(actor, game.clan)
    return [
        cat
        for identifier in sorted(refuge_family.parents(actor, actor))
        if (cat := owner.all_cats.get(identifier)) is not None
        and cat.moons >= 12
        and rank(cat) in allegiance.RANKS
        and allegiance._present(cat, group, owner, game)
    ]


def saved(actor):
    value = (actor.history.beginning or {}).get(KEY)
    if value is not None and (
        not isinstance(value, dict)
        or not isinstance(value.get("parent"), str)
        or not isinstance(value.get("context"), dict)
        or type(value.get("agreed")) is not bool
    ):
        raise ValueError("The saved parent escort agreement needs review.")
    return value


def party(actor, destination, owner, game):
    from . import allegiance

    application = allegiance.read(actor)["application"]

    if not required(actor) and not (application and application.get("parent_escort")):
        return []
    value = saved(actor)
    proof = allegiance.refuge_context(actor, destination, owner, game)
    if value is None or value["context"] != proof or not value["agreed"]:
        raise ValueError("Ask a known parent to accompany your refuge request first.")
    parent = next(
        (cat for cat in options(actor, owner, game) if cat.ID == value["parent"]), None
    )
    if parent is None or parent.not_working():
        raise ValueError(
            "Your accompanying parent must be present and well enough to travel. The request has been kept."
        )
    return [parent]


def ask(
    game,
    owner,
    destination,
    parent_id,
    *,
    expected_clan,
    expected_tick,
    expected_revision,
    period="daytime",
    rng=random,
):
    from . import allegiance, refuge_family

    actor, state = allegiance._context(
        game, owner, expected_clan, expected_tick, expected_revision
    )
    proof = allegiance.refuge_context(actor, destination, owner, game)
    if (
        not required(actor)
        or (actor.moons < 6 and not is_kit(actor))
        or proof is None
        or state["application"] is not None
    ):
        raise ValueError(
            "A kit or apprentice can ask a parent for refuge during a known occupation."
        )
    parent = next(
        (cat for cat in options(actor, owner, game) if cat.ID == parent_id), None
    )
    if parent is None or actor.not_working() or parent.not_working():
        raise ValueError(
            "Choose a known parent who is present and well enough for a private conversation."
        )
    if period not in ("dawn", "daytime", "dusk"):
        raise ValueError("Choose Dawn, Day or Dusk to speak with your parent.")
    row = dict(
        id="escort|" + proof["occupation"] + "|" + destination,
        origin=proof["origin"],
        destination=destination,
        secret_refuge=proof,
        requested_tick=-1,
    )
    if reason := refuge_family.time_error(
        actor, [actor, parent], row, owner, game, period
    ):
        raise ValueError(reason)
    inform = allegiance.feature(game, "echoes-and-embers.refuge-family-disclose")
    if inform is None:
        raise ValueError("The private family conversation is unavailable.")
    ruler = owner.all_cats[proof["ruler"]]
    with allegiance._request_transaction(game, [actor, parent, ruler], rng=rng):
        receipt = inform(actor, [parent], deepcopy(proof))
        if receipt != dict(
            speaker=actor.ID, listeners=[parent.ID], occupation=proof["occupation"]
        ):
            raise ValueError(
                "The private parent conversation returned an invalid account."
            )
        key = refuge_family.answer_key(row, parent.ID)
        # This key ties the answer to the occupation, destination and parent.
        # Reopening the conversation must not reroll the same parent's decision.
        first = key not in refuge_family._answers(actor)
        answer = refuge_family.reply(actor, parent, row, rng)
        history_beginning(actor).setdefault(refuge_family.ANSWERS, {})[key] = deepcopy(
            answer
        )
        # A second parent's refusal doesn't cancel the first parent's offer.
        previous = saved(actor)
        if answer["agreed"] or not (previous and previous["agreed"]):
            history_beginning(actor)[KEY] = dict(
                parent=parent.ID,
                context=deepcopy(proof),
                agreed=answer["agreed"],
                tick=allegiance.tick(game),
            )
        destination_name = allegiance.clan_label(game.clan, destination)
        if answer["agreed"]:
            reply = "I'll go with you. We'll stick together."
        elif answer.get("ruler_trust", 0) > answer.get("trust", 0):
            reply = f"I'm staying. I still trust {ruler.name}."
        else:
            reply = "I can't leave the Clan. I'm sorry."
        text = (
            f'{actor.name} pulls {parent.name} aside. "Will you come with me '
            f'to {destination_name}?" {parent.name} answers quietly, "{reply}"'
        )
        deltas = {"trust": 1} if first and answer["agreed"] else {}
        changes = {
            actor.ID: dict(
                relationships={parent.ID: allegiance._bond(actor, parent, text, deltas)}
            ),
            parent.ID: dict(
                relationships={actor.ID: allegiance._bond(parent, actor, text, deltas)}
            ),
        }
        refuge_family._book(
            actor, [actor, parent], row, game, period, "parent escort", text, changes
        )
        refuge_family._event(
            actor,
            [actor, parent],
            row,
            text,
            game,
            "parent escort",
            dict(tick=allegiance.tick(game), answer=answer),
        )
        allegiance._write(actor, state)
    return deepcopy(answer)

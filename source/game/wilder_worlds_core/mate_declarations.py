import random

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group
from .object_graph import Graph

KEY = "ww_mate_declarations"
ACCEPT = "interwoven-fates.accept-declaration"


def tick(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick


def state(player, *, create=False):
    history = player.history
    if history.beginning is None:
        if not create:
            return None
        history.beginning = {}
    row = history.beginning.get(KEY)
    if row is None and create:
        row = history.beginning[KEY] = dict(schema=1, sequence=0, offers=[])
    if row is not None and (
        not isinstance(row, dict)
        or row.get("schema") != 1
        or type(row.get("sequence")) is not int
        or not isinstance(row.get("offers"), list)
    ):
        raise ValueError("Saved mate declarations need review.")
    return row


def cross_provider(game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    return (
        runtime.get(ACCEPT)
        if runtime is not None and ACCEPT in runtime.capabilities
        else None
    )


def eligible(proposer, player, game):
    if proposer is None or player is not game.clan.your_cat or proposer is player:
        return False
    if any(
        cat.dead
        or cat.faded
        or cat.moons < 14
        or cat.status.is_outsider
        or (cat.history.beginning or {}).get("brook_soul_lost")
        for cat in (proposer, player)
    ):
        return False
    groups = [current_group(cat, game.clan) for cat in (proposer, player)]
    if None in groups:
        return False
    if groups[0] != groups[1]:
        provider = cross_provider(game)
        if provider is None or not provider(game, proposer, player, check=True):
            return False
    if proposer.ID in player.mate or player.ID in proposer.mate:
        return False
    if not proposer.is_potential_mate(player) or not player.is_potential_mate(proposer):
        return False
    from scripts.events_module.relationship.romantic_events import RomanticEvents

    if (
        proposer.mate or player.mate
    ) and not RomanticEvents.current_mates_allow_new_mate(proposer, player):
        return False
    return True


def dirty():
    from scripts.game_structure.game.switches import Switch, switch_set_value

    switch_set_value(Switch.saved_clan, False)


def account(proposer, player, offer, game):

    from .life_events import brook_record_life

    key = f"mate-declaration|{player.ID}|{offer['id']}|{offer['tick']}"
    text = f"{proposer.name} declared affection for {player.name}."
    status = offer["status"]
    if status == "pending":
        text += f" {player.name} has not answered yet."
    elif status in ("accepted", "declined"):
        text += f" {player.name} {status} the declaration."
    else:
        raise ValueError("This declaration has no recorded response.")
    details = dict(offer, major_life_event=True, private=True)
    brook_record_life(
        [proposer, player],
        offer["tick"] // 4,
        game.clan.name,
        "mate_declaration",
        text,
        details,
        key,
    )
    for cat in (proposer, player):
        rows = [
            row
            for row in cat.history.beginning["brook_life_events"]
            if row.get("key") == key
        ]
        if len(rows) != 1:
            raise ValueError("The saved declaration account needs review.")
        rows[0].update(text=text, details=dict(details))


def enqueue(proposer, player, game):

    if not eligible(proposer, player, game):
        return False
    book = state(player)
    offers = book["offers"] if book is not None else ()
    for offer in offers:
        if offer["proposer"] == proposer.ID and offer["status"] == "pending":
            return True
    now = tick(game)
    if any(
        offer["proposer"] == proposer.ID and offer.get("answered_tick", -100) + 12 > now
        for offer in offers
        if offer["status"] in ("accepted", "declined")
    ):
        return False
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    graph = Graph()
    for cat in (player, proposer):
        graph.object(cat.history)
    saved = switch_get_value(Switch.saved_clan)
    try:
        book = state(player, create=True)
        book["sequence"] += 1
        offer = dict(
            id=book["sequence"],
            proposer=proposer.ID,
            recipient=player.ID,
            tick=now,
            status="pending",
        )
        book["offers"].append(offer)
        account(proposer, player, offer, game)
        dirty()
    except BaseException:
        graph.restore()
        switch_set_value(Switch.saved_clan, saved)
        raise
    return True


def pending(game, registry):
    player = game.clan.your_cat
    book = state(player)
    for offer in book["offers"] if book is not None else ():
        if offer["status"] != "pending":
            continue
        proposer = registry.get(offer["proposer"])
        if (
            offer["recipient"] == player.ID
            and registry.get(player.ID) is player
            and eligible(proposer, player, game)
        ):
            return offer, proposer
        offer.update(status="unavailable", answered_tick=tick(game))
        dirty()
    return None


def answer(game, registry, *, clan, player, proposer, offer_id, accept):
    if game.clan is not clan or game.clan.your_cat is not player:
        return False
    current = pending(game, registry)
    if current is None or current[0]["id"] != offer_id or current[1] is not proposer:
        return False
    offer = current[0]
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from scripts.event_class import Single_Event

    graph = Graph()
    cross = current_group(player, clan) != current_group(proposer, clan)
    participants = [player, proposer]
    if accept and cross:
        participants.extend(
            registry[i] for cat in (player, proposer) for i in cat.mate if i in registry
        )
    for cat in participants:
        graph.object(cat)
        graph.object(cat.history)
        graph.object(getattr(cat, "inheritance", None))
        for relation in cat.relationships.values():
            graph.object(relation)
    graph.visit(game.cur_events_list)
    rng, saved = random.getstate(), switch_get_value(Switch.saved_clan)
    try:
        for cat, other in ((player, proposer), (proposer, player)):
            if other.ID not in cat.relationships:
                cat.create_one_relationship(other)
        if accept:
            if cross:
                cross_provider(game)(game, proposer, player)
            else:
                player.set_mate(proposer)
                if proposer.ID not in player.mate or player.ID not in proposer.mate:
                    raise ValueError("The mate relationship could not be completed.")
                game.cur_events_list.append(
                    Single_Event(
                        f"You accept {proposer.name}'s declaration, and the two of you become mates.",
                        ["relation", "misc"],
                        [player.ID, proposer.ID],
                    )
                )
        else:
            proposer.relationships[player.ID].romance = 0
            player.relationships[proposer.ID].comfort -= 10
            game.cur_events_list.append(
                Single_Event(
                    f"You tell {proposer.name} that you do not want to become mates.",
                    ["relation", "misc"],
                    [player.ID, proposer.ID],
                )
            )

        book = state(player)
        matching = (
            [
                row
                for row in book["offers"]
                if row.get("id") == offer_id
                and row.get("proposer") == proposer.ID
                and row.get("recipient") == player.ID
                and row.get("status") == "pending"
            ]
            if book is not None
            else []
        )
        if len(matching) != 1:
            raise ValueError("The saved declaration changed while answering.")
        offer = matching[0]
        offer.update(
            status="accepted" if accept else "declined", answered_tick=tick(game)
        )
        account(proposer, player, offer, game)
        from .mate_replies import line

        speech = line(proposer, offer, offer["status"])
        if speech is not None:
            from html import escape

            game.cur_events_list.append(
                Single_Event(
                    escape(str(proposer.name)) + ": " + escape(speech),
                    ["relation", "misc"],
                    [proposer.ID, player.ID],
                )
            )
        dirty()
        return True
    except BaseException:
        graph.restore()
        random.setstate(rng)
        switch_set_value(Switch.saved_clan, saved)
        raise

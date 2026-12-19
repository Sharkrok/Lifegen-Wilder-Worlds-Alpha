def protect(cat):
    import random
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    from scripts.event_class import Single_Event
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from .life_guard import protect as commit

    return commit(
        cat,
        Cat,
        game,
        random,
        event_factory=Single_Event,
        get_saved=lambda: switch_get_value(Switch.saved_clan),
        set_saved=lambda value: switch_set_value(Switch.saved_clan, value),
    )


def protected_history(cat):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    from .life_guard import eligible

    return cat is not None and eligible(cat, Cat, game) is not None


def returned(cat):

    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    from .life_guard import eligible

    state = eligible(cat, Cat, game)
    if state is None:
        return False
    gift = state["active"]["gift"]
    return (
        gift["used"].get("revival") == game.clan.age
        and (cat.history.beginning or {}).get("brook_prophecy_returned")
        == game.clan.age
    )


def corrected_text(text, targets):

    seen = set()
    for cat in targets:
        if cat is None or str(cat.ID) in seen:
            continue
        seen.add(str(cat.ID))
        if returned(cat):
            text += (
                " "
                + str(cat.name)
                + " survives as the prophecy calls them back; their death does not take hold."
            )
    return text


def attempt_serial(cat):
    from .life_guard import attempt_serial as read

    return read(cat)


def protected_since(cat, serial):
    return attempt_serial(cat) > serial and returned(cat)


def prevented_murder(
    screen, attacker, victim, accomplice, assisted, discovered, injury
):

    from random import randint
    from scripts.game_structure import game
    from scripts.event_class import Single_Event

    actors = [attacker] + ([accomplice] if accomplice and assisted else [])
    if discovered:
        for actor in actors:
            relation = victim.relationships.get(actor.ID)
            if relation is not None:
                relation.like -= randint(1, 15)
                relation.comfort -= randint(1, 15)
                relation.trust -= randint(1, 15)
    text = (
        "Your attempt to kill "
        + str(victim.name)
        + " fails. "
        + str(victim.name)
        + " survives as the prophecy calls them back."
    )
    text += (
        " Your involvement was discovered."
        if discovered
        else " Your involvement was not discovered."
    )
    ids = list(
        dict.fromkeys(
            [attacker.ID, victim.ID] + ([accomplice.ID] if accomplice else [])
        )
    )
    game.cur_events_list.insert(1, Single_Event(text, ["alert"], ids))
    screen.stage = "choose murder cat"
    game.clan.murdered = dict(
        moon=game.clan.age,
        murderer=attacker.ID,
        victim=victim.ID,
        accomplice=[
            accomplice.ID if accomplice else None,
            assisted if accomplice else False,
        ],
        success=False,
        discovered=discovered,
        complication="death" if attacker.dead else "injury" if injury else None,
    )


def protect_status(status, destination):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game

    group = game.used_group_IDs.get(destination)
    if (
        group is None
        or not group.is_afterlife()
        or status.group is None
        or status.group.is_afterlife()
    ):
        return False
    cats = [cat for cat in Cat.all_cats_list if cat.status is status]
    if len(cats) != 1:
        raise ValueError("The protected status identity needs review")
    return protect(cats[0])

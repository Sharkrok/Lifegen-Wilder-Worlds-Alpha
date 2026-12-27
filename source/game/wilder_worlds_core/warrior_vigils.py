from copy import deepcopy
from html import escape

from integration.quarter_moon.clock import Calendar
from .clan_relations import FOUNDING_GROUP, groups
from .hearing_jurisdiction import current_group, member, shunned
from .services import optional_callback

KEY = "ww_warrior_vigil"


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def require(valid):
    if not valid:
        raise ValueError(
            "The saved warrior vigil needs review; existing records were kept."
        )


def pending(game):
    value = game.clan._ww_journal.extra.get(KEY, [])
    require(
        isinstance(value, list)
        and all(isinstance(item, str) and item for item in value)
        and len(value) == len(set(value))
    )
    return value.copy()


def read(cat, game):
    value = (cat.history.beginning or {}).get(KEY)
    if value is None:
        return None
    now = tick(game)
    require(
        isinstance(value, dict)
        and value.get("schema") == 1
        and value.get("cat") == str(cat.ID)
        and isinstance(value.get("group"), str)
        and value.get("state")
        in ("awaiting_ceremony", "pending", "completed", "interrupted")
        and type(value.get("appointed_tick")) is int
        and 0 <= value["appointed_tick"] <= now
    )
    for field in ("ceremony_tick", "completed_tick"):
        stamp = value.get(field)
        require(
            stamp is None
            or type(stamp) is int
            and value["appointed_tick"] <= stamp <= now
        )
    require(
        (value["state"] == "completed") == (value.get("completed_tick") is not None)
    )
    return deepcopy(value)


def store(cat, game, row):
    queued = pending(game)
    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[KEY] = deepcopy(row)
    if row["state"] in ("awaiting_ceremony", "pending"):
        if str(cat.ID) not in queued:
            queued.append(str(cat.ID))
    elif str(cat.ID) in queued:
        queued.remove(str(cat.ID))
    game.clan._ww_journal.extra[KEY] = queued


def promoted(cat, previous, promoted_to, game):
    from .warrior_code import keeps
    if str(previous) != "apprentice" or str(promoted_to) != "warrior":
        return
    group = current_group(cat, game.clan)
    if not keeps(game.clan, "vigil"):
        if group and cat is not game.clan.your_cat:
            from .services import history_beginning
            history_beginning(cat)["ww_first_watch_due"] = tick(game) + 1
        return
    if group is None or read(cat, game) is not None:
        return
    beginning = cat.history.beginning or {}
    legacy = beginning.get("brook_warrior_vigil", {})
    if (
        beginning.get("brook_vigil_moon") is not None
        or legacy.get("stage") == "completed"
    ):
        return

    store(
        cat,
        game,
        dict(
            schema=1,
            cat=str(cat.ID),
            group=group,
            appointed_tick=tick(game),
            ceremony_tick=None,
            completed_tick=None,
            state="awaiting_ceremony",
        ),
    )


def available(cat, game, group):
    away = optional_callback(game, "native.camp.away_on_journey")
    return (
        member(cat, group)
        and not shunned(cat, group)
        and cat.in_camp
        and not cat.is_ill()
        and not cat.is_injured()
        and (away is None or not away(cat))
    )


def complete(cat, game, row):
    label = (
        "You keep" if cat is game.clan.your_cat else escape(str(cat.name)) + " keeps"
    )
    if row.get("postponed"):
        label = (
            "Now that you can take your place at the camp entrance, you keep"
            if cat is game.clan.your_cat
            else "Now able to take a place at the camp entrance, "
            + escape(str(cat.name))
            + " keeps"
        )
    text = (
        label + " a silent vigil at the camp entrance until dawn."
        if row.get("postponed")
        else ("You keep a silent vigil at the camp entrance until dawn, your first duty as a warrior."
              if cat is game.clan.your_cat
              else "That night, " + label + " a silent vigil at the camp entrance until dawn.")
    )
    from .life_events import brook_record_life

    clan = groups(game.clan)[row["group"]]
    name = (
        game.clan.displayname
        if row["group"] == FOUNDING_GROUP
        else str(clan.name).removesuffix("Clan")
    )
    brook_record_life(
        [cat],
        game.clan.age,
        name + "Clan",
        "Warrior vigil",
        text,
        dict(
            ww_tick=tick(game),
            clan_group=row["group"],
            appointed_tick=row["appointed_tick"],
        ),
        key=f"warrior-vigil|{cat.ID}|{row['appointed_tick']}",
    )
    if cat is not game.clan.your_cat:
        cat.history.beginning["ww_first_watch_due"] = tick(game) + 1
    row.update(state="completed", completed_tick=tick(game), text=text)
    store(cat, game, row)
    return text


def published(event, cat, game):
    row = read(cat, game)
    if row is None or row["state"] != "awaiting_ceremony":
        return event
    row.update(state="pending", ceremony_tick=tick(game))
    event._ww_before_vigil = len(event.text)
    if available(cat, game, row["group"]):
        event.text += "\n\n" + complete(cat, game, row)
    else:
        event.text += (
            "\n\nYour warrior vigil will wait until you can safely guard camp."
            if cat is game.clan.your_cat
            else "\n\n"
            + escape(str(cat.name))
            + "'s warrior vigil will wait until they can safely guard camp."
        )
        row["postponed"] = True
        store(cat, game, row)
    return event


def after_turn(owner, game, factory):
    from .warrior_code import camp_life
    camp_life(owner, game, factory)

    for identifier in pending(game):
        cat = owner.all_cats.get(identifier)
        if cat is None:
            queued = pending(game)
            queued.remove(identifier)
            game.clan._ww_journal.extra[KEY] = queued
            continue
        row = read(cat, game)
        require(row is not None and row["state"] in ("awaiting_ceremony", "pending"))
        if not member(cat, row["group"]):
            row.update(
                state="interrupted",
                reason="No longer alive in the Clan that appointed them.",
            )
            store(cat, game, row)
            continue

        if cat is game.clan.your_cat and row["state"] == "awaiting_ceremony":
            continue
        if not available(cat, game, row["group"]):
            row.update(state="pending", postponed=True)
            store(cat, game, row)
            continue
        text = complete(cat, game, row)
        if current_group(game.clan.your_cat, game.clan) == row["group"]:
            game.cur_events_list.append(factory(text, ["ceremony"], [cat.ID]))

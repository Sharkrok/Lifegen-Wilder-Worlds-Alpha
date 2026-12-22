"""Prey that actually moved during a skip, in thousandths of a piece."""

from contextvars import ContextVar
from copy import deepcopy
from functools import wraps

KEY = "ww_prey_balance"
FIELD = "_ww_prey_balance"
COLUMNS = ("caught", "received", "eaten", "spoiled", "removed")
_CURRENT = ContextVar("prey_week", default=None)
_HUNT = ContextVar("prey_hunt", default=False)


def usable_portion(nutrition, allowed, required, manual):
    # Automatic feeding also pays this week's hunger. Manual feeding only
    # restores missing nutrition. Anything beyond that would be thrown away.
    room = max(0, nutrition.max_score - nutrition.current_score)
    return min(allowed, room if manual else room + required)


def units(value):
    return round(value * 1000)


def amount(value):
    return f"{value / 1000:.3f}".rstrip("0").rstrip(".")


def valid(data):
    from .hunting_log import valid_store

    if not (
        isinstance(data, dict) and set(data) == {"schema", "player", "store", "start", "weeks"}
        and type(data["schema"]) is int and data["schema"] == 1
        and isinstance(data["player"], str) and data["player"] and valid_store(data["store"])
        and type(data["start"]) is int and data["start"] >= 0
        and isinstance(data["weeks"], list) and 1 <= len(data["weeks"]) <= 4
    ):
        return False
    for row in data["weeks"]:
        if not (
            isinstance(row, dict) and set(row) == {"opening", "closing", "other", *COLUMNS}
            and all(type(v) is int and abs(v) < 10**15 for v in row.values())
            and all(v >= 0 for k, v in row.items() if k != "other")
            and row["closing"] == row["opening"] + net(row)
        ):
            return False
    return True


def net(row):
    return (row["caught"] + row["received"] + row.get("other", 0)
            - row["eaten"] - row["spoiled"] - row["removed"])


def restore(clan, data):
    # Keep unfamiliar formats intact across load and save.
    if KEY in data:
        setattr(clan, FIELD, deepcopy(data[KEY]))
    elif hasattr(clan, FIELD):
        delattr(clan, FIELD)


def save(clan, data):
    if hasattr(clan, FIELD):
        data[KEY] = deepcopy(getattr(clan, FIELD))


def record_week(native):
    @wraps(native)
    def advance(game, *args, **kwargs):
        from .hunting_log import key, valid_store

        clan = game.clan
        pile = getattr(clan, "freshkill_pile", None)
        if (pile is None or clan.game_mode not in ("expanded", "cruel season")
                or clan.your_cat is None
                or hasattr(clan, FIELD) and not valid(getattr(clan, FIELD))):
            return native(game, *args, **kwargs)
        store = key(game)
        # Reading an unvisited store through active_pile can initialize it.
        stock = pile.pile.get(store)
        if stock is None or not valid_store(store):
            return native(game, *args, **kwargs)
        row = dict.fromkeys(COLUMNS, 0)
        row["opening"] = units(sum(stock.values()))
        token = _CURRENT.set((game, pile, store, str(clan.your_cat.ID), row))
        try:
            return native(game, *args, **kwargs)
        finally:
            _CURRENT.reset(token)
    return advance


def active(pile):
    state = _CURRENT.get()
    if state and state[1] is pile and state[2] == pile.active_pile_key:
        return state
    return None


def hunting(native):
    @wraps(native)
    def hunt(*args, **kwargs):
        token = _HUNT.set(True)
        try:
            return native(*args, **kwargs)
        finally:
            _HUNT.reset(token)
    return hunt


def movement(native):
    @wraps(native)
    def update(pile, *args, **kwargs):
        state = active(pile)
        if not state:
            return native(pile, *args, **kwargs)
        game, _, _, _, row = state
        before = units(sum(pile.active_pile.values()))
        result = native(pile, *args, **kwargs)
        delta = units(sum(pile.active_pile.values())) - before
        if delta < 0:
            row["removed"] -= delta
        elif _HUNT.get() or getattr(game, "_ww_weekly_auto_hunting", False):
            row["caught"] += delta
        else:
            row["received"] += delta
        return result
    return update


class Detail(str):
    """A native food note already included in the displayed balance."""


def note(game, category, quantity, text):
    state = active(game.clan.freshkill_pile)
    if state and state[0] is game:
        if category:
            stock = sum(state[1].active_pile.values())
            state[-1][category] += units(stock + quantity) - units(stock)
        text = Detail(text)
    game.freshkill_event_list.append(text)


def finish(game, tick):
    from .hunting_log import key

    state = _CURRENT.get()
    if not state or state[0] is not game:
        return
    _, pile, store, player, row = state
    clan = game.clan
    if (pile is not clan.freshkill_pile or store != key(game) or store not in pile.pile
            or player != str(getattr(clan.your_cat, "ID", None))):
        return
    row["closing"] = units(sum(pile.pile[store].values()))
    # Direct stock transfers and changes outside the feeding system stay
    # separate from meals. Never alter inventory to balance the report.
    row["other"] = row["closing"] - row["opening"] - net(row)
    report = dict(schema=1, player=player, store=store, start=tick - 1, weeks=[row])
    ref = getattr(clan, "_ww_moon_view", None)
    run = ref() if ref else None
    previous = getattr(clan, FIELD, None)
    if (run and run.clan is clan and run.player is clan.your_cat
            and run.start + len(run.weeks) == tick - 1 and valid(previous)
            and previous["player"] == player and previous["store"] == store
            and previous["start"] >= run.start
            and previous["start"] + len(previous["weeks"]) == tick - 1):
        report["start"] = previous["start"]
        report["weeks"] = previous["weeks"] + [row]
    if valid(report):
        setattr(clan, FIELD, report)


def summary(game):
    from .hunting_log import clock, key

    report = getattr(game.clan, FIELD, None)
    if (not valid(report) or report["store"] != key(game)
            or report["player"] != str(getattr(game.clan.your_cat, "ID", None))
            or report["start"] + len(report["weeks"]) != clock(game)):
        return []
    weeks = report["weeks"]
    count = len(weeks)
    period = "Last week" if count == 1 else "Last moon (4 weeks)" if count == 4 else f"Last {count} weeks"
    totals = {k: sum(r[k] for r in weeks) for k in (*COLUMNS, "other")}
    between = sum(b["opening"] - a["closing"] for a, b in zip(weeks, weeks[1:]))
    opening, closing = weeks[0]["opening"], weeks[-1]["closing"]
    text = [f"<b>{period} · Prey in pieces</b>", f"Started with {amount(opening)}"]
    for label, value in (
        ("Caught", totals["caught"]), ("Other additions", totals["received"]),
        ("Eaten", -totals["eaten"]), ("Spoiled", -totals["spoiled"]),
        ("Removed", -totals["removed"]), ("Other changes", totals["other"]),
        ("Between weeks", between),
    ):
        if value or label in ("Caught", "Eaten"):
            sign = "+" if value > 0 else ""
            text.append(f"{label}  {sign}{amount(value)}")
    text.append(f"<b>Left after the skip  {amount(closing)}</b>")
    now = units(sum(game.clan.freshkill_pile.active_pile.values()))
    if closing != now:
        text.append(f"Now in the pile  {amount(now)}")
    stock = game.clan.freshkill_pile.active_pile
    due = units(stock.get("expires_in_1", 0))
    if due:
        text.append(f"Due to spoil next moon  {amount(due)}")
    needed = getattr(game.clan.freshkill_pile, "needed_prey", 0)
    if isinstance(needed, (int, float)) and needed > 0:
        text.append(f"Estimated food need for a week  {amount(units(needed / 4))}")
    if count > 1:
        text.append("")
        for index, row in enumerate(weeks, 1):
            line = (f"<b>Week {index}</b>   Caught {amount(row['caught'])}   "
                    f"Ate {amount(row['eaten'])}   Left {amount(row['closing'])}")
            if row["spoiled"]:
                line += f"   Spoiled {amount(row['spoiled'])}"
            text.append(line)
    return ["<br>".join(text)]

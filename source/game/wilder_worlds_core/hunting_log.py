from copy import deepcopy
from functools import wraps
from html import escape
from html.parser import HTMLParser
import json
from math import isfinite

from integration.quarter_moon.clock import Calendar
from . import prey_balance

KEY = "ww_hunting_log"
FIELD = "_ww_hunting_log"
RECEIPT = "_ww_hunting_deposit"
RECENT_WEEKS = 16
MAX_PER_STORE = 24

PREFIX = "ww_residence_v1:"
JOURNEY_PREFIX = "ww_journey_v1:"


def key(game):

    pile = getattr(getattr(game, "clan", None), "freshkill_pile", None)
    return pile.active_pile_key if pile is not None else "player_clan"


def clock(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def valid_store(value):
    if value in ("player_clan", "mc_outside_group"):
        return True
    if not isinstance(value, str):
        return False
    prefix = next((p for p in (PREFIX, JOURNEY_PREFIX) if value.startswith(p)), None)
    if prefix is None:
        return False
    try:
        parts = json.loads(value[len(prefix) :])
    except ValueError:
        return False
    if (
        not isinstance(parts, list)
        or len(parts) != 2
        or prefix + json.dumps(parts, separators=(",", ":")) != value
    ):
        return False
    if prefix == JOURNEY_PREFIX:
        return all(isinstance(part, str) and part for part in parts)
    group, player = parts
    return (
        (isinstance(group, str) and bool(group) and player is None)
        or group is None
        and isinstance(player, str)
        and bool(player)
    )


def validate(value, now=None):
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "sequence", "records"}
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or type(value["sequence"]) is not int
        or value["sequence"] < 0
        or not isinstance(value["records"], list)
    ):
        raise ValueError("The saved hunting log needs review")
    previous = 0
    counts = {}
    for row in value["records"]:
        if (
            not isinstance(row, dict)
            or set(row)
            != {
                "id",
                "tick",
                "store",
                "event",
                "cats",
                "names",
                "amount",
                "success",
                "report",
            }
            or type(row["id"]) is not int
            or not previous < row["id"] <= value["sequence"]
            or type(row["tick"]) is not int
            or row["tick"] < 0
            or now is not None
            and row["tick"] > now
            or not valid_store(row["store"])
            or not isinstance(row["event"], str)
            or not row["event"]
            or not isinstance(row["cats"], list)
            or not 1 <= len(row["cats"]) <= 6
            or any(not isinstance(i, str) or not i for i in row["cats"])
            or len(row["cats"]) != len(set(row["cats"]))
            or not isinstance(row["names"], list)
            or len(row["names"]) != len(row["cats"])
            or any(not isinstance(name, str) or not name for name in row["names"])
            or type(row["amount"]) not in (int, float)
            or not isfinite(row["amount"])
            or row["amount"] <= 0
            or type(row["success"]) is not bool
            or not isinstance(row["report"], str)
            or not row["report"].strip()
        ):
            raise ValueError("A saved patrol catch needs review")
        previous = row["id"]
        counts[row["store"]] = counts.get(row["store"], 0) + 1
        if counts[row["store"]] > MAX_PER_STORE:
            raise ValueError("The recent patrol catch limit needs review")
    return value


def read(clan, now=None):
    value = getattr(clan, FIELD, None)
    return deepcopy(
        validate(
            value if value is not None else dict(schema=1, sequence=0, records=[]), now
        )
    )


def save(clan, data):
    prey_balance.save(clan, data)
    if hasattr(clan, FIELD):
        data[KEY] = read(clan)


def restore(clan, data):
    prey_balance.restore(clan, data)
    if KEY in data:
        setattr(clan, FIELD, deepcopy(validate(data[KEY])))
    elif hasattr(clan, FIELD):
        delattr(clan, FIELD)


def plain_report(value):
    class Text(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.parts = []

        def handle_data(self, data):
            self.parts.append(data)

        def handle_starttag(self, tag, attrs):
            if tag in ("br", "p", "div"):
                self.parts.append("\n")

        def handle_endtag(self, tag):
            if tag in ("p", "div"):
                self.parts.append("\n")

    parser = Text()
    parser.feed(value)
    parser.close()
    return "".join(parser.parts).strip()


def changed():
    from scripts.game_structure.game.switches import Switch, switch_set_value

    switch_set_value(Switch.saved_clan, False)


def publish(game, receipt, narrative):

    now = clock(game)
    value = read(game.clan, now)
    for deposit in receipt["deposits"]:
        value["sequence"] += 1
        value["records"].append(
            dict(
                id=value["sequence"],
                tick=receipt["tick"],
                store=deposit["store"],
                amount=deposit["amount"],
                event=receipt["event"],
                cats=list(receipt["cats"]),
                names=list(receipt["names"]),
                success=receipt["success"],
                report=plain_report(narrative) or "The patrol brought prey back.",
            )
        )
    counts = {}
    kept = []
    for row in reversed(value["records"]):
        count = counts.get(row["store"], 0)
        if row["tick"] >= now - RECENT_WEEKS and count < MAX_PER_STORE:
            kept.append(row)
            counts[row["store"]] = count + 1
    value["records"] = list(reversed(kept))
    validate(value, now)
    if receipt["deposits"]:
        changed()
        setattr(game.clan, FIELD, value)


def formatted_names(names):
    names = [escape(name) for name in names]
    return (
        names[0]
        if len(names) == 1
        else ", ".join(names[:-1])
        + (" and " if len(names) == 2 else ", and ")
        + names[-1]
    )


def week_notes(game, notes, *, summarized=False):
    def details(entries):
        return [line for line in entries if not summarized or not isinstance(line, prey_balance.Detail)]

    view = getattr(game.clan, "_ww_moon_view", None)
    run = view() if view else None
    if run is None or not run.current(game) or not run.food_notes:
        return details(notes)

    store = key(game)
    sections = []
    for week, (origin, entries) in run.food_notes.items():
        if origin != store:
            continue
        if week == len(run.weeks):
            entries = notes
        entries = details(entries)
        if entries:
            sections.append(f"<b>Week {week}</b><br>" + "<br>".join(entries))
    return sections


def spoilage_warning(game):
    pile = getattr(game.clan, "freshkill_pile", None)
    if pile is None or getattr(game.clan, "game_mode", None) not in ("expanded", "cruel season"):
        return []
    store = getattr(pile, "pile", {}).get(key(game), {})
    oldest = prey_balance.units(store.get("expires_in_1", 0))
    if oldest <= 0:
        return []
    pieces = "1 piece" if oldest == 1000 else f"{prey_balance.amount(oldest)} pieces"
    return [f"<b>Use first</b><br>{pieces} of prey will spoil at the next change of moon if left uneaten."]


def lines(game, notes):
    now = clock(game)
    rows = [
        row
        for row in read(game.clan, now)["records"]
        if row["store"] == key(game) and now - row["tick"] <= RECENT_WEEKS
    ]
    result = []
    for row in reversed(rows):
        age = now - row["tick"]
        when = (
            "This week" if age == 0 else "Last week" if age == 1 else f"{age} weeks ago"
        )
        amount = f"{row['amount']:.6f}".rstrip("0").rstrip(".")
        pieces = "piece" if row["amount"] == 1 else "pieces"
        result.append(
            f"<b>{when} — {formatted_names(row['names'])}</b><br>"
            f"Prey added: {amount} {pieces}.<br>"
            + escape(row["report"]).replace("\n", "<br>")
        )

    balance = prey_balance.summary(game)
    previous = getattr(game.clan, prey_balance.FIELD, None)
    if prey_balance.valid(previous) and not balance:
        # Native notes have no store or reader of their own. Do not show
        # them to a different cat or carry them to another camp.
        notes = []
    else:
        notes = week_notes(game, notes, summarized=bool(balance))
    if result and notes:
        result.append("<b>Other food notes</b>")
    return spoilage_warning(game) + balance + result + notes


def stamp(outcome, patrol, game, owner):
    cats = tuple(patrol.patrol_cats)
    if (
        not 1 <= len(cats) <= 6
        or len({cat.ID for cat in cats}) != len(cats)
        or any(owner.all_cats.get(cat.ID) is not cat for cat in cats)
    ):
        raise ValueError("The hunting patrol participants changed")
    return (
        id(game.clan),
        clock(game),
        id(outcome),
        id(patrol.patrol_event),
        tuple(id(cat) for cat in cats),
    )


def install(outcomes, game, owner, *, enabled=True):
    if outcomes.__dict__.get("_ww_hunting_log_installed", False):
        return
    native, native_prey = outcomes.execute_outcome, outcomes._handle_prey

    @prey_balance.hunting
    @wraps(native_prey)
    def prey(self, patrol):
        if not enabled or getattr(game.clan, "game_mode", None) == "classic":
            return native_prey(self, patrol)
        receipt = getattr(patrol, RECEIPT, None)
        pile = game.clan.freshkill_pile
        store = key(game)
        before = pile.active_pile["expires_in_4"] if pile is not None else None
        result = native_prey(self, patrol)
        if receipt is not None and before is not None:
            if store != key(game):
                raise ValueError("The prey store changed during the hunting deposit")
            amount = pile.active_pile["expires_in_4"] - before
            if amount > 0:
                receipt["deposits"].append(dict(store=store, amount=amount))
        return result

    @wraps(native)
    def execute(self, patrol, chosen_lifegen_cats=()):
        if (
            not enabled
            or not self.prey
            or getattr(game.clan, "game_mode", None) == "classic"
        ):
            return native(self, patrol, chosen_lifegen_cats=chosen_lifegen_cats)
        current = stamp(self, patrol, game, owner)
        receipt = getattr(patrol, RECEIPT, None)
        if receipt is not None:
            if receipt["context"] != current or receipt["cast"] != tuple(
                chosen_lifegen_cats
            ):
                raise ValueError(
                    "The recorded hunting outcome changed; reload the last save"
                )
            if receipt["stage"] not in ("pending", "done"):
                raise ValueError(
                    "The native hunting outcome was interrupted; reload the last save"
                )
            if receipt["stage"] == "done":
                return receipt["result"]
        else:
            read(game.clan, clock(game))
            cats = tuple(patrol.patrol_cats)
            receipt = dict(
                context=current,
                cast=tuple(chosen_lifegen_cats),
                stage="executing",
                tick=clock(game),
                event=patrol.patrol_event.patrol_id,
                cats=[cat.ID for cat in cats],
                names=[str(cat.name) for cat in cats],
                success=bool(self.success),
                deposits=[],
            )
            setattr(patrol, RECEIPT, receipt)
            try:
                result = native(self, patrol, chosen_lifegen_cats=chosen_lifegen_cats)
                if (
                    not isinstance(result, tuple)
                    or len(result) != 4
                    or not isinstance(result[0], str)
                ):
                    raise ValueError("The hunting outcome needs review")
                receipt.update(stage="pending", result=result)
            except BaseException:
                receipt["stage"] = "failed"
                raise
        publish(game, receipt, receipt["result"][0])
        receipt["stage"] = "done"
        return receipt["result"]

    outcomes._handle_prey = prey
    outcomes.execute_outcome = execute
    outcomes._ww_hunting_log_installed = True

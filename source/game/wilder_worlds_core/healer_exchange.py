"""A medicine-den exchange uses the two Clans' real stores and the current moon."""

from collections import Counter
from html import escape

from . import clan_wars, foreign_herb_aid as aid
from .clan_relations import groups
from .hearing_jurisdiction import current_group, member, shunned
from .services import history_beginning, optional_callback, rank

RECEIPT = "ww_healer_exchange"


def training(owner, game):
    from integration.quarter_moon import apprenticeship

    cat = game.clan.your_cat
    guide = ("Medicine cats can approach kits at four or five moons, before the final week of kit life. "
             "One suitable talent is enough. Healing, gardening, StarClan affinity, omen sense, dreams, "
             "clairvoyance, prophecy and ghost sense can all help.")
    if rank(cat) != "kitten":
        return guide
    if not apprenticeship.aptitude(cat, "medicine"):
        return guide + " You haven’t discovered a matching talent yet."
    teachers = apprenticeship.teachers(cat, "medicine", owner.all_cats, game=game)
    if not teachers:
        return guide + " You have the aptitude, but no qualified teacher is free right now."
    return guide + f" You have a suitable talent. {teachers[0].name} currently has room to train a pupil."


def reserves(owner, group):
    from scripts.cat.constants import ILLNESSES, INJURIES
    from .medicine_recipes import RECIPES

    needed = Counter()
    for cat in owner.all_cats.values():
        if not member(cat, group) or cat.status.is_lost(group) or cat.status.is_exiled(group):
            continue
        for records, catalogue in ((cat.illnesses, ILLNESSES), (cat.injuries, INJURIES)):
            for condition in records:
                herbs = set(RECIPES.get(condition, {}).get("ingredients", ()))
                levels = catalogue.get(condition, {}).get("herbs") or {}
                lists = levels.values() if isinstance(levels, dict) else [levels]
                for level in lists:
                    if isinstance(level, (list, tuple)):
                        herbs.update(item for item in level if isinstance(item, str))
                needed.update(herbs)
    return needed


def surplus(stock, need, other, theirs):
    # Set aside one extra bundle for emergencies. Offer only what helps the other den.
    options = []
    for herb in stock["storage"].keys() | stock["collected"].keys():
        count = aid.total(stock, herb)
        spare = count - need.get(herb, 0) - 1
        gap = theirs.get(herb, 0) + 1 - aid.total(other, herb)
        if spare > 0 and gap > 0 and herb != "yew_berries":
            options.append((-gap, -spare, herb, count))
    if options:
        gap, spare, herb, count = min(options)
        return herb, count, -spare, min(-gap, -spare, 2)


def offers(owner, game):
    world = game.clan
    actor = world.your_cat
    home = current_group(actor, world)
    moon = world.age
    if not home or rank(actor) != "medicine cat":
        return [], "A full medicine cat can arrange one exchange per moon."
    if getattr(game, "_ww_weekly_turn_processing", False):
        return [], "Wait until the week has finished."
    history = getattr(getattr(actor, "history", None), "beginning", None)
    if history is not None and not isinstance(history, dict):
        return [], "The medicine cat’s history needs review."
    record = (history or {}).get(RECEIPT)
    if record is not None:
        if not isinstance(record, dict) or type(record.get("moon")) is not int:
            return [], "The last exchange record needs review."
        if record["moon"] >= moon:
            return [], "You have finished this moon’s exchange. " + str(record.get("report", ""))
    away = optional_callback(game, "native.camp.away_on_journey")
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    duty_key = "the-warriors-path.duty-active"
    duty = runtime.get(duty_key) if duty_key in getattr(runtime, "capabilities", ()) else None

    def ready(cat, group):
        return (member(cat, group) and rank(cat) == "medicine cat" and cat.in_camp
                and not cat.status.is_lost(group) and not cat.status.is_exiled(group)
                and not shunned(cat, group) and not cat.not_working()
                and not (away and away(cat)) and not (duty and duty(cat, game)))

    if not ready(actor, home):
        return [], "Return to the den when you’re free to arrange an exchange."
    supply = world.herb_supply
    local = aid.stock(supply, home)
    needs = reserves(owner, home)
    rows = []
    for group, clan in groups(world).items():
        if group == home:
            continue
        delegate = next((cat for cat in owner.all_cats.values() if ready(cat, group)), None)
        if not delegate:
            continue
        stock = aid.stock(supply, group)
        theirs = reserves(owner, group)
        give = surplus(local, needs, stock, theirs)
        receive = surplus(stock, theirs, local, needs)
        war = clan_wars.at_war_with(world, home, group)
        if not give or (war and not receive):
            continue
        rows.append(dict(home=home, group=group, moon=moon, actor=actor.ID, contact=delegate.ID,
                         name=str(delegate.name), clan=str(clan.name), give=give, receive=receive, war=war))
    return rows, ("Each den keeps supplies for its patients and one extra bundle. "
                  "Wartime representatives will only accept a swap." if rows else
                  "No healer needs a supply you can spare right now. Check again later this moon.")


def commit(owner, game, row, choice):
    if row not in offers(owner, game)[0]:
        raise ValueError("The offer has changed. Review the current supplies before agreeing.")
    if choice == "pass":
        return "You leave the offer open for later this moon."
    if choice not in ("swap", "gift", "part") or row["war"] and choice != "swap":
        raise ValueError("That agreement is unavailable.")
    supply = game.clan.herb_supply
    pair = [row["home"], row["group"]]
    before = [aid.stock(supply, group) for group in pair]
    herb, _, _, amount = row["give"]
    if choice == "part":
        if amount < 2:
            raise ValueError("There is only one bundle to offer.")
        amount = 1
    ours, theirs = aid.handoff(*before, herb, amount)
    report = f"You gave {row['name']} {amount} {herb.replace('_', ' ')}"
    if choice == "swap":
        if not row["receive"]:
            raise ValueError("They have nothing to spare in return.")
        item, _, _, count = row["receive"]
        theirs, ours = aid.handoff(theirs, ours, item, count)
        report += f" and received {count} {item.replace('_', ' ')}"
    report += "."
    history = history_beginning(game.clan.your_cat)
    if not isinstance(history, dict):
        raise ValueError("The medicine cat’s history needs review.")
    aid.transfer(supply, pair, before, [ours, theirs])
    history[RECEIPT] = dict(moon=row["moon"], contact=row["contact"], report=report, choice=choice,
                            given=herb, received=row["receive"][0] if choice == "swap" else None)
    return report


def draw(view, focus):
    from . import feature_ui as ui

    info = "<b>Becoming a medicine apprentice</b><br>" + escape(training(view.owner, view.game))
    try:
        rows, notice = offers(view.owner, view.game)
    except ValueError as error:
        rows, notice = [], str(error)
    view.exchange_rows = rows
    info += "<br><br><b>Monthly herb exchange</b><br>" + escape(notice)
    if rows:
        index = getattr(view, "exchange_index", 0) % len(rows)
        view.exchange_index = index
        row = rows[index]
        herb, count, spare, amount = row["give"]
        info += (f"<br><br><b>{escape(row['name'])} of {escape(row['clan'])}Clan</b> · {index + 1} of {len(rows)}"
                 f"<br>{herb.replace('_', ' ').capitalize()} · Have {count} · Keep {count - spare} · Can spare {spare}"
                 f"<br>Requested amount · {amount}")
        if row["receive"]:
            item, _, _, offered = row["receive"]
            info += f"<br>Offered in return · {offered} {item.replace('_', ' ')}"
        player = view.game.clan.your_cat
        contact = view.owner.all_cats[row["contact"]]
        last = (player.history.beginning or {}).get(RECEIPT, {})
        if row["war"]:
            request = "“Our Clans may be fighting, but our patients still need us.”"
        elif last.get("contact") == contact.ID:
            request = "“I hoped it would be you. You helped me once before.”"
        elif getattr(contact.relationships.get(player.ID), "trust", 0) < 0:
            request = "“I’d rather keep the state of my den between us. Can you spare any?”"
        else:
            request = ("“I’ve counted twice. We’re going to run short.”",
                       "“I wouldn’t ask if we could manage until the next patrol.”",
                       "“We’ve already searched our usual places. How are your stores?”")[row["moon"] % 3]
        info += "<br>" + request
        view.control((20, 484, 180, 34), "Next healer", ("next_healer",), len(rows) > 1)
        for n, (key, label, allowed) in enumerate((
            ("swap", "Swap", bool(row["receive"])), ("gift", "Give", not row["war"]),
            ("part", "Give one", not row["war"] and amount > 1), ("pass", "Wait", True)
        )):
            view.control((20 + n * 165, 534, 155, 34), label, ("exchange", key), allowed)
    if view.feedback and view.feedback not in notice:
        info = escape(view.feedback) + "<br><br>" + info
    view.body = view.text((24, 101, 652, 366), info)
    view.control((20, 594, 170, 32), "Close", ("close",))
    ui.focus(view.actions, focus, fallback=("close",))

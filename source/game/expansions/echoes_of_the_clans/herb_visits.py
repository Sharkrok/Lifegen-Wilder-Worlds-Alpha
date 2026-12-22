"""The two cats who exchanged herbs can catch up at their next Gathering."""

from wilder_worlds_core import clan_wars, foreign_herb_aid as aid
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import history_beginning, rank
from wilder_worlds_core.social_news import MAX_NEWS_AGE, history, seal
from .selection import tick

KEY = "ww_herb_visits"


def _recent(cat, week):
    book = history(cat)
    if book is None:
        return {}
    answered = book.get(KEY, {})
    events = book.get("brook_life_events", [])
    if not isinstance(events, list) or not isinstance(answered, dict) or any(
        not isinstance(k, str) or type(v) is not int or not 0 <= v <= week
        for k, v in answered.items()
    ):
        return {}
    result = {}
    for row in reversed(events):
        details = row.get("details") if isinstance(row, dict) else None
        if not isinstance(details, dict) or details.get("completed") is not True:
            continue
        receipt = details.get("herb_handoff_receipt")
        when = details.get("ww_tick")
        if (
            isinstance(receipt, str) and receipt.startswith("herb_handoff|")
            and receipt not in answered
            and type(when) is int and 0 < week - when <= MAX_NEWS_AGE
            and type(details.get("amount")) is int and details["amount"] > 0
            and isinstance(details.get("herb"), str)
        ):
            result[receipt] = details
    return result


def _present(owner, game, first, second):
    from .attendance import available

    # A planned herb outing reserves a cat for work, but it doesn't mean
    # they've left the Gathering. An actual departure still takes priority.
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path.active-outside"
    outside = None
    if key in getattr(runtime, "capabilities", ()):
        outside = runtime.get(key)(game)
    for cat in (first, second):
        if owner.all_cats.get(cat.ID) is not cat or not available(cat, game.clan.age):
            return False
        if outside is not None and cat.ID in outside:
            return False
        for name, check in getattr(game, "_ww_optional_callbacks", {}).items():
            if name == "native.camp.absence.weekly_activities" and outside is not None:
                continue
            if name == "native.camp.away_on_journey" or name.startswith("native.camp.absence."):
                if check(cat):
                    return False
    return True


def _visit(owner, game, first, second):
    world = game.clan
    if first is not world.your_cat or getattr(game, "_ww_weekly_turn_processing", False):
        return None
    week = tick(game)
    mine = _recent(first, week)
    if not mine:
        return None
    theirs = _recent(second, week)
    home, away = (current_group(cat, world) for cat in (first, second))
    if not home or not away or home == away:
        return None
    for receipt, row in sorted(mine.items(), key=lambda item: -item[1]["ww_tick"]):
        if theirs.get(receipt) != row:
            continue
        giving = row.get("donor_id") == first.ID
        donor, recipient = (first, second) if giving else (second, first)
        groups = [home, away] if giving else [away, home]
        if (
            row.get("event") not in aid.INCOMING | aid.OUTGOING
            or row.get("donor_id") != donor.ID or row.get("recipient_id") != recipient.ID
            or [row.get("donor_group"), row.get("recipient_group")] != groups
            or row["herb"] not in world.herb_supply.herb
        ):
            continue
        if not _present(owner, game, first, second):
            return None
        herb = row["herb"]
        stocks = [aid.stock(world.herb_supply, group) for group in groups]
        short = aid.total(stocks[1], herb) <= aid.request_thresholds(owner, groups[1])["adequate"]
        from dialogue.voices import disposition

        guarded = disposition(second, first) in ("guarded", "hostile")
        amount = 0
        if (giving and not guarded and rank(first) in ("leader", "deputy", "medicine cat")
                and not clan_wars.at_war_with(world, home, away)):
            reserve = aid.request_thresholds(owner, home)["adequate"]
            if any(getattr(cat, "illnesses", None) and str(cat.status.group_ID) == home
                   for cat in owner.all_cats.values()):
                reserve += len({row["cat"] for row in aid.request_patients(owner, home, herb)})
            amount = max(0, min(row["amount"], aid.total(stocks[0], herb) - reserve))
        return dict(receipt=receipt, groups=groups, herb=herb, week=week, giving=giving,
                    short=short, guarded=guarded, amount=amount, original=row["amount"])
    return None


def options(owner, game, first, second):
    offer = _visit(owner, game, first, second)
    if not offer:
        return {}
    herb = offer["herb"].replace("_", " ")
    reference = seal(offer)
    if not offer["giving"]:
        return {"herbs.thanks." + reference: f"Thank them for the {herb}"}
    choices = {"herbs.ask." + reference: f"Ask about the {herb}"}
    amount = offer["amount"]
    if amount:
        choices["herbs.give." + reference] = f"Share more {herb} ({amount})"
        if amount > 1:
            choices["herbs.part." + reference] = f"Offer a smaller bundle ({amount // 2})"
        choices["herbs.keep." + reference] = "Keep the rest for your Clan"
    return choices


def exchange(owner, game, first, second, topic):
    offer = _visit(owner, game, first, second)
    _, choice, reference = topic.split(".")
    if not offer or seal(offer) != reference:
        raise ValueError("The herb stores have changed. Check with your Clan again.")
    herb = offer["herb"]
    label = herb.replace("_", " ")
    amount = offer["amount"]
    if choice == "ask" and offer["giving"] and offer["guarded"]:
        text = f"You ask {second.name} if the {label} helped."
        answer = "“It helped. If you’re about to ask what’s left in our den, don’t.”"
        changes = {}
    elif choice in ("give", "part") and amount and not offer["short"]:
        text = f"You offer {second.name} some more {label}."
        answer = "“Keep it. We’ve got enough now, and you might need it before we meet again.”"
        changes = {"respect": 1}
    elif (choice == "give" and amount) or (choice == "part" and amount > 1):
        if choice == "part":
            amount //= 2
        supply = game.clan.herb_supply
        groups = offer["groups"]
        before = [aid.stock(supply, group) for group in groups]
        aid.transfer(supply, groups, before, aid.handoff(*before, herb, amount))
        text = f"You pass {second.name} a bundle of {label}."
        game.herb_events_list.append(f"{text} (-{amount})")
        answer = ("“Even a little helps. Thank you for remembering.”"
                  if amount < offer["original"] else "“You brought more? Here, tuck it in this leaf.”")
        changes = {"trust": 3, "like": 2}
    elif choice == "keep" and amount:
        text = f"You tell {second.name} you need the rest of the {label} at home."
        answer = "“Of course. You’ve already shared what you could.”"
        changes = {"respect": 1}
    elif choice == "thanks" and not offer["giving"]:
        text = f"You thank {second.name} for the {label}."
        answer = ("“You’re welcome. I hope it’ll see you through.”"
                  if offer["short"] else "“I’m glad we had some to spare.”")
        changes = {"trust": 2, "like": 2}
    elif choice == "ask" and offer["giving"]:
        text = f"You ask {second.name} if the {label} helped."
        answer = ("“It did. We’re running low again, though.”"
                  if offer["short"] else "“It did. We’ve got enough to last a while now.”")
        changes = {"trust": 2}
    else:
        raise ValueError("This herb exchange is no longer available.")
    for cat in (first, second):
        book = history_beginning(cat)
        book[KEY] = {key: when for key, when in book.get(KEY, {}).items()
                     if offer["week"] - when <= MAX_NEWS_AGE}
        book[KEY][offer["receipt"]] = offer["week"]
    return changes, f"{text} {answer}"

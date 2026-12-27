"""Food customs operate on a single residence while its own pile is active."""

from html import escape
from random import Random

from wilder_worlds_core.warrior_code import keeps
from wilder_worlds_core.warrior_vigils import tick


def relies_on_others(cat, carers):
    return cat.ID in carers or cat.moons < 6 or str(cat.status.rank) in ("elder", "queen")


def dependent(cat, carers):
    return relies_on_others(cat, carers) or cat.is_ill() or cat.is_injured()


def competing_shares(pile, residents, game, nursing, carers):
    """On short weeks, cats bringing in prey eat first unless someone is desperate."""
    if not getattr(game, "_ww_weekly_resource_feeding", False):
        return
    stock = pile.total_amount
    if not stock or stock >= pile.amount_food_needed() / 4:
        return
    queue = [c for c in residents if not c.status.is_outsider and c.ID not in nursing]
    if not queue:
        return
    world = game.clan
    rng = Random(f"meal|{world.name}|{queue[0].status.group_ID}|{tick(game)}")
    guard_kits = keeps(world, "kits")

    def priority(cat):
        hunger = pile.nutrition_info[cat.ID].percentage
        if not relies_on_others(cat, carers):
            hunter = str(cat.status.rank) in ("apprentice", "warrior", "deputy", "leader")
            hunger -= 54 if hunter else 40
            if cat.is_injured() or cat.is_ill():
                hunger += 12
        elif guard_kits and (cat.moons < 6 or cat.ID in carers):
            hunger -= 22
        return hunger + rng.uniform(-14, 14)

    # A full meal always comes out of the real pile. Hungry cats work their
    # way forward next time, and a nursing litter still eats through its carer.
    pile._feed_group(sorted(queue, key=priority))


def before_meal(game, residents, visible):
    """Make waste and scavenging visible in the same ledger as hunting."""
    world = game.clan
    pile = world.freshkill_pile
    if (not residents or residents[0].status.is_outsider or pile is None
            or not getattr(game, "_ww_weekly_turn_processing", False)
            or getattr(world, "game_mode", None) not in ("expanded", "cruel season")):
        return
    weekly = getattr(pile, "needed_prey", 0) / 4
    if weekly <= 0:
        return
    now = tick(game)
    rng = Random(f"scraps|{world.name}|{residents[0].status.group_ID}|{now}")
    if not keeps(world, "prey") and pile.total_amount and rng.random() < .55:
        lost = min(pile.total_amount, round(weekly * rng.uniform(.09, .24), 2))
        pile.remove_freshkill(lost)
        pile.update_total_amount()
        if visible:
            game.freshkill_event_list.append(
                f"Half-eaten catches left in the clearing spoiled. The Clan lost {lost:g} prey.")
    if (not keeps(world, "twoleg") and pile.total_amount < weekly and rng.random() < .45
            and any(str(c.status.rank) == "warrior" and not c.not_working() for c in residents)):
        found = min(2, round(weekly * .15, 2))
        pile.add_freshkill(found, apply_outsider_yield=False)
        pile.update_total_amount()
        if visible:
            game.freshkill_event_list.append(
                f"A hungry patrol brought scraps from a Twoleg nest, enough for {found:g} prey.")
    if 0 < pile.total_amount < weekly:
        return {c.ID: pile.nutrition_info[c.ID].percentage for c in residents if c.ID in pile.nutrition_info}


def after_meal(game, residents, before, visible):
    """Someone at the pile remembers who went without this week."""
    if not before:
        return
    world = game.clan
    pile = world.freshkill_pile
    now = tick(game)
    if now % 3:
        return
    protected = keeps(world, "feed")
    served = {cat.ID for cat in pile.already_fed}
    waiting, fed = [], []
    for cat in residents:
        if (cat.ID not in before or cat.ID not in pile.nutrition_info or cat.ID not in served
                or not cat.in_camp or cat is world.your_cat or cat.moons < 3):
            continue
        serving = pile.nutrition_info[cat.ID].percentage
        if serving < before[cat.ID] - .01:
            waiting.append(cat)
        elif serving >= before[cat.ID]:
            fed.append(cat)
    hungry = [c for c in waiting if relies_on_others(c, ()) != protected]
    full = [c for c in fed if relies_on_others(c, ()) == protected]
    if not hungry or not full:
        return
    rng = Random(f"hunger|{world.name}|{residents[0].status.group_ID}|{now}")
    a, b = rng.choice(hungry), rng.choice(full)
    name, other = escape(str(a.name)), escape(str(b.name))
    if protected:
        text = rng.choice((
            f"“Did you get enough?” {name} asks. {other} nods, then notices {name} licking an empty paw.",
            f"By the time {other} finishes eating, there’s almost nothing left. {name} curls up with a rumbling belly.",
            f"“I’ll hunt again at dawn.” {name} tries to smile when {other} offers a picked-clean bone.",
        ))
    elif a.moons < 6:
        text = rng.choice((
            f"“Is there a bit for me?” {name} peers around {other} at the empty patch of earth where the prey should be.",
            f"{name} noses through the feathers under {other}’s paws. “I thought you’d save me a wing.”",
        ))
    else:
        text = rng.choice((
            f"{name} watches {other} wash the last taste of mouse away. “I used to hunt for this Clan, too.”"
            if str(a.status.rank) == "elder" else
            f"“I couldn’t hunt today,” {name} tells {other}. “That doesn’t mean I wasn’t hungry.”",
            f"“I’ll remember who ate first.” {name} turns away as {other} finishes eating.",
            f"{other} tries to make room at the pile. {name} flicks a tail. “What for? There’s nothing left.”",
        ))
    first, second = (b, a) if protected else (a, b)
    link = first.relationships.get(second.ID) or first.create_one_relationship(second)
    link.trust = min(100, max(-100, link.trust + (2 if protected else -4)))
    link.log.append(text)
    if visible:
        from scripts.event_class import Single_Event
        game.cur_events_list.append(Single_Event(text, ["relation", "health"], [a.ID, b.ID]))

"""A leader can give each contested border its own order for the coming moon."""
from functools import wraps

from wilder_worlds_core import clan_focus, clan_relations, clan_wars, mission_heat
from wilder_worlds_core.event_records import clan_announcement, clan_notice
from wilder_worlds_core.hearing_jurisdiction import current_group, official
from wilder_worlds_core.patrol_authority import command
from wilder_worlds_core.services import rank

KEY = "ww_border_orders"
LABELS = {"guard": "Stand guard", "claim": "Press our claim", "talk": "Seek peace"}
BONUS = 5


def name(clan):
    return str(clan.name).removesuffix("Clan") + "Clan"


def _orders(world):
    book = getattr(world, "_ww_journal", None)
    if book is None or getattr(book, "error", "") or not isinstance(book.extra, dict):
        raise ValueError("The Clan's orders are unavailable. Try loading your last save.")
    value = book.extra.get(KEY, {"schema": 1, "orders": []})
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("orders"), list)
    ):
        raise ValueError("The saved border orders need review.")
    seen = set()
    for row in value["orders"]:
        if (
            not isinstance(row, dict)
            or not all(isinstance(row.get(k), str) and row[k] for k in ("home", "rival", "leader"))
            or row["home"] == row["rival"]
            or row.get("plan") not in tuple(LABELS)
            or type(row.get("moon")) is not int
            or not 0 <= row["moon"] <= world.age
            or type(row.get("at_war")) is not bool
            or frozenset((row["home"], row["rival"])) in seen
        ):
            raise ValueError("A saved border order needs review.")
        seen.add(frozenset((row["home"], row["rival"])))
    return value["orders"]


def _save(world, rows):
    world._ww_journal.extra[KEY] = {"schema": 1, "orders": rows}
    world._ww_journal.dirty = True


def _valid(owner, world, row):
    home, rival = row["home"], row["rival"]
    registered = clan_relations.groups(world)
    if home not in registered or rival not in registered:
        return False
    cat = owner.all_cats.get(row["leader"])
    return (
        cat is not None
        and rank(cat) == "leader"
        and official(owner, world, home, "leader") is cat
        and (not row["at_war"] or clan_wars.at_war_with(world, home, rival))
    )


def _raiding(game, home, rival):
    focus = clan_focus.read(game, home)
    return focus["code"] in ("raid_other_clans", "sabotage_other_clans") and rival in focus["targets"]


def review(owner, game):
    world = game.clan
    if world.age < 4 or command(owner, game) != "leader":
        return []
    home = current_group(world.your_cat, world)
    registered = clan_relations.groups(world)
    active = [
        r for r in _orders(world)
        if r["moon"] == world.age and _valid(owner, world, r)
    ]
    plans = {r["rival"]: r["plan"] for r in active if r["home"] == home}
    rows = []
    for key, other in registered.items():
        if key == home:
            continue
        at_war = clan_wars.at_war_with(world, home, key)
        score = clan_relations.score(world, home, key)
        threshold = clan_wars.threshold(getattr(other, "temperament", ()), start=True)
        if not at_war and score > threshold + 2 and key not in plans:
            continue
        if any(r["home"] == key and r["rival"] == home for r in active):
            continue
        choices = tuple(
            plan for plan in LABELS
            if (plan == "claim" or plan not in plans.values())
            and (plan != "talk" or not _raiding(game, home, key))
        )
        rows.append(dict(
            leader=world.your_cat.ID, home=home, rival=key, name=name(other),
            at_war=at_war, score=score, moon=world.age, plan=plans.get(key),
            choices=choices if key not in plans else (),
        ))
    return sorted(rows, key=lambda r: (not r["at_war"], r["score"], r["name"], r["rival"]))


def issue(owner, game, expected, plan):
    world = game.clan
    if getattr(game, "_ww_weekly_turn_processing", False):
        raise ValueError("Wait for the week to finish.")
    if expected not in review(owner, game) or plan not in expected["choices"]:
        raise ValueError("The border situation has changed. Review the current orders.")
    row = {k: expected[k] for k in ("leader", "home", "rival", "moon", "at_war")}
    row["plan"] = plan
    kept = [
        r for r in _orders(world)
        if r["moon"] == world.age and _valid(owner, world, r)
    ]
    _save(world, kept + [row])


def council_options(owner, game, leader, home, rival):
    world = game.clan
    if (world.age < 4 or leader is None or leader is world.your_cat or rank(leader) != "leader"
            or official(owner, world, home, "leader") is not leader
            or not clan_wars.at_war_with(world, home, rival)):
        return ()
    book = getattr(world, "_ww_journal", None)
    if book is None or getattr(book, "error", "") or not isinstance(book.extra, dict):
        return ()
    rows = [row for row in _orders(world) if row["moon"] == world.age and _valid(owner, world, row)]
    if any(frozenset((row["home"], row["rival"])) == frozenset((home, rival)) for row in rows):
        return ()
    used = {row["plan"] for row in rows if row["home"] == home}
    return tuple(plan for plan in LABELS if (plan == "claim" or plan not in used)
                 and (plan != "talk" or not _raiding(game, home, rival)))


def council_order(owner, game, leader, home, rival, plan):
    if plan not in council_options(owner, game, leader, home, rival):
        return False
    world = game.clan
    kept = [row for row in _orders(world) if row["moon"] == world.age and _valid(owner, world, row)]
    kept.append(dict(home=home, rival=rival, leader=leader.ID, moon=world.age, at_war=True, plan=plan, source="council"))
    _save(world, kept)
    return True


def council_envoy(owner, world, group):
    for office in ("deputy", "leader"):
        cat = official(owner, world, group, office)
        if (cat is not None and cat is not world.your_cat and rank(cat) == office and not cat.status.is_lost(group) and not cat.not_working()
                and (cat.history.beginning is None or isinstance(cat.history.beginning, dict)
                     and isinstance(cat.history.beginning.get("brook_life_events", []), list))):
            return cat
    return None


def resolve(owner, game, event_factory):
    """At the moon boundary, before either side checks for peace or a new war."""
    world = game.clan
    book = getattr(world, "_ww_journal", None)
    if KEY not in (getattr(book, "extra", None) or {}):
        return set(), set()
    orders = _orders(world)
    remaining = [r for r in orders if r["moon"] == world.age]
    if len(remaining) == len(orders):
        return set(), set()
    registered = clan_relations.groups(world)
    guard, envoys, updates, notices = set(), set(), [], []
    for row in orders:
        if row["moon"] != world.age - 1 or not _valid(owner, world, row):
            continue
        home, rival, plan = row["home"], row["rival"], row["plan"]
        other = name(registered[rival])
        participants = []
        if plan == "guard":
            guard.add(frozenset((home, rival)))
            text = f"Our patrols kept watch along the {other} border. Neither side gave up any ground."
        elif plan == "claim":
            updates.append((home, rival, -2))
            text = f"We renewed our scent marks on disputed ground. {other} has challenged our claim."
        elif _raiding(game, home, rival):
            text = f"Our orders to move against {other} left our envoy with no chance to talk."
        elif row.get("source") == "council":
            envoy, counterpart = council_envoy(owner, world, home), council_envoy(owner, world, rival)
            if envoy is not None and counterpart is not None:
                envoys.add(frozenset((home, rival)))
                updates.append((home, rival, 2))
                from wilder_worlds_core.neighbor_life import Native
                from integration.quarter_moon.rewards import apply
                from wilder_worlds_core.life_events import brook_record_life

                text = f"{envoy.name} meets {counterpart.name} of {other} at the border. They agree to carry each other's concerns back to camp."
                participants = [envoy.ID, counterpart.ID]
                for source, target in ((envoy, counterpart), (counterpart, envoy)):
                    relation = Native(game).relation(source, target)
                    apply(game, relation, "respect", 2)
                    apply(game, relation, "trust", 2)
                    relation.log.append(text)
                brook_record_life([envoy, counterpart], world.age, world.name, "Wartime diplomacy", text,
                                  dict(home=home, rival=rival), f"council-envoy:{home}:{rival}:{world.age}",
                                  observers=[envoy.ID, counterpart.ID])
            else:
                leader = owner.all_cats[row["leader"]]
                text = f"{leader.name} says the proposed talks with {other} will have to wait. No suitable representatives were available."
                participants = [leader.ID]
        else:
            envoys.add(frozenset((home, rival)))
            updates.append((home, rival, 2))
            text = f"Our envoy met with {other} at the border. Both sides agreed to hear each other out."
        if home == current_group(world.your_cat, world):
            event = event_factory(text, ["other_clans"], participants)
            if participants:
                clan_announcement(event, game, home)
            notices.append(clan_notice(event, game, home))
    # Validate every pair before applying the first change.
    for home, rival, _ in updates:
        clan_relations.score(world, home, rival)
    for home, rival, delta in updates:
        clan_relations.change(game, home, rival, delta)
    _save(world, remaining)
    game.cur_events_list.extend(notices)
    return guard, envoys


def bonus(owner, game, patrol):
    world = game.clan
    book = getattr(world, "_ww_journal", None)
    if not getattr(book, "extra", None) or KEY not in book.extra:
        return 0
    if getattr(patrol, mission_heat.PATROL_KIND, None) != "border":
        return 0
    cats = getattr(patrol, "patrol_cats", ())
    if not cats:
        return 0
    home = current_group(cats[0], world)
    rival = clan_wars.target_group(world, getattr(patrol, "other_clan", None))
    if not home or not rival or any(
        owner.all_cats.get(c.ID) is not c or current_group(c, world) != home for c in cats
    ):
        return 0
    route = getattr(patrol, "_ww_territory_route", None)
    if route is not None:
        site = route.get("site", {})
        if (
            route.get("category") != "clangen" or site.get("category") != "border"
            or site.get("kind") != "clan" or site.get("neighbor") != rival
        ):
            return 0
    elif not getattr(getattr(patrol, "patrol_event", None), "other_clan", False):
        return 0
    for row in _orders(world):
        if (
            row["home"] == home and row["rival"] == rival and row["plan"] == "claim"
            and row["moon"] == world.age and _valid(owner, world, row)
        ):
            return BONUS
    return 0


def install(patrol_class, owner, game):
    original = patrol_class._companion_chance

    @wraps(original)
    def chance(patrol, *args, **kwargs):
        result = original(patrol, *args, **kwargs)
        value, notes, details, context = result
        extra = min(bonus(owner, game, patrol), 119 - value)
        if extra <= 0:
            return result
        return (
            value + extra,
            notes + f"\nDisputed border: +{extra:g} chance.",
            details,
            dict(context, border_claim=extra),
        )

    patrol_class._companion_chance = chance

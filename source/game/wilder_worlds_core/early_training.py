"""A leader can offer a capable kit a place with the warrior apprentices."""
from html import escape
from random import Random
from types import SimpleNamespace

from integration.quarter_moon import apprenticeship as training
from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group, member, official, shunned
from .litter_apprentices import named_parents
from .services import rank, history_beginning
from .sneaking import present
from .warrior_code import keeps
from .warrior_vigils import tick


def appointed(cat):
    row = (getattr(getattr(cat, "history", None), "beginning", None) or {}).get(training.KEY) or {}
    return (row.get("appointment") or {}).get("early")


def pupil(cat):
    return 4 <= cat.moons < 6 and bool(appointed(cat)) and rank(cat) == "apprentice"


def training_age(cat):
    return cat.moons >= 6 or pupil(cat)


def ready(cat, owner, game):
    return (present(cat, owner, game) and not shunned(cat, str(cat.status.group_ID))
            and not cat.not_working() and not cat.illnesses and not cat.injuries
            and (cat.history.beginning or {}).get("brook_tick_duty", {}).get("status") != "active")


def outlook(cat):
    trait = str(cat.personality.trait)
    if trait in ("careful", "nervous", "loving", "patient", "thoughtful", "responsible", "insecure"):
        return -1
    if trait in ("bold", "ambitious", "bloodthirsty", "fierce", "adventurous", "daring", "reckless"):
        return 1
    return 0


def backing(parent, kit):
    bond = parent.relationships.get(kit.ID)
    if bond and bond.trust >= 50 and kit.experience >= 10:
        return 1
    if bond and bond.trust < -15:
        return -1
    return outlook(parent)


def need(world, group, roster, workers):
    from .clan_wars import at_war_with
    from .clan_relations import groups

    war = any(at_war_with(world, group, other) for other in groups(world) if other != group)
    short = len(workers) <= 3 or len(workers) * 3 <= len(roster)
    return ("war" if war else "short" if short else ""), 20 * int(war) + 24 * int(short)


def offer(kit, actors, game, *, nominated=None):
    world = game.clan
    if (keeps(world, "six") or kit.moons not in (4, 5) or rank(kit) != "kitten"
            or kit.mentor or kit.apprentice or kit.dead or kit.faded):
        return None
    owner = SimpleNamespace(all_cats=actors)
    group = current_group(kit, world)
    if not group or not ready(kit, owner, game):
        return None
    if (kit is world.your_cat or nominated is not None) and Calendar.load(
            kit.moons, getattr(kit, "_ww_weekly_age", None)).tick >= 23:
        return None  # The normal ceremony is already due on this advance.
    saved = training.state(kit)
    if saved.get("wait_until_six") or saved["intent"] != "warrior" or saved["appointment"]:
        return None
    leader = official(owner, world, group, "leader")
    if leader is None or rank(leader) != "leader" or not ready(leader, owner, game):
        return None
    lesson = (kit.history.beginning or {}).get("ww_nursery_lesson", {})
    skilled = bool(set(training.skill_paths(kit)) & {"HUNTER", "FIGHTER", "STEALTH", "TRACKER", "CLIMBER"})
    able = min(24, int(kit.experience)) + 7 * skilled + 6 * (lesson.get("experience", 0) >= 4)
    if able < (12 if kit.moons == 4 else 5):
        return None

    roster = [c for c in actors.values() if member(c, group)]
    workers = [c for c in roster if rank(c) in training.MENTORS["warrior"] and ready(c, owner, game)]
    candidates = [c for c in workers if not c.apprentice and training.available(
        kit, c, "warrior", actors, game=game)]
    if not candidates:
        return None
    parents = [actors[i] for i in sorted(named_parents(kit)) if i in actors and actors[i] is not leader
               and member(actors[i], group) and present(actors[i], owner, game)]
    opinions = [(p, backing(p, kit)) for p in parents if p is not world.your_cat]
    pressure, urgency = need(world, group, roster, workers)
    support = sum(view for _, view in opinions)
    score = (able + urgency + 15 * support + 18 * outlook(leader)
             + (15 if kit.moons == 5 else -14) - 10 * keeps(world, "kits"))
    # Keep the leader's inclination stable for each month of this kit's life.
    # Gaining experience or losing hunters can still tip the decision.
    roll = Random(f"paw|{world.name}|{leader.ID}|{kit.ID}|{kit.moons}").randrange(100)
    if leader is world.your_cat:
        from .ceremony_plans import active
        order = active(kit, owner, game)
        if not order.get("early") and nominated is None:
            return None
        candidates = [c for c in candidates if c.ID == order.get("mentor")
                      and (nominated is None or nominated is c)]
        if not candidates:
            return None
    elif score <= roll:
        return None
    family = {p.ID for p in parents}
    mentor = max(candidates, key=lambda c: (c.ID not in family, c.ID == lesson.get("teacher"),
                                            rank(c) == "warrior", c.experience, c.ID))
    parent, view = next(((p, v) for p, v in opinions if v < 0),
                        next(((p, v) for p, v in opinions if v), (None, 0)))
    return dict(role="warrior", mentor=mentor, reason=pressure,
                early=dict(leader=leader.ID, old_name=str(kit.name), group=group, age=kit.moons,
                           parent=parent.ID if parent else None, view=view, pressure=pressure))


def words(row):
    if row["pressure"] == "war":
        return "“We’re at war. I want you learning how to defend yourself before you ever have to.”"
    if row["pressure"] == "short":
        return "“The same few cats hunt from dawn to dusk. We could use another pair of paws.”"
    if row["view"] < 0:
        return "“I know your family would rather wait. But I’ve watched you practice, and I think you’re ready.”"
    return "“You’re young, but I’ve watched you stalk a leaf across camp without stirring a whisker. It’s time.”"


def announce(kit, owner, game, factory):
    from . import ceremony_news
    row = appointed(kit)
    if not row or row.get("announced") or kit.dead or rank(kit) != "apprentice":
        return
    leader = owner.all_cats.get(row["leader"])
    mentor = owner.all_cats.get(kit.mentor)
    group = row["group"]
    if not leader or not mentor or current_group(kit, game.clan) != group:
        return
    player = game.clan.your_cat
    old, new, teacher, speaker = map(escape, map(str, (row["old_name"], kit.name, mentor.name, leader.name)))
    ids = [kit.ID, leader.ID, mentor.ID]
    if player is kit:
        text = (f"Your heart pounds as {speaker} calls you forward. You’re only {row['age']} moons old. "
                f"“From this day on, you’ll be known as {new}. {teacher} will be your mentor.” "
                f"You reach up to touch noses with {teacher}.")
    elif player is leader:
        text = (f"You call {old} forward at just {row['age']} moons. “From this day on, you’ll be known as {new}.” "
                + ("You touch noses with your new apprentice." if player is mentor else
                   f"You name {teacher} as mentor, and the two touch noses."))
    else:
        text = (f"At only {row['age']} moons, {old} steps out of the crowd. {speaker} dips their head. "
                f"{words(row)} The clearing rings with the name {new}. ")
        if player is mentor:
            text += f"You bend down to touch noses with your new apprentice, {new}."
        elif mentor is leader:
            text += f"{speaker} will train {new} personally."
        else:
            text += f"{new} touches noses with their new mentor, {teacher}."
    parent = owner.all_cats.get(row["parent"])
    if parent and member(parent, group) and present(parent, owner, game):
        ids.append(parent.ID)
        p = escape(str(parent.name))
        if row["view"] < 0:
            text += f" {p} lingers by the nursery. “I thought we’d have a little longer.”"
        else:
            text += f" {p} purrs. “I knew you could do it.”"
        link = parent.relationships.get(leader.ID) or parent.create_one_relationship(leader)
        link.trust = min(100, max(-100, link.trust + (3 if row["view"] > 0 else -6)))
        link.log.append(text)
    event = factory(text, ["ceremony"], list(dict.fromkeys(ids)))
    ceremony_news.record(kit, "kitten", row["old_name"], "early_apprentice",
                         {"early_apprentice": "warrior training before six moons"}, owner, game,
                         event=event, participants=(mentor, leader))
    if current_group(player, game.clan) == group:
        game.cur_events_list.append(event)
    row["announced"] = True


def advance(owner, game, factory, group, residents):
    actor = game.clan.your_cat
    if current_group(actor, game.clan) == group and appointed(actor):
        announce(actor, owner, game, factory)
    for kit in residents:
        if kit is actor or kit.moons not in (4, 5) or rank(kit) != "kitten":
            continue
        choice = offer(kit, owner.all_cats, game)
        if choice:
            training.appoint(kit, choice, owner.all_cats, tick(game), game=game, early=True)
            history_beginning(kit).pop("ww_upcoming_ceremony", None)
            announce(kit, owner, game, factory)

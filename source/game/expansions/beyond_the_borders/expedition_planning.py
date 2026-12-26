"""Deputies choose crews for outstanding reports after players finish their week."""
from random import Random

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.hearing_jurisdiction import current_group, official
from wilder_worlds_core.services import skill_paths
from . import patrol_expeditions as reports


def needs(family):
    if family in reports.DIPLOMACY_FAMILIES:
        return {"SPEAKER", "MEDIATOR", "INSIGHTFUL"}, "a good listener or negotiator", 1
    if family == reports.CLEAR_BLOCKAGE:
        return {"COOPERATIVE", "CAMP", "INNOVATOR"}, "cats used to working together on repairs", 1
    if family == reports.BLOCKED_PATH:
        return {"SENSE", "CLEVER", "CAMP"}, "a keen eye for unstable branches", 1
    if reports.FAMILIES[family]["event"]["min_cats"] >= 4:
        return {"FIGHTER", "COOPERATIVE"}, "experienced fighters", 0
    return {"SENSE", "HUNTER", "RUNNER"}, "a sharp nose and a quick scout", 0


def trait(cat):
    return str(getattr(getattr(cat, "personality", None), "trait", ""))


def conflict(a, b):
    for cat, partner in ((a, b), (b, a)):
        bond = getattr(cat, "relationships", {}).get(partner.ID)
        if getattr(bond, "like", 0) <= -20 or getattr(bond, "trust", 0) <= -30:
            return True
    traits = {trait(a), trait(b)}
    return bool(traits & {"reckless", "impulsive", "bloodthirsty", "bold"}
                and traits & {"careful", "nervous", "cautious", "strict"})


def judgement(deputy):
    score = .48 + min(.24, deputy.experience / 1000)
    if skill_paths(deputy) & {"INSIGHTFUL", "CLEVER", "THINKER", "SCHOLAR", "SENSE"}:
        score += .19
    if trait(deputy) in {"wise", "careful", "thoughtful", "responsible", "patient"}:
        score += .18
    if trait(deputy) in {"reckless", "impulsive", "arrogant", "foolish"}:
        score -= .23
    return min(.97, score)


def choose(deputy, pool, family, rng):
    size = reports.FAMILIES[family]["event"]["min_cats"]
    pool = reports.eligible_leaders(pool, family)
    if len(pool) < size:
        return []
    if rng.random() >= judgement(deputy):
        return rng.sample(pool, size)
    paths = needs(family)[0]
    crew = []
    def merit(cat):
        relevance = len(skill_paths(cat) & paths)
        friction = sum(conflict(cat, partner) for partner in crew)
        return 12 * relevance + min(cat.experience, 400) / 40 - 17 * friction
    while len(crew) < size:
        candidate = max(pool, key=merit)
        crew.append(candidate)
        pool.remove(candidate)
    return crew


def dispatch(value, owner, game, *, planning=False):
    from expansions.the_warriors_path import activities, patrol_planning, time_slots

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if "beyond-the-borders.patrol-prepare" not in getattr(runtime, "capabilities", {}):
        return
    player = game.clan.your_cat
    group = current_group(player, game.clan)
    deputy = official(owner, game.clan, group, "deputy") if group else None
    if not deputy or deputy is player or not activities.fit(deputy, group, game):
        return
    runtime.get("beyond-the-borders.patrol-flush")()
    snapshot = runtime.get("beyond-the-borders.team-read")()
    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    pending = reports.available(snapshot, clock)
    if not pending:
        return
    used = {player.ID}
    for key, site in sorted(pending.items(), key=lambda pair: needs(pair[1]["expedition_kind"])[2]):
        family = site["expedition_kind"]
        if clock.week < needs(family)[2] or any(r.get("expedition") == key for r in value["plans"]):
            continue
        for period in ("dawn", "daytime", "dusk"):
            pool = [cat for cat in patrol_planning.candidates(value, owner, game, period)
                    if cat.ID not in used]
            crew = choose(deputy, pool, family, Random(f"{key}|{deputy.ID}|{value['tick']}"))
            if not crew:
                continue
            leader = crew[0]
            try:
                runtime.get("beyond-the-borders.patrol-prepare")(
                    snapshot, site["id"], crew, "border", period=period, expedition=key, leader=leader.ID)
            except ValueError:
                continue
            task = reports.FAMILIES[family]
            row = activities._plan(game, group, leader, crew, "border", task["title"], period)
            row.update(id=f"planned_patrol|{value['tick']}|{group}|{len(value['plans'])}", decided_by=deputy.ID,
                       expedition=key, destination=dict(id=site["id"], name=site.get("name", site["id"])))
            if not activities.live(row, owner, game):
                continue
            value["plans"].append(row)
            used.update(row["participants"])
            break
    if any(r.get("expedition") for r in value["plans"]):
        time_slots.validate(value)
        if not planning:
            activities._write(game, value)

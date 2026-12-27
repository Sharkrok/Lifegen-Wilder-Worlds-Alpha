from copy import deepcopy
from hashlib import sha256
import json
from math import ceil, isfinite

from wilder_worlds_core.hearing_jurisdiction import current_group, member, official
from wilder_worlds_core.patrol_authority import command
from wilder_worlds_core.services import optional_callback, rank
from wilder_worlds_core.play_options import manual_patrols
from wilder_worlds_core.warrior_code import keeps
from . import activities, time_slots

KEY = "patrol_planning"


def crew_problem(row, owner, game):
    if row["status"] != "planned":
        return ""
    for identifier in row["participants"]:
        cat = owner.all_cats.get(identifier)
        name = (
            str(cat.name)
            if cat is not None
            else row.get("names", {}).get(identifier, "A selected cat")
        )
        if not activities.fit(cat, row["group"], game):
            return name + " is unavailable for this patrol."
    return activities.departure_conflict(row, owner, game)


def coverage_rows(value, owner, game, group):
    result = []
    for row in _rows(value):
        if (
            row["group"] != group
            or row.get("report_order") or row.get("expedition")
            or row["status"] == "cancelled"
            or row["kind"] not in ("border", "hunting")
            or not time_slots.reserved(row)
            or len(row["participants"]) < 2
        ):
            continue
        problem = crew_problem(row, owner, game)

        if problem and row.get("mentors"):
            continue
        result.append((row, problem))
    return result


def needs(owner, game, value=None):
    group = current_group(game.clan.your_cat, game.clan)
    population = sum(member(cat, group) for cat in owner.all_cats.values())
    hunts = max(1, ceil(population / 20))
    value = activities.current(game) if value is None else value
    existing = (
        [
            row
            for row, problem in coverage_rows(value, owner, game, group)
            if row["kind"] == "hunting"
        ]
        if value is not None
        else []
    )
    completed = sum(row["status"] == "completed" for row in existing)

    hunts = max(hunts, len(existing))
    stock = weekly = None
    pile = getattr(game.clan, "freshkill_pile", None)
    if pile is not None:
        stock, weekly = (
            float(sum(pile.active_pile.values())),
            float(pile.amount_food_needed()) / 4,
        )
        if not all(isfinite(number) and number >= 0 for number in (stock, weekly)):
            raise activities.ActivityError(
                "The Clan food record needs review before planning patrols."
            )

        hunts = max(hunts, completed + ceil(max(0, weekly - stock) / 8))
    # The timetable represents the recurring daily watch for the current week.
    season = str(getattr(game.clan, "current_season", "")).casefold().replace("-", "")
    later = "daytime" if season in ("leafbare", "winter") else "dusk"
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    borders = []
    if group and "beyond-the-borders.patrol-sites" in getattr(runtime, "capabilities", {}):
        borders = [site for site in runtime.get("beyond-the-borders.patrol-sites")("border")
                   if site.get("kind") == "clan" and site.get("neighbor")]
    jobs = []
    watches = ("dawn", later) if keeps(game.clan, "border") else ("dawn",)
    for period in watches:
        for site in borders or [None]:
            name = site["name"] if site else "border"
            job = dict(key=period + "-border", kind="border", period=period,
                       label=time_slots.LABELS[period] + " " + name.split(" - ")[0])
            if site:
                job["key"] += "|" + site["id"]
                job["destination"] = dict(id=site["id"], name=name)
            jobs.append(job)
    jobs += [
        dict(
            key="hunting-" + str(index + 1),
            kind="hunting",
            period="daytime",
            label="Hunting " + str(index + 1),
        )
        for index in range(hunts)
    ]
    return dict(
        group=group, population=population, stock=stock, weekly_food=weekly, jobs=jobs
    )


def _rows(value):
    return value["plans"] + value.get("personal_outings", [])


def coverage(value, owner, game, target=None):
    target = target or needs(owner, game, value)
    entries = coverage_rows(value, owner, game, target["group"])
    available = [row for row, problem in entries]
    problems = {row["id"]: problem for row, problem in entries}
    result, used = [], set()
    for job in target["jobs"]:
        options = [
            row
            for row in available
            if row["id"] not in used
            and row["kind"] == job["kind"]
            and (not job.get("destination") or row.get("destination", {}).get("id") == job["destination"]["id"])
            and (job["kind"] == "hunting" or row["period"] == job["period"])
        ]
        options.sort(
            key=lambda row: (
                row.get("planning_job") != job["key"],
                row["status"] == "planned",
                row["id"],
            )
        )
        row = options[0] if options else None
        if row:
            used.add(row["id"])
        problem = problems[row["id"]] if row else "No crew has been assigned."
        result.append(
            dict(job, row=row, ready=row is not None and not problem, problem=problem)
        )
    return result


def fingerprint(value, owner, game):

    group = current_group(game.clan.your_cat, game.clan)
    state = dict(
        tick=value["tick"],
        group=group,
        rows=_rows(value),
        needs=needs(owner, game, value),
        coverage=[
            (
                job["key"],
                job["row"]["id"] if job["row"] else None,
                job["ready"],
                job["problem"],
            )
            for job in coverage(value, owner, game)
        ],
        offices={
            role: getattr(official(owner, game.clan, group, role), "ID", None)
            for role in ("leader", "deputy")
        },
        cats=[
            (cat.ID, rank(cat), activities.fit(cat, group, game))
            for cat in sorted(owner.all_cats.values(), key=lambda cat: cat.ID)
            if member(cat, group)
        ],
    )
    return sha256(
        json.dumps(state, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def editable(row, owner, game):
    role = command(owner, game)
    if role is None:
        return "Only the current Clan leader or deputy can assign these patrols."
    return replacement_error(row, owner, game, game.clan.your_cat)


def replacement_error(row, owner, game, issuer):
    if row is None:
        return ""
    if row["status"] != "planned":
        return "An outing already underway or completed keeps its crew and record."
    if row.get("mentors"):
        return "A mentor keeps responsibility for their assigned apprentice group."
    if row in activities.current(game).get("personal_outings", []):
        return "A departed outing keeps its actual crew."
    commander = owner.all_cats.get(row.get("planning_order", {}).get("issuer"))
    if (
        commander is not None
        and rank(commander) == "leader"
        and commander is not issuer
        and official(owner, game.clan, row["group"], "leader") is commander
    ):
        return (
            str(commander.name)
            + " has ordered this patrol. The deputy cannot overrule the leader."
        )
    return ""


def candidates(value, owner, game, period, *, replacing=None):
    group = current_group(game.clan.your_cat, game.clan)
    occupied = {
        identifier
        for row in _rows(value)
        if row["id"] != replacing
        and row["period"] == period
        and time_slots.reserved(row)
        for identifier in row["participants"]
    }
    from wilder_worlds_core.read_queries import scope

    with scope(game):
        return [
            cat
            for cat in sorted(owner.all_cats.values(), key=lambda cat: str(cat.name))
            if rank(cat) in activities.WARRIORS
            and activities.fit(cat, group, game)
            and cat.ID not in occupied
            and not time_slots.field_used(cat, period, game)
            and not time_slots.error(cat, period, game, exclude=replacing)
        ]


def _put(value, job, people, leader, issuer, role, game, *, replaces=None):
    group = current_group(game.clan.your_cat, game.clan)
    row = activities._plan(
        game,
        group,
        leader,
        people,
        job["kind"],
        "hunting trip" if job["kind"] == "hunting" else "border patrol",
        job["period"],
    )
    serial = len(value["plans"])
    row.update(
        id=f"planned_patrol|{value['tick']}|{group}|{serial}",
        planning_job=job["key"],
        decided_by=issuer.ID,
        planning_order=dict(issuer=issuer.ID, role=role),
    )
    if replaces is not None:
        if replaces.get("destination") is not None:
            row["destination"] = deepcopy(replaces["destination"])
        replaces.update(
            status="cancelled",
            reason=str(issuer.name) + " replaced this unstarted patrol.",
            superseded_by=row["id"],
        )
        row["replaces"] = replaces["id"]
    if job.get("destination"):
        row["destination"] = deepcopy(job["destination"])
        row["focus"] = job["destination"]["name"].split(" - ")[0] + " patrol"
    value["plans"].append(row)
    value.pop(KEY, None)
    return row


def assign(owner, game, job_key, identifiers, leader_id, expected, *, period=None):
    value = activities.current(game)
    if value is None or fingerprint(value, owner, game) != expected:
        raise activities.ActivityError(
            "The patrol plans changed. Review the current crews before assigning."
        )
    job = next(
        (job for job in coverage(value, owner, game) if job["key"] == job_key), None
    )
    if job is None:
        raise activities.ActivityError(
            "The Clan patrol needs changed. Review the new targets."
        )
    reason = editable(job["row"], owner, game)
    if reason:
        raise activities.ActivityError(reason)
    period = period or job["period"]
    if (
        period not in time_slots.PERIODS
        or job["kind"] == "border"
        and period != job["period"]
    ):
        raise activities.ActivityError(
            "Keep each border patrol at its assigned time."
        )
    if (
        not 2 <= len(identifiers) <= 6
        or len(set(identifiers)) != len(identifiers)
        or leader_id not in identifiers
    ):
        raise activities.ActivityError(
            "Choose two to six fit cats and a leader from that crew."
        )
    allowed = {
        cat.ID: cat
        for cat in candidates(
            value,
            owner,
            game,
            period,
            replacing=job["row"]["id"] if job["row"] else None,
        )
    }
    if any(identifier not in allowed for identifier in identifiers):
        raise activities.ActivityError(
            "A selected cat is unavailable or already committed at that time."
        )
    updated = deepcopy(value)
    previous = next(
        (
            row
            for row in updated["plans"]
            if job["row"] and row["id"] == job["row"]["id"]
        ),
        None,
    )
    row = _put(
        updated,
        dict(job, period=period),
        [allowed[i] for i in identifiers],
        allowed[leader_id],
        game.clan.your_cat,
        command(owner, game),
        game,
        replaces=previous,
    )
    time_slots.validate(updated)
    activities._write(game, updated)
    return row


def _skill(cat, kind):
    skills = getattr(cat, "skills", None)
    return float(getattr(skills, "hunter" if kind == "hunting" else "fighter", 0) or 0)


def volunteers(cat, issuer, game):
    if issuer is None or cat is issuer or keeps(game.clan, "orders"):
        return True
    bond = cat.relationships.get(issuer.ID)
    return not bond or min(bond.trust, bond.respect, bond.like) > -25


def suggest(value, owner, game, *, issuer=None):

    value = deepcopy(value)
    group = current_group(game.clan.your_cat, game.clan)
    automatic = issuer is None
    issuer = (
        issuer
        or official(owner, game.clan, group, "deputy")
        or official(owner, game.clan, group, "leader")
    )
    pool = None
    if automatic:
        mentors = {
            mentor
            for row in value["plans"]
            if time_slots.reserved(row)
            for mentor in row["mentors"].values()
        }
        pool = [
            cat
            for cat in sorted(owner.all_cats.values(), key=lambda cat: cat.ID)
            if cat is not game.clan.your_cat
            and cat.ID not in mentors
            and rank(cat) in activities.WARRIORS
            and volunteers(cat, issuer, game)
            and activities.fit(cat, group, game)
        ]

        if "beyond-the-borders.patrol-sites" not in getattr(getattr(game, "_wilder_worlds_runtime", None), "capabilities", {}):
            pool = pool[:-2]
        pool = {cat.ID for cat in pool}
    for job in coverage(value, owner, game):
        if job["ready"]:
            continue
        previous = job["row"]
        if replacement_error(previous, owner, game, issuer):
            continue
        periods = (
            (previous["period"],)
            if previous is not None
            else (
                ("daytime", "dawn", "dusk")
                if job["kind"] == "hunting"
                else (job["period"],)
            )
        )
        for period in periods:
            available = candidates(
                value,
                owner,
                game,
                period,
                replacing=previous["id"] if previous else None,
            )

            if automatic:
                available = [cat for cat in available if cat.ID in pool]
            loads = {
                cat.ID: sum(
                    cat.ID in row["participants"]
                    and time_slots.reserved(row)
                    and (previous is None or row["id"] != previous["id"])
                    for row in _rows(value)
                )
                for cat in available
            }
            available = [cat for cat in available if loads[cat.ID] < 2]
            available.sort(
                key=lambda cat: (
                    loads[cat.ID],
                    -_skill(cat, job["kind"]),
                    -cat.experience,
                    cat.ID,
                )
            )
            if len(available) < 2:
                continue
            prefer = optional_callback(game, "native.social.familiar.prefer")
            if prefer:
                prefer(available, 3, lambda cat: (
                    loads[cat.ID], _skill(cat, job["kind"]), cat.experience
                ), game)
            people = available[:2 if job.get("destination") else 3]
            leader = max(
                people,
                key=lambda cat: (_skill(cat, job["kind"]), cat.experience, cat.ID),
            )
            crew = _put(
                value,
                dict(job, period=period),
                people,
                leader,
                issuer or leader,
                rank(issuer) if issuer else "acting patrol leader",
                game,
                replaces=previous,
            )
            crew["automatic_crew"] = automatic
            break
    time_slots.validate(value)
    return value


def schedule(value, owner, game, group, *, new_week=False):
    manual = manual_patrols()
    if group is None or (not new_week and value.get("manual_dispatch", False) == manual):
        return value, False
    if new_week and group and "beyond-the-borders.patrol-prepare" in getattr(
            getattr(game, "_wilder_worlds_runtime", None), "capabilities", {}):
        from expansions.beyond_the_borders.expedition_planning import dispatch

        dispatch(value, owner, game, planning=True)
    if manual:
        actor = game.clan.your_cat.ID
        for row in value["plans"]:
            # Older orders only record who issued them. Leave edited crews alone.
            issuer = row.get("planning_order", {}).get("issuer")
            if (
                row["group"] == group and row["status"] == "planned"
                and row.get("planning_job")
                and row.get("automatic_crew", bool(issuer and issuer != actor))
                and not row.get("revision") and not row.get("requests")
                and not row.get("report_order") and not row.get("replaces")
                and actor not in row["participants"]
            ):
                row.update(status="cancelled", reason="You took over patrol assignments.")
        value["manual_dispatch"] = True
    else:
        value.pop("manual_dispatch", None)
        if command(owner, game) != "deputy":
            value = suggest(value, owner, game)
    return value, True


def occupied_times(value, actor):
    for key in ("plans", "previous", "personal_outings", "previous_personal"):
        for row in value.get(key, ()):
            if actor.ID in row["participants"] and time_slots.reserved(row):
                yield row["tick"], row["period"]


def fill_remaining(value, owner, game):
    if not manual_patrols():
        return value
    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    if group is None:
        return value

    officer = official(owner, game.clan, group, "deputy") or official(owner, game.clan, group, "leader")
    # Cover unfilled watches before allocating any spare hunters.
    if command(owner, game) != "deputy":
        for job in coverage(value, owner, game):
            if not job.get("destination") or job["row"]:
                continue
            free = [cat for cat in candidates(value, owner, game, job["period"])
                    if cat is not actor and volunteers(cat, officer, game)]
            if len(free) >= 2:
                free.sort(key=lambda cat: (-_skill(cat, "border"), -cat.experience, cat.ID))
                issuer = officer or free[0]
                _put(value, job, free[:2], free[0], issuer, rank(issuer), game)["automatic_crew"] = True
                activities._write(game, value)
    # Extra hunts go to cats who have had no outing yet.
    used = {str(getattr(cat, "ID", cat)) for cat in getattr(game, "patrolled", ())}
    used.add(actor.ID)
    used.update(
        identifier for row in _rows(value) if time_slots.reserved(row)
        for identifier in row["participants"]
    )
    jobs = [job for job in coverage(value, owner, game) if not job["ready"] and not job.get("destination")]
    issuer = officer
    count = len(value["plans"])
    free = set()
    if actor.in_camp and member(actor, group) and not activities._away(actor, game):
        occupied = set(occupied_times(value, actor))
        outside = {row["period"] for row in time_slots.external_appointments(actor, game)}
        free = {period for period in time_slots.PERIODS
                if (value["tick"], period) not in occupied and period not in outside
                and not time_slots.field_used(actor, period, game)}
    # Cover missed border rounds at the proper hour before adding extra hunts.
    periods = [(job["period"], job["kind"]) for job in jobs]
    periods.extend((period, None) for period in ("daytime", "dawn", "dusk"))
    for period, scheduled_kind in periods:
        pool = [cat for cat in candidates(value, owner, game, period)
                if cat.ID not in used and volunteers(cat, issuer, game)]
        while pool:
            kind = scheduled_kind or "hunting"
            pool.sort(key=lambda cat: (-_skill(cat, kind), -cat.experience, cat.ID))
            size = 3 if len(pool) > 4 else len(pool)
            prefer = optional_callback(game, "native.social.familiar.prefer")
            if prefer:
                prefer(pool, size, lambda cat: (_skill(cat, kind), cat.experience), game)
            people, pool = pool[:size], pool[size:]
            leader = people[0]
            row = activities._plan(
                game, group, leader, people, kind,
                "hunting trip" if kind == "hunting" else "border patrol", period,
            )
            row.update(
                id=f"remaining_patrol|{value['tick']}|{group}|{len(value['plans'])}",
                decided_by=(issuer or leader).ID, week_end_crew=True,
            )
            if period in free:
                row["dispatch_viewer"] = actor.ID
            value["plans"].append(row)
            used.update(row["participants"])
            if scheduled_kind:
                break
    if len(value["plans"]) != count:
        time_slots.validate(value)
        activities._write(game, value)
    return value


def fill(owner, game, expected):
    value = activities.current(game)
    if not command(owner, game):
        raise activities.ActivityError(
            "Only the current leader or deputy can assign patrols."
        )
    if value is None or fingerprint(value, owner, game) != expected:
        raise activities.ActivityError(
            "The patrol plans changed. Review them before requesting crews."
        )
    updated = suggest(value, owner, game, issuer=game.clan.your_cat)
    activities._write(game, updated)
    return updated


def needs_review(owner, game):
    if manual_patrols() or command(owner, game) != "deputy":
        return False
    value = activities.current(game)
    return value is not None and value.get(KEY, {}).get("reviewed") != fingerprint(
        value, owner, game
    )


def confirm(owner, game, expected):
    value = activities.current(game)
    role = command(owner, game)
    if role is None or value is None or fingerprint(value, owner, game) != expected:
        raise activities.ActivityError(
            "Your office or the patrol plans changed. Review them again."
        )
    gaps = [job for job in coverage(value, owner, game) if not job["ready"]]

    possible = suggest(value, owner, game, issuer=game.clan.your_cat)
    remaining = [job for job in coverage(possible, owner, game) if not job["ready"]]
    if len(remaining) < len(gaps):
        raise activities.ActivityError(
            "Fit crews are still available. Assign the uncovered patrols or use Suggest crews first."
        )
    leader = official(
        owner, game.clan, current_group(game.clan.your_cat, game.clan), "leader"
    )
    reasons = []
    for job in gaps:
        reason = (
            job["problem"]
            if job["row"] is not None
            else "No free crew can cover this duty within the two-duty limit."
        )
        blocked = replacement_error(job["row"], owner, game, game.clan.your_cat)
        if blocked:
            reason += " " + blocked
        reasons.append(dict(job=job["key"], label=job["label"], reason=reason))
    message = (
        "Patrol plans reviewed. Crews will leave in their assigned periods."
        if not gaps
        else "Patrol review recorded reduced coverage. "
        + " ".join(row["label"] + ": " + row["reason"] for row in reasons)
    )
    updated = deepcopy(value)
    updated[KEY] = dict(
        reviewed=expected,
        issuer=game.clan.your_cat.ID,
        role=role,
        gaps=[job["key"] for job in gaps],
        reasons=reasons,
        leader=getattr(leader, "ID", None),
        message=message,
    )
    activities._write(game, updated)
    return message

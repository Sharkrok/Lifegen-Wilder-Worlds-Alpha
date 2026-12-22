from copy import deepcopy
from hashlib import sha256
from html import escape
import json

from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.services import history_beginning
from . import activities, time_slots, assessment_choices as choices
from .assessment_scenes import SCENES, eligible
from .assessments import ASSESSMENT_HISTORY, assessment_lead, readiness_reason, wt_fit


def clock(game):
    return activities.tick(game)


def important(cat, game, owner, readiness=None):
    if cat is None:
        return False
    row = choices.session(cat)
    from .training_cohort import pending

    return (
        bool(row and row["status"] == "active")
        or pending(row)
        or (
            str(cat.status.rank) == "apprentice"
            and not readiness_reason(cat, game, owner, readiness)
        )
    )


def opportunity(cat, game, owner, readiness=None):
    row = choices.session(cat)
    return dict(
        session=deepcopy(row), reason=readiness_reason(cat, game, owner, readiness)
    )


def hunting_sites(sites):

    return [
        site
        for site in sites
        if site.get("available", True)
        and site.get("category") in ("landmark", "scenic", "refuge", "border", "water")
    ]


def plan(cat, game, owner, readiness):
    from . import activity_native, activity_weather

    reason = readiness_reason(cat, game, owner, readiness)
    if reason:
        raise choices.AssessmentError(reason)
    activity_native.ensure(game, owner)
    mentor, assessor, assessor_reason = assessment_lead(cat, game, owner)
    group = current_group(cat, game.clan)
    if activity_weather.announced(game, group):
        raise choices.AssessmentError(
            "Your assessor is postponing field assessments while the current weather warning is active."
        )
    selected = None
    for period in ("daytime", "dawn", "dusk", "night"):
        people = {cat.ID: cat, assessor.ID: assessor}
        replace = set()
        blocked = False
        for person in tuple(people.values()):
            completed = [
                row
                for row in time_slots.appointments(person, game)
                if row["status"] == "completed"
            ]
            if any(
                time_slots.PERIODS.index(row["period"])
                >= time_slots.PERIODS.index(period)
                for row in completed
            ):
                blocked = True
                break
            booked = time_slots.occupant(person, period, game)
            if booked is None:
                continue
            if (
                booked["status"] != "planned"
                or booked["leader"] != assessor.ID
                or booked.get("mentors", {}).get(cat.ID) != mentor.ID
            ):
                blocked = True
                break
            replace.add(booked["id"])
            for identifier in booked["participants"]:
                companion = owner.all_cats[identifier]
                if wt_fit(companion, game):
                    people[identifier] = companion
        if blocked:
            continue
        if len(people) > 6:
            continue
        if any(
            (booking := time_slots.occupant(person, period, game)) is not None
            and booking["id"] not in replace
            for person in people.values()
        ):
            continue
        selected = period, people, sorted(replace)
        break
    if selected is None:
        raise choices.AssessmentError(
            "You and your assessor have no shared free time this week. Complete your current duties, or ask again next week."
        )
    period, people, replace = selected

    def helper_allowed(person):
        return (
            str(person.status.rank) != "apprentice"
            or getattr(person, "mentor", None) == assessor.ID
        )

    helper_opportunistic = False
    helper = next(
        (
            person
            for person in people.values()
            if person not in (cat, assessor) and helper_allowed(person)
        ),
        None,
    )
    if helper is None:
        helper = next(
            (
                person
                for person in sorted(
                    owner.all_cats.values(), key=lambda person: person.ID
                )
                if person not in (cat, assessor)
                and member(person, group)
                and person.moons >= 10
                and wt_fit(person, game)
                and str(person.status.rank)
                in ("warrior", "deputy", "leader", "apprentice")
                and person.in_camp
                and helper_allowed(person)
                and time_slots.occupant(person, period, game) is None
                and not time_slots.field_used(person, period, game)
            ),
            None,
        )
        if helper is not None:
            people[helper.ID] = helper
            helper_opportunistic = True
    return field_context(
        cat,
        mentor,
        assessor,
        assessor_reason,
        people,
        game,
        group,
        period,
        replace,
        helper,
        helper_opportunistic=helper_opportunistic,
    )


def aptitudes(cat):
    from scripts.cat.skills import Skill, SkillPath
    from .training import practice_records

    practice = practice_records(cat)
    tiers = {}
    for path in (SkillPath.HUNTER, SkillPath.FIGHTER, SkillPath.SENSE):
        skills = [
            skill
            for skill in (cat.skills.primary, cat.skills.secondary)
            if skill is not None and skill.path == path
        ]
        values = [skill.tier for skill in skills]
        if path.name in practice:
            values.append(Skill(path, practice[path.name]["points"]).tier)
        tiers[path.name] = max(values, default=0)
    return dict(
        tiers=tiers,
        abilities={
            key: int(getattr(cat, key, 0)) for key in ("courage", "intelligence")
        },
    )


def field_context(
    cat,
    mentor,
    assessor,
    assessor_reason,
    people,
    game,
    group,
    period,
    replace,
    helper,
    *,
    assignment=None,
    kind="final",
    controller=None,
    helper_opportunistic=False,
):
    from wilder_worlds_core.ground_conditions import snapshot
    from wilder_worlds_core.wildlife_habitats import profile, fishing, site_water

    ground = snapshot(game, group, cat)
    biome = ground["biome"]
    covers = dict(
        forest="the low forest growth",
        plains="the grass and low scrub",
        mountainous="the rocks and scrub",
        beach="the coastal growth",
        wetlands="the waterside growth",
        desert="the rocks and sparse scrub",
    )
    if biome not in covers:
        raise choices.AssessmentError(
            "The current Clan habitat has no reviewed assessment route."
        )
    site = dict(
        id="clan_habitat|" + group,
        name="your Clan’s " + biome + " hunting grounds",
        biome=biome,
        category="scenic",
    )
    seed = sha256(
        (str(game.clan.name) + "|" + str(clock(game)) + "|" + cat.ID).encode()
    ).digest()
    cold = bool(ground["frozen"] or ground["snow"])
    neighbor = ""
    hunting_ground = True
    runtime = game._wilder_worlds_runtime
    assigned = assignment.get("destination") if assignment is not None else None
    if assigned is not None and (
        not isinstance(assigned, dict)
        or not isinstance(assigned.get("id"), str) or not assigned["id"]
        or "beyond-the-borders.patrol-sites" not in runtime.capabilities
    ):
        raise choices.AssessmentError("The assigned hunting route is unavailable. The party will stay in camp.")
    if (
        "beyond-the-borders.patrol-sites" not in runtime.capabilities
        and kind == "final"
        and not cold
        and not ground["wet"]
        and seed[-1] % 3 == 0
    ):
        known_water = sorted(set(ground["water"]) & {"river", "stream", "lake", "pond"})
        if known_water:
            body = known_water[int.from_bytes(seed[6:10], "big") % len(known_water)]
            site = dict(
                id="clan_water|" + group + "|" + body,
                name="your Clan’s recorded " + body + " bank",
                biome=biome,
                category="water",
                significant_water=True,
                water_body=body,
            )
    if "beyond-the-borders.patrol-sites" in runtime.capabilities:
        sites = hunting_sites(runtime.get("beyond-the-borders.patrol-sites")("hunting"))
        if assigned is not None:
            sites = [site for site in sites if site["id"] == assigned["id"]]
            if not sites:
                raise choices.AssessmentError(
                    "The assigned hunting route is unavailable. The party will stay in camp."
                )
        state = runtime.get("beyond-the-borders.team-read")()
        candidates = [
            (candidate, "hunting")
            for candidate in sorted(sites, key=lambda value: value["id"])
        ]
        if candidates and not assignment:
            offset = int.from_bytes(seed[5:9], "big") % len(candidates)
            candidates = candidates[offset:] + candidates[:offset]
        if not candidates:
            candidates = [
                (candidate, "training")
                for candidate in runtime.get("beyond-the-borders.patrol-sites")(
                    "training"
                )
                if candidate.get("available", True)
            ]
        if assigned is None and kind == "final" and cold and period != "night" and seed[4] % 3 == 0:
            from wilder_worlds_core.clan_relations import groups

            known = groups(game.clan)
            boundaries = runtime.get("beyond-the-borders.patrol-sites")("border")
            candidates = [
                (candidate, "border")
                for candidate in sorted(boundaries, key=lambda value: value["id"])
                if candidate.get("kind") == "clan"
                and candidate.get("neighbor") in known
                and candidate["neighbor"] != group
            ] + candidates
        unavailable = "No discovered route fits this assessment."
        for candidate, route_kind in candidates:
            try:
                route = runtime.get("beyond-the-borders.patrol-prepare")(
                    state,
                    candidate["id"],
                    list(people.values()),
                    route_kind,
                    period=period,
                )
            except ValueError as error:
                unavailable = str(error)
                continue
            selected_site = route["site"]
            if assigned is not None and selected_site.get("id") != assigned["id"]:
                raise choices.AssessmentError(
                    "The route no longer leads to the assigned hunting ground. Review the plan before leaving."
                )
            site = {
                key: selected_site[key]
                for key in (
                    "id",
                    "name",
                    "biome",
                    "category",
                    "significant_water",
                    "water_body",
                    "neighbor",
                    "kind",
                )
                if key in selected_site
            }
            hunting_ground = route_kind != "training"
            if route_kind == "border":
                neighbor = str(route["neighbor"].name) + "Clan"
            break
        else:
            raise choices.AssessmentError(
                "Your assessor cannot use the current route. " + unavailable
            )
    local_biome = site.get("biome", biome)
    local = profile(local_biome, ground["camp"] if local_biome == biome else "")
    local_prey = set(local["prey"]) if local is not None and hunting_ground else set()
    water = site_water(site, local)
    fish_pool = (
        fishing(water, game.clan.current_season) if hunting_ground and not cold else ()
    )
    freshwater = water in ("river", "stream", "lake", "pond") and bool(fish_pool)
    birds = {
        "quail",
        "meadowlark",
        "lark",
        "grouse",
        "wood pigeon",
        "thrush",
        "robin",
        "blackbird",
        "ptarmigan",
        "mountain quail",
        "chukar",
        "rock wren",
        "sandpiper",
        "plover",
        "small gull",
        "tern",
        "dunlin",
        "roadrunner",
        "sandgrouse",
        "young pigeon",
        "sparrow",
        "starling",
        "dove",
        "snow bunting",
        "snipe",
        "rail",
        "young duck",
        "moorhen",
    }
    aptitude = aptitudes(cat)
    theme = local["theme"] if local is not None else None
    steady_ground = not (ground["wet"] or ground["frozen"] or ground["snow"])
    value = dict(
        actor=cat.ID,
        mentor=mentor.ID,
        assessor=assessor.ID,
        assessor_reason=assessor_reason,
        participants=list(people),
        names={i: str(person.name) for i, person in people.items()},
        helper_id=helper.ID if helper else None,
        group=group,
        tick=clock(game),
        period=period,
        replace=replace,
        location=site,
        site=site["name"],
        cover=covers.get(local_biome, covers[biome]),
        concealment=True,
        mouse=any("mouse" in name for name in local_prey),
        bird=bool(local_prey & birds),
        squirrel=any("squirrel" in name for name in local_prey),
        shrew="shrew" in local_prey,
        vole=any("vole" in name for name in local_prey),
        blackbird="blackbird" in local_prey,
        rabbit=bool(local_prey & {"rabbit", "cottontail", "young jackrabbit"}),
        scrub_cover=hunting_ground
        and theme in ("forest", "prairie", "farm", "coast", "desert"),
        grass_cover=hunting_ground and theme in ("prairie", "farm"),
        steady_ground=steady_ground,
        fish=freshwater and not ground["wet"],
        helper=helper is not None,
        local_prey=sorted(local_prey),
        water_body=water,
        fish_pool=list(fish_pool),
        woodland=site.get("biome", biome) == "forest",
        cold=cold,
        border=bool(neighbor),
        neighbor=neighbor,
        ground_conditions=ground,
        **aptitude,
        assessment_kind=kind,
        controller=controller.ID if controller is not None else cat.ID,
        observer=controller is assessor,
    )
    from .assessment_transport import qualified

    value["qualified_helper"] = qualified(helper, group, game, game.cat_class)
    from .assessment_risk_scenes import known_hawk_warning

    hawk = (
        known_hawk_warning(cat, assessor, game.cat_class, game)
        if local and "hawk" in local["predators"]
        else None
    )
    value.update(reported_hawk=hawk is not None, hawk_warning=hawk)
    from wilder_worlds_core.recovery_history import recent, clearance

    recovery = recent(cat, game)
    reviewed = clearance(cat, game, recovery) if recovery is not None else None
    value.update(
        recent_recovery=recovery is not None,
        recovery_source=deepcopy(recovery),
        recovery_name=recovery["source"]["name"] if recovery else "",
        recovery_advice=(
            "A medicine-den return-to-duty check supports short, level-ground practice; it did not assess strenuous activity."
            if reviewed is not None and reviewed["source"]["approved"]
            else "Your assessor will first ask about comfortable movement; you can also seek a return-to-duty check in the medicine den."
        ),
    )
    from .assessment_acquaintance import find, PLAN, CASE

    contact = (
        find(cat, assessor, game.cat_class, game, group, period, site)
        if kind == "progress"
        and controller is cat
        and cat is game.clan.your_cat
        and len(people) == 2
        and helper is None
        and value["mouse"]
        else None
    )
    value["known_contact"] = contact is not None
    if contact is not None:
        value[PLAN] = contact
    from .assessment_route_traffic import attach as attach_traffic

    attach_traffic(value, game.cat_class, game)
    pool = eligible(value)
    if kind == "final" and recovery is not None:
        pool = [key for key in pool if key in ("return_ground_hunt", "return_control")]
    if period == "night":
        pool = [key for key in pool if key == "concealed_approach"]
    if not pool:
        raise choices.AssessmentError(
            "No reviewed assessment exercise fits this time and location."
        )
    value["case"] = (
        "winter_restraint"
        if neighbor and recovery is None
        else sorted(pool)[int.from_bytes(seed[:4], "big") % len(pool)]
    )
    from .assessment_route_traffic import CASES as traffic_cases, KEY as traffic_key

    if value["case"] not in traffic_cases:
        value.pop(traffic_key, None)
        value.pop("traffic_party", None)
        value.pop("traffic_leader", None)
        value["scheduled_traffic"] = False
    if value["case"] != CASE:
        value.pop(PLAN, None)
        value["known_contact"] = False
    needs_helper = "helper" in SCENES[value["case"]]["requires"]
    if helper_opportunistic and helper is not None and not needs_helper:
        return field_context(
            cat,
            mentor,
            assessor,
            assessor_reason,
            {
                identifier: person
                for identifier, person in people.items()
                if identifier != helper.ID
            },
            game,
            group,
            period,
            replace,
            None,
            assignment=assignment,
            kind=kind,
            controller=controller,
        )
    value["helper_role"] = SCENES[value["case"]].get(
        "helper_role", "Helper" if needs_helper else "Observer"
    )
    return value


def reserve(game, owner, plan):
    current = deepcopy(activities.current(game))
    if current is None or current["tick"] != plan["tick"]:
        raise choices.AssessmentError(
            "The weekly timetable changed before the assessment began."
        )
    if plan.get("assessment_kind") == "progress" and plan.get("source_assignment"):
        source = next((row for row in current["plans"] if row["id"] == plan["source_assignment"]), None)
        if (
            not source
            or source["id"] not in plan["replace"]
            or source.get("revision") != plan.get("source_revision")
            or source.get("period") != plan["period"]
            or source.get("leader") != plan["assessor"]
            or set(source["participants"]) != set(plan["participants"])
            or source.get("destination") is not None and (
                not isinstance(source["destination"], dict)
                or source["destination"].get("id") != plan["location"].get("id")
            )
        ):
            raise choices.AssessmentError(
                "The assigned training check has changed. Review the party, time and route before leaving."
            )
    for row in current["plans"]:
        if row["id"] in plan["replace"]:
            if row["status"] != "planned":
                raise choices.AssessmentError(
                    "The earlier assignment has already begun."
                )
            row.update(
                status="cancelled",
                reason=plan["names"][plan["assessor"]]
                + " began the assigned training progress check."
                if plan.get("assessment_kind") == "progress"
                else plan["names"][plan["assessor"]]
                + " replaced this plan with the final warrior assessment.",
            )
    for identifier in plan["participants"]:
        booked = time_slots.occupant(owner.all_cats[identifier], plan["period"], game)
        if booked is not None and booked["id"] not in plan["replace"]:
            raise choices.AssessmentError(
                "A participant was booked for something else. Review the new briefing."
            )
    identity = (
        (
            "training_check|"
            if plan.get("assessment_kind") == "progress"
            else "warrior_assessment|"
        )
        + str(plan["tick"])
        + "|"
        + plan["actor"]
    )
    row = dict(
        id=identity,
        tick=plan["tick"],
        revision=0,
        group=plan["group"],
        leader=plan["assessor"],
        decided_by=plan["assessor"],
        participants=list(plan["participants"]),
        requests={},
        names=dict(plan["names"]),
        period=plan["period"],
        kind="assessment",
        focus="training progress check"
        if plan.get("assessment_kind") == "progress"
        else "final warrior assessment",
        status="active",
        assessment_actor=plan.get("controller", plan["actor"]),
        destination=deepcopy(plan["location"]),
    )
    current.setdefault("personal_outings", []).append(row)
    from .assessment_acquaintance import reserve as reserve_contact

    reserve_contact(plan, identity, current, owner, game)
    time_slots.validate(current)
    activities._write(game, current)
    activities.read(game)
    return identity


def live(row, game, owner):
    if SCENES[row["case"]]["kind"] == "progress":
        from .training_checks import live as check_live

        return check_live(row, game, owner)
    plan = row["plan"]
    cat = owner.all_cats.get(plan["actor"])
    if clock(game) != plan["tick"]:
        return "This assessment belongs to an earlier week. End it before arranging a new assessment."
    if cat is not game.clan.your_cat or current_group(cat, game.clan) != plan["group"]:
        return (
            "The active character or Clan has changed. This assessment cannot continue."
        )
    mentor, assessor, _ = assessment_lead(cat, game, owner)
    if (
        mentor is None
        or assessor is None
        or mentor.ID != plan["mentor"]
        or assessor.ID != plan["assessor"]
    ):
        return "The assigned mentor or assessor has changed. End this session and arrange a new assessment."
    if any(
        identifier not in owner.all_cats
        or not wt_fit(owner.all_cats[identifier], game)
        or current_group(owner.all_cats[identifier], game.clan) != plan["group"]
        for identifier in plan["participants"]
    ):
        return "A participant can no longer continue safely. End this session and arrange another time."
    if row["case"] == "reported_hawk_hunt":
        from .assessment_risk_scenes import known_hawk_warning

        if known_hawk_warning(cat, assessor, owner, game) != plan.get("hawk_warning"):
            return "The local warning used for this assessment has changed. End this session for review before starting a different route."
    if row["case"] == "burrow_return_hunt":
        from .assessment_transport import qualified

        if not qualified(
            owner.all_cats.get(plan.get("helper_id")), plan["group"], game, owner
        ):
            return "The assigned prey-return partner can no longer continue. End the session for review."
    if row["case"] == "duty_focus_hunt":
        from .assessment_transport import qualified, read

        if not qualified(
            owner.all_cats.get(plan.get("helper_id")), plan["group"], game, owner
        ):
            return "The assigned relief observer can no longer supervise this assessment. End it for review."
        read(row)
    booking = next(
        (value for value in time_slots.personal(game) if value["id"] == row["booking"]),
        None,
    )
    if booking is None or booking["status"] != "active":
        return "The assessment’s time reservation is no longer active."
    return ""


def practice(cat, row, experience):

    from .training import PRACTICE, practice_records

    scene = SCENES[row["case"]]
    paths = {}
    for entry in row["log"]:
        step = next(item for item in scene["stages"] if item["id"] == entry["stage"])
        choice = next(item for item in step["choices"] if item["id"] == entry["choice"])
        if entry.get("check") and choice.get("check"):
            paths.setdefault(choice["check"]["skill"], []).append(
                entry["check"]["success"]
            )
    records = practice_records(cat)
    result = []
    cap = getattr(cat, "experience_levels_range", {}).get("master", (0, 321))[1]
    for path, attempts in sorted(paths.items()):
        matching = [
            skill
            for skill in (cat.skills.primary, cat.skills.secondary)
            if skill is not None
            and str(getattr(skill.path, "name", skill.path)).upper() == path
        ]
        skill = max(matching, key=lambda item: item.points, default=None)
        skill_cap = (
            getattr(skill, "point_range", (0, 29))[1] if skill is not None else 29
        )
        previous = records.get(path, {})
        points = max(
            previous.get("points", 0),
            min(skill_cap, skill.points if skill is not None else 0),
        )
        gained = max(0, min(skill_cap, points + (2 if any(attempts) else 1)) - points)
        practice_xp = min(cap, previous.get("experience", 0) + experience)
        records[path] = dict(
            previous,
            points=points + gained,
            experience=practice_xp,
            skill_cap=skill_cap,
            experience_cap=cap,
        )
        if skill is not None:
            skill.points = max(skill.points, points + gained)
        result.append(
            dict(
                path=path,
                gain=gained,
                points=points + gained,
                cap=skill_cap,
                experience_gain=practice_xp - previous.get("experience", 0),
            )
        )
    if paths:
        history_beginning(cat)[PRACTICE] = dict(schema=1, paths=records)
    return result


# The same words go into the apprentice's history and the assessor's account.
# Keep them separate from the scene definitions used by in-progress assessments.
_FIELD_NOTES = {
    "patient_bird": (
        "You waited for the bird to settle, and you knew when to let go.",
        "Wait for the bird to lower its head. Keep your claws in when you spring.",
    ),
    "measured_hunt": (
        "Two good chances, and you knew what to do with both of them.",
        "Show me two steady catches. Stick to the pounce you know, even when a flashier leap looks tempting.",
    ),
    "concealed_approach": (
        "All that cover and I still couldn’t pick you out. A good, controlled strike, too.",
        "Try the last stretch again. If you can see my eyes, I can probably see yours.",
    ),
    "sheltered_mouse": (
        "I’d have thought twice about a pounce in that tight a spot. You made it look easy.",
        "Look at how little room you’ve got under cover. Shorten your spring by half a tail-length.",
    ),
    "paired_bird": (
        "You gave your partner room to move. That’s how you bring down a bird together.",
        "Watch the gap between you. That’s where the bird will try to get through.",
    ),
    "independent_and_team": (
        "You can hunt alone and still make room for another cat when it counts.",
        "Let’s try both parts again. When you’re hunting together, leave your partner a clear run.",
    ),
    "watch_and_spar": (
        "You kept track of what was going on around you and kept your claws in. I’d want you beside me in a fight.",
        "Let me show you that move slowly. Watch my shoulders. They’ll give me away.",
    ),
    "recover_disturbed_hunt": (
        "It’s hard to settle back into a stalk once the cover stirs. You found your rhythm again.",
        "Once the cover’s stirred up, move on to fresh ground. Give yourself a breath before you stalk again.",
    ),
    "keep_working": (
        "You saw the hunt through. That’s what I’d ask of any warrior.",
        "One pounce isn’t the whole hunt. Take a breath, taste the air and pick up another trail.",
    ),
    "bank_fishing": (
        "That fish never stood a chance once it came within reach.",
        "Keep your weight on your hind paws. Wait for the fish to swim close enough to scoop.",
    ),
    "follow_practice_trail": (
        "You followed the trail all the way and gave the signal. I could count on you to find a lost Clanmate.",
        "Go back to the last place the scent was strong. Try a wider circle from there.",
    ),
    "return_ground_hunt": (
        "That was a tidy catch. It’s good to have you hunting with us again.",
        "Let’s stay on level ground. Try a shorter stalk and see how that feels.",
    ),
    "return_control": (
        "You kept your balance and stopped when you needed to. That’s all I wanted to see.",
        "We can try the movement slowly together. Find your balance before you shift your weight.",
    ),
    "solo_squirrel": (
        "You got between that squirrel and the tree. Clever hunting.",
        "Aim for the foot of the tree. That’s where the squirrel’s headed.",
    ),
    "solo_bird": (
        "You picked your moment and brought down a bird on your own.",
        "Watch the wings. If they’re already open, save your strength for the next chance.",
    ),
    "solo_route_hunt": (
        "I could send you out on that route alone and trust you to find us a meal.",
        "Take that route again at a walk. Where would you hide if you were a mouse?",
    ),
    "duty_focus_hunt": (
        "A vole and a blackbird in one outing! I’d be pleased to come home with that myself.",
        "Save the long stories for camp. I want to see you hunt a vole and a blackbird on the same outing.",
    ),
    "rabbit_intercept": (
        "Even a rabbit has a hard time outrunning a cat who knows where it’s going.",
        "Stay downwind and creep a little closer. Make it a short chase.",
    ),
    "grass_scent": (
        "You found a rabbit under all that grass. You’ve got a good nose.",
        "Stop at the edge of the grass and taste the air before you put a paw in.",
    ),
    "quiet_mouse": (
        "If a mouse can’t feel your paws coming, you’re doing something right.",
        "Set one paw down softly before you lift the next. A mouse can feel the ground tremble.",
    ),
    "land_prey_test": (
        "Two catches on dry land. You won’t go hungry when the water’s high.",
        "I’m looking for two catches on land. Even the smallest mouse counts.",
    ),
    "bank_squirrel": (
        "You caught that squirrel with your paws still on the bank. Well done.",
        "Stay on the bank. Cut across the squirrel’s path before it reaches the bark.",
    ),
    "mixed_skill_demonstration": (
        "You can feed your Clanmates and hold your own in a fight. I’m proud of you.",
        "Let’s take the hunt and the spar one at a time.",
    ),
    "cache_cooperation": (
        "You knew when to hunt alone and when to share the chase.",
        "Give the bird room to rise into your paws. On the rabbit hunt, leave your partner a clear path.",
    ),
    "reported_hawk_hunt": (
        "You took the warning seriously and still found prey under cover. That’s good hunting.",
        "Listen for the warning call. Stay under cover and wait for another bird.",
    ),
    "burrow_return_hunt": (
        "You let the rabbit come to you. Much better than getting your whiskers stuck down a hole.",
        "Wait downwind of the hole, with room to turn. Ask for help carrying a heavy catch.",
    ),
    "scheduled_route_hunt": (
        "You found prey even with the herb patrol due through here.",
        "Check where the herb patrol plans to go, then pick a quieter patch.",
    ),
    "passing_party_hunt": (
        "You found a fresh chance to hunt after the others passed through.",
        "Once the others have gone by, try fresh cover. The prey here will be listening for pawsteps.",
    ),
}


def _field_lesson(row, passed, outcome, goal):
    case = row["case"]
    if outcome == "withdrawn":
        return "We’ll leave it there. What you’ve done still counts. We can try again next week."
    if outcome == "recovery_review":
        return "I’m glad you spoke up. Let’s stop here and talk to the medicine cats before we try again."
    if outcome == "deferred":
        return "It’s been so cold even the mice are lying low. Let’s try again when there’s prey to find."
    if outcome == "boundary_breach":
        return "I know it’s hard to come home hungry. We still have to stay on our side of the boundary."
    if outcome == "safety":
        return {
            "reported_hawk_hunt": "Let the hawk have it. I’d sooner lose a bird than lose you.",
            "burrow_return_hunt": "Stay clear of that hole. If you can’t turn round in that tunnel, you can’t get out in a hurry.",
            "bank_fishing": "Stay where the bank is firm. If the fish swims out of reach, let it go.",
        }.get(case, "That’s enough for today. I want you back on your paws before we push any harder.")
    if outcome == "coordination":
        if case == "follow_practice_trail":
            return "How will the others know where you’ve gone if you don’t give the signal?"
        return "Before you split up, tell your partner which way to go. Give them a chance to answer."
    if row["evidence"].get("false_report") and not passed:
        if row["evidence"].get("claim_solo"):
            return "You had help with that catch. Give your partner some credit."
        return "Tell me what you know for certain. If you had to guess, say so. I won’t mind."
    if outcome == "observation":
        if case == "follow_practice_trail":
            return "Slow down at the crossing. Which way does the scent turn?"
        return "Walk me round the clearing again. Start at one edge and show me what you missed."
    if outcome == "control":
        if case == "mixed_skill_demonstration":
            return "Plant your paws before you counter. If you’re off balance, it’s harder to stop in time."
        return "When either of you calls a halt, you both stop. Let’s practise pulling back together."
    if outcome == "hunting_accuracy":
        return "I need to see two catches before I can put your name forward. Let’s work on the last spring."
    if outcome == "combat_accuracy":
        return "You’ve shown me you can hunt. Now keep your claws sheathed and wait for me to move before you counter."
    if goal:
        return _practice_lesson(case, goal, passed, row)
    praise, tip = _FIELD_NOTES[case]
    if passed:
        if case in ("sheltered_mouse", "solo_route_hunt", "bank_fishing", "grass_scent"):
            return praise + " You’re ready for your warrior ceremony."
        if case in ("watch_and_spar", "mixed_skill_demonstration", "return_control"):
            return praise + " You’re ready for your warrior name."
        return praise + " You’ve passed. I’ll put your name forward."
    if outcome == "judgment" and case == "measured_hunt":
        return "Stick to the pounce you know. If you miss, give yourself a breath and try fresh ground."
    if outcome == "judgment" and case == "mixed_skill_demonstration":
        return "Before you set out, tell me what you’re hunting for and where we’ll meet to spar."
    if outcome == "judgment" and case == "cache_cooperation":
        return "Before you head home, think back. Where did you leave the prey you meant to collect?"
    if case == "independent_and_team" and row["checks"].get("team", {}).get("success"):
        return "You can hunt with a partner. Let’s go back to the part you had to do on your own."
    return tip


def _practice_lesson(case, goal, passed, row):
    squirrel = case.startswith("squirrel_cutoff")
    if goal == "route_instructions":
        return "Good catch. Next time stick to the path we agreed on, so I know where to find you."
    if goal == "independent_hunt":
        return "You got it! Now let’s see you do that while I keep my muzzle shut."
    if squirrel:
        return (
            "You beat it to the trunk! Think you could do that again at the next tree?"
            if passed else "Where’s the squirrel going? Get to the trunk first and let it come to you."
        )
    if "understory" in case:
        if row["evidence"].get("judgment", 0) < 0:
            return "When the shrew stops, you stop. Wait until you hear it rustling again before you move."
        return (
            "That shrew never heard you coming. Let’s try it again in thicker cover."
            if passed else "Try stepping between the stems. Even a whisker brushing one can give you away."
        )
    if case == "progress_acquaintance":
        return (
            "You found your mouse. Think you could do that again with half the Clan walking past?"
            if passed else "If another cat distracts you, settle back into a crouch before you move."
        )
    return (
        "You got the mouse! Let’s see if you can do that twice in a row."
        if passed else "Crouch beside me. Feel how still your tail has to be before you spring?"
    )


def field_feedback(row, learner, assessor, passed, outcome, goal=None):
    if assessor is None or assessor.dead or (
        goal and row["plan"].get("observer") and row["evidence"].get("feedback", 0) < 0
    ):
        return f"{learner.name} finishes the lesson without a word of advice."
    lesson = _field_lesson(row, passed, outcome, goal)
    return f'{assessor.name} tells {learner.name}, “{lesson}”'


LESSON_HABITS = {
    "concealed_approach": ("strike", "wait", "stability", 1,
        "You let a heartbeat pass before you spring. Funny how easy it is to wait now."),
    "sheltered_mouse": ("catch", "low", "stability", 1,
        "Even under those branches, you had time to put each paw just where you wanted it."),
    "patient_bird": ("intercept", "controlled", "aggression", -1,
        "You can still feel the bird’s heart fluttering against your pads. You’re glad you let it go."),
    "watch_and_spar": ("report", "accurate", "sociability", 1,
        "You spoke up before anyone had to ask twice. It felt good to have the others listen."),
    "progress_hunt": ("return", "account", "lawfulness", 1,
        "You told it all, right down to where you put your paws. There’s a comfort in that."),
}


def take_after_mentor(cat, mentor, row, when):
    from dialogue.voices import disposition

    plan = row["plan"]
    habit = LESSON_HABITS.get(row["case"])
    if (not habit or not mentor or mentor.dead or cat.dead or mentor is cat
            or plan.get("observer") or row.get("npc_controlled")
            or cat.mentor != mentor.ID or plan["mentor"] != mentor.ID
            or plan["assessor"] != mentor.ID or mentor.ID not in plan["participants"]
            or plan["actor"] != cat.ID or row["evidence"].get("false_report")
            or disposition(cat, mentor) not in ("close", "devoted", "respectful")
            or disposition(mentor, cat) in ("guarded", "hostile")):
        return None
    stage, move, facet, step, thought = habit
    if not any(part["stage"] == stage and part["choice"] == move for part in row["log"]):
        return None
    traits = getattr(cat, "personality", None)
    before = getattr(traits, facet, None)
    model = getattr(getattr(mentor, "personality", None), facet, None)
    if (type(before) is not int or type(model) is not int or (model - before) * step <= 0
            or not callable(getattr(cat.history, "add_facet_mentor_influence", None))):
        return None
    memories = history_beginning(cat).setdefault("ww_mentor_habits", {})
    if not isinstance(memories, dict) or facet in memories:
        return None
    setattr(traits, facet, before + step)
    cat.history.add_facet_mentor_influence(mentor.ID, facet, step)
    memories[facet] = dict(mentor=mentor.ID, tick=when, case=row["case"], change=step)
    return f"{thought} You’re starting to take after {mentor.name}."


def complete(row, passed, outcome, game, owner, event_factory, *, defer_group=False):
    from wilder_worlds_core.leadership_journey import change
    from wilder_worlds_core.life_events import brook_record_life

    plan = row["plan"]
    cat = owner.all_cats[plan["actor"]]
    assessor = owner.all_cats.get(plan["assessor"])
    scene = SCENES[row["case"]]
    now = clock(game)
    progress = scene["kind"] == "progress"
    earned = sum(
        value.get("quantity", 1)
        for value in row["checks"].values()
        if value["success"] and value["prey"] is not None and value.get("food", True)
    )
    from .assessment_cache import finish as finish_cache

    cached = finish_cache(row)
    if cached is not None:
        earned = max(0, earned - cached["unreturned"])
    unreturned_prey = (
        earned
        if scene.get("requires_prey_return") and not row["evidence"].get("prey_return")
        else 0
    )
    earned -= unreturned_prey
    if current_group(cat, game.clan) != plan["group"]:
        earned = 0
    from .assessment_transport import finish as finish_transport

    transport = finish_transport(row, game, owner)
    delivered = (
        transport["quantity"] if transport and transport["status"] == "delivered" else 0
    )
    if transport and transport["status"] == "unreturned":
        earned = max(0, earned - transport["quantity"])
    progress_goal = None
    if progress and outcome != "withdrawn":
        key = (
            "quiet_stalk"
            if not passed
            else "independent_hunt"
            if row["evidence"].get("guidance", 0) > 0
            else "route_instructions"
            if row["evidence"].get("judgment", 0) < 0
            else "repeat_consistently"
        )
        description = {
            "quiet_stalk": "a quiet approach and balanced pounce",
            "independent_hunt": "hunting without reminders",
            "route_instructions": "following the agreed route",
            "repeat_consistently": "repeating the technique consistently",
        }[key]
        description = scene.get("progress_goals", {}).get(key, description)
        progress_goal = dict(
            mentor=plan["mentor"], goal=key, description=description, week_tick=now
        )
        if plan["mentor"] != plan["assessor"]:
            progress_goal["assessor"] = plan["assessor"]
        history_beginning(cat).setdefault(
            ASSESSMENT_HISTORY, dict(attempts=[], passed=False)
        )["progress_goal"] = progress_goal
    closing = field_feedback(
        row, cat, assessor, passed, outcome,
        progress_goal["goal"] if progress_goal else None,
    )
    accounts = [
        step["account"] + " " + step["check"]["text"]
        if step.get("check")
        else step["account"]
        for step in row["log"]
    ]
    text = (
        f"{cat.name} completes the "
        + ("practice hunt. " if progress else "warrior assessment. ")
        + " ".join(accounts)
        + " "
        + closing
    )
    if outcome == "withdrawn":
        text = (
            f"{cat.name} ends the "
            + ("training check" if progress else "warrior assessment")
            + " early. "
            + " ".join(accounts)
            + " "
            + closing
        )
    elif outcome == "recovery_review":
        text = (
            f"{cat.name} pauses the warrior assessment for a recovery review. "
            + " ".join(accounts)
            + " "
            + closing
        )
    cap = getattr(cat, "experience_levels_range", {}).get("master", (0, 321))[1]
    before = cat.experience
    amount = (4 if progress else 6) if passed else 2 if row["log"] else 0
    cat.experience = max(before, min(cap, before + amount))
    gain = cat.experience - before
    skill_practice = practice(cat, row, amount)
    remaining_prey = max(0, earned - delivered)
    if (
        not defer_group
        and remaining_prey
        and getattr(game.clan, "freshkill_pile", None) is not None
    ):
        game.clan.freshkill_pile.add_freshkill(remaining_prey)
    changes = {}
    if assessor is not None and assessor is not cat and not assessor.dead:
        effects = (
            (("trust", -2), ("respect", -1))
            if outcome in ("boundary_breach", "control", "safety")
            or row["evidence"].get("false_report", 0)
            else (("trust", 1), ("respect", 2 if passed else 1))
        )
        if (
            progress
            and not plan.get("observer")
            and row["evidence"].get("feedback", 0) < 0
        ):
            effects = (("trust", -1),)
        changes = change(assessor, cat, effects, closing)
    text += f" Experience gained: {gain}."
    for item in skill_practice:
        label = {"HUNTER": "Hunting", "FIGHTER": "Fighting", "SENSE": "Observation"}[
            item["path"]
        ]
        text += f" {label} practice: +{item['gain']} ({item['points']}/{item['cap']} points)."
    if earned:
        text += (
            f" Prey secured: {earned}."
            if defer_group
            else f" Prey brought back: {earned}."
        )
    if transport:
        carrier = plan["names"][transport["carrier"]]
        text += (
            " " + carrier + " delivered the first vole during the outing."
            if delivered
            else " The vole taken by "
            + carrier
            + " was not recorded as returned to the Clan."
        )
    if cached is not None and cached["unreturned"]:
        text += (
            " The "
            + cached.get("prey", "vole")
            + " left at its storage place is not counted as prey brought back."
        )
    if unreturned_prey:
        text += " The caught rabbit was not brought back and is not added to the Clan’s food."
    if changes:
        text += (
            " "
            + str(assessor.name)
            + " toward "
            + str(cat.name)
            + ": "
            + ", ".join(
                f"{key} {amount:+g}" for key, amount in changes.items() if amount
            )
            + "."
        )
    helper_response = {}
    helper_learner_response = {}
    helper = owner.all_cats.get(plan.get("helper_id"))
    if (
        row["case"] == "burrow_return_hunt"
        and helper is not None
        and not helper.dead
        and row["evidence"].get("helper_aid")
        and earned
    ):
        context = (
            str(cat.name)
            + " and "
            + str(helper.name)
            + " shared the return of the rabbit caught during the assessment."
        )
        helper_response = change(helper, cat, (("trust", 1), ("respect", 1)), context)
        helper_learner_response = change(
            cat, helper, (("trust", 1), ("respect", 1)), context
        )
        for first, second, delta in (
            (helper, cat, helper_response),
            (cat, helper, helper_learner_response),
        ):
            if delta:
                text += (
                    " "
                    + str(first.name)
                    + " toward "
                    + str(second.name)
                    + ": "
                    + ", ".join(
                        f"{key} {amount:+g}" for key, amount in delta.items() if amount
                    )
                    + "."
                )
    if (
        row["case"] == "cache_cooperation"
        and helper is not None
        and not helper.dead
        and "shared_rabbit" in row["checks"]
    ):
        if row["evidence"].get("claim_solo", 0):
            helper_response = change(
                helper,
                cat,
                (("trust", -2), ("respect", -1)),
                str(cat.name)
                + " claimed the shared hunting work without acknowledging "
                + str(helper.name)
                + ".",
            )
        elif row["evidence"].get("teamwork", 0) > 0:
            context = (
                str(cat.name)
                + " and "
                + str(helper.name)
                + " coordinated their roles during the assessment hunt."
            )
            helper_response = change(
                helper, cat, (("trust", 1), ("respect", 1)), context
            )
            helper_learner_response = change(
                cat, helper, (("trust", 1), ("respect", 1)), context
            )
        else:
            helper_response = change(
                helper,
                cat,
                (("trust", -1),),
                str(cat.name)
                + " crossed "
                + str(helper.name)
                + "’s hunting line instead of coordinating the approach.",
            )
        for first, second, delta in (
            (helper, cat, helper_response),
            (cat, helper, helper_learner_response),
        ):
            if delta:
                text += (
                    " "
                    + str(first.name)
                    + " toward "
                    + str(second.name)
                    + ": "
                    + ", ".join(
                        f"{key} {amount:+g}" for key, amount in delta.items() if amount
                    )
                    + "."
                )
    if (
        row["evidence"].get("peer_blame", 0) > 0
        and helper is not None
        and not helper.dead
    ):
        helper_response = change(
            helper,
            cat,
            (("trust", -2), ("comfort", -1)),
            "The apprentice blamed their assigned partner rather than discussing how to recover from the disturbed hunt.",
        )
        if helper_response:
            text += (
                " "
                + str(helper.name)
                + " toward "
                + str(cat.name)
                + ": "
                + ", ".join(
                    f"{key} {amount:+g}"
                    for key, amount in helper_response.items()
                    if amount
                )
                + "."
            )
    if (
        row["case"] == "duty_focus_hunt"
        and row["evidence"].get("focus", 0)
        and helper is not None
        and not helper.dead
    ):
        focused = (
            row["evidence"]["focus"] > 0
            or row["evidence"].get("second_approach", 0) > 0
        )
        context = (
            "The apprentice returned to the assigned hunt after the check-in."
            if focused
            else "The apprentice stayed distracted after the check-in during the assigned hunt."
        )
        helper_response = change(
            helper,
            cat,
            (("trust", 1), ("respect", 1)) if focused else (("respect", -1),),
            context,
        )
        helper_learner_response = change(
            cat,
            helper,
            (("like", 1), ("comfort", 1)),
            "The apprentice and relief observer exchanged a check-in during the assigned hunt.",
        )
        for first, second, delta in (
            (helper, cat, helper_response),
            (cat, helper, helper_learner_response),
        ):
            if delta:
                text += (
                    " "
                    + str(first.name)
                    + " toward "
                    + str(second.name)
                    + ": "
                    + ", ".join(
                        f"{key} {amount:+g}" for key, amount in delta.items() if amount
                    )
                    + "."
                )
    wait = 1 if outcome in ("withdrawn", "deferred", "recovery_review") else 4
    learner_response = {}
    if (
        progress
        and plan.get("observer")
        and row["evidence"].get("feedback", 0)
        and assessor is not None
        and assessor is not cat
    ):
        supportive = row["evidence"].get("feedback", 0) > 0
        learner_response = change(
            cat,
            assessor,
            (("trust", 1), ("comfort", 1))
            if supportive
            else (("trust", -1), ("comfort", -1)),
            "The training check ended with specific feedback."
            if supportive
            else "The training check ended without discussing a useful next step.",
        )
        if learner_response:
            text += (
                " "
                + str(cat.name)
                + " toward "
                + str(assessor.name)
                + ": "
                + ", ".join(f"{k} {v:+g}" for k, v in learner_response.items() if v)
                + "."
            )
    result = dict(
        moon=int(game.clan.age),
        week_tick=now,
        mentor=plan["mentor"],
        assessor=plan["assessor"],
        assessor_reason=plan["assessor_reason"],
        passed=passed,
        task=scene["title"],
        case=row["case"],
        outcome=outcome,
        text=text,
        manual=not row.get("npc_controlled", False),
        choices=deepcopy(row["log"]),
        experience_gain=gain,
        skill_practice=skill_practice,
        prey=earned,
        retry_week_tick=now + wait,
        relationship_changes=changes,
        training_check=progress,
        controller=plan.get("controller", plan["actor"]),
        learner_response=learner_response,
        helper_response=helper_response,
    )
    if helper_learner_response:
        result["helper_learner_response"] = helper_learner_response
    if transport is not None:
        result["prey_transport"] = deepcopy(transport)
    if cached is not None:
        result["cache_return"] = deepcopy(cached)
    from .assessment_acquaintance import (
        CASE as acquaintance_case,
        finish as finish_contact,
    )

    if row["case"] == acquaintance_case:
        result["feedback"] = closing
        finish_contact(row, result, owner, game)
    if scene.get("requires_prey_return"):
        result["prey_return"] = dict(
            returned=earned,
            unreturned=unreturned_prey,
            helper=helper.ID
            if helper is not None and row["evidence"].get("helper_aid") and earned
            else None,
        )
    from .assessment_setbacks import record as record_setback

    record_setback(row, result, owner, game)
    from .assessment_route_traffic import finish as finish_traffic

    traffic_account = finish_traffic(row, result)
    if traffic_account:
        text += " " + traffic_account
        result["text"] = text
    from .assessment_passing_party import finish as finish_passing

    finish_passing(row, result)
    if row["case"] == "reported_hawk_hunt":
        result["hazard_warning"] = deepcopy(plan["hawk_warning"])
    observations = {
        key: list(value["witnesses"])
        for key, value in row["checks"].items()
        if "witnesses" in value
    }
    if observations:
        result["observation_sources"] = observations
    from .assessment_news import exercise_attempts

    result["exercise_attempts"] = exercise_attempts(row)
    if passed and cat is game.clan.your_cat and not defer_group:
        memory = take_after_mentor(cat, assessor, row, now)
        if memory:
            result["personal_lesson"] = memory
    if progress_goal is not None:
        result["progress_goal"] = deepcopy(progress_goal)
    if outcome == "recovery_review" and plan.get("recovery_source") is not None:
        from wilder_worlds_core.recovery_history import request_review

        request_review(cat, game, plan["recovery_source"], row["booking"])
    if progress and plan.get("controller", plan["actor"]) != cat.ID:
        history_beginning(cat).setdefault(
            ASSESSMENT_HISTORY, dict(attempts=[], passed=False)
        ).setdefault("progress_checks", []).append(deepcopy(result))
    if defer_group:
        result["feedback"] = closing
        return result
    from .assessment_news import record as record_account

    record_account(
        cat,
        assessor,
        [owner.all_cats[i] for i in plan["participants"]],
        result,
        row["booking"],
        owner,
        game,
        feedback=closing,
    )
    value = deepcopy(activities.current(game))
    if value:
        booking = next(
            (
                value
                for value in value.get("personal_outings", [])
                if value["id"] == row["booking"]
            ),
            None,
        )
        if booking is not None:
            booking.update(
                status="completed",
                summary=escape(text),
                assessment_result=deepcopy(result),
            )
        activities._write(game, value)
    from .assessment_reports import on_return

    report = on_return(cat, assessor, row["booking"], owner, game)
    if report:
        text += " " + report["text"]
        result["text"] = text
        result["leadership_report"] = {
            key: report[key] for key in ("id", "recipient", "reporter", "detail")
        }
        if value and booking is not None:
            booking.update(summary=escape(text), assessment_result=deepcopy(result))
            activities._write(game, value)
    people = [owner.all_cats[i] for i in plan["participants"] if i in owner.all_cats]
    involved = [person.ID for person in people] + (
        [report["recipient"]] if report else []
    )
    from .assessment_acquaintance import public_result, involved as contact_involved

    involved += contact_involved(row)
    from .assessment_route_traffic import references as traffic_references

    involved += traffic_references(row)
    game.cur_events_list.append(
        event_factory(
            text,
            ["patrol"] if progress else ["ceremony"],
            list(dict.fromkeys(involved)),
        )
    )
    for person in people:
        account = public_result(row, result, person, owner)
        history_beginning(person).setdefault(
            "brook_warrior_assessment_records", []
        ).append(dict(apprentice=cat.ID, **account))
    shared = public_result(row, result, assessor, owner, shared=True)
    brook_record_life(
        people,
        int(game.clan.age),
        str(game.clan.name),
        "Training progress check" if progress else "Warrior assessment",
        shared["text"],
        dict(ww_tick=now, case=row["case"], outcome=outcome, assessor=plan["assessor"]),
        key=row["booking"],
        recipients=[person.ID for person in people],
    )
    return result


def register(core, *, owner, rng, event_factory, readiness):
    def preview():
        cat = core_game().clan.your_cat
        game = core_game()
        from .training_cohort import pending, preview as group_preview

        current = choices.session(cat)
        if pending(current):
            return group_preview(current, owner, game)
        value = opportunity(cat, game, owner, readiness)
        if value["session"] is not None and value["session"]["status"] == "active":
            value["interrupted"] = live(value["session"], game, owner)
        if value["session"] is None or value["session"]["status"] != "active":
            if not value["reason"]:
                if value["session"] is not None:
                    value["previous"] = value["session"]
                    value["session"] = None
                try:
                    value["plan"] = plan(cat, game, owner, readiness)
                except ValueError as error:
                    value["reason"] = str(error)
        return value

    def core_game():
        from scripts.game_structure import game

        return game

    def start(expected):
        game = core_game()
        cat = game.clan.your_cat
        return choices.begin(
            cat,
            game,
            owner,
            plan(cat, game, owner, readiness),
            expected,
            rng=rng,
            readiness=readiness,
            reserve=lambda value: reserve(game, owner, value),
        )

    def finish(row, passed, outcome):
        game = core_game()
        if row["plan"].get("cohort_check"):
            from .training_cohort import complete as group_complete

            return group_complete(
                row,
                passed,
                outcome,
                owner,
                game,
                event_factory,
                rng=rng,
                single=lambda value, success, result: complete(
                    value, success, result, game, owner, event_factory, defer_group=True
                ),
            )
        return complete(row, passed, outcome, game, owner, event_factory)

    def answer(revision, choice):
        game = core_game()
        cat = game.clan.your_cat
        from .assessment_transport import act
        from .assessment_acquaintance import act as contact_act
        from .assessment_passing_party import act as passing_act

        def actions(row, step, selected):
            act(row, step, selected, game, owner)
            contact_act(row, step, selected, game, owner, rng)
            passing_act(row, step, selected, game, owner)

        return choices.choose(
            cat,
            game,
            owner,
            revision,
            choice,
            rng=rng,
            live=lambda row: live(row, game, owner),
            complete=finish,
            act=actions,
        )

    def stop(revision):
        game = core_game()
        cat = game.clan.your_cat
        return choices.withdraw(cat, game, owner, revision, rng=rng, complete=finish)

    for name, callback in (
        ("assessment-preview", preview),
        ("assessment-begin", start),
        ("assessment-choose", answer),
        ("assessment-withdraw", stop),
    ):
        core.provide("the-warriors-path", "the-warriors-path." + name, callback)
    from . import training_checks
    from .training_cohort import begin_next, end as end_group

    core.provide(
        "the-warriors-path",
        "the-warriors-path.progress-next",
        lambda expected: begin_next(owner, core_game(), expected, rng=rng),
    )
    core.provide(
        "the-warriors-path",
        "the-warriors-path.progress-end-group",
        lambda revision: end_group(
            owner, core_game(), event_factory, revision, rng=rng
        ),
    )
    core.provide(
        "the-warriors-path",
        "the-warriors-path.progress-preview",
        lambda identifier, revision: training_checks.preview(
            owner, core_game(), identifier, revision
        ),
    )
    core.provide(
        "the-warriors-path",
        "the-warriors-path.progress-begin",
        lambda identifier, revision, expected: training_checks.begin(
            owner,
            core_game(),
            identifier,
            revision,
            expected,
            rng=rng,
            readiness=readiness,
        ),
    )
    core.provide(
        "the-warriors-path",
        "the-warriors-path.assessment-important",
        lambda game: important(game.clan.your_cat, game, owner, readiness),
    )

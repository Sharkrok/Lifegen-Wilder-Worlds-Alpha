from collections import defaultdict
from wilder_worlds_core.services import rank, optional_callback
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import member, shunned
from wilder_worlds_core.residence_resources import clan_store_key


def medicine_team(cats, destination, *, game=None):
    away = (
        optional_callback(game, "native.camp.away_on_journey")
        if game is not None
        else None
    )
    return [
        cat
        for cat in cats
        if member(cat, destination)
        and not shunned(cat, destination)
        and not getattr(cat.status, "is_lost", lambda group: False)(destination)
        and rank(cat) in ("medicine cat", "medicine cat apprentice")
        and not cat.not_working()
        and getattr(cat, "in_camp", True)
        and (away is None or not away(cat))
    ]


def clinic_store(game, destination):
    if destination not in groups(game.clan):
        raise ValueError("The receiving medicine den is unavailable.")
    supply = game.clan.herb_supply
    return supply, supply.PLAYER_CLAN_KEY if destination == "1" else clan_store_key(
        destination
    )


def growing_herbs(game, destination, medics, herbs):
    safe = (
        "marigold",
        "catmint",
        "burdock",
        "thyme",
        "poppy",
        "plantain",
        "juniper",
        "mallow",
        "tansy",
        "goldenrod",
    )
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "beyond-the-borders.herb-sites"
    if runtime is not None and capability in runtime.capabilities:
        collector = next(cat for cat in medics if rank(cat) == "medicine cat")
        sites = runtime.get(capability)(collector, list(herbs))
    else:
        clan = groups(game.clan)[destination]
        biome = (
            getattr(clan, "override_biome", None)
            or getattr(clan, "biome", None)
            or game.clan.biome
        )
        sites = [(dict(id=None, biome=str(biome).casefold()), list(herbs))]
    season = game.clan.current_season.casefold()
    available = {}
    for site, pool in sites:
        biome = str(site["biome"]).casefold()
        for herb in safe:
            rarity = herbs.get(herb, {}).get("rarity", {}).get(biome, {}).get(season, 7)
            if herb in pool and type(rarity) in (int, float) and 0 <= rarity < 6:
                available.setdefault(herb, []).append(
                    dict(site=site["id"], biome=biome)
                )
    return available


def prepare(task, trial, medics, game, herbs):
    if not any(rank(cat) == "medicine cat" for cat in medics):
        return False
    supply, identifier = clinic_store(game, str(trial["destination"]))
    available = growing_herbs(game, str(trial["destination"]), medics, herbs)
    requested = task.get("requested_herbs")
    if requested is not None and (
        not isinstance(requested, dict)
        or not requested
        or any(
            not isinstance(name, str)
            or name not in herbs
            or type(amount) is not int
            or amount < 1
            for name, amount in requested.items()
        )
    ):
        raise ValueError("The saved medicine-den herb request needs review.")
    if requested and not set(requested) <= set(available):
        return False
    if not task.get("requested_herbs"):
        if len(available) < 2:
            return False
        stored = supply._storage_groups.get(identifier, {})
        collected = supply._collected_groups.get(identifier, {})
        stock = {
            herb: sum(stored.get(herb, [])) + collected.get(herb, 0)
            for herb in available
        }
        ordered = sorted(available, key=lambda herb: (stock[herb], herb))
        task["requested_herbs"] = {herb: 2 for herb in ordered[:2]}
        task["request_moon"] = game.clan.age
    task["requested_herb_sources"] = {
        herb: available[herb] for herb in task["requested_herbs"]
    }
    task["medicine_cat_ids"] = [cat.ID for cat in medics]
    task["medicine_cat_names"] = [str(cat.name) for cat in medics]
    return True


def story(task, incoming, leader, trial, owner, game, rng):
    passed = bool(task.get("passed"))
    chance = max(0.01, float(task.get("success_chance", 0.9)))
    roll = float(task.get("performance_roll", 0.5))
    margin = chance - roll
    grade = (
        "exceptional"
        if passed and roll / chance <= 0.2
        else "barely"
        if passed and roll / chance >= 0.85
        else "steady"
        if passed
        else "narrow_failure"
        if margin > -0.08
        else "failure"
    )
    task["performance"] = grade
    name = str(incoming.name)
    judge = str(leader.name) if leader else "the supervising leader"
    if task["id"] == "herbs":
        from .joining_field_story import context

        _, teachers, _ = context(task, incoming, leader, trial)
        requested = task.get("requested_herbs", {})
        items = " and ".join(
            f"{ {1: 'one', 2: 'two'}.get(amount, amount)} {'bundle' if amount == 1 else 'bundles'} of {herb.replace('_', ' ')}"
            for herb, amount in requested.items()
        )
        guide = task["attendance"]["source"]["names"][task["medicine_cat_ids"][0]]
        text = (
            f"{name} goes out with {teachers} to gather {items}. "
            f'“Stay close,” {guide} says. “I’ll show you what to look for.”'
        )
        outcomes = {
            "exceptional": f'“We’ll need more room in the den!” {guide} laughs as {name} lays out more than the den asked for.',
            "steady": f'Back in the den, {guide} sniffs each bundle and purrs. “Just what we needed. Let’s put these away.”',
            "barely": f'{guide} picks out the bruised stems and counts again. “Just enough, {name}.”',
            "narrow_failure": f'{name} sorts through the damaged stems with {guide}. “We can use these, but it’s less than we need.”',
            "failure": f'{guide} nudges the wilted stems aside. “We can’t use these. Let me show you what to look for.”',
        }
        text += " " + outcomes[grade]
        delivered = {
            herb: amount + 2
            if grade == "exceptional"
            else amount
            if passed
            else max(0, amount - 1)
            if grade == "narrow_failure"
            else 0
            for herb, amount in requested.items()
        }
        if "herbs_delivered" not in task:
            supply, identifier = clinic_store(game, str(trial["destination"]))
            collected = supply._collected_groups.setdefault(
                identifier, defaultdict(int)
            )
            for herb, amount in delivered.items():
                collected[herb] = collected.get(herb, 0) + amount
            task["herbs_delivered"] = delivered
            task["herb_delivery_group"] = str(trial["destination"])
    else:
        from .joining_field_story import story as field_story

        text = field_story(task, incoming, leader, trial, grade)
        if task["id"] == "tracking":
            text += trail_identity(task, incoming, owner, game)
    period = task["attendance"]["source"]["period"]
    text = f"{period.title()} · {task['location']['name']}\n{text}"
    if passed:
        praise = {
            "prey": "You’ve put food in hungry bellies.",
            "herbs": "The medicine den has what it asked for.",
            "boundary": "I can trust you to mark our borders.",
            "patrol": "You got your patrol through safely.",
            "night_watch": "You held your post through a long night.",
            "tracking": "You followed the trail without starting a fight.",
            "fox": "You drove the fox off.",
            "flood": "Now we know a safe way out.",
            "defense": "You gave the others time to get clear.",
        }[task["id"]]
        verdict = {
            "exceptional": f"{praise} You’ve more than earned a pass.",
            "steady": f"{praise} You’ve passed.",
            "barely": f"It was close, but you passed. {praise}",
        }[grade]
    else:
        advice = {
            "prey": "We needed a catch for the pile.",
            "herbs": "We’re still short of herbs.",
            "boundary": "Missing a mark could put us across the wrong border.",
            "patrol": "A patrol needs a path all the way through.",
            "night_watch": "I need to know what happens for the whole watch.",
            "tracking": "We still don’t know where that trail leads.",
            "fox": "We still have a fox on our border.",
            "flood": "We’re still looking for a way past the water.",
            "defense": "Wait until the last cat’s clear before you fall back.",
        }[task["id"]]
        verdict = (f"You nearly had it. {advice} I can’t pass you this time."
                   if grade == "narrow_failure" else f"{advice} I can’t pass you on this trial.")
    text += f'\n{judge} tells {name}, “{verdict}”'
    if task.get("injured"):
        from .joining_injuries import text as injury_text

        text += injury_text(task, incoming, leader, trial)
    return text


def trail_identity(task, incoming, owner, game):

    fact = task.get("opportunity", {})
    scent = fact.get("scent_source")
    rogue = fact.get("rogue_source")
    if rogue is not None:
        from wilder_worlds_core.rogue_tracks import validate as validate_rogue

        scent = validate_rogue(rogue)
    if scent is None:
        return ""
    from wilder_worlds_core.border_marks import familiar
    from wilder_worlds_core.cat_recognition import knows_name
    from wilder_worlds_core.hearing_jurisdiction import current_group

    if rogue is None:
        from wilder_worlds_core.outsider_scent_sources import validate

        scent = validate(scent)
    subject = owner.all_cats.get(scent["subject"])
    recognized = bool(
        task["passed"] and subject is not None and familiar(incoming, subject, game)
    )
    named = bool(
        recognized
        and knows_name(incoming, subject, current_group(incoming, game.clan), game)
    )
    identified = scent["identified"] or named
    task["trail_identity"] = dict(
        source=scent["id"],
        subject=scent["subject"],
        identified=identified,
        recognized=recognized,
        basis="report" if scent["identified"] else "scent" if named else "unidentified",
    )
    if not identified:
        if recognized:
            return " The scent is familiar, but the cat who left it remains unnamed."
        return " The cat who left the reported scent remains unidentified."
    task["trail_identity"]["name"] = scent["subject_name"]
    if scent["identified"]:
        return (
            " The original report identifies the scent as "
            + scent["subject_name"]
            + "’s."
        )
    return (
        " Following the trail, "
        + str(incoming.name)
        + " recognizes "
        + scent["subject_name"]
        + "’s scent."
    )

"""The timetable shows what a Clanmate could reasonably learn in camp."""
from copy import deepcopy
from html import escape
from random import Random

from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.services import history_beginning, rank
from . import activities, time_slots

ABSENCES = "ww_noticed_absences"
SOCIAL = {
    "Grooming": (
        "pick burrs out of each other’s fur",
        "take turns washing the backs of each other’s ears",
        "take turns smoothing down a particularly stubborn tuft of fur",
        "pause between licks to spit out bits of moss",
        "finish washing just as a breeze scatters dust over both of them",
    ),
    "Sharing stories": (
        "compare the most embarrassing ways they’ve lost a catch",
        "swap stories about the first time they saw snow",
        "try to outdo each other with tales of enormous prey",
        "trade ghost stories until a rustle makes them both jump",
        "act out a hunting story, taking turns playing the mouse",
    ),
    "Watching the sky": (
        "lie side by side, watching the sky through a gap in the branches",
        "try to decide which way the clouds are moving",
        "watch a bank of clouds creep over the treetops",
        "tip their heads back to follow a distant flock of birds",
        "look for shapes in the clouds until their necks ache",
    ),
    "Nest making": (
        "bring in fresh moss and divide it between the nests",
        "tease the last thorns out of a bundle of bedding",
        "weave a rim of long grass around a nest",
        "shake out the old bedding and send loose feathers flying",
        "work together to patch a thin spot in a nest",
    ),
}

# The player can choose to share stories. Give the invited cat the last word.
STORIES = {
    "quiet": (
        "You tell {cat} about a hunt that went wrong. “I thought I was the only one who did that.”",
        "{cat} starts so softly you have to lean in. By the end of the story, you’re both holding back purrs.",
        "You wait while {cat} searches for the right words. “It was so still I could hear the mouse chewing.”",
        "“Promise you won’t tell?” {cat} waits for your nod before admitting what made that awful noise in the dark. “My own belly.”",
        "You think {cat} has finished. Then a whisker brushes your ear. “And the whole time, the vole was sitting on my tail.”",
    ),
    "blunt": (
        "“You let it get away?” {cat} snorts. You point out that the mouse in the last story escaped too.",
        "“That’s a terrible ending.” You invite {cat} to do better. By the time the story ends, the mouse has chased off a fox.",
        "You get as far as the part about the badger. “Hang on,” {cat} cuts in. “How close were you to its den?”",
        "“I fell in. There. Are you happy?” You’re trying so hard to keep a straight face that {cat} starts laughing first.",
        "{cat} challenges you to tell the whole story without stretching the truth. It turns out to be a very short story.",
    ),
    "wry": (
        "“That rabbit was bigger than you.” {cat} eyes your paws. “Well, bigger than your toes, at least.”",
        "{cat} plays the part of a very dignified heron. Then you ask what happened when the frog jumped.",
        "You lose your place when {cat} supplies a squeak for every mouse in the story.",
        "“And that,” {cat} finishes, “is why you check which end of the hedgehog you’re sniffing.”",
        "You tell {cat} about a narrow escape. “I’d like to hear the vole’s side of this.”",
    ),
    "plain": (
        "“Did you ever try to catch a snowflake on your tongue?” {cat} asks. “The first one I caught went straight up my nose.”",
        "“I can still smell the rain when I think about it.” {cat} shows you how the tracks vanished, one pawprint at a time.",
        "{cat} tells you a ghost story. Halfway through, a rustle behind you makes you both jump.",
        "You take turns telling a story, one sentence each. Somehow you and {cat} end up trying to get a fish down from a tree.",
        "You draw the winding path of a mouse in the dust. {cat} taps the very spot where you lost the trail. “Here?”",
    ),
}


def shared_words(row):
    options = SOCIAL[row["focus"]]
    turn = row["tick"] + time_slots.PERIODS.index(row["period"])
    if row["focus"] == "Watching the sky" and row["period"] == "night":
        options = ("watch the stars appear between the clouds", "trace the curve of Silverpelt with their tails",
                   "lie close together, watching the moon", "look for the first star to break through the clouds",
                   "argue good-naturedly over which star shines brightest")
    return options[turn % len(options)]


def visible(row, actor, group):
    if row.get("private") or row["kind"] in ("meeting", "date", "df"):
        return row["leader"] == actor.ID
    return group is not None and (row["group"] == group or actor.ID in row["participants"])


def hidden_times(cat, now):
    root = getattr(getattr(cat, "history", None), "beginning", None) or {}
    if not isinstance(root, dict):
        return set()
    pairs = root.get("brook_cross_pairs", {})
    visits = [root.get("ww_private_war_meeting")]
    if isinstance(pairs, dict):
        visits.extend(pair.get("ww_npc_weekly_contact") for pair in pairs.values()
                      if isinstance(pair, dict) and isinstance(pair.get("cats"), list) and cat.ID in pair["cats"])
    return {visit["period"] for visit in visits if isinstance(visit, dict)
            and visit.get("tick") == now and visit.get("period") in time_slots.PERIODS}


def reserved_times(cat, game, appointments, now):
    if cat is game.clan.your_cat:
        return []
    busy = {row["period"] for row in appointments}
    hidden = hidden_times(cat, now)
    result = []
    for period in time_slots.PERIODS:
        if period in busy:
            continue
        sleep = False
        if period not in hidden:
            if period not in ("dusk", "night"):
                continue
            old = getattr(cat, "moons", 0) >= 120 or rank(cat) == "elder"
            full = period == "night" and {"dawn", "daytime", "dusk"} <= busy
            roll = Random(f"{cat.ID}:{now}:{period}").random()
            if (old or full) and roll < (.8 if full else .45):
                sleep = True
            elif roll >= .025 or rank(cat) != "warrior":
                continue
        result.append(dict(id=f"away|{now}|{cat.ID}|{period}", participants=[cat.ID],
                           kind="rest", status="planned", period=period, tick=now,
                           focus="sleep" if sleep else "another commitment",
                           asleep=sleep, unaccounted=not sleep, alone=not sleep and period not in hidden))
    return result


def social_plans(value, owner, game, group):
    if not group or "the-warriors-path" not in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ()):
        return
    rng = Random(f"{game.clan.name}:{group}:{value['tick']}")
    people = [c for c in owner.all_cats.values() if c is not game.clan.your_cat
              and rank(c) in ("warrior", "elder", "mediator", "medicine cat", "deputy")
              and activities.fit(c, group, game)]
    rng.shuffle(people)
    used = set()
    for period in time_slots.PERIODS:
        pool = []
        for cat in people:
            if cat.ID in used or time_slots.error(cat, period, game) or time_slots.field_used(cat, period, game):
                continue
            local = [r for r in value["plans"] if cat.ID in r["participants"] and time_slots.reserved(r)]
            if (any(r["period"] == period for r in local)
                    or any(r["period"] == period for r in reserved_times(cat, game, local, value["tick"]))):
                continue
            pool.append(cat)
        if len(pool) < 2:
            continue
        first = pool[0]
        partner = max(pool[1:], key=lambda c: activities._score(c, first) + activities._score(first, c) + rng.randrange(18))
        if min(activities._score(first, partner), activities._score(partner, first)) < -10:
            continue
        focus = rng.choice(tuple(SOCIAL))
        row = activities._plan(game, group, first, [first, partner], "camp", focus, period)
        row.update(id=f"planned_patrol|{value['tick']}|{group}|{len(value['plans'])}", companions=True)
        value["plans"].append(row)
        used.update(row["participants"])
    time_slots.validate(value)


def finish(row, people, game, change):
    first, second = people
    player = game.clan.your_cat
    if player in people:
        from dialogue.voices import disposition, temperament

        other = first if second is player else second
        style = temperament(other)
        options = STORIES[style]
        turn = row["tick"] + time_slots.PERIODS.index(row["period"]) + sum(map(ord, other.ID))
        if disposition(other, player) in ("guarded", "hostile"):
            options = (
                "“Just one story.” {cat} sits a tail-length away, but stays to hear the ending.",
                "You tell {cat} a story about a fox. “I heard it was a badger.” Neither of you can agree on the rest.",
                "“You go first.” {cat} listens, then tells you a much shorter story in return.",
            )
        text = options[turn % len(options)].format(cat=escape(str(other.name)))
    else:
        text = f"{escape(str(first.name))} and {escape(str(second.name))} {shared_words(row)}."
    for cat, other in ((first, second), (second, first)):
        change(cat, other, (("like", 1), ("comfort", 1)), text)
    return text


def recap(value, actor, group):
    """Use public work and returned reports, never the contents of private visits."""
    rows = [row for row in value["plans"] if group and row["group"] == group
            and not row.get("private") and not row.get("superseded_by")
            and not row.get("expedition") and not row.get("arranged")
            and row["kind"] in ("border", "hunting", "training", "med", "camp")]
    done = [row for row in rows if row["status"] == "completed"]
    lines, ids = [], [actor.ID]
    watches = {}
    for row in rows:
        if row["kind"] == "border" and "-border|" in row.get("planning_job", "") and row.get("destination"):
            watches.setdefault(row["destination"]["name"], set())
            if row["status"] == "completed":
                watches[row["destination"]["name"]].add(row["period"])
    covered = [name for name, times in watches.items() if "dawn" in times and times & {"daytime", "dusk"}]
    if covered:
        routes = [escape(n.split(" - ")[0].lower()) for n in covered]
        patrols = ("The Clan kept both daily watches along the ", "Two patrols a day went out along the ",
                   "The patrols checked the scent marks twice a day along the ")
        lines.append(patrols[value["tick"] % 3] + " and the ".join(routes) + ".")
    missed = [name for name in watches if name not in covered]
    if missed:
        lines.append("There were gaps in the watch along the " + " and the ".join(escape(n.split(" - ")[0].lower()) for n in missed) + ".")
    counts = []
    for kind, label in (("hunting", "hunt"), ("training", "lesson"), ("med", "herb patrol")):
        count = sum(row["kind"] == kind for row in done)
        if count:
            plural = label + "s"
            counts.append(f"{count} {label if count == 1 else plural}")
    if counts:
        listing = ", ".join(counts[:-1]) + " and " + counts[-1] if len(counts) > 1 else counts[0]
        lines.append(("The Clan finished " + listing + ".", "The week’s tally comes to " + listing + ".",
                      "Your Clanmates tell you about " + listing + ".")[(value["tick"] // 2) % 3])
    pairs = [row for row in done if row.get("companions") and actor.ID not in row["participants"]
             and row["focus"] in SOCIAL and len(row["participants"]) == 2
             and all(row.get("names", {}).get(i) for i in row["participants"])]
    if pairs:
        pair = pairs[value["tick"] % len(pairs)]
        first, second = pair["participants"]
        ids.extend([first, second])
        a, b = (escape(pair["names"][cat]) for cat in (first, second))
        lines.append(f"{a} and {b} {shared_words(pair)}.")
    if not lines:
        return None
    opening = (
        "You catch up on the past week as the Clan stirs.",
        "You pick up the week’s news on your way across camp.",
        "As you settle down in camp, the talk turns to the past few days.",
        "By the time you’ve washed your paws, you’ve heard most of the week’s news.",
        "Your Clanmates bring you up to date on the past few days.",
        "It takes a little while to piece together the past few days.",
        "You find a spot beside your Clanmates and listen to the week’s news.",
    )[value["tick"] % 7]
    return " ".join([opening, *lines]), ids


def observe(game, period, cats):
    if period not in ("dusk", "night"):
        return
    player = game.clan.your_cat
    now = activities.tick(game)
    group = current_group(player, game.clan)
    seen = (player.history.beginning or {}).get(ABSENCES, [])
    if not isinstance(seen, list):
        return
    fresh = [dict(tick=now, period=period, group=group, cat=c.ID, alone=alone) for c, alone in cats
             if c is not player and member(c, group)
             and not any(isinstance(r, dict) and r.get("cat") == c.ID and r.get("tick") == now for r in seen)]
    if fresh:
        from .activity_native import dirty

        dirty()
        history_beginning(player)[ABSENCES] = [r for r in seen if isinstance(r, dict)
                                              and r.get("tick") in (now - 1, now)] + fresh


def roster(owner, game, period, *, notice=False):
    player = game.clan.your_cat
    group = current_group(player, game.clan)
    free, sleeping, missing, away = [], [], [], []
    from wilder_worlds_core.read_queries import scope

    with scope(game):
        for cat in owner.all_cats.values():
            if cat is player or not member(cat, group) or cat.moons < 6:
                continue
            slot = time_slots.occupant(cat, period, game)
            if slot and slot.get("asleep"):
                sleeping.append(cat)
            elif slot and (slot.get("unaccounted") or slot.get("private") and player.ID not in slot["participants"]):
                missing.append((cat, slot.get("alone", False)))
            elif slot:
                continue
            elif not activities.fit(cat, group, game) or time_slots.field_used(cat, period, game):
                away.append(cat)
            else:
                free.append(cat)
    if notice:
        observe(game, period, missing)
    unavailable = sorted([cat for cat, _ in missing] + away, key=lambda c: str(c.name))
    return sorted(free, key=lambda c: str(c.name)), sleeping, unavailable


def book(owner, game, period, ids, kind):
    from wilder_worlds_core import patrol_authority
    from . import activity_native

    player = game.clan.your_cat
    free, _, _ = roster(owner, game, period)
    by_id = {cat.ID: cat for cat in free}
    if (kind not in ("camp", "hunting", "border") or not set(ids) <= by_id.keys()
            or len(ids) != len(set(ids)) or len(ids) > 5 or (kind == "camp" and len(ids) != 1)):
        raise activities.ActivityError("Choose one free companion for time together or up to five for a patrol.")
    people = [player] + [by_id[i] for i in ids]
    if kind != "camp" and any(rank(c) not in activities.WARRIORS for c in people):
        raise activities.ActivityError("For this patrol, choose warriors. Use This week for supervised training.")
    if time_slots.departure_error(player, period, game) or not activities.fit(player, current_group(player, game.clan), game):
        raise activities.ActivityError("You aren’t free at that time.")
    if reason := patrol_authority.personal_limit(game, period):
        raise activities.ActivityError(reason)
    answers, changed = patrol_authority.invite(owner, game, people, kind, period, personal=True)
    if changed:
        activity_native.dirty()
    for answer in answers:
        if answer["status"] == "declined":
            raise activities.ActivityError(answer["text"])
    reason = patrol_authority.error(owner, game, people, kind, period, personal=True)
    if reason:
        raise activities.ActivityError(reason)
    value = deepcopy(activities.current(game))
    focus = {"camp": "Sharing stories", "hunting": "hunting trip", "border": "border patrol"}[kind]
    row = activities._plan(game, current_group(player, game.clan), player, people, kind, focus, period)
    row.update(id=f"planned_patrol|{value['tick']}|{row['group']}|{len(value['plans'])}", arranged=True,
               optional=True, requests={player.ID: dict(status="approved", revision=0,
                                                        mentor=row["mentors"].get(player.ID),
                                                        text="You arranged this outing.")})
    if kind == "camp":
        row["companions"] = True
    value["plans"].append(row)
    activities.validate_read(game, value)
    activities._write(game, value)
    activity_native.dirty()
    return row["id"]

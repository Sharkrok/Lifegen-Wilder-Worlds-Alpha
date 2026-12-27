"""The timetable shows what a Clanmate could reasonably learn in camp."""
from copy import deepcopy
from html import escape
from random import Random

from dialogue import camp_company as company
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
        "race to see who can get a lick in under the other’s chin first",
        "stop mid-wash with their tongues out when a beetle lands between them",
    ),
    "Sharing stories": (
        "compare the most embarrassing ways they’ve lost a catch",
        "swap stories about the first time they saw snow",
        "try to outdo each other with tales of enormous prey",
        "trade ghost stories until a rustle makes them both jump",
        "act out a hunting story, taking turns playing the mouse",
        "give two very different accounts of the same tumble into a bramble bush",
        "invent a hero so clumsy that they have to keep inventing cats to rescue him",
    ),
    "Watching the sky": (
        "lie side by side, watching the sky through a gap in the branches",
        "try to decide which way the clouds are moving",
        "watch a bank of clouds creep over the treetops",
        "tip their heads back to follow a distant flock of birds",
        "look for shapes in the clouds until their necks ache",
        "watch a pair of crows chase a much bigger bird clean out of sight",
        "take turns guessing which patch of camp the sun will touch next",
    ),
    "Nest making": (
        "bring in fresh moss and divide it between the nests",
        "tease the last thorns out of a bundle of bedding",
        "weave a rim of long grass around a nest",
        "shake out the old bedding and send loose feathers flying",
        "work together to patch a thin spot in a nest",
        "try to carry the same bundle of moss through the den entrance side by side",
        "pat the bedding flat, then spend twice as long fluffing it up again",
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


def shared_words(row, *, schedule=None, previous=(), familiar=()):
    key = row["focus"]
    options = SOCIAL[key]
    turn = row["tick"] + time_slots.PERIODS.index(row["period"])
    if row["focus"] == "Watching the sky" and row["period"] == "night":
        key = "Night sky"
        options = ("watch the stars appear between the clouds", "trace the curve of Silverpelt with their tails",
                   "lie close together, watching the moon", "look for the first star to break through the clouds",
                   "argue good-naturedly over which star shines brightest",
                   "follow a lone bat across the sky until it vanishes between the branches",
                   "watch a gap in the clouds drift slowly across Silverpelt")
    if not schedule or row.get("private"):
        return options[turn % len(options)]

    # A different listener can still make the same story sound repetitive in
    # the feed. Remember only the last few public choices for this activity.
    history = schedule.get("recent_shared")
    if not isinstance(history, dict):
        history = {}
    recent = history.get(key)
    if not isinstance(recent, list):
        recent = []
    recent = [i for i in recent[-4:] if type(i) is int and 0 <= i < len(options)]

    def priority(i):
        words = options[i]
        return (any(words in line for line in previous), any(words in line for line in familiar),
                recent.index(i) if i in recent else -1, (i - turn) % len(options))

    choice = min(range(len(options)), key=priority)
    history[key] = [i for i in recent if i != choice][-3:] + [choice]
    schedule["recent_shared"] = history
    return options[choice]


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
            # Don't invent a walk for a cat confined to the den, or a nap for one away.
            if (not getattr(cat, "in_camp", True) or activities._away(cat, game)
                    or not sleep and (getattr(cat, "illnesses", None) or getattr(cat, "not_working", lambda: False)())):
                continue
        result.append(dict(id=f"away|{now}|{cat.ID}|{period}", participants=[cat.ID],
                           kind="rest", status="planned", period=period, tick=now,
                           focus="sleep" if sleep else "another commitment",
                           asleep=sleep, unaccounted=not sleep, alone=not sleep and period not in hidden))
    return result


def reunion(value, owner, game, group, free, rng):
    """Try one return visit in a mutually free slot. A missed week isn't a refusal."""
    now = value["tick"]
    waiting = value.get("quiet_reunions")
    candidates = list(waiting) if isinstance(waiting, list) else []
    for row in value.get("previous", ()):
        if (row.get("quiet_company") and not row.get("quiet_return") and row.get("companions")
                and row["status"] == "completed" and not row.get("private") and row.get("group") == group):
            candidates.append({key: row[key] for key in (
                "participants", "group", "tick", "focus", "status", "quiet_company", "quiet_memory"
            ) if key in row})
    later = []
    choice = None
    for row in candidates:
        if (not isinstance(row, dict) or row.get("group") != group or not row.get("quiet_company")
                or row.get("private") or row.get("quiet_return") or row.get("status") != "completed"
                or type(row.get("tick")) is not int or not 1 <= now - row["tick"] <= 8
                or row.get("focus") not in (company.SKY, company.MOSS)):
            continue
        ids = row.get("participants")
        if not isinstance(ids, list) or len(ids) != 2 or not all(isinstance(i, str) for i in ids) or ids[0] == ids[1]:
            continue
        pair = [owner.all_cats.get(i) for i in ids]
        if (any(c is game.clan.your_cat or not member(c, group) for c in pair)
                or not company.receptive(*pair)):
            continue
        shared = free.get(ids[0], set()) & free.get(ids[1], set())
        if not shared or choice:
            later.append(row)
            continue
        visit = company.meet_again(pair, [row], rng)
        if visit:
            periods = [p for p in time_slots.PERIODS if p in shared]
            choice = (rng.choice(periods), visit, now - row["tick"], row.get("quiet_memory"))
    value["quiet_reunions"] = later
    return choice


def social_plans(value, owner, game, group):
    if not group or "the-warriors-path" not in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ()):
        return
    rng = Random(f"{game.clan.name}:{group}:{value['tick']}")
    people = [c for c in owner.all_cats.values() if c is not game.clan.your_cat
              and rank(c) in ("warrior", "elder", "mediator", "medicine cat", "deputy")
              and activities.fit(c, group, game)]
    rng.shuffle(people)
    used = set()
    previous = {frozenset(r["participants"]): r["focus"] for r in value.get("previous", ())
                if r.get("companions") and r["status"] == "completed" and not r.get("private")}
    # Rotate the opportunity through the day. Don't reserve extra time or
    # displace any duty. Other cats still make plans if no one is interested.
    quiet_period = time_slots.PERIODS[value['tick'] % len(time_slots.PERIODS)]
    small = len(people) <= 8
    if small:
        seen = {ident for pair in previous for ident in pair}
        people.sort(key=lambda cat: cat.ID in seen)
    # Read commitments once per cat. Include the new rota even while the old
    # one is still in the journal, and never displace a duty, sleep or visit.
    free = {}
    for cat in people:
        local = [r for r in value["plans"] + value.get("personal_outings", [])
                 if cat.ID in r["participants"] and time_slots.reserved(r)]
        local.extend(time_slots.external_appointments(cat, game))
        busy = {r["period"] for r in local + reserved_times(cat, game, local, value["tick"])}
        free[cat.ID] = {p for p in time_slots.PERIODS
                        if p not in busy and not time_slots.field_used(cat, p, game)}

    visit = reunion(value, owner, game, group, free, rng)
    # Once every three weeks in a small Clan, find a time for two receptive
    # cats before the dawn plans use up the only available companion.
    if not visit and small and value["tick"] % 3 == 1:
        pair = company.quiet_company(people, previous, rng, small=True, free=free, week=value["tick"])
        if pair:
            shared = free[pair[0].ID] & free[pair[1].ID]
            visit = (rng.choice([p for p in time_slots.PERIODS if p in shared]), pair, 0, None)
    if visit:
        used.update(cat.ID for cat in visit[1][:2])
    for period in time_slots.PERIODS:
        reserved = visit and visit[0] == period
        if reserved:
            pair = introduction = visit[1]
        else:
            pool = [cat for cat in people if cat.ID not in used and period in free[cat.ID]]
            if len(pool) < 2:
                continue
            introduction = None
            if not visit and ((small and not used) or (not small and period == quiet_period)):
                if not small or (pool[0].ID not in seen and company.temperament(pool[0]) == "quiet"):
                    introduction = company.quiet_company(pool, previous, rng, small=small)
            pair = introduction or company.choose(pool, previous, rng)
        if not pair:
            continue
        first, partner, focus = pair
        row = activities._plan(game, group, first, [first, partner], "camp", focus, period)
        row.update(id=f"planned_patrol|{value['tick']}|{group}|{len(value['plans'])}", companions=True)
        if introduction:
            row.update(quiet_company=True, quiet_return=bool(reserved and visit[2]))
            if reserved and isinstance(visit[3], str):
                row["quiet_memory"] = visit[3]
            if reserved and visit[2] > 1:
                row["quiet_delayed"] = True
        value["plans"].append(row)
        used.update(row["participants"])
    time_slots.validate(value)


def finish(row, people, game, change):
    first, second = people
    player = game.clan.your_cat
    focus, period = row["focus"], row["period"]
    turn = row["tick"] + time_slots.PERIODS.index(period)
    # The scheduler has already validated these rows. A familiar story
    # should not follow its teller from one listener to the next.
    schedule = activities.journal(game).extra.get(activities.KEY) or {}
    recent = [r for source in ("previous", "plans") for r in schedule.get(source, ())
              if r.get("companions") and r["status"] == "completed" and not r.get("private")
              and r["focus"] == focus]
    heard = {i for r in recent if first.ID in r["participants"] or second.ID in r["participants"]
             for i in r["participants"]}
    previous = [r.get("summary") or "" for r in recent]
    familiar = company.recent_words(first, second)
    # A new listener should get a fresh story too. Keep only the trait and
    # week of a public line, never names or the contents of private visits.
    now = row["tick"]
    played = schedule.get("recent_habits", {})
    if not isinstance(played, dict):
        played = {}
    played = {trait: when for trait, when in played.items()
              if trait in company.HABITS and type(when) is int and 0 <= now - when < 4}

    def opening(speaker, line):
        if company.repeated_habit(speaker, (line,)):
            return str(speaker.personality.trait)

    if player in people:
        other = first if second is player else second
        start = turn + sum(map(ord, other.ID))
        for offset in range(6):
            trial = start + offset
            candidate = company.moment(other, player, focus, period, trial, STORIES)
            if trial % 5 == 0 and (other.ID in heard or opening(other, candidate) in played):
                continue
            text = candidate
            if text not in previous and not any(text in entry for entry in familiar):
                break
        if focus == company.WASH and not company.willing_to_groom(other, player):
            return text
        if company.temperament(other) == "quiet" and company.disposition(other, player) not in ("hostile", "guarded"):
            last = next((r for r in schedule.get("previous", ())
                         if r.get("companions") and r["status"] == "completed" and not r.get("private")
                         and r["focus"] in SOCIAL and set(r["participants"]) == {other.ID, player.ID}), None)
            if last and "“" not in text:
                text = company.quiet_return(other, last["focus"]) + " " + text
    elif row.get("quiet_company"):
        if not company.receptive(first, second):
            # An abandoned introduction must not seed a reunion next week.
            row.pop("quiet_company", None)
            return f"{escape(str(first.name))} and {escape(str(second.name))} part after a few awkward words."
        scene = row["tick"] + sum(map(ord, first.ID + second.ID))
        if row.get("quiet_return"):
            text = company.quiet_reunion(first, second, focus, scene, delayed=row.get("quiet_delayed", False),
                                         memory=row.get("quiet_memory"))
        else:
            # A different pair can land on the same opening a few weeks later.
            # Remember only public scene keys, never the cats or their dialogue.
            played_quiet = schedule.get("recent_quiet", {})
            if not isinstance(played_quiet, dict):
                played_quiet = {}
            recent_quiet = {key: week for key, week in played_quiet.items()
                            if type(week) is int and 0 <= now - week < 4}
            memory, text = company.quiet_intro(first, second, focus, period, scene, recent=recent_quiet)
            row["quiet_memory"] = memory
            if schedule and not row.get("private"):
                recent_quiet[memory] = now
                schedule["recent_quiet"] = recent_quiet
    else:
        for cat, other in ((first, second), (second, first)):
            if company.company_score(cat, other) is None:
                return company.part_ways(cat, other, focus)
        a, b = (first, second) if turn % 2 else (second, first)
        if focus == company.WASH and not (company.willing_to_groom(a, b) and company.willing_to_groom(b, a)):
            return f"{escape(str(a.name))} and {escape(str(b.name))} settle a little apart to wash their own fur."
        text = ""
        if turn % 3:
            for speaker, listener in ((a, b), (b, a)):
                if speaker.ID not in heard:
                    scene = company.signature(speaker, listener, focus, period, player, turn)
                    if (scene and opening(speaker, scene) not in played
                            and not company.repeated_habit(speaker, previous)):
                        text = scene
                        break
        if not text and not row.get("private"):
            text = company.shared_return(first, second, focus, period, familiar)
        if not text:
            words = shared_words(row, schedule=schedule, previous=previous, familiar=familiar)
            text = f"{escape(str(first.name))} and {escape(str(second.name))} {words}."
    if schedule and not row.get("private"):
        for speaker in people:
            if speaker is not player and (trait := opening(speaker, text)):
                played[trait] = now
        schedule["recent_habits"] = played
    for cat, other in ((first, second), (second, first)):
        benefit = {company.MOSS: "respect", company.WASH: "trust"}.get(focus, "like")
        if company.habit(cat)[0] == focus and benefit == "like":
            benefit = "trust"
        gains = ((benefit, 1), ("comfort", 1))
        if row.get("quiet_company"):
            gains += (("like" if benefit != "like" else "trust", 1),)
        change(cat, other, gains, text)
    return text


def border_name(label):
    side, _, neighbor = label.partition(" - ")
    return "the " + side.lower() + (" with " + neighbor if neighbor.endswith("Clan") else "")


def recap(value, actor, group, *, twice=True):
    """Use public work and returned reports, never the contents of private visits."""
    rows = [row for row in value["plans"] if group and row["group"] == group
            and not row.get("private") and not row.get("superseded_by")
            and not row.get("expedition") and not row.get("arranged")
            and row["kind"] in ("border", "hunting", "training", "med", "camp")]
    done = [row for row in rows if row["status"] == "completed"]
    lines, events = [], []
    watches = {}
    for row in rows:
        if row["kind"] == "border" and "-border|" in row.get("planning_job", "") and row.get("destination"):
            watches.setdefault(row["destination"]["name"], set())
            if row["status"] == "completed":
                watches[row["destination"]["name"]].add(row["period"])
    covered = [name for name, times in watches.items() if "dawn" in times and (not twice or times & {"daytime", "dusk"})]
    def routes(names):
        labels = [escape(border_name(n)) for n in names]
        return ", ".join(labels[:-1]) + " and " + labels[-1] if len(labels) > 1 else labels[0]

    if covered:
        patrols = ("The Clan kept both daily watches along ", "Two patrols a day went out along ",
                   "The patrols checked the scent marks twice a day along ")
        if not twice:
            patrols = ("At dawn the patrols followed ", "Each morning the Clan checked ",
                       "The dawn patrol renewed the scent marks along ")
        lines.append(patrols[value["tick"] % 3] + routes(covered) + ".")
    missed = [name for name in watches if name not in covered]
    if missed:
        lines.append("There were gaps in the watch along " + routes(missed) + ".")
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
        a, b = (escape(pair["names"][cat]) for cat in (first, second))
        text = pair.get("summary") or f"{a} and {b} {shared_words(pair)}."
        events.append((text, ["relation"], [first, second]))
    if not lines:
        return events
    opening = (
        "You catch up on the past week as the Clan stirs.",
        "You pick up the week’s news on your way across camp.",
        "As you settle down in camp, the talk turns to the past few days.",
        "By the time you’ve washed your paws, you’ve heard most of the week’s news.",
        "Your Clanmates bring you up to date on the past few days.",
        "It takes a little while to piece together the past few days.",
        "You find a spot beside your Clanmates and listen to the week’s news.",
    )[value["tick"] % 7]
    if getattr(actor, "not_working", lambda: False)():
        opening = "Your Clanmates bring the week’s news to your nest."
    events.insert(0, (" ".join([opening, *lines]), ["misc"], [actor.ID]))
    return events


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
    free, sleeping, resting, missing = [], [], [], []
    from wilder_worlds_core.read_queries import scope

    with scope(game):
        for cat in owner.all_cats.values():
            if cat is player or not member(cat, group) or activities.outing_age_error(cat):
                continue
            slot = time_slots.occupant(cat, period, game)
            if slot and slot.get("asleep"):
                sleeping.append(cat)
            elif slot:
                if slot.get("unaccounted") or (
                    (slot.get("private") or slot.get("kind") in ("meeting", "date", "df"))
                    and player.ID not in slot.get("participants", ())
                ):
                    missing.append((cat, slot.get("alone", False)))
            elif not activities.fit(cat, group, game) or time_slots.field_used(cat, period, game):
                if activities._away(cat, game):
                    continue  # Already accounted for on a journey or other known duty.
                if getattr(cat, "in_camp", True):
                    resting.append(cat)
                else:
                    missing.append((cat, False))
            else:
                free.append(cat)
    if notice:
        observe(game, period, missing)
    out = [cat for cat, _ in missing]
    return tuple(sorted(group, key=lambda c: str(c.name)) for group in (free, sleeping, resting, out))


def book(owner, game, period, ids, kind, *, focus=company.STORY):
    from wilder_worlds_core import patrol_authority
    from . import activity_native

    player = game.clan.your_cat
    free, _, _, _ = roster(owner, game, period)
    by_id = {cat.ID: cat for cat in free}
    if (kind not in ("camp", "hunting", "border") or not set(ids) <= by_id.keys()
            or len(ids) != len(set(ids)) or len(ids) > 5 or (kind == "camp" and len(ids) != 1)):
        raise activities.ActivityError("Choose one free companion for time together or up to five for a patrol.")
    people = [player] + [by_id[i] for i in ids]
    if kind == "camp":
        if focus not in SOCIAL:
            raise activities.ActivityError("Choose an activity in camp.")
        if focus == company.WASH and not company.willing_to_groom(people[1], player):
            raise activities.ActivityError(f"{people[1].name} would rather get to know you better first. Try sharing stories.")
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
    focus = {"camp": focus, "hunting": "hunting trip", "border": "border patrol"}[kind]
    row = activities._plan(game, current_group(player, game.clan), player, people, kind, focus, period)
    row.update(id=f"planned_patrol|{value['tick']}|{row['group']}|{len(value['plans'])}", arranged=True,
               optional=True, requests={player.ID: dict(status="approved", revision=0,
                                                        mentor=row["mentors"].get(player.ID),
                                                        text="You arranged this outing.")})
    if kind == "camp":
        row["companions"] = True
        row["requests"][player.ID]["text"] = answers[0]["text"]
    value["plans"].append(row)
    activities.validate_read(game, value)
    activities._write(game, value)
    activity_native.dirty()
    return row["id"]

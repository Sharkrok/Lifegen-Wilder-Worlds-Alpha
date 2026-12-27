"""A young cat's private excursion uses a free slot, never a deputy's patrol."""
from copy import deepcopy
from html import escape
from random import Random

from integration.quarter_moon import rewards
from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.read_queries import scope
from wilder_worlds_core.services import rank
from . import activities, activity_weather, secret_company, time_slots
from .duty import tick_duty_active


def outing(owner, game, site=None, period=None, action=None, selected=()):
    if site is None and period is None:
        return eligible(game.clan.your_cat, game)
    if action is None:
        return reason(owner, game, site, period)
    return take(owner, game, site, period, action, selected)


ACTIONS = {"explore": "quiet exploration", "patrol": "secret patrol"}
PLACES = {"training", "water", "scenic", "landmark", "refuge", "cave", "border"}


def eligible(actor, game):
    return (actor is game.clan.your_cat and current_group(actor, game.clan) is not None
            and (rank(actor) == "kitten" or activities.apprentice(actor)))


def reason(owner, game, site, period, *, cat=None, planning=False):
    player = game.clan.your_cat
    actor = player if cat is None else cat
    group = current_group(player, game.clan)
    if (not eligible(player, game) or owner.all_cats.get(actor.ID) is not actor
            or not member(actor, group) or cat is not None and not secret_company.young(actor)):
        return "This is a choice for kits and apprentices in their own Clan."
    if actor.moons < 2:
        return "You're too little to slip out of the nursery just yet."
    if site is not None and (not site.get("available") or not site.get("discovered")
                             or site.get("category") not in PLACES):
        return "Choose a familiar trail outside camp."
    if ((not planning and getattr(game, "_ww_weekly_turn_processing", False)) or not actor.in_camp
            or activities._away(actor, game) or actor.status.is_shunned(group)
            or actor.status.is_lost(group) or actor.status.is_exiled(group)
            or tick_duty_active(actor, game)):
        return "You need to be back in camp and free of duties to slip away."
    if actor.illnesses or actor.not_working():
        return "Rest until you're well enough to leave camp."
    value = activities.current(game)
    if not value:
        return "Return to camp to check this week's schedule first."
    if value.get("secret_watch", {}).get(actor.ID, -1) >= value["tick"]:
        return "Someone is watching too closely for you to slip away."
    for row in value.get("previous_personal", ()):
        if (row["tick"] == value["tick"] - 1 and actor.ID in row["participants"]
                and row["kind"] == "sneaking" and row.get("caught_by")):
            return "After last week's trouble, you're being watched. Try again next week."
    if any(row["kind"] == "sneaking" and actor.ID in row["participants"]
           for row in value.get("personal_outings", ())):
        return "You've already slipped away once this week."
    if activities.presence_assignment(actor, game)[0] or any(
            row["status"] == "active" for row in time_slots.appointments(actor, game)):
        return "Finish your current outing first."
    if blocked := time_slots.departure_error(actor, period, game):
        return blocked
    weather = activity_weather.restriction(
        dict(kind="hunting", group=group, status="planned", period=period), game)
    return weather["reason"] if weather else ""


def lookout(owner, game, actor, group, site, period, rng):
    """A patrol on this route or the camp guard is more likely to notice."""
    guards, familiar, others = [], [], []
    family = {actor.parent1, actor.parent2, actor.mentor, *actor.adoptive_parents}
    for cat in owner.all_cats.values():
        if (cat is actor or not member(cat, group) or cat.moons < 12
                or rank(cat) == "kitten" or activities.apprentice(cat)
                or not cat.in_camp or cat.not_working() or activities._away(cat, game)):
            continue
        slot = time_slots.occupant(cat, period, game)
        if slot:
            if not slot.get("private") and (slot.get("camp_watch") or
                    site and (slot.get("destination") or {}).get("id") == site["id"]):
                guards.append(cat)
        elif cat.ID in family:
            familiar.append(cat)
        else:
            others.append(cat)
    pool = guards or familiar or others
    return (rng.choice(pool), bool(guards)) if pool else (None, False)


def place_name(site):
    place = site["name"]
    if place in ("Training hollow", "Huge boulder", "Bat cave", "Well"):
        return "the " + place.lower()
    if site["category"] == "border":
        from .day_plans import border_name

        return border_name(place)
    return place


def account(actor, site, period, action, witness, rng, party=(), informer=None, asked=False):
    place = place_name(site)
    opening = {
        "dawn": "You squeeze through the entrance before the morning patrols can spot you.",
        "daytime": "You wait for a lull in the clearing, then dart out of camp.",
        "dusk": "The shadows have almost joined across the clearing when you slip away.",
        "night": "You ease one paw at a time out of your nest. No one stirs.",
    }[period]
    trail = {
        "water": "At the water's edge, you find a row of tracks that stops dead. Then you spot the webbing between the toes.",
        "cave": "You put your nose to the mouth of the cave. A cold breath of air ruffles your whiskers from somewhere deep inside.",
        "training": "You fit your paws into the prints left by a warrior. It takes a leap to reach the next pair.",
        "border": "The scent line is so sharp it makes your eyes water. You follow it, keeping to your Clan’s side.",
    }.get(site["category"])
    if party:
        names = [str(cat.name) for cat in party]
        who = "You and " + names[0] if len(names) == 1 else f"You, {names[0]} and {names[1]}"
        text = f"{opening} {who} head for {place}. "
    else:
        text = f"{opening} You head for {place} on your own. "
    if trail:
        text += trail + " "
    if party:
        friend = rng.choice(party)
        if action == "patrol":
            detail = rng.choice([
                f"“Halt!” {friend.name} whispers so fiercely that you freeze in midstep. A vole scurries across the trail. “Well, it could have been an intruder.”",
                f"{friend.name} freezes beside a paw print. “Fox?” You sniff it together. A dog, you think, and the scent is old. You give the trail a wide berth anyway.",
            ])
        elif actor.is_sibling(friend):
            detail = rng.choice([
                f"{friend.name} nudges you. “Race you to that stump.” You’re already running before the last word is out.",
                f"“I knew you’d come,” {friend.name} murmurs. “You’ve never been able to let me find anything first.”",
            ])
        elif secret_company.attitude(friend) in ("wary", "dutiful"):
            detail = f"{friend.name} keeps looking back. “Can you still smell camp?” You press your flank against theirs until you can both pick out the familiar scents."
        else:
            detail = rng.choice([
                f"{friend.name} flicks a leaf into the air. You spring for it together and land in a heap, trying desperately to swallow your purrs.",
                f"“Listen,” {friend.name} breathes. Without the noise of camp, you can hear a mouse nibbling a seed somewhere under the leaves.",
            ])
    elif action == "explore":
        detail = rng.choice([
            "A trail winds under a tangle of stems. You crawl along it until a whisker brushes your nose. Something else had the same idea!",
            "A bird scolds you from overhead. When you double back, it falls silent. You think you know where its nest is now.",
            "You turn around to memorize the way home. From this side, the fork in the path looks completely different.",
        ])
    else:
        detail = rng.choice([
            "You check each scent mark the way you've seen the warriors do. At the last one you sneeze so hard you nearly fall over.",
            "Two sets of paw prints cross the path. You circle downwind and catch the familiar scent of your own Clan. Just the last patrol.",
            "You stop at a rustle. A dry leaf tumbles past your paws. You check the rest of the trail anyway, just in case.",
        ])
    text += detail
    if informer:
        how = (f"“You asked me to come. I told you it wasn’t safe,” {informer.name} blurts."
               if asked else f"“I saw you slip out,” {informer.name} says, staring at the ground.")
        return (text + f"\n\nAt the entrance, {informer.name} is waiting with {witness.name}. {how} "
                f"“I told {witness.name} where you’d gone.” "
                + (f"{witness.name} herds all of you back into camp. You’ll all be watched next week."
                   if party else f"{witness.name} escorts you to your nest. You’ll be watched next week."))
    if party and witness:
        return (text + f"\n\n“Did you think I wouldn’t notice that many missing tails?” "
                f"{witness.name} marches you all back to camp. You’ll all be watched next week.")
    if party:
        return text + f"\n\nYou slip back into camp a few heartbeats apart. When {friend.name} catches your eye, you have to look away to keep from purring."
    if witness:
        if witness.ID == actor.mentor:
            rebuke = "“You left a trail a blind mouse could follow. What if a fox had found it before I did?”"
        elif rank(actor) == "kitten":
            rebuke = "“Do you know how many times we've counted the kits? Come on. You're going to tell the nursery where you've been.”"
        else:
            rebuke = "“You went out alone? If you’d hurt yourself out there, how would we have known where to look?”"
        return (text + f"\n\n{witness.name} is waiting on the path back. {rebuke} "
                "You're escorted home. Someone will be keeping an eye on you all next week.")
    return text + "\n\n" + rng.choice([
        "You slip back through the entrance unnoticed. You have to bite your tongue to keep from telling someone.",
        "Back in camp, you pick the last burr out of your fur. No one seems to have missed you.",
        "A voice calls your name as you creep back in. Your heart leaps. Then a Clanmate waves you over to share a meal.",
    ])


def take(owner, game, site, period, action, selected=()):
    from scripts.event_class import Single_Event
    from integration.quarter_moon.acute_boundary import world_lock
    from .activity_native import dirty

    with world_lock(game):
        if not site or action not in ACTIONS:
            raise activities.ActivityError("Choose how to spend your time outside camp.")
        if error := reason(owner, game, site, period):
            raise activities.ActivityError(error)
        actor = game.clan.your_cat
        group = current_group(actor, game.clan)
        party = secret_company.ask(owner, game, period, selected)
        ids = [actor.ID] + [cat.ID for cat in party]
        value = deepcopy(activities.current(game))
        now = value["tick"]
        rng = Random(f"{game.clan.name}|sneak|{actor.ID}|{now}|{site['id']}|{period}")
        with scope(game):
            lookout_cat, watched = lookout(owner, game, actor, group, site, period, rng)
            informer, asked = (secret_company.informer(owner, game, actor, party, period, rng)
                               if lookout_cat else (None, False))
        risk = 20 + 15 * (rank(actor) == "kitten") + 15 * (action == "patrol") + 15 * watched + 5 * len(party)
        witness = lookout_cat if informer or rng.randrange(100) < risk else None
        text = account(actor, site, period, action, witness, rng, party, informer, asked)
        involved = ids + [cat.ID for cat in (informer, witness) if cat]
        event = Single_Event(escape(text, quote=False), ["misc"], involved)
        event._ww_alert_viewer = actor.ID
        if party:
            secret_company.remember(value, actor, party, "caught" if witness else "safe",
                                    place_name(site), trail=site["category"])
        invite = value.get("secret_invite")
        if invite and invite["tick"] == now and invite["actor"] == actor.ID and invite["status"] == "pending":
            invite["status"] = "joined" if invite["sender"] in ids and invite["period"] == period else "passed"
        record = dict(
            id=f"sneak|{now}|{actor.ID}", tick=now, revision=0, group=group,
            leader=actor.ID, decided_by=actor.ID, participants=ids,
            mentors={}, requests={}, names={key: str(owner.all_cats[key].name) for key in ids},
            kind="sneaking", period=period, status="completed", private=True,
            focus=ACTIONS[action], summary=escape(text, quote=False),
            destination=dict(id=site["id"], name=site["name"]),
            caught_by=witness.ID if witness else None, told_by=informer.ID if informer else None,
            report_recipients=ids,
        )
        value.setdefault("personal_outings", []).append(record)
        activities.validate_read(game, value)
        activities._write(game, value)
        if invite and invite.get("actor") == actor.ID and invite["tick"] == now:
            from wilder_worlds_core.event_records import finish_prompt

            finish_prompt(game, actor.ID, now, "sneak")
        if not witness:
            from wilder_worlds_core.leadership_journey import change

            for cat in [actor, *party]:
                rewards.apply(game, cat, "experience", 4 if action == "patrol" else 2)
            for friend in party:
                for first, second in ((actor, friend), (friend, actor)):
                    change(first, second, (("trust", 2), ("like", 1)),
                           f"I slipped out of camp with {second.name} and we got back without being seen.")
        game.cur_events_list.append(event)
        dirty()
        return text

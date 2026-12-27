"""Small gatherings of friends across Clan borders."""
from copy import deepcopy
from html import escape
from itertools import combinations
from random import Random

from dialogue.voices import temperament
from wilder_worlds_core import clan_relations, event_records, story_circle as stories
from wilder_worlds_core.clan_wars import at_war_with
from wilder_worlds_core.hearing_jurisdiction import current_group, official, shunned
from wilder_worlds_core.leadership_journey import change, savepoint
from wilder_worlds_core.services import history_beginning
from . import activities, time_slots

KEY = "ww_border_circle"
GAMES = ("Story game", "Trail game", "Trade tales")
PERIODS = ("dusk", "night")


def saved(actor):
    row = (getattr(actor.history, "beginning", None) or {}).get(KEY)
    if (stories.valid(row) and row.get("game") in GAMES and row.get("period") in PERIODS
            and row["cast"][1] == actor.ID and isinstance(row.get("groups"), dict)
            and type(row.get("last")) is int and isinstance(row.get("summary"), str)):
        return row


def trusted(first, second):
    for a, b in ((first, second), (second, first)):
        bond = a.relationships.get(b.ID)
        if not bond or bond.like < 25 or bond.trust < 15:
            return False
    return True


def contacts(owner, game):
    actor = game.clan.your_cat
    groups = clan_relations.groups(game.clan)
    return [other for i in actor.relationships
            if (other := owner.all_cats.get(i)) is not None and other is not actor
            and not other.dead and not other.faded and other.moons >= 6
            and current_group(other, game.clan) in groups and trusted(actor, other)]


def problem(owner, game, cats, period, row=None, *, forecast=False):
    from wilder_worlds_core.sneaking import present

    actor = game.clan.your_cat
    now = activities.tick(game)
    if (period not in PERIODS or (not forecast and getattr(game, "_ww_weekly_turn_processing", False))
            or not activities.current(game)):
        return "Check this week’s plans first."
    if row and len(row["moves"]) == 4:
        return "The story is finished. Start a new group when you’re ready."
    if row and row["due"] > now:
        wait = row["due"] - now
        return f"The group plans to meet again in {wait} week" + ("." if wait == 1 else "s.")
    if not 3 <= len(cats) <= 5 or cats[1] is not actor:
        return "Invite two to four friends, including one from another Clan."
    if any(r["kind"] == "friends" and actor.ID in r["participants"] for r in time_slots.personal(game)):
        return "You’ve already been to Fourtrees with friends this week."
    groups = clan_relations.groups(game.clan)
    homes = set()
    for c in cats:
        if c is None or c.dead or c.faded:
            return "The group has lost a member. You can start a new group when you’re ready."
        group = current_group(c, game.clan)
        if group not in groups or row and row["groups"].get(c.ID) != group:
            return f"{c.name} has changed homes. Choose a new group."
        homes.add(group)
        if (c.moons < 6 or shunned(c, group) or c.not_working() or getattr(c, "illnesses", None)
                or not present(c, owner, game, before_departure=True)
                or activities.presence_assignment(c, game)[0]):
            return f"{c.name} can’t come along right now."
        if c is not actor and not trusted(c, actor):
            return f"{c.name} needs to know you better first."
        conflict = time_slots.error(c, period, game)
        if conflict:
            return f"{c.name} · {conflict}"
    if len(homes) < 2 or len(set(c.ID for c in cats)) != len(cats):
        return "Choose different friends from at least two Clans."
    for first, second in combinations(cats, 2):
        if any(edge and min(edge.like, edge.trust) < -10
               for edge in (first.relationships.get(second.ID), second.relationships.get(first.ID))):
            return f"{first.name} and {second.name} won’t spend an evening together just yet."
    return ""


def permission(owner, game, cats, period, private):
    world = game.clan
    homes = {c.ID: current_group(c, world) for c in cats}
    leaders, words = [], []
    for group in sorted(set(homes.values())):
        leader = official(owner, world, group, "leader")
        visitors = set(homes.values()) - {group}
        war = any(at_war_with(world, group, other) or at_war_with(world, other, group) for other in visitors)
        if private:
            for friend in cats:
                if homes[friend.ID] != group or friend is world.your_cat:
                    continue
                cautious = str(friend.personality.trait) in ("disciplined", "responsible", "honest", "careful", "loyal")
                if (war or cautious) and friend.relationships[world.your_cat.ID].trust < (75 if war else 55):
                    return False, f"{friend.name} shakes their head. “Ask first. I won’t sneak off with you.”", []
            if leader and leader not in cats:
                leaders.append((leader, group))
            continue
        if not leader or leader.dead or shunned(leader, group):
            return False, f"{clan_relations.groups(world)[group].name}Clan has no leader who can give permission.", []
        strict = str(leader.personality.trait) in ("strict", "cold", "bloodthirsty", "ambitious", "vengeful")
        if war:
            return False, "The Clans are at war. They won’t give permission to cross the border.", []
        if leader is world.your_cat:
            words.append("You give permission.")
            continue
        if min(clan_relations.score(world, group, other) for other in visitors) < (16 if strict else 8):
            return False, f"{leader.name} refuses. “I don’t trust their patrols to let you pass.”", []
        if period == "night" and (strict or any(c.moons < 12 for c in cats if homes[c.ID] == group)):
            return False, f"“After dark? No,” {leader.name} says. “Try dusk.”", []
        words.append(f"{leader.name} agrees.")
    if private:
        return True, "You plan to slip away separately. A leader may notice who’s missing.", leaders
    return True, " ".join(words), []


def preview(owner, game, ids, kind, period, private):
    actor = game.clan.your_cat
    previous = saved(actor)
    now = activities.tick(game)
    if previous:
        ids, kind = previous["cast"], previous["game"]
    if kind not in GAMES:
        raise activities.ActivityError("Choose what you’d like to do together.")
    cats = [owner.all_cats.get(i) for i in ids]
    why = problem(owner, game, cats, period, previous)
    if why:
        raise activities.ActivityError(why)
    key = f"{actor.ID}:friends:{now}"
    row = previous or dict(stories.start(cats, now, key, Random(key).choice(stories.TALES)),
                           game=kind, groups={c.ID: current_group(c, game.clan) for c in cats})
    ok, answer, leaders = permission(owner, game, cats, period, private)
    if not ok:
        raise activities.ActivityError(answer)
    return cats, row, answer, leaders


def scene(row, cats):
    if row["game"] == GAMES[0]:
        return stories.prompt(row, cats), stories.moves(row)
    if row["game"] == GAMES[1]:
        return (f"{cats[0].name} scratches a line in the earth. “One cat lays a trail and another follows it. "
                "Who wants to go first?”", ("Track your friends", "Lay a false trail"))
    return (f"{cats[0].name} pats the ground beside a root. “We’ve got time for a story apiece. "
            "What shall we tell each other about?”", ("Embarrassing moments", "Strange dreams"))


def short_game(kind, cats, rng, choice):
    host, other = cats[0], rng.choice(cats[2:])
    if kind == GAMES[1]:
        trick = rng.choice(("a trail of crushed mint", "three neat pawprints beside a log", "a tuft of fur caught on a thorn"))
        if choice:
            tell = rng.choice(("your tail sticking out of the brambles", "your reflection in a puddle",
                               "a sneeze from behind the oak"))
            return (f"At Fourtrees, you leave {trick} to fool {host.name}. It works until {other.name} "
                    f"gives you away with a shout. “Look!” So much for your hiding place. There’s {tell}.")
        end = rng.choice(("trying very hard to look like a stump.", "betrayed by a single twitching ear.",
                          "still working out how to get down from the lowest branch."))
        return f"{host.name} lays a false trail at Fourtrees. You follow {trick} straight to {other.name}, {end}"
    topic, answers = (
        ("embarrassing moments", ("I brought home a very fat leaf. My mother thanked StarClan for it.",
                                  "I hid in the elders’ moss. I had to hear the same story four times.",
                                  "I tried to catch a fish. A frog caught my nose instead.")),
        ("strange dreams", ("I got all the way to the moon before I woke up in the dirt outside my nest.",
                            "All my teeth fell out. I planted them and grew a whole bush of tiny white kits.",
                            "I dreamed a mouse was giving me my warrior name. It was Slowfeet.")),
    )[choice]
    reply = {"quiet": "I’ve never told anyone this one before.", "blunt": "I can beat that.",
             "wry": "If you laugh, I’m going home.", "plain": "That reminds me of something."}
    return (f"At Fourtrees, you suggest trading stories about {topic}. When {host.name} finishes, {other.name} "
            f"leans in. “{reply[temperament(other)]} {rng.choice(answers)}”")


def meet(owner, game, ids, kind, period, private, choice):
    actor = game.clan.your_cat
    cats, row, _, leaders = preview(owner, game, ids, kind, period, private)
    now = activities.tick(game)
    rng = Random(f"{row['id']}:{now}")
    if kind != row["game"] or ids != row["cast"] or choice not in (0, 1):
        raise activities.ActivityError("Check who’s coming before you set out.")
    if kind == GAMES[0]:
        updated, text = stories.play(row, cats, now, choice)
    else:
        updated = dict(row, due=now + rng.choice((2, 3)))
        text = short_game(kind, cats, rng, choice)
    seen = []
    shared = text
    for leader, group in leaders:
        if rng.random() < (.3 if period == "night" else .18):
            member = rng.choice([c for c in cats if row["groups"][c.ID] == group])
            seen.append((leader, member))
            if member is actor:
                text += f" At the camp entrance, {leader.name} sniffs your fur. “Where have you been?”"
    players = [*cats, *[leader for leader, _ in seen]]
    updated.update(period=period, private=private, last=now, summary=text, reminded=False)
    report = dict(id=f"circle:{actor.ID}:{now}", tick=now, kind="friends", period=period,
                  status="completed", group=row["groups"][actor.ID], leader=actor.ID, revision=0,
                  focus=kind, participants=ids, names={c.ID: str(c.name) for c in cats}, private=True,
                  requests={}, summary=text, optional=False)
    schedule = deepcopy(activities.current(game))
    schedule.setdefault("personal_outings", []).append(report)
    time_slots.check_personal(report, now)
    time_slots.validate(schedule)
    from wilder_worlds_core.life_events import brook_record_life
    with savepoint(owner, game, rng, participants=players, history_participants=players):
        activities._write(game, schedule)
        history_beginning(actor)[KEY] = updated
        guests = [cats[0], *cats[2:]]
        for friend in guests:
            change(friend, actor, (("like", 2), ("comfort", 1)), shared)
            change(actor, friend, (("like", 1),), shared)
        for friend, companion in zip(guests, guests[1:] + guests[:1]):
            change(friend, companion, (("comfort", 1),), shared)
        for leader, member in seen:
            change(leader, member, (("trust", -2),), f"{leader.name} noticed {member.name} slipping back into camp.")
        brook_record_life(cats, game.clan.age, "Fourtrees", "Friends at Fourtrees", shared,
                          dict(actors=ids, ww_tick=now, private=private), report["id"], observers=ids)
    event_records.finish_prompt(game, actor.ID, now, "circle", f"You met your friends at Fourtrees at {period}.")
    return updated


def invitation(owner, game):
    actor = game.clan.your_cat
    rng = Random(f"{actor.ID}:{game.clan.name}:{activities.tick(game)}:invite")
    if rng.randrange(12) or actor.moons < 6:
        return
    friends = contacts(owner, game)
    rng.shuffle(friends)
    home = current_group(actor, game.clan)
    visitors = [c for c in friends if current_group(c, game.clan) != home]
    for host in visitors[:3]:
        for friend in friends[:5]:
            if host is friend:
                continue
            cats = [host, actor, friend]
            for period in PERIODS:
                if problem(owner, game, cats, period, forecast=True):
                    continue
                private = str(host.personality.trait) in ("sneaky", "bold", "adventurous", "rebellious")
                for mode in (private, not private):
                    if permission(owner, game, cats, period, mode)[0]:
                        plan = "Let’s keep it between us." if mode else "We could ask our leaders."
                        text = (f"Word comes from {host.name} across the border. “Do you think {friend.name} would come to Fourtrees at {period}? "
                                f"I’ve got a shell and a story for us to play. {plan}”")
                        return [host.ID, friend.ID], period, text


def remind(owner, game):
    from scripts.event_class import Single_Event

    actor = game.clan.your_cat
    if not actor or actor.dead or actor.faded or not actor.in_camp:
        return
    row = saved(actor)
    if row:
        if row.get("reminded") or activities.tick(game) < row["due"] or len(row["moves"]) == 4:
            return
        cats = [owner.all_cats.get(i) for i in row["cast"]]
        if all(problem(owner, game, cats, period, row, forecast=True) for period in PERIODS):
            return
        focus = {GAMES[0]: "play the next part of " + row["title"], GAMES[1]: "play another trail game",
                 GAMES[2]: "swap stories"}[row["game"]]
        text = f"You promised {cats[0].name} and the others another evening at Fourtrees. There’s time to {focus}."
        recap = f"Your friends were ready to meet again at Fourtrees to {focus}."
        row["reminded"] = True
    else:
        offer = invitation(owner, game)
        if not offer:
            return
        text = offer[2]
        recap = f"{owner.all_cats[offer[0][0]].name} suggested meeting friends for a story game at Fourtrees."
    event = Single_Event(escape(text) + " <i>Clan activities / Private visits / Group visits</i>", ["misc"], [actor.ID])
    event._ww_alert_viewer = actor.ID
    event_records.weekly_prompt(event, actor.ID, activities.tick(game), "circle", recap)
    game.cur_events_list.append(event)

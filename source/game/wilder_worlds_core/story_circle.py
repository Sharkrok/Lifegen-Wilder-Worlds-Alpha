"""A few friends make up an adventure together, one shell toss at a time."""
from html import escape
from random import Random

from dialogue.voices import temperament

TALES = ("The Hollow Moon", "The Reed Crown")
PARTS = ("storyteller", "Moth, a thief", "Burr, a guard", "Pip, a shrew", "Snail, a seer")
MOVES = (
    (("Climb the moonbeam", "Wake the owl"), ("Try the silver door", "Follow the tiny tracks"),
     ("Steal the key", "Bargain for the key"), ("Break the lock", "Ask who’s inside")),
    (("Dive for the crown", "Borrow a duck"), ("Challenge the pike", "Hide under a lily pad"),
     ("Trade the crown", "Offer a riddle"), ("Crown the frog", "Wear it yourself")),
)
# The choice leaves something behind for the next session, even on a bad throw.
ECHO = (
    (("the moonbeam you climbed", "the owl you woke"), ("the silver door", "those tiny tracks"),
     ("the key you stole", "the key you bargained for")),
    (("the crown you dived for", "the duck you borrowed"), ("the pike you challenged", "the lily pad you hid under"),
     ("your trade", "your riddle")),
)


def valid(row):
    return (isinstance(row, dict) and isinstance(row.get("cast"), list)
            and all(isinstance(i, str) and i for i in row["cast"])
            and 3 <= len(set(row["cast"])) == len(row["cast"]) <= 5
            and row.get("title") in TALES and isinstance(row.get("moves"), list)
            and len(row["moves"]) <= 4 and all(type(i) is int and 0 <= i <= 3 for i in row["moves"])
            and type(row.get("due")) is int and isinstance(row.get("id"), str))


def start(cats, tick, key, title):
    return dict(id=key, title=title, cast=[c.ID for c in cats], moves=[], due=tick)


def moves(row):
    return MOVES[TALES.index(row["title"])][len(row["moves"])]


def prompt(row, cats):
    stage = len(row["moves"])
    title = row["title"]
    tale = TALES.index(title)
    host, thief, guard, *others = [str(c.name) for c in cats]
    if not stage:
        names = [f"{name} plays {part}" for name, part in zip([thief, guard, *others], PARTS[1:])]
        quest = ("Something’s scratching inside the moon. How do you get up there?",
                 "The king of the frogs has lost his crown at the bottom of the river.")[tale]
        opening = (f"{host} draws a map in the dust for a game called {title}. "
                   f"{'. '.join(names)}. “{quest}”")
    else:
        last = row["moves"][-1]
        clue = ECHO[tale][stage - 1][last // 2]
        extra = " And you still owe me a whisker." if last % 2 == 0 else ""
        question = (("There are two ways inside.", "A magpie has the key under one claw.", "The scratching stops."),
                    ("A pike is circling.", "The river asks for a toll.", "The frogs are waiting."))[tale][stage - 1]
        action = (f"{host} smooths out the map", f"{host} puts a pebble in Moth’s path",
                  f"{host} lowers their voice for the end of the tale")[stage - 1]
        opening = f"In {title}, {action}. “Moth, remember {clue}?{extra} {question}”"
    return opening


def play(row, cats, tick, choice):
    """Keep the throw fixed if a menu is reopened."""
    if (not valid(row) or len(row["moves"]) >= 4 or row["due"] > tick or choice not in (0, 1)
            or row["cast"] != [c.ID for c in cats]):
        raise ValueError("Wait for the whole group before continuing the story.")
    stage = len(row["moves"])
    rng = Random(f'{row["id"]}:shell:{stage}')
    bright = rng.randrange(2)
    tale = TALES.index(row["title"])
    host, thief, guard = (str(c.name) for c in cats[:3])
    active = cats[1 + stage % (len(cats) - 1)]
    move = moves(row)[choice]
    line = f" “{move}!” {thief} flips the shell."
    if stage < 3:
        reply = {
            "quiet": "Wait. I think I know a way out of this.",
            "wry": "Can I pay with one of yours?",
            "blunt": "Fine. Take the shortest one.",
            "plain": "How many whiskers do I have left?",
        }[temperament(active)]
        result = (f" Pale side up! “You make it,” {host} purrs."
                  if bright else f" “Dark side. It costs you a whisker,” {host} rules. {active.name} mutters, “{reply}”")
        if bright:
            result += f" {active.name} nudges the shell back. “One more turn?”"
    elif tale == 0:
        result = (" A family of mice spills out. “We were nearly out of moon to eat!”"
                  if not choice else " “Your mother,” squeaks a mouse inside. “You’re late for supper.”")
        result += f" {guard} knocks the map flat laughing."
    else:
        result = (" “Long live King Croak!” Halfway through bowing, " + guard + " gets the hiccups."
                  if not choice else f" {host} lays a bent reed on {thief}’s ears. “Now you have to eat flies.”")
    if stage == 3:
        result = (" Pale side up!" if bright else " Dark side. One last whisker!") + result
    updated = dict(row, moves=row["moves"] + [2 * choice + bright], due=tick + rng.choice((2, 3)))
    return updated, prompt(row, cats) + line + result


def in_camp(world, book, tick, roster, group, native, game, viewer, factory):
    from . import camp_life as life
    from .life_events import brook_record_life
    from integration.quarter_moon.rewards import apply

    row = book.get("story_game")
    rng = Random(f"{world['save_id']}:{group}:story:{tick}")
    if row is not None and (not valid(row) or not isinstance(row.get("group"), str)):
        return
    if row and (row["group"] != group or tick - row["due"] > 6):
        book.pop("story_game")
        row = None
    if row and tick < row["due"]:
        return
    if not row or len(row["moves"]) == 4:
        if not viewer or rng.randrange(24):
            return
        pool = [c for c in roster if c.moons >= 6 and not c.not_working()]
        rng.shuffle(pool)
        for host in pool[:12]:
            friends = [c for c in pool if c is not host
                       and min(life.affinity(host, c)[0], life.affinity(c, host)[0]) >= 30]
            if len(friends) >= 2:
                cast = [host, *friends[:rng.randint(2, 4)]]
                break
        else:
            return
        title = rng.choice(TALES) if not row else TALES[1 - TALES.index(row["title"])]
        row = start(cast, tick, f"{world['save_id']}:story:{tick}", title)
        row["group"] = group
    else:
        present = {c.ID: c for c in roster if not c.not_working()}
        if any(i not in present for i in row["cast"]):
            return
        cast = [present[i] for i in row["cast"]]
    updated, text = play(row, cast, tick, rng.randrange(2))
    if len(updated["moves"]) == 4:
        updated["due"] = tick + 12
    book["story_game"] = updated
    for first, second in zip(cast, cast[1:] + cast[:1]):
        bond = native.relation(first, second)
        apply(game, bond, "comfort", 1)
        bond.log.append(text)
    audience = cast + ([viewer] if viewer else [])
    ids = [c.ID for c in audience]
    notes = dict(tick=tick, ww_tick=tick, actors=row["cast"], group=group, topic="story_game",
                 thread=row["id"], stage=len(row["moves"]), warm=True)
    from .clan_relations import groups
    residence = groups(game.clan).get(group, game.clan)
    brook_record_life(audience, game.clan.age, residence.name, life.KIND, text, notes,
                      row["id"] + f":{len(row['moves'])}", observers=ids)
    if viewer:
        if factory is None:
            from scripts.event_class import Single_Event as factory
        event = factory(escape(text), ["misc", "relation"], ids)
        event._ww_event_unknown_fields = {life.WITNESSES: dict(actors=row["cast"], witnesses=ids, story_game=True)}
        game.cur_events_list.append(event)
    return notes

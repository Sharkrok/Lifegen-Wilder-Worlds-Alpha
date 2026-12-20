from html import escape
import random
import sys

from dialogue.voices import disposition, temperament, upbringing
from .clan_relations import groups
from .hearing_jurisdiction import current_group, official, shunned
from .services import history_beginning, optional_callback
from .sneaking import present
from .twoleg_food import _change, tick


KEY = "ww_family_meetings"
WARY = ("hostile", "guarded")
LABELS = {
    "meet": ("Keep walking", "Stop and talk"),
    "compare": ("Leave it there", "Ask another question"),
    "ask": ("I need time", "Am I your kit?"),
    "offer": ("I need space", "Can we start over?"),
    "visit": ("Another day", "Spend time together"),
    "invite": ("Keep meeting here", "Come live with us?"),
}


def book(child):
    row = (child.history.beginning or {}).get(KEY)
    if (isinstance(row, dict) and row.get("child") == child.ID
            and isinstance(row.get("cats"), dict)):
        return row
    return None


def matched(story):
    clues = story.get("clues") if isinstance(story, dict) else None
    if not isinstance(clues, dict) or not isinstance(clues.get("age"), dict):
        return False
    first = clues["age"].get("week")
    return type(first) is int and any(
        isinstance(detail := clues.get(key), dict)
        and type(detail.get("week")) is int and detail["week"] > first
        for key in ("litter", "name", "home", "coat")
    )


def confirmed(child, viewer):
    if viewer is not child or child is None:
        return ()
    row = book(child)
    if not row:
        return ()
    return tuple(pid for pid in (child.parent1, child.parent2)
                 if pid and isinstance((story := row["cats"].get(pid)), dict)
                 and story.get("recognized") is True and matched(story))


def place(child, parent, owner, game):
    if (parent is None or parent is child or owner.all_cats.get(parent.ID) is not parent
            or parent.ID not in (child.parent1, child.parent2)
            or parent.ID in getattr(child, "adoptive_parents", ())
            or parent.dead or parent.faded or parent.moons <= child.moons
            or parent.not_working() or child.moons < 6 or child.not_working()
            or not present(child, owner, game)):
        return None
    home = current_group(child, game.clan)
    other = current_group(parent, game.clan)
    if home == other:
        return "camp" if present(parent, owner, game) else None
    away = optional_callback(game, "native.camp.away_on_journey")
    if (shunned(child, home) or parent.status.is_exiled(home)
            or parent.status.is_lost(home) or (away and away(parent))):
        return None
    if other:
        if parent.status.is_lost(other) or shunned(parent, other):
            return None
        return "border"
    if parent.status.is_outsider and parent.status.is_near(home):
        return "edge"
    return None


def clue(child, parent, owner, game, story):
    seen = story["clues"]
    name = str(parent.name)
    tone = temperament(parent)
    if "age" not in seen:
        age = child.moons
        answer = {
            "quiet": "I had a kit who’d be about your age now.",
            "blunt": "That’s how old my kit would be. Give or take a few days.",
            "wry": "So my little scrap would be as big as you by now.",
        }.get(tone, "I had a kit that many moons ago.")
        return "age", (f'“How old are you?” {name} asks.\n\n“{age} moons. Why?”\n\n'
                       f'For a moment you think you won’t get an answer. “{answer}”')
    from .parentage_visibility import display_blood
    from . import found_parentage, initial_parentage

    records = child.history.beginning or {}
    family = records.get(found_parentage.KEY)
    start = records.get(initial_parentage.KEY)
    if not initial_parentage.valid(start) or start["state"] != "born":
        start = {}
    if not found_parentage.valid(family):
        family = start
    if (family.get("world") != str(game.clan.name) or child.ID not in family.get("members", ())
            or set(family.get("parents", ())) != {child.parent1, child.parent2}):
        family = {}
    for pid in display_blood(child, child):
        known = owner.all_cats.get(pid)
        if (known is not None and pid != parent.ID and not known.faded
                and "name" not in seen and family.get("names", {}).get(pid) == str(known.name)):
            return "name", (f'“What was your kit’s other parent called?”\n\n'
                            f'“{known.name},” {name} says. “Why? Do you know that name?”')
    litter = family.get("members", [])
    if ("litter" not in seen and child.ID in litter and len(litter) > 1
            and all((kit := owner.all_cats.get(pid)) is not None
                    and set((kit.parent1, kit.parent2)) == set((child.parent1, child.parent2))
                    and (pid == child.ID or child.relationships.get(pid) is not None
                         and set(child.adoptive_parents).intersection(kit.adoptive_parents))
                    for pid in litter)):
        count = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}.get(len(litter), str(len(litter)))
        return "litter", (f'“Was there just one kit?” you ask.\n\n'
                          f'“There were {count} of them,” {name} says. '
                          '“I used to count noses every time I woke up.”')
    if ("home" not in seen and start and start["world"] == str(game.clan.name)
            and child.ID in start["members"] and parent.ID in start["parents"]
            and start["group"] == current_group(child, game.clan)
            and set(start["adopters"]).intersection(child.adoptive_parents)):
        home = groups(game.clan)[start["group"]]
        return "home", (f'“Where did your kit go?”\n\n“{home.name}Clan took my little one in,” '
                        f'{name} says. “I used to wonder who made room in their nest.”')
    if "coat" not in seen:
        colour = str(getattr(getattr(child, "pelt", None), "colour", "") or "").lower()
        colour = {"palegrey": "pale grey", "darkgrey": "dark grey", "paleginger": "pale ginger",
                  "darkginger": "dark ginger", "lightbrown": "light brown",
                  "darkbrown": "dark brown", "golden-brown": "golden brown"}.get(colour, colour)
        if colour and colour.replace(" ", "").isalpha():
            return "coat", (f'“What did your kit look like?”\n\n'
                            f'“{colour.capitalize()} fur.” {name} looks down at your paws. '
                            '“The very same shade as yours.”')
    return None


def opening(parent, where, story, rng):
    name = str(parent.name)
    if story.get("reconciled") and story.get("visits", 0) % 2:
        if where == "camp":
            return f"{name} leaves a space beside them as you settle down to eat."
        if where == "border":
            return f"Just as you’re about to turn back, you hear {name} call from across the border."
        return f"You know that pawstep now. You turn to greet {name} before they come into view."
    if story.get("clues"):
        if where == "camp":
            return f"{name} catches your eye across the clearing and comes over."
        if where == "border":
            return f"On the other side of the scent line, {name} stops to wait for you."
        return f"You spot {name} again, a few tail-lengths beyond the last scent mark."
    if where == "camp":
        start = rng.choice((f"You find {name} washing behind one ear in a patch of sun.",
                            f"As you cross the clearing, {name} looks up from a meal."))
    elif where == "border":
        start = rng.choice((f"A twig snaps. {name} stands just beyond the scent line.",
                            f"You spot {name} on the far side of the border. Your eyes meet."))
    else:
        start = rng.choice((f"At the edge of Clan territory, you nearly bump noses with {name}.",
                            f"You catch a flicker of movement beyond the last scent mark. It’s {name}."))
    if upbringing(parent) == "kittypet" and where == "edge" and temperament(parent) == "wry":
        return start + ' “My housefolk think I’m asleep in the garden,” the kittypet confides.'
    return start


def scene(child, parent, where, story, rng):
    start = opening(parent, where, story, rng)
    if story.get("reconciled"):
        if disposition(parent, child) in WARY:
            return "visit", start + " Neither of you knows quite where to begin."
        if story["visits"] % 2:
            return "visit", start + ' “I was hoping I’d see you today.”'
        return "visit", start + ' “Have you got time to sit with me a while?”'
    if story.get("recognized"):
        return "offer", start + ' “I wasn’t sure you’d want to see me again.”'
    if matched(story):
        return "ask", start + "\n\n" + connection(story)
    if story["clues"]:
        return "compare", start + " Last time, you heard about a kit who’d be your age by now. You’ve been wondering what happened to them."
    return "meet", start


def connection(story):
    match = {"litter": "Even the number of kits matches your litter.",
             "name": "That’s your parent’s name.",
             "coat": "You look down at your own fur. The same colour, too.",
             "home": "Your own Clan took you in as a kit."}
    detail = next((line for key, line in match.items() if key in story["clues"]), "")
    return f"That kit would be your age. {detail} Could it be you?"


def queue(data, parent, where, group, now, action, text):
    data["pending"] = dict(id=f"{data['child']}|{parent.ID}|{now}|{action}",
                           parent=parent.ID, place=where, group=group, tick=now,
                           action=action, text=text)


def advance(game, owner, rng=random):
    child = getattr(game.clan, "your_cat", None)
    if (child is None or not (getattr(child, "parent1", None) or getattr(child, "parent2", None))
            or child.dead or child.faded or child.moons < 6):
        return
    from .parentage_visibility import display_blood

    data = book(child)
    if not data:
        if KEY in (child.history.beginning or {}):
            return
        data = dict(child=child.ID, world=str(game.clan.name), cats={})
    if data.get("world") != str(game.clan.name):
        return
    now = tick(game)
    if data.get("last") == now:
        return
    data.pop("pending", None)
    known = display_blood(child, child)
    options = []
    for pid in dict.fromkeys((child.parent1, child.parent2)):
        story = data["cats"].get(pid, {})
        if (not pid or not isinstance(story, dict)
                or (pid in data["cats"] and (not isinstance(story.get("clues"), dict)
                    or type(story.get("visits")) is not int or type(story.get("next", 0)) is not int))
                or story.get("done") or story.get("next", 0) > now
                or pid in known and not story.get("recognized")):
            continue
        parent = owner.all_cats.get(pid)
        where = place(child, parent, owner, game)
        if where:
            options.append((parent, where))
    if not options:
        return
    parent, where = rng.choice(options)
    story = data["cats"].get(parent.ID, {})
    if rng.random() >= (.42 if story else .22):
        return
    story = data["cats"].setdefault(parent.ID, dict(clues={}, visits=0))
    action, text = scene(child, parent, where, story, rng)
    data["last"] = now
    queue(data, parent, where, current_group(child, game.clan), now, action, text)
    history_beginning(child)[KEY] = data


def pending(game, owner):
    child = game.clan.your_cat
    data = book(child) if child is not None else None
    row = data.get("pending") if data else None
    if (not isinstance(row, dict) or data.get("world") != str(game.clan.name)
            or not all(isinstance(row.get(key), str) for key in ("id", "parent", "action", "text"))
            or row["action"] not in LABELS or row.get("tick") != tick(game)
            or row.get("group") != current_group(child, game.clan)):
        return None
    parent = owner.all_cats.get(row["parent"])
    story = data["cats"].get(row["parent"])
    if (not parent or not row.get("place") or place(child, parent, owner, game) != row["place"]
            or not isinstance(story, dict) or not isinstance(story.get("clues"), dict)
            or type(story.get("visits")) is not int):
        return None
    if not story.get("recognized"):
        from .parentage_visibility import display_blood

        if parent.ID in display_blood(child, child):
            return None
    return row, parent


def button_labels(row):
    return LABELS[row["action"]]


def question(row, parent):
    return row["text"]


def refresh(screen, game, *, force=False):
    from .twoleg_food_ui import refresh as show

    return show(screen, game, force=force, backend=sys.modules[__name__],
                attribute="family_meeting", question=question)


def leader_for(child, parent, owner, game):
    home = current_group(child, game.clan)
    if not parent.status.is_outsider or place(child, parent, owner, game) != "edge":
        return None
    for pid in parent.get_children():
        kit = owner.all_cats.get(pid)
        if (kit and kit is not child and not kit.dead and not kit.faded and kit.moons < 12
                and kit.status.group_ID == parent.status.group_ID):
            return None
    leader = official(owner, game.clan, home, "leader")
    if leader and present(leader, owner, game) and not leader.not_working():
        return leader
    return None


def willing(parent, child, rng, *, move=False):
    stance = disposition(parent, child)
    if stance == "hostile":
        return False
    odds = {"guarded": .12, "neutral": .60, "friendly": .79, "close": .93,
            "devoted": 1.0}.get(stance, .67)
    if temperament(parent) == "quiet":
        odds -= .12
    if move:
        odds -= .18
        if upbringing(parent) == "kittypet" or parent.mate:
            odds -= .18
    return rng.random() < odds


def converse(child, parent, owner, game, data, row, accept, rng):
    action, now = row["action"], row["tick"]
    story = data["cats"][parent.ID]
    story["next"] = now + 2
    name = str(parent.name)
    leader = None
    change = 0
    def follow(kind, text):
        queue(data, parent, row["place"], row["group"], now, kind, text)

    if not accept:
        if action == "invite":
            story["done"] = True
            return f'You and {name} agree to keep meeting here. Neither of you has to leave home.', 0, None
        if action == "offer":
            story["next"] = now + 10
            return f'“I need some time,” you tell {name}. “Let me come to you.”', 0, None
        if action == "ask":
            return f'You almost ask {name} about the kit. The words stick in your throat.', 0, None
        return f'You nod to {name} and carry on. Maybe another day.', 0, None

    stance = disposition(parent, child)
    if action in ("meet", "compare"):
        if stance == "hostile" or (stance == "guarded" and rng.random() < .55):
            if action == "meet":
                return f'“I can’t stop.” {name} hurries past without looking back.', 0, None
            return f'“Why do you want to know?” {name} turns away before you can answer.', 0, None
        detail = clue(child, parent, owner, game, story)
        if not detail:
            return f'“I wish I could tell you more.” {name} falls silent.', 0, None
        key, words = detail
        story["clues"][key] = dict(week=now, words=words)
        text = f"{row['text']}\n\n{words}"
        if matched(story):
            follow("ask", words + "\n\n" + connection(story))
        change = 2
    elif action == "ask":
        if not matched(story):
            return f"You’re still not sure what to ask {name}.", 0, None
        if stance == "hostile" or (stance == "guarded" and rng.random() < .65):
            return f'“Could I be your kit?”\n\n{name} looks away. “I can’t talk about this. Please.”', 0, None
        story["recognized"] = True
        words = {"blunt": "Yes. You’re my kit. I should’ve told you as soon as I was sure.",
                 "quiet": "I kept hoping you’d ask. Yes. You’re my kit.",
                 "wry": "I’ve had moons to think of something clever to say. Yes, little one. You’re my kit."}
        reply = words.get(temperament(parent), "Yes. You’re my kit. I never thought I’d get to say that to you.")
        text = f'“Am I your kit?”\n\n{name} takes a shaky breath. “{reply}”'
        follow("offer", text)
    elif action == "offer":
        if not willing(parent, child, rng):
            story["next"] = now + 12
            return f'“Can we start over?” you ask.\n\n{name} shakes their head. “I can’t promise you that. Not yet.”', 0, None
        story["reconciled"] = True
        text = f'“Can we start over?”\n\n“Could we start with today?” {name} asks. “Tell me about the cats who raised you.”'
        if not child.adoptive_parents:
            text = f'“Can we start over?”\n\n{name} makes room beside you. “Tell me about the first time you left camp.”'
        change = 6
    elif action == "visit":
        if stance in WARY:
            return f'You sit down beside {name}. “I’m still hurt,” they murmur. “Give me a little longer.”', 0, None
        visits = (
            f'“What were you like as a kit?” {name} asks. Before long you’re both swapping stories about the trouble you used to get into.',
            f'You ask {name} to show you how they stalk a mouse. Halfway through, you catch yourself tipping your head the very same way.',
            f'{name} starts to smooth a stray tuft behind your ear, then hesitates. You lean a little closer.',
        )
        text = visits[story["visits"] % len(visits)]
        story["visits"] += 1
        change = 5
        if story["visits"] >= 2:
            if row["place"] != "edge":
                story["done"] = True
            elif leader_for(child, parent, owner, game) and disposition(child, parent) not in WARY:
                follow("invite", text + "\n\nAs you get up to leave, you wonder what it would be like to walk home together.")
    else:
        leader = leader_for(child, parent, owner, game)
        if not leader:
            return f'You and {name} agree to talk about joining the Clan another day.', 0, None
        story["done"] = True
        if not willing(parent, child, rng, move=True):
            reason = ("My housefolk would look for me every night." if upbringing(parent) == "kittypet"
                      else "I’ve made a home here, too.")
            return f'“Would you come live with me?”\n\n{name} rests their tail against yours. “{reason} I’ll still meet you here.”', 0, None
        if leader is not child and (disposition(leader, parent) in WARY or
                disposition(leader, child) == "hostile" or rng.random() < .18):
            story["done"] = False
            story["next"] = now + 12
            return f'{name} agrees to ask for a place in the Clan. You bring the request to {leader.name}, who shakes their head. “I need to know this cat better first.”', 0, leader
        from .origin_search import _join

        _join(parent, row["group"], owner, game)
        story["joined"] = True
        welcome = "You welcome" if leader is child else f"{leader.name} welcomes"
        clan = groups(game.clan)[row["group"]]
        text = (f'“I’d like that,” {name} says. This time you walk back together. '
                f'{welcome} {name} into {clan.name}Clan. “Where do you sleep?” {name} whispers. “Is there room nearby?”')
        change = 8
    return text, change, leader


def answer(game, owner, *, clan, witness, identifier, report, rng=random):
    from scripts.event_class import Single_Event
    from .life_events import brook_record_life
    from .transfer_transaction import moving

    if game.clan is not clan or clan.your_cat is not witness:
        return False
    current = pending(game, owner)
    if not current or current[0]["id"] != identifier:
        return False
    row, parent = current
    parties = None if row["action"] == "invite" else (witness, parent)
    with moving(game, owner, rng=rng, participants=parties):
        data = book(witness)
        data.pop("pending")
        text, gain, leader = converse(witness, parent, owner, game, data, row, report, rng)
        if gain:
            for a, b in ((witness, parent), (parent, witness)):
                _change(a, b, (("like", gain), ("trust", gain), ("comfort", gain)), text)
        if report or row["action"] in ("offer", "invite"):
            people = [witness, parent]
            name_clue = data["cats"][parent.ID]["clues"].get("name")
            if name_clue and name_clue["week"] == row["tick"] and name_clue["words"] in text:
                for pid in (witness.parent1, witness.parent2):
                    other = owner.all_cats.get(pid)
                    if other is not None and other is not parent:
                        people.append(other)
            if leader is not None and leader is not witness:
                people.append(leader)
            brook_record_life(
                people, clan.age, clan.name, "A quiet conversation", text,
                dict(ww_tick=row["tick"]), key="family_meeting|" + identifier,
                recipients=[witness.ID], observers=[witness.ID],
            )
            game.cur_events_list.append(Single_Event(escape(text), "misc", [p.ID for p in people]))
    return True

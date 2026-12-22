"""Conversations with a living parent whose identity the player hasn't learned."""
from html import escape
import random
import sys

from dialogue.voices import disposition, temperament, upbringing
from .clan_relations import groups
from .hearing_jurisdiction import current_group, official, shunned
from .services import history_beginning, optional_callback
from .sneaking import in_camp
from .twoleg_food import _change, tick


KEY = "ww_family_meetings"
WARY = ("hostile", "guarded")
LABELS = {
    "meet": ("Keep walking", "Stop and talk"),
    "compare": ("Leave it there", "Ask another question"),
    "ask": ("I need time", "Am I your kit?"),
    "offer": ("I need space", "Can we start over?"),
    "explain": ("I'm not ready", "What happened to us?"),
    "visit": ("Another day", "Spend time together"),
    "invite": ("Keep meeting here", "Come live with us?"),
}


SEPARATION_REASONS = {
    "found": {
        "flood": "The rain came down so hard that the stream flooded our den. By the time I could get back through the water, you’d been taken to safety.",
        "dog": "A dog tore through the place where we were nesting. I tried to lead it away. When I lost it and turned back, the nest was empty.",
        "den_collapse": "Part of the bank gave way over the nest. I couldn’t get through the fallen roots. Someone else must have reached you from the other side.",
        "fire": "There was a fire. Everything smelled of smoke, even the ground. I searched until my paws burned, but I couldn't find your scent anywhere.",
        "twoleg_work": "Twolegs came to tear up the place we’d been sheltering. I was driven away and couldn't get back until they were finished. You were gone by then.",
        "sickness": "I went looking for somewhere warmer for you. I was already ill and by the time I found my way back, there was a trail of strange cats leading away from the nest.",
        "predator": "Something came after our nest one night. I ran to draw it away from you. I thought I’d only be gone a few heartbeats, but I couldn’t find my way back until dawn.",
    },
    "adopted": {
        "hunger": "There was hardly any prey where we lived, and I could see you weren't putting on weight. I hoped there'd be enough milk and fresh-kill in a Clan nursery.",
        "illness": "Illness had made caring for you nearly impossible. Even finding enough prey to eat was a struggle. I was afraid you wouldn’t survive without a Clan’s medicine cat and nursery.",
        "cold": "The cold had crept right into our nest. There was no dry bedding left anywhere. I thought you had a better chance in the warmth of a Clan nursery.",
        "unsafe_home": "It wasn't safe where we were living. I'd heard about the Clans and their guarded camps. I wanted you somewhere you could sleep without being frightened awake.",
        "moving": "We had to leave the place we’d been sheltering, and you were too small to make a long journey. I hoped the cats on this land would raise you safely.",
        "no_milk": "You were so hungry, and there wasn’t enough milk for you. I couldn't bear to listen to you cry. I thought a nursing cat in a Clan might be able to look after you.",
        "danger": "It seemed as though every fox and dog in the territory had found our shelter. There was no way to guard the nest all day and still hunt for enough prey. I hoped the Clan would take you.",
    },
    "other_clan": {
        "scarcity": "There was scarcely enough prey to keep our own nursery fed. I thought you'd have more chance of surviving with a Clan whose hunters could feed you.",
        "fighting": "Life in my Clan was getting dangerous. Cats were fighting over territory and I was afraid you'd be hurt if you stayed. I hoped the Clan that raised you would be safer.",
        "unwelcome": "I was afraid the Clan wouldn't accept you. I couldn't bear the thought of you spending every moon of your life being treated like an outsider.",
        "ill_parent": "Illness had made caring for you difficult, and there wasn't a cat who could tend to us properly. I thought a nursery in another Clan could give you a safer start.",
        "displaced": "We'd been driven from the shelter where we'd been living. There wasn't anywhere I could keep you warm. I hoped the cats beyond our border would take you in.",
        "no_shelter": "There was too little shelter even for the cats already in our care. I made a choice I’ve wondered about ever since. I hoped you’d have a proper nest in another Clan.",
    },
    "twoleg": {
        "carried_away": "Our Twolegs picked you up one day and carried you outside. I followed as far as I could, but they shut me inside. They never brought you home.",
        "moving_nest": "The Twolegs started carrying everything out of the nest. I was shut in another room while they took you away. I couldn't get out to follow.",
        "different_homes": "The Twolegs kept taking kits away to other nests. When they took you, I thought they'd done the same thing. I didn't find out you'd been left outside.",
        "dumped": "I watched a Twoleg carry you off in a box. They came back without it. I searched the places they usually went, but I couldn't find you.",
        "closed_door": "Someone opened the nest and took you out while I was eating. By the time I realized you'd gone, the door was shut. I couldn't follow your scent.",
        "monster": "They carried you into a monster. I ran after it until I couldn't keep up. I didn't know where they had left you or even if you were still alive.",
    },
    "one_parent": {
        "safe_nest": "Your other parent had somewhere safe to raise you. I didn't have a place of my own where a kit could live, so you stayed with them.",
        "lost_contact": "We had to go different ways while you were still very small. I lost track of where your other parent had taken you, and the trail had long gone cold when I came looking.",
        "long_journey": "I had a long way to travel, and I knew you couldn't make the journey. Your other parent was able to stay somewhere safer with you.",
        "disagreement": "Your other parent and I couldn't agree about where we'd raise you. In the end you stayed with them. By the time I tried to make things right, I couldn't find you.",
        "separate_homes": "Our lives were pulling us in different directions. You were settled with your other parent and I was afraid dragging you along would do more harm than good.",
        "unable_to_raise": "I wasn't in a position to look after a kit. Your other parent was the one who could give you a home. I thought there would be time to see you again.",
    },
    "unaware": {
        "late_rumor": "I heard much later that there had been a kit, but no one had told me for certain that you were mine. I didn’t know where to look for you.",
        "no_message": "Your other parent and I lost touch. No message about your birth reached me, and I had no way of knowing you were waiting for me.",
        "wrong_place": "I was living somewhere else when you were born. By the time I heard there might have been a kit, I had no idea where to find you.",
        "uncertain": "I wondered whether I might have had a kit, but I couldn't know for certain. I never thought I'd meet you and get to ask.",
        "silence": "I never heard anything about the birth. I wish I’d known there was a kit I ought to be looking for.",
        "missed_chance": "I lost contact with your other parent before you were born. I kept wondering what had happened, but I didn't have anyone I could ask.",
    },
    "private_parent": {
        "secrecy": "We kept our relationship quiet. You were raised with the parent the Clan knew about, and I stayed away because I was afraid of what would happen if the truth got out.",
        "different_homes": "Your other parent had a home where you could stay. There wasn't a way for me to be there without cats starting to ask questions.",
        "fear": "I was frightened the others would judge your parentage. I told myself it was safer for you if I kept my distance. I should have thought about what that would mean when you grew up.",
        "agreement": "We thought it would be easier for you to grow up if the Clan only knew about one of us. I wish we'd talked about what would happen when you started asking questions.",
        "distance": "We could meet away from the cats who knew us, but I couldn't openly come and go from your nest. Before I knew it, you were growing up without me.",
        "uncertainty": "I never knew how to approach you without bringing questions down on your other parent. I kept putting it off. Then moons passed, and you barely knew who I was.",
    },
}


def separation_context(child, game, parent=None):
    from . import conception_sources, found_parentage, initial_parentage, starting_families

    beginning = child.history.beginning or {}
    parents = {p for p in (child.parent1, child.parent2) if p}
    world = str(game.clan.name)
    initial = beginning.get(initial_parentage.KEY)
    if (not initial_parentage.valid(initial) or initial["world"] != world
            or initial["state"] != "born" or child.ID not in initial["members"]
            or set(initial["parents"]) != parents):
        initial = None
    found = found_parentage.row_for(child)
    if found and found["world"] != world:
        found = None
    birth = beginning.get(conception_sources.BIRTH)
    if (not conception_sources.valid_birth(birth) or child.ID not in birth["members"]
            or birth["conception"]["source"]["world"] != world
            or set((birth["conception"]["source"]["mother"], birth["conception"]["source"]["other"])) != parents):
        birth = None
    starting = beginning.get(starting_families.KEY)
    if (not starting_families.valid(starting) or starting["world"] != world
            or starting["subject"] != child.ID or set(starting["parents"]) != parents):
        starting = None
    record = found or initial or birth or starting or {}
    members = record.get("members", [child.ID])
    date = record.get("created_tick", record.get("birth_tick", record.get("tick", record.get("created", 0))))
    seed = "|".join([world, *sorted(parents), *sorted(members), str(date)])
    history_kind = initial["kind"] if initial else None
    backstory = starting["backstory"] if starting else (getattr(child, "backstory", "") or "")
    cross = beginning.get("brook_cross_parentage")
    secret = beginning.get("ww_secret_litter")
    if (isinstance(cross, dict) and cross.get("known_to_clans") is False
            and {cross.get("mother_id"), cross.get("father_id")} == parents
            or isinstance(secret, dict) and secret.get("known_to_clan") is False
            and {secret.get("public_parent"), secret.get("other_parent")} == parents):
        return "private_parent", seed
    if birth and len(birth["public"]) == 1 and not child.adoptive_parents:
        if parent is not None and not conception_sources.known_birth(parent, birth):
            return "unaware", seed
        return "one_parent", seed
    if history_kind in initial_parentage.ONE or (found and found["source"] == "native_arrival_family"):
        return "one_parent", seed
    initial_litter = found and found["source"] == "native_initial_birth"
    if history_kind in initial_parentage.ADOPTED or history_kind in ("birth_no_parents", "birth_alone") or initial_litter:
        if initial_litter and len(found["public"]) == 1:
            return "one_parent", seed
        if parent is not None:
            first_rank = next((entry.get("rank") for entry in getattr(parent.status, "group_history", ())
                               if isinstance(entry, dict) and entry.get("rank")), None)
            if str(first_rank) == "kittypet" or (first_rank is None and
                    str(getattr(parent, "backstory", "")).startswith(("kittypet", "current_kittypet"))):
                return "twoleg", seed
        adopted = history_kind in initial_parentage.ADOPTED or (history_kind is None and child.adoptive_parents)
        return ("adopted" if adopted else "found"), seed
    if backstory == "abandoned1":
        return "found", seed
    if backstory == "abandoned4":
        return "twoleg", seed
    if backstory == "abandoned3":
        return "other_clan", seed
    if backstory == "abandoned2" or (found and found["source"] == "native_adopted_litter"):
        return "adopted", seed
    if (found and len(found["public"]) == 1) or backstory.startswith(("outsider_roots", "halfclan")):
        return "one_parent", seed
    return ("adopted" if child.adoptive_parents else "found"), seed


def separation_words(child, parent, game, data, now, *, paired=False):
    category, seed = separation_context(child, game, parent)
    parents = sorted(p for p in (child.parent1, child.parent2) if p)
    saved = data.get("separation")
    if (not isinstance(saved, dict) or saved.get("parents") != parents
            or not isinstance(saved.get("category"), str) or saved["category"] not in SEPARATION_REASONS
            or not isinstance(saved.get("reason"), str) or saved["reason"] not in SEPARATION_REASONS[saved["category"]]):
        reason = random.Random(seed).choice(tuple(SEPARATION_REASONS[category]))
        saved = data["separation"] = dict(parents=parents, category=category, reason=reason)
    story = data["cats"][parent.ID]
    shared = paired and any(
        pid != parent.ID and isinstance(other, dict) and other.get("separation_heard") == now
        for pid, other in data["cats"].items()
    )
    story["separation_heard"] = now
    name = str(parent.name)
    if shared:
        return f'{name} lowers their head. “That’s what happened. I’m glad you finally know.”'
    reply = SEPARATION_REASONS[saved["category"]][saved["reason"]]
    if saved["category"] == "unaware" and category != "unaware":
        reply = "We lost contact before you were born. Your other parent didn't know where you were, and by the time we could have talked about you, you were already growing up."
    elif category == "unaware" and saved["category"] != "unaware":
        reply = "I never learned for certain that you were my kit. By the time I heard there might have been a litter, I had no way of knowing where you were."
    lead = {
        "quiet": f'{name} goes quiet for a long time before answering.',
        "blunt": f'{name} meets your gaze.',
        "wry": f'For once, {name} has no clever answer ready.',
    }.get(temperament(parent), f'{name} draws a shaky breath.')
    return f'“What happened when I was a kit? Why did we get separated?”\n\n{lead} “{reply}”'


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
    if viewer is None or child is None:
        return ()
    row = book(child)
    if not row:
        return ()
    from .family_confidences import heard_from_child

    return tuple(pid for pid in (child.parent1, child.parent2)
                 if pid and isinstance((story := row["cats"].get(pid)), dict)
                 and story.get("recognized") is True and matched(story)
                 and (viewer is child or viewer.ID == pid
                      or heard_from_child(child, viewer, pid, row.get("world"), story)))


def place(child, parent, owner, game, *, on_patrol=False):
    if (parent is None or parent is child or owner.all_cats.get(parent.ID) is not parent
            or parent.ID not in (child.parent1, child.parent2)
            or parent.ID in getattr(child, "adoptive_parents", ())
            or parent.dead or parent.faded or parent.moons <= child.moons
            or parent.not_working() or child.moons < 6 or child.not_working()
            or (not on_patrol and not in_camp(child, owner, game))):
        return None
    home = current_group(child, game.clan)
    other = current_group(parent, game.clan)
    if home == other:
        return "camp" if in_camp(parent, owner, game) else None
    away = optional_callback(game, "native.camp.away_on_journey")
    if (shunned(child, home) or parent.status.is_exiled(home)
            or parent.status.is_lost(home)):
        return None
    if other and parent.in_camp:
        if not in_camp(parent, owner, game):
            return None
    elif away and away(parent):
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
        category, _ = separation_context(child, game, parent)
        if category == "unaware":
            return "age", (f'“How old are you?” {name} asks.\n\n“{age} moons. Why?”\n\n'
                           '“I’ve wondered if I might have had a kit about your age.”')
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


def meeting_site(game, child, parent, where):
    if where == "camp":
        return None
    callback = optional_callback(game, "native.family.border-site")
    if callback:
        site = callback(current_group(parent, game.clan) if where == "border" else None)
        if site:
            return site
    if where == "edge":
        return {"id": "border_outer", "name": "outer border"}
    other = groups(game.clan).get(current_group(parent, game.clan))
    return {"id": None, "name": f"{other.name}Clan border" if other else "Clan border"}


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
        start = rng.choice((f"You nearly bump noses with {name} as they step out from the undergrowth.",
                            f"You catch a flicker of movement beyond the last scent mark. It’s {name}.",
                            f"A cat's scent drifts over the boundary. You follow it until {name} steps into view."))
    if upbringing(parent) == "kittypet" and where == "edge" and temperament(parent) == "wry":
        return start + ' “My housefolk think I’m asleep in the garden,” the kittypet confides.'
    return start


def scene(child, parent, where, story, rng, now):
    start = opening(parent, where, story, rng)
    if story.get("recognized") and matched(story) and "separation_heard" not in story:
        return "explain", start + " You've been wondering what happened before you were old enough to remember."
    if story.get("reconciled"):
        if (where == "edge" and story["visits"] >= 2
                and now >= story.get("invite_after", 0)
                and disposition(parent, child) not in WARY
                and disposition(child, parent) not in WARY):
            return "invite", start + " You wonder whether they would consider coming home with you."
        if disposition(parent, child) in WARY:
            return "visit", start + " Neither of you knows quite where to begin."
        if story.get("stay") and story["visits"] % 3 == 2:
            return "visit", start + ' “See? I told you I’d be here.”'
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


def queue(data, parent, where, group, now, action, text, *, companion=None, companion_active=True, site=None, patrol=False):
    data["pending"] = dict(id=f"{data['child']}|{parent.ID}|{now}|{action}",
                           parent=parent.ID, place=where, group=group, tick=now,
                           action=action, text=text, companion=companion, companion_active=companion_active,
                           site=site, patrol=patrol)


def partners(first, second):
    return (second.ID in getattr(first, "mate", ())
            and first.ID in getattr(second, "mate", ()))


def advance(game, owner, rng=random, *, patrol_site=None):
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
    if patrol_site is not None and data.get("pending", {}).get("tick") == now:
        return
    data.pop("pending", None)
    known = display_blood(child, child)
    options = []
    for pid in dict.fromkeys((child.parent1, child.parent2)):
        story = data["cats"].get(pid, {})
        needs_explanation = (isinstance(story, dict) and story.get("recognized")
                             and matched(story) and "separation_heard" not in story)
        if (not pid or not isinstance(story, dict)
                or (pid in data["cats"] and (not isinstance(story.get("clues"), dict)
                    or type(story.get("visits")) is not int or type(story.get("next", 0)) is not int
                    or type(story.get("invite_after", 0)) is not int))
                or story.get("joined") and not needs_explanation or story.get("next", 0) > now
                or pid in known and not story.get("recognized")):
            continue
        parent = owner.all_cats.get(pid)
        where = place(child, parent, owner, game, on_patrol=patrol_site is not None)
        if patrol_site is not None and where != "edge":
            continue
        if story.get("done") and not needs_explanation and not (
                where in ("edge", "border") and story.get("reconciled")
                and story.get("recognized") and matched(story) and story["visits"] >= 2):
            continue
        if where:
            options.append((parent, where))
    if not options:
        return
    parent, where = rng.choice(options)
    story = data["cats"].get(parent.ID, {})
    chance = (.80 if story else .45) if patrol_site is not None else (.42 if story else .22)
    if rng.random() >= chance:
        return
    story = data["cats"].setdefault(parent.ID, dict(clues={}, visits=0))
    if "separation_heard" in story and story.pop("done", False):
        story.update(stay=True, invite_after=now + 24)
    action, text = scene(child, parent, where, story, rng, now)
    companion = None
    companion_active = False
    other_id = child.parent2 if parent.ID == child.parent1 else child.parent1
    other = owner.all_cats.get(other_id)
    if (other is not None and other is not parent and partners(parent, other)
            and parent.status.group_ID == other.status.group_ID
            and place(child, other, owner, game, on_patrol=patrol_site is not None) == where
            and rng.random() < .85):
        companion = other.ID
        companion_active = (other, where) in options
        if companion_active:
            other_story = data["cats"].setdefault(other.ID, dict(clues={}, visits=0))
            if "separation_heard" in other_story and not other_story.get("joined") and other_story.pop("done", False):
                other_story.update(stay=True, invite_after=now + 24)
        text = f"{text} {other.name} is beside {parent.name}."
    site = patrol_site or meeting_site(game, child, parent, where)
    if site:
        text = f"You're near the {site['name']}.\n\n{text}"
    data["last"] = now
    queue(data, parent, where, current_group(child, game.clan), now, action, text,
          companion=companion, companion_active=companion_active,
          site=site, patrol=patrol_site is not None)
    history_beginning(child)[KEY] = data
    return data["pending"]


def patrol_encounter(game, owner, patrol, rng=random):
    route = getattr(patrol, "_ww_territory_route", None) or {}
    site = route.get("site", {})
    child = game.clan.your_cat
    if (child is None or child.dead or child.faded
            or route.get("category") not in ("clangen", "lifegen") or route.get("expedition")
            or site.get("category") != "border" or site.get("kind") != "outer"
            or list(getattr(patrol, "patrol_cats", ())) != [child]):
        return None
    return advance(game, owner, rng, patrol_site={"id": site["id"], "name": site["name"]})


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
    if (not parent or not row.get("place") or place(child, parent, owner, game, on_patrol=bool(row.get("patrol"))) != row["place"]
            or not isinstance(story, dict) or not isinstance(story.get("clues"), dict)
            or type(story.get("visits")) is not int
            or story.get("joined") and row["action"] != "explain"
            or type(story.get("invite_after", 0)) is not int):
        return None
    companion = owner.all_cats.get(row.get("companion"))
    if row.get("companion") and (companion is None or not partners(parent, companion)
            or companion.status.group_ID != parent.status.group_ID
            or place(child, companion, owner, game, on_patrol=bool(row.get("patrol"))) != row["place"]):
        return None
    if row["action"] in ("offer", "visit", "invite", "explain") and not (
            story.get("recognized") is True and matched(story)):
        return None
    if row["action"] == "explain" and "separation_heard" in story:
        return None
    if row["action"] in ("visit", "invite") and not story.get("reconciled"):
        return None
    if row["action"] == "invite" and (row["place"] != "edge" or story["visits"] < 2
                                      or row["tick"] < story.get("invite_after", 0)):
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


def dependent_kits(child, parent, owner):
    return [kit for pid in parent.get_children()
            if (kit := owner.all_cats.get(pid)) is not None and kit is not child
            and not kit.dead and not kit.faded and kit.moons < 12
            and kit.status.group_ID == parent.status.group_ID]


def leader_for(child, parent, owner, game, *, on_patrol=False):
    home = current_group(child, game.clan)
    if not parent.status.is_outsider or place(child, parent, owner, game, on_patrol=on_patrol) != "edge":
        return None
    if dependent_kits(child, parent, owner):
        return None
    leader = official(owner, game.clan, home, "leader")
    if leader and (leader is child and on_patrol or in_camp(leader, owner, game)) and not leader.not_working():
        return leader
    return None


def willing(parent, child, rng, *, move=False, together=False):
    stance = disposition(parent, child)
    if stance == "hostile":
        return False
    odds = {"guarded": .12, "neutral": .60, "friendly": .79, "close": .93,
            "devoted": 1.0}.get(stance, .67)
    if temperament(parent) == "quiet":
        odds -= .12
    if move:
        odds -= .18
        if upbringing(parent) == "kittypet" or (parent.mate and not together):
            odds -= .18
    return rng.random() < odds


def visit_words(child, parent, story, place):
    name = str(parent.name)
    number = story["visits"]
    if number == 0:
        return (f'“What were you like as a kit?” {name} asks. Before long you’re both swapping '
                'stories about the trouble you used to get into.')
    if number == 1:
        return (f'You ask {name} to show you how they stalk a mouse. Halfway through, '
                'you catch yourself tipping your head the very same way.')
    greeting = {
        "quiet": f'You settle beside {name}. For once, neither of you feels the need to fill the silence.',
        "wry": f'“You’re late,” {name} says. “I was beginning to think I’d have to catch my own fleas.”',
        "blunt": f'“I missed you,” {name} says before you can get a word in. “There. I said it.”',
    }.get(temperament(parent), f'{name} starts to smooth a stray tuft behind your ear, then hesitates. You lean a little closer.')
    memory = (f'“Did I ever keep you awake?” you ask. {name} gives a little snort. '
              '“You’re still doing it. I was up half the night wondering how you’ve been.”')
    home = (f'You and {name} walk along the border, one on either side. When the path forks, '
            'you both stop. “Same place next time?” you ask. A tail flicks in answer.'
            if place == "border" else
            f'“If I ever went back with you,” {name} asks, “where would you show me first?” '
            'By the time you’ve finished describing camp, the shadows have crept over your paws.')
    if disposition(child, parent) in WARY:
        return f'“I still have questions,” you tell {name}. “Then ask me one,” they say quietly. “I’ve got time.”'
    return (greeting, home, memory)[(number - 2) % 3]


def converse(child, parent, owner, game, data, row, accept, rng, *, follow_up=True):
    action, now = row["action"], row["tick"]
    story = data["cats"][parent.ID]
    story["next"] = now + 2
    name = str(parent.name)
    leader = None
    change = 0
    def follow(kind, text):
        if follow_up:
            queue(data, parent, row["place"], row["group"], now, kind, text,
                  companion=row.get("companion"), companion_active=row.get("companion_active", True),
                  site=row.get("site"), patrol=row.get("patrol", False))

    if not accept:
        if action == "invite":
            story.update(stay=True, next=now + 6, invite_after=now + 24)
            return f'You and {name} agree to keep meeting here. Neither of you has to leave home.', 0, None
        if action == "offer":
            story["next"] = now + 10
            return f'“I need some time,” you tell {name}. “Let me come to you.”', 0, None
        if action == "ask":
            return f'You almost ask {name} about the kit. The words stick in your throat.', 0, None
        if action == "explain":
            story["next"] = now + 8
            return f"You decide you’re not ready to ask {name} about your past.", 0, None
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
        story.update(recognized=True, recognized_at=now)
        words = {"blunt": "Yes. You’re my kit. I should’ve told you as soon as I was sure.",
                 "quiet": "I kept hoping you’d ask. Yes. You’re my kit.",
                 "wry": "I’ve had moons to think of something clever to say. Yes, little one. You’re my kit."}
        reply = words.get(temperament(parent), "Yes. You’re my kit. I never thought I’d get to say that to you.")
        confirmation = f'{name} takes a shaky breath. “{reply}”'
        explanation = separation_words(child, parent, game, data, now, paired=bool(row.get("companion_active")))
        text = f'“Am I your kit?”\n\n{confirmation}\n\n{explanation}'
        reply_text = explanation.partition("\n\n")[2] or explanation
        follow("offer", confirmation + "\n\n" + reply_text)
    elif action == "explain":
        if stance == "hostile":
            story["next"] = now + 12
            return f'{name} looks away. “I’m not ready to talk about that.”', 0, None
        text = separation_words(child, parent, game, data, now, paired=bool(row.get("companion_active")))
        if not story.get("reconciled"):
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
            story["next"] = now + 12
            return f'You sit down beside {name}. “I’m still hurt,” they murmur. “Give me a little longer.”', 0, None
        text = visit_words(child, parent, story, row["place"])
        story["visits"] += 1
        change = 5 if story["visits"] <= 2 else 1
        if story["visits"] >= 2:
            if row["place"] == "camp":
                story["done"] = True
            elif row["place"] == "border" or story.get("stay"):
                story["next"] = now + 12
            if (row["place"] == "edge" and now >= story.get("invite_after", 0)
                    and disposition(child, parent) not in WARY):
                follow("invite", text + "\n\nAs you get up to leave, you wonder what it would be like to walk home together.")
    else:
        leader = leader_for(child, parent, owner, game, on_patrol=bool(row.get("patrol")))
        if not leader:
            story.update(next=now + 4, invite_after=now + 4)
            if dependent_kits(child, parent, owner):
                return f'“I have kits to look after here,” {name} says. “I can’t just leave them. We can talk about this again when they’re older.”', 0, None
            return f'“I’d like to speak with your leader first,” {name} tells you. “Ask me again when we can find them.”', 0, None
        if not willing(parent, child, rng, move=True, together=bool(row.get("companion") and row.get("companion_active"))):
            story.update(stay=True, next=now + 6, invite_after=now + 24)
            reason = ("My housefolk would look for me every night." if upbringing(parent) == "kittypet"
                      else "I’ve made a home here, too.")
            return f'“Would you come live with me?”\n\n{name} rests their tail against yours. “{reason} I’ll still meet you here.”', 0, None
        if leader is not child and (disposition(leader, parent) in WARY or
                disposition(leader, child) == "hostile" or rng.random() < .18):
            story["done"] = False
            story["next"] = now + 12
            story["invite_after"] = now + 12
            return f'{name} agrees to ask for a place in the Clan. You bring the request to {leader.name}, who shakes their head. “I need to know this cat better first.”', 0, leader
        from .origin_search import _join

        _join(parent, row["group"], owner, game)
        story.update(joined=True, done=True)
        welcome = "You welcome" if leader is child else f"{leader.name} welcomes"
        clan = groups(game.clan)[row["group"]]
        text = (f'“I’d like that,” {name} says. This time you walk back together. '
                f'{welcome} {name} into {clan.name}Clan. “Where do you sleep?” {name} whispers. “Is there room nearby?”')
        change = 8
    if action in ("offer", "visit", "invite") and "separation_heard" not in story:
        text = separation_words(child, parent, game, data, now,
                                paired=bool(row.get("companion_active"))) + "\n\n" + text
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
    companion = owner.all_cats.get(row.get("companion"))
    parties = None if row["action"] == "invite" else tuple(p for p in (witness, parent, companion) if p is not None)
    with moving(game, owner, rng=rng, participants=parties):
        data = book(witness)
        data.pop("pending")
        heard_before = {pid for pid, story in data["cats"].items()
                        if isinstance(story, dict) and "separation_heard" in story}
        text, gain, leader = converse(witness, parent, owner, game, data, row, report, rng)
        people = [witness, parent]
        if companion is not None:
            people.append(companion)
        if companion is not None and row.get("companion_active", True):
            companion_story = data["cats"][companion.ID]
            companion_action, _ = scene(witness, companion, row["place"], companion_story, rng, row["tick"])
            if companion_action == row["action"]:
                other_row = dict(row, parent=companion.ID, companion=parent.ID, text="")
                more, other_gain, other_leader = converse(
                    witness, companion, owner, game, data, other_row, report, rng,
                    follow_up="pending" not in data)
                if report:
                    if row["action"] in ("meet", "compare") and gain and other_gain:
                        first_clues = data["cats"][parent.ID]["clues"]
                        second_clues = companion_story["clues"]
                        if any(detail["week"] == row["tick"] and key in second_clues
                               and second_clues[key]["week"] == row["tick"]
                               for key, detail in first_clues.items()):
                            more = f'{companion.name} nods. “That’s how I remember it, too.”'
                    elif row["action"] == "ask":
                        more = more.removeprefix('“Am I your kit?”\n\n').removeprefix('“Could I be your kit?”\n\n')
                        queued = data.get("pending")
                        if queued and queued["action"] == "offer" and queued["parent"] == parent.ID:
                            reply_part = more.partition("\n\n")[0]
                            first, divider, rest = queued["text"].partition("\n\n")
                            queued["text"] = first + divider + reply_part + ("\n\n" + rest if rest else "")
                    elif row["action"] == "offer" and other_gain:
                        more = f'{companion.name} moves closer. “I’d like to get to know you, too.”'
                    elif row["action"] == "visit" and other_gain:
                        more = (
                            f'{companion.name} laughs and tells you about a prank they pulled as a kit.'
                            if companion_story["visits"] == 1 else
                            f'{companion.name} watches your paws and shows you where to place your weight.'
                            if companion_story["visits"] == 2 else
                            f'{companion.name} settles beside you, content to share the afternoon.')
                    text += "\n\n" + more.strip()
                if other_gain:
                    for a, b in ((witness, companion), (companion, witness)):
                        _change(a, b, (("like", other_gain), ("trust", other_gain), ("comfort", other_gain)), more)
                leader = leader or other_leader
            queued = data.get("pending")
            if queued and (companion_story.get("joined") or parent.status.group_ID != companion.status.group_ID):
                queued["companion"] = None
        if gain:
            for a, b in ((witness, parent), (parent, witness)):
                _change(a, b, (("like", gain), ("trust", gain), ("comfort", gain)), text)
        if report or row["action"] in ("offer", "invite"):
            site = row.get("site")
            if site and site["name"] not in text:
                text = f"Near the {site['name']}, you stop to talk.\n\n{text}"
            name_clue = data["cats"][parent.ID]["clues"].get("name")
            if name_clue and name_clue["week"] == row["tick"] and name_clue["words"] in text:
                for pid in (witness.parent1, witness.parent2):
                    other = owner.all_cats.get(pid)
                    if other is not None and other not in people:
                        people.append(other)
            if leader is not None and leader not in people:
                people.append(leader)
            details = dict(ww_tick=row["tick"])
            if (row["action"] == "ask" and any(
                    data["cats"].get(p.ID, {}).get("recognized_at") == row["tick"]
                    for p in people[1:]) or any(
                    p.ID not in heard_before
                    and data["cats"].get(p.ID, {}).get("separation_heard") == row["tick"]
                    for p in people[1:])):
                details["knowledge_note"] = dict(schema=1, kind="secret")
            brook_record_life(
                people, clan.age, clan.name, "A quiet conversation", text,
                details, key="family_meeting|" + identifier,
                recipients=[witness.ID], observers=[witness.ID],
            )
            cast = {"y_c": witness, "r_c": parent}
            for index, person in enumerate(people[2:]):
                cast[f"r_c:{index}"] = person
            game.cur_events_list.append(Single_Event(escape(text), "misc", [p.ID for p in people], cat_dict=cast))
    return True

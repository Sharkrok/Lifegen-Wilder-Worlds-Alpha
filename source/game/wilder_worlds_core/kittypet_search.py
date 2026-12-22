from html import escape
from random import Random, choice, random
import sys

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group
from .services import history_beginning


KEY = "ww_twoleg_search"
NO_SEARCH = frozenset(("kittypet3", "kittypet4", "kittypet6", "tragedy_survivor3"))


def tick(game):
    return Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)).tick


def bait(cat, row):
    return row.get("bait") or Random(f"{cat.ID}:{row['joined']}:bedding").choice(("blanket", "sweater"))


def old_bed(item):
    return "the blanket they used to curl up on" if item == "blanket" else "the sweater their Twoleg used to leave on their sleeping spot"


def begin(cat, game):
    from .relationship_options import arrival_start
    from .twoleg_vet import case

    group = current_group(cat, game.clan)
    vet = case(cat)
    if group is None or (vet and vet.get("stage") == "returning"):
        return False
    arrival = arrival_start(cat)
    previous = (cat.history.beginning or {}).get(KEY)
    if isinstance(previous, dict) and previous.get("arrival") == arrival and previous.get("group") == group:
        return False
    now = tick(game)
    rng = Random(f"{game.clan.name}:{cat.ID}:{group}:{arrival}:{now}:missing pet")
    backstory = str(cat.backstory)
    chance = 0 if backstory in NO_SEARCH else .13 if backstory in ("kittypet2", "kittypet8", "refugee3") else .42
    starts = now + rng.randint(1, 3)
    searched = rng.random() < chance
    suspects = starts + rng.randint(1, 3) if searched and rng.random() < .55 else None
    history_beginning(cat)[KEY] = dict(group=group, arrival=arrival, joined=now, starts=starts,
                                      ends=starts + rng.randint(5, 9), searched=searched,
                                      suspects=suspects, announced=False, escalated=False, ended=False)
    history_beginning(cat)[KEY]["bait"] = rng.choice(("blanket", "sweater"))
    return True


def search_row(cat):
    row = (cat.history.beginning or {}).get(KEY)
    if (not isinstance(row, dict) or not isinstance(row.get("group"), str)
            or type(row.get("starts")) is not int or type(row.get("ends")) is not int
            or type(row.get("searched")) is not bool):
        return None
    return row


def active(game, owner, group):
    now = tick(game)
    if group is None:
        return []
    return [(cat, row) for cat in owner.all_cats.values()
            if current_group(cat, game.clan) == group and not cat.status.is_lost(group)
            and (row := search_row(cat)) is not None and row["group"] == group and row["searched"]
            and not row.get("ended")
            and row["starts"] <= now < row["ends"]]


def human_route(site):
    if not site:
        return True
    if site.get("category") == "border" and site.get("kind") == "outer":
        return True
    name = " ".join(str(site.get(field, "")).lower() for field in ("id", "name"))
    return any(word in name for word in ("twoleg", "thunderpath", "barn", "farm", "road", "fence", "garden", "car park"))


def tell(cat, game, row, phase, text):
    from scripts.event_class import Single_Event
    from .event_records import camp_announcement
    from .life_events import brook_record_life

    brook_record_life([cat], game.clan.age, game.clan.name, "Twoleg search", text,
                      dict(ww_tick=tick(game), phase=phase, group=row["group"], cat=cat.ID),
                      f"twoleg-search:{cat.ID}:{row['joined']}:{phase}")
    if current_group(game.clan.your_cat, game.clan) == row["group"]:
        event = Single_Event(escape(text), ["misc"], [cat.ID])
        game.cur_events_list.append(camp_announcement(event, game, row["group"], public=True))


def confirm_bait(cat, row, game, owner):
    if row.get("bait_found"):
        return
    now = tick(game)
    item = bait(cat, row)
    row.update(bait=item, bait_found=True, escalated=True)
    tell(cat, game, row, "bait_found", f"A patrol finds metal cages baited with wet cat food and scraps of an old {item}. They bring a scrap back and {cat.name} recognizes the scent of {old_bed(item)}. The Clan realizes the Twolegs are looking for {cat.name}. Word spreads through camp so the next patrol knows where to keep clear of the cages.")
    if cat.moons < 6:
        return
    pull = desire(cat, owner, game)
    rng = Random(f"{game.clan.name}:{cat.ID}:{row['joined']}:homesick")
    if cat is game.clan.your_cat or rng.random() < .38 + pull / 200:
        due = max(now + 1, row["ends"] - 1) if cat is game.clan.your_cat else now + 2
        row.update(remorse="pending", advice_tick=now, advice_due=due)


def advance(game, owner):
    now = tick(game)
    for cat in owner.all_cats.values():
        row = search_row(cat)
        if (row and row.get("remorse") == "pending" and now > row.get("advice_due", 0)
                and current_group(cat, game.clan) == row["group"]):
            if cat is game.clan.your_cat:
                row["remorse"] = "stayed"
                tell(cat, game, row, "stayed", "The last of the Twoleg calls fades away. You think about your old home, then settle back into your Clan nest.")
            else:
                resolve(cat, row, 2, game, owner, None)
        if (not row or not row["searched"] or row.get("ended") or cat.dead or cat.faded
                or current_group(cat, game.clan) != row["group"] or cat.status.is_lost(row["group"])):
            continue
        if now >= row["ends"]:
            row["ended"] = True
            if row.get("announced"):
                tell(cat, game, row, "ended", f"The Twolegs that were searching for {cat.name} have stopped appearing along the outer boundary. The Clan is glad to have quieter paths again.")
            continue
        if now < row["starts"]:
            continue
        if not cat.in_camp:
            continue
        if not row.get("announced"):
            row["announced"] = True
            tell(cat, game, row, "searching", f"Twoleg voices carry from beyond the Clan's territory. {cat.name} recognizes the calls of their old housefolk and warns their Clanmates that they may be looking for them.")
        if not row.get("bait_found") and (row.get("escalated") or (
                type(row.get("suspects")) is int and now >= row["suspects"])):
            confirm_bait(cat, row, game, owner)


def warning(actor, owner, game, site):
    if not human_route(site):
        return ""
    rows = [(cat, row) for cat, row in active(game, owner, current_group(actor, game.clan)) if row.get("announced")]
    named = [str(cat.name) for cat, row in rows if row.get("escalated")]
    if named:
        return f"Twolegs searching for {', '.join(named)} have baited cages with wet cat food and familiar bedding. The cages are dangerous to any cat that approaches them."
    if rows:
        return "Twolegs are searching for a former kittypet near this area. Their activity makes unfamiliar food and objects more dangerous."
    return ""


def desire(cat, owner, game):
    trait = str(cat.personality.trait).lower()
    pull = 52
    if trait in ("sentimental", "loving", "childish", "insecure", "nervous", "shy"):
        pull += 18
    elif trait in ("loyal", "faithful", "responsible", "adventurous", "ambitious", "rebellious", "stubborn"):
        pull -= 18
    if str(cat.backstory) in ("refugee3", "kittypet4", "kittypet9"):
        pull -= 25
    group = current_group(cat, game.clan)
    children = cat.get_children()
    family = [owner.all_cats.get(identifier) for identifier in (*cat.mate, *children)]
    family = [member for member in family if member and current_group(member, game.clan) == group]
    if family:
        pull -= 22
    if any(member.moons < 6 and member.ID in children for member in family):
        pull -= 30
    closest = max((link.like + link.trust for identifier, link in cat.relationships.items()
                   if current_group(owner.all_cats.get(identifier), game.clan) == group), default=0)
    pull -= min(20, closest // 10)
    return max(5, min(95, pull))


def pending(game, owner):
    viewer = game.clan.your_cat
    group = current_group(viewer, game.clan)
    if group is None:
        return None
    for cat in owner.all_cats.values():
        row = search_row(cat)
        if (row and row.get("remorse") == "pending" and row["group"] == group
                and row.get("advice_tick", 0) <= tick(game) <= row.get("advice_due", 0)
                and current_group(cat, game.clan) == group and cat.in_camp and viewer.in_camp):
            return dict(row, id=f"{cat.ID}:{row['joined']}", self_decision=cat is viewer), cat
    return None


def question(row, cat):
    item = row["bait"]
    if row.get("self_decision"):
        return (f"You linger beside the {item} that came from your old home. You remember the warmth of sleeping there and your Twolegs calling for you. "
                "Do you still want to make your life with the Clan?")
    from dialogue.voices import temperament

    words = {
        "quiet": "I thought I was done missing them. Now I can't stop wondering if they miss me too.",
        "blunt": "They wouldn't be looking for me this hard if they didn't care. I don't know if leaving was the right thing.",
        "wry": "It's ridiculous that a scrap of cloth can make me miss home this much. But what if they're still waiting for me?",
    }.get(temperament(cat), "I remember curling up there every night. I never thought they'd go to all this trouble looking for me. Do you think I should go back?")
    return f'{cat.name} sits beside the familiar {item}, breathing in its scent. Their ears droop.\n\n"{words}"'


def button_labels(row):
    return ("Stay here", "Go back", "Think it over" if row.get("self_decision") else "Your choice")


def refresh(screen, game, *, force=False):
    from .twoleg_food_ui import refresh as show

    return show(screen, game, force=force, backend=sys.modules[__name__],
                attribute="twoleg_homesick", question=question)


def resolve(cat, row, advice, game, owner, witness):
    from .origin_search import changing

    rng = Random(f"{game.clan.name}:{cat.ID}:{row['joined']}:return home")
    if cat is game.clan.your_cat:
        leave = advice == 1
        tone = None
    else:
        from dialogue.voices import temperament

        tone = temperament(cat)
        pull = desire(cat, owner, game)
        link = cat.relationships.get(witness.ID) if witness is not None else None
        weight = 12 + (link.trust // 5 if link else 0)
        if advice == 0:
            pull -= weight
        elif advice == 1:
            pull += weight
        leave = rng.randrange(100) < max(1, min(98, pull))
    with changing(owner, game, rng):
        advice_text = ""
        if witness is not None and witness is not cat:
            relation = cat.relationships.get(witness.ID) or cat.create_one_relationship(witness)
            relation.trust += 3 if advice == 2 else 1 if leave == (advice == 1) else -2
            advice_text = ("You remind them of the life they've made here. " if advice == 0
                           else "You suggest that their old housefolk might still be waiting for them. " if advice == 1
                           else "You tell them that only they can decide where they belong. ")
        row.update(remorse="returned" if leave else "stayed", advice=advice)
        if not leave:
            if cat is game.clan.your_cat:
                text = "You take one last breath of the familiar scent. You miss your old home, but you have a life here now. You turn back toward camp."
            else:
                words = {
                    "quiet": "I'll always miss them. But I think this is where I belong now.",
                    "blunt": "I made this choice for a reason. I'm staying.",
                    "wry": "I'm going to miss those soft nests. Still, I think I'll keep mine here.",
                }.get(tone, "I loved my old home, but I want to stay with the Clan.")
                text = f'{cat.name} pushes the familiar fabric away with a paw. "{words}"'
            tell(cat, game, row, "stayed", advice_text + text)
            return True
        from scripts.cat.enums import CatGroup

        row["ended"] = True
        row["ends"] = tick(game)
        if cat is game.clan.your_cat:
            text = "You say goodbye to your Clanmates and follow the familiar calls across the outer border. Your Twolegs are waiting for you."
        else:
            words = {
                "quiet": "I wish I could have both lives. I'll miss you all.",
                "blunt": "I tried living here. I need to go home.",
                "wry": "Turns out I miss being fussed over more than I thought. I'll miss this place, too.",
            }.get(tone, "I thought I could leave my old life behind. I'm ready to go home.")
            text = f'{cat.name} says goodbye to their Clanmates. "{words}" They follow the familiar Twoleg calls beyond the outer border. The search for them is over.'
        tell(cat, game, row, "returned", advice_text + text)
        cat.status.add_to_group(CatGroup.HOUSEHOLD_ID, age=cat.age)
        if cat.status.group_ID != CatGroup.HOUSEHOLD_ID:
            raise ValueError("The former kittypet could not return to their household.")
        cat.name.status = cat.status.rank
        cat.in_camp = True
        owner.outside_cats[cat.ID] = cat
        for identifier in list(cat.apprentice):
            pupil = owner.all_cats.get(identifier)
            if pupil is not None:
                pupil.update_mentor()
        cat.update_mentor()
        cat.get_new_thought()
    return True


def answer(game, owner, *, clan, witness, identifier, choice):
    current = pending(game, owner)
    if (game.clan is not clan or witness is not clan.your_cat or current is None
            or current[0]["id"] != identifier or choice not in (0, 1, 2)):
        return False
    _, cat = current
    row = search_row(cat)
    if cat is witness and choice == 2:
        row["advice_tick"] = tick(game) + 1
        return True
    return resolve(cat, row, choice, game, owner, witness)


def trap_patrol(patrol, preferred):
    route = getattr(patrol, "_ww_territory_route", None) or {}
    if (getattr(patrol, "debug_patrol", False) or getattr(patrol, "_ww_dream_date", None) is not None
            or route.get("expedition") or not human_route(route.get("site"))
            or not getattr(patrol, "patrol_cats", ())):
        return None
    kinds = list(getattr(preferred, "types", ()) or [route.get("kind")])
    kind = next((item for item in kinds if item in ("hunting", "border")), None)
    if kind is None:
        return None
    from .patrol_dispatch import category

    if (route.get("category") or category()) != "clangen":
        return None
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    from scripts.events_module.patrol.patrol_event import PatrolEvent
    from scripts.events_module.patrol.patrol_outcome import PatrolOutcome

    group = current_group(patrol.patrol_leader or patrol.patrol_cats[0], game.clan)
    rows = active(game, Cat, group)
    if not rows:
        return None
    pressure = .23 if any(row.get("escalated") for _, row in rows) else .08
    if random() >= min(.35, pressure + .04 * (len(rows) - 1)):
        return None
    cat, row = choice(rows)
    item = bait(cat, row)
    sign = (f"{cat.name} recognizes the worn {item} inside as the one from their old Twoleg den."
            if cat in patrol.patrol_cats else f"The worn {item} inside carries the unmistakable scent of {cat.name}, the former kittypet.")
    event = PatrolEvent(
        patrol_id="ww_twoleg_search_trap", types=[kind], frequency=2, chance_of_success=58,
        intro_text=f"Rich-smelling wet cat food draws the patrol toward a concealed metal cage. {sign} The Twolegs are clearly hoping to lure their missing cat home.",
        decline_text="The patrol skirts the strange object and returns to a safer part of the territory.",
        success_outcomes=[PatrolOutcome(text="The patrol recognizes the danger and avoids the bait, remembering where the trap was left so the Clan can stay clear.", exp=3)],
        fail_outcomes=[
            PatrolOutcome(success=False, text="The cage snaps shut when r_c approaches the bait. The patrol can't free r_c before Twolegs come to collect the trap.", lost_cats=["r_c"], exp=0),
            PatrolOutcome(success=False, text="Metal clangs as the trap springs. The patrol scrambles away, leaving the dangerous object untouched.", exp=0),
        ],
    )
    event._ww_twoleg_search_cat = cat.ID
    return event


def encountered(patrol, game):
    from scripts.cat.cats import Cat

    identifier = getattr(patrol.patrol_event, "_ww_twoleg_search_cat", None)
    cat = Cat.all_cats.get(identifier)
    if cat is None or (row := search_row(cat)) is None or row.get("ended"):
        return
    if (current_group(cat, game.clan) == row["group"]
            and any(current_group(member, game.clan) == row["group"] for member in patrol.patrol_cats)):
        confirm_bait(cat, row, game, Cat)

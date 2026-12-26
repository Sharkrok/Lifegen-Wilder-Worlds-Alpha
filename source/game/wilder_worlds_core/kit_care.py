from copy import deepcopy
from html import escape
import random

from integration.quarter_moon.clock import Calendar
from .litter_news import joined_names
from .object_graph import Graph
from .services import history_beginning, optional_callback, rank

KEY = "ww_dependent_kit_care"
KINDS = frozenset(("family", "nursery", "housefolk", "communal", "unavailable"))


def age(cat):
    return Calendar.load(cat.moons, getattr(cat, "_ww_weekly_age", None)).tick


def read(kit):
    beginning = getattr(getattr(kit, "history", None), "beginning", None) or {}
    if KEY not in beginning:
        return []
    value = beginning[KEY]
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("weeks"), list)
    ):
        raise ValueError(
            "The saved kit-care history needs review. Its original record has been preserved."
        )
    previous = -1
    for row in value["weeks"]:
        if (
            not isinstance(row, dict)
            or set(row) != {"tick", "age", "group", "carer", "kind"}
            or type(row["tick"]) is not int
            or row["tick"] < 0
            or row["tick"] < previous
            or type(row["age"]) is not int
            or not 0 <= row["age"] < 12
            or row["group"] is not None
            and not isinstance(row["group"], str)
            or row["kind"] not in KINDS
            or row["kind"] in ("family", "nursery")
            and not isinstance(row["carer"], str)
            or row["kind"] in ("housefolk", "communal", "unavailable")
            and row["carer"] is not None
        ):
            raise ValueError(
                "A saved week of kit care needs review. Its original record has been preserved."
            )
        previous = row["tick"]
    return value["weeks"]


def capable(cat):

    return not any(
        row["severity"] != "minor" for row in cat.illnesses.values()
    ) and not any(
        name != "recovering from birth" and row["severity"] != "minor"
        for name, row in cat.injuries.items()
    )


def nearby(cat, kit):
    group = kit.status.group_ID
    if cat is not None and getattr(kit.status, "is_outsider", False):
        from .outsider_regions import same_region

        if not same_region(cat, kit):
            return False
    return (
        cat is not None
        and not cat.dead
        and not cat.faded
        and cat.in_camp
        and cat.status.group_ID == group
        and capable(cat)
        and not cat.status.is_lost(group)
        and not cat.status.is_exiled(group)
        and (group is None or not cat.status.is_shunned(group))
    )


def feeding_carer(kit, population, *, game=None, direct_only=False):

    weeks = read(kit)
    if (
        not weeks
        or weeks[-1]["age"] != age(kit)
        or weeks[-1]["group"] != kit.status.group_ID
    ):
        return False, None
    row = weeks[-1]
    if (
        game is not None
        and row["tick"] != Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick
    ):
        return False, None
    carer = next((cat for cat in population if cat.ID == row["carer"]), None)
    away = (
        optional_callback(game, "native.camp.away_on_journey")
        if game is not None
        else None
    )
    if row["kind"] == "communal" and not direct_only:
        carer = _backup(kit, population, away)
    if carer is not None and away is not None and away(carer):
        carer = None
    return True, carer if nearby(carer, kit) else None


def _parent_ids(kit):
    from .parentage_visibility import public_blood

    blood = public_blood(kit)
    if not blood and not (getattr(kit, "parent1", None) or getattr(kit, "parent2", None)):
        history = kit.history.beginning or {}
        if not history.keys() & {
            "ww_initial_family", "ww_starting_family", "ww_found_parentage", "ww_secret_litter",
            "ww_birth_origin", "brook_secret_birth", "brook_cross_parentage",
        }:
            blood = kit.get_parents()
    return dict.fromkeys((*blood, *getattr(kit, "adoptive_parents", ())))


def direct_carers(kit, owner):
    from .birth_rescue import carer_for

    parents = [
        owner.all_cats[uid] for uid in _parent_ids(kit)
        if uid in owner.all_cats and owner.all_cats[uid].moons >= 12
    ]
    parents.sort(key=lambda cat: ("recovering from birth" not in cat.injuries, cat.gender != "female"))
    rescuer = carer_for(kit, owner)
    if rescuer is not None and rescuer.moons >= 12 and rescuer not in parents:
        parents.append(rescuer)
    return parents


def _backup(kit, population, away):
    if kit.status.group_ID is None:
        return None
    return min(
        (cat for cat in population
         if cat.moons >= 12 and not getattr(cat, "example", False)
         and cat.status.alive_in_your_cat_group and nearby(cat, kit)
         and not (away and away(cat))),
        key=lambda cat: (rank(cat) != "queen", cat.gender != "female", cat.ID),
        default=None,
    )


def _errand(kit, mother, father, tick):
    from hashlib import sha256

    litter = (kit.history.beginning or {}).get("ww_litter_news", {})
    members = sorted(litter.get("members") or [kit.ID])
    seed = "|".join([mother.ID, father.ID, str(tick - age(kit)), *members])
    return age(kit) >= 2 and int.from_bytes(sha256(seed.encode()).digest()[:4], "big") % 40 == age(kit) - 2


def _relief(kit, carer, owner, game, tick):
    if kit.status.group_ID is None or getattr(kit.status, "is_outsider", False):
        return None
    ids = _parent_ids(kit)
    parents = [cat for cat in direct_carers(kit, owner) if cat.ID in ids]
    mother = next((cat for cat in parents if cat.gender == "female"), None)
    if (mother is None or mother.dead or mother.faded or not capable(mother)
            or mother.status.group_ID != kit.status.group_ID
            or mother.status.is_lost(kit.status.group_ID)
            or mother.status.is_exiled(kit.status.group_ID)
            or mother.status.is_shunned(kit.status.group_ID)):
        return None
    away = optional_callback(game, "native.camp.away_on_journey")
    father = next((cat for cat in parents if cat.gender == "male"
                   and nearby(cat, kit) and not (away and away(cat))), None)
    if father is None:
        return None
    on_patrol = optional_callback(game, "weekly.activity.on-patrol")
    if carer is father and (
        (on_patrol and on_patrol(mother))
        or (not mother.in_camp and mother.ID in getattr(game, "patrolled", ()))
    ):
        return father, mother, "patrol"
    if carer is mother and _errand(kit, mother, father, tick):
        return father, mother, "prey"
    return None


def plans(owner, game):
    now = Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick
    people = [
        cat for cat in owner.all_cats.values()
        if not cat.dead and not cat.faded and cat.status.alive_in_your_cat_group
        and not getattr(cat, "example", False)
    ]
    kits = sorted((cat for cat in people if 0 <= cat.moons < 3), key=lambda cat: cat.ID)
    away = optional_callback(game, "native.camp.away_on_journey")
    rows = []
    for kit in kits:
        weeks = read(kit)
        old = weeks[-1] if weeks else None
        if old and old["tick"] > now:
            raise ValueError("The saved kit-care history is ahead of this week.")
        carer = next((cat for cat in direct_carers(kit, owner)
                      if nearby(cat, kit) and not (away and away(cat))), None)
        if carer is not None:
            kind = "family" if carer.ID in _parent_ids(kit) else "nursery"
        elif _backup(kit, people, away) is not None:
            kind = "communal"
        elif str(kit.status.group) == "household":
            kind = "housefolk"
        else:
            kind = "unavailable"
        row = dict(
            tick=now,
            age=age(kit),
            group=kit.status.group_ID,
            carer=carer.ID if carer else None,
            kind=kind,
        )
        changed = old is None or any(old[key] != row[key] for key in ("carer", "kind", "group"))
        if old and old["tick"] == now and not changed:
            continue
        announce = changed and (kind != "family" or old is not None)
        rows.append((kit, carer, row, announce))
    return rows


def _relief_words(father, mother, kits, reason, player):
    dad, mum = escape(str(father.name)), escape(str(mother.name))
    names = joined_names([escape(str(kit.name)) for kit in kits])
    duty = "is out on patrol" if reason == "patrol" else "goes to fetch fresh-kill"
    record = f"While {mum} {duty}, {dad} curls around {names} and tucks a tail over the nest."
    if player is father:
        return record, f"While {mum} {duty}, you settle beside {names}. A tiny paw catches your whiskers."
    if player is mother:
        action = "head out on patrol" if reason == "patrol" else "slip out for some fresh-kill"
        return record, f"As you {action}, you glance back. {dad} has already curled around {names}."
    if player in kits:
        nest = joined_names(["you", *(escape(str(kit.name)) for kit in kits if kit is not player)])
        return record, f"While {mum} {duty}, {dad} curls around {nest}. You burrow under his chin. His purr tickles your nose."
    return record, record


def _care_words(carer, kits, kind, player, *, game=None):
    """Keep shared relationship logs independent of the current point of view."""
    names = joined_names([escape(str(kit.name)) for kit in kits])
    if carer is not None:
        name = escape(str(carer.name))
        record = f"{name} curls around {names} and tucks a tail over the nest."
    elif kind == "housefolk":
        record = f"The housefolk bundle {names} into a soft blanket and bring warm milk."
    else:
        record = f"{names} {'is' if len(kits) == 1 else 'are'} cold and hungry. No one has come to feed the {'kit' if len(kits) == 1 else 'kits'}."

    if player is carer:
        young = [kit for kit in kits if age(kit) < 2]
        familiar = [kit for kit in young if any(old["carer"] == carer.ID for old in read(kit)[:-1])]
        if familiar:
            kit = escape(str(familiar[0].name))
            return record, f"You curl around {names}. Before you even start to purr, {kit} turns a tiny nose towards your scent."
        if young and kind == "nursery":
            kit = escape(str(young[0].name))
            return record, f"You settle beside {names}. {kit} squirms away at first. You keep still and purr until a tiny nose nudges your fur."
        return record, f"You scoop {names} close with your tail. Tiny paws knead your belly."
    if not any(kit is player for kit in kits):
        return record, record

    nest = joined_names(["you", *(escape(str(kit.name)) for kit in kits if kit is not player)])
    if kind == "housefolk":
        return record, f"Soft cloth folds around {nest}. A drop of warm milk lands on your nose. You lick it off."
    if carer is None:
        return record, "Your belly aches. You mew for someone to feed you. No one comes."

    from dialogue.voices import disposition, temperament, upbringing

    bond = disposition(carer, player)
    if game is not None and kind == "family" and player.status.group_ID is None:
        from .refuge_move import appointments

        if any(row.get("origin") and carer.ID in row["participants"]
               for row in appointments(player, game, previous=True)):
            start = f"There’s no nursery wall at your back. {name} curls around {nest}, blocking the wind."
            if age(player) < 2:
                return record, start + " You nose through the fur until you feel a heartbeat."
            if bond in ("hostile", "guarded"):
                return record, start + " “Quiet. Those pawsteps might be coming this way.”"
            if temperament(carer) == "blunt":
                return record, start + " “Cold? Get your paws under my belly, then.”"
            return record, start + " “Hear that? Just the grass. Go back to sleep. I’m here.”"

    weeks = read(player)
    returning = bool(weeks) and any(
        old["tick"] < weeks[-1]["tick"] and old["carer"] == carer.ID
        for old in weeks
    )
    if age(player) < 2:
        if returning:
            return record, f"That scent again. You turn your nose toward it as {name} curls around {nest}."
        if kind == "nursery":
            return record, f"An unfamiliar scent. You wriggle back. {name} lies still beside {nest} until a low purr draws you closer."
        if bond in ("hostile", "guarded"):
            return record, f"{name} noses {nest} together. You wriggle closer, but the warm flank goes stiff."
        if bond in ("devoted", "close", "friendly"):
            return record, f"{name} gathers {nest} close. You know that purr. Your paws start kneading before you find the soft belly fur."
        return record, f"A cold nose brushes your ear. {name} curls around {nest}. You burrow into the warm fur until only your tail sticks out."

    if bond == "hostile":
        words = "Mind the claws this time." if returning else "Keep those claws to yourself."
    elif bond == "guarded":
        words = "It’s my turn again." if returning else "Easy. I’ll stay until you fall asleep."
    else:
        close = bond in ("devoted", "close", "friendly")
        home = upbringing(carer)
        tone = temperament(carer)
        if returning:
            if home == "kittypet":
                words = "Back under your favorite blanket?" if close else "Room for a furry blanket?"
            elif home in ("loner", "rogue"):
                words = "I’m back. My turn to keep watch." if close else "Still sleeping with one ear up?"
            elif tone == "wry":
                words = "Still saving me a spot?" if close else "You’ve grown! Where do I put my paws now?"
            elif tone == "blunt":
                words = "Missed you, scrap." if close else "It’s me again. Budge up."
            elif tone == "quiet":
                words = "You knew my step." if close else "It’s only me."
            else:
                words = "I missed you, little love." if close else "Remember me? Here, have a sniff."
            return record, f"{name} nudges the moss aside and curls around {nest}. “{words}”"
        if home == "kittypet":
            words = ("You like my tail better than a blanket, don’t you?"
                     if close else "There. Almost as soft as a blanket.")
        elif home in ("loner", "rogue"):
            words = ("I’ll keep one ear up for both of us. You sleep."
                     if close else "Tuck your nose under here. Keeps the wind out.")
        elif tone == "wry":
            words = ("Got you! Now, where did you hide my tail?"
                     if close else "Mind the whiskers! I’m still using those.")
        elif tone == "blunt":
            words = "I’ve got you, little scrap. Sleep." if close else "Move over a whisker. There."
        elif tone == "quiet":
            words = "I missed your little squeak." if close else "Shh. Just me."
        else:
            words = "There you are, little love. Come closer." if close else "Cold paws? Here, tuck them under mine."
    return record, f"{name} settles beside {nest}. “{words}”"


def _same_as_last_week(kit, current):
    # Feeding and patrol assignment can each trigger a handover. Compare the
    # final carer with the last one the player heard about the previous week.
    for old in reversed(read(kit)):
        if old["tick"] < current["tick"]:
            return old["tick"] == current["tick"] - 1 and all(
                old[key] == current[key] for key in ("kind", "carer", "group")
            )
    return False


def _words(owner, key, kits, player, *, game=None):
    kind, identifier, mother, reason = key
    carer = owner.all_cats.get(identifier)
    if mother is not None:
        return _relief_words(carer, owner.all_cats[mother], kits, reason, player)
    return _care_words(carer, kits, kind, player, game=game)


def _publish(owner, game, factory, tick, changed, notices):
    # Only replace our own announcements. If siblings split up, the ones
    # staying in the original nest still belong in its announcement.
    keep = []
    for event in game.cur_events_list:
        fields = getattr(event, "_ww_event_unknown_fields", None)
        row = fields.get(KEY) if isinstance(fields, dict) and set(fields) == {KEY} else None
        if (not isinstance(row, dict) or row.get("tick") != tick
                or set(row) not in ({"tick", "kind", "carer", "kits"},
                                    {"tick", "kind", "carer", "kits", "mother", "reason"})
                or row["kind"] not in ("nursery", "family", "housefolk", "unavailable")
                or not isinstance(row["kits"], list)
                or not all(isinstance(uid, str) and uid in owner.all_cats for uid in row["kits"])
                or not changed.intersection(row["kits"])
                or row["carer"] is not None and (not isinstance(row["carer"], str) or row["carer"] not in owner.all_cats)
                or "mother" in row and (not isinstance(row["mother"], str) or row["mother"] not in owner.all_cats
                                        or row["kind"] != "family" or row["carer"] is None
                                        or row["mother"] in (row["carer"], *row["kits"])
                                        or row["reason"] not in ("prey", "patrol"))):
            keep.append(event)
            continue
        for uid in row["kits"]:
            if uid not in changed:
                kit = owner.all_cats[uid]
                carer = owner.all_cats.get(row["carer"])
                key = row["kind"], row["carer"], None, None
                if "mother" in row:
                    key = "family", row["carer"], row["mother"], row["reason"]
                elif carer is not None and carer.gender == "male" and row["kind"] == "family":
                    relief = _relief(kit, owner.all_cats.get(read(kit)[-1]["carer"]), owner, game, tick)
                    if not relief or relief[0] is not carer:
                        continue
                    key = "family", carer.ID, relief[1].ID, relief[2]
                notices.setdefault(key, []).append(kit)
    events = []
    for key, kits in notices.items():
        kind, identifier, mother, reason = key
        player = game.clan.your_cat
        record, text = _words(owner, key, kits, player, game=game)
        ids = [kit.ID for kit in kits]
        involved = [identifier, *ids] if identifier is not None else ids.copy()
        care = dict(tick=tick, carer=identifier, kits=ids, kind=kind)
        if mother is not None:
            involved.append(mother)
            care.update(mother=mother, reason=reason)
        event = factory(text, ["misc", "relation"], involved)
        if player is not None and text != record and player.ID in involved:
            event.cat_dict = {"y_c": player}
        event._ww_event_unknown_fields = {KEY: care}
        events.append(event)
    game.cur_events_list[:] = keep + events
    return events


def advance(owner, game, *, factory, change, introduced=()):

    from .read_queries import scope

    with scope(game):
        selected = plans(owner, game)
    if not selected:
        return []
    graph = Graph()
    graph.visit(game.cur_events_list)
    people = {
        cat.ID: cat for kit, carer, _, _ in selected for cat in (kit, carer) if cat
    }
    reliefs = {}
    for kit, carer, row, announce in selected:
        if row["kind"] == "family" and kit.ID not in introduced:
            relief = _relief(kit, carer, owner, game, row["tick"])
            if relief and (announce or relief[2] == "prey"):
                reliefs[kit.ID] = relief
                people[relief[0].ID] = relief[0]
    for cat in people.values():
        graph.object(cat)
        graph.object(cat.history)
        for rel in cat.relationships.values():
            graph.object(rel)
    state = random.getstate()
    notifications = {}
    try:
        changed, notices = set(), {}
        for kit, carer, row, announce in selected:
            beginning = history_beginning(kit)
            beginning.setdefault(KEY, dict(schema=1, weeks=[]))["weeks"].append(
                deepcopy(row)
            )
            if not announce and kit.ID not in reliefs:
                continue
            changed.add(kit.ID)
            if kit.ID in reliefs:
                father, mother, reason = reliefs[kit.ID]
                key = "family", father.ID, mother.ID, reason
            elif row["kind"] == "communal" or (row["kind"] == "family" and carer.gender == "male"):
                continue
            else:
                key = row["kind"], row["carer"], None, None
            notifications.setdefault(key, []).append(kit)
            if kit.ID not in introduced and (
                kit.ID in reliefs or row["kind"] == "unavailable" or not _same_as_last_week(kit, row)
            ):
                notices.setdefault(key, []).append(kit)
        for key, kits in notifications.items():
            identifier = key[1]
            if identifier is None:
                continue
            carer = owner.all_cats[identifier]
            text, _ = _words(owner, key, kits, None)
            for kit in kits:
                change([carer], [kit], trust=2, comfort=2, log=text)
                change([kit], [carer], like=2, comfort=2, log=text)
        if not changed:
            return []
        return _publish(owner, game, factory, selected[0][2]["tick"], changed, notices)
    except BaseException:
        graph.restore()
        random.setstate(state)
        raise

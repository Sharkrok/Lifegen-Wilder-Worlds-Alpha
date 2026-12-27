from copy import deepcopy
import logging
import random
import re

from .life_events import brook_record_life

log = logging.getLogger(__name__)
NATURAL = frozenset(
    [
        "ACORN",
        "ALLIUM",
        "BAMBOO",
        "BERRIES",
        "BLACK CICADA",
        "BLACK WHEAT",
        "BLANKET FLOWER",
        "BLEEDING HEART BRANCH",
        "BLEEDING HEARTS",
        "BLUE BERRIES",
        "BLUE FEATHERS",
        "BLUE GLORY",
        "BLUEBELLS",
        "CACTUS FLOWER",
        "CATMINT",
        "CATNIP FLOWER",
        "CATTAIL",
        "CHERRY",
        "CICADA WINGS",
        "CLOVER",
        "CYAN POPPY",
        "DAISIES",
        "DAISY",
        "DESERT WILLOW",
        "DIANTHUS",
        "DRY CATMINT",
        "DRY HERBS",
        "DRY LAURELS",
        "DRY NETTLES",
        "FLOWER MOSS",
        "FORGET ME NOTS",
        "FRANGIPANI",
        "GOLD FERNS",
        "GOLDEN CREEPING JENNY",
        "GORSE",
        "GULL FEATHERS",
        "HEATHER",
        "HERBS",
        "HOLLY",
        "IVY",
        "JAY FEATHERS",
        "JUNIPER",
        "LAUREL",
        "LAVENDER",
        "LILYPAD",
        "MAPLE LEAF",
        "MAPLE SEED",
        "MONARCH BUTTERFLY",
        "MORPHO BUTTERFLY",
        "MOSS",
        "MOSS PELT",
        "MOTH WINGS",
        "MUSHROOMS",
        "NETTLE",
        "OAK LEAVES",
        "ORANGE POPPY",
        "PETALS",
        "PICKLEWEED",
        "PINECONE",
        "PINK POPPY",
        "POPPY",
        "PRAIRIE FIRE",
        "PURPLE GLORY",
        "RASPBERRY",
        "RED FEATHERS",
        "REEDS",
        "ROAD RUNNER FEATHER",
        "ROSE MALLOW",
        "ROSY MOTH WINGS",
        "RYE STALK",
        "SEAWEED",
        "SINGULARCLOVER",
        "SNAPDRAGON",
        "SPARROW FEATHERS",
        "STICK",
        "VINE",
        "WHEAT",
        "WHITE POPPY",
        "WISTERIA",
    ]
)
FLOWERS = frozenset(
    [
        "ALLIUM",
        "BLANKET FLOWER",
        "BLEEDING HEARTS",
        "BLUE GLORY",
        "BLUEBELLS",
        "CACTUS FLOWER",
        "CATNIP FLOWER",
        "CYAN POPPY",
        "DAISIES",
        "DAISY",
        "DIANTHUS",
        "FORGET ME NOTS",
        "FRANGIPANI",
        "LAVENDER",
        "ORANGE POPPY",
        "PETALS",
        "PINK POPPY",
        "POPPY",
        "PRAIRIE FIRE",
        "PURPLE GLORY",
        "ROSE MALLOW",
        "SNAPDRAGON",
        "WHITE POPPY",
        "WISTERIA",
    ]
)
FIELDS = ("like", "trust", "respect")


def book(cat):
    if cat.history.beginning is None:
        cat.history.beginning = {}
    return cat.history.beginning


def supported():
    from scripts.cat.pelts import Pelt

    return set().union(
        *(
            set(getattr(Pelt, name, ()))
            for name in (
                "plant_accessories",
                "plant2_accessories",
                "wild_accessories",
                "wild2_accessories",
            )
        )
    )


def present(cat):
    return bool(
        cat is not None
        and not cat.dead
        and not cat.faded
        and not cat.status.is_lost()
        and not cat.status.is_shunned()
    )


def snapshot(cats):

    return [
        (
            cat,
            cat.pelt.inventory,
            list(cat.pelt.inventory),
            tuple(cat.pelt.accessory),
            cat.pelt.rebuild_sprite,
            cat.relationships,
            dict(cat.relationships),
            [
                (
                    rel,
                    {
                        ("_" + field if hasattr(rel, "_" + field) else field): getattr(
                            rel, field
                        )
                        for field in FIELDS
                    },
                    list(rel.log),
                    {
                        field: deepcopy(getattr(rel, field))
                        for field in ("no_longer_neutral", "_ww_weekly_social")
                        if hasattr(rel, field)
                    },
                )
                for rel in cat.relationships.values()
            ],
        )
        for cat in cats
    ]


def restore(rows):
    for cat, inventory, items, worn, rebuild, relations, saved, values in rows:
        inventory[:] = items
        cat.pelt.inventory, cat.pelt.accessory, cat.pelt.rebuild_sprite = (
            inventory,
            worn,
            rebuild,
        )
        relations.clear()
        relations.update(saved)
        cat.relationships = relations
        for rel, fields, messages, bookkeeping in values:
            for field, value in fields.items():
                setattr(rel, field, value)
            for field in ("no_longer_neutral", "_ww_weekly_social"):
                if field in bookkeeping:
                    setattr(rel, field, deepcopy(bookkeeping[field]))
                elif hasattr(rel, field):
                    delattr(rel, field)
            rel.log[:] = messages


def atomic(game, cats, operation):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from .object_graph import Graph

    cats = list(dict.fromkeys(cats))
    previous = snapshot(cats)

    histories = Graph()
    for cat in cats:
        histories.object(cat.history)
    feed, events, flag, rng = (
        game.cur_events_list,
        list(game.cur_events_list),
        switch_get_value(Switch.saved_clan),
        random.getstate(),
    )
    try:
        result = operation()
        if result:
            switch_set_value(Switch.saved_clan, False)
        return result
    except BaseException:
        restore(previous)
        histories.restore()
        feed[:] = events
        game.cur_events_list = feed
        random.setstate(rng)
        switch_set_value(Switch.saved_clan, flag)
        raise


def appreciation(cat, donor, amounts, text):
    rel = cat.relationships.get(donor.ID) or cat.create_one_relationship(donor)
    changes = {}
    for field, amount in amounts:
        before = getattr(rel, field)
        setattr(rel, field, min(100, before + amount))
        changes[field] = getattr(rel, field) - before
    rel.log.append(text)
    return changes


def publish(game, cats, kind, text, details, *, health=False):
    from scripts.event_class import Single_Event

    brook_record_life(cats, game.clan.age, game.clan.name, kind, text, details)
    game.cur_events_list.append(
        Single_Event(
            text, ["health" if health else "ceremony", "misc"], [c.ID for c in cats]
        )
    )


def personal_choice(cat, game, pool, start_age):
    themes = []
    for skill in (
        getattr(cat.skills, "primary", None),
        getattr(cat.skills, "secondary", None),
    ):
        path = str(getattr(getattr(skill, "path", None), "name", ""))
        for paths, choices, reason in (
            (
                ("HUNTER", "RUNNER", "CLIMBER", "JUMPER"),
                {
                    "RED FEATHERS",
                    "BLUE FEATHERS",
                    "JAY FEATHERS",
                    "SPARROW FEATHERS",
                    "ROAD RUNNER FEATHER",
                },
                "the hunting and movement skills developed during their apprenticeship",
            ),
            (
                ("FIGHTER", "BRAWLER", "AMBUSHER"),
                {"OAK LEAVES", "LAUREL", "HOLLY", "GORSE"},
                "their growing strength in battle training",
            ),
            (
                ("HEALER", "HERBALIST"),
                {"HERBS", "CATMINT", "LAVENDER", "DRY HERBS"},
                "their knowledge of healing and herbs",
            ),
            (
                ("SWIMMER", "FISHER"),
                {"CATTAIL", "REEDS", "SEAWEED", "LILYPAD", "GULL FEATHERS"},
                "their skill beside the water",
            ),
        ):
            if path in paths:
                themes.append((choices, reason))
    experiences = []
    for row in book(cat).get("brook_life_events", ()):
        age = next(
            (
                p.get("age")
                for p in row.get("participants", ())
                if str(p.get("id")) == str(cat.ID)
            ),
            None,
        )
        if (
            isinstance(age, (int, float))
            and max(6, start_age) <= age <= cat.moons
            and row.get("moon", -1) <= game.clan.age
        ):
            experiences.append(str(row.get("text", "")).lower())
    past = " ".join(experiences)
    if re.search(r"\b(?:war|wars|battle|battles|raid|raids)\b", past):
        themes.append(
            (
                {"POPPY", "WHITE POPPY", "LAUREL", "OAK LEAVES"},
                "the battles and hardships recorded during their apprenticeship",
            )
        )
    if re.search(r"\b(?:flood|river|rescued|rescue)\b", past):
        themes.append(
            (
                {"FORGET ME NOTS", "REEDS", "CATTAIL", "LILYPAD"},
                "an experience beside the water recorded during their apprenticeship",
            )
        )
    prefix = str(getattr(cat.name, "prefix", cat.name)).upper()
    themes.append(
        (
            {
                item
                for item in pool
                if any(word in prefix for word in item.split() if len(word) >= 4)
            },
            "their name",
        )
    )
    trait = str(cat.personality.trait).lower()
    if trait in ("kind", "compassionate", "loving", "gentle", "charismatic", "playful"):
        themes.append(
            (
                {"DAISY", "CLOVER", "LAVENDER", "PETALS", "BLUEBELLS"},
                "their warm and caring personality",
            )
        )
    if trait in ("ambitious", "bold", "daring", "confident", "bloodthirsty"):
        themes.append(
            ({"LAUREL", "HOLLY", "OAK LEAVES", "RED FEATHERS"}, "their determination")
        )
    applicable = [
        (sorted(pool & choices), reason) for choices, reason in themes if pool & choices
    ]
    if applicable:
        choices, reason = random.choice(applicable)
        return random.choice(choices), reason
    return random.choice(sorted(pool)), "the end of their training together"


def gift_phrase(item):
    """Describe a natural accessory without changing its inventory key."""
    if item == "SINGULARCLOVER":
        return "a clover"
    name = item.lower()
    if name.endswith("s") and item != "DIANTHUS":
        return name
    if item in {
        "BAMBOO", "BLACK WHEAT", "CATMINT", "CLOVER", "DESERT WILLOW", "DRY CATMINT",
        "GOLDEN CREEPING JENNY", "GORSE", "HEATHER", "HOLLY", "IVY", "JUNIPER",
        "LAUREL", "LAVENDER", "PICKLEWEED", "SEAWEED", "WHEAT", "WISTERIA",
    }:
        return "some " + name
    return ("an " if name[0] in "aeiou" else "a ") + name


def mentor_gift(cat, mentor, old_rank, game, *, dark=False, start_age=None):
    from .close_gifts import close_ties

    if not present(cat) or not present(mentor) or not close_ties(cat, mentor):
        return False
    if dark:
        if not cat.joined_df or not mentor.joined_df or not cat.graduated_df:
            return False
    elif (
        str(old_rank) != "apprentice"
        or str(cat.status.rank) != "warrior"
        or cat.status.group_ID != mentor.status.group_ID
    ):
        return False
    key = "brook_dark_mentor_gift" if dark else "brook_warrior_mentor_gift"

    def give():
        history = book(cat)
        if history.get(key + "_checked"):
            return False
        history[key + "_checked"] = True
        bond = (
            sum(
                getattr(a.relationships.get(b.ID), field, 0)
                for a, b in ((cat, mentor), (mentor, cat))
                for field in ("like", "trust")
            )
            / 4
        )
        chance = (
            0.9 if bond >= 60 else 0.7 if bond >= 30 else 0.15 if bond >= 0 else 0.03
        )
        pool = (
            (supported() & NATURAL) - set(cat.pelt.inventory) - set(cat.pelt.accessory)
        )
        if random.random() >= chance or not pool:
            return True
        item, reason = personal_choice(
            cat, game, pool, cat.moons if start_age is None else start_age
        )
        cat.pelt.inventory.append(item)
        occasion = "Dark Forest graduation" if dark else "warrior naming ceremony"
        text = f"At {cat.name}'s {occasion}, {mentor.name} gives their former apprentice {gift_phrase(item)}, chosen to honor {reason}. The gift is placed in their inventory."
        changes = appreciation(
            cat, mentor, (("like", 10), ("trust", 8), ("respect", 5)), text
        )
        details = dict(
            mentor_id=str(mentor.ID),
            gift=item,
            reason=reason,
            bond_score=bond,
            chance=chance,
            relationship_changes=changes,
            moon=game.clan.age,
            dark_forest=dark,
        )
        history[key] = details
        publish(
            game,
            [cat, mentor],
            "dark_forest_living_mentor_gift"
            if dark
            else "warrior_ceremony_mentor_gift",
            text,
            details,
        )
        return True

    return atomic(game, [cat, mentor], give)


def flower_gift(donor, event, game, owner):
    from .close_gifts import close_ties

    text = str(event.text).lower()
    if (
        not present(donor)
        or "flower" not in text
        or not any(s in text for s in ("medicine den", "medicine cat den"))
        or not any(
            s in text for s in ("picks", "brings", "bring back", "gathers", "collects")
        )
    ):
        return False
    if getattr(event, "_ww_patient_flower_done", False):
        return False
    pool = supported() & FLOWERS
    patients = [
        cat
        for cat in owner.all_cats.values()
        if cat is not donor
        and present(cat)
        and cat.status.group_ID == donor.status.group_ID
        and close_ties(donor, cat)
        and cat.not_working()
        and (cat.injuries or cat.illnesses)
        and pool - set(cat.pelt.inventory) - set(cat.pelt.accessory)
    ]
    if not patients:
        return False

    def give():
        data = book(donor).setdefault("brook_flower_gifts", dict(recipients=[]))
        fresh = [c for c in patients if str(c.ID) not in data["recipients"]]
        if not fresh:
            data["recipients"] = []
            fresh = patients

        def score(cat):
            rel = donor.relationships.get(cat.ID)
            return sum(
                getattr(rel, field, 0)
                for field in ("like", "trust", "comfort", "respect", "romance")
            )

        recipient = max(fresh, key=lambda c: (score(c), str(c.ID)))
        item = random.choice(
            sorted(pool - set(recipient.pelt.inventory) - set(recipient.pelt.accessory))
        )
        recipient.pelt.inventory.append(item)
        data["recipients"].append(str(recipient.ID))
        text = f"{donor.name} gives {recipient.name} {gift_phrase(item)} to brighten their stay in the medicine den. The flower is placed in their inventory."
        changes = appreciation(recipient, donor, (("like", 5), ("trust", 3)), text)
        publish(
            game,
            [donor, recipient],
            "medicine_den_flower_gift",
            text,
            dict(
                accessory=item,
                recipient_id=str(recipient.ID),
                relationship_score=score(recipient),
                relationship_changes=changes,
                source_event=event.text,
            ),
            health=True,
        )
        return True

    result = atomic(game, [donor, *patients], give)
    event._ww_patient_flower_done = bool(result)
    return result


def short_event(scene, event, game):
    from scripts.cat.cats import Cat

    try:
        return flower_gift(scene.main_cat, event, game, Cat)
    except (ValueError, KeyError, TypeError, AttributeError, OSError):
        log.exception(
            "The medicine-den visit completed; its flower gift could not be recorded."
        )


def install_ceremony(module):
    from functools import wraps

    native = module.ceremony

    @wraps(native)
    def ceremony(cat, *args, **kwargs):
        from scripts.cat.cats import Cat
        from scripts.game_structure import game

        old_rank, mentor = (
            cat.status.rank,
            Cat.fetch_cat(cat.mentor) if cat.mentor else None,
        )
        row = cat.status.group_history[-1] if cat.status.group_history else {}
        start_age = cat.moons - max(0, row.get("moons_as", 0))
        result = native(cat, *args, **kwargs)
        if str(old_rank) == "apprentice" and str(cat.status.rank) == "warrior":
            try:
                mentor_gift(cat, mentor, old_rank, game, start_age=start_age)
            except (ValueError, KeyError, TypeError, AttributeError, OSError):
                log.exception(
                    "The warrior ceremony completed; its mentor gift could not be recorded."
                )
        return result

    module.ceremony = ceremony

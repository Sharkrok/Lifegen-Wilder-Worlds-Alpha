from functools import wraps
from html import escape
import random

from .accessory_milestones import book, atomic
from .clan_relations import groups
from .name_mentions import target
from .life_events import brook_record_life


def pet(cat):
    return str(getattr(cat.status, "social", "")) == "kittypet"


def collars(cat):
    return set(cat.pelt.collar_accessories)


def prepare(cat):
    if cat.dead or cat.faded or not getattr(cat, "pelt", None):
        return
    from .cosmetic_inventory import nursery_age, put_aside
    if nursery_age(cat):
        put_aside(cat)
        return
    history = book(cat)
    pool = collars(cat)
    worn = pool & set(cat.pelt.accessory)
    if not history.get("brook_kittypet_collar_checked"):
        history["brook_kittypet_collar_checked"] = True
        if not worn and pool and random.random() < 0.95:
            item = random.choice(sorted(pool))
            cat.pelt.accessory = (*cat.pelt.accessory, item)
            cat.pelt.rebuild_sprite = True
            worn.add(item)
    for item in sorted(worn):
        if item not in cat.pelt.inventory:
            cat.pelt.inventory.append(item)


def keep_chance(cat):
    trait = str(cat.personality.trait).lower()
    if trait in ("rebellious", "shameless", "arrogant", "flamboyant", "stubborn"):
        return 0.15
    if trait in ("loving", "loyal", "faithful", "sentimental", "confident", "childish"):
        return 0.08
    if trait in (
        "strict",
        "righteous",
        "responsible",
        "disciplined",
        "methodical",
        "ambitious",
    ):
        return 0.01
    return 0.03


def decision_text(name, clan, keep):
    if keep:
        return f"{name} joins {clan} with their collar still around their neck. It reminds them of home."
    return f"{name} slips off their collar on joining {clan}, but tucks it away under the moss in their nest."


def announcement(identifier, name, clan, keep):
    link = f'<a href="{target([identifier])}">{escape(str(name))}</a>'
    return decision_text(link, escape(clan), keep)


def clan_name(world, group):
    clan = groups(world).get(str(group))
    if clan is None:
        return None
    return str(getattr(clan, "displayname", None) or clan.name).removesuffix("Clan") + "Clan"


def joined(cat, game):
    if (
        getattr(game, "clan", None) is None
        or cat.dead
        or cat.faded
        or not cat.status.group.is_any_clan_group()
    ):
        return False

    def decide():
        from .kittypet_search import begin

        search_started = begin(cat, game)
        pool = collars(cat)
        worn = sorted(pool & set(cat.pelt.accessory))
        prior = book(cat).get("brook_collar_join_decision")
        if prior and prior.get("group_id") == str(cat.status.group_ID):
            for item in worn:
                if item not in cat.pelt.inventory:
                    cat.pelt.inventory.append(item)
            if not prior["kept_wearing"]:
                cat.pelt.accessory = tuple(
                    item for item in cat.pelt.accessory if item not in pool
                )
                cat.pelt.rebuild_sprite = True
            return bool(worn) or search_started
        if not worn:
            return search_started
        chance = keep_chance(cat)
        keep = random.random() < chance
        for item in worn:
            if item not in cat.pelt.inventory:
                cat.pelt.inventory.append(item)
        if not keep:
            cat.pelt.accessory = tuple(
                item for item in cat.pelt.accessory if item not in pool
            )
            cat.pelt.rebuild_sprite = True
        data = dict(
            moon=game.clan.age,
            collars=worn,
            kept_wearing=keep,
            keep_chance=chance,
            trait=str(cat.personality.trait),
            group_id=str(cat.status.group_ID),
        )
        book(cat)["brook_collar_join_decision"] = data
        destination = clan_name(game.clan, data["group_id"])
        if destination is None:
            return True
        text = decision_text(str(cat.name), destination, keep)
        brook_record_life(
            [cat],
            game.clan.age,
            destination,
            "kittypet_collar_clan_choice",
            text,
            data,
        )
        from scripts.event_class import Single_Event

        viewer = getattr(game.clan, "your_cat", None)
        if viewer is not None and viewer.status.group_ID == cat.status.group_ID:
            notice = announcement(cat.ID, cat.name, destination, keep)
            game.cur_events_list.append(Single_Event(notice, ["misc"], [cat.ID]))
        return True

    return atomic(game, [cat], decide)


def install_status(cls):
    native = cls.add_to_group

    @wraps(native)
    def add(status, *args, **kwargs):
        from scripts.cat.cats import Cat
        from scripts.game_structure import game

        was_pet = str(status.social) == "kittypet"
        cat = (
            next((cat for cat in Cat.all_cats.values() if cat.status is status), None)
            if was_pet
            else None
        )
        if cat is not None and pet(cat):
            prepare(cat)
        result = native(status, *args, **kwargs)
        if cat is not None and not pet(cat) and status.group.is_any_clan_group():
            joined(cat, game)
        return result

    cls.add_to_group = add


def created(cats, original_social, game):
    if str(original_social) != "kittypet":
        return
    for cat in cats:
        prepare(cat)
        joined(cat, game)


def after_turn(game):
    from scripts.cat.cats import Cat
    from .kittypet_search import advance
    from .twoleg_vet import advance as veterinary_care

    for cat in list(Cat.all_cats.values()):
        if pet(cat):
            prepare(cat)
    advance(game, Cat)
    veterinary_care(game, Cat)

from copy import deepcopy
from functools import wraps
import logging
import random

from . import parentage_records as records, parentage_covers as covers

CONTEXT = "_ww_parentage_delivery"


def hidden(mother, kits):
    for kit in kits:
        history = kit.history.beginning or {}
        row = history.get("ww_parentage_cover")
        if (
            not isinstance(row, dict)
            or row.get("version") != 1
            or row.get("stage") != "hidden"
        ):
            return False
        marker = history.get("brook_secret_birth")
        if not isinstance(marker, dict) or marker.get("ww_cover") != row.get("key"):
            return False
        plan = records.find(mother, row["key"])
        if plan is None or plan["stage"] != "hidden" or kit.ID not in plan["kit_ids"]:
            return False
    return bool(kits)


def valid(plan, owner, game):
    mother, father, carer = covers.actors(plan, owner)
    return (
        plan["stage"] == "planned"
        and records.present(mother, owner, game)
        and father is not None
        and owner.all_cats.get(father.ID) is father
        and not father.faded
        and records.nursing(carer, owner, game, plan["group"])
        and records.bond(mother, carer)
        and str(game.clan.name) == plan["world"]
        and covers.current_group(mother, game.clan) == plan["group"]
    )


def newborns(kits, owner, game):
    context = getattr(game, CONTEXT, None)
    if context is None:
        return
    plan = context["plan"]
    mother, father, carer = covers.actors(plan, owner)
    if not kits or any(
        owner.all_cats.get(kit.ID) is not kit
        or kit.moons != 0
        or {kit.parent1, kit.parent2} != {mother.ID, father.ID}
        for kit in kits
    ):
        raise ValueError(
            "The staged litter changed native newborn identities or ancestry."
        )
    for kit in kits:
        if kit.history.beginning is None:
            kit.history.beginning = {}
        if (
            "brook_secret_birth" in kit.history.beginning
            or "ww_parentage_cover" in kit.history.beginning
        ):
            raise ValueError("A newborn already has private parentage records.")
        kit.history.beginning["brook_secret_birth"] = dict(ww_cover=plan["key"])
        kit.history.beginning["ww_parentage_cover"] = dict(
            version=1, key=plan["key"], stage="pending"
        )
        kit.adoptive_parents = list(dict.fromkeys([*kit.adoptive_parents, carer.ID]))
        if kit.inheritance is None:
            kit.create_inheritance_new_cat()
        kit.inheritance.update_inheritance()
    context["kits"] = list(kits)


def deliver(plan, owner, game, pregnancy, native):

    if not getattr(game, "_ww_birth_transaction", False):
        raise ValueError("Staged childbirth requires the native family savepoint.")
    mother, father, carer = covers.actors(plan, owner)
    if not valid(plan, owner, game):
        plan["stage"] = "cancelled"
        records.save(mother, plan)
        return native()
    if hasattr(game, CONTEXT):
        raise ValueError("A staged birth is already active.")
    holder = owner.all_cats.get(plan.get("herb_holder_id"))
    using_herbs = bool(
        records.present(holder, owner, game)
        and covers.current_group(holder, game.clan) == plan["group"]
        and records.knows(holder, game.clan.age)
        and covers.stock(holder) > 0
    )
    intro = (
        f"m_c and {records.name(carer)} return to camp with a {{insert}}. "
        f"They say the kits were {plan['claim']}."
    )
    context = dict(
        plan=plan, intro=intro, kits=[], original_strings=pregnancy.PREGNANT_STRINGS
    )
    setattr(game, CONTEXT, context)
    event_start = len(game.cur_events_list)
    from wilder_worlds_core.leader_lives import counter

    lives = counter(mother, game).remaining if mother.status.is_leader else None
    try:
        result = native()
    finally:
        pregnancy.PREGNANT_STRINGS = context["original_strings"]
        delattr(game, CONTEXT)
    kits = context["kits"]
    lost_life = lives is not None and counter(mother, game).remaining < lives
    plan.update(
        stage="failed" if mother.dead or lost_life or not kits else "hidden",
        birth_moon=game.clan.age,
        birth_tick=records.tick(game),
        kit_ids=[kit.ID for kit in kits],
        strategy="milk_drying_herbs" if using_herbs else "concealed_nursing",
    )
    for kit in kits:
        kit.history.beginning["ww_parentage_cover"]["stage"] = plan["stage"]
        if plan["stage"] != "hidden":
            del kit.history.beginning["brook_secret_birth"]
    if plan["stage"] == "hidden":
        if using_herbs:
            covers.change_stock(holder, -1)
        plan["evidence"] += [
            "secluded trip",
            "caregiver nursed the litter",
            "milk-drying herbs used"
            if using_herbs
            else "mother concealed her nursing and signs of birth",
        ]
        medic = owner.all_cats.get(plan.get("medic_id"))
        plan["discovery_chance"] = (
            0.015
            if using_herbs and records.present(medic, owner, game)
            else 0.03
            if using_herbs
            else 0.15
        )
        from wilder_worlds_core.litter_news import record

        record(kits, "arrival", game.clan.age, carers=[carer], unexplained=True)
        for event in game.cur_events_list[event_start:]:
            if any(kit.ID in event.cats_involved for kit in kits):
                if len(kits) == 1:
                    event.text = event.text.replace(
                        f"They say the kits were {plan['claim']}.",
                        f"They say the kit was {plan['claim']}.",
                        1,
                    )
                event.cats_involved = [
                    identifier
                    for identifier in event.cats_involved
                    if identifier != father.ID
                ]
                if carer.ID not in event.cats_involved:
                    event.cats_involved.append(carer.ID)
                event.cat_dict = {
                    key: cat for key, cat in event.cat_dict.items() if cat is not father
                }
    else:
        prefix = (
            f"{mother.name} and {carer.name} return to camp with a "
        )
        for event in game.cur_events_list[event_start:]:
            if event.text.startswith(prefix):
                _, end, tail = event.text.partition(
                    f"They say the kits were {plan['claim']}."
                )
                if end:
                    event.text = (
                        f"{mother.name} gives birth away from camp. {carer.name} stays to help."
                        + tail
                    )
    records.save(mother, plan)
    return result


def install(pregnancy, game):
    if getattr(pregnancy, "_ww_parentage_covers", False):
        raise ValueError("Staged-parentage birth integration is already installed.")
    from scripts.cat.cats import Cat
    from .native import available

    original_rebuild = pregnancy.rebuild_strings

    @wraps(original_rebuild)
    def rebuild():
        context = getattr(game, CONTEXT, None)
        if context is not None:
            pregnancy.PREGNANT_STRINGS = context["original_strings"]
        result = original_rebuild()
        if context is not None:
            context["original_strings"] = pregnancy.PREGNANT_STRINGS
            revised = deepcopy(pregnancy.PREGNANT_STRINGS)
            for key in (
                "unmated_parent",
                "two_parents",
                "dead_mate",
                "both_unmated",
                "affair",
            ):
                revised["birth"][key] = [context["intro"]]
            revised["birth"]["affair_mated"] = [""]
            pregnancy.PREGNANT_STRINGS = revised
        return result

    pregnancy.rebuild_strings = staticmethod(rebuild)
    original_kits = pregnancy.get_kits

    @wraps(original_kits)
    def kits(*args, **kwargs):
        result = original_kits(*args, **kwargs)
        newborns(result, Cat, game)
        return result

    pregnancy.get_kits = staticmethod(kits)
    original_zero = pregnancy.handle_zero_moon_pregnant

    @wraps(original_zero)
    def zero(cat, other_cat=None, clan=None):
        clan = game.clan if clan is None else clan
        before = set(clan.pregnancy_data)
        start = len(game.cur_events_list)
        result = original_zero(cat, other_cat, clan)
        end = len(game.cur_events_list)
        if not available(game) or clan is not game.clan:
            return result
        for identifier in set(clan.pregnancy_data) - before:
            mother = Cat.all_cats[identifier]
            try:
                if not covers.potential(
                    mother, clan.pregnancy_data[identifier], Cat, game
                ):
                    clan.pregnancy_data[identifier][covers.CHECKED] = dict(
                        version=1, tick=records.tick(game)
                    )
                    continue
                with records.atomic(Cat, game, random):
                    plan = covers.consider(
                        mother, clan.pregnancy_data[identifier], Cat, game, random
                    )
                    if plan is not None and plan["stage"] == "planned":
                        del game.cur_events_list[start:end]
            except (ValueError, TypeError, KeyError) as error:
                logging.getLogger(__name__).warning(
                    "Staged conception retained for review: %s", error
                )
        return result

    pregnancy.handle_zero_moon_pregnant = staticmethod(zero)
    original_one = pregnancy.handle_one_moon_pregnant

    @wraps(original_one)
    def one(cat, clan=None):
        clan = game.clan if clan is None else clan
        plan = (
            covers.current(cat, clan.pregnancy_data.get(cat.ID, {}))
            if available(game)
            else None
        )
        start = len(game.cur_events_list)
        result = original_one(cat, clan)
        if plan is not None and plan["stage"] == "planned":
            game.cur_events_list[start:] = [
                event
                for event in game.cur_events_list[start:]
                if not ("birth_death" in event.types and cat.ID in event.cats_involved)
            ]
        return result

    pregnancy.handle_one_moon_pregnant = staticmethod(one)
    original_birth = pregnancy.handle_two_moon_pregnant

    @wraps(original_birth)
    def born(cat, clan=None):
        clan = game.clan if clan is None else clan
        row = clan.pregnancy_data.get(cat.ID, {})
        plan = covers.current(cat, row) if available(game) else None
        if plan is None or plan["stage"] != "planned" or "brook_cross_birth" in row:
            return original_birth(cat, clan)
        from .birth_transaction import birth

        with birth(Cat, game, pregnancy, random):
            return deliver(
                plan, Cat, game, pregnancy, lambda: original_birth(cat, clan)
            )

    pregnancy.handle_two_moon_pregnant = staticmethod(born)
    pregnancy._ww_parentage_covers = True

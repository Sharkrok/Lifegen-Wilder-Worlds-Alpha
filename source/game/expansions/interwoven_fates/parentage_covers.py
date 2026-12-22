from copy import deepcopy
import logging
import random

from wilder_worlds_core.hearing_jurisdiction import current_group, member
from . import parentage_records as records, milk_inquiries as inquiries

CHECKED = "ww_parentage_cover_checked"
PREGNANCY = "ww_parentage_cover"
STOCK = "ww_private_parsley"
CLAIMS = (
    "abandoned beneath a fallen tree",
    "left in a sheltered hollow after a storm",
    "found crying beside an empty Twoleg den",
)


def actors(plan, owner):
    return [
        owner.all_cats.get(plan[key])
        for key in ("mother_id", "father_id", "caregiver_id")
    ]


def considered(row):
    if CHECKED not in row:
        return False
    value = row[CHECKED]
    if (
        not isinstance(value, dict)
        or type(value.get("version")) is not int
        or value["version"] != 1
        or type(value.get("tick")) is not int
        or value["tick"] < 0
    ):
        raise ValueError("The saved staged-parentage opportunity needs review.")
    return True


def potential(mother, row, owner, game):
    father = owner.all_cats.get(row.get("second_parent"))
    return (
        records.present(mother, owner, game)
        and records.present(father, owner, game)
        and mother.gender == "female"
        and min(mother.moons, father.moons) >= 15
        and records.secret_pair(mother, father, game)
    )


def consider(mother, row, owner, game, rng):
    if considered(row):
        return current(mother, row)
    father = owner.all_cats.get(row.get("second_parent"))
    if (
        not records.present(mother, owner, game)
        or not records.present(father, owner, game)
        or mother.gender != "female"
        or mother.moons < 15
        or father.moons < 15
    ):
        return None
    row[CHECKED] = dict(version=1, tick=records.tick(game))
    if not records.secret_pair(mother, father, game):
        return None
    group = current_group(mother, game.clan)
    carers = [
        cat
        for cat in owner.all_cats.values()
        if cat not in (mother, father)
        and records.nursing(cat, owner, game, group)
        and records.bond(mother, cat)
    ]
    if not carers or rng.random() >= 0.15:
        return None
    from integration.quarter_moon.pregnancy import KEY, state

    onset = state(row, records.tick(game))["onset"]
    if KEY not in row:
        row[KEY] = state(row, records.tick(game))
    carer = rng.choice(carers)
    if not any(carer is cat for cat in carers):
        raise ValueError("The nursing caregiver changed.")
    key = f"{mother.ID}|{father.ID}|{onset}"
    if records.find(mother, key) is not None:
        raise ValueError("The staged litter already has an agreement.")
    plan = dict(
        version=1,
        key=key,
        world=str(game.clan.name),
        group=group,
        mother_id=mother.ID,
        father_id=father.ID,
        caregiver_id=carer.ID,
        onset=onset,
        stage="planned",
        claim=rng.choice(CLAIMS),
        planned_tick=records.tick(game),
        findings={},
        witnesses={},
        kit_ids=[],
        strategy="concealed_nursing",
        evidence=["agreed cover story"],
    )
    row[PREGNANCY] = key
    records.save(mother, plan)
    text = (
        f"{records.name(mother)} and {records.name(father)} decide to keep the litter a secret. "
        f"{records.name(carer)} offers to go with {records.name(mother)} when the time comes. "
        f'"I can nurse them. If anyone asks, we’ll say they were {plan["claim"]}."'
    )
    records.emit(
        owner,
        game,
        [mother, father, carer],
        "Parentage cover agreement",
        text,
        dict(
            plan_key=key,
            group=group,
            mother_id=mother.ID,
            father_id=father.ID,
            caregiver_id=carer.ID,
        ),
        observers=[mother, father, carer],
    )
    prepare(plan, owner, game, rng)
    return plan


def current(mother, row):
    key = row.get(PREGNANCY)
    if key is None:
        return None
    if not isinstance(key, str):
        raise ValueError("The saved staged litter identity needs review.")
    plan = records.find(mother, key)
    if plan is None or row.get("second_parent") != plan["father_id"]:
        raise ValueError("The saved staged litter parents changed.")
    from integration.quarter_moon.pregnancy import KEY

    if KEY in row and row[KEY].get("onset") != plan["onset"]:
        raise ValueError("The saved staged litter pregnancy changed.")
    return plan


def stock(cat):
    value = (cat.history.beginning or {}).get(STOCK, {"version": 1, "amount": 0})
    if (
        not isinstance(value, dict)
        or type(value.get("version")) is not int
        or value["version"] != 1
        or type(value.get("amount")) is not int
        or value["amount"] < 0
    ):
        raise ValueError("Saved private milk-herb supplies need review.")
    return value["amount"]


def change_stock(cat, amount):
    value = deepcopy(
        (cat.history.beginning or {}).get(STOCK, {"version": 1, "amount": 0})
    )
    before = stock(cat)
    if before + amount < 0:
        raise ValueError("The milk-herb supply was already spent.")
    value["amount"] = before + amount
    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[STOCK] = value


def prepare(plan, owner, game, rng):
    mother, father, carer = actors(plan, owner)
    if plan["stage"] != "planned" or not records.present(mother, owner, game):
        return
    if (
        father is None
        or owner.all_cats.get(father.ID) is not father
        or father.faded
        or not records.nursing(carer, owner, game, plan["group"])
        or not records.bond(mother, carer)
        or current_group(mother, game.clan) != plan["group"]
    ):
        plan["stage"] = "cancelled"
        records.save(mother, plan)
        return
    inquiries.teach(plan, mother, owner, game, rng)
    for identifier, finding in plan["findings"].items():
        medic = owner.all_cats.get(identifier)
        if finding.get("level") == "plan" and finding.get("reaction") == "pending":
            plan["witnesses"].setdefault(
                identifier,
                dict(resolution="pending", tick=records.tick(game), method="inquiry"),
            )
        if finding.get("reaction") == "expose" and records.present(medic, owner, game):
            records.save(mother, plan)
            expose(plan, medic, owner, game)
            return
    assistants = [
        owner.all_cats[key]
        for key, finding in plan["findings"].items()
        if finding.get("reaction") == "support" and key in owner.all_cats
    ]
    knowers = [
        cat
        for cat in (mother, father, carer, *assistants)
        if records.present(cat, owner, game)
        and current_group(cat, game.clan) == plan["group"]
        and records.knows(cat, game.clan.age)
    ]
    holder = next((cat for cat in knowers if stock(cat) > 0), None)
    if knowers and holder is None and plan.get("gather_moon") != game.clan.age:
        available = [cat for cat in knowers if not cat.not_working()]
        if available:
            collector = next(
                (cat for cat in assistants if cat in available), available[0]
            )
            plan["gather_moon"] = game.clan.age
            if rng.random() < (
                0.60 if str(collector.status.rank) == "medicine cat" else 0.25
            ):
                change_stock(collector, 3)
                holder = collector
                text = f"{records.name(collector)} tucks a few sprigs of parsley away for when the kits come."
                records.emit(
                    owner,
                    game,
                    [collector],
                    "Parentage herb gathering",
                    text,
                    dict(plan_key=plan["key"], amount=3),
                    observers=[collector],
                )
    plan["herb_holder_id"] = holder.ID if holder is not None else None
    plan["medic_id"] = next((cat.ID for cat in assistants if cat in knowers), None)
    plan["strategy"] = (
        "milk_drying_herbs" if holder is not None else "concealed_nursing"
    )
    records.save(mother, plan)


def expose(plan, witness, owner, game):
    mother, father, carer = actors(plan, owner)
    current_plan = records.find(mother, plan["key"])
    if current_plan is None or current_plan["stage"] not in ("planned", "hidden"):
        return False
    if (
        not records.present(witness, owner, game)
        or current_group(witness, game.clan) != plan["group"]
    ):
        return False
    if (
        witness.ID not in current_plan.get("witnesses", {})
        and current_plan["findings"].get(witness.ID, {}).get("level") != "plan"
    ):
        return False
    plan.update(stage="exposed", exposed_tick=records.tick(game), exposed_by=witness.ID)
    for row in plan["witnesses"].values():
        if row["resolution"] == "pending":
            row["resolution"] = "superseded"
    if witness.ID in plan["witnesses"]:
        plan["witnesses"][witness.ID]["resolution"] = "exposed"
    records.save(mother, plan)
    from . import cross_clan_records as cross, cross_clan_disclosure

    pair = cross.find(mother, father)
    if pair is not None and not pair["revealed"]:
        changed = cross_clan_disclosure.apply(pair, mother, father, owner, game)
        cross.store(changed, mother, father, expected_revision=pair["revision"])
    kits = [
        owner.all_cats[identifier]
        for identifier in plan["kit_ids"]
        if identifier in owner.all_cats
    ]
    for kit in kits:
        value = (kit.history.beginning or {}).get("brook_secret_birth")
        if isinstance(value, dict) and value.get("ww_cover") == plan["key"]:
            del kit.history.beginning["brook_secret_birth"]
        kit.history.beginning["ww_parentage_cover"]["stage"] = "exposed"
    residents = [
        cat
        for cat in owner.all_cats.values()
        if records.present(cat, owner, game) and member(cat, plan["group"])
    ]
    parents = f"{records.name(mother)} and {records.name(father)}"
    if plan["kit_ids"]:
        subject = "the kit" if len(plan["kit_ids"]) == 1 else "the kits"
        text = (
            f'{records.name(witness)} speaks up. "I know where {subject} came from. '
            f'The parents are {parents}. {records.name(carer)} agreed to nurse the litter."'
        )
    else:
        text = (
            f'{records.name(witness)} tells the Clan, "{parents} are expecting kits. '
            f'{records.name(carer)} agreed to nurse them and say they were found."'
        )
    changes = {}
    for observer in residents:
        if observer in (mother, father, carer):
            continue
        for conspirator in (mother, father, carer):
            relation = observer.create_one_relationship(conspirator)
            before = relation.trust, relation.respect
            relation.trust -= 10
            relation.respect -= 8
            relation.log.append(text)
            changes[f"{observer.ID}|{conspirator.ID}"] = dict(
                trust=relation.trust - before[0], respect=relation.respect - before[1]
            )
    subjects = [witness, mother, father, carer, *kits]
    records.emit(
        owner,
        game,
        [*subjects, *residents],
        "parentage_cover_exposed",
        text,
        dict(plan_key=plan["key"], group=plan["group"], relationship_changes=changes),
        observers=residents,
        public=True,
        linked=list(dict.fromkeys(cat.ID for cat in subjects)),
    )
    return True


def discover(plan, owner, game, rng):
    mother, father, carer = actors(plan, owner)
    if plan["stage"] != "hidden" or plan.get("checked_moon") == game.clan.age:
        return
    plan["checked_moon"] = game.clan.age
    if game.clan.age - plan["birth_moon"] >= 6:
        records.save(mother, plan)
        return
    excluded = {plan[key] for key in ("mother_id", "father_id", "caregiver_id")}
    excluded.update(
        key
        for key, finding in plan["findings"].items()
        if finding.get("level") == "plan"
    )
    candidates = [
        cat
        for cat in owner.all_cats.values()
        if cat.ID not in excluded
        and cat.ID not in plan["witnesses"]
        and records.present(cat, owner, game)
        and current_group(cat, game.clan) == plan["group"]
        and cat.moons >= 6
    ]
    if not candidates or rng.random() >= plan["discovery_chance"]:
        records.save(mother, plan)
        return
    witness = rng.choice(candidates)
    if not any(witness is cat for cat in candidates):
        raise ValueError("The parentage witness changed.")
    plan["witnesses"][witness.ID] = dict(
        resolution="pending", tick=records.tick(game), method="evidence"
    )
    clue = (
        "the parsley tucked away before the trip"
        if plan["strategy"] == "milk_drying_herbs"
        else f"catching a glimpse of {records.name(mother)} nursing in secret"
    )
    text = (
        f"Something about the story doesn’t sit right with {records.name(witness)}. "
        f"Then it clicks. They remember {clue}. The litter was never lost. "
        f"{records.name(mother)} and {records.name(father)} are the parents."
    )
    if witness is game.clan.your_cat:
        text += " Open Family secrets on your profile to decide who to tell."
    records.emit(
        owner,
        game,
        [witness, mother, father, carer],
        "Parentage cover discovered",
        text,
        dict(plan_key=plan["key"]),
        observers=[witness],
    )
    records.save(mother, plan)
    if witness is not game.clan.your_cat:
        if rng.random() < (0.75 if records.bond(witness, mother) else 0.20):
            plan["witnesses"][witness.ID]["resolution"] = "kept"
            records.save(mother, plan)
        else:
            expose(plan, witness, owner, game)


def advance(owner, game, *, rng=random):
    from .native import available

    if not available(game):
        return
    for identifier, row in tuple(game.clan.pregnancy_data.items()):
        mother = owner.all_cats.get(identifier)
        if mother is None or mother.dead:
            continue
        try:
            from .cross_clan_pregnancy import VISIT, invite
            if VISIT in row:
                with records.atomic(owner, game, rng):
                    invite(mother, row, owner, game)
                continue
            if considered(row) and PREGNANCY not in row:
                continue
            if not considered(row) and not potential(mother, row, owner, game):
                row[CHECKED] = dict(version=1, tick=records.tick(game))
                continue
            with records.atomic(owner, game, rng):
                plan = (
                    current(mother, row)
                    if considered(row)
                    else consider(mother, row, owner, game, rng)
                )
                if plan is not None:
                    prepare(plan, owner, game, rng)
        except (ValueError, TypeError, KeyError) as error:
            logging.getLogger(__name__).warning(
                "Staged-parentage preparation retained for review: %s", error
            )
    for mother in tuple(owner.all_cats.values()):
        try:
            rows = tuple(records.plans(mother)["plans"].values())
            for plan in rows:
                if plan["stage"] == "hidden":
                    with records.atomic(owner, game, rng):
                        discover(deepcopy(plan), owner, game, rng)
        except (ValueError, TypeError, KeyError) as error:
            logging.getLogger(__name__).warning(
                "Staged-parentage discovery retained for review: %s", error
            )


def after_turn(game, *, rng=random):
    from scripts.cat.cats import Cat

    return advance(Cat, game, rng=rng)

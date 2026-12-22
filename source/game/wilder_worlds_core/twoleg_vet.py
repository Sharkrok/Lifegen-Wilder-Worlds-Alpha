from html import escape
import random
import sys

from .hearing_jurisdiction import current_group
from .kittypet_search import tick
from .services import history_beginning


KEY = "ww_twoleg_vet"
STERILIZED = "ww_twoleg_sterilized"
KNOWLEDGE = "ww_knows_twoleg_care"
UNTREATED = {"pregnant", "recovering from birth", "grief stricken", "lasting grief",
             "malnourished", "starving"}


def case(cat):
    row = (cat.history.beginning or {}).get(KEY)
    return row if isinstance(row, dict) else None


def held(cat, game):
    row = case(cat)
    return bool(row and row.get("stage") in ("treatment", "kept") and not cat.dead
                and cat.status.is_lost(row["group"]))


def sterilized(cat):
    return bool((cat.history.beginning or {}).get(STERILIZED))


def former_pet(cat):
    backstory = str(cat.backstory)
    lived_with_twolegs = (backstory.startswith(("kittypet", "current_kittypet")) and backstory != "kittypet6"
                          or backstory in ("guided1", "refugee3", "refugee6", "tragedy_survivor3"))
    return lived_with_twolegs or any(
        str(item.get("rank")) == "kittypet" and type(item.get("moons_as")) is int and item["moons_as"] >= 3
        for item in cat.status.group_history
    )


def knows_care(cat):
    return former_pet(cat) or bool((cat.history.beginning or {}).get(KNOWLEDGE))


def severe(cat):
    return [name for conditions in (cat.illnesses, cat.injuries)
            for name, row in conditions.items()
            if name not in UNTREATED and row.get("severity") == "severe"]


def eligible(cat, game, group):
    return (current_group(cat, game.clan) == group and cat.in_camp
            and "pregnant" not in cat.injuries
            and cat.ID not in (getattr(game.clan, "pregnancy_data", {}) or {})
            and bool(severe(cat)))


def available_helper(cat, game, group):
    minimum_age = 6 if cat is game.clan.your_cat else 12
    return (current_group(cat, game.clan) == group and cat.in_camp and cat.moons >= minimum_age
            and not cat.not_working() and knows_care(cat))


def can_suggest(actor, patient, game):
    group = current_group(actor, game.clan)
    row = case(patient)
    return bool(group and actor is not patient and available_helper(actor, game, group)
                and eligible(patient, game, group) and not (row and (
                    row.get("stage") in ("offered", "treatment", "kept") or tick(game) < row.get("due", 0))))


def suggest(actor, patient, owner, game):
    if not can_suggest(actor, patient, game):
        raise ValueError("This cat is no longer eligible for Twoleg care.")
    from .origin_search import changing

    with changing(owner, game, random):
        propose(patient, actor, game)
    return f"You suggest that the Twolegs might be able to help {patient.name}. The Clan has to decide whether to risk it."


def announce(game, cats, row, phase, text):
    from scripts.event_class import Single_Event
    from .event_records import camp_announcement
    from .life_events import brook_record_life

    brook_record_life(cats, game.clan.age, game.clan.name, "Twoleg veterinary care", text,
                      dict(ww_tick=tick(game), phase=phase, group=row["group"]),
                      f"twoleg-vet:{row['id']}:{phase}")
    viewer = game.clan.your_cat
    if viewer in cats or current_group(viewer, game.clan) == row["group"]:
        event = Single_Event(escape(text), ["health", "misc"], [cat.ID for cat in cats])
        game.cur_events_list.append(camp_announcement(event, game, row["group"], public=True))


def propose(patient, helper, game):
    now = tick(game)
    row = dict(id=f"{patient.ID}:{now}", group=current_group(patient, game.clan),
               helper=helper.ID, stage="offered", tick=now, due=now + 2,
               conditions=severe(patient), scars=[], sterilized=False, seen=None)
    history_beginning(patient)[KEY] = row
    viewer = game.clan.your_cat
    if current_group(viewer, game.clan) == row["group"]:
        history_beginning(viewer)[KNOWLEDGE] = True
    thought = (f"Worried about {patient.name}, you suggest that the Twolegs might be able to help."
               if helper is viewer else f"Worried about {patient.name}, {helper.name} wonders aloud whether the Twolegs could treat their condition.")
    announce(game, [patient, helper], row, "offered",
             thought)
    return row


def pending(game, owner):
    viewer = game.clan.your_cat
    group = current_group(viewer, game.clan)
    if group is None:
        return None
    for patient in owner.all_cats.values():
        row = case(patient)
        if not row or row.get("stage") != "offered" or row.get("group") != group:
            continue
        helper = owner.all_cats.get(row["helper"])
        if (tick(game) <= row["due"] and eligible(patient, game, group)
                and helper is not None and available_helper(helper, game, group)):
            return row, patient
    return None


def question(row, patient):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game

    helper = Cat.all_cats[row["helper"]]
    viewer = game.clan.your_cat
    name = "you" if patient is viewer else str(patient.name)
    opening = ("You remember how your old Twolegs used to carry sick cats away to be treated."
               if helper is viewer and former_pet(helper)
               else "You remember what you learned about Twolegs treating sick cats."
               if helper is viewer else f"{helper.name} remembers how their old Twolegs helped sick cats.")
    if helper is not viewer:
        from dialogue.voices import temperament

        if str(helper.backstory) in ("kittypet4", "refugee3"):
            opening = f'{helper.name} hesitates. "I never trusted my own Twolegs, but I knew some that helped cats when they were sick."'
        elif temperament(helper) == "blunt":
            opening = f'{helper.name} is unusually insistent. "Twolegs have things even our medicine cats have never seen. We ought to try."'
        elif temperament(helper) == "quiet":
            opening = f'{helper.name} speaks softly. "My old Twolegs used to take me somewhere when I was ill. I always felt better when I came home."'
    return (f"{opening} With {name} suffering from {', '.join(severe(patient))}, there's little time to spare.\n\n"
            "Perhaps the Twolegs beyond the outer border could help. They might heal the illness or wounds, "
            "but cats taken away by Twolegs don't always return. Should the Clan risk it?")


def button_labels(row):
    return ("Stay in the Clan", "Seek Twoleg help")


def refresh(screen, game, *, force=False):
    from .twoleg_food_ui import refresh as show

    return show(screen, game, force=force, backend=sys.modules[__name__],
                attribute="twoleg_vet", question=question)


def heal(patient, row, rng):
    from scripts.events_module.short.scar_events import Scar_Events

    # The treatment can address physical conditions while leaving unrelated
    # permanent conditions and emotional distress intact.
    for condition in list(patient.injuries):
        if condition in UNTREATED:
            continue
        injury = patient.injuries[condition]
        pool = injury.get("potential_scars") or Scar_Events.scar_allowed.get(condition, [])
        candidates = [scar for scar in pool if scar not in patient.pelt.scars and scar != "BELLY"]
        if candidates and injury.get("severity") != "minor" and rng.random() < .75:
            scar = rng.choice(candidates)
            patient.pelt.scars = (*patient.pelt.scars, scar)
            patient.history.add_scar(f"m_c was scarred after Twoleg treatment for {condition}.")
            row["scars"].append(scar)
        patient.history.remove_possible_history(condition)
        del patient.injuries[condition]
    for illness in list(patient.illnesses):
        if illness not in UNTREATED:
            patient.illnesses.pop(illness)
            patient.history.remove_possible_history(illness)
    for conditions in (patient.injuries, patient.permanent_condition):
        for entry in conditions.values():
            if entry.get("complication") in ("an infected wound", "a festering wound", "infected", "festering"):
                entry["complication"] = None
    if patient.moons >= 6 and not patient.no_kits and rng.random() < .32:
        patient.no_kits = True
        row["sterilized"] = True
        history_beginning(patient)[STERILIZED] = True
        if str(getattr(patient, "gender", "")).lower() == "female":
            if "BELLY" not in patient.pelt.scars:
                patient.pelt.scars = (*patient.pelt.scars, "BELLY")
                row["scars"].append("BELLY")
            patient.history.add_scar("m_c was left with a surgical scar on their belly after being spayed by Twolegs.")
        else:
            patient.history.add_scar("m_c was neutered by Twolegs, leaving a small surgical scar beneath their tail.")
        if "NOEAR" not in patient.pelt.scars:
            sides = [scar for scar, missing in (("LEFTEAR", "NOLEFTEAR"), ("RIGHTEAR", "NORIGHTEAR"))
                     if scar not in patient.pelt.scars and missing not in patient.pelt.scars]
            if sides:
                scar = rng.choice(sides)
                patient.pelt.scars = (*patient.pelt.scars, scar)
                row["scars"].append(scar)
                patient.history.add_scar("The Twolegs clipped the tip of m_c's ear after making them unable to have kits.")


def accept(patient, helper, row, owner, game, rng=random):
    from scripts.cat.enums import CatSocial, CatThought
    from .origin_search import changing

    with changing(owner, game, rng):
        row.update(stage="treatment", due=tick(game) + rng.randint(1, 3), conditions=severe(patient))
        viewer = game.clan.your_cat
        if patient is viewer:
            text = f"{helper.name} and your Clanmates help you reach a Twoleg den beyond the outer border. The cats call until the Twolegs notice you and carry you inside."
        elif helper is viewer:
            text = f"You guide your Clanmates as they help {patient.name} reach a Twoleg den beyond the outer border. You call until the Twolegs notice the sick cat and carry them inside."
        else:
            text = f"{helper.name} guides Clanmates as they help {patient.name} reach a Twoleg den beyond the outer border. The cats call until the Twolegs notice them and carry the patient inside."
        announce(game, [patient, helper], row, "departed", text + " The Clan can only wait for news.")
        patient.status.become_lost(new_social_status=CatSocial.KITTYPET)
        patient.in_camp = False
        patient.name.status = patient.status.rank
        owner.outside_cats[patient.ID] = patient
        for identifier in list(patient.apprentice):
            pupil = owner.all_cats.get(identifier)
            if pupil is not None:
                pupil.update_mentor()
        patient.update_mentor()
        patient.get_new_thought(CatThought.ON_LOST)
        heal(patient, row, rng)
    return True


def answer(game, owner, *, clan, witness, identifier, report):
    current = pending(game, owner)
    if game.clan is not clan or witness is not clan.your_cat or current is None or current[0]["id"] != identifier:
        return False
    row, patient = current
    helper = owner.all_cats[row["helper"]]
    if report:
        return accept(patient, helper, row, owner, game)
    from .origin_search import changing

    with changing(owner, game, random):
        row.update(stage="declined", due=tick(game) + 12)
        announce(game, [patient, helper], row, "declined",
                 f"The Clan decides against seeking Twoleg help for {patient.name}. Their Clanmates continue caring for them at home.")
    return True


def return_patient(patient, row, owner, game, rng=random, *, rescued=False):
    from .origin_search import _join, changing

    with changing(owner, game, rng):
        row["stage"] = "returning"
        _join(patient, row["group"], owner, game)
        if current_group(patient, game.clan) != row["group"]:
            raise ValueError("The recovering cat could not return to their Clan.")
        if row["group"] == "1" and str(patient.status.rank) == "medicine cat":
            game.clan.new_medicine_cat(patient)
        row.update(stage="returned", due=tick(game) + 24)
        self_return = patient is game.clan.your_cat
        if self_return:
            text = f"You slip back across the outer border after receiving care from the Twolegs. You have recovered from {', '.join(row['conditions'])}."
        else:
            text = (f"A search party waits for the Twoleg den to open and calls to {patient.name}, who escapes and follows them home."
                    if rescued else f"{patient.name} slips back across the outer border after receiving care from the Twolegs.")
            text += f" They have recovered from {', '.join(row['conditions'])}."
        if row["scars"]:
            text += " Your ordeal has left lasting scars." if self_return else " Their ordeal has left lasting scars."
        if row["sterilized"]:
            subject = "Your" if self_return else "Their"
            if any(scar in row["scars"] for scar in ("LEFTEAR", "RIGHTEAR")):
                text += f" {subject} ear tip has been clipped."
            if str(getattr(patient, "gender", "")).lower() == "female":
                text += f" A surgical scar remains on {subject.lower()} belly."
            else:
                text += f" A small surgical scar remains beneath {subject.lower()} tail."
            text += (" The Twoleg treatment has left you unable to have kits."
                     if self_return else " The Twoleg treatment has left them unable to have kits.")
        announce(game, [patient], row, "returned", text)


def den_encounter(patient, group, action, success, game, owner):
    if not held(patient, game):
        return False
    row = case(patient)
    if row["group"] != group:
        return True
    if action == "search" and success and row["stage"] == "kept":
        return_patient(patient, row, owner, game, rescued=True)
    else:
        announce(game, [patient], row, f"search:{tick(game)}",
                 f"Clan cats approach the den where {patient.name} was taken, but the Twolegs are still inside. They cannot reach them.")
    return True


def advance(game, owner, rng=random):
    now = tick(game)
    cats = list(owner.all_cats.values())
    busy_groups = set()
    viewer = game.clan.your_cat
    viewer_group = current_group(viewer, game.clan)
    for cat in cats:
        if sterilized(cat):
            cat.no_kits = True
        row = case(cat)
        if not row:
            continue
        if (viewer_group is not None and row.get("group") == viewer_group
                and (row.get("stage") == "offered" or cat is viewer or row.get("helper") == viewer.ID)):
            history_beginning(viewer)[KNOWLEDGE] = True
        if cat.dead or cat.faded:
            row["stage"] = "ended"
            continue
        stage, group = row.get("stage"), row.get("group")
        if stage == "offered":
            helper = owner.all_cats.get(row["helper"])
            if now > row["due"] or not eligible(cat, game, group) or helper is None or not available_helper(helper, game, group):
                row.update(stage="expired", due=now + 12)
            else:
                busy_groups.add(group)
        elif stage in ("treatment", "kept"):
            if not cat.status.is_lost(group):
                row.update(stage="returned", due=now + 24)
                continue
            if stage == "treatment":
                busy_groups.add(group)
                if now >= row["due"]:
                    if cat is not game.clan.your_cat and rng.random() < .18:
                        row.update(stage="kept", due=now + 4)
                        cat.get_new_thought()
                    else:
                        return_patient(cat, row, owner, game, rng)
            elif now >= row["due"] and rng.random() < .09:
                return_patient(cat, row, owner, game, rng)
    group = viewer_group
    if group is None or group in busy_groups or rng.random() >= .035:
        return
    patients = [cat for cat in cats if eligible(cat, game, group)
                and not ((row := case(cat)) and now < row.get("due", 0))]
    helpers = [cat for cat in cats if available_helper(cat, game, group) and former_pet(cat)]
    if patients and helpers:
        propose(rng.choice(patients), rng.choice(helpers), game)


def observe(game, owner, actor, site):
    if site.get("category") != "border" or site.get("kind") != "outer":
        return None
    group = current_group(actor, game.clan)
    for patient in owner.all_cats.values():
        row = case(patient)
        if not row or row.get("stage") != "kept" or row.get("group") != group or not held(patient, game):
            continue
        if row.get("seen") == tick(game):
            continue
        from .origin_search import changing

        barrier = "window" if former_pet(actor) else "clear wall"
        text = (f"Beyond the {site['name']}, you creep toward the Twoleg den. Through its {barrier}, "
                f"you catch sight of {patient.name}. They look well, but the Twolegs have kept them inside.")
        with changing(owner, game, random):
            row["seen"] = tick(game)
            announce(game, [actor, patient], row, f"sighted:{row['seen']}", text)
        return text
    return None

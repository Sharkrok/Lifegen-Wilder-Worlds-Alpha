"""Short conversations and decisions between clinical duties."""
from html import escape
import random

from . import den_conversations as conversations, medicine_knowledge as medicine, medicine_den_work as work
from .hearing_jurisdiction import current_group
from .recovery_moments import conditions, present
from .services import history_beginning, rank

KEY = "ww_den_life"
ROLES = ("medicine cat", "medicine cat apprentice")


def notes(actor):
    rows = (actor.history.beginning or {}).get(KEY, [])
    fields = ("kind", "scene", "title", "text", "group")
    if not isinstance(rows, list) or any(
        not isinstance(r, dict) or type(r.get("tick")) is not int
        or type(r.get("choice")) is not int or r["choice"] not in (0, 1)
        or any(not isinstance(r.get(key), str) for key in fields)
        or not isinstance(r.get("other"), (str, type(None)))
        or "topic" in r and not isinstance(r["topic"], str)
        or r["kind"] == "patient" and (not r.get("other") or not isinstance(r.get("condition"), str))
        or "herb" in r and (not isinstance(r["herb"], str) or type(r.get("stock")) is not int)
        for r in rows
    ):
        raise medicine.MedicineError("Your medicine den notes need review.")
    return rows


def followup(actor, owner, game):
    from . import foreign_herb_aid as aid

    rows = notes(actor)
    if not rows:
        return ""
    row = rows[-1]
    if row["tick"] + 1 != medicine.stamp(game).tick or row.get("group") != current_group(actor, game.clan):
        return ""
    other = owner.all_cats.get(row.get("other"))
    if row.get("herb"):
        herb = row["herb"]
        count = aid.total(aid.stock(game.clan.herb_supply, row["group"]), herb)
        if count > row["stock"]:
            return f"The gap you left for {herb.replace('_', ' ')} is filling up. There’s more than you counted last week."
        if not count:
            return f"The spot for {herb.replace('_', ' ')} is still bare. You’ll have to gather some or ask another healer."
        return f"You count the {herb.replace('_', ' ')} again. You have {count} left."
    if not other or not present(other, owner, game) or current_group(other, game.clan) != row["group"]:
        return ""
    if row.get("condition"):
        if row.get("topic"):
            name = row["condition"]
            record = other.illnesses.get(name) or other.injuries.get(name)
            if not record:
                return f"You look in on {other.name}. The trouble you talked about last week has cleared up."
            if not record.get("revealed", True) or not any(
                    c["name"] == name and c["onset"] == row.get("onset") for c in conditions(other)):
                return ""
            lead = {
                "scratching": ("wants to hear the end of your story", "has kept the leaf that scratched against the wall"),
                "visitors": ("calls to you from behind the bracken", "has been thinking about visitors"),
                "confidence": ("waits until you’re alone to speak", "has been practising what to say"),
                "duties": ("has remembered something else they miss", "wants to know if there’s work they can do from the den"),
            }.get(row["topic"])
            if lead:
                return f"{other.name} {lead[row['choice']]}. You could sit with them again this week."
            return f"You sit down by {other.name}’s nest and ask how they’ve been sleeping since you last spoke."
        if any(c["name"] == row["condition"] and c["onset"] == row.get("onset") for c in conditions(other)):
            return f"You check on {other.name} again. Last week’s trouble is still there. You can look in on them during patient rounds."
        return f"Last week you were worrying about {other.name}. Today there’s no sign of the trouble you talked about."
    if row.get("kind") == "pupil" and str(other.mentor) == actor.ID:
        if row.get("topic"):
            return conversations.colleague_memory(row, other)
        return f"This time {other.name} has the herbs sorted before you think to ask."
    if row.get("kind") == "mentor" and str(actor.mentor) == other.ID:
        if row.get("topic"):
            return conversations.colleague_memory(row, other)
        return f"You remember what {other.name} showed you and recognise the first bundle by scent alone."
    if row.get("kind") == "code":
        return (f"“I’ve been thinking about what you said,” {other.name} murmurs. “I hope I’d be as sure of myself.”"
                if row["choice"] == 0 else f"{other.name} comes to find you before rounds. “If you ever need a second pair of paws, ask.”")
    if row.get("kind") == "peer":
        if row.get("topic"):
            return conversations.colleague_memory(row, other)
        return (f"{other.name} leaves room for you beside the stores. It’s easier to talk after last week."
                if row["choice"] == 0 else f"You and {other.name} pick up the same argument while you sort the herbs.")
    return ""


def cases(owner, game, *, patient_id=None):
    from . import foreign_herb_aid as aid, healer_exchange, medical_care, moonplace_visits

    actor = game.clan.your_cat
    if rank(actor) not in ROLES or actor.dead:
        return [], "Medicine cats and their apprentices make these decisions. You can still browse the herb guide or ask for treatment."
    tick = medicine.stamp(game).tick
    prior = notes(actor)
    if prior and prior[-1]["tick"] >= tick:
        return [], "You’ve finished for this week."
    staff = work.staff(owner, game)
    if actor not in staff:
        return [], "Return when you’re well enough and back in the den."
    group = current_group(actor, game.clan)
    pupil = rank(actor) == ROLES[1]
    teacher = work.mentor(actor, staff) if pupil else None
    if pupil and not teacher:
        return [], "Your mentor must be here and fit to supervise you."
    rng = random.Random(f"den|{actor.ID}|{tick}")
    options = []

    def add(kind, title, scene, answers, other=None, **context):
        options.append(dict(kind=kind, title=title, scene=scene, answers=answers, tick=tick, actor=actor.ID,
                            group=group, other=other.ID if other else None, teacher=teacher.ID if teacher else None,
                            **context))

    patients = []
    for cat in medical_care.residents(owner, game, actor):
        if cat is actor or cat.moons < 3 or not (cat.illnesses or cat.injuries) or not present(cat, owner, game):
            continue
        symptoms = []
        for symptom in conditions(cat):
            records = cat.illnesses if symptom["kind"] == "illness" else cat.injuries
            if records[symptom["name"]].get("revealed", True):
                symptoms.append(symptom)
        if symptoms:
            patients.append((cat, symptoms))
    if patients:
        patients.sort(key=lambda pair: pair[0].ID)
        index = next((i for i, (cat, _) in enumerate(patients) if cat.ID == patient_id), None)
        if index is None:
            index = next((i for i, (cat, symptoms) in enumerate(patients)
                          if conversations.returning(prior, cat, symptoms, group, tick)), tick % len(patients))
        patient, symptoms = patients[index]
        earlier = conversations.returning(prior, patient, symptoms, group, tick)
        symptom = (next(s for s in symptoms if s["name"] == earlier["condition"]) if earlier else symptoms[0])
        topic, scene, first, second = conversations.patient_scene(patient, actor, symptoms, prior, group, tick)
        add("patient", "A quiet word", scene, (first, second), patient, topic=topic,
            condition=symptom["name"], onset=symptom["onset"],
            browse=(index, len(patients), patients[index - 1][0].ID, patients[(index + 1) % len(patients)][0].ID))

    def conversation(kind, title, cat):
        topic, scene, first, second = conversations.colleague_scene(kind, cat, actor, prior, tick)
        add(kind, title, scene, (first, second), cat, topic=topic)

    pupils = [cat for cat in staff if rank(cat) == ROLES[1] and str(cat.mentor) == actor.ID]
    if teacher:
        conversation("mentor", "Still learning", teacher)
    elif pupils:
        conversation("pupil", "Teach your apprentice", rng.choice(pupils))

    peers = [cat for cat in staff if rank(cat) == ROLES[0] and cat not in (actor, teacher)]
    if peers:
        peer = rng.choice(peers)
        conversation("peer", "Sharing a den", peer)

    if peers or teacher:
        colleague = teacher or peer
        if tick % 3 == 0:
            dilemma = (f"“Suppose a warrior from another Clan came to us bleeding,” {colleague.name} asks. "
                       "“Would you wait for our leader’s permission?” You think of the promises a medicine cat makes.")
            answers = (("Treat the warrior first", f"“I’d see to the bleeding. Our leader could question me while I worked.” {colleague.name} dips their head."),
                       ("Call for help at once", f"“I’d have someone fetch the leader while I stayed with the warrior.” {colleague.name} asks who you’d trust to go."))
        elif tick % 3 == 1:
            dilemma = f"{colleague.name} asks what you’d tell the deputy if a patient begged you to keep a weakness secret before a patrol."
            answers = (("Protect their confidence", f"“I can say they’re unfit without telling the whole Clan why.” {colleague.name} looks relieved."),
                       ("Help them speak up", f"“I’d go with them to the deputy.” {colleague.name} nods. “It’s hard to say it alone.”"))
        else:
            dilemma = f"“What if your closest kin needed you and a stranger was worse off?” {colleague.name} waits. It was easier to make promises before you had to picture the faces."
            answers = (("See the stranger first", f"“Whichever cat has less time.” You say it twice. {colleague.name} doesn’t ask why."),
                       ("Ask for a second healer", f"“I’d call you. I don’t want my own fear deciding which cat gets help.” {colleague.name} leans closer. “Then call.”"))
        add("code", "A healer’s promise", dilemma, answers, colleague)

    supplies = aid.stock(game.clan.herb_supply, group)
    needs = healer_exchange.reserves(owner, group)
    staples = ("cobwebs", "marigold", "catmint", "moss")
    herbs = sorted((set(needs) | set(staples)) - {"yew_berries"})
    counts = {h: aid.total(supplies, h) for h in herbs}
    herb = min(herbs, key=lambda h: (counts[h] - needs.get(h, 0), counts[h], rng.random()))
    title = herb.replace("_", " ")
    add("stores", "The herb stores", f"You count the {title} twice. " +
        (f"There’s some left, but how far will it go? You have {counts[herb]}." if counts[herb] else "There’s none left. You run a paw over the empty shelf."),
        (("Plan a gathering trip", f"You clear a place for fresh {title}. You’ll check the herb guide for a route before you set out."),
         ("Review the alternatives", f"You go over which remedies need {title} and which patients might need another choice.")),
        herb=herb, stock=counts[herb])

    if moonplace_visits.contact_blocked(game):
        add("silence", "The silence", "You keep waking before dawn, trying to remember a voice. The silence between your Clan and StarClan hasn’t lifted.",
            (("Be honest about it", "You practise saying it aloud. “I haven’t had an answer.” For the first time in days you can breathe easily."),
             ("Keep watch", "You let the last scraps of sleep go. Whatever the silence means, the cats in your care still need you.")))
    elif any(v.get("kind") == "medicine" and v.get("source") != "npc"
             and 0 <= game.clan.age - v["moon"] < 2 for v in moonplace_visits.attendance(actor, through=medicine.stamp(game))):
        add("dream", "After the half-moon", "You think back to the last half-moon meeting. A Clanmate wants to know if StarClan has anything to tell them. How much can you say for certain?",
            (("Recall the details", "You go over the night in order, leaving out everything you’ve guessed since waking."),
             ("Wait for another sign", "You decide to watch and listen before alarming the Clan. You can still feel the chill of the meeting place under your paws.")))
    return options, ""


def commit(owner, game, shown, choice):
    from integration.quarter_moon.acute_boundary import world_lock
    from scripts.event_class import Single_Event
    from . import clinical_progress
    from .leadership_journey import change
    from .life_events import brook_record_life

    with world_lock(game):
        if getattr(game, "_ww_weekly_turn_processing", False):
            raise medicine.MedicineError("Wait for the week to finish.")
        patient_id = shown.get("other") if isinstance(shown, dict) and shown.get("kind") == "patient" else None
        options, reason = cases(owner, game, patient_id=patient_id)
        if shown not in options or type(choice) is not int or choice not in (0, 1):
            raise medicine.MedicineError(reason or "Things have changed in the den. Check again before deciding.")
        actor = game.clan.your_cat
        other = owner.all_cats.get(shown["other"])
        teacher = owner.all_cats.get(shown["teacher"])
        kind = shown["kind"]
        source = f"den-life|{actor.ID}|{shown['tick']}"
        label, text = shown["answers"][choice]
        row = {k: v for k, v in shown.items() if k not in ("answers", "browse")}
        row.update(text=text, choice=choice, action=label)
        participants = [actor] + ([other] if other else [])
        with medicine.transaction(owner, game, random):
            if other:
                gains = (("trust", 2), ("comfort", 1)) if choice == 0 else (("respect", 2),)
                if kind == "peer" and shown.get("topic") == "stores" and choice == 1:
                    gains = (("comfort", -1),)
                row["response"] = change(other, actor, gains, text)
                row["feelings"] = change(actor, other, (("comfort", gains[-1][1]),), text)
            if kind == "stores" or (kind in ("mentor", "pupil") and choice == 0):
                practice = clinical_progress.reward(actor, owner, game, source, "Clinical review", teacher=teacher)
                row["practice"] = clinical_progress.describe(actor, practice)
                if kind == "pupil":
                    lesson = clinical_progress.reward(other, owner, game, source, "Clinical review", teacher=actor)
                    row["practice"] += " " + clinical_progress.describe(other, lesson)
            history_beginning(actor)[KEY] = [*notes(actor), row][-24:]
            brook_record_life(participants, game.clan.age, "Medicine den", shown["title"], text,
                              dict(private=True, ww_tick=shown["tick"]), key=source,
                              recipients=[actor.ID], observers=[actor.ID])
            event = Single_Event(escape(shown["scene"]) + "<br>" + escape(text), ["health"],
                                 [cat.ID for cat in participants])
            event._ww_event_unknown_fields = {"ww_clinic_witnesses": [actor.ID]}
            game.cur_events_list.append(event)
        return row


def weekly_news(owner, game):
    """Only the current healer hears the reminder, without rolling or booking a visit."""
    actor = game.clan.your_cat
    if not actor or actor.dead or rank(actor) not in ROLES or not present(actor, owner, game):
        return
    from scripts.event_class import Single_Event

    try:
        update = followup(actor, owner, game)
        tick = medicine.stamp(game).tick
        prior = notes(actor)
        contact = owner.all_cats.get(prior[-1].get("other")) if update else None
        if not update and tick % 4 == 0 and actor in work.staff(owner, game):
            update = (
                "You’re halfway through straightening a nest when you realise how long it’s been since you sat down to listen.",
                "The first thing you do on waking is count the occupied nests. You wonder when that became a habit.",
                "You stop at the entrance to the medicine den. From here you can hear half the camp, if you’re quiet.",
                "There’s a moment between visitors when the den smells of nothing but crushed leaves and warm moss.",
            )[(tick // 4) % 4]
        clock = medicine.stamp(game)
        if clock.week == 2:
            from . import moonplace_visits as visits

            group = current_group(actor, game.clan)
            if (group and visits.present(owner, actor, group) and not visits.contact_blocked(game)
                    and visits.due_kind(actor, clock) and visits.registered_guides(owner)):
                reminder = Single_Event(
                    "The moon is half full. You can meet the other healers tonight.<br><i>Choose the moon icon on your profile to visit the Moonplace.</i>",
                    ["health"], [actor.ID])
                reminder._ww_event_unknown_fields = {"ww_clinic_witnesses": [actor.ID]}
                from .event_records import weekly_prompt

                weekly_prompt(reminder, actor.ID, tick, "moonplace",
                              "The half-moon marked the night of the medicine cats’ meeting.")
                game.cur_events_list.append(reminder)
        if not update:
            return
        ids = [actor.ID]
        if contact:
            ids.append(contact.ID)
        event = Single_Event(escape(update) + "<br><i>Medicine den • Care &amp; study • Den life</i>", ["health"], ids)
        event._ww_event_unknown_fields = {"ww_clinic_witnesses": [actor.ID]}
        game.cur_events_list.append(event)
    except ValueError:
        # A damaged optional journal is explained in the den. Keep recovery running.
        return

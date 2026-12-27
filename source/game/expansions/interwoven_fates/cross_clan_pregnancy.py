from copy import deepcopy
from . import courtship
from . import cross_clan_records as records
from .joining_trials import _draw
from wilder_worlds_core.life_events import brook_record_life as _record

CONTEXT = "_ww_cross_conception"


def public_mating_pairs(roster, registry):

    pairs = {}
    for cat in roster:
        try:
            rows = records.mapping(cat)
        except records.PairError:
            continue
        for row in rows.values():
            if not isinstance(row, dict) or row.get("revealed") is not True:
                continue
            ids = row.get("cats")
            if (
                not isinstance(ids, list)
                or len(ids) != 2
                or not all(isinstance(i, str) for i in ids)
                or cat.ID not in ids
                or ids[0] == ids[1]
            ):
                continue
            key = tuple(sorted(ids))
            if key in pairs or any(i not in registry for i in key):
                continue
            try:
                known = records.find(*(registry[i] for i in key))
            except records.PairError:
                continue
            if (
                known is not None
                and known["stage"] in ("secret_mates", "united", "ended")
                and "mates_since" in known
            ):
                pairs[key] = known["stage"] != "ended" and all(
                    not registry[i].dead and not getattr(registry[i], "faded", False)
                    for i in key
                )
    return pairs


def allowed(first, second, clan):
    from scripts.game_structure import game
    from .native import available

    context = getattr(game, CONTEXT, None)
    return (
        available(game)
        and isinstance(context, tuple)
        and len(context) == 3
        and context[0] is first
        and context[1] is second
        and context[2] is clan
        and game.clan is clan
    )


def conceive(pair, first, second, owner, game, rng, *, courtship_attempt=False,
             selected=False, uncertain=False):

    from scripts.events_module.relationship.pregnancy_events import (
        Pregnancy_Events as pregnancy,
    )
    from scripts.clan_package.settings import get_clan_setting
    from integration.quarter_moon import pregnancy as weekly
    from .native import tick

    admitted_stages = ("secret_mates", "secret_meetings") if courtship_attempt else ("secret_mates",)
    if pair["stage"] not in admitted_stages or {first.gender, second.gender} != {
        "male",
        "female",
    }:
        return False
    single = get_clan_setting("single parentage")
    affair = get_clan_setting("affair")
    if type(single) is not bool or type(affair) is not bool:
        raise ValueError("Unsupported conception settings")
    direct = second.ID in first.mate and first.ID in second.mate
    if (
        not direct
        and any(
            identifier != other.ID
            for cat, other in ((first, second), (second, first))
            for identifier in cat.mate
        )
        and not affair
    ):
        return False
    if not courtship.valid(first, second, romance=True):
        return False
    if not all(
        pregnancy.check_if_can_have_kits(cat, single, True, affair)
        for cat in (first, second)
    ):
        return False
    if any(cat.ID in game.clan.pregnancy_data for cat in (first, second)):
        return False
    if not selected and _draw(rng) >= 0.06:
        return False
    mother = first if first.gender == "female" else second
    father = second if mother is first else first
    if hasattr(game, CONTEXT):
        raise ValueError("A cross-Clan conception is already active")
    setattr(game, CONTEXT, (mother, father, game.clan))
    try:
        pregnancy.handle_zero_moon_pregnant(mother, father, game.clan)
    finally:
        delattr(game, CONTEXT)
    row = game.clan.pregnancy_data.get(mother.ID)
    if row is None:
        return False
    if row.get("second_parent") != father.ID:
        raise ValueError("Native conception changed parent identities")
    row[weekly.KEY] = weekly.state(row, tick(game))
    info = dict(
        mother_id=mother.ID,
        father_id=father.ID,
        mother_group=str(mother.status.group_ID),
        father_group=str(father.status.group_ID),
        known_to_clans=pair["revealed"],
        pair_key=pair["key"],
        kit_ids=[],
    )
    row["brook_cross_birth"] = deepcopy(info)
    label = (
        str(game.clan.name)
        if str(father.status.group_ID) == "1"
        else next(
            (
                str(clan.name)
                for clan in game.clan.all_other_clans
                if str(clan.group_ID) == str(father.status.group_ID)
            ),
            None,
        )
    )
    if label is None:
        raise ValueError("The second parent's Clan is unavailable")
    if not label.endswith("Clan"):
        label += "Clan"

    if uncertain:
        return True
    _record(
        [mother, father],
        game.clan.age,
        game.clan.name,
        "cross_clan_secret_pregnancy",
        f"{mother.name} is expecting kits with {father.name} of {label}. "
        + (
            "Both Clans know the parentage."
            if pair["revealed"]
            else "The other parent's identity is hidden from both Clans."
        ),
        deepcopy(info),
        recipients=[mother.ID] if getattr(game.clan, "your_cat", None) in (mother, father) else None,
    )
    return True


VISIT = "ww_private_visit_family"


def private_visit(pair, actor, partner, owner, game, rng, *, courtship_attempt=False,
                  selected=False, uncertain=False):
    """Only the final romantic reply calls this, inside the meeting transaction."""
    kind = pair.get("ww_meeting_kind")
    if courtship_attempt:
        from .family_plans import courting_pair
        if kind != "courtship" or not courting_pair(actor, partner, game):
            return False
    elif kind != "mates":
        return False
    if (min(actor.moons, partner.moons) < 14
            or {actor.gender, partner.gender} != {"male", "female"}
            or any(getattr(cat, "no_kits", False) for cat in (actor, partner))):
        return False
    if pair["stage"] != "secret_mates" and not courtship_attempt:
        if not (actor.ID in partner.mate and partner.ID in actor.mate):
            return False
        pair = dict(pair, stage="secret_mates")
    if (not selected and getattr(game, "_ww_weekly_health_enabled", False)
            and not any(cat.ID in game.clan.pregnancy_data for cat in (actor, partner))):
        from wilder_worlds_core.weekly_litters import add

        add(actor, partner, game, "courtship" if courtship_attempt else "visit")
        return False
    start = len(game.cur_events_list)
    if not conceive(pair, actor, partner, owner, game, rng, courtship_attempt=courtship_attempt,
                    selected=selected, uncertain=uncertain):
        return False
    from .native import tick

    mother = actor if actor.gender == "female" else partner
    row = game.clan.pregnancy_data[mother.ID]
    if mother is not actor:
        # Her Clan's announcement isn't something the player heard in camp.
        game.cur_events_list[start:] = [
            event for event in game.cur_events_list[start:]
            if not ("birth_death" in getattr(event, "types", ())
                    and mother.ID in getattr(event, "cats_involved", ()))
        ]
    else:
        from wilder_worlds_core.pregnancy_announcements import RECEPTION

        reactions = row.get(RECEPTION, {}).get("reactions", [])
        for event in game.cur_events_list[start:]:
            if (getattr(event, "cat_dict", {}).get("m_c") is mother
                    and "birth_death" in event.types):
                event.text = " ".join([
                    "You’re expecting kits." if uncertain else "You’re expecting kits. For a heartbeat, you forget there’s a border between you and the one cat you want to tell.",
                    *(item["text"] for item in reactions),
                ])
    row[VISIT] = dict(mother=mother.ID, actor=actor.ID, partner=partner.ID, onset=tick(game), answer="")
    return True


def invite(mother, row, owner, game):
    """Let the MC answer for this litter rather than rolling an NPC cover for them."""
    from html import escape
    from . import parentage_records as family
    from .joining_native import _event
    from wilder_worlds_core.hearing_jurisdiction import current_group
    from dialogue.voices import disposition, temperament

    story = row.get(VISIT)
    info = row.get("brook_cross_birth")
    actor = game.clan.your_cat
    if not story or not info or actor is None or actor.ID != story["actor"]:
        return
    partner = owner.all_cats.get(story["partner"])
    if (story.get("prompt") or story["answer"] or family.tick(game) <= story["onset"]
            or not family.present(actor, owner, game) or not family.present(partner, owner, game)
            or {actor.ID, partner.ID} != {info["mother_id"], info["father_id"]}):
        return
    if actor is not mother:
        # A pregnancy across the border is not a message from the other parent.
        if story.get("shared"):
            from .family_plans import finish
            finish(actor, partner, game)
        return
    lead = f"You catch yourself wondering if the kits will have {partner.name}’s eyes."
    if info["known_to_clans"]:
        story["answer"] = "known"
    else:
        candidates = [
            cat for cat in owner.all_cats.values()
            if cat is not actor and cat is not partner and cat.moons >= 12
            and getattr(cat, "in_camp", False) and family.present(cat, owner, game)
            and current_group(cat, game.clan) == current_group(actor, game.clan)
        ]
        if not candidates:
            return
        other = max(candidates, key=lambda cat: getattr(cat.relationships.get(actor.ID), "trust", 0))
        tone = disposition(other, actor)
        question = ("“Do you want me to fetch the other parent? Just tell me who.”" if tone in ("close", "devoted")
                    else "“Well? Who’s the father?”" if tone in ("hostile", "guarded") or temperament(other) == "blunt"
                    else "“Is there someone else we ought to congratulate?”")
        story.update(asker=other.ID, prompt=f"{lead}\n\n{other.name} takes you aside. {question}")
        lead = story["prompt"] + " On your profile, open Relations and look for Family secrets under Bonds & family."
    _event(game, [actor], "private_family_question", escape(lead),
           dict(private=True), key=f"visit-family|{mother.ID}|{story['onset']}")


def questions(actor, owner, game):
    from .family_plans import book
    if actor is not game.clan.your_cat:
        return
    rows = list(getattr(game.clan, "pregnancy_data", {}).values())
    for story in book(actor).get("litters", {}).values():
        mate = owner.all_cats.get(story["partner"])
        if mate and story.get("shared") and not story.get("settled"):
            info = dict(known_to_clans=False, pair_key=records.pair_key(actor, mate))
            rows.append({VISIT: story, "brook_cross_birth": info})
    for row in rows:
        story = row.get(VISIT)
        info = row.get("brook_cross_birth")
        if (story and info and not info["known_to_clans"] and actor is game.clan.your_cat
                and actor.ID == story["actor"] and story.get("prompt") and not story["answer"]):
            other = owner.all_cats.get(story["partner"])
            asker = owner.all_cats.get(story.get("asker"))
            if not other or any(c.dead or c.faded for c in (actor, other)) or (
                    not story.get("shared") and (not asker or asker.dead or asker.faded)):
                continue
            pair = records.find(actor, other)
            if pair and not pair["revealed"] and pair["key"] == info["pair_key"]:
                yield (pair["key"], pair["revision"], story["onset"]), story, other


def answer(actor, owner, game, key, choice, week):
    from .native import tick
    from .cross_clan_disclosure import reveal
    from .joining_native import _event
    from html import escape

    current = next((item for item in questions(actor, owner, game) if item[0] == key), None)
    if not current or week != tick(game) or choice not in ("lie", "quiet", "tell"):
        raise ValueError("Things have changed since you were asked. Open Family secrets again.")
    _, story, partner = current
    asker = owner.all_cats.get(story.get("asker"))
    if choice == "tell":
        result = reveal(game, actor, partner, expected_clan=game.clan, expected_tick=week,
                        expected_revision=key[1])
        if result["status"] != "revealed":
            raise ValueError("You can’t tell both Clans right now.")
        if "born" not in story:
            text = f"“{partner.name} and I are expecting kits.” You lift your chin as the clearing falls silent."
        elif len(story["kits"]) == 1:
            text = f"“That’s our kit. Mine and {partner.name}’s.” Your heart thumps as you say it aloud."
        else:
            text = f"“They’re our kits. Mine and {partner.name}’s.” Your heart thumps as you say it aloud."
    elif choice == "lie":
        words = ("A loner. You wouldn’t know him." if actor.ID == story["mother"] else
                 "They’re not mine. I’ve no idea who the father is." if story.get("shared") else
                 "No one. I just like walking alone.")
        text = (f"“{words}” You meet {asker.name}’s gaze and wait. At last, they look away."
                if asker and not story.get("shared") else f"“{words}” You stick to the same story whenever anyone asks.")
    else:
        text = (f"“I’m keeping that to myself.” You brace for another question, but {asker.name} lets it drop."
                if asker and not story.get("shared") else "You keep the other parent’s name to yourself.")
    from .family_plans import consequence
    text += consequence(story, actor, partner, choice, game)
    story.update(answer=choice, reply=text)
    _event(game, [actor], "private_family_question", escape(text), dict(private=True),
           key=f"visit-answer|{key[0]}|{key[2]}")
    return text

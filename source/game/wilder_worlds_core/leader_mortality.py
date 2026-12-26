import random

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group
from .leader_lives import counter
from .life_events import brook_record_life
from .object_graph import Graph
from .services import rank

KEY = "brook_last_life"
MULTIPLE = frozenset(("all_lives", "some_lives"))


SUSTAINED_SHORT = frozenset(
    (
        "bch_death_drown_any1",
        "bch_death_drown_any2",
        "bch_death_murder_cliffdrop1",
        "bch_death_murder_cliffdrop2",
        "bch_death_murder_anyleader1",
        "gen_death_bury_any3",
        "gen_death_ockill_anylead7",
        "gen_death_ockill_anylead8",
        "gen_death_ockill_anylead9",
        "gen_death_murder_leafbareice1",
        "gen_death_drown_multi1",
        "gen_death_sinkhole_any1",
        "gen_death_bury_any1",
        "gen_death_bury_any2",
        "gen_death_bury_multi1",
        "gen_death_bury_multi2",
        "gen_death_cliff_anylead1",
        "gen_death_river_multiriver2",
        "gen_death_fire_anylead1",
        "gen_death_prankgonewrong_any1",
        "mtn_death_bury_multicamp1",
        "pln_death_trainvehicle",
    )
)
SUSTAINED_PATROLS = frozenset(("mtn_hunt_commonbuz_leafbare1",))
WANDERING = frozenset(("gen_death_age_any1", "gen_death_wander_any1"))
UNEXPLAINED_LEADER = frozenset(
    (
        "gen_death_missing_any1",
        "gen_death_border_any1",
        "gen_death_mistery",
        "gen_death_mysterypredator",
        "gen_death_mystery2",
        "gen_death_doubledisappearance_any1",
        "gen_death_lynx2",
        "gen_death_curious_anylead1",
    )
)
SINGLE_TEXT = {
    "gen_death_age_anylead1": "m_c's aging body falters, and {PRONOUN/m_c/subject} {VERB/m_c/fall/falls} still despite the medicine cats' care.",
    "gen_death_age_anylead2": "After growing frailer with age, m_c slips away in {PRONOUN/m_c/poss} nest.",
    "gen_death_age_anylead3": "m_c's body has grown frail with age. One morning, {PRONOUN/m_c/subject} {VERB/m_c/stop/stops} breathing in {PRONOUN/m_c/poss} nest.",
    "gen_death_age_anylead4": "Weakened by age, m_c collapses in the midst of camp.",
    "gen_death_age_anylead6": "After a difficult night, the elderly m_c is found motionless in the leader's den.",
    "gen_death_age_anylead7": "m_c's frail body gives out after a long decline with age.",
    "gen_death_age_any5": "Both frail with age, m_c and r_c are found lying together after a long, difficult night.",
    "gen_death_rogue_anylead2": "A rogue brutally attacks m_c, leaving {PRONOUN/m_c/object} motionless.",
    "gen_death_dog_anylead2": "m_c is mauled by dogs and lies motionless after the attack.",
    **{
        f"gen_death_{illness}_multilead2": f"m_c is overcome by {illness}, despite the medicine cats' efforts."
        for illness in ("greencough", "whitecough", "yellowcough")
    },
}


def clock(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock)


def death_tags(event):
    tags = list(event.tags)
    return (
        tags
        if event.event_id in SUSTAINED_SHORT
        else [tag for tag in tags if tag not in MULTIPLE]
    )


def patrol_tags(patrol, tags):
    if getattr(patrol.patrol_event, "patrol_id", None) in SUSTAINED_PATROLS:
        return tags
    return set(tags) - MULTIPLE


def plausible_wandering(cat):
    if cat is None or cat.dead or cat.moons < 180:
        return False
    age = str(getattr(cat.age, "value", cat.age))
    if rank(cat) != "elder" and age != "senior":
        return False
    conditions = set(getattr(cat, "permanent_condition", {}))
    scars = set(getattr(getattr(cat, "pelt", None), "scars", ()))
    poor_vision = bool(
        conditions & {"blind", "one bad eye", "failing eyesight"}
        or scars & {"BOTHBLIND", "LEFTBLIND", "RIGHTBLIND"}
    )

    return poor_vision and "constantly dizzy" in conditions


def allowed(event, cat, other=None):
    if event.event_id == "gen_death_wander_any1_murder":
        return False
    if event.event_id in WANDERING:
        return plausible_wandering(cat)
    targets = [
        c
        for c, info in ((cat, event.m_c), (other, event.r_c))
        if c is not None and info and info.get("dies")
    ]
    return not (
        event.event_id in UNEXPLAINED_LEADER
        and any(rank(c) == "leader" for c in targets)
    )


def execute(event, game, native, *args, **kwargs):
    if not allowed(event, event.main_cat, event.random_cat):
        return None
    original = event.text_template
    if event.event_id in WANDERING:
        event.text_template = (
            "Poor vision and spells of dizziness leave m_c disoriented beyond camp. "
            "{PRONOUN/m_c/subject/CAP} {VERB/m_c/lose/loses} the way home and "
            "{VERB/m_c/succumb/succumbs} to exposure before a patrol finds {PRONOUN/m_c/object}."
        )
    elif any(
        cat is not None and rank(cat) == "leader"
        for cat in (event.main_cat, event.random_cat)
    ):
        event.text_template = SINGLE_TEXT.get(event.event_id, original)
    event.text = event.text_template
    try:
        return native(*args, **kwargs)
    finally:
        event.text_template = original


def future(event, native):
    original = event.future_event
    if (
        "murder" not in event.sub_type
        or not event.m_c.get("dies")
        or event.main_cat is None
        or event.main_cat.dead
        or not isinstance(original, list)
    ):
        return native()

    event.future_event = [
        row for row in original if row.get("involved_cats", {}).get("mur_c") != "m_c"
    ]
    try:
        return native()
    finally:
        event.future_event = original


def survived_attack(event, game):
    victim, attacker = event.main_cat, event.random_cat
    row = getattr(event, "_ww_life_changes", {}).get(victim.ID)
    if (
        row is None
        or row.get("attempt_saved")
        or attacker is None
        or victim.dead
        or not row["leader"]
        or row["after"] is None
        or row["before"] <= row["after"]
    ):
        return
    if attacker.history.beginning is None:
        attacker.history.beginning = {}
    attacker.history.beginning.setdefault("ww_surviving_leader_attacks", []).append(
        dict(
            victim_id=str(victim.ID),
            event=event.event_id,
            moon=game.clan.age,
            tick=clock(game).tick,
            lives_lost=row["before"] - row["after"],
        )
    )
    row["attempt_saved"] = True


def remaining_casualties(outcome, patrol, cats):
    previous = getattr(patrol, "_ww_survived_patrol_attack", None)
    if previous is None or previous[0] is not outcome:
        return cats
    del patrol._ww_survived_patrol_attack
    return [cat for cat in cats if cat.ID != previous[1]]


def patrol_murder(outcome, patrol, attacker, victim, game, native_history):

    lives = counter(victim, game)
    before = lives.remaining
    lives.remaining = max(0, before - 1)
    victim.die()
    after = counter(victim, game).remaining
    if victim.dead:
        native_history(victim, patrol, murderer=attacker)
        rows = (getattr(attacker.history, "murder", None) or {}).get("is_murderer", [])
        if rows and str(rows[-1].get("victim")) == str(victim.ID):
            rows[-1]["leader_victim"] = True
        return f"{attacker.name} has murdered {victim.name}."
    # A patrol can name the same victim in both its murder and death lists.
    # The leader has already faced this attack, even if a protection saved them.
    if outcome is not None:
        patrol._ww_survived_patrol_attack = (outcome, victim.ID)
    lost = max(0, before - after)
    if lost:
        victim.history.add_death(
            "m_c lost a life in an attack by r_c.", other_cat=attacker
        )
        if attacker.history.beginning is None:
            attacker.history.beginning = {}
        attacker.history.beginning.setdefault("ww_surviving_leader_attacks", []).append(
            dict(
                victim_id=str(victim.ID),
                event=str(patrol.patrol_event.patrol_id),
                moon=game.clan.age,
                tick=clock(game).tick,
                lives_lost=lost,
            )
        )
        return f"{victim.name} survives the attack by {attacker.name}, losing one life."
    return f"{victim.name} survives the attack by {attacker.name}."


def lived_context(cat, game):
    rows = []
    for row in (cat.history.beginning or {}).get("brook_life_events", ()):
        if (
            not isinstance(row, dict)
            or type(row.get("moon")) is not int
            or row["moon"] > game.clan.age
        ):
            continue
        actor = next(
            (p for p in row.get("participants", ()) if str(p.get("id")) == str(cat.ID)),
            None,
        )
        kind = str(row.get("kind", "")).lower()
        if (
            actor is not None
            and actor.get("dead") is not True
            and not any(
                w in kind for w in ("afterlife", "spirit", "leadership_reflection")
            )
        ):
            rows.append(row)
    violent = any(
        any(
            word in str(row.get("text", "")).lower()
            for word in ("ambush", "murder", "battle", "attack")
        )
        for row in rows
    )
    bereaved = any(
        "death" in str(row.get("kind", "")).lower()
        or "vigil" in str(row.get("kind", "")).lower()
        for row in rows
    )
    return (
        "violent memories"
        if violent
        else "bereavement"
        if bereaved
        else "ordinary reflection"
    )


def react(cat, game, *, rng=random):
    if (
        cat.dead
        or cat.faded
        or rank(cat) != "leader"
        or current_group(cat, game.clan) is None
        or (cat.history.beginning or {}).get("brook_prophecy_pending_lives")
    ):
        return False
    lives = counter(cat, game)
    if lives.authority() is None or lives.remaining != 1:
        return False
    now = clock(game)
    previous = (cat.history.beginning or {}).get(KEY, {})
    first = not previous
    if previous and (
        now.tick < previous.get("last_tick", -100) + 12
        or now.week != 0
        or previous.get("checked_moon") == now.moon
    ):
        return False
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    graph = Graph()
    graph.object(cat.history)
    graph.object(cat.personality)
    graph.visit(game.cur_events_list)
    state, native_state, flag = (
        rng.getstate(),
        random.getstate(),
        switch_get_value(Switch.saved_clan),
    )
    try:
        if cat.history.beginning is None:
            cat.history.beginning = {}
        row = cat.history.beginning.setdefault(KEY, {})
        row["checked_moon"] = now.moon
        switch_set_value(Switch.saved_clan, False)
        if not first and rng.random() >= 0.18:
            return False
        trait = str(cat.personality.trait).lower()
        mc = cat is game.clan.your_cat
        if trait in ("nervous", "cowardly", "insecure", "careful"):
            response = "vigilant"
            reflection = "With only one life left, you pause at every unfamiliar sound. You catch yourself checking the camp entrance again before settling down; an ordinary patrol no longer feels quite ordinary."
            behavior = f"{cat.name} pauses at unfamiliar sounds and checks the camp entrance again before settling down."
            shifts = dict(stability=-1)
        elif trait in ("bloodthirsty", "bold", "arrogant", "ambitious"):
            response = "irritable"
            reflection = "There is only one life left. You snap at a harmless interruption, then fall silent: beneath the anger is a fear you cannot order away. You hesitate over your patrol plans longer than you want anyone to notice."
            behavior = f"{cat.name} snaps at a harmless interruption, then falls quiet and spends longer than usual considering the patrol arrangements."
            shifts = dict(stability=-1, aggression=1)
        else:
            response = "reflective"
            reflection = "You have only one life left. You listen a little longer to the cats around you, wondering which decisions will outlast you. There are still cats to care for, even while the thought of death sits close beside you."
            behavior = f"{cat.name} listens to the cats nearby a little longer than usual, unusually thoughtful before returning to the day’s duties."
            shifts = dict(stability=-1, sociability=1)
        context = lived_context(cat, game)
        text = reflection if mc else behavior
        if context == "violent memories":
            text += (
                " Memories of earlier violence make you reconsider the risks before sending any patrol out."
                if mc
                else f" Earlier violence weighs on {cat.name} while they consider the risks of each patrol."
            )
        elif context == "bereavement":
            text += (
                " You think of cats whose vigils you have kept and linger beside a familiar nest."
                if mc
                else f" Remembering cats the Clan has lost, {cat.name} lingers beside a familiar nest."
            )
        changes = {}
        for name, amount in shifts.items():
            before = getattr(cat.personality, name)
            setattr(cat.personality, name, before + amount)
            changes[name] = getattr(cat.personality, name) - before
        row.update(
            last_tick=now.tick,
            trait_at_event=trait,
            resulting_trait=str(cat.personality.trait),
            response=response,
            history_response=context,
            facet_changes=changes,
            text=text,
        )

        brook_record_life(
            [cat],
            now.moon,
            game.clan.name,
            "leadership_reflection",
            text,
            dict(response=response, facet_changes=changes, ww_tick=now.tick),
        )
        if current_group(cat, game.clan) == current_group(
            game.clan.your_cat, game.clan
        ):
            from scripts.event_class import Single_Event

            game.cur_events_list.append(Single_Event(text, ["misc"], [cat.ID]))
        return True
    except BaseException:
        graph.restore()
        rng.setstate(state)
        random.setstate(native_state)
        switch_set_value(Switch.saved_clan, flag)
        raise


def after_turn(game):
    from scripts.cat.cats import Cat

    for cat in list(Cat.all_cats.values()):
        react(cat, game)

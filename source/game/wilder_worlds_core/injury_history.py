import re


def new_group(event, role):

    match = re.fullmatch(r"n_c:([0-9]+)", role) if isinstance(role, str) else None
    if match is None:
        return ()
    index = int(match.group(1))
    return tuple(event.new_cats[index]) if index < len(event.new_cats) else ()


PEER = "fst_injury_broken_anyapprentice2"
PEER_DEATH = (
    "m_c died from {PRONOUN/m_c/poss} wounds after falling from a tall tree "
    "and breaking {PRONOUN/m_c/poss} back."
)
BLUNT_DEATHS = {
    "broken bone": "m_c died from complications of a broken bone sustained after falling from a tall tree.",
    "broken back": PEER_DEATH,
    "head damage": "m_c died from head injuries sustained after falling from a tall tree.",
    "broken jaw": "m_c died from complications of a broken jaw sustained after falling from a tall tree.",
}
HOT_DEATHS = {
    "multi_injury_multikitsunstroke1": (
        "m_c died after {PRONOUN/m_c/subject} snuck out of camp and got sunstroke.",
        "m_c died from {condition} after sneaking out of camp in the midday heat.",
    ),
    "dst_injury_o_c_n_sunstroke_anymultistatus2": (
        "m_c died to sunstroke after o_c_n refused {PRONOUN/m_c/object} water.",
        "m_c died from {condition} after o_c_n refused {PRONOUN/m_c/object} water for the journey home.",
    ),
    "dst_injury_war_clawwound_anymultitraitmultistatus1": (
        "m_c died from sunstroke after raiding in unfamiliar ground.",
        "m_c died from {condition} after raiding unfamiliar territory in the heat.",
    ),
}
HOT = frozenset(("heat stroke", "heat exhaustion", "dehydrated"))
GRIEF_SHOCK = frozenset(
    (
        "gen_death_war_mentorapp",
        "gen_death_war_littermates",
        "gen_death_war_siblings",
        "gen_death_war_childparent",
        "gen_death_war_parentchild",
        "gen_death_war_mates1",
    )
)


def _fields(event, block, condition):
    scar, death = block.get("scar"), block.get("death")
    if event.event_id == PEER and death == PEER_DEATH and condition in BLUNT_DEATHS:
        death = BLUNT_DEATHS[condition]
    source = HOT_DEATHS.get(event.event_id)
    if source and death == source[0] and condition in HOT:
        death = source[1].replace(
            "{condition}", "dehydration" if condition == "dehydrated" else condition
        )
    if (
        event.event_id == "dst_injury_seeinghorrors_anymultiage1"
        and death == "m_c was cursed to die from prophecy."
    ):
        death = None
    if (
        condition == "shock"
        and event.event_id in GRIEF_SHOCK
        and death
        and death.startswith("m_c could not recover from the shock of ")
    ):
        death = None
    if event.event_id == "gen_injury_war_battleinjury_ocnfriend":
        scar = (
            scar.replace("{PRONOUN/r_c/poss}", "{PRONOUN/m_c/poss}") if scar else scar
        )
        death = (
            death.replace("{PRONOUN/r_c/poss}", "{PRONOUN/m_c/poss}")
            if death
            else death
        )
    if event.event_id == "gen_misc_hitmanfailedmurder1":
        if (
            scar
            == "r_c was scarred after a rogue targeted {PRONOUN/r_c/object} in a fight."
        ):
            scar = scar.replace("r_c", "m_c")
        if (
            death
            == "r_c died in the wake of a fight with a rogue who seemed to be targeting {PRONOUN/r_c/object}."
        ):
            death = death.replace("r_c", "m_c")
    return scar, death


def record(event, cat, role, condition, adjust, clan):

    if condition and condition not in cat.injuries and condition not in cat.illnesses:
        return
    partner = event.main_cat if role == "r_c" else event.random_cat
    if role == "r_c" and event.event_id == "gen_misc_hitmanfailedmurder1":
        groups = getattr(event, "new_cats", ())
        partner = groups[0][0] if len(groups) == 1 and len(groups[0]) == 1 else None
    if event.event_id in ("gen_injury_catbite_anyotherclanhostileany1", "gen_injury_tornear_anymultistatus2"):
        frame = getattr(event, "_ww_hostile_border", None)
        if frame is not None:
            partner = frame["opponent"]
    if partner is cat:
        partner = None
    scar = death = None
    for block in event.history:
        if role not in block.get("cats", ()):
            continue
        source_scar, source_death = _fields(event, block, condition)
        if not condition:
            if source_scar:
                cat.history.add_scar(
                    adjust(source_scar, event.other_clan_name, clan, partner)
                )
                return
            continue
        if source_scar:
            scar = source_scar
        if source_death:
            death = source_death

    source = HOT_DEATHS.get(event.event_id)
    if (
        role == "r_c"
        and event.event_id == "dst_injury_war_clawwound_anymultitraitmultistatus1"
        and condition in HOT
        and event.history == [dict(cats=["m_c"], death=source[0])]
    ):
        death = source[1].replace(
            "{condition}", "dehydration" if condition == "dehydrated" else condition
        )
    if condition and (scar or death):
        cat.history.add_possible_history(
            condition,
            scar_text=adjust(scar, event.other_clan_name, clan, partner)
            if scar
            else None,
            death_text=adjust(death, event.other_clan_name, clan, partner)
            if death
            else None,
            other_cat=partner,
        )
        if (
            event.event_id == "gen_injury_war_holdbackpunish"
            and role == "m_c" and death and partner is not None
        ):
            cat.history.possible_history[condition]["ww_war_punisher"] = str(partner.ID)


def punishment_text(text):
    return isinstance(text, str) and re.fullmatch(
        r"m_c died from the injuries .+ inflicted as punishment for holding back against the enemy Clan\.",
        text,
    ) is not None


def restore_punishments(owner, current_moon):
    for victim in owner.all_cats.values():
        if not victim.dead or getattr(victim, "faded", False):
            continue
        deaths = victim.history.died_by
        if not deaths or not isinstance(deaths[-1], dict):
            continue
        death = deaths[-1]
        moon = death.get("moon")
        if (
            not punishment_text(death.get("text"))
            or not death.get("involved")
            or type(moon) is not int or not 0 <= moon <= current_moon
            or death.get("brook_leader_life")
        ):
            continue
        actor = owner.all_cats.get(str(death["involved"]))
        if actor is None or actor is victim or getattr(actor, "faded", False):
            continue
        if any(row.get("moon") == moon for row in victim.history.murder.get("is_victim", ())):
            continue
        if any(
            row.get("moon") == moon and str(row.get("victim")) == str(victim.ID)
            for row in actor.history.murder.get("is_murderer", ())
        ):
            continue
        for history, role, field, other in (
            (actor.history, "is_murderer", "victim", victim),
            (victim.history, "is_victim", "murderer", actor),
        ):
            history.murder.setdefault(role, []).append({
                field: other.ID, "moon": moon,
                "revealed": {"to_clan": False, "aware_individuals": [victim.ID]},
            })


def fatal_punishment(victim, cause, owner, moon):
    if not victim.dead or not cause.get("other_cat"):
        return
    actor_id = str(cause["other_cat"])
    if "ww_war_punisher" in cause:
        if cause["ww_war_punisher"] != actor_id:
            return
    elif not punishment_text(cause.get("death_text")):
        return
    actor = owner.all_cats.get(actor_id)
    if actor is None or actor is victim:
        return
    records = (victim.history.murder or {}).get("is_victim", ())
    if any(entry.get("moon") == moon for entry in records):
        return
    from .death_episodes import record_conflict

    actor.history.add_murder(actor.ID, victim)
    actor.history.reveal_murder(victim, actor.ID, aware_individuals=[victim.ID])
    record_conflict(victim)


def acquire(
    event,
    cat,
    role,
    condition,
    potential_scars,
    *,
    native,
    adjust,
    clan,
    illnesses,
    injuries,
):

    existing = condition in cat.injuries or condition in cat.illnesses
    from .outdoor_incidents import _scene

    scene = _scene(event)
    options = (
        dict(allow_additional=False)
        if scene is not None
        and (
            scene.get("mentor_rescue")
            and condition == "shivering"
            or scene.get("suppress_additional")
        )
        else {}
    )
    result = native(
        cat,
        condition,
        potential_scars,
        illnesses=illnesses,
        injuries=injuries,
        **options,
    )
    if not existing:
        record(event, cat, role, condition, adjust, clan)
    return result

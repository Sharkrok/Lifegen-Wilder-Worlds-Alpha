from copy import deepcopy

from .border_patrol_cast import CONTACT, available, neighboring_group
from .clan_relations import FOUNDING_GROUP
from .hearing_jurisdiction import current_group, official
from .services import optional_callback, rank


ADMIT = "ww_admit_border_apprentice"


def eligible(cat, origin, game, owner, away):
    return (
        available(cat, origin, owner, game.clan, away)
        and cat is not game.clan.your_cat
        and cat.ID in game.clan.clan_cats
        and rank(cat) == "apprentice"
        and cat.moons >= 6
    )


def admitting_leader(patrol, game, owner, away):
    world = game.clan
    home = current_group(patrol.patrol_leader, world)
    leader = official(owner, world, home, "leader")
    if home is None or leader is None:
        return None
    on_patrol = leader is patrol.patrol_leader or any(
        cat is leader for cat in getattr(patrol, "patrol_cats", ())
    )
    if available(leader, home, owner, world, None if on_patrol else away):
        return leader
    return None


def border_customs(world, group):
    from .clan_relations import groups

    habits = getattr(groups(world).get(str(group)), "temperament", ())
    if not isinstance(habits, (tuple, list)):
        return "ordinary"
    if any(trait in habits for trait in ("bloodthirsty", "wary", "calculating")):
        return "cautious"
    if any(trait in habits for trait in ("steadfast", "methodical", "decisive")):
        return "formal"
    if any(trait in habits for trait in ("gracious", "mellow", "amiable")):
        return "welcoming"
    return "ordinary"


def appeal(patrol, recruit, game):
    from dialogue.voices import disposition, temperament

    player = game.clan.your_cat
    host = patrol.patrol_leader
    if player is not host and not any(cat is player for cat in getattr(patrol, "patrol_cats", ())):
        return None
    custom = border_customs(game.clan, host.status.group_ID)
    bond = disposition(recruit, player)
    if bond in ("close", "devoted"):
        first = "“Oh, thank StarClan it’s you.” r_c:0 takes a step toward you, then stops at the scent line."
    elif bond in ("hostile", "guarded"):
        first = "r_c:0 spots you and flattens both ears. “Just hear me out. Please.”"
    elif temperament(recruit) == "blunt":
        first = "r_c:0 stands squarely on the o_c_n side of the border. “I’ve made up my mind.”"
    else:
        first = "An apprentice from o_c_n waits just beyond the scent marks. It’s r_c:0."
    if custom == "formal":
        plea = "“Who do I have to ask to join c_n? I’ll say it in front of the whole Clan if I have to.”"
    elif custom == "cautious":
        plea = "“I’ll stay on this side. I only came to ask if there’s a place for me in c_n.”"
    elif custom == "welcoming":
        plea = "“I heard c_n sometimes takes cats in. Would you take me? I’d pull my weight, I promise.”"
    else:
        plea = "“I want to finish my training in c_n. Would you give me a chance?”"
    return f"{first} {plea}"


def choose(patrol, event, origin, game, owner, away, draw):
    candidates = [
        cat
        for cat in owner.all_cats.values()
        if eligible(cat, origin, game, owner, away)
    ]
    if not candidates:
        return {}
    recruit = draw(candidates)
    if hasattr(event, "intro_text"):
        original = getattr(event, "_ww_original_appeal", event.intro_text)
        event._ww_original_appeal = original
        event.intro_text = appeal(patrol, recruit, game) or original
    event._ww_location_actors = {CONTACT: recruit}
    event._ww_recruit_leader = admitting_leader(patrol, game, owner, away)
    return event._ww_location_actors


def check(patrol, origin, game, owner, away):
    event = patrol.patrol_event
    actual = event.chosen_lifegen_cats
    recruit = getattr(event, "_ww_location_actors", {}).get(CONTACT)
    if (
        origin is None
        or len(actual) != 1
        or actual[0] is not recruit
        or not eligible(recruit, origin, game, owner, away)
    ):
        raise ValueError("The apprentice is no longer available at this border.")
    current = admitting_leader(patrol, game, owner, away)
    if event._ww_recruit_leader is not current:
        event._ww_recruit_leader = None
    return actual


def admit(patrol, game, owner):
    world = game.clan
    origin = neighboring_group(patrol, world)
    away = optional_callback(game, "native.camp.away_on_journey")
    (recruit,) = check(patrol, origin, game, owner, away)
    leader = patrol.patrol_event._ww_recruit_leader
    if leader is None or patrol.chosen_lifegen_cats != [recruit, leader]:
        raise ValueError(
            "The receiving Clan has no available leader to accept this apprentice."
        )
    home = current_group(patrol.patrol_leader, world)
    status = deepcopy(vars(recruit.status))
    previous_camp, previous_outside = (
        recruit.in_camp,
        owner.outside_cats.get(recruit.ID),
    )
    mentor_fields = ("mentor", "former_mentor", "patrol_with_mentor")
    training = {name: deepcopy(getattr(recruit, name)) for name in mentor_fields}
    mentors = [
        (cat, cat.apprentice.copy(), cat.former_apprentices.copy())
        for cat in owner.all_cats.values()
        if cat.ID == recruit.mentor or current_group(cat, world) == home
    ]
    try:
        recruit.status.add_to_group(home, age=recruit.age)
        if current_group(recruit, world) != home or rank(recruit) != "apprentice":
            raise ValueError(
                "The original apprentice could not join the receiving Clan."
            )
        recruit.in_camp = True
        if home == FOUNDING_GROUP:
            owner.outside_cats.pop(recruit.ID, None)
        else:
            owner.outside_cats[recruit.ID] = recruit
        recruit.update_mentor()
        if (
            recruit.mentor is not None
            and current_group(owner.all_cats.get(recruit.mentor), world) != home
        ):
            raise ValueError(
                "The apprentice still has a mentor from their former Clan."
            )
    except BaseException:
        vars(recruit.status).clear()
        vars(recruit.status).update(status)
        recruit.in_camp = previous_camp
        if previous_outside is None:
            owner.outside_cats.pop(recruit.ID, None)
        else:
            owner.outside_cats[recruit.ID] = previous_outside
        for name, value in training.items():
            setattr(recruit, name, value)
        for cat, apprentices, former in mentors:
            cat.apprentice[:] = apprentices
            cat.former_apprentices[:] = former
        raise
    return recruit

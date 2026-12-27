from copy import deepcopy

from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.services import history_beginning, rank
from . import intrigue_state as state, mentorship

KEY = "brook_stolen_origin"


def origin(cat):
    info = (cat.history.beginning or {}).get(KEY)
    if info is None:
        return None
    mentorship.require(
        isinstance(info, dict)
        and all(
            isinstance(info.get(key), str) and info[key]
            for key in ("origin_group", "captor_group", "origin_name", "captor_name")
        )
        and info["origin_group"] != info["captor_group"]
        and type(info.get("theft_moon")) is int
        and info["theft_moon"] >= 0
        and type(info.get("age_at_theft")) is int
        and 0 <= info["age_at_theft"] < 6
        and isinstance(info.get("attempts"), list)
        and type(info.get("recovered")) is bool,
        "The saved abduction history needs review",
    )
    return info


def background(cat, viewer=None):
    info = origin(cat)
    if info is None:
        return None
    from .envoys import hidden
    if hidden(info) and getattr(viewer, "ID", None) not in info["abductor_ids"]:
        return f"The story told in the nursery when {cat.name} arrived was, “{info['cover']}”"
    text = (
        f"{cat.name} was stolen from {info['origin_name']} at {info['age_at_theft']} moons old "
        f"and taken to {info['captor_name']} to be raised there. The move was an abduction."
    )
    if info.get("recovered"):
        text += f" {cat.name} returned to {info['origin_name']} in Moon {info['recovered_moon']}."
    elif info.get("refused_moon") is not None:
        text += f" When {info['origin_name']} later reached them, {cat.name} chose to remain in {info['captor_name']}."
    return text


def mark(cat, first, second, abductors, owner, game, *, cover=None):
    info = origin(cat)
    if info is not None:
        return info
    mentorship.require(
        first != second
        and {first, second} <= groups(game.clan).keys()
        and owner.all_cats.get(cat.ID) is cat
        and member(cat, first)
        and not cat.faded
        and 0 <= cat.moons < 6
        and rank(cat) in ("kitten", "newborn"),
        "Only an existing kit in the target Clan can be abducted",
    )
    info = dict(
        schema=1,
        origin_group=first,
        captor_group=second,
        origin_name=state.label(game, first),
        captor_name=state.label(game, second),
        age_at_theft=cat.moons,
        theft_moon=game.clan.age,
        abductor_ids=[cat.ID for cat in abductors],
        attempts=[],
        recovered=False,
    )
    history_beginning(cat)[KEY] = info
    if cover:
        info['cover'] = cover
        info['missing_name'] = str(cat.name)
        return info
    state.emit(
        owner,
        game,
        [cat, *abductors],
        "kit_abducted",
        background(cat),
        dict(info, clan_group=second, opponent_group=first, public=True),
    )
    return info


def bonds(cat, owner, group):
    scores = []
    for other in owner.all_cats_list:
        if other is cat or not member(other, group) or other.faded:
            continue
        rel = cat.relationships.get(other.ID)
        if rel is not None:
            scores.append(
                sum(
                    max(0, getattr(rel, field))
                    for field in ("like", "trust", "comfort")
                )
                / 3
            )
    closest = sorted(scores, reverse=True)[:3]
    return sum(closest) / len(closest) if closest else 0


def offer(cat, owner, game):
    info = origin(cat)
    if (
        info is None
        or info["recovered"]
        or cat.faded
        or not member(cat, info["captor_group"])
        or not {info["origin_group"], info["captor_group"]} <= groups(game.clan).keys()
    ):
        return None
    mentorship.require(
        info["theft_moon"] <= game.clan.age, "The abduction date is in the future"
    )
    old, new = (
        bonds(cat, owner, info[key]) for key in ("origin_group", "captor_group")
    )
    elapsed = game.clan.age - info["theft_moon"]
    grew_up = cat.moons >= 6 and elapsed >= max(1, 6 - info["age_at_theft"])
    return dict(
        cat_id=cat.ID,
        origin_group=info["origin_group"],
        captor_group=info["captor_group"],
        can_refuse=bool(grew_up or new >= 50 and new > old),
        origin_bond=old,
        new_home_bond=new,
        elapsed=elapsed,
    )


def move(cat, destination, owner, game):

    from scripts.cat.enums import CatRank
    from wilder_worlds_core.neighbor_population import mentors

    old = current_group(cat, game.clan)
    mentorship.require(
        old is not None and destination in groups(game.clan) and old != destination,
        "The recovery destination changed",
    )
    role = cat.status.rank
    if str(role) in ("leader", "deputy"):
        if cat is game.clan.leader:
            game.clan.leader = None
        if cat is game.clan.deputy:
            game.clan.deputy = None
        role = CatRank.WARRIOR
    previous = owner.all_cats.get(cat.mentor)
    if previous is not None and cat.ID in previous.apprentice:
        previous.apprentice.remove(cat.ID)
        if cat.ID not in previous.former_apprentices:
            previous.former_apprentices.append(cat.ID)
    if cat.mentor is not None and cat.mentor not in cat.former_mentor:
        cat.former_mentor.append(cat.mentor)
    cat.mentor = None
    cat.status.add_to_group(destination, age=cat.age)
    if cat.status.rank != role:
        cat.rank_change(role)
    mentorship.require(
        member(cat, destination) and cat.status.rank == role,
        "The recovered cat could not enter the receiving Clan",
    )
    game.clan.add_cat(cat)
    if destination == "1":
        owner.outside_cats.pop(cat.ID, None)
    else:
        owner.outside_cats[cat.ID] = cat
    mentors(owner, old)
    mentors(owner, destination)
    if cat is game.clan.your_cat:
        game.last_list_forProfile = None
        pile = getattr(game.clan, "freshkill_pile", None)
        if pile is not None:
            pile.update_total_amount()
            pile.amount_food_needed()


def recover(
    cat, owner, game, rng, *, attempt, rescuers=(), successful=True, decision=None
):

    view = offer(cat, owner, game)
    if view is None:
        return "ineligible"
    info = origin(cat)
    if any(row.get("token") == attempt for row in info["attempts"]):
        return "already_processed"
    mentorship.require(
        isinstance(attempt, str)
        and bool(attempt)
        and decision in (None, "stay", "return"),
        "Choose a recovery response again",
    )
    if (
        successful
        and view["can_refuse"]
        and cat is game.clan.your_cat
        and decision is None
    ):
        return "choice_required"
    if not successful:
        outcome = "failed"
        text = f"{info['origin_name']} tried to recover {cat.name} from {info['captor_name']}, but could not reach them."
    else:
        if not view["can_refuse"]:
            decision = "return"
        elif decision is None:
            chance = max(
                0.1, min(0.9, 0.5 + (view["new_home_bond"] - view["origin_bond"]) / 150)
            )
            decision = "stay" if rng.random() < chance else "return"
        if decision == "stay":
            info["refused_moon"] = game.clan.age
            outcome = "refused"
            text = (
                f"{cat.name} refuses recovery by {info['origin_name']}, choosing to remain in "
                f"{info['captor_name']}, where they have been raised."
            )
        else:
            move(cat, info["origin_group"], owner, game)
            info.update(recovered=True, recovered_moon=game.clan.age)
            outcome = "returned"
            text = f"{cat.name} returns to {info['origin_name']} after being stolen and raised in {info['captor_name']}."
    row = dict(view, token=attempt, moon=game.clan.age, outcome=outcome)
    info["attempts"].append(row)
    info.pop("pending_recovery", None)
    state.emit(
        owner,
        game,
        [cat, *rescuers],
        "stolen_cat_recovery",
        text,
        dict(
            row,
            clan_group=info["origin_group"],
            opponent_group=info["captor_group"],
            public=True,
        ),
    )
    return outcome

from html import escape
from random import Random

from integration.quarter_moon.apprenticeship import KEY as APPRENTICESHIP_KEY

from .clan_relations import FOUNDING_GROUP, groups
from .hearing_jurisdiction import current_group, member, official, shunned
from .litter_news import clan_members, joined_names
from .services import rank


def snapshot(owner, game, clock):
    world = game.clan
    player = world.your_cat
    resident = current_group(player, world)
    pending = {}
    for cat in owner.all_cats.values():
        group = current_group(cat, world)
        if group is None or group not in (FOUNDING_GROUP, resident):
            continue
        if rank(cat) == "kitten":
            pending[str(cat.ID)] = group
        elif cat is player and cat.status.rank.is_any_apprentice_rank():
            state = beginning(cat).get(APPRENTICESHIP_KEY) or {}
            appointment = state.get("appointment") or {}
            if appointment.get("requested_tick") == clock.tick:
                pending[str(cat.ID)] = group
    return pending


def player_ceremony_context(player, world, owner):
    group = current_group(player, world)
    roster = clan_members(owner.all_cats, group)
    leader = official(owner, world, group, "leader") if group else None
    deputy = official(owner, world, group, "deputy") if group else None
    healers = [
        cat
        for cat in roster
        if cat.status.rank.is_any_medicine_rank() and cat is not player
    ]
    name = (
        str(groups(world)[group].name).removesuffix("Clan")
        if group not in (None, FOUNDING_GROUP)
        else world.displayname
    )
    return (
        name,
        len(roster),
        leader if leader and not shunned(leader, group) else None,
        deputy if deputy and not shunned(deputy, group) else None,
        healers,
    )


def beginning(cat):
    return cat.history.beginning or {}


def same_litter(first, second):
    one = beginning(first).get("ww_litter_news")
    two = beginning(second).get("ww_litter_news")
    if one is not None or two is not None:
        return (
            isinstance(one, dict)
            and isinstance(two, dict)
            and str(second.ID) in one.get("members", ())
            and str(first.ID) in two.get("members", ())
            and one["members"] == two["members"]
        )
    return first.is_littermate(second) and second.is_littermate(first)


def named_parents(cat):
    parents = set(cat.adoptive_parents or ())
    history = beginning(cat)
    litter = history.get("ww_litter_news")
    from .parentage_visibility import KEY, public_blood

    if KEY in history:
        return {str(parent) for parent in parents | set(public_blood(cat)) if parent}
    if "brook_secret_birth" not in history and (
        not isinstance(litter, dict) or litter.get("kind") == "birth"
    ):
        if "brook_cross_parentage" in history:
            cross = history["brook_cross_parentage"]
            if isinstance(cross, dict):
                native = {cat.parent1, cat.parent2}
                mother, father = cross.get("mother_id"), cross.get("father_id")
                if cross.get("known_to_clans") is True:
                    parents.update(native & {mother, father})
                elif isinstance(litter, dict) and mother in litter.get("parents", ()):
                    parents.update(native & {mother})
        elif isinstance(litter, dict):
            parents.update(litter.get("parents", ()))
        else:
            parents.update((cat.parent1, cat.parent2))
    return {str(parent) for parent in parents if parent}


def fond_of(cat, other):
    relationship = cat.relationships.get(other.ID)
    return (
        getattr(relationship, "like", 0) >= 20
        or getattr(relationship, "comfort", 0) >= 20
    )


def event_text(group, owner, game, clock):
    player = game.clan.your_cat
    with_player = any(cat is player for cat in group)
    names = [escape(str(cat.name)) for cat in group if cat is not player]
    subject = joined_names(["You", *names] if with_player else names)
    inside_sentence = joined_names(["you", *names]) if with_player else subject
    possessive = "your" if with_player else "their"
    object_pronoun = "you" if with_player else "them"
    rng = Random(
        f"apprentice-litter:{clock.tick}:" + "|".join(str(cat.ID) for cat in group)
    )
    parents = sorted(set.intersection(*(named_parents(cat) for cat in group)))
    for identifier in parents:
        parent = owner.fetch_cat(identifier)
        if (
            parent is not None
            and parent.dead
            and all(fond_of(cat, parent) for cat in group)
        ):
            name = escape(str(parent.name))
            return rng.choice(
                (
                    f"As the cheers die down, {inside_sentence} take a quiet moment to remember {name}.",
                    f"{subject} sit together for a little longer, remembering {name} as camp settles around {object_pronoun}.",
                )
            )
    if all(getattr(cat.personality, "sociability", 0) >= 11 for cat in group) or all(
        fond_of(cat, other) for cat in group for other in group if cat is not other
    ):
        return rng.choice(
            (
                f"{subject} start talking all at once about what {possessive} first day of training might bring.",
                f"As camp clears, {inside_sentence} crowd together, excitedly trying out {possessive} new names.",
            )
        )
    return rng.choice(
        (
            f"{subject} trade a look as the Clan takes up {possessive} new names.",
            f"When the cheering ends, {inside_sentence} linger together while camp settles back into its routine.",
        )
    )


def waiting_mentor(owner, game, clock, event_factory):
    """Revisit a player ceremony that genuinely had no teacher, including older saves."""
    from integration.quarter_moon.apprenticeship import teachers

    player = game.clan.your_cat
    if not player or rank(player) != "apprentice" or player.dead:
        return
    saved = beginning(player).get(APPRENTICESHIP_KEY)
    row = saved.get("appointment") if isinstance(saved, dict) else None
    if (not isinstance(row, dict) or row.get("role") != "warrior" or row.get("mentor")
            or type(row.get("requested_tick")) is not int or row["requested_tick"] >= clock.tick):
        return
    teacher = owner.all_cats.get(player.mentor)
    if not player.mentor:
        pool = teachers(player, "warrior", owner.all_cats, game=game)
        if not pool:
            return
        player.update_mentor(pool[0].ID)
        teacher = owner.all_cats.get(player.mentor)
    if (not teacher or teacher.dead or player.ID not in teacher.apprentice
            or teacher.status.group_ID != player.status.group_ID):
        return
    row.update(mentor=teacher.ID, assigned_tick=clock.tick)
    game.cur_events_list.append(event_factory(
        f"Your wait is over. {escape(str(teacher.name))} has been chosen to mentor you.",
        ["ceremony"], cats_involved=[player.ID, teacher.ID]))


def after_turn(owner, game, before, clock, event_factory):
    from .event_records import clan_announcement

    waiting_mentor(owner, game, clock, event_factory)
    by_clan = {}
    for identifier, clan in sorted(before.items()):
        cat = owner.all_cats.get(identifier)
        if not member(cat, clan) or not cat.status.rank.is_any_apprentice_rank():
            continue
        groups = by_clan.setdefault(clan, [])
        group = next(
            (
                group
                for group in groups
                if all(same_litter(cat, other) for other in group)
            ),
            None,
        )
        if group is None:
            groups.append([cat])
        else:
            group.append(cat)
    events = game.cur_events_list
    for clan, groups in by_clan.items():
        for group in groups:
            if len(group) < 2:
                continue
            participants = [cat.ID for cat in group]
            index = next(
                (
                    i + 1
                    for i in range(len(events) - 1, -1, -1)
                    if "ceremony" in events[i].types
                    and any(cat in events[i].cats_involved for cat in participants)
                ),
                len(events),
            )
            event = event_factory(event_text(group, owner, game, clock), ["ceremony"], cats_involved=participants)
            events.insert(index, clan_announcement(event, game, clan))

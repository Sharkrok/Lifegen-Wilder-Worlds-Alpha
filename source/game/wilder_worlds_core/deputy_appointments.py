import random

from .clan_relations import FOUNDING_GROUP, groups
from .event_records import clan_announcement
from .hearing_jurisdiction import current_group, member, official
from .leadership_journey import eligible, savepoint, tick
from .services import optional_callback, rank


def holders(owner, group):
    result = [
        cat
        for cat in owner.all_cats.values()
        if member(cat, group) and rank(cat) == "deputy"
    ]
    if len(result) > 1:
        raise ValueError(
            "The Clan has more than one living deputy; its offices need review."
        )
    return result


def qualified(cat, group, game):
    return eligible(cat, group, game) and not cat.status.is_lost(group)


def vacancy(owner, game, group):
    current = holders(owner, group)
    return not current or not qualified(current[0], group, game)


def candidates(owner, game, group):
    permission = optional_callback(game, "native.leadership.ordinary_deputy")
    warriors = [
        cat
        for cat in owner.all_cats.values()
        if rank(cat) == "warrior"
        and qualified(cat, group, game)
        and (permission is None or permission(cat, group=group))
    ]
    from .warrior_code import keeps
    if not keeps(game.clan, 'mentor'):
        return warriors, False
    experienced = [cat for cat in warriors if cat.apprentice or cat.former_apprentices]
    return experienced or warriors, bool(experienced)


def automatic(game, group):
    if current_group(game.clan.your_cat, game.clan) != group:
        return True
    from scripts.clan_package.settings import get_clan_setting

    return bool(get_clan_setting("deputy"))


def consulting(owner, game, group):
    from .warrior_code import keeps
    from .services import history_beginning
    if keeps(game.clan, "moonhigh"):
        return False
    leader = official(owner, game.clan, group, "leader")
    if not leader or not automatic(game, group):
        return False
    now = tick(game)
    notes = history_beginning(leader)
    if "ww_deputy_consultation" in notes:
        return notes["ww_deputy_consultation"] == now
    notes["ww_deputy_consultation"] = now
    if current_group(game.clan.your_cat, game.clan) == group:
        from scripts.event_class import Single_Event
        text = ("Your Clanmates want a say in the choice of deputy. They have a week to speak to you."
                if leader is game.clan.your_cat else
                f"“I’ll hear every cat who wants a say,” {leader.name} promises. The deputy’s place will stay empty for a week.")
        game.cur_events_list.append(Single_Event(text, ["ceremony"], [leader.ID]))
    return True


def appoint(owner, game, group, *, rng=random):

    from scripts.cat.enums import CatRank
    from scripts.event_class import Single_Event
    from .deputy_influence import choose
    from . import leader_family
    from .life_events import brook_record_life

    if (
        group not in groups(game.clan)
        or not vacancy(owner, game, group)
        or not automatic(game, group)
        or consulting(owner, game, group)
    ):
        return False
    pool, mentored = candidates(owner, game, group)
    if not pool:
        return False
    leader = official(owner, game.clan, group, "leader")
    if leader is None and any(
        member(cat, group) and rank(cat) == "leader" for cat in owner.all_cats.values()
    ):
        raise ValueError("The Clan leadership identity needs review.")
    if leader is not None and (
        rank(leader) != "leader" or not qualified(leader, group, game)
    ):
        return False
    incumbents = holders(owner, group)
    with savepoint(owner, game, rng):
        previous_choice = getattr(game, "_ww_deputy_choice", None)
        had_choice = hasattr(game, "_ww_deputy_choice")
        try:
            chosen = choose(pool, game, rng, group=group)
            proof = game._ww_deputy_choice
            current_pool, _ = candidates(owner, game, group)
            if (
                owner.all_cats.get(str(chosen.ID)) is not chosen
                or not any(cat is chosen for cat in pool)
                or not any(cat is chosen for cat in current_pool)
                or not vacancy(owner, game, group)
                or leader is not official(owner, game.clan, group, "leader")
            ):
                raise ValueError("The deputy appointment changed during selection.")
            for old in incumbents:
                old.rank_change(CatRank.WARRIOR, resort=True)
            chosen.rank_change(CatRank.DEPUTY, resort=True)
            if group == FOUNDING_GROUP:
                game.clan.deputy = chosen
            if official(owner, game.clan, group, "deputy") is not chosen:
                raise ValueError("The native deputy appointment did not complete.")
            clan = groups(game.clan)[group]
            name = str(clan.name)
            label = name if name.endswith("Clan") else name + "Clan"
            text = (
                f"{leader.name} appoints {chosen.name} as deputy of {label}."
                if leader is not None
                else f"With no leader to make the announcement, {label} agrees that {chosen.name} will serve as deputy."
            )
            from .warrior_code import keeps
            if not keeps(game.clan, "mentor"):
                mentored = bool(chosen.apprentice or chosen.former_apprentices)
            elif not mentored:
                text += " No available warrior has mentored an apprentice; the Clan must make an exception."
            involved = [chosen, *([leader] if leader is not None else []), *incumbents]
            announcement = Single_Event(
                text, ["ceremony"], [cat.ID for cat in involved]
            )
            leader_family.appointment(
                owner,
                game,
                proof,
                event_factory=Single_Event,
                rng=rng,
                announcement=announcement,
            )
            from .leadership_discussion import record as record_decision

            record_decision(
                owner,
                game,
                leader,
                chosen,
                [cat.ID for cat in pool],
                mentored=mentored,
                selection=proof,
                announcement=announcement,
            )
            brook_record_life(
                involved,
                game.clan.age,
                name,
                "Deputy appointment",
                announcement.text,
                dict(
                    ww_tick=tick(game),
                    clan_group=group,
                    leader_id=leader.ID if leader else None,
                    deputy_id=chosen.ID,
                    mentoring_requirement_met=mentored,
                    candidates=[cat.ID for cat in pool],
                    weights=dict(proof["weights"]),
                ),
                key=f"deputy-appointment|{group}|{chosen.ID}|{tick(game)}",
            )
            if current_group(game.clan.your_cat, game.clan) == group:
                game.cur_events_list.append(clan_announcement(announcement, game, group))
        finally:
            if had_choice:
                game._ww_deputy_choice = previous_choice
            elif hasattr(game, "_ww_deputy_choice"):
                delattr(game, "_ww_deputy_choice")
    return True


def after_turn(game, events, owner):
    for group in groups(game.clan):
        if not vacancy(owner, game, group):
            continue
        if (
            group == FOUNDING_GROUP
            and current_group(game.clan.your_cat, game.clan) == FOUNDING_GROUP
        ):
            events.check_and_promote_deputy()
        else:
            appoint(owner, game, group)
    from .warrior_code import keeps
    if not keeps(game.clan, "moonhigh"):
        for group in groups(game.clan):
            leader = official(owner, game.clan, group, "leader")
            if leader and not vacancy(owner, game, group):
                (leader.history.beginning or {}).pop("ww_deputy_consultation", None)
    from .leadership_discussion import advance

    advance(owner, game)


def manual_context(owner, game):

    world = getattr(game, "clan", None)
    player = getattr(world, "your_cat", None)
    if (
        world is None
        or player is None
        or owner.all_cats.get(str(player.ID)) is not player
    ):
        return None
    group = current_group(player, world)
    if (
        group not in groups(world)
        or official(owner, world, group, "leader") is not player
        or not qualified(player, group, game)
        or not vacancy(owner, game, group)
    ):
        return None
    return group


def manual_candidates(owner, game):
    group = manual_context(owner, game)
    return candidates(owner, game, group)[0] if group is not None else []


def offer_manual(owner, game):
    return bool(manual_candidates(owner, game))


def manual_appoint(owner, game, chosen):

    from scripts.cat.enums import CatRank
    from .role_management import record_manual
    from scripts.event_class import Single_Event
    from .leadership_discussion import record as record_decision
    from .life_events import brook_record_life

    group = manual_context(owner, game)
    pool = manual_candidates(owner, game)
    if group is None or not any(cat is chosen for cat in pool):
        return False
    with savepoint(owner, game, random):
        leader = game.clan.your_cat
        from .leader_family import selection_context

        context = selection_context(game, pool, group, owner=owner)
        for incumbent in holders(owner, group):
            incumbent.rank_change(CatRank.WARRIOR, resort=True)
        previous = rank(chosen)
        if group == FOUNDING_GROUP:
            game.clan.new_deputy(chosen)
        else:
            chosen.rank_change(CatRank.DEPUTY, resort=True)
        if official(owner, game.clan, group, "deputy") is not chosen:
            raise ValueError("The selected deputy appointment did not complete.")
        record_manual(chosen, previous, game)
        text = f"{leader.name} appoints {chosen.name} as deputy."
        announcement = Single_Event(text, ["ceremony"], [leader.ID, chosen.ID])
        decision = record_decision(
            owner,
            game,
            leader,
            chosen,
            [cat.ID for cat in pool],
            mentored=bool(chosen.apprentice or chosen.former_apprentices),
            selection={"family": context},
            announcement=announcement,
        )
        game.cur_events_list.append(clan_announcement(announcement, game, group))
        brook_record_life(
            [leader, chosen],
            game.clan.age,
            groups(game.clan)[group].name,
            "Deputy appointment",
            announcement.text,
            dict(
                ww_tick=tick(game),
                clan_group=group,
                leader_id=leader.ID,
                deputy_id=chosen.ID,
                decision=decision["key"] if decision else None,
                manual=True,
            ),
            key=f"manual-deputy|{group}|{chosen.ID}|{tick(game)}",
        )
    return True


def portrait(cat):

    import pygame

    image = cat.sprite
    if (
        isinstance(image, pygame.Surface)
        and pygame.mask.from_surface(image, threshold=0).count()
    ):
        return image
    cat.pelt.rebuild_sprite = True
    image = cat.sprite
    if (
        isinstance(image, pygame.Surface)
        and pygame.mask.from_surface(image, threshold=0).count()
    ):
        return image
    from scripts.cat.sprites.display_sprites import generate_sprite

    return generate_sprite(cat, disable_sick_sprite=True, always_living=True)

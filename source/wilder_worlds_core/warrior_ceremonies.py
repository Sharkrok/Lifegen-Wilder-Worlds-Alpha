from .clan_relations import FOUNDING_GROUP, groups
from .hearing_jurisdiction import current_group, official, shunned


def residence(cat, game, owner):
    world = game.clan
    group = current_group(cat, world)
    if group is None or group == FOUNDING_GROUP:
        return None
    leader = official(owner, world, group, "leader")
    deputy = official(owner, world, group, "deputy")
    if leader is not None and shunned(leader, group):
        leader = None
    if deputy is not None and shunned(deputy, group):
        deputy = None
    name = str(groups(world)[group].name).removesuffix("Clan")
    return name, leader or deputy


def publish_player(game, cat, ceremony):

    from .warrior_vigils import published

    ceremony = published(ceremony, cat, game)
    if str(cat.status.rank) == "warrior":
        history = (cat.history.beginning or {}).get("brook_warrior_assessment", {})
        attempts = history.get("attempts", ())
        if attempts and attempts[-1].get("passed"):
            text = attempts[-1].get("text")
            for index, event in enumerate(game.cur_events_list):
                if (
                    event.text == text
                    and cat.ID in event.cats_involved
                    and "ceremony" in event.types
                ):
                    assessment = game.cur_events_list.pop(index)
                    game.cur_events_list[:0] = [assessment, ceremony]
                    return
    game.cur_events_list.insert(0, ceremony)

from copy import deepcopy
from functools import wraps

from . import clan_focus, clan_wars, social_news
from .hearing_jurisdiction import current_group, member, official
from .services import history_beginning, optional_callback, rank

EVENT = "gen_misc_any_warleader2"
ORIGINAL = "m_c's relationships with {PRONOUN/m_c/poss} Clanmates are strained, with some questioning {PRONOUN/m_c/poss} decisions and others relying on {PRONOUN/m_c/object} more heavily than ever."
KEY = "ww_leadership_reactions"
PERIOD = 8
ORDERS = {
    "hunting": "make hunting the Clan’s priority",
    "herb_gathering": "make gathering medicinal herbs the Clan’s priority",
    "rest_and_recover": "give the Clan more time to rest and recover",
    "threaten_outsiders": "drive outsiders away from the territory",
    "seek_outsiders": "seek out outsiders",
    "hoarding": "stockpile supplies",
    "sabotage_other_clans": "sabotage {targets}",
    "aid_other_clans": "send aid to {targets}",
    "raid_other_clans": "raid {targets}",
}


def book(leader):
    value = (leader.history.beginning or {}).get(KEY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("records"), list)
    ):
        raise ValueError(
            "The recorded leadership reactions need review. Their original data was preserved."
        )
    seen = set()
    for row in value["records"]:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("source"), dict)
            or row["source"].get("leader") != leader.ID
            or not isinstance(row.get("id"), str)
            or row["id"] != social_news.seal(row["source"])
            or row["id"] in seen
            or not isinstance(row.get("reactions"), list)
            or not isinstance(row.get("text"), str)
            or type(row.get("tick")) is not int
            or row["tick"] < 0
        ):
            raise ValueError(
                "A saved leadership reaction needs review. Its original data was preserved."
            )
        seen.add(row["id"])
    return deepcopy(value)


def label(clan):
    name = str(getattr(clan, "displayname", None) or clan.name)
    return name if name.endswith("Clan") else name + "Clan"


def present_people(owner, game, group):
    provider = optional_callback(game, "native.camp.physical-presence")
    physical = provider() if provider is not None else None
    away = optional_callback(game, "native.camp.away_on_journey")
    return [
        cat
        for cat in owner.all_cats.values()
        if member(cat, group)
        and cat.moons >= 6
        and cat.in_camp
        and not cat.status.is_lost(group)
        and not cat.status.is_exiled(group)
        and not cat.status.is_shunned(group)
        and (physical(cat) if physical is not None else not (away and away(cat)))
    ]


def opinion(cat, leader, order, food):

    code = order["code"]
    sick = bool(cat.illnesses or cat.injuries)
    healer = cat.status.rank.is_any_medicine_rank()
    if code == "rest_and_recover" and (sick or healer):
        return "support", "welcomes making room for recovery"
    if food is not None and food["short"]:
        if code == "hunting":
            return "support", "welcomes extra hunting while the food pile is low"
        if code in ("herb_gathering", "rest_and_recover") and rank(cat) in (
            "warrior",
            "deputy",
        ):
            return "oppose", "wants hunting to take priority while the food pile is low"
    if healer and code == "herb_gathering":
        return "support", "welcomes the extra attention to herb supplies"
    relation = cat.relationships.get(leader.ID)
    if relation is not None:
        if min(relation.trust, relation.respect) <= -20:
            return "oppose", "has little confidence in the leader’s judgment"
        if relation.trust >= 30 and relation.respect >= 20:
            return "support", "trusts the leader to carry out the order"
    return None


def source(event, leader, owner, game):
    if event.event_id != EVENT:
        return None
    if getattr(event, "text_template", None) != ORIGINAL:
        return None
    group = current_group(leader, game.clan)
    player = game.clan.your_cat
    if (
        group is None
        or owner.all_cats.get(leader.ID) is not leader
        or rank(leader) != "leader"
        or official(owner, game.clan, group, "leader") is not leader
        or current_group(player, game.clan) != group
    ):
        return None
    war = clan_wars.active(game.clan, group)
    if war is None:
        return None
    order = clan_focus.read(game, group)
    now = clan_focus.tick(game)
    if (
        order["code"] not in ORDERS
        or order["issuer"] != leader.ID
        or order["office"] != "leader"
        or type(order["changed"]) is not int
        or not 0 < now - order["changed"] <= PERIOD
    ):
        return None
    if order["code"] in clan_focus.TARGETED and not order["targets"]:
        return None
    registered = clan_wars.groups(game.clan)
    if war.opponent not in registered or any(
        target not in registered for target in order["targets"]
    ):
        return None
    decision = {
        key: deepcopy(order[key])
        for key in ("code", "targets", "changed", "issuer", "office", "revision")
    }
    fact = dict(
        schema=1,
        world=str(game.clan.name),
        group=group,
        leader=leader.ID,
        opponent=war.opponent,
        order=decision,
    )

    identifier = social_news.seal(fact)
    if any(row["id"] == identifier for row in book(leader)["records"]):
        return None
    people = present_people(owner, game, group)
    if player not in people:
        return None
    from .leader_counsel_facts import food as current_food

    food = current_food(owner, game)
    reactions = []
    for cat in sorted(people, key=lambda cat: cat.ID):
        if cat is leader or cat is player:
            continue
        stance = opinion(cat, leader, order, food)
        if stance is not None:
            reactions.append(
                dict(cat=cat.ID, name=str(cat.name), stance=stance[0], reason=stance[1])
            )
    support = [row for row in reactions if row["stance"] == "support"][:2]
    oppose = [row for row in reactions if row["stance"] == "oppose"][:2]
    if not support or not oppose:
        return None
    from .litter_news import joined_names

    targets = joined_names([label(registered[key]) for key in order["targets"]])
    order_text = ORDERS[order["code"]].format(targets=targets)
    text = (
        "During the war with "
        + label(registered[war.opponent])
        + ", Clanmates discuss "
        + str(leader.name)
        + "’s recent order to "
        + order_text
        + ". "
    )
    for row in [*support, *oppose]:
        text += row["name"] + " " + row["reason"] + ". "
    return dict(
        id=identifier,
        source=fact,
        tick=now,
        reactions=[*support, *oppose],
        text=text.rstrip(),
    )


def allowed(event, leader, owner, game):
    return event.event_id != EVENT or source(event, leader, owner, game) is not None


def install_selector(module, owner, game):
    if getattr(module, "_ww_leadership_reactions", False):
        return
    native = module.filter_events

    @wraps(native)
    def filter_events(possible_events, main_cat, *args, **kwargs):
        possible = [
            event for event in possible_events if allowed(event, main_cat, owner, game)
        ]
        return native(possible, main_cat, *args, **kwargs)

    module.filter_events = filter_events
    module._ww_leadership_reactions = True


def install_event(cls, owner, game):
    if cls.__dict__.get("_ww_leadership_reactions", False):
        return
    native = cls.execute_event

    @wraps(native)
    def execute(event, *args, **kwargs):
        if event.event_id != EVENT:
            return native(event, *args, **kwargs)
        row = source(event, event.main_cat, owner, game)
        if row is None:
            return None
        from .leadership_journey import savepoint, change
        import random

        original = event.text, event.text_template, event.relationships
        leader = event.main_cat
        before = len(game.cur_events_list)
        try:
            with savepoint(owner, game, random):
                event.text = event.text_template = row["text"]
                event.relationships = []
                result = native(event, *args, **kwargs)
                if len(game.cur_events_list) == before:
                    return result
                for reaction in row["reactions"]:
                    cat = owner.all_cats[reaction["cat"]]
                    amount = 2 if reaction["stance"] == "support" else -2
                    reaction["changes"] = change(
                        cat,
                        leader,
                        (("trust", amount), ("respect", 1 if amount > 0 else -1)),
                        row["text"],
                    )
                value = book(leader)
                value["records"].append(deepcopy(row))
                history_beginning(leader)[KEY] = value
                notice = game.cur_events_list[before]
                notice.cats_involved = list(
                    dict.fromkeys([leader.ID, *(r["cat"] for r in row["reactions"])])
                )
                notice.types = list(dict.fromkeys([*notice.types, "relation"]))
                notice._ww_event_unknown_fields = {
                    **getattr(notice, "_ww_event_unknown_fields", {}),
                    "ww_leadership_reaction": deepcopy(row),
                }
                return result
        finally:
            event.text, event.text_template, event.relationships = original

    cls.execute_event = execute
    cls._ww_leadership_reactions = True

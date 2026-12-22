from copy import deepcopy
from contextlib import contextmanager

from wilder_worlds_core import clan_relations, clan_wars
from wilder_worlds_core.hearing_jurisdiction import member, official
from wilder_worlds_core.object_graph import Graph
from .mentorship import require


def clans(game):
    result = clan_relations.groups(game.clan)
    require(
        len(result) == 1 + len(game.clan.all_other_clans),
        "The vengeance Clan identities need review",
    )
    return result


def home_group(state):
    group = state.get("home_group")
    require(
        isinstance(group, str) and bool(group), "The vengeance home Clan needs review"
    )
    return group


def home(state, game):
    result = clans(game).get(home_group(state))
    require(result is not None, "The vengeance home Clan is unavailable")
    return result


def name(state, game):
    return str(home(state, game).name)


def group(clan, game):
    result = clan_wars.target_group(game.clan, clan)
    require(result is not None, "The vengeance destination Clan changed")
    return result


def destinations(state, game):
    home(state, game)
    return [clan for key, clan in clans(game).items() if key != home_group(state)]


def matches(state, identifier, game):
    return [
        clan for clan in destinations(state, game) if group(clan, game) == identifier
    ]


def local(cat, state):
    return member(cat, home_group(state))


def officer(state, owner, game, rank="leader"):
    home(state, game)
    return official(owner, game.clan, home_group(state), rank)


def offices(state, owner, game):
    return officer(state, owner, game), officer(state, owner, game, "deputy")


def stamp(state, owner, game):
    return (
        *offices(state, owner, game),
        home(state, game),
        tuple(sorted(c.ID for c in owner.all_cats.values() if local(c, state))),
    )


def diplomacy(state, game):
    return tuple(
        (
            group(clan, game),
            str(clan.name),
            clan_relations.score(game.clan, home_group(state), group(clan, game)),
        )
        for clan in destinations(state, game)
    )


def publisher(state, game, record=None):
    from .vengeance_direct import emit

    def publish(cats, moon, location, kind, text, details=None, **kwargs):
        details = dict(details or {})
        identifier = details.pop("event_group", home_group(state))
        require(identifier in clans(game), "The vengeance event Clan changed")
        details["home_group"] = identifier
        location = str(clans(game)[identifier].name)
        if record is not None:
            return record(cats, moon, location, kind, text, details, **kwargs)
        return emit(game, cats, moon, location, kind, text, details, **kwargs)

    return publish


def join(cat, identifier, owner, game):
    require(identifier in clans(game), "The receiving Clan is unavailable")
    if not member(cat, identifier):
        cat.status.add_to_group(identifier, age=cat.age)
    game.clan.add_cat(cat)
    if identifier == "1":
        game.clan.add_to_clan(cat)
        owner.outside_cats.pop(cat.ID, None)
    else:
        owner.outside_cats[cat.ID] = cat
    if cat is game.clan.your_cat:
        pile = getattr(game.clan, "freshkill_pile", None)
        if pile is not None:
            pile.update_total_amount()
            pile.amount_food_needed()


def deputy(cat, identifier, game):
    from scripts.cat.enums import CatRank

    if identifier == "1":
        game.clan.new_deputy(cat)
    else:
        cat.rank_change(CatRank.DEPUTY)


def clear_offices(state, game):
    if home_group(state) == "1":
        game.clan.leader = None
        game.clan.deputy = None
        game.clan.leader_lives = 0


def seize(state, leader, second, owner, game, *, participants=()):

    from scripts.cat.enums import CatRank
    from wilder_worlds_core.leader_lives import counter, KEY as LIFE_KEY
    from .vengeance_succession import story_history

    identifier = home_group(state)
    for cat in dict.fromkeys([leader.ID, second.ID, *participants]):
        actor = owner.all_cats.get(cat)
        if actor is not None and not actor.dead:
            join(actor, identifier, owner, game)
            if actor not in (leader, second):
                actor.rank_change(CatRank.WARRIOR)
    with story_history(leader):
        if identifier != "1":
            previous = counter(leader, game).record()
            ledger = (
                deepcopy(previous)
                if previous is not None
                else dict(schema=1, groups={})
            )
            ledger["groups"][identifier] = 1
            beginning = deepcopy(leader.history.beginning)
            beginning[LIFE_KEY] = ledger
            leader.history.beginning = beginning
        leader.rank_change(CatRank.LEADER)
        if identifier == "1":
            game.clan.leader = leader
            game.clan.leader_predecessors += 1
        counter(leader, game).remaining = 1
        leader.history.lead_ceremony = f"{leader.name} seized leadership by force. No ancestral ceremony has granted additional lives."
    deputy(second, identifier, game)


def liberation_successor(state, survivors, game, incumbent=None):
    group = home_group(state)
    if (
        local(incumbent, state)
        and incumbent.ID not in {state["villain_id"], *state["recruit_ids"]}
        and str(incumbent.status.rank) == "deputy"
    ):
        if group == "1":
            game.clan.leader = None
            game.clan.leader_lives = 0
        return incumbent
    clear_offices(state, game)
    if survivors:
        deputy(survivors[0], group, game)
        return survivors[0]


def herb_bins(state, game):
    from wilder_worlds_core.residence_resources import clan_store_key

    home(state, game)
    supply = game.clan.herb_supply
    identifier = clan_store_key(home_group(state))

    return (
        supply,
        supply._storage_groups.get(identifier, {}),
        supply._collected_groups.get(identifier, {}),
    )


@contextmanager
def diplomatic_savepoint(game):
    graph = clan_graph(game)
    try:
        yield
    except BaseException:
        graph.restore()
        raise


def clan_graph(game):
    graph = Graph()
    for clan in clans(game).values():
        graph.object(clan)
    return graph


def declare(state, adopted, game):

    world = game.clan
    origin = home_group(state)
    home(state, game)
    require(
        adopted in clans(game) and adopted != origin, "The vengeance war Clans changed"
    )
    if clan_wars.at_war_with(world, adopted, origin):
        return True
    if (
        clan_wars.active(world, adopted) is not None
        or clan_wars.active(world, origin) is not None
    ):
        return False
    if "1" in (adopted, origin):
        clan_wars.start_native(
            world, clans(game)[origin if adopted == "1" else adopted]
        )
    else:
        previous = getattr(world, clan_wars.FIELD, dict(moon=world.age, pairs={}))
        clan_wars._review(world, previous)
        proposed = deepcopy(previous)
        proposed["moon"] = world.age
        proposed["pairs"][clan_wars._pair(adopted, origin)] = dict(
            initiator=adopted, started=world.age, duration=0, trend="rel_down"
        )
        setattr(world, clan_wars.FIELD, clan_wars._review(world, proposed))
    return True


def on_site(cat, game):

    from wilder_worlds_core.services import optional_callback

    away = optional_callback(game, "native.camp.away_on_journey")
    return bool(
        cat is not None
        and (cat.status.is_outsider or cat.in_camp)
        and not (away and away(cat))
    )

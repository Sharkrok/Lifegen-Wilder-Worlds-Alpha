from copy import deepcopy
from functools import wraps
from hashlib import sha256
from html import escape
from random import choice, randint, randrange

from .clock import WEEKS_PER_MOON

CAT_KEY = "ww_weekly_narrative"
CLAN_KEY = "ww_weekly_player_flavor"
WORLD_KEY = "ww_weekly_narrative_world"


def validated(value, identifier=None):
    keys = {"schema", "cycle"} | ({"cat"} if identifier is not None else set())
    if (
        not isinstance(value, dict)
        or set(value) != keys
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or type(value["cycle"]) is not int
        or value["cycle"] < 0
        or identifier is not None
        and value["cat"] != str(identifier)
    ):
        raise ValueError("Invalid weekly narrative receipt")
    return deepcopy(value)


def world_value(value):
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "cycle", "invited"}
        or type(value["invited"]) is not bool
    ):
        raise ValueError("Invalid weekly introduction budget")
    validated({k: value[k] for k in ("schema", "cycle")})
    return deepcopy(value)


def flavor_value(value):
    if isinstance(value, dict) and value.get("schema") == 1:
        return validated(value)
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "cycle", "slots", "week", "rare", "affair", "shown"}
        or type(value["schema"]) is not int
        or value["schema"] != 2
        or type(value["cycle"]) is not int
        or value["cycle"] < 0
        or type(value["week"]) is not int
        or not 0 <= value["week"] <= WEEKS_PER_MOON
        or type(value["rare"]) is not bool
        or type(value["affair"]) is not bool
    ):
        raise ValueError("Invalid weekly player flavor schedule")
    slots = value["slots"]
    if (
        not isinstance(slots, list)
        or len(slots) != WEEKS_PER_MOON
        or any(type(count) is not int or not 0 <= count <= 2 for count in slots)
        or sum(slots) > 5
        or (2 in slots and sorted(slots) != [1, 1, 1, 2])
    ):
        raise ValueError("Invalid weekly player flavor slots")
    shown = value["shown"]
    if (
        not isinstance(shown, list)
        or len(shown) > sum(slots[: value["week"]])
        or any(
            not isinstance(digest, str)
            or len(digest) != 64
            or any(ch not in "0123456789abcdef" for ch in digest)
            for digest in shown
        )
        or len(set(shown)) != len(shown)
    ):
        raise ValueError("Invalid weekly player flavor history")
    return deepcopy(value)


def restore(owner, data, *, cat=False):
    key = CAT_KEY if cat else CLAN_KEY
    value = None
    if key in data:
        value = validated(data[key], owner.ID) if cat else flavor_value(data[key])
    setattr(owner, "_" + key, value)
    if not cat:
        setattr(
            owner,
            "_" + WORLD_KEY,
            world_value(data[WORLD_KEY]) if WORLD_KEY in data else None,
        )


def save(owner, data, *, cat=False):
    key = CAT_KEY if cat else CLAN_KEY
    value = getattr(owner, "_" + key, None)
    if value is not None:
        data[key] = validated(value, owner.ID) if cat else flavor_value(value)
    if not cat:
        value = getattr(owner, "_" + WORLD_KEY, None)
        if value is not None:
            data[WORLD_KEY] = world_value(value)
    return data


def week_for(identifier, cycle):
    return (
        int.from_bytes(
            sha256((str(cycle) + ":" + str(identifier)).encode()).digest()[:4], "big"
        )
        % 4
        + 1
    )


def _due(owner, key, cycle, week, identifier):
    value = getattr(owner, "_" + key, None)
    if value is not None:
        value = validated(value, owner.ID if key == CAT_KEY else None)
        if value["cycle"] > cycle:
            raise ValueError("Narrative receipt is ahead of the Clan clock")
        if value["cycle"] == cycle:
            return False
    return week == 4 or week_for(identifier, cycle) == week


def _mark(owner, key, cycle):
    value = {"schema": 1, "cycle": cycle}
    if key == CAT_KEY:
        value["cat"] = str(owner.ID)
    setattr(owner, "_" + key, value)


def new_flavor_schedule(cycle):
    count = randint(0, 5)
    start = randrange(WEEKS_PER_MOON)
    slots = [0] * WEEKS_PER_MOON
    for offset in (0, 2, 1, 3, 0)[:count]:
        slots[(start + offset) % WEEKS_PER_MOON] += 1
    return dict(
        schema=2,
        cycle=cycle,
        slots=slots,
        week=0,
        rare=randint(1, 20) == 1,
        affair=randint(1, 20) == 1,
        shown=[],
    )


def nursery_scene(events, game):

    from scripts.cat.cats import Cat
    from wilder_worlds_core.affectionate_gifts import public_parents

    player = game.clan.your_cat
    if not player.in_camp or not player.status.alive_in_your_cat_group:
        return False
    visible = public_parents(player)
    parents = []
    known_ids = dict.fromkeys(
        (player.parent1, player.parent2, *(player.adoptive_parents or ()))
    )
    for identifier in known_ids:
        if identifier not in visible:
            continue
        cat = Cat.all_cats.get(identifier)
        if (
            cat is not None
            and cat is not player
            and not cat.dead
            and not cat.faded
            and cat.in_camp
            and cat.status.group_ID == player.status.group_ID
        ):
            parents.append(cat)
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is not None and "beneath-silverpelt" in runtime.selected:
        from expansions.beneath_silverpelt.availability import away

        if away(player, Cat, game):
            return False
        parents = [cat for cat in parents if not away(cat, Cat, game)]
    if getattr(player.status, "is_outsider", False):
        from wilder_worlds_core.nursery_stories import OUTSIDE as stories
        if player.status.group_ID is None:
            from wilder_worlds_core.refuge_move import outside_together

            parents = [cat for cat in parents if outside_together(player, cat)]
    else:
        stories = events.kit_events.get("kit_events", {})
    parents = parents[:2]
    if not parents:
        return False
    parent_count = "one_parent" if len(parents) == 1 else "two_parents"
    templates = stories.get(
        f"moon_{player.moons}_{parent_count}"
    )
    if not templates:
        return False
    roles = {f"parent{index}": cat for index, cat in enumerate(parents, 1)}
    from wilder_worlds_core.nursery_stories import encounter

    story, roles, memory, warm = encounter(player, roles, choice(templates))
    text = events.process_text(
        story,
        {
            role: (escape(str(cat.name)), choice(cat.pronouns))
            for role, cat in roles.items()
        },
    )
    event = events.Single_Event(text, "alert", cat_dict={"m_c": player, **roles})
    if roles:
        from scripts.events_module.consequences import change_relationship_values
        from wilder_worlds_core.object_graph import Graph

        participants = [player, *roles.values()]
        graph = Graph()
        for cat in participants:
            graph.shallow(cat.relationships)
            for other in participants:
                graph.object(cat.relationships.get(other.ID))
        try:
            gain = 1 if warm else 0
            for parent in roles.values():
                change_relationship_values(
                    [parent], [player], comfort=gain, trust=gain, log=memory, participants=participants
                )
                change_relationship_values(
                    [player], [parent], like=gain, comfort=gain, log=memory, participants=participants
                )
        except Exception:
            graph.restore()
            raise
    game.cur_events_list.insert(0, event)
    return True


def advance_player_flavor(game, events, cycle, week):
    from wilder_worlds_core.early_training import training_age

    clan = game.clan
    key = "_" + CLAN_KEY
    plan = getattr(clan, key, None)
    if plan is not None:
        plan = flavor_value(plan)
        if plan["cycle"] > cycle:
            raise ValueError("Narrative receipt is ahead of the Clan clock")

        if plan["cycle"] == cycle and (plan["schema"] == 1 or plan["week"] >= week):
            return
    if plan is None or plan["cycle"] != cycle:
        plan = new_flavor_schedule(cycle)
    attempts = plan["slots"][week - 1]
    player = clan.your_cat
    if attempts and player.moons >= 1:
        if (
            not player.dead
            and not training_age(player)
            and not any(plan["slots"][: week - 1])
            and events.generate_kit_events()
        ):
            attempts -= 1
        if attempts:
            events._ww_narrative_handlers["generate_lifegen_events"](
                attempts, rare=plan["rare"], affair=plan["affair"], shown=plan["shown"]
            )
    plan["week"] = week
    setattr(clan, key, plan)


def install(events, game):
    if hasattr(events, "_ww_narrative_handlers"):
        return
    originals = {
        name: getattr(events, name)
        for name in ("one_moon_cat", "one_moon_outside_cat", "generate_lifegen_events")
    }
    events._ww_narrative_handlers = originals
    for name in ("one_moon_cat", "one_moon_outside_cat"):
        original = originals[name]

        @wraps(original)
        def cat_turn(cat, *args, _name=name, **kwargs):
            original = events._ww_narrative_handlers[_name]
            if not getattr(game, "_ww_weekly_turn_processing", False) or cat.dead:
                return original(cat, *args, **kwargs)
            cycle, week = game._ww_narrative_cycle, game._ww_narrative_week
            if not _due(cat, CAT_KEY, cycle, week, cat.ID):
                return
            result = original(cat, *args, **kwargs)
            _mark(cat, CAT_KEY, cycle)
            return result

        setattr(events, name, cat_turn)
    flavor = originals["generate_lifegen_events"]

    @wraps(flavor)
    def deferred_flavor():
        if getattr(game, "_ww_weekly_turn_processing", False):
            return
        return flavor()

    events.generate_lifegen_events = deferred_flavor
    invitation = events.invite_new_cats

    @wraps(invitation)
    def invite(cat, *args, **kwargs):
        if not getattr(game, "_ww_weekly_turn_processing", False):
            return invitation(cat, *args, **kwargs)
        budget = getattr(game.clan, "_" + WORLD_KEY)
        if budget["invited"]:
            return
        result = invitation(cat, *args, **kwargs)
        if getattr(events, "new_cat_invited", False):
            budget["invited"] = True
        return result

    events.invite_new_cats = invite
    events._ww_narrative_clear = events.Relation_Events.clear_trigger_dict

    def clear():
        if not getattr(game, "_ww_weekly_turn_processing", False):
            return events._ww_narrative_clear()

    events.Relation_Events.clear_trigger_dict = clear


def prepare(game, events, before, following):
    game._ww_narrative_cycle = before.moon
    game._ww_narrative_week = following.week or 4
    old = getattr(game.clan, "_" + WORLD_KEY, None)
    if old is not None:
        old = world_value(old)
        if old["cycle"] > before.moon:
            raise ValueError("Introduction budget is ahead of the Clan clock")
    if old is None or old["cycle"] != before.moon:
        setattr(
            game.clan, "_" + WORLD_KEY, dict(schema=1, cycle=before.moon, invited=False)
        )
        events.new_cat_invited = False
        events._ww_narrative_clear()


def advance(game, events, actors, before, following):
    if following.week != 0:
        from scripts.cat.cats import Cat

        Cat.begin_moon_cache()
        others = [cat for cat in actors if cat.status.is_other_clancat]
        for cat in list(actors):
            if cat.dead or cat.faded:
                continue
            if cat.status.alive_in_player_clan or cat.status.alive_in_your_cat_group:
                events.one_moon_cat(cat)
            elif not cat.status.group or cat.status.is_other_clancat:
                events.one_moon_outside_cat(cat, others)

        events._ww_flush_weekly_grief()
    advance_player_flavor(game, events, before.moon, following.week or WEEKS_PER_MOON)
    from scripts.cat.cats import Cat
    from wilder_worlds_core.path_reflection import player_thought

    player_thought(game, Cat)

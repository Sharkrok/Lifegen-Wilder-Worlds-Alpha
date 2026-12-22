from copy import deepcopy
from functools import wraps
from hashlib import sha256
from html import escape
import random

from .services import optional_callback
from . import df_foreign_encounter as foreign

RESOURCE = "events/lifegen_events/moon_events/living/general_no_kit.json"
MARKER = "_ww_named_df_actor"
HISSING = "_ww_df_hissing"
ORIGINAL = {
    "df85": "d5046f2316ba212236e7f69689bf8be62fd9d71eaa82e0c0432912ab3edea2c7",
    "df87": "3ff7782e16547c134f2da81d95db1d922cbb6435773e057686293a16e4b9f915",
    "df88": "141a781dec748f70df41a381f8248165823e9602271d5cc9b2e3e686a24d0dd0",
}
COMPANIONS = {"df80", "df90"}
TEXT = {
    "df85": "You find r_c:0 hissing at r_c:1 beneath the Dark Forest's twisted branches. Their fierce hatred of r_c:1 is plain in every word. At your arrival, r_c:1 bolts into the shadows and r_c:0 chases after them.",
    "df87": "Within the Dark Forest, you nearly collide with r_c:0, who's running in panic. They stop short, panting heavily. They glance at you with wild fear in their eyes, then dart off into the obscurity of the forest.",
    "df88": "In the Dark Forest, r_c:1 lashes out at r_c:0. Their fierce hatred of r_c:0 has spilled into a vicious attack. Both cats halt at your appearance, watching each other warily.",
}
EFFECTS = {
    "df85": ({"trust": -3, "comfort": -3}, {"like": -1}),
    "df87": ({"trust": -4, "comfort": -4}, {"like": -1}),
    "df88": ({"like": -3, "trust": -5, "comfort": -5}, {"like": -2}),
}


def marked(block):
    return block.get(MARKER) is True


def eligible(cat, owner):
    if cat is None or owner.all_cats.get(str(cat.ID)) is not cat or cat.faded:
        return False
    if (cat.history.beginning or {}).get("brook_soul_lost"):
        return False
    return str(cat.status.group) == "dark_forest" if cat.dead else cat.joined_df is True


def rank_block(block):
    result = dict(block)

    result["rank"] = [rank for rank in block.get("rank", []) if rank != "df_trainee"]
    return result


def reviewed(path, rows):
    if str(path).replace("\\", "/") != RESOURCE or not isinstance(rows, dict):
        return rows
    result = rows
    from .df_meetings import ORIGINAL as companion_original

    for key, digest in {**ORIGINAL, **companion_original}.items():
        row = rows.get(key)
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("event"), str)
            or sha256(row["event"].encode()).hexdigest() != digest
        ):
            continue
        if result is rows:
            result = dict(rows)
        row = deepcopy(row)
        row["_ww_df_scene"] = key
        if key not in COMPANIONS:
            row["event"] = TEXT[key]
        row["cats"]["r_c:0"][MARKER] = True
        if key == "df88":
            row["cats"]["r_c:0"][foreign.MARKER] = True
        if key not in {"df87", *COMPANIONS}:
            row["cats"]["r_c:1"] = {MARKER: True}
            source, target = ("r_c:0", "r_c:1") if key == "df85" else ("r_c:1", "r_c:0")
            row["relationships"].append(
                dict(
                    cats_from=[source], cats_to=[target], relationship=["max_like_-80"]
                )
            )
        if key == "df85":
            row["cats"]["r_c:0"][HISSING] = True
        result[key] = row
    return result


def least_favored(hisser, observer, owner, game):

    from .df_meetings import present

    candidates = []
    for identifier, relation in hisser.relationships.items():
        target = owner.all_cats.get(identifier)
        if (
            target is hisser
            or target is observer
            or not present(target, owner, game)
            or relation.like > -80
        ):
            continue
        candidates.append((relation.like, target))
    lowest = min((opinion for opinion, _ in candidates), default=None)
    return [target for opinion, target in candidates if opinion == lowest]


def select_cast(blocks, pools, native, owner, game, *, rng=random):

    if not blocks.get("r_c:0", {}).get(HISSING):
        return native(pools)
    observer = game.clan.your_cat
    hissers = list(pools.get("r_c:0", ()))
    rng.shuffle(hissers)
    targets = pools.get("r_c:1", ())
    for hisser in hissers:
        if hisser is observer:
            continue
        least = [
            cat
            for cat in least_favored(hisser, observer, owner, game)
            if any(cat is candidate for candidate in targets)
        ]
        if not least:
            continue
        chosen = native(dict(pools, **{"r_c:0": [hisser], "r_c:1": least}))
        if chosen.get("r_c:0") is hisser and any(
            chosen.get("r_c:1") is cat for cat in least
        ):
            return chosen
    return {}


def payload(key, row, cast):
    if row.get("_ww_df_scene") != key or key not in {*TEXT, *COMPANIONS}:
        return None
    roles = (
        ("y_c", "r_c:0") if key in {"df87", *COMPANIONS} else ("y_c", "r_c:0", "r_c:1")
    )
    if any(cast.get(role) is None for role in roles):
        return {"key": key}
    return dict(key=key, actors=[str(cast[role].ID) for role in roles])


def publish(value, owner, game, *, chosen=None, rng=None):

    if value is None:
        return True
    if (
        not isinstance(value, dict)
        or value.get("key") not in {*TEXT, *COMPANIONS}
        or not isinstance(value.get("actors"), list)
        or len(value["actors"])
        != (2 if value.get("key") in {"df87", *COMPANIONS} else 3)
        or len(set(value["actors"])) != len(value["actors"])
    ):
        return False
    actors = [owner.all_cats.get(identifier) for identifier in value["actors"]]
    observer, victim = actors[:2]
    if observer is not game.clan.your_cat or not all(
        eligible(cat, owner) for cat in actors
    ):
        return False
    if value["key"] == "df88":
        if (
            chosen is None
            or not foreign.eligible(observer, victim, game)
            or foreign.recorded(observer, victim, actors[2], game)
        ):
            return False
    away = optional_callback(game, "native.camp.away_on_journey")
    if away is not None and any(away(cat) for cat in actors):
        return False
    if value["key"] in COMPANIONS:
        if chosen is None:
            return False
        from . import df_meetings

        source = value["key"]
        token = f"df-meeting|{game.clan.name}|{df_meetings.clock(game).tick}|{source}|{observer.ID}|{victim.ID}"
        if any(
            row.get("key") == token
            for row in (observer.history.beginning or {}).get("brook_life_events", ())
        ):
            return False
        result = df_meetings.apply(observer, victim, game, source, rng or random)
        chosen[0] = result["text"]
        value["companion_result"] = result
        return True
    if value["key"] == "df87":
        if chosen is None:
            return False
        from . import df_pursuit

        fresh, pursuer = df_pursuit.choose(
            observer, victim, owner, game, eligible, rng or random
        )
        if not fresh:
            return False
        if pursuer is None:
            return True
        chosen[0] += " " + df_pursuit.line(pursuer, victim)
        if pursuer.ID not in chosen[2]:
            chosen[2].append(pursuer.ID)
    else:
        pursuer = actors[2]
    if value["key"] == "df85":
        pursuer, victim = actors[1:]
        if not any(
            victim is cat for cat in least_favored(pursuer, observer, owner, game)
        ):
            return False
    hostile = pursuer.relationships.get(victim.ID)
    if hostile is None or value["key"] != "df87" and hostile.like > -80:
        return False
    if value["key"] == "df88":
        chosen[0] = foreign.narration(observer, victim, pursuer, game)

    relationships = (victim.create_one_relationship(pursuer), hostile)
    verb = "attacked" if value["key"] == "df88" else "chased"
    log = f"{escape(str(pursuer.name))} {verb} {escape(str(victim.name))} in the Dark Forest."
    for relation, changes in zip(relationships, EFFECTS[value["key"]], strict=True):
        relation.link_relationship()
        for field, amount in changes.items():
            setattr(
                relation, field, max(-100, min(100, getattr(relation, field) + amount))
            )
        relation.log.append(log)
    return True


def publish_chosen(chosen, owner, game, event_factory, shown=None, *, rng=None):

    from .object_graph import Graph

    if (
        not isinstance(chosen, list)
        or len(chosen) not in (10, 11, 12)
        or chosen[9] is None
        or len(chosen) == 12
        and chosen[11] is not None
        or chosen[3] is not None
        or chosen[4]
        or chosen[7] is not None
        or chosen[8] is not None
    ):
        raise ValueError("The named Dark Forest publication boundary changed")
    rng = rng or random

    cats = [cat for cat in owner.all_cats.values() if eligible(cat, owner)]
    graph = Graph()
    graph.visit(chosen)
    graph.visit(shown)
    graph.visit(game.cur_events_list)
    for cat in cats:
        graph.object(cat)
        graph.object(cat.history)
        for relation in cat.relationships.values():
            graph.object(relation)
    state = rng.getstate()
    try:
        if not publish(chosen[9], owner, game, chosen=chosen, rng=rng):
            graph.restore()
            rng.setstate(state)
            return False
        event = event_factory(chosen[0], "alert", chosen[2])
        if chosen[9]["key"] in COMPANIONS:
            from . import df_meetings

            first, second = [owner.all_cats[key] for key in chosen[9]["actors"]]
            df_meetings.record_story(
                first, second, game, chosen[9]["key"], chosen[9]["companion_result"]
            )
        else:
            from .df_meetings import remember

            remember([owner.all_cats[key] for key in chosen[2]], game, chosen[9]["key"])
        if chosen[9]["key"] == "df88":
            observer, victim, attacker = [
                owner.all_cats[key] for key in chosen[9]["actors"]
            ]
            foreign.remember(observer, victim, attacker, game)
            if isinstance(getattr(event, "cat_dict", None), dict):
                event.cat_dict.update(
                    {"y_c": observer, "r_c:0": victim, "r_c:1": attacker}
                )
        game.cur_events_list.insert(0, event)
        if shown is not None:
            shown.append(chosen[6])
    except BaseException:
        graph.restore()
        rng.setstate(state)
        raise
    return True


def install(events):
    if getattr(events, "_ww_named_df_flavor", False):
        return
    original = events.load_lang_resource

    @wraps(original)
    def load(path, *args, **kwargs):
        return reviewed(path, original(path, *args, **kwargs))

    events.load_lang_resource = load
    events._ww_named_df_flavor = True


def install_selector(module):
    if getattr(module, "_ww_named_df_selector", False):
        return
    native = module.__filter_group

    @wraps(native)
    def group(block, cat, your_cat):

        if marked(block):
            return eligible(cat, module.Cat) and (
                not block.get(foreign.MARKER)
                or foreign.eligible(your_cat, cat, module.game)
            )
        return native(block, cat, your_cat)

    module.__filter_group = group
    module._ww_named_df_selector = True

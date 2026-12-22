from copy import deepcopy
from html import escape
from . import clan_wars, war_injury_actors
from .rescue_recognition import (
    ENEMY_NAME,
    brook_rescue_pairs,
    enemy_scene,
    patrol_roles,
    short_roles,
)
from .rescue_rewards import apply, available, resentment_text

FIELD = "ww_rescue"


def _enemy_pool(actor, other_clan, owner, game):
    group = war_injury_actors.opponent(actor, other_clan, game)
    return war_injury_actors.candidates(actor, group, "warrior", owner, game)


def enemy_available(event, actor, other_clan, owner, game):
    return enemy_scene(event) is None or bool(
        _enemy_pool(actor, other_clan, owner, game)
    )


def prepare_short(event, other_clan, owner, game, choose):
    text = enemy_scene(event)
    if text is None:
        return event.text_template, None
    pool = _enemy_pool(event.main_cat, other_clan, owner, game)
    return (text, choose(pool)) if pool else (None, None)


def attach_short(event, published, enemy):
    if enemy is not None:
        published.text = published.text.replace(ENEMY_NAME, escape(str(enemy.name)))
        published.cats_involved.append(enemy.ID)
        published._ww_rescue_pairs = [(event.main_cat.ID, enemy.ID)]
        return
    roles = short_roles(event)
    if roles is None:
        return
    cast = {"m_c": event.main_cat, "r_c": event.random_cat}
    if event.new_cats and event.new_cats[0]:
        cast["n_c:0"] = event.new_cats[0][0]
    first, second = (cast.get(role) for role in roles)
    published._ww_rescue_pairs = (
        [(first.ID, second.ID)]
        if first is not None
        and second is not None
        and first.ID in published.cats_involved
        and second.ID in published.cats_involved
        else []
    )


def bind_patrol_outcome(patrol, outcome):
    roles = patrol_roles(patrol.patrol_event.patrol_id, outcome.text)
    if roles is None:
        return
    cast = {
        "p_l": patrol.patrol_leader,
        "r_c": patrol.random_cat,
        "s_c": outcome.stat_cat,
    }
    if patrol.patrol_apprentices:
        cast["app1"] = patrol.patrol_apprentices[0]
    if patrol.new_cats and patrol.new_cats[0]:
        cast["n_c:0"] = patrol.new_cats[0][0]
    pairs = []
    for hero, victim in roles:
        rescued = cast.get(victim)
        if not available(rescued):
            continue
        rescuers = patrol.patrol_cats if hero == "patrol" else (cast.get(hero),)
        pairs.extend(
            (rescuer.ID, rescued.ID)
            for rescuer in rescuers
            if rescuer is not rescued and available(rescuer)
        )
    patrol._ww_patrol_rescue_pairs = pairs


def pairs(text, ids, roles, owner):
    from html.parser import HTMLParser

    class Plain(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.parts = []

        def handle_data(self, data):
            self.parts.append(data)

    parser = Plain()
    parser.feed(str(text))
    parser.close()
    text = "".join(parser.parts)
    mapping = {
        str(role): owner.all_cats[str(key)]
        for role, key in roles.items()
        if str(key) in owner.all_cats
    }
    mapping.update(
        {
            "brook_observed_" + str(key): owner.all_cats[str(key)]
            for key in ids
            if str(key) in owner.all_cats
        }
    )
    return brook_rescue_pairs(text, mapping)


def notify(result, game, *, after=None):
    if not result.get("applied") or not result.get("text"):
        return
    from scripts.event_class import Single_Event

    participants = [identifier for pair in result["pairs"] for identifier in pair]
    participants.extend(
        reaction["observer"]
        for outcome in result["outcomes"]
        for reaction in outcome["enemy_resentment"]
    )
    event = Single_Event(
        result["text"], ["relation"], list(dict.fromkeys(participants))
    )
    event._ww_rescue_seen = True
    if after is None:
        game.cur_events_list.append(event)
    else:
        position = next(
            index for index, cause in enumerate(game.cur_events_list) if cause is after
        )
        game.cur_events_list.insert(position + 1, event)


def finish_patrol(row, state, owner, game):
    from integration.quarter_moon.clock import Calendar

    value = row[FIELD]
    if (
        not isinstance(value, dict)
        or type(value.get("version")) is not int
        or value["version"] != 1
        or value.get("stage") not in ("pending", "done", "cancelled")
    ):
        raise ValueError("Saved rescue publication needs review")
    if value["stage"] != "pending":
        return
    tick = Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick
    if value.get("tick") != tick:
        raise ValueError(
            "Pending rescue reward belongs to another week; preserve the last save"
        )
    if not isinstance(value.get("war"), dict) or value["war"] != game.clan.war:
        raise ValueError("Pending rescue war context changed; preserve the last save")
    if "neighbor_wars" in value and value["neighbor_wars"] != getattr(
        game.clan, clan_wars.FIELD, None
    ):
        raise ValueError("Pending rescue war context changed; preserve the last save")
    if (
        value.get("uid") != row["uid"]
        or not isinstance(value.get("pairs"), list)
        or not isinstance(value.get("groups"), dict)
    ):
        raise ValueError("Pending rescue identity needs review")
    selected = []
    for ids in value["pairs"]:
        if (
            not isinstance(ids, list)
            or len(ids) != 2
            or any(not isinstance(key, str) for key in ids)
        ):
            raise ValueError("Pending rescue participants need review")
        selected.append(tuple(owner.all_cats.get(key) for key in ids))
    if any(
        cat is None
        or cat.dead
        or cat.faded
        or str(cat.status.group_ID) != value["groups"].get(cat.ID)
        for pair in selected
        for cat in pair
    ):
        value.update(stage="cancelled", reason="participant_context_changed")
        state.dirty = True
        return
    result = apply("patrol:" + row["uid"], selected, owner, game,
                   witnesses=value.get("witnesses", ()))
    value.update(stage="done", result=deepcopy(result))
    state.dirty = True
    if result.get("applied") and result["text"]:
        row["text"] += "\n\n" + result["text"]
    notify(result, game)


def completed_patrol(game, patrol, path, uid):
    if path == "decline" or uid is None:
        return
    from scripts.cat.cats import Cat

    state = getattr(game.clan, "_ww_journal", None)
    if state is None or uid not in state.records:
        return
    row = state.records[uid]
    from integration.quarter_moon.clock import Calendar

    context = (
        id(game.clan),
        Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)).tick,
        id(patrol.patrol_event),
        path,
    )
    occurrence = getattr(patrol, "_ww_rescue_occurrence", None)
    if occurrence is not None:
        if occurrence["context"] != context:
            raise ValueError("The rescue occurrence belongs to another patrol context")
        original = state.records.get(occurrence["uid"])
        if original is None:
            raise ValueError("The original rescue occurrence record is missing")
        finish_patrol(original, state, Cat, game)
        if uid != occurrence["uid"]:
            row[FIELD] = dict(version=1, stage="done", alias_uid=occurrence["uid"])
            state.dirty = True
        return
    if FIELD not in row:
        bound = getattr(patrol, "_ww_patrol_rescue_pairs", None)
        found = (
            pairs(row["text"], row["cats"], row.get("roles", {}), Cat)
            if bound is None
            else [
                (Cat.all_cats.get(first), Cat.all_cats.get(second))
                for first, second in bound
            ]
        )
        found = [
            (first, second)
            for first, second in found
            if available(first) and available(second)
        ]
        if not found:
            return
        from integration.quarter_moon.clock import Calendar

        row[FIELD] = dict(
            version=1,
            stage="pending",
            uid=uid,
            tick=Calendar.load(
                game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
            ).tick,
            pairs=[[a.ID, b.ID] for a, b in found],
            witnesses=[c.ID for c in patrol.patrol_cats if available(c)],
            groups={c.ID: str(c.status.group_ID) for pair in found for c in pair},
            war=deepcopy(game.clan.war),
            neighbor_wars=deepcopy(getattr(game.clan, clan_wars.FIELD, None)),
        )
        state.dirty = True
    patrol._ww_rescue_occurrence = dict(context=context, uid=uid)
    finish_patrol(row, state, Cat, game)


def patrol_details(game, uid, result):
    state = getattr(game.clan, "_ww_journal", None)
    if state is None or uid is None:
        return result
    saved = state.records.get(uid, {}).get(FIELD, {})
    if "alias_uid" in saved:
        saved = state.records.get(saved["alias_uid"], {}).get(FIELD, {})
    receipt = saved.get("result", {})
    if not receipt.get("outcomes"):
        return result

    from scripts.cat.cats import Cat

    narrative, effects, details, art = result
    details = dict(details) if isinstance(details, dict) else {}

    def add(cat, note):
        text = escape(note)
        details[cat] = details[cat] + "<br><br>" + text if cat in details else text

    for outcome in receipt["outcomes"]:
        rescuer = Cat.all_cats[outcome["rescuer"]]
        rescued = Cat.all_cats[outcome["rescued"]]
        add(rescuer, outcome.get("bond_text", receipt["text"]))
        add(rescued, outcome.get("bond_text", receipt["text"]))
        for reaction in outcome["enemy_resentment"]:
            observer = Cat.all_cats[reaction["observer"]]
            add(observer, resentment_text(observer, rescuer))
    if "Relationships changed." not in effects:
        effects = (effects + " Relationships changed.").strip()
    return narrative, effects, details, art


def flush_pending(game):
    from scripts.cat.cats import Cat

    state = getattr(getattr(game, "clan", None), "_ww_journal", None)
    if state is None or state.error:
        return
    for row in list(state.records.values()):
        if FIELD in row:
            finish_patrol(row, state, Cat, game)


def after_turn(game):
    if not getattr(game, "_ww_weekly_turn_processing", False):
        raise ValueError("Rescue feed processing requires the weekly scheduler")
    from scripts.cat.cats import Cat
    from integration.core_features import journal

    journal.capture(game)
    state = getattr(game.clan, "_ww_journal", None)
    if state is None or state.error:
        return
    events = tuple(game.cur_events_list)
    rows = journal.event_rows(events, Cat.all_cats, game.clan, state)
    for event, row in zip(events, rows):
        if not getattr(event, "_ww_rescue_fresh", False) or getattr(
            event, "_ww_rescue_seen", False
        ):
            continue
        explicit = getattr(event, "_ww_rescue_pairs", None)
        found = (
            pairs(row["text"], row["cats"], row.get("roles", {}), Cat)
            if explicit is None
            else [
                (Cat.all_cats.get(first), Cat.all_cats.get(second))
                for first, second in explicit
            ]
        )
        surviving = [
            (first, second)
            for first, second in found
            if available(first) and available(second)
        ]
        if surviving:
            witnesses = [key for role, key in (row.get("roles") or {}).items()
                         if role in ("m_c", "r_c") or role.startswith("n_c:")]
            notify(apply("feed:" + row["uid"], surviving, Cat, game,
                         witnesses=witnesses), game, after=event)
        event._ww_rescue_seen = True

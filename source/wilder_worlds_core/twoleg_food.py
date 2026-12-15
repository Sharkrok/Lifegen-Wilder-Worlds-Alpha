from copy import deepcopy
from functools import wraps
from html import escape
import random
from types import SimpleNamespace

from .hearing_jurisdiction import current_group, member
from .sneaking import history, present

EVENT = "multi_misc_any_scandalous1"
KEY = "ww_twoleg_food_witnesses"
EVENT_KEY = "ww_twoleg_food_receipt"


def tick(game):
    from integration.quarter_moon.clock import Calendar

    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def ledger(cat):
    beginning = history(cat)
    if beginning is None:
        return None
    value = beginning.get(KEY, dict(schema=1, encounters={}))
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("encounters"), dict)
    ):
        return None
    for key, row in value["encounters"].items():
        if (
            not isinstance(row, dict)
            or row.get("id") != key
            or row.get("status") not in ("pending", "kept", "reported")
            or any(
                not isinstance(row.get(field), str)
                for field in ("actor", "witness", "group", "text")
            )
            or type(row.get("tick")) is not int
            or row["tick"] < 0
        ):
            return None
    return value


def witnesses(actor, owner, game):
    group = current_group(actor, game.clan)
    return [
        cat
        for cat in owner.all_cats.values()
        if cat is not actor
        and present(cat, owner, game)
        and current_group(cat, game.clan) == group
        and cat.moons >= 6
        and not cat.not_working()
        and ledger(cat) is not None
    ]


def receipt(actor, game):
    return f"twoleg_food|{tick(game)}|{actor.ID}"


def seen(actor, game):
    return any(
        row.get("key") == receipt(actor, game)
        for row in (history(actor) or {}).get("brook_life_events", ())
    )


def pending(game, owner):
    witness = game.clan.your_cat
    if not present(witness, owner, game):
        return None
    value = ledger(witness)
    if value is None:
        return None
    for key, row in sorted(
        value["encounters"].items(), key=lambda pair: (pair[1]["tick"], pair[0])
    ):
        actor = owner.all_cats.get(row["actor"])
        if (
            row["status"] == "pending"
            and row["witness"] == witness.ID
            and row["tick"] <= tick(game)
            and present(actor, owner, game)
            and current_group(witness, game.clan)
            == row["group"]
            == current_group(actor, game.clan)
        ):
            return row, actor
    return None


def _change(first, second, values, text):
    rel = first.relationships.get(second.ID) or first.create_one_relationship(second)
    result = {}
    for field, amount in values:
        old = getattr(rel, field)
        setattr(rel, field, max(-100, min(100, old + amount)))
        result[field] = getattr(rel, field) - old
    rel.log.append(text)
    return result


def _remember(actor, witness, game, row):
    from .life_events import brook_record_life

    cats = [actor] + ([witness] if witness is not None else [])

    for cat in cats:
        existing = next(
            (
                item
                for item in (history(cat) or {}).get("brook_life_events", ())
                if item.get("key") == row["id"]
            ),
            None,
        )
        if existing is not None:
            existing["text"] = row["text"]
            existing["details"] = deepcopy(row)
    brook_record_life(
        cats,
        row["tick"] // 4,
        game.clan.name,
        "Twoleg food encounter",
        row["text"],
        row,
        key=row["id"],
    )


def _resolve(row, actor, witness, owner, game, report):
    row["status"] = "reported" if report else "kept"
    row["decision_tick"] = tick(game)
    actor_name, witness_name = escape(str(actor.name)), escape(str(witness.name))
    opening = f"{witness_name} sees {actor_name} accepting food from a Twoleg"
    if report:
        row["text"] = (
            opening
            + f" and tells the Clan what they saw. Clanmates lose respect and trust in {actor_name}."
        )
        row["changes"] = {
            cat.ID: _change(cat, actor, (("respect", -10), ("trust", -10)), row["text"])
            for cat in owner.all_cats.values()
            if cat is not actor and member(cat, row["group"])
        }
    else:
        row["text"] = (
            opening
            + " but keeps the encounter quiet, strengthening the friendship and trust between the two."
        )
        row["changes"] = {
            f"{first.ID}|{second.ID}": _change(
                first, second, (("like", 8), ("trust", 6)), row["text"]
            )
            for first, second in ((actor, witness), (witness, actor))
        }
    _remember(actor, witness, game, row)
    duty = ""
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "the-warriors-path.duty-assign"
    if report and runtime is not None and capability in runtime.capabilities:
        assign = runtime.get(capability)
        offense = SimpleNamespace(
            event_id="witnessed_twoleg_food",
            text_template="m_c accepted food from a Twoleg.",
            text=row["text"],
        )
        duty = assign(offense, actor, None, game, include_reason=False) or ""
        saved_duty = (actor.history.beginning or {}).get("brook_tick_duty", {})
        authority = owner.all_cats.get(saved_duty.get("authority_id")) if duty else None
        if (
            authority is not None
            and saved_duty.get("source_event_id") == offense.event_id
        ):
            row["duty_authority"] = str(authority.ID)
    return row["text"] + (" " + duty if duty else "")


def _involved(row, actor, witness):
    identifiers = [actor.ID] + ([witness.ID] if witness is not None else [])
    if isinstance(row.get("duty_authority"), str):
        identifiers.append(row["duty_authority"])
    return list(dict.fromkeys(identifiers))


def answer(game, owner, *, clan, witness, identifier, report):
    if (
        type(report) is not bool
        or game.clan is not clan
        or game.clan.your_cat is not witness
    ):
        return False
    current = pending(game, owner)
    if current is None or current[0]["id"] != identifier:
        return False
    row, actor = current
    from .accessory_milestones import atomic

    thought = actor.thought
    old = next(
        (
            entry
            for entry in game.cur_events_list
            if getattr(entry, "_ww_event_unknown_fields", {}).get(EVENT_KEY)
            == identifier
        ),
        None,
    )
    old_text = old.text if old is not None else None
    old_cats = old.cats_involved if old is not None else None
    from .object_graph import Graph
    from .remembrance import replace_short_narrative

    notice_state = Graph()
    if old is not None:
        notice_state.object(old)

    def commit():
        from scripts.event_class import Single_Event

        published = _resolve(row, actor, witness, owner, game, report)
        if old is not None:
            replace_short_narrative(
                old, published, participants=_involved(row, actor, witness)
            )
        else:
            displayed = Single_Event(
                published, ["relation", "misc"], _involved(row, actor, witness)
            )
            displayed._ww_event_unknown_fields = {EVENT_KEY: identifier}
            game.cur_events_list.append(displayed)
        return True

    try:
        atomic(game, list(owner.all_cats.values()), commit)
    except BaseException:
        notice_state.restore()
        actor.thought = thought
        if old is not None:
            old.text = old_text
            old.cats_involved = old_cats
        raise
    return True


def execute(actor, owner, game, *, event=None):
    if not present(actor, owner, game) or history(actor) is None or seen(actor, game):
        return None
    from .accessory_milestones import atomic
    from . import twoleg_food_eligibility as eligibility
    from scripts.event_class import Single_Event

    thought = actor.thought
    had_permit = event is not None and hasattr(event, eligibility.PERMIT)
    permit = getattr(event, eligibility.PERMIT, None)

    def commit():
        if not eligibility.accept(event, actor, game):
            return False
        pool = witnesses(actor, owner, game)
        witness = random.choice(pool) if pool else None
        row = dict(
            id=receipt(actor, game),
            actor=actor.ID,
            witness=witness.ID if witness else None,
            group=current_group(actor, game.clan),
            tick=tick(game),
            status="unwitnessed",
            text=f"{escape(str(actor.name))} accepts food from a Twoleg.",
        )
        if witness is not None:
            row.update(
                status="pending",
                text=f"{escape(str(witness.name))} spots {escape(str(actor.name))} accepting food from a Twoleg. {escape(str(witness.name))} has yet to decide whether to tell the Clan.",
            )
            saved = ledger(witness)
            witness.history.beginning = history(witness) or {}
            witness.history.beginning.setdefault(KEY, deepcopy(saved))["encounters"][
                row["id"]
            ] = row
        _remember(actor, witness, game, row)
        story = row["text"]
        if witness is not None and witness is not game.clan.your_cat:
            edge = witness.relationships.get(actor.ID)
            close = edge is not None and edge.like >= 60
            from .affectionate_gifts import public_parents

            first, second = set(public_parents(actor)), set(public_parents(witness))
            family = witness.ID in first or actor.ID in second or bool(first & second)
            story = _resolve(
                row,
                actor,
                witness,
                owner,
                game,
                random.random() >= (0.95 if family else 0.75 if close else 0.35),
            )
        displayed = Single_Event(
            story, ["relation", "misc"], _involved(row, actor, witness)
        )
        displayed._ww_event_unknown_fields = {EVENT_KEY: row["id"]}
        game.cur_events_list.append(displayed)
        return True

    try:
        atomic(game, list(owner.all_cats.values()), commit)
    except BaseException:
        actor.thought = thought
        if had_permit:
            setattr(event, eligibility.PERMIT, permit)
        elif event is not None and hasattr(event, eligibility.PERMIT):
            delattr(event, eligibility.PERMIT)
        raise


def install(owner, game, cats):
    if owner.__dict__.get("_ww_twoleg_food", False):
        return
    native = owner.execute_event

    @wraps(native)
    def wrapped(self, *args, **kwargs):
        if self.event_id == EVENT:
            return execute(self.main_cat, cats, game, event=self)
        return native(self, *args, **kwargs)

    owner.execute_event = wrapped
    owner._ww_twoleg_food = True

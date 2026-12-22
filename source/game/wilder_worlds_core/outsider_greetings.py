from contextlib import nullcontext
from copy import deepcopy
from functools import wraps
from html import escape
import random

from . import twoleg_food as shared
from .affectionate_gifts import public_parents
from .clan_relations import groups
from .hearing_jurisdiction import current_group, member
from .services import optional_callback
from .sneaking import history, present

EVENTS = {
    "multi_misc_any_scandalous_kittypet2": "kittypet",
    "gen_misc_any_scandalous_loner2": "loner",
    "gen_misc_any_scandalous_rogue2": "rogue",
    "gen_misc_any_scandalous_other_clan1": "clan",
}
KEY = "ww_outside_greeting_witnesses"
EVENT_KEY = "ww_outside_greeting_receipt"


def family(first, second, owner):
    def parents(cat):
        from integration.core_features.family_visibility import (
            public_parents as visible,
        )

        return set(public_parents(cat)) & set(visible(cat))

    a, b = parents(first), parents(second)
    aa = {
        i
        for parent in a
        if (cat := owner.all_cats.get(parent)) is not None
        for i in parents(cat)
    }
    bb = {
        i
        for parent in b
        if (cat := owner.all_cats.get(parent)) is not None
        for i in parents(cat)
    }
    return bool(
        second.ID in a | aa
        or first.ID in b | bb
        or a & b
        or aa & b
        or bb & a
        or aa & bb
    )


def bond_pair(first, second, game):
    if "interwoven-fates" not in getattr(
        getattr(game, "_wilder_worlds_runtime", None), "selected", ()
    ):
        return None
    from expansions.interwoven_fates import (
        cross_clan_records as records,
        courtship_progress,
    )

    try:
        key = records.pair_key(first, second)
        row = records.mapping(first).get(key)
        if row is None or records.mapping(second).get(key) != row:
            return None
        pair = records.find(first, second)
        courtship_progress._pair(pair, first, second, game.clan.age)
        return (
            pair
            if pair["stage"] in ("secret_meetings", "secret_mates", "united")
            else None
        )
    except (ValueError, TypeError, KeyError):
        return None


def secret_pair(first, second, game):
    pair = bond_pair(first, second, game)
    return pair if pair is not None and not pair["revealed"] else None


def reason(first, second, owner, game):
    if family(first, second, owner):
        return "family"
    a, b = first.relationships.get(second.ID), second.relationships.get(first.ID)
    if a is None or b is None:
        return None
    mutual_mates = second.ID in first.mate and first.ID in second.mate
    if min(a.romance, b.romance) >= 20:
        if mutual_mates:
            pair = bond_pair(first, second, game)
            return (
                "secret_romance"
                if pair is not None and not pair["revealed"]
                else "public_partners"
            )
        from scripts.clan_package.settings import get_clan_setting

        if (
            (not first.mate and not second.mate or get_clan_setting("affair"))
            and first.is_dateable(second, _ww_local_outsider=True)
            and second.is_dateable(first, _ww_local_outsider=True)
        ):
            if (pair := bond_pair(first, second, game)) is not None:
                return "public_partners" if pair["revealed"] else "secret_romance"

            left_book = (history(first) or {}).get("brook_outside_bonds", {})
            right_book = (history(second) or {}).get("brook_outside_bonds", {})
            left = left_book.get(second.ID) if isinstance(left_book, dict) else None
            right = right_book.get(first.ID) if isinstance(right_book, dict) else None
            if (
                isinstance(left, dict)
                and left == right
                and left.get("stage") == "secret_romance"
                and set(left.get("cats", ())) == {first.ID, second.ID}
                and type(left.get("since")) is int
                and type(left.get("last_meeting")) is int
                and 0 <= left["since"] <= left["last_meeting"] <= game.clan.age
                and type(left.get("revealed")) is bool
            ):
                return "public_partners" if left["revealed"] else "secret_romance"
    if min(a.like, b.like) >= 60 and min(a.trust, b.trust) >= 40:
        return "close_friends"
    return None


def available(cat, owner, game):
    away = optional_callback(game, "native.camp.away_on_journey")
    return (
        cat is not None
        and owner.all_cats.get(cat.ID) is cat
        and not cat.dead
        and not cat.faded
        and history(cat) is not None
        and not cat.status.is_lost()
        and (cat.status.is_outsider or cat.in_camp)
        and not (away is not None and away(cat))
    )


def nearby_outsider(cat, group, kind):
    return bool(
        group
        and cat.status.is_outsider
        and str(cat.status.social) == kind
        and cat.status.is_near(group)
    )


def candidates(event, actor, other_clan, owner, game):
    from dialogue.voices import disposition

    kind = EVENTS.get(event.event_id)
    if kind is None or not present(actor, owner, game):
        return []
    own = current_group(actor, game.clan)
    foreign = None
    if other_clan is not None:
        from .clan_wars import target_group

        foreign = target_group(game.clan, other_clan)
        if foreign is None:
            return []
    pool = []
    for cat in owner.all_cats.values():
        if cat is actor or not available(cat, owner, game):
            continue
        group = current_group(cat, game.clan)
        if kind == "clan":
            if (
                group is None
                or group == own
                or foreign is not None
                and group != foreign
            ):
                continue
        elif not nearby_outsider(cat, own, kind):
            continue
        if any(disposition(a, b) in ("guarded", "hostile")
               for a, b in ((actor, cat), (cat, actor))):
            continue
        if (why := reason(actor, cat, owner, game)) is not None:
            pool.append((cat, why))
    return pool


def allowed(event, actor, other_clan, owner, game):
    return event.event_id not in EVENTS or bool(
        candidates(event, actor, other_clan, owner, game)
    )


def choose_partner(pool):

    if not pool:
        return None
    preferred = [
        pair
        for pair in pool
        if pair[1] in ("family", "public_partners", "secret_romance")
    ]
    if not preferred and random.random() >= 0.05:
        return None
    return random.choice(preferred if preferred and random.random() < 0.95 else pool)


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
            or row.get("event") not in EVENTS
            or any(
                not isinstance(row.get(field), str)
                for field in ("actor", "partner", "witness", "group", "text")
            )
            or type(row.get("tick")) is not int
            or row["tick"] < 0
        ):
            return None
    return value


def pending(game, owner):
    witness = game.clan.your_cat
    book = ledger(witness) if present(witness, owner, game) else None
    if book is None:
        return None
    for row in sorted(book["encounters"].values(), key=lambda r: (r["tick"], r["id"])):
        actor, partner = (owner.all_cats.get(row[key]) for key in ("actor", "partner"))
        if (
            row["status"] == "pending"
            and row["witness"] == witness.ID
            and row["tick"] <= shared.tick(game)
            and present(actor, owner, game)
            and available(partner, owner, game)
            and current_group(witness, game.clan)
            == row["group"]
            == current_group(actor, game.clan)
            and reason(actor, partner, owner, game) is not None
        ):
            return row, actor
    return None


def _opening(actor, partner, witness, why):
    a, b = escape(str(actor.name)), escape(str(partner.name))
    label = {
        "family": "a relative",
        "close_friends": "a close friend",
        "public_partners": "their partner",
        "secret_romance": "a familiar cat",
    }[why]
    encounter = f"{a} touches noses with {b}, {label} from outside the Clan."
    if witness is not None:
        known = "" if why == "secret_romance" else ", " + label
        encounter = f"{escape(str(witness.name))} notices {a} touching noses with {b}{known} from outside the Clan."
    return encounter


def _remember(actor, partner, witness, game, row):
    from .life_events import brook_record_life

    cats = [actor, partner] + ([witness] if witness is not None else [])
    for cat in cats:
        existing = next(
            (
                e
                for e in (history(cat) or {}).get("brook_life_events", ())
                if e.get("key") == row["id"]
            ),
            None,
        )
        if existing is not None:
            existing["text"], existing["details"] = row["text"], deepcopy(row)
    clan = groups(game.clan).get(row["group"])
    if clan is None:
        raise ValueError("The greeting lost its actual Clan.")
    brook_record_life(
        cats,
        row["tick"] // 4,
        clan.name,
        "Explained outsider greeting",
        row["text"],
        row,
        key=row["id"],
    )


def _resolve(row, actor, partner, witness, owner, game, report):
    why = row["reason"]
    row.update(
        status="reported" if report else "kept",
        decision_tick=shared.tick(game),
        reason=why,
    )
    opening = _opening(actor, partner, witness, why)
    name = escape(str(witness.name))
    if report:
        explanation = (
            " The report describes the greeting without claiming to know whether the cats are romantically involved."
            if why == "secret_romance"
            else " Their "
            + {
                "family": "family connection",
                "close_friends": "established friendship",
                "public_partners": "public partnership",
            }[why]
            + " explains the greeting, and the Clan accepts it."
        )
        row["text"] = opening + f" {name} reports what they saw." + explanation
        row["changes"] = {}
    else:
        row["text"] = (
            opening
            + f" {name} keeps the encounter quiet, earning both cats' friendship and trust."
        )
        row["changes"] = {
            f"{a.ID}|{b.ID}": shared._change(
                a, b, (("like", 8), ("trust", 6)), row["text"]
            )
            for cat in (actor, partner)
            for a, b in ((cat, witness), (witness, cat))
        }

    _remember(actor, partner, witness, game, row)


def _atomic(actor, partner, owner, game, operation):
    from .accessory_milestones import atomic

    context = nullcontext()
    if secret_pair(actor, partner, game) is not None:
        from expansions.interwoven_fates.transfer_transaction import moving

        context = moving(game, owner, rng=random)
    with context:
        return atomic(game, list(owner.all_cats.values()), operation)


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
    partner = owner.all_cats[row["partner"]]
    old = next(
        (
            e
            for e in game.cur_events_list
            if getattr(e, "_ww_event_unknown_fields", {}).get(EVENT_KEY) == identifier
        ),
        None,
    )
    from .object_graph import Graph
    from .remembrance import replace_short_narrative

    notice_state = Graph()
    if old is not None:
        notice_state.object(old)
    old_text = old.text if old is not None else None

    def commit():
        _resolve(row, actor, partner, witness, owner, game, report)
        if old is not None:
            replace_short_narrative(old, row["text"])
        else:
            _publish(actor, partner, witness, game, row)
        return True

    try:
        _atomic(actor, partner, owner, game, commit)
    except BaseException:
        notice_state.restore()
        if old is not None:
            old.text = old_text
        raise
    return True


def _publish(actor, partner, witness, game, row):
    viewer = game.clan.your_cat
    if viewer not in (actor, partner, witness) and not (
        row["status"] == "reported" and member(viewer, row["group"])
    ):
        return
    from scripts.event_class import Single_Event

    event = Single_Event(
        row["text"],
        ["relation", "misc"],
        [actor.ID, partner.ID] + ([witness.ID] if witness else []),
    )
    event._ww_event_unknown_fields = {EVENT_KEY: row["id"]}
    game.cur_events_list.append(event)


def execute(event, owner, game, other_clan):
    actor = event.main_cat
    if not present(actor, owner, game):
        return None
    identifier = f"outside_greeting|{shared.tick(game)}|{actor.ID}"
    if any(
        e.get("key") == identifier
        for e in (history(actor) or {}).get("brook_life_events", ())
    ):
        return None
    pool = candidates(event, actor, other_clan, owner, game)
    if not pool:
        return None

    rng = random.getstate()
    selected = choose_partner(pool)
    if selected is None:
        return None
    partner, why = selected

    def commit():
        observers = [
            c
            for c in owner.all_cats.values()
            if c is not actor
            and c is not partner
            and present(c, owner, game)
            and current_group(c, game.clan) == current_group(actor, game.clan)
            and c.moons >= 6
            and not c.not_working()
            and ledger(c) is not None
        ]
        witness = random.choice(observers) if observers else None
        row = dict(
            id=identifier,
            actor=actor.ID,
            partner=partner.ID,
            witness=witness.ID if witness else None,
            event=event.event_id,
            group=current_group(actor, game.clan),
            tick=shared.tick(game),
            reason=why,
            status="unwitnessed",
            text=_opening(actor, partner, witness, why),
        )
        row["greeting_changes"] = {
            f"{a.ID}|{b.ID}": shared._change(a, b, (("like", 15),), row["text"])
            for a, b in ((actor, partner), (partner, actor))
        }
        if witness is not None:
            row.update(
                status="pending",
                text=row["text"]
                + f" {escape(str(witness.name))} has yet to decide whether to tell the Clan.",
            )
            saved = ledger(witness)
            witness.history.beginning = history(witness) or {}
            witness.history.beginning.setdefault(KEY, deepcopy(saved))["encounters"][
                identifier
            ] = row
        _remember(actor, partner, witness, game, row)
        if witness is not None and witness is not game.clan.your_cat:
            close = any(
                getattr(witness.relationships.get(c.ID), "like", 0) >= 60
                for c in (actor, partner)
            )
            relative = any(family(witness, c, owner) for c in (actor, partner))
            _resolve(
                row,
                actor,
                partner,
                witness,
                owner,
                game,
                random.random() >= (0.95 if relative else 0.75 if close else 0.35),
            )
        _publish(actor, partner, witness, game, row)
        return True

    try:
        _atomic(actor, partner, owner, game, commit)
    except BaseException:
        random.setstate(rng)
        raise


def question(row, actor):
    from scripts.cat.cats import Cat

    partner = Cat.all_cats[row["partner"]]
    return (
        f"You notice {actor.name} touching noses with {partner.name} from outside the Clan.\n\n"
        "A greeting alone does not tell you whether they are friends, relatives, or something more.\n\n"
        "Will you keep the encounter quiet or tell the Clan about the greeting you saw?"
    )


def refresh(screen, game, *, force=False):
    import sys
    from .twoleg_food_ui import refresh as show

    return show(
        screen,
        game,
        force=force,
        backend=sys.modules[__name__],
        attribute="greeting",
        question=question,
    )


def install(owner, game, cats):
    if owner.__dict__.get("_ww_outside_greetings", False):
        return
    native = owner.execute_event

    @wraps(native)
    def wrapped(self, other_clan=None, *args, **kwargs):
        if self.event_id in EVENTS:
            return execute(self, cats, game, other_clan)
        return native(self, other_clan, *args, **kwargs)

    owner.execute_event = wrapped
    owner._ww_outside_greetings = True

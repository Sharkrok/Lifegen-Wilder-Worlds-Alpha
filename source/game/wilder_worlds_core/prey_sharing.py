from copy import deepcopy
from html import escape, unescape
import random
from types import SimpleNamespace

from . import outsider_greetings as greetings, twoleg_food as shared
from .clan_relations import groups
from .hearing_jurisdiction import current_group, member, official
from .life_events import brook_record_life
from .object_graph import Graph
from .sneaking import history, present

EVENT = "multi_misc_any_scandalous_kittypet1"
PUBLIC = "brook_public_outsider_bonds"
OBSERVATION = "relationship_observation"


def observation(row):

    value = row.get(OBSERVATION)
    if value is None:
        return None
    from .social_news import seal

    fields = {
        "schema",
        "world",
        "event",
        "id",
        "tick",
        "actor",
        "partner",
        "witness",
        "method",
        "source",
        "seal",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("world"), str)
        or not value["world"]
        or value.get("event") != EVENT
        or value.get("id") != row.get("id")
        or type(value.get("tick")) is not int
        or value["tick"] != row.get("tick")
        or value["tick"] < 0
        or any(
            value.get(key) != row.get(key) for key in ("actor", "partner", "witness")
        )
        or value.get("method") not in ("partner_confidence", "overheard_romance")
        or not isinstance(value.get("source"), str)
        or not value["source"]
        or value["method"] == "overheard_romance"
        and value["source"] != row["id"] + "|romance_admission"
        or value["seal"]
        != seal({key: item for key, item in value.items() if key != "seal"})
    ):
        return None
    return value


def discovered(row, owner, game):
    value = observation(row)
    if (
        value is None
        or value["world"] != str(game.clan.name)
        or value["tick"] > shared.tick(game)
    ):
        return False
    people = [owner.all_cats.get(row[key]) for key in ("actor", "partner", "witness")]
    if any(cat is None for cat in people):
        return False
    actor, target, witness = people
    if value["method"] == "partner_confidence":
        from .relationship_knowledge import confided_relationship

        return (
            confided_relationship(
                witness, actor, target, owner, game, uid=value["source"]
            )
            is not None
        )
    from .personal_history import witnesses

    for saved in (history(witness) or {}).get("brook_life_events", ()):
        if (
            isinstance(saved, dict)
            and saved.get("key") == row["id"]
            and saved.get("kind") == "Kittypet prey sharing"
            and saved.get("moon") == row["tick"] // 4
            and witness.ID in witnesses(saved)
            and isinstance(saved.get("details"), dict)
            and saved["details"].get(OBSERVATION) == value
            and set(saved.get("involved", ())) == {actor.ID, target.ID, witness.ID}
        ):
            return True
    return False


def discovery_chance(actor, target):
    chance = 0.01
    for cat in (actor, target):
        trait = str(cat.personality.trait).lower()
        chance += (
            0.025
            if trait == "oblivious"
            else 0.015
            if trait in ("spontaneous", "childish", "shameless", "flamboyant")
            else -0.0025
            if trait in ("careful", "methodical", "sneaky", "disciplined")
            else 0
        )
    return max(0.005, min(0.06, chance))


def valid(row):
    sources = row.get("secret_sources")
    actors = [row.get(key) for key in ("actor", "partner", "witness")]
    return (
        isinstance(sources, list)
        and all(
            source
            in ("sheltered_romance", "cross_pair", "affair_meeting", "outside_mates")
            for source in sources
        )
        and len(sources) == len(set(sources))
        and (OBSERVATION not in row or observation(row) is not None)
        and type(row.get("outsider_change")) is int
        and all(isinstance(actor, str) for actor in actors)
        and len(set(actors)) == 3
        and row.get("clan_group") == row["group"]
        and row.get("ww_tick") == row["tick"]
    )


def secret_sources(first, second, game):

    key = "|".join(sorted((first.ID, second.ID)))
    books = [history(cat) for cat in (first, second)]
    if any(
        book is None
        or not isinstance(book.get(PUBLIC, {}), dict)
        or key in book.get(PUBLIC, {})
        for book in books
    ):
        return ()
    from .sheltered_bonds import bond

    sheltered, valid = bond(first, second, game)
    if not valid or sheltered is not None and sheltered["revealed"]:
        return ()
    pair = greetings.bond_pair(first, second, game)
    if pair is not None and pair["revealed"]:
        return ()
    affairs = [
        book.get("brook_affair_partners", {}).get(other.ID)
        for book, other in zip(books, (second, first))
        if isinstance(book.get("brook_affair_partners", {}), dict)
    ]
    if any(isinstance(row, dict) and row.get("discovered") is True for row in affairs):
        return ()
    sources = []
    if sheltered is not None and sheltered["stage"] == "secret_romance":
        sources.append("sheltered_romance")
    if pair is not None and pair["stage"] in ("secret_meetings", "secret_mates"):
        sources.append("cross_pair")
    if (
        len(affairs) == 2
        and isinstance(affairs[0], dict)
        and affairs[0] == affairs[1]
        and affairs[0].get("discovered") is False
        and type(affairs[0].get("tick")) is int
        and 0 <= affairs[0]["tick"] <= shared.tick(game)
    ):
        other_rows = {
            row.get("key"): row for row in books[1].get("brook_life_events", ())
        }
        if any(
            other_rows.get(row.get("key")) == row
            and row.get("kind") == "Affair meeting"
            and set(row.get("involved", ())) == {first.ID, second.ID}
            and row.get("details", {}).get("private") is True
            and row["details"].get("ww_tick") == affairs[0]["tick"]
            and row["details"].get("discovered") is False
            for row in books[0].get("brook_life_events", ())
        ):
            sources.append("affair_meeting")
    if second.ID in first.mate and first.ID in second.mate:
        rows = [
            book.get("brook_outsider_mates", {}).get(other.ID)
            for book, other in zip(books, (second, first))
            if isinstance(book.get("brook_outsider_mates", {}), dict)
        ]
        if (
            len(rows) == 2
            and all(isinstance(row, dict) for row in rows)
            and all(
                type(row.get("since")) is int
                and 0 <= row["since"] <= game.clan.age
                and row.get("status", "active") == "active"
                and not row.get("revealed", False)
                for row in rows
            )
            and rows[0]["since"] == rows[1]["since"]
        ):
            sources.append("outside_mates")
    return tuple(sources)


def available(actor, owner, game):
    return present(actor, owner, game) and bool(shared.witnesses(actor, owner, game))


def partner(event, owner, game):
    actor = event.main_cat
    group = current_group(actor, game.clan)
    options = [
        cat
        for cat in owner.all_cats.values()
        if cat is not actor
        and greetings.available(cat, owner, game)
        and cat.status.is_outsider
        and str(cat.status.social) == "kittypet"
        and cat.status.is_near(group)
        and not cat.status.is_exiled(group)
        and secret_sources(actor, cat, game)
    ]
    return random.choice(options) if options else None


def snapshot(event, owner, game):
    graph = Graph()
    for value in (event, game.clan, *game.clan.all_other_clans, *game.cur_events_list):
        graph.object(value)
    graph.visit(game.cur_events_list)
    for cat in owner.all_cats.values():
        for value in (cat, cat.history, cat.status, *cat.relationships.values()):
            graph.object(value)
    return graph


def prepare(event, row, owner, game):
    actor, target = owner.all_cats[row["actor"]], owner.all_cats[row["partner"]]
    if row["witness"] is None:
        from .outsider_encounters import Unavailable

        raise Unavailable()
    sources = secret_sources(actor, target, game)
    row.update(
        secret_sources=list(sources),
        private=True,
        ww_tick=row["tick"],
        clan_group=row["group"],
        outsider_change=event.outsider.get("changed", 0),
    )
    if sources:
        for block in event.relationships:
            block["log"] = {"cats_from": "cat_from and cat_to spent time together."}
        from .relationship_knowledge import confided_relationship
        from .social_news import seal

        witness = owner.all_cats[row["witness"]]
        confidence = confided_relationship(witness, actor, target, owner, game)
        method, source = (
            ("partner_confidence", confidence["uid"])
            if confidence is not None
            else (None, None)
        )
        if method is None and random.random() < discovery_chance(actor, target):
            method, source = "overheard_romance", row["id"] + "|romance_admission"
            row["opening"] += (
                f" {escape(str(actor.name))} lowers their voice and tells {escape(str(target.name))}, "
                "“I want to keep our romance between us.” "
                f"{escape(str(witness.name))} is close enough to hear the words."
            )
            row["text"] = row["opening"]
            event.text = row["opening"]
        if method is not None:
            value = dict(
                schema=1,
                world=str(game.clan.name),
                event=EVENT,
                id=row["id"],
                tick=row["tick"],
                actor=actor.ID,
                partner=target.ID,
                witness=witness.ID,
                method=method,
                source=source,
            )
            row[OBSERVATION] = dict(value, seal=seal(value))
            row["knowledge_note"] = dict(schema=1, kind="secret")

    event.outsider = {}


def _remember(row, owner, game, *, decision=False):
    actor, partner, witness = (
        owner.all_cats[row[key]] for key in ("actor", "partner", "witness")
    )
    ids = [actor.ID, partner.ID, witness.ID]
    if decision and row["status"] == "reported":
        ids = list(dict.fromkeys([actor.ID, witness.ID, *row["audience"]]))
    people = [owner.all_cats[identifier] for identifier in ids]
    origin = groups(game.clan)[row["group"]]
    brook_record_life(
        people,
        row["tick"] // 4,
        origin.name,
        "Kittypet prey decision" if decision else "Kittypet prey sharing",
        row["text"] if decision else row["opening"],
        deepcopy(row),
        key=row["id"] + ("|decision" if decision else ""),
        observers=ids,
    )


def _reveal(actor, target, witness, row, game):
    key = "|".join(sorted((actor.ID, target.ID)))
    for cat, other in ((actor, target), (target, actor)):
        beginning = history(cat)
        public = beginning.setdefault(PUBLIC, {})
        if not isinstance(public, dict):
            raise ValueError("Saved public outsider bonds need review.")
        public.setdefault(
            key,
            dict(
                moon=game.clan.age,
                ww_tick=shared.tick(game),
                clan_group=row["group"],
                witness=witness.ID,
            ),
        )
        affair = beginning.get("brook_affair_partners", {}).get(other.ID)
        if isinstance(affair, dict):
            affair["discovered"] = True
    from .sheltered_bonds import bond, _store

    sheltered, valid = bond(actor, target, game)
    if valid and sheltered is not None and sheltered["stage"] == "secret_romance":
        _store(actor, target, dict(sheltered, revealed=True))
    pair = greetings.bond_pair(actor, target, game)
    if pair is not None and not pair["revealed"]:
        from expansions.interwoven_fates import cross_clan_records

        cross_clan_records.store(
            dict(pair, revealed=True, revealed_moon=game.clan.age),
            actor,
            target,
            expected_revision=pair["revision"],
        )


def resolve(row, actor, target, witness, owner, game, report):
    if row["status"] != "pending":
        return
    known = discovered(row, owner, game)
    if OBSERVATION in row and not known:
        raise ValueError(
            "The relationship account no longer matches what this witness learned."
        )
    row.update(status="reported" if report else "kept", decision_tick=shared.tick(game))
    names = [escape(str(cat.name)) for cat in (actor, target, witness)]
    a, b, w = names
    if report:
        audience = [
            cat
            for cat in owner.all_cats.values()
            if member(cat, row["group"]) and present(cat, owner, game)
        ]
        authority = next(
            (
                cat
                for rank in ("leader", "deputy")
                if (cat := official(owner, game.clan, row["group"], rank)) is not actor
                and cat is not None
                and any(cat is present_cat for present_cat in audience)
            ),
            witness,
        )
        row.update(
            authority=authority.ID, audience=[cat.ID for cat in audience], private=False
        )
        row["text"] = (
            f"{w} tells the Clan about {a} sharing prey with {b}, a kittypet. "
            f"{escape(str(authority.name))} publicly reprimands {a} for sharing prey with an outsider."
        )
        if known:
            row["text"] += " The report also exposes their secret relationship."
            _reveal(actor, target, witness, row, game)
        from scripts.events_module.consequences import unpack_rel_block

        scene = SimpleNamespace(main_cat=actor, random_cat=None, new_cats=[[target]])
        blocks = deepcopy(row["communal"])
        for block in blocks:
            block["log"] = {"cats_from": row["text"]}
        unpack_rel_block(owner, blocks, scene, clan_members=audience)
        row["reprimand_changes"] = {
            cat.ID: shared._change(
                cat, actor, (("respect", -8), ("trust", -5)), row["text"]
            )
            for cat in audience
            if cat is not actor
        }
        if known:
            row["confidence_changes"] = {
                cat.ID: shared._change(
                    cat, witness, (("trust", -6), ("comfort", -2)), row["text"]
                )
                for cat in (actor, target)
            }
        if row["group"] == "1":
            from scripts.clan_package.cotc import change_clan_reputation

            change_clan_reputation(row["outsider_change"])
        else:
            from .resident_den_outsiders import adjust_reputation

            adjust_reputation(game.clan, row["group"], row["outsider_change"])
    else:
        row["text"] = (
            f"{w} promises {a} and {b} to keep their relationship secret."
            if known
            else f"{w} tells {a} and {b} that they will keep the shared meal quiet, without claiming to know more about their connection."
        )
        row["confidence_changes"] = {
            f"{first.ID}|{second.ID}": shared._change(
                first,
                second,
                (("like", 8), ("trust", 6)),
                f"{escape(str(first.name))} and {escape(str(second.name))} spoke privately and grew closer.",
            )
            for cat in (actor, target)
            for first, second in ((cat, witness), (witness, cat))
        }
    _remember(row, owner, game, decision=True)


def finish(event, displayed, owner, game):
    from . import outsider_encounters as backend

    row = event._ww_outsider_encounter
    actor, target, witness = (
        owner.all_cats[row[key]] for key in ("actor", "partner", "witness")
    )
    _remember(row, owner, game)
    witness.history.beginning.setdefault(
        backend.KEY, deepcopy(backend.ledger(witness))
    )["encounters"][row["id"]] = row
    known = discovered(row, owner, game)
    if witness is game.clan.your_cat:
        row["text"] += (
            f" {escape(str(witness.name))} must decide whether to keep the relationship confidential or expose it."
            if known
            else f" {escape(str(witness.name))} must decide whether to report the shared meal. The meal alone does not establish a romance."
        )
    elif not known:
        resolve(row, actor, target, witness, owner, game, True)
    else:
        close = any(
            (edge := witness.relationships.get(cat.ID)) is not None
            and edge.like >= 60
            and edge.trust >= 50
            for cat in (actor, target)
        )
        relative = any(greetings.family(witness, cat, owner) for cat in (actor, target))
        strict = str(witness.personality.trait) in (
            "strict",
            "righteous",
            "disciplined",
        )
        keep = 0.20 if strict else 0.95 if relative else 0.75 if close else 0.35
        resolve(row, actor, target, witness, owner, game, random.random() >= keep)
    displayed.text = row["text"]
    displayed.cats_involved = list(
        dict.fromkeys(
            [actor.ID, target.ID, witness.ID]
            + ([row["authority"]] if "authority" in row else [])
        )
    )
    displayed._ww_event_unknown_fields = {
        **getattr(displayed, "_ww_event_unknown_fields", {}),
        backend.EVENT_KEY: row["id"],
    }
    backend.limit_audience(displayed, row, game)


def answer(game, owner, row, actor, *, report):
    from . import outsider_encounters as backend
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    target, witness = owner.all_cats[row["partner"]], owner.all_cats[row["witness"]]
    graph, rng, flag = (
        snapshot(None, owner, game),
        random.getstate(),
        switch_get_value(Switch.saved_clan),
    )
    try:
        resolve(row, actor, target, witness, owner, game, report)
        old = next(
            (
                event
                for event in game.cur_events_list
                if getattr(event, "_ww_event_unknown_fields", {}).get(backend.EVENT_KEY)
                == row["id"]
            ),
            None,
        )
        if old is None:
            from scripts.event_class import Single_Event

            old = Single_Event(row["text"], ["relation", "misc"], [])
            old._ww_event_unknown_fields = {backend.EVENT_KEY: row["id"]}
            game.cur_events_list.append(old)
        from .remembrance import replace_short_narrative

        replace_short_narrative(
            old,
            row["text"],
            participants=[actor.ID, target.ID, witness.ID]
            + ([row["authority"]] if "authority" in row else []),
        )
        switch_set_value(Switch.saved_clan, False)
        return True
    except BaseException:
        graph.restore()
        random.setstate(rng)
        switch_set_value(Switch.saved_clan, flag)
        raise


def question(row, actor):
    if observation(row) is not None:
        return (
            unescape(row["opening"])
            + "\n\nYou heard about the romance from one of the cats themselves. "
            "Will you keep their confidence or expose the relationship to the Clan?"
        )
    return (
        unescape(row["opening"])
        + "\n\nYou saw a shared meal, which does not establish a romance. "
        "Will you keep the meal quiet or report what you saw to the Clan?"
    )


def button_labels(row):
    return (
        ("Keep their secret", "Expose to Clan")
        if observation(row) is not None
        else ("Keep quiet", "Report meal")
    )


def known_connections(cat, viewer, owner, game):

    from .personal_history import witnesses

    result = []
    seen = set()
    rows = (history(viewer) or {}).get("brook_life_events", ())
    if not isinstance(rows, (list, tuple)):
        return result
    for saved in reversed(rows):
        if (
            not isinstance(saved, dict)
            or saved.get("kind")
            not in ("Kittypet prey sharing", "Kittypet prey decision")
            or viewer.ID not in witnesses(saved)
        ):
            continue
        row = saved.get("details")
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("id"), str)
            or type(row.get("tick")) is not int
            or not (
                row.get("witness") == viewer.ID
                or row.get("status") == "reported"
                and viewer.ID in row.get("audience", ())
            )
            or saved.get("key")
            != row["id"]
            + ("|decision" if saved["kind"] == "Kittypet prey decision" else "")
            or saved.get("moon") != row.get("tick", -1) // 4
            or cat.ID not in (row.get("actor"), row.get("partner"))
            or not discovered(row, owner, game)
        ):
            continue
        other = row["partner"] if row["actor"] == cat.ID else row["actor"]
        if other not in seen:
            seen.add(other)
            result.append(
                dict(
                    cat=other,
                    kind=(
                        "romance_admission"
                        if row["witness"] == viewer.ID
                        else "romance_report"
                    ),
                )
            )
    return result

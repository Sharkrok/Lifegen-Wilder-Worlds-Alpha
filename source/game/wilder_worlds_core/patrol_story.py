from hashlib import sha256
from html import escape
import random

from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .life_events import brook_record_life
from .litter_news import joined_names
from .object_graph import Graph
from .sneaking import history, present
from .twoleg_food import tick

ORIGINAL = (
    "As you come back with a hunting patrol, r_c:0 and a few others surround you "
    "with questions about how the patrol went. You indulge them with a smile."
)
SOURCE = sha256(ORIGINAL.encode()).hexdigest()
RECEIPT = "ww_friendly_patrol_report"


def payload(key, row, cast):
    if key != "general13" or row.get("event") != ORIGINAL:
        return None
    actor, primary = cast.get("y_c"), cast.get("r_c:0")
    if actor is None or primary is None:
        return None
    return dict(source=SOURCE, actor=str(actor.ID), primary=str(primary.ID))


def audience(actor, owner, game):
    from .clan_stories import willing_pair

    group = current_group(actor, game.clan)
    return sorted(
        (
            cat
            for cat in owner.all_cats.values()
            if cat is not actor
            and str(cat.status.rank) == "kitten"
            and cat.moons >= 1
            and willing_pair(actor, cat)
            and present(cat, owner, game)
            and current_group(cat, game.clan) == group
        ),
        key=lambda cat: str(cat.ID),
    )


def hunting_report(actor, owner, game):
    from .clan_stories import fit_to_talk
    from .social_news import report_facts

    if not fit_to_talk(actor):
        return None
    now = tick(game)
    reports = []
    for fact in report_facts(actor, owner, game):
        if (not fact.get("firsthand") or actor.ID not in fact.get("witnesses", ())
                or fact["origin"]["group"] != current_group(actor, game.clan)
                or "hunting" not in fact.get("outing", ())
                or not 0 <= now - fact["tick"] <= 1
                or fact.get("nursery_topic") in ("loss", "warning", "newcomer")):
            continue
        journal = getattr(game.clan, "_ww_journal", None)
        record = getattr(journal, "records", {}).get(fact["origin"]["record"])
        if record and record.get("patrol", {}).get("path") == "proceed":
            reports.append(fact)
    return max(reports, key=lambda fact: fact["tick"], default=None)


def text(actor, listeners, player, dialogue):
    names = [escape(str(cat.name)) for cat in listeners]
    listed = joined_names(names)
    name = "you" if actor is player else escape(str(actor.name))
    first = names[0]
    words, question, answer = map(escape, dialogue)
    speaker = "You tell" if actor is player else f"{name} tells"
    reply = "You reply" if actor is player else f"{name} replies"
    return (
        f"In the clearing, {listed} {'asks' if len(names) == 1 else 'ask'} {name} about the hunting patrol. "
        f"{speaker} them, “{words}” {first} asks, “{question}” {reply}, “{answer}”"
    )


def _saved(value=None):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    if value is None:
        return switch_get_value(Switch.saved_clan)
    switch_set_value(Switch.saved_clan, value)


def publish(value, game, owner, factory, shown=None, signature=None, *, rng=random):
    if (
        not isinstance(value, dict)
        or set(value) != {"source", "actor", "primary"}
        or value["source"] != SOURCE
    ):
        return False
    actor, primary = (owner.all_cats.get(value[key]) for key in ("actor", "primary"))
    if not present(actor, owner, game):
        return False
    from . import social_news as news
    from .patrol_accounts import for_kit

    fact = hunting_report(actor, owner, game)
    if fact is None:
        return False
    eligible = [cat for cat in audience(actor, owner, game)
                if not news.already_present(fact, cat, owner, game)]
    if primary not in eligible:
        return False
    uid = f"friendly_patrol_report|{fact['tick']}|{actor.ID}"
    if any(
        row.get("key") == uid for row in history(actor).get("brook_life_events", ())
    ):
        return False
    graph = Graph()
    graph.visit(game.cur_events_list)
    graph.visit(shown)
    stream, saved = rng.getstate(), _saved()
    try:
        others = [cat for cat in eligible if cat is not primary]
        listeners = [primary, *rng.sample(others, min(2, len(others)))]
        for cat in (actor, *listeners):
            graph.object(cat)
            graph.object(cat.history)
            for relation in cat.relationships.values():
                graph.object(relation)
        dialogue = for_kit(fact, actor, primary, owner)
        rendered = text(actor, listeners, game.clan.your_cat, dialogue)
        shared = text(actor, listeners, None, dialogue)
        changes = []
        for listener in listeners:
            if not news.record_heard(actor, listener, owner, game, fact, nursery_dialogue=dialogue):
                raise ValueError("The kit could not hear the patrol story.")
            for first, second in ((actor, listener), (listener, actor)):
                relation = first.create_one_relationship(second)
                relation.link_relationship()
                actual = {}
                for field, amount in (("like", 5), ("trust", 3)):
                    before = getattr(relation, field)
                    setattr(relation, field, before + amount)
                    actual[field] = getattr(relation, field) - before
                relation.log.append(shared)
                changes.append(dict(actor=first.ID, target=second.ID, values=actual))
        details = dict(
            ww_tick=tick(game),
            speaker=actor.ID,
            listener_ids=[cat.ID for cat in listeners],
            patrol=fact["origin"]["record"],
            changes=changes,
        )
        brook_record_life(
            [actor, *listeners],
            game.clan.age,
            groups(game.clan)[current_group(actor, game.clan)].name,
            "Friendly patrol storytelling",
            shared,
            details,
            key=uid,
        )
        event = factory(
            rendered, ["relation", "alert"], [actor.ID, *details["listener_ids"]]
        )
        event._ww_event_unknown_fields = {RECEIPT: uid}
        game.cur_events_list.insert(0, event)
        if shown is not None and signature is not None and signature not in shown:
            shown.append(signature)
        _saved(False)
        return True
    except BaseException:
        graph.restore()
        rng.setstate(stream)
        _saved(saved)
        raise

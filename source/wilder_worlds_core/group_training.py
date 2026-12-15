from hashlib import sha256
from html import escape
import random

from .clan_relations import groups
from .hearing_jurisdiction import current_group, official
from .life_events import brook_record_life
from .object_graph import Graph
from .sneaking import history, present
from .twoleg_food import tick

ORIGINAL = (
    "It has been a while since some of the Clan has polished their training skills. "
    "You gather a group of established warriors to the training grounds and dedicate the day "
    "to refining their battle tactics, fighting moves, and cooperation with one another. "
)
SOURCE = sha256(ORIGINAL.encode()).hexdigest()
SCENE = "deputy_group_training"
COMBAT = frozenset(("FIGHTER", "BRAWLER", "AMBUSHER"))


def matches(key, row):
    return key == "general3" and row.get("event") == ORIGINAL


def payload(key, row, cast):
    actor = cast.get("y_c")
    return (
        dict(scene=SCENE, source=SOURCE, actor=str(actor.ID))
        if matches(key, row) and actor is not None
        else None
    )


def owned(value):
    return isinstance(value, dict) and value.get("scene") == SCENE


def available(actor, owner, game):
    group = current_group(actor, game.clan)
    return (
        present(actor, owner, game)
        and not actor.not_working()
        and str(actor.status.rank) == "deputy"
        and official(owner, game.clan, group, "deputy") is actor
    )


def trainees(actor, owner, game):
    group = current_group(actor, game.clan)
    return sorted(
        (
            cat
            for cat in owner.all_cats.values()
            if cat is not actor
            and str(cat.status.rank) in ("warrior", "apprentice")
            and present(cat, owner, game)
            and not cat.not_working()
            and current_group(cat, game.clan) == group
        ),
        key=lambda cat: str(cat.ID),
    )


def eligible(actor, owner, game):
    return available(actor, owner, game) and len(trainees(actor, owner, game)) >= 2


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
        or set(value) != {"scene", "source", "actor"}
        or value["scene"] != SCENE
        or value["source"] != SOURCE
    ):
        return False
    actor = owner.all_cats.get(value["actor"])
    if not eligible(actor, owner, game):
        return False
    uid = f"group_training|{tick(game)}|{actor.ID}"
    if any(
        row.get("key") == uid for row in history(actor).get("brook_life_events", ())
    ):
        return False
    graph = Graph()
    graph.visit(game.cur_events_list)
    graph.visit(shown)
    stream, saved = rng.getstate(), _saved()
    try:
        pool = trainees(actor, owner, game)
        chosen = rng.sample(pool, min(len(pool), rng.randint(2, 4)))
        people = [actor, *chosen]
        changes = []
        for cat in people:
            graph.object(cat)
            graph.object(cat.history)
            graph.object(cat.skills)
            for slot in ("primary", "secondary"):
                skill = getattr(cat.skills, slot, None)
                graph.object(skill)
                if skill is None or skill.path.name not in COMBAT:
                    continue
                before = skill.points
                skill.points = before + 1
                changes.append(
                    dict(
                        cat=cat.ID,
                        slot=slot,
                        path=skill.path.name,
                        before=before,
                        after=skill.points,
                    )
                )
        names = [escape(str(cat.name)) for cat in chosen]
        listed = ", ".join(names[:-1]) + " and " + names[-1]
        subject = (
            "You gather"
            if actor is game.clan.your_cat
            else escape(str(actor.name)) + " gathers"
        )
        text = (
            f"{subject} {listed} at the training grounds. Together, you practise battle tactics, "
            "ambush drills and controlled sparring, learning to work around one another's strengths."
            if actor is game.clan.your_cat
            else f"{subject} {listed} at the training grounds. The group practises battle tactics, "
            "ambush drills and controlled sparring, learning to work around one another's strengths."
        )
        details = dict(
            ww_tick=tick(game),
            leader=actor.ID,
            trainee_ids=[cat.ID for cat in chosen],
            skill_changes=changes,
        )
        brook_record_life(
            people,
            tick(game) // 4,
            groups(game.clan)[current_group(actor, game.clan)].name,
            "Group battle training",
            text,
            details,
            key=uid,
            recipients=[cat.ID for cat in people],
            observers=[cat.ID for cat in people],
        )
        event = factory(text, "alert", [cat.ID for cat in people])
        event._ww_event_unknown_fields = {"ww_group_training_receipt": uid}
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

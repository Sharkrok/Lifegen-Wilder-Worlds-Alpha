from copy import deepcopy
from hashlib import sha256
from html import escape
import random

from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .life_events import brook_record_life
from .object_graph import Graph
from .path_reflection import pair_state
from .patrol_story import _saved
from .services import skill_paths
from .sneaking import history, present
from .twoleg_food import tick

ORIGINAL = (
    "r_c:0 paces anxiously before finally asking if {PRONOUN/r_c:0/subject} can switch patrol duties "
    "with r_c:1. You nod after considering the day's plans. Sometimes flexibility keeps the Clan running smooth."
)
SOURCE = sha256(ORIGINAL.encode()).hexdigest()
MARKER = "ww_patrol_switch_role"
RECEIPT = "ww_patrol_switch"
WORKERS = frozenset(("warrior", "leader", "deputy", "medicine cat", "mediator"))


def owned(value):
    return isinstance(value, dict) and value.get("source") == SOURCE


def prepare(key, row):
    if key != "general16" or row.get("event") != ORIGINAL:
        return row
    revised = deepcopy(row)
    for alias, role in (("r_c:0", "requester"), ("r_c:1", "replacement")):
        revised["cats"][alias][MARKER] = role
    return revised


def duty_free(cat, game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path.duty-active"
    return (
        runtime is None
        or key not in getattr(runtime, "capabilities", ())
        or not runtime.get(key)(cat, game)
    )


def ready(cat, owner, game):
    return (
        present(cat, owner, game)
        and cat.moons >= 12
        and str(cat.status.rank) in WORKERS
        and not cat.status.is_shunned(current_group(cat, game.clan))
        and not cat.illnesses
        and not cat.not_working()
        and duty_free(cat, game)
    )


def role_allowed(cat, block, owner, game):
    role = block.get(MARKER)
    if role not in ("requester", "replacement"):
        return True
    return (
        present(cat, owner, game)
        and cat.moons >= 12
        and str(cat.status.rank) == "warrior"
        and not cat.status.is_shunned(current_group(cat, game.clan))
        and duty_free(cat, game)
        and (role == "requester" or ready(cat, owner, game))
    )


def payload(key, row, cast):
    if key != "general16" or row.get("event") != ORIGINAL:
        return None
    actors = [cast.get(alias) for alias in ("y_c", "r_c:0", "r_c:1")]
    if any(cat is None for cat in actors):
        return None
    return dict(
        source=SOURCE,
        observer=str(actors[0].ID),
        requester=str(actors[1].ID),
        replacement=str(actors[2].ID),
    )


def plan(observer, requester, replacement, owner, game):
    group = current_group(requester, game.clan)
    others = [
        cat
        for cat in owner.all_cats.values()
        if cat not in (observer, requester, replacement)
        and current_group(cat, game.clan) == group
        and ready(cat, owner, game)
    ]
    if requester.injuries or requester.illnesses or requester.not_working():
        reason, partner = "recovery", None
    else:
        lovers, friends, rivals = [], [], []
        for cat in others:
            relation = requester.relationships.get(cat.ID)
            state = pair_state(requester, cat, game)
            mates = cat.ID in requester.mate and requester.ID in cat.mate
            if state not in ("ended", "unverified") and (
                mates
                or relation is not None
                and relation.romance >= 30
                and cat.ID not in requester.previous_mates
                and requester.ID not in cat.previous_mates
                and requester.is_potential_mate(cat, for_love_interest=True)
            ):
                lovers.append(
                    (mates, getattr(relation, "romance", 0), str(cat.ID), cat)
                )
            if relation is not None:
                if (
                    relation.like >= 60
                    and relation.trust >= 40
                    and relation.comfort >= 0
                ):
                    friends.append((relation.like, relation.trust, str(cat.ID), cat))
                hostility = -min(relation.like, relation.comfort)
                if hostility >= 50:
                    rivals.append((hostility, str(cat.ID), cat))
        if lovers:
            reason, partner = "love interest", max(lovers, key=lambda row: row[:-1])[-1]
        elif friends:
            reason, partner = (
                "trusted friend",
                max(friends, key=lambda row: row[:-1])[-1],
            )
        elif rivals:
            reason, partner = "avoid rival", max(rivals, key=lambda row: row[:-1])[-1]
        elif "HUNTER" in skill_paths(requester):
            reason, partner = "hunting practice", None
        elif "FIGHTER" in skill_paths(requester):
            reason, partner = "border duty", None
        else:
            reason, partner = "rest before patrol", None
    first, second = requester.ID, replacement.ID
    companion = partner.ID if partner is not None else None
    together = reason in ("love interest", "trusted friend")
    if together:
        before = {"early": [second, companion], "later": [first]}
        after = {"early": [first, companion], "later": [second]}
    elif reason == "avoid rival":
        before = {"early": [first, companion], "later": [second]}
        after = {"early": [second, companion], "later": [first]}
    elif reason == "recovery":
        before = {"patrol": [first], "camp": [second]}
        after = {"patrol": [second], "camp": [first]}
    elif reason == "hunting practice":
        before = {"hunting": [second], "border": [first]}
        after = {"hunting": [first], "border": [second]}
    elif reason == "border duty":
        before = {"border": [second], "hunting": [first]}
        after = {"border": [first], "hunting": [second]}
    else:
        before = {"early": [first], "later": [second]}
        after = {"early": [second], "later": [first]}
    return dict(
        reason=reason,
        other_id=companion,
        together=together,
        group=group,
        before=before,
        after=after,
    )


def rendered(requester, replacement, partner, choice):
    actor, swap = escape(str(requester.name)), escape(str(replacement.name))
    other = escape(str(partner.name)) if partner is not None else None
    prefix = (
        f"{actor} paces anxiously before asking to exchange patrol duties with {swap}. "
        "After considering the day's plans, you approve the switch. "
    )
    endings = {
        "love interest": f"You catch {actor} stealing a glance at {other}. With the switch approved, they take places in the same departing patrol.",
        "trusted friend": f"{actor} relaxes when {other} takes a place beside them in the departing patrol. A trusted companion seems to make the duty easier.",
        "avoid rival": f"You notice {actor} watching {other} warily. Once the patrols separate, the tension in {actor}'s shoulders eases.",
        "recovery": f"{actor} quietly explains that they need a lighter duty. {swap} takes the patrol assignment, and {actor} settles down to rest in camp.",
        "hunting practice": f"{actor} explains that they wanted a chance to practice their hunting. They leave to hunt while {swap} takes the border duty.",
        "border duty": f"{actor} explains that they would rather take the border patrol, where their fighting skills may be useful. {swap} takes the hunting duty instead.",
        "rest before patrol": f"{actor} quietly asks for a little time in camp before heading out. {swap} joins the earlier patrol, leaving {actor} on the later shift.",
    }
    return prefix + endings[choice["reason"]]


def publish(value, game, owner, factory, shown=None, signature=None, *, rng=random):
    if not owned(value) or set(value) != {
        "source",
        "observer",
        "requester",
        "replacement",
    }:
        return False
    actors = [
        owner.all_cats.get(value[key])
        for key in ("observer", "requester", "replacement")
    ]
    if any(cat is None for cat in actors) or len({cat.ID for cat in actors}) != 3:
        return False
    observer, requester, replacement = actors
    group = current_group(observer, game.clan)
    if (
        observer is not game.clan.your_cat
        or not present(observer, owner, game)
        or str(observer.status.rank) != "deputy"
        or observer.status.is_shunned(group)
        or any(current_group(cat, game.clan) != group for cat in actors)
        or not role_allowed(requester, {MARKER: "requester"}, owner, game)
        or not role_allowed(replacement, {MARKER: "replacement"}, owner, game)
    ):
        return False
    uid = f"patrol_switch|{tick(game)}|{requester.ID}"
    beginning = history(requester)
    if beginning.get("brook_patrol_motive_moon") == game.clan.age or any(
        row.get("key") == uid for row in beginning.get("brook_life_events", ())
    ):
        return False
    choice = plan(observer, requester, replacement, owner, game)
    partner = owner.all_cats.get(choice["other_id"])
    participants = [*actors, *([partner] if partner is not None else [])]
    graph = Graph()
    graph.visit(game.cur_events_list)
    graph.visit(shown)
    for cat in participants:
        graph.object(cat.history)
    stream, saved = rng.getstate(), _saved()
    try:
        text = rendered(requester, replacement, partner, choice)
        observer_name = escape(str(observer.name))
        requester_name, replacement_name = (
            escape(str(requester.name)),
            escape(str(replacement.name)),
        )
        partner_name = escape(str(partner.name)) if partner is not None else None
        summary = f"{observer_name} approved a patrol-duty exchange between {requester_name} and {replacement_name}."
        private_explanation = {
            "love interest": f"{requester_name} had hoped to share a patrol with {partner_name}.",
            "trusted friend": f"{requester_name} wanted the reassurance of having {partner_name} nearby.",
            "avoid rival": f"{requester_name} had wanted a duty that kept them apart from {partner_name}.",
            "recovery": f"{requester_name} needed lighter duties while recovering.",
            "hunting practice": f"{requester_name} wanted to spend the patrol practicing their hunting.",
            "border duty": f"{requester_name} wanted to put their fighting skills to use on the border.",
            "rest before patrol": f"{requester_name} wanted a short rest in camp before the later patrol.",
        }[choice["reason"]]
        public = dict(
            ww_tick=tick(game),
            approver=observer.ID,
            requester=requester.ID,
            replacement=replacement.ID,
            before=choice["before"],
            after=choice["after"],
        )
        brook_record_life(
            participants,
            game.clan.age,
            groups(game.clan)[group].name,
            "Patrol duty exchange",
            summary,
            public,
            key=uid,
            recipients=[cat.ID for cat in participants if cat is not requester],
        )
        private = dict(choice, moon=game.clan.age, ww_tick=tick(game), private=True)
        brook_record_life(
            participants,
            game.clan.age,
            groups(game.clan)[group].name,
            "Patrol change motive",
            summary + " " + private_explanation,
            private,
            key=uid,
            recipients=[requester.ID],
        )
        requester.history.beginning["brook_patrol_motive_moon"] = game.clan.age
        requester.history.beginning["brook_patrol_motive"] = private
        event = factory(text, "alert", [cat.ID for cat in participants])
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

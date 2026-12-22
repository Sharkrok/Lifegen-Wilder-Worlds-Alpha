"""Familiar patrol partners and a chance to patch things up in camp."""

from functools import wraps

from wilder_worlds_core.affectionate_gifts import public_parents
from wilder_worlds_core.clan_cases import trusted
from wilder_worlds_core.clan_stories import _hurt
from wilder_worlds_core.hearing_jurisdiction import current_group, shunned
from wilder_worlds_core.services import history_beginning, register_optional_callbacks
from wilder_worlds_core.twoleg_food import tick

KEY = "ww_familiar_faces"


def recent(cat, other):
    records = (cat.history.beginning or {}).get(KEY, {})
    row = records.get(other.ID) if isinstance(records, dict) else None
    if (isinstance(row, dict) and type(row.get("week")) is int
            and row["week"] >= 0 and type(row.get("warm")) is bool):
        return row


def remember(cat, other, now, warm):
    records = history_beginning(cat).setdefault(KEY, {})
    if not isinstance(records, dict):
        return
    prior = recent(cat, other)
    if prior and prior["week"] >= now:
        return
    if other.ID in records and not prior:
        return
    if len(records) >= 24 and not prior:
        dated = [key for key, row in records.items()
                 if isinstance(row, dict) and type(row.get("week")) is int]
        if not dated:
            return
        del records[min(dated, key=lambda key: (records[key]["week"], key))]
    records[other.ID] = dict(week=now, warm=warm)


def observe(cls, game):
    if getattr(cls, "_ww_familiar_faces", False):
        return
    original = cls.start_interaction

    @wraps(original)
    def interact(link):
        before = link.like + link.trust + link.comfort
        count = len(link.log)
        result = original(link)
        delta = link.like + link.trust + link.comfort - before
        if delta and len(link.log) > count:
            cat, other = link.cat_from, link.cat_to
            if cat is not other and not cat.dead and not other.dead:
                remember(cat, other, tick(game), delta > 0)
        return result

    cls.start_interaction = interact
    cls._ww_familiar_faces = True


def bond(one, two, now):
    first = recent(one, two)
    if not first:
        return
    second = recent(two, one)
    if (not second or first["week"] == second["week"]
            or max(first["week"], second["week"]) > now):
        return
    for cat, other in ((one, two), (two, one)):
        hurt = _hurt(cat, other)
        if hurt and not hurt.get("answered"):
            return
    if first["warm"] and second["warm"] and trusted(one, two) and trusted(two, one):
        return "friends"
    if not first["warm"] and not second["warm"] and all(
        (edge := cat.relationships.get(other.ID)) is not None and edge.like < 0
        for cat, other in ((one, two), (two, one))
    ):
        return "rivals"


def prefer(pool, size, priority, game):
    # Only break a tie across the last open seat. Keep the lead cat in place.
    if size < 2 or len(pool) <= size or priority(pool[size - 1]) != priority(pool[size]):
        return
    anchor = pool[0]
    records = (anchor.history.beginning or {}).get(KEY)
    if not records or not isinstance(records, dict):
        return
    cutoff = priority(pool[size - 1])
    start, stop = size - 1, size + 1
    while start > 1 and priority(pool[start - 1]) == cutoff:
        start -= 1
    while stop < len(pool) and priority(pool[stop]) == cutoff:
        stop += 1
    now = tick(game)

    def order(cat):
        if cat.ID not in records:
            return 0
        return {"friends": -1, "rivals": 1}.get(bond(anchor, cat, now), 0)

    pool[start:stop] = sorted(pool[start:stop], key=order)


def choices(actor, cat, game):
    now = tick(game)
    group = current_group(actor, game.clan)
    if shunned(cat, group) or shunned(actor, group):
        return
    incident = _hurt(actor, cat)
    if (incident and incident.get("answered") == "apology"
            and incident.get("group") == group and "peace" not in incident
            and type(incident.get("apology_week")) is int and incident["apology_week"] < now
            and public_parents(actor) & public_parents(cat)
            and actor.ID in cat.relationships):
        yield ("peace", incident["week"]), "Make room", "Invite your sibling to sit beside you again."
        return
    kind = bond(actor, cat, now)
    if not kind:
        return
    last = max(recent(actor, cat)["week"], recent(cat, actor)["week"])
    if now <= last or recent(cat, actor).get("visited"):
        return
    if now - last > 12:
        return
    if kind == "friends":
        yield ("friends", last), "Save a spot", "Spend a quiet moment with your friend."
    else:
        yield ("rivals", last), "Call a truce", "See if you can get through a meal without arguing."


def respond(actor, cat, game, action):
    now = tick(game)
    link = cat.relationships[actor.ID]
    if action == "peace":
        accepted = link.trust >= 0 and link.like >= 0
        _hurt(actor, cat)["peace"] = dict(week=now, accepted=accepted)
        line = ("Move over a whisker. You always take up the whole spot." if accepted
                else "I heard your apology. I'm still sore about it. Give me a little longer.")
    elif action == "friends":
        accepted = True
        line = "I was hoping you'd be here. Scoot over, I've got a story for you."
    else:
        accepted = link.trust >= 0
        line = ("Fine. Just for today, mind you." if accepted
                else "I'd rather sit on the other side of camp, thanks.")
    if accepted:
        link.comfort = min(100, link.comfort + 2)
        remember(cat, actor, now, True)
    if (record := recent(cat, actor)) is not None:
        record["visited"] = True
    history_beginning(actor)["ww_last_conversation"] = now
    return f'{cat.name} says, "{line}"'


def register(game):
    from scripts.cat_relations.relationship import Relationship

    from . import border_friends

    from . import family_plans
    observe(Relationship, game)
    register_optional_callbacks(game, {
        "native.social.family.request": family_plans.request,
        "native.social.family.contact": family_plans.external,
        "native.social.border.invite": border_friends.invitation,
        "native.social.border.choices": border_friends.conversations,
        "native.social.border.tell": border_friends.confide,
        "native.social.familiar.prefer": prefer,
        "native.social.familiar.choices": choices,
        "native.social.familiar.respond": respond,
    })

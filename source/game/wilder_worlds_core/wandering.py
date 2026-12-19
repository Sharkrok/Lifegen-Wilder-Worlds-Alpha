from functools import wraps
from html import escape
import random

from .clan_relations import groups
from .departure_rules import permitted
from .hearing_jurisdiction import current_group, official
from .life_events import brook_record_life
from .origin_search import changing
from .sneaking import present
from .twoleg_food import tick

KEY = "ww_wandering"
DEPARTURE = "gen_death_doubledisappearance_any1"
PROPOSAL = "gen_misc_any_misc9"
REFLECTION = "gen_misc_any_traitmisc1"
SOURCES = frozenset(("reflection", "proposal", "discontent", "departure"))


def read(cat, game):
    row = (cat.history.beginning or {}).get(KEY)
    if row is None:
        return None
    fields = {
        "schema",
        "group",
        "started",
        "last_tick",
        "last_hint",
        "hints",
        "score",
        "stage",
        "left_at",
        "companions",
        "source",
    }
    now = tick(game)
    if (
        not isinstance(row, dict)
        or set(row) != fields
        or type(row["schema"]) is not int
        or row["schema"] != 1
        or row["group"] not in groups(game.clan)
        or any(
            type(row[k]) is not int
            for k in ("started", "last_tick", "last_hint", "hints", "score")
        )
        or not 0 <= row["started"] <= row["last_hint"] <= row["last_tick"] <= now
        or row["hints"] < 1
        or not 0 <= row["score"] <= 100
        or row["stage"] not in ("considering", "settled", "left")
        or (row["stage"] == "left") != (row["left_at"] is not None)
        or row["left_at"] is not None
        and (
            type(row["left_at"]) is not int
            or not row["started"] <= row["left_at"] <= now
        )
        or row["source"] not in SOURCES
        or not isinstance(row["companions"], list)
        or any(
            not isinstance(i, str) or not i or i == cat.ID for i in row["companions"]
        )
        or len(row["companions"]) != len(set(row["companions"]))
    ):
        raise ValueError("The saved wandering inclination needs review")
    return row


def unhappy(cat, owner, game):

    group = current_group(cat, game.clan)
    if group is None:
        return None
    for role in ("leader", "deputy"):
        leader = official(owner, game.clan, group, role)
        relation = (
            cat.relationships.get(leader.ID)
            if leader is not None and leader is not cat
            else None
        )
        if relation is not None and (
            (relation.like <= -40 and relation.trust <= -30)
            or (relation.trust <= -50 and relation.respect <= -30)
        ):
            return dict(kind="leadership", responsible=leader.ID, group=group)
    for row in reversed(
        (cat.history.beginning or {}).get("ww_leader_injury_reactions", ())
    ):
        source = row.get("source") or {}
        date = source.get("clock")
        responsible = owner.all_cats.get(row.get("responsible"))
        relation = cat.relationships.get(row.get("responsible"))
        if (
            isinstance(date, list)
            and len(date) == 2
            and all(type(v) is int for v in date)
            and date[0] >= 0
            and 0 <= date[1] < 4
            and 0 <= tick(game) - (4 * date[0] + date[1]) <= 16
            and row.get("injuries")
            and responsible is not None
            and current_group(responsible, game.clan) == group
            and relation is not None
            and relation.trust <= -20
            and relation.comfort <= -20
        ):
            return dict(kind="recent_injury", responsible=responsible.ID, group=group)
    return None


def reciprocal_mates(a, b):
    return b.ID in a.mate and a.ID in b.mate


def close(a, b):
    first, second = a.relationships.get(b.ID), b.relationships.get(a.ID)
    return (
        first is not None
        and second is not None
        and all(
            r.like >= 60 and r.trust >= 50 and r.comfort >= 40 for r in (first, second)
        )
    )


def bond(a, b, game):
    if a is b:
        return None
    same = current_group(a, game.clan) == current_group(b, game.clan)
    if reciprocal_mates(a, b):
        return "mates" if same else "cross_clan_mates"
    if not same or not close(a, b):
        return None
    parents = lambda c: {i for i in (c.parent1, c.parent2, *c.adoptive_parents) if i}
    if a.ID in parents(b) or b.ID in parents(a):
        return "family"
    if parents(a) & parents(b):
        return "siblings"
    return "friends" if min(a.moons, b.moons) >= 6 else None


def available(cat, owner, game):
    return (
        present(cat, owner, game)
        and permitted(cat, game.clan)
        and cat.moons >= 1
        and not cat.not_working()
    )


def pair(a, b, owner, game):
    return (
        a is not None
        and b is not None
        and available(a, owner, game)
        and available(b, owner, game)
        and max(a.moons, b.moons) >= 12
        and bond(a, b, game) is not None
        and unhappy(a, owner, game) is not None
        and unhappy(b, owner, game) is not None
    )


def candidates(event, cats, actor, owner, game):
    if event.event_id not in (DEPARTURE, PROPOSAL):
        return cats

    return [
        cat
        for cat in cats
        if pair(actor, cat, owner, game)
        for _ in range(
            6
            if reciprocal_mates(actor, cat)
            else 2
            if bond(actor, cat, game) in ("family", "siblings")
            else 1
        )
    ]


def allowed(event, actor, partner, owner, game):
    if event.event_id not in (DEPARTURE, PROPOSAL):
        return True
    if not available(actor, owner, game) or unhappy(actor, owner, game) is None:
        return False
    if partner is not None:
        return pair(actor, partner, owner, game)
    return any(
        pair(actor, cat, owner, game)
        for cat in owner.all_cats.values()
        if current_group(cat, game.clan) == current_group(actor, game.clan)
    )


def _new(cat, game, source):
    now = tick(game)
    return dict(
        schema=1,
        group=current_group(cat, game.clan),
        started=now,
        last_tick=now,
        last_hint=now,
        hints=1,
        score=20,
        stage="considering",
        left_at=None,
        companions=[],
        source=source,
    )


def _store(cat, row):
    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[KEY] = row


def _history(cats, game, text, source, *, recipients=None, details=None):
    homes = {cat.ID: current_group(cat, game.clan) for cat in cats}
    brook_record_life(
        cats,
        game.clan.age,
        groups(game.clan)[next(iter(homes.values()))].name,
        "Wandering inclination",
        text,
        dict(ww_tick=tick(game), source=source, **(details or {})),
        key=f"wandering|{source}|{tick(game)}|" + "|".join(cat.ID for cat in cats),
        recipients=recipients,
        observers=recipients,
    )


def hint(cat, owner, game, source, *, rng=random):
    if source not in SOURCES or not available(cat, owner, game) or cat.moons < 6:
        return False
    row = read(cat, game)
    now, group = tick(game), current_group(cat, game.clan)
    continuing = row is not None and row["group"] == group and row["stage"] != "left"
    if continuing and row["last_hint"] == now:
        return False
    with changing(owner, game, rng):
        if continuing:
            row.update(
                last_hint=now,
                last_tick=now,
                hints=row["hints"] + 1,
                score=min(100, row["score"] + 20),
                stage="considering",
                source=source,
            )
        else:
            row = _new(cat, game, source)
        _store(cat, row)
        _history(
            [cat],
            game,
            f"{escape(str(cat.name))} is considering a life outside the Clan, "
            "but has not decided to leave.",
            source,
            recipients=[cat.ID],
        )
    return True


def _foreign_mate(cat, owner, game):
    return any(
        other is not None
        and not other.dead
        and not other.faded
        and current_group(other, game.clan) is not None
        and current_group(other, game.clan) != current_group(cat, game.clan)
        and reciprocal_mates(cat, other)
        for other in (owner.all_cats.get(i) for i in cat.mate)
    )


def change_per_week(cat, owner, game):
    distress = unhappy(cat, owner, game)
    pressure = 6 if distress else 3 if _foreign_mate(cat, owner, game) else -5

    friends = sum(
        1
        for other in owner.all_cats.values()
        if other is not cat
        and current_group(other, game.clan) == current_group(cat, game.clan)
        and close(cat, other)
        and unhappy(other, owner, game) is None
    )
    return pressure - min(6, friends * 2)


def dependents(planned, owner, game):
    result = list(planned)
    for child in owner.all_cats.values():
        if child in result or not present(child, owner, game) or child.moons >= 6:
            continue
        home = current_group(child, game.clan)
        parents = [
            owner.all_cats.get(i)
            for i in (child.parent1, child.parent2, *child.adoptive_parents)
            if i
        ]
        carers = [
            p for p in parents if p is not None and current_group(p, game.clan) == home
        ]
        if carers and all(p in result for p in carers):
            if child.not_working() or not permitted(child, game.clan):
                return None
            result.append(child)
    return result


def new_home(cat, owner, game):
    from .clan_relations import score
    group = current_group(cat, game.clan)
    if not group or str(cat.status.rank) != "warrior" or getattr(cat, "apprentice", ()):
        return None
    for cid in cat.mate:
        mate = owner.all_cats.get(cid)
        destination = current_group(mate, game.clan)
        if (destination and destination != group and reciprocal_mates(cat, mate)
                and available(mate, owner, game) and score(game.clan, group, destination) >= 15
                and not cat.status.is_exiled(destination)
                and not cat.status.is_shunned(destination)):
            return destination
    return None


def depart(cats, owner, game, *, rng=random, join=None):
    if not cats or any(not available(cat, owner, game) for cat in cats):
        return False
    if len(cats) > 1 and any(not pair(cats[0], cat, owner, game) for cat in cats[1:]):
        return False
    members = dependents(cats, owner, game)
    if members is None or game.clan.your_cat in members:
        return False
    if join and (len(members) != 1 or new_home(cats[0], owner, game) != join):
        return False
    from scripts.cat.enums import CatRank, CatSocial, CatGroup

    homes = {cat.ID: current_group(cat, game.clan) for cat in members}
    viewer_home = current_group(game.clan.your_cat, game.clan)
    with changing(owner, game, rng):
        social, destination = rng.choice(
            (
                (CatSocial.LONER, CatGroup.LONER_GROUP_ID),
                (CatSocial.LONER, CatGroup.LONER_GROUP_ID),
                (CatSocial.ROGUE, CatGroup.ROGUE_GROUP_ID),
                (CatSocial.KITTYPET, CatGroup.HOUSEHOLD_ID),
            )
        )
        if join:
            destination = join
        now = tick(game)
        for cat in members:
            row = read(cat, game)
            if row is None or row["group"] != homes[cat.ID] or row["stage"] == "left":
                row = _new(cat, game, "departure")
            row.update(
                stage="left",
                left_at=now,
                last_tick=now,
                companions=[c.ID for c in members if c is not cat],
            )
            _store(cat, row)

        names = ", ".join(escape(str(c.name)) for c in members)
        text = (
            names
            + (" chooses" if len(members) == 1 else " choose")
            + f" life outside the Clans and leave"
            + ("s" if len(members) == 1 else "")
            + f" to live as {'a ' if len(members) == 1 else ''}{social}"
            + ("s" if len(members) > 1 else "")
            + "."
        )
        if join:
            name = str(groups(game.clan)[join].name).removesuffix("Clan")
            text = f"{names} leaves to live with their mate in {escape(name)}Clan."
        _history(
            members,
            game,
            text,
            "departure",
            recipients=[c.ID for c in members],
            details=dict(
                homes=homes,
                destination=str(destination),
                dependents=[c.ID for c in members if c not in cats],
            ),
        )
        for cat in members:
            if str(cat.status.rank) in ("leader", "deputy"):
                if cat.rank_change(CatRank.WARRIOR, new_thought=False) is False:
                    raise ValueError(
                        "The departing cat could not vacate their Clan office"
                    )
            if join:
                cat.status.add_to_group(destination, age=cat.age)
                cat.in_camp = True
                if current_group(cat, game.clan) != destination:
                    raise ValueError("The new Clan could not accept this cat.")
            else:
                cat.leave_clan(social, destination)
                cat.in_camp = False
        from . import neighbor_life

        world = neighbor_life.read(game.clan)
        local_notice = None
        for group in sorted(set(homes.values())):
            local = [c for c in members if homes[c.ID] == group]
            public = (
                ", ".join(escape(str(c.name)) for c in local)
                + (" has" if len(local) == 1 else " have")
                + " left the Clan to live outside its borders."
            )
            if join:
                public = text
            neighbor_life._event(
                world, now, "voluntary_departure", [group, join] if join else [group], local, public, public=True
            )
            if group == viewer_home:
                local_notice = (public, [c.ID for c in local])
        neighbor_life.write(game.clan, world)
        if join and viewer_home in (join, *homes.values()):
            local_notice = (text, [c.ID for c in members])
        if local_notice is not None or game.clan.your_cat in members:
            from scripts.event_class import Single_Event

            visible, involved = (
                (text, [c.ID for c in members])
                if game.clan.your_cat in members
                else local_notice
            )
            game.cur_events_list.append(Single_Event(visible, ["misc"], involved))
    return True


def advance(game, owner, *, rng=random):
    now = tick(game)
    for cat in list(owner.all_cats.values()):
        row = read(cat, game)
        if (row is None and cat is not game.clan.your_cat and cat.mate and cat.moons >= 12 and str(cat.status.rank) == "warrior"
                and available(cat, owner, game) and _foreign_mate(cat, owner, game)
                and rng.random() < 0.03):
            hint(cat, owner, game, "discontent", rng=rng)
            continue
        if (
            row is None
            or row["stage"] == "left"
            or row["last_tick"] >= now
            or row["group"] != current_group(cat, game.clan)
            or not available(cat, owner, game)
        ):
            continue
        with changing(owner, game, rng):
            row.update(
                last_tick=now,
                score=max(
                    0, min(100, row["score"] + change_per_week(cat, owner, game))
                ),
            )
            row["stage"] = "settled" if row["score"] == 0 else "considering"
            if (
                cat is game.clan.your_cat
                or row["score"] < 80
                or now - row["started"] < 4
                or row["last_hint"] == now
                or cat.moons < 12
                or rng.random() >= 0.04
            ):
                continue
            partners = [
                other
                for other in owner.all_cats.values()
                if other is not game.clan.your_cat and pair(cat, other, owner, game)
                and (other_row := read(other, game)) is not None
                and other_row["group"] == current_group(other, game.clan)
                and other_row["stage"] == "considering"
                and other_row["score"] >= 60
                and now - other_row["started"] >= 4
                and other_row["last_hint"] < now
            ]
            weighted = [
                other
                for other in partners
                for _ in range(6 if reciprocal_mates(cat, other) else 1)
            ]
            destination = new_home(cat, owner, game) if cat.mate else None
            if destination:
                depart([cat], owner, game, rng=rng, join=destination)
            elif weighted:
                companion = rng.choice(weighted)
                planned = [cat, companion]
                for other in partners:
                    if (
                        other not in planned
                        and len(planned) < 6
                        and pair(companion, other, owner, game)
                    ):
                        planned.append(other)
                depart(planned, owner, game, rng=rng)
            elif not cat.mate and not any(
                c.moons < 6
                and cat.ID in (c.parent1, c.parent2, *c.adoptive_parents)
                and current_group(c, game.clan) == row["group"]
                for c in owner.all_cats.values()
            ):
                depart([cat], owner, game, rng=rng)


def execute(event, game, owner, native, *args, **kwargs):
    if event.event_id == DEPARTURE:
        if allowed(event, event.main_cat, event.random_cat, owner, game):
            return depart([event.main_cat, event.random_cat], owner, game)
        return None
    if event.event_id == PROPOSAL and not allowed(
        event, event.main_cat, event.random_cat, owner, game
    ):
        return None
    if event.event_id not in (PROPOSAL, REFLECTION):
        return native(*args, **kwargs)
    with changing(owner, game, random):
        previous = {id(item) for item in game.cur_events_list}
        result = native(*args, **kwargs)
        if not any(id(item) not in previous for item in game.cur_events_list):
            return result
        from .path_reflection import reason

        cause = reason(event.main_cat, owner, game)
        if event.event_id == PROPOSAL or cause not in (
            None,
            "active_professional_retraining",
            "recorded_role_intent",
        ):
            hint(
                event.main_cat,
                owner,
                game,
                "proposal" if event.event_id == PROPOSAL else "reflection",
            )
        if event.event_id == PROPOSAL:
            hint(event.random_cat, owner, game, "proposal")
        return result


def install(owner, game, cats):
    native = owner.execute_event

    @wraps(native)
    def executing(self, *args, **kwargs):
        return execute(
            self, game, cats, lambda *a, **k: native(self, *a, **k), *args, **kwargs
        )

    owner.execute_event = executing

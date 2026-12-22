from copy import deepcopy
import random
import re
from uuid import uuid4

from integration.quarter_moon.clock import Calendar

KEY = "ww_neighbor_life"
FIELD = "_ww_neighbor_life"


def clock(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def validate(value):
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("save_id"), str)
        or not value["save_id"]
        or type(value.get("sequence")) is not int
        or value["sequence"] < 0
        or not isinstance(value.get("events"), list)
        or any(
            not isinstance(value.get(key), dict)
            for key in ("seeded", "bonds", "pregnancies", "observed")
        )
        or value.get("last_tick") is not None
        and (type(value["last_tick"]) is not int or value["last_tick"] < 0)
    ):
        raise ValueError("Saved neighboring Clan life needs review")
    for row in value["events"]:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("id"), str)
            or type(row.get("tick")) is not int
            or row["tick"] < 0
            or not isinstance(row.get("kind"), str)
            or not isinstance(row.get("text"), str)
            or not isinstance(row.get("clans"), list)
            or not isinstance(row.get("cats"), list)
            or any(not isinstance(key, str) for key in row["clans"] + row["cats"])
            or type(row.get("public")) is not bool
        ):
            raise ValueError("Saved neighboring Clan event needs review")
        if "role" in row and (not isinstance(row["role"], str) or not row["role"]):
            raise ValueError("Saved neighboring Clan rank milestone needs review")
        if row["kind"] == "clan_company":
            from .neighbor_company import valid_event

            if not valid_event(row):
                raise ValueError("Saved neighboring Clan company needs review")
    return value


def read(clan):
    value = getattr(clan, FIELD, None)
    if value is None:
        value = dict(
            schema=1,
            save_id=uuid4().hex,
            last_tick=None,
            sequence=0,
            seeded={},
            events=[],
            bonds={},
            pregnancies={},
            observed={},
        )
    return deepcopy(validate(value))


def write(clan, value):
    setattr(clan, FIELD, deepcopy(validate(value)))


def save(clan, data):
    if getattr(clan, FIELD, None) is not None:
        data[KEY] = read(clan)


def restore(clan, data):
    if KEY in data:
        write(clan, data[KEY])
    elif hasattr(clan, FIELD):
        delattr(clan, FIELD)


def _pair(a, b):
    return ":".join(sorted((str(a), str(b))))


def _name(clan):
    value = str(getattr(clan, "displayname", None) or clan.name)
    return value if value.endswith("Clan") else value + "Clan"


def _event(world, tick, kind, groups, cats, text, *, public=False):
    world["sequence"] += 1
    row = dict(
        id=world["save_id"] + ":life:" + str(world["sequence"]),
        tick=tick,
        kind=kind,
        clans=sorted(set(groups)),
        cats=[str(c.ID) for c in cats],
        text=text,
        public=public,
    )
    world["events"].append(row)
    return row


def observe(world, game, cats, *, baseline=False):
    from .hearing_jurisdiction import current_group, registered

    clans = {str(c.group_ID) for c in game.clan.all_other_clans}
    old = world["observed"]
    current = {}
    tick = clock(game)
    for cat in cats.values():
        if cat.faded or getattr(cat, "example", False) or cat.moons < 0:
            continue
        group = current_group(cat, game.clan)
        previous = old.get(str(cat.ID))
        if cat.dead:
            last = cat.status.get_last_living_group()
            last = str(last) if last is not None else None
            if previous and not previous["dead"] and not baseline:
                _event(
                    world,
                    tick,
                    "death",
                    [last] if last is not None else [],
                    [cat],
                    str(cat.name) + " has died.",
                    public=registered(game.clan, last),
                )
            if previous:
                current[str(cat.ID)] = dict(previous, dead=True)
                if last is not None:
                    current[str(cat.ID)]["group"] = last
            continue
        if group not in clans:
            continue
        row = dict(
            name=str(cat.name), role=str(cat.status.rank), group=group, dead=False
        )
        current[str(cat.ID)] = row
        if (
            previous
            and not baseline
            and previous["role"] != row["role"]
            and previous["group"] == group
        ):
            role = row["role"]
            article = "an" if role[:1] in "aeiou" else "a"
            event = _event(
                world,
                tick,
                "rank",
                [group],
                [cat],
                f"{cat.name} is now {article} {role}.",
                public=True,
            )
            event["role"] = role
    world["observed"] = current


def after_week(game, owner, rng=None):

    from .neighbor_population import mentors, neighboring_rosters

    clans = {str(clan.group_ID): clan for clan in game.clan.all_other_clans}
    world = read(game.clan)
    tick = clock(game)
    if world["last_tick"] == tick:
        return []
    if world["last_tick"] is not None and world["last_tick"] > tick:
        raise ValueError("Neighboring Clan life cannot run backwards")
    before = world["sequence"]
    rng = rng or random.Random(world["save_id"] + ":neighbor-life:" + str(tick))
    native = Native(game)
    native.cats = owner.all_cats
    _birth_news(world, tick, native)
    player = game.clan.your_cat

    rosters = neighboring_rosters(owner, clans)
    for group, roster in rosters.items():
        rosters[group] = [cat for cat in roster if cat is not player]
    adults = {
        group: [cat for cat in roster if cat.moons >= 14 and _healthy(cat)]
        for group, roster in rosters.items()
    }
    contacts = []
    for group, roster in adults.items():
        if len(roster) >= 2:
            contacts.append(tuple(rng.sample(roster, 2)))
        mates = [
            (cat, owner.all_cats.get(str(key)))
            for cat in roster
            for key in cat.mate
            if str(cat.ID) < str(key)
            and str(key) in owner.all_cats
            and owner.all_cats[str(key)] is not player
            and str(owner.all_cats[str(key)].status.group_ID) in clans
        ]
        if mates:
            contacts.append(rng.choice(mates))
    groups = [group for group in sorted(clans) if adults[group]]
    if len(groups) >= 2:
        left, right = rng.sample(groups, 2)
        contacts.append((rng.choice(adults[left]), rng.choice(adults[right])))
    continuing = dict.fromkeys(clans, 0)
    for bond in world["bonds"].values():
        if bond["secret"] or tick - bond["started"] <= 52 and bond["meetings"] < 40:
            a, b = (owner.all_cats.get(key) for key in bond["cats"])
            if (
                a is not None
                and b is not None
                and a is not player
                and b is not player
                and not a.dead
                and not b.dead
                and _healthy(a)
                and _healthy(b)
                and str(a.status.group_ID) in clans
                and str(b.status.group_ID) in clans
            ):
                pair_groups = {str(a.status.group_ID), str(b.status.group_ID)}
                if bond["secret"] or all(
                    continuing[group] < 2 for group in pair_groups
                ):
                    contacts.append((a, b))
                    for group in pair_groups:
                        continuing[group] += 1
    seen = set()
    for a, b in contacts:
        if a.dead or b.dead or _pair(a.ID, b.ID) in seen:
            continue
        seen.add(_pair(a.ID, b.ID))
        _social(world, tick, a, b, clans, native, rng)
    from .neighbor_company import advance as camp_company

    rosters = neighboring_rosters(owner, clans)
    for group, roster in rosters.items():
        mentors(owner, group, roster=roster)
    from . import camp_life, faith_reflections, war_council

    stories = camp_life.advance(world, tick, owner, game, native)
    occupied = {identifier for story in stories for identifier in story["actors"]}
    camp_company(world, tick, rosters, native, owner, game, _event, occupied=occupied)
    war_council.advance(world, tick, owner, game, native)
    faith_reflections.advance(owner, game, tick)
    observe(world, game, owner.all_cats)
    world["last_tick"] = tick
    write(game.clan, world)
    return deepcopy(world["events"][before:])


def significant_milestone(row):

    if row["kind"] in (
        "mates",
        "separation",
        "relationship_revealed",
        "betrayal",
        "secret_relationship",
    ):
        return False
    if row["kind"] != "rank":
        return True
    if "role" in row:
        return row["role"] not in ("newborn", "kitten")

    return re.fullmatch(r".+ is now (?:a|an) (?:newborn|kitten)\.", row["text"]) is None


def gathering_facts(game, facts, announced):

    world = read(game.clan)
    for row in world["events"]:
        if not row["public"] or row["tick"] > clock(game) or row["id"] in announced:
            continue
        if row["kind"] == "origin_departure":
            from scripts.cat.cats import Cat
            from .origin_search import active

            subject = Cat.all_cats.get(row["cats"][0]) if row["cats"] else None
            if subject is None or not active(subject, game):
                announced.append(row["id"])
                continue
        if not significant_milestone(row):
            continue

        prefix = {"death": "death|", "rank": "rank|", "birth": "litter|"}.get(
            row["kind"]
        )
        duplicate = prefix and any(
            fact["key"].startswith(prefix)
            and set(row["cats"]) & set(fact.get("ids", ()))
            for fact in facts
        )
        if not duplicate:
            for group in row["clans"]:
                facts.append(
                    dict(
                        group=group,
                        text=row["text"],
                        key=row["id"],
                        ids=list(row["cats"]),
                        moon=game.clan.age,
                    )
                )
        announced.append(row["id"])
    return facts


class Native:
    def __init__(self, game):
        self.game = game

    def setting(self, name):
        from scripts.clan_package.settings import get_clan_setting

        return get_clan_setting(name)

    def compatible(self, a, b):
        return a.is_potential_mate(b) and b.is_potential_mate(a)

    def relation(self, a, b):
        from scripts.cat_relations.relationship import Relationship

        key = str(b.ID)
        if key not in a.relationships:
            a.relationships[key] = Relationship(a, b)
        return a.relationships[key]

    def mate(self, a, b):
        previous = getattr(self.game, "_ww_neighbor_pair_binding", None)
        self.game._ww_neighbor_pair_binding = (str(a.ID), str(b.ID))
        try:
            return a.set_mate(b)
        finally:
            self.game._ww_neighbor_pair_binding = previous

    def breakup(self, a, b):
        a.unset_mate(b, breakup=True)

    def wound(self, cat):
        cat.get_injured("claw-wound", severity="minor")

    def conceive(self, a, b, tick):

        from integration.quarter_moon import pregnancy
        from scripts.events_module.relationship.pregnancy_events import Pregnancy_Events

        if (
            str(a.status.group_ID) == "1"
            or str(b.status.group_ID) == "1"
            or not self.compatible(a, b)
            or a.no_kits
            or b.no_kits
            or a.birth_cooldown > 0
            or b.birth_cooldown > 0
            or a.ID in self.game.clan.pregnancy_data
            or b.ID in self.game.clan.pregnancy_data
        ):
            return None
        settings = (
            self.setting("single parentage"),
            self.setting("unmated parentage"),
            self.setting("affair"),
        )
        if not all(
            Pregnancy_Events.check_if_can_have_kits(c, *settings) for c in (a, b)
        ):
            return None
        if not self.setting("same sex birth") and a.gender == b.gender:
            return None
        parent = a if self.setting("same sex birth") or a.gender == "female" else b
        other = b if parent is a else a
        parent.get_injured("pregnant", severity="minor")
        if "pregnant" not in parent.injuries:
            raise ValueError("The native pregnancy condition was not created.")
        self.game.clan.pregnancy_data[parent.ID] = dict(
            second_parent=str(other.ID),
            moons=0,
            amount=0,
            **{
                pregnancy.KEY: dict(schema=1, onset=tick, last_tick=tick, guessed=False)
            },
        )
        return str(parent.ID)


def _healthy(cat):
    group = cat.status.group_ID
    return (
        not cat.not_working()
        and not getattr(cat, "illnesses", {})
        and not getattr(cat.status, "is_lost", lambda group: False)(group)
        and not getattr(cat.status, "is_exiled", lambda group: False)(group)
    )


def _separate(bond, tick):
    bond.update(
        secret=False, revealed=False, paired=False, meetings=0,
        last_tick=tick, cooldown_until=tick + 12,
    )
    bond.pop("mate_reactions", None)


def _previously_paired(world, bond):
    if "paired" in bond:
        return bond["paired"]
    if not bond["secret"]:
        return False
    for row in reversed(world["events"]):
        if row["kind"] in ("mates", "separation", "secret_relationship") and set(
            row["cats"]
        ) == set(bond["cats"]):
            return row["kind"] != "secret_relationship"
    return False


def _encounter(a, b, warm, together, visit):
    if str(a.status.group_ID) != str(b.status.group_ID):
        if not warm:
            return f"{a.name} asks what {b.name} is doing so close to the scent line. Neither gives ground."
        if together:
            return f"{b.name} touches noses with {a.name} at the border. For a little while they have the place to themselves."
        if visit == 1:
            return f"{a.name} and {b.name} trade names across the scent line. By the time they part, they’re both purring."
        return f"{a.name} spots {b.name} across the border. They walk a little way together, a tail-length apart."
    if not warm:
        return f"{b.name} cuts in while {a.name} is talking. {a.name} gets up and leaves."
    if together:
        return f"{a.name} leans against {b.name} and purrs as {b.name} smooths the fur between their ears."
    if visit % 2:
        return f"{a.name} makes room for {b.name} in the sun. They’re still talking when the shade reaches them."
    return f"{b.name} flicks a bit of moss at {a.name}. It comes straight back, and soon they’re both laughing."


def _social(world, tick, a, b, clans, native, rng):
    from .social_residence import border_service, home_mate_reactions

    groups = [str(a.status.group_ID), str(b.status.group_ID)]
    together = str(b.ID) in a.mate and str(a.ID) in b.mate
    current = world["bonds"].get(_pair(a.ID, b.ID))
    if current and not together and _previously_paired(world, current):
        _separate(current, tick)
        return
    if groups[0] != groups[1]:
        managed = border_service(native.game, "managed-courtship")
        if managed and managed(a, b):
            if current and current["secret"]:
                _separate(current, tick)
            return
    if a is b or a.dead or b.dead or not _healthy(a) or not _healthy(b) or not native.compatible(a, b):
        return
    ab, ba = native.relation(a, b), native.relation(b, a)
    bond = world["bonds"].setdefault(
        _pair(a.ID, b.ID),
        dict(
            cats=[str(a.ID), str(b.ID)],
            meetings=0,
            last_tick=None,
            secret=False,
            revealed=False,
            started=tick,
            cooldown_until=tick,
        ),
    )
    if bond["last_tick"] == tick:
        return
    bond["meetings"] += 1
    bond["last_tick"] = tick
    bond["paired"] = together
    warm = rng.random() < 0.8
    scene = _encounter(a, b, warm, together, bond["meetings"])
    for rel in (ab, ba):
        rel.log.append(scene)
        rel.like += 2 if warm else -3
        rel.trust += 1 if warm else -2
        if warm:
            rel.romance += 2
    if (
        together
        and min(ab.trust, ba.trust) < -20
        and tick >= bond["cooldown_until"]
        and rng.random() < 0.1
    ):
        native.breakup(a, b)
        _separate(bond, tick)
        _event(
            world,
            tick,
            "separation",
            groups,
            [a, b],
            f"{a.name} and {b.name} have separated after weeks of arguments.",
            public=True,
        )
        return
    if (
        not together
        and not bond["secret"]
        and tick >= bond["cooldown_until"]
        and bond["meetings"] >= 3
    ):
        existing = [
            m
            for c, other in ((a, b), (b, a))
            for m in c.mate
            if str(m) != str(other.ID)
            and (mate := native.cats.get(str(m))) is not None
            and not mate.dead and not mate.faded and c.ID in mate.mate
        ]
        affair = bool(existing)
        allowed = not affair or native.setting("affair")
        if (
            allowed
            and min(ab.romance, ba.romance) >= 20
            and min(ab.trust, ba.trust) >= 10
            and rng.random() < 0.08
        ):
            bond["revealed"] = False
            bond.pop("mate_reactions", None)
            if affair:
                bond["secret"] = True
                _event(
                    world,
                    tick,
                    "secret_relationship",
                    groups,
                    [a, b],
                    f"{a.name} and {b.name} have begun meeting in secret.",
                )
            else:
                native.mate(a, b)
                together = bond["paired"] = True
                bond["secret"] = groups[0] != groups[1]
                _event(
                    world,
                    tick,
                    "mates",
                    groups,
                    [a, b],
                    f"{a.name} of {_name(clans[groups[0]])} and {b.name} of {_name(clans[groups[1]])} have become mates.",
                    public=not bond["secret"],
                )
            bond["cooldown_until"] = tick + 8
    if (
        bond["secret"]
        and not bond["revealed"]
        and tick >= bond["cooldown_until"]
        and rng.random() < 0.04
    ):
        bond["revealed"] = True
        where = "both camps" if groups[0] != groups[1] else "camp"
        news = "are mates" if together else "have been meeting in secret"
        _event(
            world, tick, "relationship_revealed", groups, [a, b],
            f"Word reaches {where} that {a.name} and {b.name} {news}.",
            public=True,
        )
        for cats, text, details in home_mate_reactions(
            a, b, native.cats, native.game, bond.setdefault("mate_reactions", {}),
            promised=together,
        ):
            row = _event(world, tick, "betrayal", groups, cats, text, public=False)
            row.update(details)
    willing = together or bond["secret"] and native.setting("affair")
    if (
        willing
        and tick >= bond["cooldown_until"]
        and _healthy(a)
        and _healthy(b)
        and rng.random() < 0.025
    ):
        pregnant = native.conceive(a, b, tick)
        if pregnant is not None:
            world["pregnancies"][pregnant] = dict(
                parents=[str(a.ID), str(b.ID)],
                onset=tick,
                secret=bond["secret"] and not bond["revealed"],
                clans=groups,
                known_kits=sorted(
                    str(c.ID)
                    for c in native.cats.values()
                    if pregnant
                    in (str(getattr(c, "parent1", "")), str(getattr(c, "parent2", "")))
                ),
            )
            bond["cooldown_until"] = tick + 33
            _event(
                world,
                tick,
                "pregnancy",
                groups,
                [a, b],
                f"{native.cats[pregnant].name} is expecting kits.",
                public=not world["pregnancies"][pregnant]["secret"],
            )


def _birth_news(world, tick, native):
    for identifier, row in list(world["pregnancies"].items()):
        if identifier in native.game.clan.pregnancy_data:
            continue
        parent = native.cats.get(identifier)
        kits = [
            c
            for c in native.cats.values()
            if not c.dead
            and str(c.ID) not in row["known_kits"]
            and identifier
            in (str(getattr(c, "parent1", "")), str(getattr(c, "parent2", "")))
        ]
        if kits:
            _event(
                world,
                tick,
                "birth",
                row["clans"],
                [parent, *kits] if parent else kits,
                f"{parent.name if parent else 'A neighboring cat'} has welcomed "
                + ", ".join(str(c.name) for c in kits)
                + ".",
                public=True,
            )
        elif parent is not None and not parent.dead:
            _event(
                world,
                tick,
                "pregnancy_ended",
                row["clans"],
                [parent],
                f"{parent.name}'s pregnancy has ended without surviving kits.",
            )
        del world["pregnancies"][identifier]

from types import SimpleNamespace

from .clan_relations import FOUNDING_GROUP, groups


KEY = "ww_resident_outsiders"
FIELD = "_ww_resident_outsiders"
ACTIONS = frozenset(("hunt", "drive", "invite", "search"))


def _validate(world, data):
    if not isinstance(data, dict):
        raise ValueError("Saved Leader Den outsider choices need review")
    neighbors = groups(world).keys() - {FOUNDING_GROUP}
    for group, record in data.items():
        if (
            group not in neighbors
            or not isinstance(record, dict)
            or not {"reputation"} <= record.keys() <= {"reputation", "choice"}
            or type(record["reputation"]) is not int
            or not 0 <= record["reputation"] <= 100
        ):
            raise ValueError("Saved outsider reputation needs review")
        if "choice" in record:
            choice = record["choice"]
            if (
                not isinstance(choice, dict)
                or choice.keys() != {"cat_ID", "interaction_type", "success"}
                or not isinstance(choice["cat_ID"], str)
                or not choice["cat_ID"]
                or not isinstance(choice["interaction_type"], str)
                or choice["interaction_type"] not in ACTIONS
                or type(choice["success"]) is not bool
            ):
                raise ValueError("A saved Leader Den outsider choice needs review")
    return data


def save(world, data):
    if (records := getattr(world, FIELD, None)) is not None:
        data[KEY] = _validate(world, records)


def restore(world, data):
    if KEY in data:
        setattr(world, FIELD, _validate(world, data[KEY]))


def _record(world, group):
    return getattr(world, FIELD, {}).get(group, {"reputation": 50})


def _write(world, group, record):
    records = dict(getattr(world, FIELD, {}))
    records[group] = record
    setattr(world, FIELD, _validate(world, records))


def reputation(world, group):
    if group == FOUNDING_GROUP:
        return world.reputation
    return _record(world, group)["reputation"]


def adjust_reputation(world, group, amount):
    record = dict(_record(world, group))
    record["reputation"] = max(0, min(100, record["reputation"] + amount))
    _write(world, group, record)


def known_nearby(cat, group):
    from scripts.cat.enums import CatStanding

    if cat is None or cat.dead or cat.faded or not cat.status.is_outsider:
        return False
    if not cat.status.is_near(group):
        return False
    standing = cat.status.get_standing_with_group(group)
    return (
        cat.status.is_lost(group)
        or CatStanding.KNOWN in standing
        or CatStanding.MEMBER in standing
    )


def mark_local(cat, group, *, generated=False, known=True):

    if group is None:
        return
    from scripts.cat.enums import CatStanding

    standing = cat.status.standing_history
    if generated and FOUNDING_GROUP not in cat.status.all_groups:
        standing[:] = [row for row in standing if row["group"] != FOUNDING_GROUP]
    if not known or cat.status.is_exiled(group):
        return
    if CatStanding.KNOWN not in (cat.status.get_standing_with_group(group) or ()):
        cat.status.change_standing(CatStanding.KNOWN, group_ID=group)
    for row in standing:
        if row["group"] == group:
            row["near"] = True
            break


def eligible(cat, group, action):
    return (
        known_nearby(cat, group)
        and cat.age != "newborn"
        and action in ACTIONS
        and (
            action not in ("invite", "search")
            or (action == "search") == cat.status.is_lost(group)
        )
    )


def choice_for(world, group):
    return _record(world, group).get("choice")


def queue(game, residence, cat, action, roll):
    actor = residence.leader
    if not residence.current(game) or actor is None or not residence.member(actor):
        return False
    group = residence.group
    if not eligible(cat, group, action):
        return False
    record = dict(_record(residence.world, group))
    old = record.get("choice")
    if old and (old["cat_ID"], old["interaction_type"]) == (cat.ID, action):
        return True
    chance = record["reputation"] / 150
    if actor.not_working():
        chance /= 1.2
    if action == "search":
        chance /= 2
    record["choice"] = dict(
        cat_ID=cat.ID, interaction_type=action, success=roll() < (chance or 0.1)
    )
    _write(residence.world, group, record)
    return True


def resolve(game, owner, generate, apply, choose):
    world = game.clan
    records = getattr(world, FIELD, {})
    for group, record in records.items():
        info = record.get("choice")
        if info is None:
            continue
        target = owner.all_cats.get(info["cat_ID"])
        action = info["interaction_type"]
        if eligible(target, group, action):
            events = generate(
                cat=target,
                event_type="outsider",
                interaction_type=action,
                success=info["success"],
                clan_group=group,
                reputation=record["reputation"],
            )
            if events:
                apply(info, target, choose(events), group=group)
        remaining = dict(_record(world, group))
        remaining.pop("choice", None)
        _write(world, group, remaining)


def resident_clan(world, group):
    clan = groups(world)[group]
    return SimpleNamespace(
        displayname=clan.name,
        biome=getattr(clan, "biome", None) or world.biome,
        override_biome=getattr(clan, "override_biome", None),
    )


def welcome(cat, group, clan, world, owner):

    origin = cat.status.group_ID
    children = []
    for identifier in dict.fromkeys(cat.get_children()):
        kit = owner.all_cats.get(identifier)
        if (
            kit is not None
            and not kit.dead
            and not kit.faded
            and kit.moons < 12
            and kit.status.is_outsider
            and not kit.status.is_exiled(group)
            and (kit.status.group_ID == origin or kit.status.is_lost(group))
        ):
            children.append(kit)

    for member in (cat, *children):
        if not member.status.is_exiled(group):
            member.history.add_beginning()
        member.status.add_to_group(group, age=member.age)
        member.name.status = member.status.rank
        member.clan = str(clan.displayname)
        world.add_cat(member)
        owner.outside_cats[member.ID] = member
    from .relationship_options import retire_unmet_arrival

    for member in (cat, *children):
        retire_unmet_arrival(member, owner.all_cats, world.your_cat)
    return [kit.ID for kit in children]


def settle_rank(cat, requested=None):
    from scripts.cat.enums import CatRank

    rank = cat.status.rank
    if requested is not None:
        rank = CatRank(requested)
    elif cat.moons >= 15 and (rank.is_any_apprentice_rank() or rank.is_baby()):
        rank = {
            CatRank.MEDICINE_APPRENTICE: CatRank.MEDICINE_CAT,
            CatRank.MEDIATOR_APPRENTICE: CatRank.MEDIATOR,
            CatRank.QUEENS_APPRENTICE: CatRank.QUEEN,
        }.get(rank, CatRank.WARRIOR)
    elif cat.moons >= 6 and rank.is_baby():
        rank = CatRank.APPRENTICE
    if cat.status.rank != rank:
        cat.rank_change(rank, new_thought=False)
    cat.name.status = cat.status.rank
    cat.update_mentor()


def arrival_notice(event, invited, game, group):
    if invited:
        from .event_records import camp_announcement

        return camp_announcement(event, game, group)
    return event

from wilder_worlds_core import clan_relations

from .joining_trials import _draw

STATUSES = frozenset(
    (
        "hidden",
        "no_living_kits",
        "no_young_kits",
        "already_checked",
        "undisputed",
        "awaiting_leaders",
        "placed",
    )
)


def review(value):
    required = {"schema", "status", "mother_group", "father_group"}
    if (
        not isinstance(value, dict)
        or not required <= set(value)
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or value["status"] not in STATUSES
    ):
        raise ValueError("Unsupported saved litter custody")
    if (
        any(
            not isinstance(value[key], str) or not value[key]
            for key in ("mother_group", "father_group")
        )
        or value["mother_group"] == value["father_group"]
    ):
        raise ValueError("Unsupported saved custody Clans")
    extra = {"destination", "leader_ids"} if value["status"] == "placed" else set()
    if set(value) != required | extra:
        raise ValueError("Unsupported custody outcome fields")
    if extra:
        if value["destination"] not in (value["mother_group"], value["father_group"]):
            raise ValueError("Unsupported custody destination")
        leaders = value["leader_ids"]
        if (
            not isinstance(leaders, list)
            or len(leaders) != 2
            or any(not isinstance(key, str) or not key for key in leaders)
            or leaders[0] == leaders[1]
        ):
            raise ValueError("Unsupported custody leaders")


def already_checked(pair, kit_ids):
    if not pair.get("custody_checked"):
        return False
    litter = set(kit_ids)
    if not litter or None in litter:
        return True
    other_decision = False
    for birth in pair.get("ww_cross_births", {}).values():
        decision = birth.get("later_custody", birth.get("custody", {}))
        if decision.get("status") in ("placed", "undisputed", "already_checked"):
            if litter.intersection(birth["kit_ids"]):
                return True
            other_decision = True
    return not other_decision


def dispute(pair, kits, rng):
    if not any(not kit.dead for kit in kits):
        return "no_living_kits"
    if not pair["revealed"]:
        return "hidden"
    if already_checked(pair, (getattr(kit, "ID", None) for kit in kits)):
        return "already_checked"
    return "awaiting_leaders" if _draw(rng) < 0.45 else "undisputed"


def destination(info, rng):
    return info["mother_group"] if _draw(rng) < 0.65 else info["father_group"]


def _leader(group, actor, owner, game, rng):
    from .joining_native import receiving_leader

    leader = receiving_leader(game, group, owner)
    if (
        leader is None
        or leader.dead
        or leader.faded
        or leader.status.is_outsider
        or not leader.status.is_leader
        or str(leader.status.group_ID) != group
        or owner.all_cats.get(leader.ID) is not leader
    ):
        return None

    return leader


def apply(pair, mother, father, kits, info, owner, game, rng, *, previous=None):
    from .joining_native import _relation, _event
    from .joining_transfer import _move

    groups = {key: info[key] for key in ("mother_group", "father_group")}
    if previous is not None:
        review(previous)
        if any(previous[key] != value for key, value in groups.items()):
            raise ValueError("Saved custody Clans changed")
        if previous["status"] != "awaiting_leaders":
            return pair, previous
        outcome = dict(previous)
    else:
        outcome = dict(schema=1, status=dispute(pair, kits, rng), **groups)
    if outcome["status"] == "undisputed":
        pair["custody_checked"] = True
    if outcome["status"] != "awaiting_leaders":
        return pair, outcome
    living = [kit for kit in kits if not kit.dead]
    if not living:
        outcome["status"] = "no_living_kits"
        return pair, outcome
    living = [kit for kit in living if kit.moons < 6]
    if not living:
        outcome["status"] = "no_young_kits"
        return pair, outcome
    actor = next(
        (cat for cat in (mother, father, *living) if not cat.dead and not cat.faded),
        None,
    )
    if actor is None:
        return pair, outcome

    if "1" in groups.values() and _leader("1", actor, owner, game, rng) is None:
        return pair, outcome
    maternal = _leader(groups["mother_group"], actor, owner, game, rng)
    paternal = _leader(groups["father_group"], actor, owner, game, rng)
    if maternal is None or paternal is None:
        return pair, outcome
    target = destination(info, rng)
    for kit in living:
        _move(kit, target, owner, game)
    clan_change = clan_relations.change(
        game, groups["mother_group"], groups["father_group"], -4
    )
    receiving = clan_relations.groups(game.clan)[target]
    label = str(getattr(receiving, "displayname", None) or receiving.name)
    if not label.endswith("Clan"):
        label += "Clan"
    young = "kit" if len(living) == 1 else "kits"
    text = (
        f"{maternal.name} and {paternal.name} clash over where {mother.name} and "
        f"{father.name}’s {young} should live. In the end, the {young} will live in {label}."
    )
    if maternal is mother or paternal is father:
        from wilder_worlds_core.litter_news import joined_names

        names = joined_names([str(k.name) for k in living])
        text = (
            f"{maternal.name} and {paternal.name} each want {names} in their own nursery. "
            f"After a long argument, the leaders agree that the {young} will grow up in {label}."
        )
    leader_account = text
    actor = getattr(game.clan, "your_cat", None)
    if actor is mother or actor is father:
        from .family_plans import book, tick
        from wilder_worlds_core.litter_news import joined_names

        mate = father if actor is mother else mother
        past = book(actor).get("litters", {}).get(mate.ID)
        if past and {k.ID for k in living}.issubset(past["kits"]):
            past.update(placed=target, reunion=True, settled=True, placement_tick=tick(game),
                        deciding_leaders=[maternal.ID, paternal.ID])
        names = joined_names([str(k.name) for k in living])
        if actor is maternal or actor is paternal:
            rival = paternal if actor is maternal else maternal
            meeting = f"You and {rival.name} argue until your throat aches."
        else:
            meeting = f"{maternal.name} and {paternal.name} argue until their voices go hoarse."
        if str(actor.status.group_ID) == target:
            verdict = f"You’ll get to watch every step. How much will {mate.name} miss?"
        elif actor is mother:
            verdict = f"How will you sleep tonight without {names} tucked against your belly?"
        else:
            verdict = "You wonder how long it’ll be before you get to see your own " + young + "."
        text = f"{meeting} At last it’s settled. {names} will grow up in {label}. {verdict}"
    changes = {}
    for one, two in ((maternal, paternal), (paternal, maternal)):
        relation = _relation(one, two)
        before = relation.like, relation.trust
        relation.like = max(-100, before[0] - 15)
        relation.trust = max(-100, before[1] - 15)
        changes[one.ID] = dict(
            like=relation.like - before[0], trust=relation.trust - before[1]
        )
        relation.log.append(leader_account)
    _event(
        game,
        [mother, father, maternal, paternal, *living],
        "cross_clan_kit_custody_dispute",
        text,
        dict(
            destination=target,
            **groups,
            leader_ids=[maternal.ID, paternal.ID],
            known_to_clans=True,
            relationship_changes=changes,
            clan_relationship_change=clan_change,
        ),
        history_text=leader_account,
    )
    pair["custody_checked"] = True
    pair["custody_destination"] = target
    info["custody_destination"] = target
    for kit in living:
        kit.history.beginning["brook_cross_parentage"]["custody_destination"] = target
    outcome.update(
        status="placed", destination=target, leader_ids=[maternal.ID, paternal.ID]
    )
    return pair, outcome

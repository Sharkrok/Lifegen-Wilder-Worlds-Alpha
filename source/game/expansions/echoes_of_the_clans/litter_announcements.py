from random import Random

from wilder_worlds_core.border_kits import ARRIVAL
from wilder_worlds_core.clan_relations import groups as registered_clans
from wilder_worlds_core.litter_news import joined_names


def history(cat):
    return getattr(getattr(cat, "history", None), "beginning", None) or {}


def border_arrival(value, group, identifier, moon):
    if not isinstance(value, dict) or value.get("group") != group:
        return None
    origin, members, carer = (value.get(key) for key in ("origin", "members", "carer"))
    if (
        not isinstance(origin, str)
        or not origin.isdecimal()
        or origin == group
        or not isinstance(carer, str)
        or not carer.isdecimal()
        or not isinstance(members, list)
        or not members
        or not all(isinstance(kit, str) and kit.isdecimal() for kit in members)
        or len(set(members)) != len(members)
        or identifier not in members
        or type(value.get("raising", False)) is not bool
        or type(value.get("moon")) is not int
        or not 0 <= value["moon"] <= moon
    ):
        return None
    return value


def arrival_words(
    names,
    carers,
    leader,
    group,
    litter,
    moon,
    *,
    raising=False,
    family_origin=None,
    kit_count=1,
):
    seed = f"litter-announcement:{group}:{litter}:{moon}:{getattr(leader, 'ID', '')}"
    rng = Random(seed)
    trait = getattr(getattr(leader, "personality", None), "trait", "")
    if (
        carers
        and leader is not None
        and trait not in ("cold", "strict", "aloof", "secretive")
        and rng.randrange(3)
    ):
        if family_origin:
            young = "kit" if kit_count == 1 else "kits"
            return rng.choice(
                (
                    f"{carers} has joined us from {family_origin} with their {young}, {names}. We welcome the whole family.",
                    f"Our nursery has made room for {names}. Their parent, {carers}, came to us from {family_origin}.",
                    f"We have welcomed {carers} of {family_origin} into our Clan. Their {young}, {names}, will grow up among us.",
                )
            )
        if raising:
            return rng.choice(
                (
                    f"{carers} brought {names} to camp and will raise them in our nursery.",
                    f"{carers} will take care of {names} as their own. We’re glad to have them.",
                    f"There’s a new nest in our nursery for {names}. {carers} will raise them here.",
                )
            )
        return rng.choice(
            (
                f"{carers} brought {names} home to us. Our nursery has made room for them.",
                f"{names} came to us with {carers}. They’ve settled into the nursery.",
                f"{names} {'is' if kit_count == 1 else 'are'} safe in our nursery, thanks to {carers}.",
            )
        )
    return rng.choice(
        (
            f"We’ve taken in {names}. They’re part of our Clan now.",
            f"We’ve welcomed {names} into our nursery. They’ll grow up here with us.",
            f"We’ve made a nest for {names}. We’ll look after them.",
        )
    )


def collect(owner, game, current, old, moon, announced):
    already = set(announced)
    legacy_arrivals = {}
    for event in game.cur_events_list:
        if (
            "birth_death" in event.types
            and not getattr(event, "_brook_private_news", False)
            and " back to camp, but refused to talk about their origin."
            in str(event.text)
            and len(event.cats_involved) > 1
        ):
            carer, *participants = event.cats_involved
            carrier = current.get(carer)
            if carrier is None:
                continue
            kits = [
                identifier
                for identifier in participants
                if (kit := current.get(identifier))
                and not kit["dead"]
                and kit["group"] == carrier["group"]
                and 0 <= kit["moons"] < 6
            ]
            for kit in kits:
                legacy_arrivals[kit] = dict(
                    kind="arrival", moon=moon, members=kits, carers=[carer], parents=[]
                )

    groups = {}
    for identifier, now in current.items():
        if now["dead"] or not 0 <= now["moons"] < 6:
            continue
        cat = owner.fetch_cat(identifier)
        entry = history(cat)
        transfer = border_arrival(entry.get(ARRIVAL), now["group"], identifier, moon)
        if transfer is not None:
            litter = f"border|{transfer['origin']}|{transfer['members'][0]}|{transfer['moon']}"
            if f"litter|{now['group']}|{litter}" not in already:
                record = dict(
                    kind="arrival",
                    members=transfer["members"],
                    carers=[transfer["carer"]],
                    parents=[],
                    unexplained=transfer.get("raising", False),
                )
                _, siblings = groups.setdefault((now["group"], litter), (record, []))
                siblings.append(identifier)
            continue
        if identifier in old or "birth|" + identifier in already:
            continue
        record = entry.get("ww_litter_news") or legacy_arrivals.get(identifier)
        if not isinstance(record, dict) or identifier not in record.get("members", ()):
            if not old or now["moons"] > 1:
                continue
            record = dict(kind="unknown", members=[identifier], carers=[], parents=[])
        else:
            recorded_moon = record.get("moon")
            if type(recorded_moon) is not int or not 0 <= recorded_moon <= moon:
                continue
        key = now["group"], record["members"][0]
        _, siblings = groups.setdefault(key, (record, []))
        siblings.append(identifier)

    for (group, litter), (record, siblings) in groups.items():
        siblings = [
            identifier for identifier in record["members"] if identifier in siblings
        ]
        names = joined_names([current[identifier]["name"] for identifier in siblings])
        carer_ids = [
            identifier
            for identifier in record["carers"]
            if identifier in current
            and current[identifier]["group"] == group
            and not current[identifier]["dead"]
        ]
        carers = joined_names([current[identifier]["name"] for identifier in carer_ids])
        kind = record["kind"]
        adults = carer_ids
        if kind == "birth":
            adults = []
            if not any(
                {"brook_cross_parentage", "brook_secret_birth"}
                & history(owner.fetch_cat(identifier)).keys()
                for identifier in siblings
            ):
                adults = [
                    identifier
                    for identifier in record["parents"]
                    if identifier in current and current[identifier]["group"] == group
                ]
            if adults:
                public = [current[identifier]["name"] for identifier in adults]
                text = f"{joined_names(public)} welcomed {names} to the nursery."
            else:
                text = names + (
                    " was born into our Clan."
                    if len(siblings) == 1
                    else " were born into our Clan."
                )
        elif kind == "adoption" and carers:
            text = f"{carers} adopted {names}. They now have a home in our Clan."
        else:
            leader = next(
                (
                    owner.fetch_cat(identifier)
                    for identifier, row in current.items()
                    if row["group"] == group
                    and row["role"] == "leader"
                    and not row["dead"]
                ),
                None,
            )
            origin_group = record.get("arrival_origin")
            family_origin = None
            if (
                kind == "arrival"
                and isinstance(origin_group, str)
                and origin_group != group
                and not record.get("unexplained")
                and len(carer_ids) == 1
                and carer_ids[0] in record["parents"]
            ):
                origin = registered_clans(game.clan).get(origin_group)
                if origin is not None:
                    family_origin = str(origin.name).removesuffix("Clan") + "Clan"
            text = arrival_words(
                names,
                carers,
                leader,
                group,
                litter,
                moon,
                raising=record.get("unexplained") is True,
                family_origin=family_origin,
                kit_count=len(siblings),
            )
            if not carers or carers not in text:
                adults = []
        announced = {i: current[i]["name"] for i in siblings + adults}
        yield group, litter, siblings, text, announced

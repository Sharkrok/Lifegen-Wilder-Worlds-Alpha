from wilder_worlds_core.services import rank
from wilder_worlds_core.medicine_ceremony import NAMING
from .state import ensure, read
from .transaction import changing
from .territorial import facts as territorial_facts, public_event
from .litter_announcements import collect as collect_litters


from .death_news import episode as _death_episode, subject


def prepare(owner, game, *, auto, rng, collect_deaths, text_adjust=None):

    if not callable(collect_deaths):
        raise ValueError("Gathering news requires the native death collector")
    with changing(owner, game, rng=rng):
        saved = ensure(game, auto=auto)
        moon = game.clan.age
        collect_deaths(owner, game)
        if read(game) is not saved:
            raise ValueError("The Gathering news owner changed")
        rows = appointments(
            owner,
            game,
            saved,
            moon,
            lambda owner, game, saved, moon: territorial_facts(
                owner,
                game,
                saved,
                moon,
                lambda owner, game, saved, moon: _facts(
                    owner, game, saved, moon, text_adjust
                ),
                text_adjust,
            ),
            rng,
        )
        announced = saved.setdefault("announced_facts", [])
        from .deadlines import public_facts as council_facts

        for fact in council_facts(owner, game):
            if fact["key"] not in announced:
                rows.append(dict(fact, moon=moon))
                announced.append(fact["key"])
        pending = saved.get("pending_foreign_deaths", {})
        if not isinstance(pending, dict):
            raise ValueError("Saved foreign death news needs review")
        for key, row in pending.items():
            if (
                not isinstance(key, str)
                or not isinstance(row, dict)
                or row.get("key") != key
                or not isinstance(row.get("group"), str)
                or not isinstance(row.get("text"), str)
                or not isinstance(row.get("ids"), list)
                or any(not isinstance(i, str) or not i for i in row["ids"])
                or type(row.get("moon")) is not int
                or not 0 <= row["moon"] <= moon
            ):
                raise ValueError("Saved foreign death news needs review")
            identifier = subject(row)
            cause = owner.all_cats.get(identifier)
            token = row.get("ww_death_episode")
            if cause is not None and (
                not cause.dead or token is not None and token != _death_episode(cause)
            ):
                continue
            if key not in announced:
                if token is not None:
                    rows[:] = [fact for fact in rows if subject(fact) != identifier]
                rows.append(dict(row, moon=moon))
                announced.append(key)
        saved.pop("pending_foreign_deaths", None)
        output = []
        seen = set()
        for row in rows:
            key = row["key"]
            identifier = key.split("|")[1] if key.startswith("death|") else None
            cause = owner.all_cats.get(identifier)
            if cause is not None:
                parts = key.split("|", 2)
                retained = parts[2] if len(parts) == 3 else None
                token = row.get("ww_death_episode", retained or _death_episode(cause))
                if (identifier, token) in seen:
                    continue
                seen.add((identifier, token))
                row = dict(row, ww_death_episode=token)
            output.append(row)
        return optional_war_facts(game, output, announced)


def optional_war_facts(game, facts, announced):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "echoes-and-embers.public-war-facts"
    if runtime is not None and capability in runtime.capabilities:
        return runtime.get(capability)(facts, announced)
    return facts


def _groups(game):
    return [("1", game.clan)] + [
        (str(c.group_ID), c) for c in game.clan.all_other_clans
    ]


def snapshot(owner, game):
    groups = {g for g, c in _groups(game)}
    return {
        str(c.ID): {
            "name": str(c.name),
            "role": rank(c),
            "group": str(c.status.group_ID),
            "dead": bool(c.dead),
            "moons": c.moons,
            "illnesses": public_illnesses(c),
        }
        for c in owner.all_cats_list
        if not getattr(c, "example", False) and str(c.status.group_ID) in groups
    }


VACANCY_REASONS = {
    "death",
    "retirement",
    "exile",
    "probation",
    "leadership",
    "departure",
}


def vacancy(owner, ident, prior, current, since, moon):

    cat = owner.fetch_cat(ident)
    latest = current.get(ident)
    if (
        latest
        and not latest["dead"]
        and latest["group"] == prior["group"]
        and latest["role"] == prior["role"]
    ):
        return None
    if cat is not None:
        from wilder_worlds_core.hearings import read as hearing
        from wilder_worlds_core.hearing_jurisdiction import case_group
        from wilder_worlds_core.hearing_evidence import POLICY

        case = hearing(cat, moon)
        if (
            case
            and case_group(case) == prior["group"]
            and case.get("stage") == "resolved"
            and case.get("evidence_policy") == POLICY
            and type(case.get("decision_moon")) is int
            and since <= case["decision_moon"] <= moon
            and case.get("decision") in ("exile", "probation")
        ):
            return case["decision"]
    if latest and latest["group"] == prior["group"] and latest["role"] == "elder":
        return "retirement"
    if (
        latest
        and not latest["dead"]
        and latest["group"] == prior["group"]
        and latest["role"] == "leader"
        and prior["role"] == "deputy"
    ):
        return "leadership"
    if cat is not None and cat.dead:
        last_group = getattr(cat.status, "get_last_living_group", None)
        if not callable(last_group) or str(last_group()) == prior["group"]:
            return "death"
    if cat is not None and str(cat.status.group_ID) != prior["group"]:
        return "departure"
    return None


def vacancy_text(name, reason):
    return {
        "death": f"following {name}'s death",
        "retirement": f"following {name}'s retirement",
        "exile": f"following {name}'s exile by the Clan council",
        "probation": f"after the Clan council removed {name} from office and placed them on probation",
        "leadership": f"as {name} takes up leadership",
        "departure": f"following {name}'s departure from the Clan",
    }[reason]


def _stock_at_gathering(game):
    from wilder_worlds_core.residence_resources import clan_store_key

    # Looking up the active pile follows the player and can create a new
    # supply. Read only the stores that already belong to each Clan.
    supply = getattr(game.clan, "herb_supply", None)
    cabinets = getattr(supply, "combined_supply_dict", {})
    piles = {}
    if getattr(game.clan, "game_mode", None) in ("expanded", "cruel season"):
        piles = getattr(getattr(game.clan, "freshkill_pile", None), "pile", {})
    stock = {}
    for group, _ in _groups(game):
        key = clan_store_key(group)
        current = {}
        if key in cabinets:
            cabinet = cabinets[key]
            stored, gathered = cabinet["storage"], cabinet["collected"]
            current["herbs"] = sorted(
                name for name in stored.keys() | gathered.keys()
                if sum(stored.get(name, ())) + gathered.get(name, 0) > 0
            )
        elif group == "1" and supply is None:
            legacy = getattr(game.clan, "herbs", None)
            if isinstance(legacy, dict):
                current["herbs"] = sorted(
                    name for name, amount in legacy.items()
                    if type(amount) in (int, float) and amount > 0
                )
        if key in piles and piles[key]:
            current["prey"] = any(amount > 0 for amount in piles[key].values())
        if current:
            stock[group] = current
    return stock


def _resource_news(game, state, moon, add):
    previous = state.get("supply_snapshot", {})
    if "supply_snapshot" not in state and "herb_snapshot" in state:
        previous = {"1": {"herbs": [
            herb for herb, count in state["herb_snapshot"].items() if count > 0
        ]}}
    current = _stock_at_gathering(game)
    for group, stock in current.items():
        before = previous.get(group, {})
        if before.get("prey") and stock.get("prey") is False:
            add(group, "The fresh-kill pile is empty.", f"prey|{group}|{moon}")
        if "herbs" not in stock:
            continue
        missing = sorted(set(before.get("herbs", ())) - set(stock["herbs"]))
        if not missing:
            continue
        herbs = [name.replace("_", " ") for name in missing]
        names = herbs[0] if len(herbs) == 1 else ", ".join(herbs[:-1]) + " and " + herbs[-1]
        # Keep the old home Clan keys so an existing announcement stays read.
        group_key = "" if group == "1" else group + "|"
        add(group, f"The medicine den has run out of {names}.",
            f"herb|{group_key}{','.join(missing)}|{moon}")
    state["supply_snapshot"] = current
    state.pop("herb_snapshot", None)


def _facts(owner, game, state, moon, text_adjust):
    import re, html, hashlib

    current = snapshot(owner, game)
    old = state.get("fact_snapshot", {})
    facts = []
    seen = state.setdefault("announced_facts", [])

    def add(group, text, key, ids=()):
        if key.startswith(("ill|", "recovered|")):
            return
        if key not in seen:
            facts.append(
                {
                    "group": group,
                    "text": text,
                    "key": key,
                    "ids": list(ids),
                    "moon": moon,
                }
            )
            seen.append(key)

    for ident, prior in old.items():
        cat = owner.fetch_cat(ident)
        last_group = getattr(
            getattr(cat, "status", None), "get_last_living_group", None
        )
        member_group = (
            str(last_group())
            if callable(last_group)
            else str(getattr(getattr(cat, "status", None), "group_ID", ""))
        )
        if (
            cat
            and cat.dead
            and (not prior["dead"])
            and (member_group == prior["group"])
        ):
            add(prior["group"], prior["name"] + " has died.", "death|" + ident, [ident])
    for ident, now in current.items():
        prior = old.get(ident)
        if now["dead"]:
            continue
        if now["role"] == "medicine cat":
            naming = medicine_naming(owner.fetch_cat(ident))
            named_moon = naming.get("moon") if naming else None
            if type(named_moon) is int and 0 <= named_moon <= moon:
                add(
                    now["group"],
                    naming_text(now["name"], naming),
                    f"rank|{ident}|medicine cat|{named_moon}",
                    [ident, naming["healer"]],
                )
                continue
        if prior and prior["role"] != now["role"]:
            role = now["role"]
            article = "an " if role[:1].lower() in "aeiou" else "a "
            if role not in (
                "apprentice",
                "medicine cat apprentice",
                "mediator apprentice",
                "warrior",
                "medicine cat",
                "mediator",
                "elder",
                "leader",
                "deputy",
            ):
                continue
            reason = ""
            participants = [ident]
            if role in ("leader", "deputy", "medicine cat"):
                predecessors = [
                    (i, p)
                    for i, p in old.items()
                    if p["group"] == now["group"]
                    and p["role"] == role
                    and i != ident
                    and not p["dead"]
                ]
                causes = []
                for former, p in predecessors:
                    cause = vacancy(
                        owner,
                        former,
                        p,
                        current,
                        state.get("fact_snapshot_moon", 0),
                        moon,
                    )
                    if cause:
                        name = (
                            current[former]["name"]
                            if cause == "leadership"
                            else p["name"]
                        )
                        causes.append(vacancy_text(name, cause))
                        participants.append(former)
                if causes:
                    reason = " " + "; ".join(causes)
                elif prior["role"] in ("apprentice", "medicine cat apprentice"):
                    reason = " after completing their training"
                else:
                    reason = "; the reason for the appointment has not been recorded"
            add(
                now["group"],
                now["name"] + " is now " + article + role + reason + ".",
                "rank|" + ident + "|" + role + "|" + str(moon),
                participants,
            )
        if prior:
            for illness in set(now["illnesses"]) - set(prior["illnesses"]):
                add(
                    now["group"],
                    now["name"] + " is being treated for " + illness + ".",
                    "ill|" + ident + "|" + illness + "|" + str(moon),
                    [ident],
                )
            for illness in set(prior["illnesses"]) - set(now["illnesses"]):
                add(
                    now["group"],
                    now["name"] + " has recovered from " + illness + ".",
                    "recovered|" + ident + "|" + illness + "|" + str(moon),
                    [ident],
                )
    for group, litter, kittens, text in collect_litters(
        owner, game, current, old, moon, seen
    ):
        add(group, text, "litter|" + group + "|" + litter, kittens)
        seen.extend(
            "birth|" + kitten for kitten in kittens if "birth|" + kitten not in seen
        )
    for e in game.cur_events_list:
        if not public_event(e):
            continue
        text = html.unescape(re.sub("<[^>]*>", "", str(e.text)))
        if "m_c" in text or "{PRONOUN/" in text:
            if text_adjust is None:
                continue
            involved = [
                owner.fetch_cat(i) for i in getattr(e, "cats_involved", []) or []
            ]
            main = next(
                (c for c in involved if c and c.dead),
                next((c for c in involved if c), None),
            )
            if main is None:
                continue
            text = text_adjust(owner, text, main_cat=main, clan=game.clan)
            if "m_c" in text or "{PRONOUN/" in text:
                continue
        if re.search(
            "\\b(secret|private|hidden|affair|dark forest|gathering)\\b", text, re.I
        ):
            continue
        kinds = set(getattr(e, "types", []) or [])
        if kinds & {"birth_death", "ceremony", "health"}:
            continue
        if re.search(
            "\\b(recovered|being treated|grief|heartbroken|mourners|cold fur)\\b",
            text,
            re.I,
        ):
            continue
        relevant = bool(
            re.search(
                "\\b(outbreak|epidemic|shortage|starvation|herb supply|flood|border dispute|trespass)\\b",
                text,
                re.I,
            )
        )
        if relevant:
            key = "feed|" + hashlib.sha256((str(moon) + text).encode()).hexdigest()[:20]
            add("1", text, key, getattr(e, "cats_involved", []))
    _resource_news(game, state, moon, add)
    state["fact_snapshot"] = current
    state["fact_snapshot_moon"] = moon
    return facts


def public_illnesses(cat):
    excluded = {
        "grief stricken",
        "heartbroken",
        "fleas",
        "ticks",
        "tick infestation",
        "running nose",
        "runny nose",
        "anxiety",
        "depression",
        "shock",
        "trauma",
        "stress",
        "panic attacks",
    }
    return sorted(
        (
            name
            for name, data in (getattr(cat, "illnesses", {}) or {}).items()
            if name.lower().replace("-", " ") not in excluded
            and (not (isinstance(data, dict) and data.get("severity") == "minor"))
        )
    )


def medicine_naming(cat):
    if cat is not None:
        record = (cat.history.beginning or {}).get(NAMING)
        if isinstance(record, dict) and all(
            isinstance(record.get(key), str) and record[key]
            for key in ("healer", "healer_name", "name")
        ):
            return record
    return None


def naming_text(name, record):
    return f"{name} is now a medicine cat and was named by {record['healer_name']}."


def appointments(owner, game, state, moon, native, rng):
    old = state.get("fact_snapshot", {})
    former = state.setdefault("public_former_leaders", {})
    current = snapshot(owner, game)
    for ident, row in old.items():
        if row["role"] == "leader" and not row["dead"]:
            cause = vacancy(
                owner, ident, row, current, state.get("fact_snapshot_moon", 0), moon
            )
            if cause:
                former[row["group"]] = {
                    "id": ident,
                    "name": row["name"],
                    "moon": moon,
                    "reason": cause,
                }
    facts = native(owner, game, state, moon)
    for fact in facts:
        if not fact["key"].startswith("rank|"):
            continue
        cat = owner.fetch_cat(fact["ids"][0])
        if not cat:
            continue
        role = str(getattr(cat.status.rank, "value", cat.status.rank))
        naming = medicine_naming(cat) if role == "medicine cat" else None
        if naming and "moon" not in naming and naming["name"] == str(cat.name):
            fact["text"] = naming_text(str(cat.name), naming)
            fact["ids"] = [str(cat.ID), naming["healer"]]
        elif role == "leader" and "has not been recorded" in fact["text"]:
            previous = former.get(fact["group"])
            if previous and previous["id"] != str(cat.ID):
                cause = previous.get("reason", "death")
                fact["text"] = (
                    str(cat.name)
                    + " has become the Clan's new leader "
                    + vacancy_text(previous["name"], cause)
                    + "."
                )
                fact["ids"].append(previous["id"])
            else:
                fact["text"] = str(cat.name) + " has become the Clan's new leader."
        elif role == "deputy" and "has not been recorded" in fact["text"]:
            fact["text"] = str(cat.name) + " has been chosen as deputy."
        elif role == "medicine cat" and "has not been recorded" in fact["text"]:
            fact["text"] = (
                str(cat.name)
                + " has taken up the duties of a medicine cat to care for the Clan."
            )

    for group in list(former):
        if any(
            not row["dead"] and row["role"] == "leader" and row["group"] == group
            for row in current.values()
        ):
            former.pop(group)
    manual = {}
    for fact in facts:
        if not fact["key"].startswith("rank|"):
            continue
        cat = owner.fetch_cat(fact["ids"][0])
        rows = (
            (cat.history.beginning or {}).get("brook_manual_roles", []) if cat else []
        )
        if any(
            (
                r["moon"] == moon
                and r.get("group", fact["group"]) == fact["group"]
                and r["to"] == str(getattr(cat.status.rank, "value", cat.status.rank))
                for r in rows
            )
        ):
            manual.setdefault(fact["group"], []).append(fact)
    for group, changes in manual.items():
        if (
            len({f["ids"][0] for f in changes}) >= 4
            and len({f["key"].split("|")[2] for f in changes}) >= 3
            and rng.randrange(10) == 0
        ):
            facts.append(
                {
                    "group": group,
                    "text": rng.choice(
                        [
                            "Much has changed within our Clan this moon, and we are finding our footing together.",
                            "Our Clan has been through many changes this moon; we face the coming days together.",
                        ]
                    ),
                    "key": "changes|" + group + "|" + str(moon),
                    "ids": [],
                    "moon": moon,
                }
            )
    return facts


def announcements(news, owner, group):
    import re

    roles = {}
    other = []
    expecting = []
    plural = {
        "apprentice": "apprentices",
        "warrior": "warriors",
        "medicine cat apprentice": "medicine cat apprentices",
        "mediator apprentice": "mediator apprentices",
        "medicine cat": "medicine cats",
        "mediator": "mediators",
        "elder": "elders",
    }
    for text in dict.fromkeys(news):
        match = re.fullmatch(
            "(.+?) is now (?:a|an) ("
            + "|".join(plural)
            + ")((?: after | following | as ).+)?\\.",
            text,
        )
        if match:
            key = (match[2], match[3] or "")
            roles.setdefault(key, [])
            if match[1] not in roles[key]:
                roles[key].append(match[1])
        elif pregnancy := re.fullmatch(r"(.+?) is (?:expecting kits|pregnant)\.", text):
            names = [
                str(c.name)
                for c in owner.all_cats_list
                if str(c.status.group_ID) == group and str(c.name) == pregnancy[1]
            ]
            if names:
                expecting.extend((n for n in names if n not in expecting))
            else:
                other.append(text)
        else:
            other.append(text)
    for (role, reason), names in roles.items():
        joined = (
            names[0]
            if len(names) == 1
            else " and ".join(names)
            if len(names) == 2
            else ", ".join(names[:-1]) + ", and " + names[-1]
        )
        other.append(
            joined
            + (
                " is now " + ("an " if role[0] in "aeiou" else "a ") + role
                if len(names) == 1
                else " are now " + plural[role]
            )
            + reason
            + "."
        )
    return (
        ["Expecting kits: " + ", ".join(expecting) + "."] if expecting else []
    ) + other

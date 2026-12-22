from math import isfinite
from . import (
    cross_clan_records as records,
    joining_automatic,
    joining_state,
    npc_consent,
)

TRIAL_KEYS = frozenset(
    (
        "destination",
        "incoming_id",
        "leader_id",
        "tasks",
        "next",
        "started",
        "last_attempt",
        "initial_opinion",
        "complete",
        "approved",
        "passes",
        "judgement_chance",
        "rejected",
        "skipped_third",
        "chose_third_trial",
        "three_pass_reward",
        "declined_by_cat",
        "admitting_leader_id",
        "arrival",
        "ww_npc_final_consent",
        joining_automatic.KEY,
        joining_automatic.PAUSE,
    )
)
TASK_KEYS = frozenset(
    (
        "id",
        "title",
        "difficulty",
        "passed",
        "attempted",
        "skipped",
        "injured",
        "available_moon",
        "opportunity_evidence",
        "opportunity",
        "opportunity_first_tick",
        "performance_roll",
        "success_chance",
        "performance",
        "result_text",
        "request_moon",
        "requested_herbs",
        "requested_herb_sources",
        "herbs_delivered",
        "herb_delivery_group",
        "medicine_cat_ids",
        "medicine_cat_names",
        "prey_delivered",
        "prey_delivery_group",
        "attendance",
        "preparation",
        "location",
        "conditions",
        "injury_event",
    )
)


def number(value, low, high):
    if (
        type(value) not in (int, float)
        or not isfinite(value)
        or not low <= value <= high
    ):
        raise ValueError("Unsupported saved cross-Clan number")


def date(value, moon):
    if type(value) is not int or not 0 <= value <= moon:
        raise ValueError("Unsupported saved cross-Clan date")


def participant(identifier, lookup):
    if not isinstance(identifier, str) or not identifier or lookup(identifier) is None:
        raise ValueError("Missing saved cross-Clan participant")


def family(info, lookup):
    if not isinstance(info, dict) or "schema" in info or "version" in info:
        raise ValueError("Unsupported saved cross-Clan parentage")
    if "known_to_clans" in info and type(info["known_to_clans"]) is not bool:
        raise ValueError("Unsupported parentage disclosure flag")
    for key in ("mother_id", "father_id"):
        if key in info:
            participant(info[key], lookup)


def review_site(record, group, tick):
    from wilder_worlds_core.ground_conditions import valid_snapshot

    place = record.get("location")
    conditions = record.get("conditions")
    if (
        not isinstance(conditions, dict)
        or not isinstance(conditions.get("world"), str)
        or not conditions["world"]
        or not valid_snapshot(conditions, conditions["world"], group, tick)
        or not isinstance(place, dict)
        or place.get("group") != group
        or type(place.get("schema", 1)) is not int
        or place.get("schema", 1) != 1
        or not isinstance(place.get("name"), str)
        or not place["name"]
        or not isinstance(place.get("sites"), list)
    ):
        raise ValueError("Saved journey location or weather needs review")
    if place.get("source") == "native":
        if place["sites"] or place.get("revision") is not None:
            raise ValueError("Unexpected map data for an unmapped journey")
    elif (
        place.get("source") != "mapped"
        or type(place.get("revision")) is not int
        or place["revision"] < 0
        or not place["sites"]
        or any(
            not isinstance(site, dict)
            or set(site) != {"id", "name", "category", "biome"}
            or any(not isinstance(value, str) or not value for value in site.values())
            for site in place["sites"]
        )
        or place["name"] != ", then ".join(site["name"] for site in place["sites"])
    ):
        raise ValueError("Saved journey disagrees with its route")


def review_departure(pair, index, task, moon, lookup):
    from . import joining_attendance, joining_injuries

    trial = pair["trials"]
    applicant = trial["incoming_id"]
    joining_attendance.validate_rows([task["attendance"]], applicant, moon * 4 + 3)
    source = task["attendance"]["source"]
    if (
        not task.get("attempted")
        or source["pair"] != pair["key"]
        or source["task"] != task["id"]
        or source["index"] != index
        or source["applicant"] != applicant
        or source["group"] != trial["destination"]
        or source["tick"] // 4 < trial["started"]
    ):
        raise ValueError("Saved trial attendance disagrees with the task")
    participant(source["judge"], lookup)
    for identifier in source["participants"]:
        participant(identifier, lookup)
    review_site(task, trial["destination"], source["tick"])
    prep = task.get("preparation")
    if (
        not isinstance(prep, dict)
        or type(prep.get("schema")) is not int
        or prep["schema"] != 1
        or prep.get("applicant") != applicant
        or prep.get("task") != task["id"]
        or prep.get("participants") != [applicant, *sorted(source["participants"][1:])]
        or not isinstance(prep.get("components"), list)
    ):
        raise ValueError("Saved preparation disagrees with the trial team")
    for row in prep["components"]:
        if not isinstance(row, dict) or not isinstance(row.get("label"), str):
            raise ValueError("Invalid trial preparation")
        number(row["adjustment"], -1, 1)
    number(prep["adjustment"], -1, 1)
    if prep["adjustment"] != round(sum(row["adjustment"] for row in prep["components"]), 6):
        raise ValueError("Trial adjustments do not add up")
    if bool(task.get("injured")) != (joining_injuries.recorded(task) is not None):
        raise ValueError("Trial injury does not match the recorded outcome")


def review_arrival(pair, moon, lookup):
    from .joining_arrival import PERIODS

    trial = pair["trials"]
    arrival = trial.get("arrival")
    leader = trial.get("admitting_leader_id")
    participant(leader, lookup)
    if (
        not trial["complete"] or not trial.get("approved") or trial.get("declined_by_cat")
        or not isinstance(arrival, dict)
        or arrival.get("pair") != pair["key"]
        or arrival.get("leader") != leader
        or arrival.get("destination") != trial["destination"]
        or arrival.get("origin") not in pair["groups"]
        or arrival["origin"] == trial["destination"]
        or type(arrival.get("tick")) is not int
        or not trial["started"] <= arrival["tick"] // 4 <= moon
        or arrival["tick"] // 4 != pair.get("transfer_moon")
        or arrival.get("period") not in PERIODS
        or not isinstance(arrival.get("travellers"), list)
        or not arrival["travellers"]
        or arrival["travellers"][0] != trial["incoming_id"]
        or not isinstance(arrival.get("participants"), list)
        or not isinstance(arrival.get("names"), dict)
        or set(arrival["participants"]) != set(arrival["names"])
        or not {leader, *arrival["travellers"]} <= set(arrival["participants"])
    ):
        raise ValueError("Saved arrival disagrees with the approved move")
    for identifier in arrival["participants"]:
        participant(identifier, lookup)
    review_site(arrival, trial["destination"], arrival["tick"])


def trial_record(pair, moon, lookup):
    trial = joining_state._trial(pair, moon)
    if set(trial) - TRIAL_KEYS:
        raise ValueError("Unreviewed joining-trial fields")
    if type(trial.get("complete")) is not bool:
        raise ValueError("Missing trial completion flag")
    if (
        trial["incoming_id"] not in pair["cats"]
        or trial["destination"] not in pair["groups"]
    ):
        raise ValueError("Trial ownership does not match the pair")
    participant(trial["leader_id"], lookup)
    opinion = trial.get("initial_opinion")
    if not isinstance(opinion, dict) or set(opinion) != {"like", "trust"}:
        raise ValueError("Unsupported saved initial leader opinion")
    for value in opinion.values():
        number(value, -100, 100)
    for flag in ("chose_third_trial", "declined_by_cat"):
        if flag in trial and type(trial[flag]) is not bool:
            raise ValueError("Unsupported trial choice flag")
    if "passes" in trial and (
        type(trial["passes"]) is not int
        or trial["passes"] != sum(task["passed"] for task in trial["tasks"])
    ):
        raise ValueError("Saved judgment disagrees with trial successes")
    if "judgement_chance" in trial:
        number(trial["judgement_chance"], 0, 1)
    if trial.get("three_pass_reward") and not all(
        task["passed"] for task in trial["tasks"]
    ):
        raise ValueError("Saved bond reward lacks three trial successes")
    if trial.get("rejected") and (
        not trial["complete"] or trial.get("approved") or trial["next"] != 3
    ):
        raise ValueError("Saved rejection disagrees with trial completion")
    if trial["complete"] and not (trial.get("approved") or trial.get("rejected")):
        raise ValueError("Saved completion lacks a judgment")
    if (
        "last_attempt" in trial
        and trial["last_attempt"] is not None
        and trial["last_attempt"] < trial["started"]
    ):
        raise ValueError("Saved attempt predates request")
    if joining_automatic.KEY in trial:
        date(trial[joining_automatic.KEY], moon)
        if trial[joining_automatic.KEY] < trial["started"]:
            raise ValueError("Automatic trial check predates request")
    if joining_automatic.PAUSE in trial:
        status = trial[joining_automatic.PAUSE]
        if (
            joining_automatic.KEY not in trial
            or not isinstance(status, str)
            or status not in joining_automatic.PAUSE_REASONS
        ):
            raise ValueError("Unsupported automatic trial pause")
    if npc_consent.KEY in trial:
        choice = trial[npc_consent.KEY]
        if (
            not isinstance(choice, dict)
            or set(choice) != {"schema", "moon", "decline"}
            or type(choice["schema"]) is not int
            or choice["schema"] != 1
            or type(choice["decline"]) is not bool
            or not trial.get("approved")
        ):
            raise ValueError("Unsupported saved NPC consent")
        date(choice["moon"], moon)
        if choice["moon"] < trial["started"]:
            raise ValueError("NPC consent predates request")
        if trial["complete"] and trial.get("declined_by_cat") is not choice["decline"]:
            raise ValueError("NPC completion disagrees with saved consent")
    if "arrival" in trial or "admitting_leader_id" in trial:
        review_arrival(pair, moon, lookup)
    for index, task in enumerate(trial["tasks"]):
        if {"attendance", "location", "conditions", "preparation", "injury_event"}.intersection(task):
            review_departure(pair, index, task, moon, lookup)
        if set(task) - TASK_KEYS:
            raise ValueError("Unreviewed joining-task fields")
        if not isinstance(task.get("title"), str) or not task["title"]:
            raise ValueError("Missing saved trial title")
        for flag in ("injured",):
            if flag in task and type(task[flag]) is not bool:
                raise ValueError("Unsupported trial injury flag")
        if task.get("injured") and task["difficulty"] != "hard":
            raise ValueError("Unsupported trial injury outcome")
        for key in ("available_moon", "request_moon"):
            if key in task:
                date(task[key], moon)
                if task[key] < trial["started"]:
                    raise ValueError("Trial evidence predates request")
        for key in ("opportunity_evidence", "result_text"):
            if key in task and not isinstance(task[key], str):
                raise ValueError("Unsupported saved trial text")
        if "opportunity_first_tick" in task:
            first = task["opportunity_first_tick"]
            if (
                type(first) is not int
                or not trial["started"] * 4 <= first <= moon * 4 + 3
                or task.get("available_moon") != first // 4
            ):
                raise ValueError("Saved first trial notice needs review")
        if "opportunity" in task:
            from .joining_sources import review as review_opportunity

            review_opportunity(
                task["opportunity"], task["id"], trial["destination"], moon * 4 + 3
            )
            if (
                task.get("opportunity_first_tick", moon * 4 + 4)
                > task["opportunity"]["observed_tick"]
            ):
                raise ValueError("Saved trial opportunity predates its notice")
        if ("performance_roll" in task) != ("success_chance" in task):
            raise ValueError("Incomplete saved trial performance")
        if "performance_roll" in task:
            number(task["performance_roll"], 0, 1)
            number(task["success_chance"], 0, 1)
            if (
                task["performance_roll"] == 1
                or task["success_chance"] == 0
                or task["passed"] != (task["performance_roll"] < task["success_chance"])
            ):
                raise ValueError("Saved trial outcome disagrees with its roll")
            roll, chance = task["performance_roll"], task["success_chance"]
            grade = (
                "exceptional"
                if task["passed"] and roll / chance <= 0.20
                else "barely"
                if task["passed"] and roll / chance >= 0.85
                else "steady"
                if task["passed"]
                else "narrow_failure"
                if chance - roll > -0.08
                else "failure"
            )
            if "performance" in task and task["performance"] != grade:
                raise ValueError("Saved trial performance disagrees with its roll")
        if "performance" in task and task["performance"] not in (
            "exceptional",
            "barely",
            "steady",
            "narrow_failure",
            "failure",
        ):
            raise ValueError("Unsupported saved trial performance grade")
        for key in ("requested_herbs", "herbs_delivered"):
            if key in task:
                amounts = task[key]
                if not isinstance(amounts, dict) or any(
                    not isinstance(name, str)
                    or not name
                    or type(value) is not int
                    or value < (1 if key == "requested_herbs" else 0)
                    for name, value in amounts.items()
                ):
                    raise ValueError("Unsupported saved trial herb quantities")
        for key in ("medicine_cat_ids", "medicine_cat_names"):
            if key in task and (
                not isinstance(task[key], list)
                or any(not isinstance(value, str) for value in task[key])
            ):
                raise ValueError("Unsupported saved trial medicine participants")
        for identifier in task.get("medicine_cat_ids", []):
            participant(identifier, lookup)
        if "medicine_cat_names" in task and len(
            task.get("medicine_cat_ids", [])
        ) != len(task["medicine_cat_names"]):
            raise ValueError("Saved medicine participant snapshots disagree")
        if (
            "herb_delivery_group" in task
            and task["herb_delivery_group"] != trial["destination"]
        ):
            raise ValueError("Saved trial herbs belong to another clinic")
        if "prey_delivered" in task or "prey_delivery_group" in task:
            if (
                task["id"] != "prey"
                or not task.get("attempted")
                or not task["passed"]
                or type(task.get("prey_delivered")) is not int
                or task["prey_delivered"] != 3
                or task.get("prey_delivery_group") != trial["destination"]
            ):
                raise ValueError(
                    "Saved trial prey does not match the receiving Clan or successful task"
                )
        if "requested_herb_sources" in task:
            sources = task["requested_herb_sources"]
            if (
                not isinstance(sources, dict)
                or set(sources) != set(task.get("requested_herbs", {}))
                or any(
                    not isinstance(rows, list)
                    or not rows
                    or any(
                        not isinstance(row, dict)
                        or set(row) != {"site", "biome"}
                        or any(not isinstance(v, str) or not v for v in row.values())
                        for row in rows
                    )
                    for rows in sources.values()
                )
            ):
                raise ValueError("Saved trial herb habitat needs review")


def validate(cats, moon, *, resolve=None):

    date(moon, moon)
    cats = {str(cat.ID): cat for cat in cats}
    cache = {}
    queue = list(cats)

    def lookup(identifier):
        if not isinstance(identifier, str) or not identifier:
            return None
        if identifier in cats:
            return cats[identifier]
        if identifier not in cache:
            value = resolve(identifier) if resolve else None
            if value is not None:
                if str(value.ID) != identifier:
                    raise ValueError("Archived participant identity changed")
                cats[identifier] = value
                queue.append(identifier)
            cache[identifier] = value
        return cache[identifier]

    found = []
    seen = set()
    for identifier in queue:
        cat = cats[identifier]
        field = "history.beginning." + records.KEY
        try:
            beginning = cat.history.beginning
            if beginning is not None and not isinstance(beginning, dict):
                raise ValueError("Unsupported family history")
            if "brook_cross_parentage" in (beginning or {}):
                field = "history.beginning.brook_cross_parentage"
                family(beginning["brook_cross_parentage"], lookup)
                from .family_validation import born

                born(cat, beginning["brook_cross_parentage"], lookup)
            field = "history.beginning.brook_trial_attempt_moon"
            if "brook_trial_attempt_moon" in (beginning or {}):
                date(beginning["brook_trial_attempt_moon"], moon)
            field = "history.beginning.brook_cross_encounter_checked_moon"
            if "brook_cross_encounter_checked_moon" in (beginning or {}):
                date(beginning["brook_cross_encounter_checked_moon"], moon)
            from . import cross_clan_witnesses as witness_rules

            field = "history.beginning." + witness_rules.KEY
            witness_rules.review_witness(cat, moon, lookup)
            field = "history.beginning." + records.KEY
            for key, row in records.mapping(cat).items():
                if (
                    not isinstance(row, dict)
                    or "schema" in row
                    or "version" in row
                    or not isinstance(row.get("cats"), list)
                    or len(row["cats"]) != 2
                ):
                    raise ValueError("Unsupported cross-Clan pair schema")
                members = [
                    lookup(value) for value in row["cats"] if isinstance(value, str)
                ]
                if (
                    len(members) != 2
                    or any(value is None for value in members)
                    or identifier not in row["cats"]
                ):
                    raise ValueError("Missing reciprocal cross-Clan participant")
                records.validate(row, *members)
                if records.pair_key(*members) != key:
                    raise ValueError("Pair map key disagrees with participants")
                for name in (
                    "since",
                    "revealed_moon",
                    "mates_since",
                    "last_meeting_moon",
                    "processed_moon",
                    "transfer_moon",
                    "last_trial_attempt",
                ):
                    if name in row:
                        date(row[name], moon)
                if len(set(row["groups"])) != 2:
                    raise ValueError("Original cross-Clan groups must be distinct")
                for flag in ("stay_separate", "custody_checked"):
                    if flag in row and type(row[flag]) is not bool:
                        raise ValueError("Unsupported pair flag")
                if "meetings" in row and (
                    type(row["meetings"]) is not int or row["meetings"] < 0
                ):
                    raise ValueError("Unsupported meeting count")
                cooldowns = row.get("transfer_cooldowns", {})
                if not isinstance(cooldowns, dict) or any(
                    not isinstance(name, str) or type(value) is not int or value < 0
                    for name, value in cooldowns.items()
                ):
                    raise ValueError("Unsupported transfer cooldowns")
                kits = row.get("kit_ids", [])
                if (
                    not isinstance(kits, list)
                    or any(not isinstance(value, str) for value in kits)
                    or len(set(kits)) != len(kits)
                ):
                    raise ValueError("Unsupported saved kit identities")
                for member in kits:
                    participant(member, lookup)
                from .npc_requests import read as request_decision

                request_decision(row, moon)
                witness_rules.review_pair(row, moon, lookup)
                from .cross_clan_births import review_receipts

                review_receipts(row, moon, lookup)
                from .family_validation import pair_kits

                pair_kits(row, lookup)
                for reaction_key, reaction in row.get("mate_reactions", {}).items():
                    identities = (
                        reaction_key.split("|") if isinstance(reaction_key, str) else []
                    )
                    if (
                        len(identities) != 2
                        or identities[0] not in row["cats"]
                        or identities[0] == identities[1]
                        or not isinstance(reaction, dict)
                        or set(reaction) != {"moon", "reaction"}
                        or reaction["reaction"]
                        not in ("welcome", "argument", "breakup")
                        or (
                            not row["revealed"]
                            and (
                                identities[1] not in row.get("witnesses", {})
                                or row["witnesses"][identities[1]]["moon"] != reaction.get("moon")
                            )
                        )
                    ):
                        raise ValueError("Unsupported saved mate reaction")
                    participant(identities[1], lookup)
                    date(reaction["moon"], moon)
                if row.get("trials") is not None:
                    trial_record(row, moon, lookup)
                if key in seen:
                    continue
                peers = [records.mapping(value).get(key) for value in members]
                if any(not isinstance(value, dict) for value in peers):
                    raise ValueError("Missing reciprocal pair copy")
                if (
                    peers[0].get("revision", 0) == peers[1].get("revision", 0)
                    and peers[0] != peers[1]
                ):
                    raise ValueError("Conflicting pair copies at the same revision")
                latest = records.find(*members)
                witness_rules.review_pair(latest, moon, lookup, reciprocal=True)
                seen.add(key)
        except (ValueError, TypeError, KeyError, OSError):
            found.append(
                dict(
                    cat=identifier, field=field, issue="unsupported_cross_clan_records"
                )
            )
    return found


def issues(cats, *, save_directory=None):

    from pathlib import Path
    from integration.quarter_moon.clock import Calendar, KEY as CLOCK_KEY
    from wilder_worlds_core import save_transaction
    from .import_records import read_json, archived_participant

    cats = tuple(cats)
    if save_directory is None:
        return [
            dict(field="interwoven.cross_clan", issue="missing_isolated_save_directory")
        ]
    try:
        root = Path(save_directory).absolute()
        if root.resolve() != root:
            raise ValueError("Linked cross-Clan save directory")
        header = read_json(
            save_transaction.checked(root.parent, root.name + "clan.json")
        )
        moon = Calendar.load(header["clanage"], header.get(CLOCK_KEY)).moon
        resolve = lambda identifier: archived_participant(root, header, identifier)
        found = validate(cats, moon, resolve=resolve)
        path = save_transaction.checked(root, "pregnancy.json")
        if path.exists():
            pregnancies = read_json(path)
            if not isinstance(pregnancies, dict):
                raise ValueError("Unsupported saved pregnancies")
            by_id = {str(cat.ID): cat for cat in cats}

            def lookup(identifier):
                return by_id.get(identifier) or resolve(identifier)

            for identifier, row in pregnancies.items():
                try:
                    if not isinstance(row, dict):
                        raise ValueError("Unsupported saved pregnancy")
                    if "brook_cross_birth" not in row:
                        continue
                    info = row["brook_cross_birth"]
                    family(info, lookup)
                    key = info.get("pair_key")
                    if not isinstance(key, str) or len(key.split("|")) != 2:
                        raise ValueError("Unsupported birth pair")
                    identities = key.split("|")
                    for member in identities:
                        participant(member, lookup)
                    if identifier not in identities:
                        raise ValueError("Pregnancy owner disagrees with pair")
                    if "second_parent" in row and row["second_parent"] not in set(
                        identities
                    ) - {identifier}:
                        raise ValueError("Pregnancy second parent disagrees with pair")
                    pair = records.find(*(lookup(member) for member in identities))
                    if pair is None or pair["key"] != key:
                        raise ValueError("Missing birth pair")
                    if info.get("known_to_clans", False) != pair["revealed"]:
                        raise ValueError("Birth disclosure disagrees with pair")
                    from .cross_clan_births import review_pregnancy
                    from integration.quarter_moon.pregnancy import (
                        state as gestation_state,
                    )

                    review_pregnancy(row, identifier, pair, lookup)
                    gestation_state(
                        row,
                        Calendar.load(header["clanage"], header.get(CLOCK_KEY)).tick,
                    )
                except (ValueError, TypeError, KeyError, OSError):
                    found.append(
                        dict(
                            cat=identifier,
                            field="pregnancy.brook_cross_birth",
                            issue="unsupported_cross_clan_records",
                        )
                    )
        return found
    except (ValueError, TypeError, KeyError, OSError):
        return [
            dict(
                field="interwoven.cross_clan",
                issue="unsupported_saved_cross_clan_world",
            )
        ]

from copy import deepcopy
from hashlib import sha256

from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group


FIELD = "ww_joining_conditions"
TRACKING = {
    "bch_bord_trackrogue1": ("U", "AUAAA", "UPPP"),
    "bch_bord_trackrogue2": ("U", "AU", "UPPP"),
    "bch_bord_trackrogue3": ("U", "AUAAA", "UPP"),
    "bch_bord_trackrogue4": ("U", "AU", "UAP"),
    "bch_bord_trackrogue5": ("U", "AUAAA", "UP"),
    "bch_bord_trackrogue6": ("U", "AU", "UA"),
    "fst_bord_trackrogue1": ("U", "AUAAA", "UPPPP"),
    "fst_bord_trackrogue2": ("U", "AU", "UPPP"),
    "fst_bord_trackrogue3": ("U", "AUAAAAAA", "UPPP"),
    "fst_bord_trackrogue4": ("U", "AUA", "UPP"),
    "fst_bord_trackrogue5": ("U", "AUAAA", "UPP"),
    "fst_bord_trackrogue6": ("U", "AU", "UA"),
    "mtn_bord_trackrogue1": ("U", "AUAAP", "UPPPP"),
    "mtn_bord_trackrogue2": ("U", "AAU", "UPP"),
    "mtn_bord_trackrogue3": ("U", "AUAAP", "UPPP"),
    "mtn_bord_trackrogue4": ("U", "AU", "UAP"),
    "mtn_bord_trackrogue5": ("U", "AUAAP", "UPP"),
    "mtn_bord_trackrogue6": ("U", "AU", "UA"),
    "pln_bord_trackrogue1": ("U", "AUAPA", "UPPP"),
    "pln_bord_trackrogue2": ("U", "AU", "UPP"),
    "pln_bord_trackrogue3": ("U", "AUAAAA", "UUPP"),
    "pln_bord_trackrogue4": ("U", "AUAA", "UUP"),
    "wtlnd_bord_trackrogue1": ("U", "AUAAA", "UPPP"),
    "wtlnd_bord_trackrogue2": ("U", "AU", "UPP"),
    "wtlnd_bord_trackrogue3": ("U", "AUAAAA", "UUPP"),
    "wtlnd_bord_trackrogue4": ("U", "AUAA", "UUP"),
}
WATCH = {
    "date_storm": ("P", "P", "P"),
    "bch_train_stormwaves1": ("P", "PPP", "PP"),
    "bch_train_leafbare_stormfables_storylorelocked1": ("P", "PP", "P"),
    "dst_hunt_leafbarerainstorm1": ("P", "PPP", "P"),
    "dst_hunt_leafbarerainstorm2": ("P", "PP", "P"),
    "dst_hunt_leafbarerainstorm3": ("P", "PPP", "P"),
    "gen_bord_flashflood1": ("U", "AUPU", "P"),
    "multi_bord_flashflood2": ("U", "AUPU", "P"),
    "bch_bord_flashflood1": ("U", "AUPU", "PP"),
    "bch_bord_flashflood2": ("U", "AUPU", "PPP"),
    "wtlnd_bord_flashflood1": ("U", "AUPU", "PP"),
    "wtlnd_bord_flashflood2": ("U", "AUPU", "P"),
}
FLOOD = {
    "gen_bord_flashflood1": ("U", "UUUU", "P"),
    "multi_bord_flashflood2": ("U", "UUUU", "P"),
    "bch_bord_flashflood1": ("U", "UUUU", "PP"),
    "bch_bord_flashflood2": ("U", "UUUU", "PPP"),
    "wtlnd_bord_flashflood1": ("U", "UUUU", "PP"),
    "wtlnd_bord_flashflood2": ("U", "UUUU", "P"),
    "bch_bord_flashflood_tide1": ("U", "PAP", "P"),
    "bch_bord_flashflood_tide2": ("U", "PAP", "P"),
    "bch_bord_flashflood_tide3": ("U", "PAP", "P"),
    "bch_bord_nl_flashflood_tide2": ("U", "PAP", "P"),
    "wtlnd_bord_flashflood5": ("U", "PAP", "P"),
}
TABLES = {"tracking": TRACKING, "night_watch": WATCH, "flood": FLOOD}


COASTAL_DECLINES = {
    "bch_bord_flashflood_tide1": "57f2728e8a7f6d6418097cdf510468b0744dc8a5ee73bbf240f6e22f96236f27",
    "bch_bord_flashflood_tide2": "eae2a3ea1445ebfdca5fe0fcbc24df4646f437791266a76356adcae19b576efb",
    "bch_bord_flashflood_tide3": "370eda1c4c5c7faf3df291052e2ce4012c864aa10158e53655f6437699a67ef2",
    "bch_bord_nl_flashflood_tide2": "c951c4e5f05e61d0066f2d5947435b15274b4903a2adde89a3696e4f9e170703",
}
COASTAL_SUCCESSES = (
    (
        "e1ae59bed18c710c0c168139fcc04a31776e421fb79c693ceacdba07e5ce11b4",
        "1df3b773c7b83569f02b9d58a06e93af10351c8fc4eb6c47aef27963efadb56e",
    ),
    (
        "41ca48a8e5a6c9cc387c9e3cb4e3128deec86a9130ffa8f06c00e3c6ad80d420",
        "4c295a4fc4a1134fad890fecfe95ba2ac149009935d244d4c5bd61600bcee835",
    ),
    (
        "ea0c449c6c1d0a788cf18d7b2abaaaee77d93baa0b4b78b8744335c2f755698b",
        "e4984836662b202fba6b8d604d7308f0eee9248283d2e74ca4b6ccfef4075fa9",
    ),
)
COASTAL_RAW_DECLINE = "f1d9ca9aa7b91beaf2eb0bfbc8b131e94e73dc10aa443e40cda6c9ed3290c0af"
COASTAL_VERSION = "coast-v1"
COASTAL_NATIVE_VERSION = "coast-native-v1"


def status(task, source_id):
    try:
        parts = source_id.split("|")
        if len(parts) not in (3, 4):
            return None
        identifier, bank, number = parts[:3]
        index = int(number)
    except (ValueError, AttributeError):
        return None
    plan = TABLES.get(task, {}).get(identifier)
    if plan is None or number != str(index) or index < 0:
        return None
    if len(parts) == 4:
        if task != "flood" or identifier not in COASTAL_DECLINES:
            return None
        if parts[3] == COASTAL_VERSION:
            return (
                "P"
                if bank == "decline" and index == 0
                else "A"
                if bank == "success_outcomes" and index < 3
                else None
            )
        if parts[3] != COASTAL_NATIVE_VERSION or bank not in (
            "decline",
            "success_outcomes",
        ):
            return None
    if bank == "decline":
        return plan[0] if index == 0 else None
    if bank not in ("success_outcomes", "fail_outcomes"):
        return None
    codes = plan[1 if bank == "success_outcomes" else 2]
    return codes[index] if index < len(codes) else None


def branch(task, event, outcome, path):
    from .joining_patrols import BANKS

    plan = TABLES[task].get(event.patrol_id)
    if plan is None:
        return None
    if path == "decline":
        source = event.patrol_id + "|decline|0"
    else:
        found = [
            (bank, index)
            for bank in BANKS
            for index, value in enumerate(getattr(event, bank, ()))
            if value is outcome
        ]
        if len(found) != 1:
            return None
        bank, index = found[0]
        if bank in BANKS[:2] and len(getattr(event, bank)) != len(
            plan[1 if bank == BANKS[0] else 2]
        ):
            raise ValueError(
                "Native trial circumstance branches changed; retain the report for review"
            )
        source = f"{event.patrol_id}|{bank}|{index}"
    if task == "flood" and event.patrol_id in COASTAL_DECLINES:
        bank, index = source.split("|")[1:]
        index = int(index)
        if bank in ("decline", "success_outcomes"):
            text = (
                event.decline_text
                if bank == "decline"
                else getattr(outcome, "text", None)
            )
            if not isinstance(text, str):
                return None
            digest = sha256(text.encode()).hexdigest()
            old, authored = (
                (COASTAL_RAW_DECLINE, COASTAL_DECLINES[event.patrol_id])
                if bank == "decline"
                else COASTAL_SUCCESSES[index]
            )
            if digest == authored:
                source += "|" + COASTAL_VERSION
            elif digest == old:
                source += "|" + COASTAL_NATIVE_VERSION
            else:
                return None
    code = status(task, source)
    return (source, code) if code in ("P", "A") else None


def unversioned_coastal(fact):

    if fact["source"] != "patrol":
        return False
    parts = fact["source_id"].split("|")
    return (
        len(parts) == 3
        and parts[0] in COASTAL_DECLINES
        and parts[1] == "success_outcomes"
        and parts[2] in ("0", "2")
    )


def physical(patrol, group):
    if getattr(patrol, "_ww_dream_date", None) or getattr(
        patrol.patrol_event, "_ww_dream_date", False
    ):
        return False
    binding = getattr(patrol, "_ww_personal_patrol_actors", None)
    if binding is not None and binding.category == "df":
        return False
    route = getattr(patrol, "_ww_territory_route", None)
    return route is None or (
        isinstance(route, dict)
        and route.get("category") in ("clangen", "lifegen", "date")
        and route.get("residence", {}).get("kind") in ("home", "foreign")
        and route["residence"].get("group") == group
    )


def reporting_ids(patrol, group, game):

    return sorted(
        {
            cat.ID
            for cat in getattr(patrol, "patrol_cats", ())
            if current_group(cat, game.clan) == group and not cat.status.is_lost(group)
        }
    )


def read(game, task):
    from .joining_patrols import recorded_tick
    from .joining_sources import review
    from .native import tick

    journal = getattr(game.clan, "_ww_journal", None)
    result = []
    for row in getattr(journal, "records", {}).values():
        patrol = row.get("patrol") if isinstance(row, dict) else None
        if not isinstance(patrol, dict) or FIELD not in patrol:
            continue
        facts = patrol[FIELD]
        if not isinstance(facts, dict) or not facts or set(facts) - TABLES.keys():
            raise ValueError("Saved native trial circumstances need review")
        for kind, fact in facts.items():
            review(
                fact,
                kind,
                fact.get("group") if isinstance(fact, dict) else None,
                tick(game),
                allow_closed=True,
            )
            if fact["observed_tick"] != recorded_tick(row) or fact["order"] != row.get(
                "interaction_sequence"
            ):
                raise ValueError("Native trial circumstance lost its patrol chronology")
            if "rogue_source" in fact and (
                fact["rogue_source"]["uid"] != row["uid"]
                or fact["rogue_source"] != patrol.get("ww_rogue_track")
            ):
                raise ValueError(
                    "The trial circumstance lost its original rogue patrol record"
                )
            if kind == task:
                result.append(fact)
    return result


def record(game, patrol, path, group, place, outcome, result):
    from .joining_patrols import recorded_tick
    from .joining_sources import _key, review, lifetime
    from .native import tick
    from . import joining_opportunities

    if (
        group not in groups(game.clan)
        or not isinstance(result, tuple)
        or not result
        or not physical(patrol, group)
    ):
        return
    selected = {
        task: value
        for task in TABLES
        if (value := branch(task, patrol.patrol_event, outcome, path))
    }
    if not selected:
        return
    journal = getattr(game.clan, "_ww_journal", None)
    uid = getattr(patrol, "_ww_patrol_record", None)
    row = getattr(journal, "records", {}).get(uid)
    if not isinstance(row, dict) or not isinstance(row.get("patrol"), dict):
        return
    now = tick(game)
    if recorded_tick(row) != now:
        raise ValueError("Native trial circumstance belongs to another patrol week")
    reporters = reporting_ids(patrol, group, game)
    facts = {}
    for task, (source, code) in selected.items():
        if code == "P" and not reporters:
            continue
        fact = dict(
            schema=1,
            task=task,
            group=group,
            source="patrol",
            source_id=source,
            key=_key("patrol", uid, source, group, place, task),
            observed_tick=now,
            expires_tick=now + lifetime(task),
            text=str(result[0]),
            scope=place,
            order=row.get("interaction_sequence"),
            status=code,
            reporters=reporters,
        )
        if task == "tracking" and "ww_rogue_track" in row["patrol"]:
            fact["rogue_source"] = deepcopy(row["patrol"]["ww_rogue_track"])
        review(fact, task, group, now, allow_closed=True)
        facts[task] = fact
    if not facts:
        return
    with journal.lock:
        previous = row["patrol"].get(FIELD, {})
        if not isinstance(previous, dict) or previous and previous != facts:
            raise ValueError("The native trial circumstance receipt changed")
        if not previous:
            row["patrol"][FIELD] = deepcopy(facts)
            journal.dirty = True
    joining_opportunities.refresh(game)

from copy import deepcopy
from functools import wraps
import logging

from wilder_worlds_core.wildlife_habitats import POOLS

FIELD = "ww_joining_encounter"
BANKS = (
    "success_outcomes",
    "fail_outcomes",
    "antag_success_outcomes",
    "antag_fail_outcomes",
)
FOX = {
    "lg_dep_og9": ("P", "A", "P"),
    "lg_elder_og6": ("U", "U", "P"),
    "bch_bord_redvixen1": ("U", "AAAAAK", "PPPPP"),
    "bch_bord_grayvixen1": ("U", "AAAAAAA", "AA"),
    "bch_hunt_redfox_scavenge1": ("P", "AAAAAK", "PPP"),
    "bch_hunt_foxgray_scavenge1": ("P", "AAAAAK", "PAP"),
    "bch_hunt_redfox_steal1": ("U", "AAUAA", "UAAA"),
    "bch_hunt_foxgray_steal1": ("U", "AUAP", "UAAP"),
    "dst_hunt_swiftfox_anysteal1": ("A", "AKKA", "A"),
    "dst_hunt_kitfox_scavenge1": ("P", "AAAA", "AA"),
    "dst_hunt_kitfox_steal1": ("P", "KKKK", "AP"),
    "dst_hunt_kitfox_steal2": ("P", "KKKK", "AP"),
    "dst_hunt_swiftfox_leaf-barevixen1": ("A", "AKA", "AA"),
    "dst_hunt_swiftfox_leaf-fallvixen1": ("A", "AKA", "A"),
    "fst_bord_redvixen1": ("U", "AAAAAK", "PPPPPP"),
    "fst_bord_grayvixen1": ("U", "AAAAAAA", "AAA"),
    "fst_hunt_redfox_scavenge1": ("P", "AAAAAK", "PPP"),
    "fst_hunt_foxgray_scavenge1": ("P", "AAAAAK", "PAP"),
    "fst_hunt_fox_greenleafscavenge1": ("P", "AAA", "PPP"),
    "fst_hunt_fox_greenleafscavenge2": ("P", "AAK", "PPP"),
    "fst_hunt_fox_greenleafscavenge3": ("P", "AAA", "PPPP"),
    "mtn_hunt_redfox_scavenge1": ("P", "AAAAAK", "PPP"),
    "pln_bord_redvixen1": ("U", "AAAAAK", "PPPPP"),
    "pln_hunt_kitfox_steal1": ("P", "AAAA", "AP"),
    "pln_hunt_kitfox_steal2": ("P", "AAAA", "AP"),
    "pln_hunt_redfox_scavenge1": ("P", "AAAAAK", "PPP"),
    "pln_hunt_swiftfox_scavenge1": ("P", "APP", "AP"),
    "pln_hunt_swiftfox_greenleafvixen1": ("U", "APA", "AA"),
    "pln_hunt_leafbarewatchandlearnfox1": ("P", "PP", "P"),
    "pln_hunt_swiftfox_newleafvixen1": ("U", "AKA", "A"),
    "wtlnd_bord_redvixen1": ("U", "AAAAAK", "PPPPPP"),
    "wtlnd_bord_grayvixen1": ("U", "AAAAAAA", "AAA"),
    "wtlnd_hunt_redfox_scavenge1": ("P", "AAA", "PPPAAK"),
    "wtlnd_hunt_foxgray_scavenge1": ("P", "AAAAAK", "PAP"),
    "wtlnd_hunt_swiftfox_scavenge1": ("P", "APP", "AP"),
    "wtlnd_hunt_redfox_steal1": ("U", "AAUAA", "UAAA"),
    "wtlnd_hunt_foxgray_steal1": ("U", "AUAP", "UAAP"),
    "wtlnd_hunt_kitfox_scavenge1": ("P", "AAAA", "A"),
    "wtlnd_hunt_kitfox_scavenge2": ("P", "AAAA", "A"),
}

SURPRISES = {
    "bch_hunt_noise1": (2, 4),
    "bch_hunt_noise2": (3,),
    "fst_hunt_noise1": (2,),
    "mtn_hunt_noise1": (2,),
    "mtn_hunt_noise2": (3,),
    "mtn_hunt_noise3": (3,),
    "pln_hunt_noise1": (2,),
    "pln_hunt_noise3": (3,),
    "pln_bord_glnllf_warriorsolotunnel1": (0,),
    "pln_bord_glnllf_warriorappenticepairtunnel1": (0,),
    "pln_bord_glnllf_warriorpairtunnel1": (0,),
    "pln_bord_glnllf_warriortunnel1": (2,),
}
WILDLIFE = frozenset(
    "brook_pred_" + theme + "_" + animal.replace(" ", "_")
    for theme, pool in POOLS.items()
    for animal in pool["predators"]
    if animal in ("fox", "arctic fox")
)


def status(source_id):
    try:
        identifier, bank, number = source_id.split("|")
        index = int(number)
    except (ValueError, AttributeError):
        return None
    if number != str(index) or index < 0:
        return None
    if identifier in WILDLIFE:
        return "P" if (bank == "decline" or bank in BANKS[:2]) and index == 0 else None
    if identifier in SURPRISES:
        return (
            "P" if bank == "fail_outcomes" and index in SURPRISES[identifier] else None
        )
    plan = FOX.get(identifier)
    if plan is None:
        return None
    if bank == "decline":
        return plan[0] if index == 0 else None
    if bank not in BANKS[:2]:
        return None
    codes = plan[1 if bank == BANKS[0] else 2]
    return codes[index] if index < len(codes) else None


def branch(event, outcome, path):
    identifier = event.patrol_id
    if path == "decline":
        source = identifier + "|decline|0"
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
        if identifier in FOX and bank in BANKS[:2]:
            expected = FOX[identifier][1 if bank == BANKS[0] else 2]
            if len(getattr(event, bank)) != len(expected):
                raise ValueError(
                    "Native fox encounter branches changed; preserve the patrol report for review"
                )
        source = identifier + "|" + bank + "|" + str(index)
    code = status(source)
    return (source, code) if code in ("P", "A", "K") else None


def scope(patrol):
    route = getattr(patrol, "_ww_territory_route", None)
    site = route.get("site") if isinstance(route, dict) else None
    identifier = site.get("id") if isinstance(site, dict) else None
    return (
        "site:" + identifier if isinstance(identifier, str) and identifier else "native"
    )


def recorded_tick(row):

    patrol = row["patrol"]
    if "clock" in patrol:
        from wilder_worlds_core.event_receipts import tick

        return tick(patrol["clock"])
    moon, week = row.get("observed_moon"), row.get("observed_week")
    if type(moon) is not int or moon < 0 or type(week) is not int or not 0 <= week < 4:
        raise ValueError("Native patrol report needs its actual weekly chronology")
    return moon * 4 + week


def read(game):

    from .joining_sources import review
    from .native import tick

    journal = getattr(game.clan, "_ww_journal", None)
    result = []
    for row in getattr(journal, "records", {}).values():
        patrol = row.get("patrol") if isinstance(row, dict) else None
        if not isinstance(patrol, dict) or FIELD not in patrol:
            continue
        fact = patrol[FIELD]
        review(
            fact,
            "fox",
            fact.get("group") if isinstance(fact, dict) else None,
            tick(game),
            allow_closed=True,
        )
        if fact["observed_tick"] != recorded_tick(row) or fact["order"] != row.get(
            "interaction_sequence"
        ):
            raise ValueError("Native trial encounter lost its patrol chronology")
        result.append(fact)
    return result


def record(game, patrol, path, group, place, outcome, result):
    from .native import tick
    from .joining_sources import _key, review, lifetime
    from . import joining_opportunities
    from wilder_worlds_core.clan_relations import groups
    from .joining_patrol_conditions import physical, reporting_ids

    if (
        group not in groups(game.clan)
        or not isinstance(result, tuple)
        or not result
        or not physical(patrol, group)
    ):
        return
    selected = branch(patrol.patrol_event, outcome, path)
    if selected is None:
        return
    journal = getattr(game.clan, "_ww_journal", None)
    uid = getattr(patrol, "_ww_patrol_record", None)
    row = getattr(journal, "records", {}).get(uid)
    if not isinstance(row, dict) or not isinstance(row.get("patrol"), dict):
        return
    now = tick(game)
    if recorded_tick(row) != now:
        raise ValueError("Native trial encounter belongs to another patrol week")
    source, code = selected
    reporters = reporting_ids(patrol, group, game)
    if code == "P" and not reporters:
        return
    fact = dict(
        schema=1,
        task="fox",
        group=group,
        source="patrol",
        source_id=source,
        key=_key("patrol", uid, source, group, place),
        observed_tick=now,
        expires_tick=now + lifetime("fox"),
        text=str(result[0]),
        scope=place,
        order=row.get("interaction_sequence"),
        status=code,
        reporters=reporters,
    )
    review(fact, "fox", group, now, allow_closed=True)
    if FIELD in row["patrol"]:
        if row["patrol"][FIELD] != fact:
            raise ValueError("The native trial encounter receipt changed")
        return
    with journal.lock:
        row["patrol"][FIELD] = deepcopy(fact)
        journal.dirty = True
    joining_opportunities.refresh(game)


def install_outcome(cls):
    if getattr(cls, "_ww_trial_outcome", False):
        return
    native = cls.execute_outcome

    @wraps(native)
    def execute(self, patrol, *args, **kwargs):
        result = native(self, patrol, *args, **kwargs)
        patrol._ww_joining_outcome = self
        return result

    cls.execute_outcome = execute
    cls._ww_trial_outcome = True


def install_patrol(cls):
    if getattr(cls, "_ww_trial_patrol", False):
        return
    native = cls.proceed_patrol

    @wraps(native)
    def proceed(self, path="proceed"):
        from scripts.game_structure import game
        from wilder_worlds_core.hearing_jurisdiction import current_group

        world = game.clan
        group = current_group(self.patrol_leader, world)
        place = scope(self)
        self._ww_joining_outcome = None
        result = native(self, path)
        if game.clan is world:
            try:
                record(game, self, path, group, place, self._ww_joining_outcome, result)
                from .joining_patrol_conditions import record as record_conditions

                record_conditions(
                    game, self, path, group, place, self._ww_joining_outcome, result
                )
            except Exception:
                logging.getLogger(__name__).exception(
                    "Native trial encounter retained for review"
                )
        return result

    cls.proceed_patrol = proceed
    cls._ww_trial_patrol = True

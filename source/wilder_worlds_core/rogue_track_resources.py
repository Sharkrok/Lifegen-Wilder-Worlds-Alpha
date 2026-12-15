from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json

from .rogue_track_sources import STATES, specification, disposition

METADATA = "ww_rogue_track"
FIELDS = frozenset(("event", "bank", "index", "source_sha256", "status"))


def metadata(outcome):
    value = getattr(outcome, "_ww_rogue_track", None)
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or set(value) != FIELDS
        or not isinstance(value.get("event"), str)
        or value.get("bank") not in ("success_outcomes", "fail_outcomes")
        or type(value.get("index")) is not int
        or value["index"] < 0
    ):
        raise ValueError("The rogue encounter source needs review.")
    spec = specification(value["event"], value["bank"], value["index"])
    if (
        spec is None
        or spec["mode"] != "rogue"
        or value["source_sha256"] != spec["original_sha256"]
        or value["status"] != disposition(value["event"], value["bank"], value["index"])
    ):
        raise ValueError("The rogue encounter no longer matches its reviewed branch.")
    return value


@lru_cache(maxsize=32)
def english(location):

    path = Path("resources/lang/en/patrols") / location
    return {
        row["patrol_id"]: row for row in json.loads(path.read_text(encoding="utf-8"))
    }


def corrected(rows, location):
    if "/border/" not in location:
        return rows
    result = []
    for original in rows:
        identifier = original.get("patrol_id")
        if identifier not in STATES:
            result.append(original)
            continue
        row = deepcopy(original)
        for bank in ("success_outcomes", "fail_outcomes"):
            for index, outcome in enumerate(row.get(bank, ())):
                spec = specification(identifier, bank, index)
                if spec is None:
                    continue
                digest = sha256(outcome["text"].encode("utf-8")).hexdigest()
                if digest != spec["original_sha256"]:
                    canonical = english(location).get(identifier, {}).get(bank, ())
                    if (
                        index >= len(canonical)
                        or sha256(canonical[index]["text"].encode("utf-8")).hexdigest()
                        != spec["original_sha256"]
                    ):
                        raise ValueError(
                            "The native track encounter changed before authoring: "
                            + identifier
                        )
                    outcome = row[bank][index] = deepcopy(canonical[index])
                if spec["mode"] == "clan":
                    continue
                outcome["text"] = spec["text"]
                if spec["mode"] != "rogue":
                    continue
                outcome["new_cat"] = [
                    ["meeting", "rogue", "age:adult", "exists", "unknown"]
                ]
                if spec["victim"] is not None:
                    outcome["dead_cats"] = []
                    scars = next(
                        (
                            entry.get("scars")
                            for entry in outcome.get("injury", ())
                            if entry.get("scars")
                        ),
                        None,
                    )
                    injury = dict(cats=[spec["victim"]], injuries=["claw-wound"])
                    if scars:
                        injury["scars"] = scars
                    outcome["injury"] = [injury]
                    outcome["history_text"] = dict(
                        scar="m_c was wounded by WWROGUEREF while following a border trail.",
                        death="m_c died from wounds inflicted by WWROGUEREF while following a border trail.",
                    )
                effects = outcome.setdefault("relationships", [])
                for effect in effects:
                    for field in ("cats_from", "cats_to"):
                        if effect.get(field) in (["some_clan"], ["clan"]):
                            effect[field] = ["patrol"]
                    for field, text in effect.get("log", {}).items():
                        effect["log"][field] = text.replace("heard that", "saw that")
                effects.append(
                    dict(
                        cats_from=["patrol"],
                        cats_to=["n_c:0"],
                        values=["trust", "comfort"],
                        amount=-8 if spec["victim"] else -3,
                        mutual=True,
                        log=dict(
                            cats_from="A hostile border encounter damaged their trust."
                        ),
                    )
                )
                outcome[METADATA] = dict(
                    event=identifier,
                    bank=bank,
                    index=index,
                    source_sha256=spec["original_sha256"],
                    status=disposition(identifier, bank, index),
                )
        result.append(row)
    return result

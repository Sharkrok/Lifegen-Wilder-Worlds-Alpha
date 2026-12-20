from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json

from .rogue_track_sources import BRANCHES, STATES, specification, disposition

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


def trail_effects(outcome, spec, key, solo):
    status = disposition(*key)
    scene = BRANCHES[key]
    effects = outcome.setdefault("relationships", [])
    for effect in effects:
        for field in ("cats_from", "cats_to"):
            effect[field] = [
                "patrol" if selector in ("some_clan", "clan") else selector
                for selector in effect[field]
            ]
        origins, targets = effect["cats_from"], effect["cats_to"]
        if "n_c:0" in origins or "n_c:0" in targets:
            actor = "cat_to" if "n_c:0" in origins else "cat_from"
            if spec["victim"]:
                line = f"{actor} wants nothing more to do with the rogue."
            elif status == "A":
                line = f"{actor} and the rogue parted on bad terms at the border."
            else:
                line = f"{actor} has a score to settle with the rogue."
        elif origins == targets == ["patrol"]:
            if scene in (11, 27, 35, 70, 78):
                line = "The ambush went so smoothly that the patrol wants to try it again."
            elif effect["amount"] > 0:
                line = "Next time there’s trouble at the border, these cats know they can count on each other."
            else:
                line = "The cats head home less sure they can count on each other."
        elif effect["amount"] < 0:
            if spec["victim"]:
                line = "cat_from wishes cat_to had been more careful around the rogue."
            elif scene == 63:
                line = "cat_from is angry that cat_to charged before the signal."
            elif scene == 37:
                line = "cat_from watched the rogue ignore cat_to and mark the tree anyway."
            elif effect.get("mutual"):
                line = "cat_from and cat_to disagree over how they lost the rogue."
            else:
                line = "cat_from has doubts about following cat_to into danger again."
        elif status != "A":
            line = "cat_from admires how calmly cat_to spoke to the rogue."
        elif scene in (19, 42):
            line = "cat_from can’t help smiling at the way cat_to stood up to the rogue."
        elif scene in (72, 76):
            line = "cat_from is glad cat_to knew the ground so well."
        elif effect.get("mutual"):
            if scene in (12, 17, 28, 29, 38):
                line = "cat_from and cat_to fought well side by side."
            elif scene in (2, 30, 31, 39):
                line = "cat_from and cat_to got the rogue across the border without a fight."
            else:
                line = "cat_from and cat_to made a good team at the border."
        else:
            line = "cat_from was impressed by the way cat_to handled the rogue."
        effect["log"] = dict(cats_from=line)

    if spec["victim"]:
        wary = ("cat_from flinches at the faintest trace of that scent."
                if solo else "Even a trace of the rogue’s scent sets the patrol on edge.")
    elif status == "A":
        wary = ("cat_from will be watching for that scent along the border."
                if solo else "The patrol will be watching for that scent along the border.")
    else:
        wary = ("cat_from keeps glancing back, half expecting the rogue to follow."
                if solo else "The cats keep glancing back, half expecting the rogue to follow.")
    effects.append(dict(
        cats_from=["patrol"], cats_to=["n_c:0"], values=["trust", "comfort"],
        amount=-8 if spec["victim"] else -3, mutual=True, log=dict(cats_from=wary),
    ))


def corrected(rows, location, *, originals=None):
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
                    known = english(location) if originals is None else originals
                    canonical = known.get(identifier, {}).get(bank, ())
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
                trail_effects(outcome, spec, (identifier, bank, index), row.get("max_cats") == 1)
                outcome[METADATA] = dict(
                    event=identifier,
                    bank=bank,
                    index=index,
                    source_sha256=spec["original_sha256"],
                    status=disposition(identifier, bank, index),
                )
        result.append(row)
    return result

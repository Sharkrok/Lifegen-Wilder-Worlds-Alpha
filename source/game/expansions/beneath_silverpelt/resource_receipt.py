"""Review journey supply provenance without importing the resource expansion."""

from math import isfinite
import json


def review(row, arc, clan, moon):
    if clan is None:
        try:
            value = json.loads(row["key"].split(":", 1)[1])
            clan = value[0]
            if not isinstance(clan, str) or not clan:
                raise ValueError()
        except (ValueError, TypeError, KeyError, IndexError, AttributeError):
            raise ValueError("Journey resource world needs review") from None
    expected = {
        "version",
        "key",
        "party",
        "departure_tick",
        "disposition",
        "settled_tick",
        "packed_prey",
        "packed_herbs",
        "returned_prey",
        "returned_herbs",
    }
    if (
        not isinstance(row, dict)
        or set(row) != expected
        or type(row["version"]) is not int
        or row["version"] != 1
        or row["key"]
        != "ww_journey_v1:" + json.dumps([clan, arc["id"]], separators=(",", ":"))
        or not isinstance(row["party"], list)
        or len(row["party"]) < 2
        or len(row["party"]) != len(set(row["party"]))
        or any(not isinstance(v, str) or not v for v in row["party"])
        or type(row["departure_tick"]) is not int
        or not arc["started"] * 4 <= row["departure_tick"] <= moon * 4 + 3
        or row["disposition"] not in ("away", "returned", "lost")
    ):
        raise ValueError("Journey resource receipt needs review")
    settled = row["settled_tick"]
    if row["disposition"] == "away":
        if settled is not None or arc["stage"] not in ("outward", "trial", "returning"):
            raise ValueError("Journey resource departure phase needs review")
    elif (
        arc["stage"] not in ("watching", "concluded")
        or row["disposition"] == "lost"
        and arc["stage"] != "concluded"
        or type(settled) is not int
        or not row["departure_tick"] <= settled <= moon * 4 + 3
    ):
        raise ValueError("Journey resource settlement date needs review")
    for field in ("packed_prey", "returned_prey"):
        values = row[field]
        if (
            not isinstance(values, dict)
            or set(values) != {f"expires_in_{i}" for i in range(1, 5)}
            or any(
                type(v) not in (int, float) or not isfinite(v) or v < 0
                for v in values.values()
            )
        ):
            raise ValueError("Journey prey receipt needs review")
    for field in ("packed_herbs", "returned_herbs"):
        values = row[field]
        if (
            not isinstance(values, dict)
            or set(values) != {"storage", "collected"}
            or any(not isinstance(v, dict) for v in values.values())
        ):
            raise ValueError("Journey herb receipt needs review")
        for name, ages in values["storage"].items():
            if (
                not isinstance(name, str)
                or not name
                or not isinstance(ages, list)
                or any(type(v) is not int or v < 0 for v in ages)
            ):
                raise ValueError("Journey herb receipt ages need review")
        for name, value in values["collected"].items():
            if (
                not isinstance(name, str)
                or not name
                or type(value) is not int
                or value < 0
            ):
                raise ValueError("Journey herb receipt count needs review")
    if row["disposition"] in ("away", "lost") and (
        any(row["returned_prey"].values())
        or any(sum(v) for v in row["returned_herbs"]["storage"].values())
        or any(row["returned_herbs"]["collected"].values())
    ):
        raise ValueError("Unreturned journey cannot claim returned stock")
    return row

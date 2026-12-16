from copy import deepcopy
from hashlib import sha256
import json
import re

FIELD = "reported_account"
SECOND_PERSON = re.compile(r"\b(?:you|your|yours|yourself|yourselves)\b", re.I)


def seal(value):
    return sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()


def define(raw, text, participants, actors):

    value = dict(
        schema=1,
        source_contract=sha256(raw.encode()).hexdigest(),
        text=text,
        participants=list(participants),
        actors=list(actors),
    )
    value["contract"] = seal(value)
    if not valid(value):
        raise ValueError("The authored patrol account needs review.")
    return value


def valid(value):
    if (
        not isinstance(value, dict)
        or set(value)
        != {"schema", "source_contract", "text", "participants", "actors", "contract"}
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("source_contract"), str)
        or re.fullmatch("[0-9a-f]{64}", value["source_contract"]) is None
        or not isinstance(value.get("text"), str)
        or not value["text"].strip()
    ):
        return False
    for key in ("participants", "actors"):
        rows = value.get(key)
        if (
            not isinstance(rows, list)
            or not rows
            or any(not isinstance(i, str) or not i for i in rows)
            or len(rows) != len(set(rows))
        ):
            return False
    return set(value["actors"]) <= set(value["participants"]) and value.get(
        "contract"
    ) == seal({key: item for key, item in value.items() if key != "contract"})


def matches(account, report):
    return (
        valid(account)
        and account["source_contract"] == report.get("source_contract")
        and account["participants"]
        == [cat["id"] for cat in report.get("participants", ())]
    )


def project(patrol, report):
    definitions = getattr(patrol.patrol_event, "_ww_public_accounts", None)
    if definitions is None:
        return
    if not isinstance(definitions, dict):
        raise ValueError("The patrol accounts need review.")
    account = definitions.get(report["source_contract"])
    if not matches(account, report):
        raise ValueError(
            "The public account does not match the witnessed patrol and its participants."
        )
    report[FIELD] = deepcopy(account)


def names(party):
    values = [cat["name"] for cat in party]
    return (
        values[0] if len(values) == 1 else ", ".join(values[:-1]) + " and " + values[-1]
    )


def text(report):
    from . import border_accounts

    border = border_accounts.account(report)
    if border:
        return border[1]
    if report.get("public_outcome"):
        return report["public_outcome"]
    account = report.get(FIELD)
    if account is not None:
        if not matches(account, report):
            raise ValueError("The saved public patrol account needs review.")
        return account["text"]
    original = report["outcome"]
    if SECOND_PERSON.search(original) is None:
        return original

    kinds = report.get("patrol_types", ())
    purpose = (
        "herb-gathering"
        if any(kind in ("med", "herb_gathering") for kind in kinds)
        else "training"
        if "training" in kinds
        else "hunting"
        if "hunting" in kinds
        else "border"
        if "border" in kinds
        else "Clan"
    )
    summary = (
        "The "
        + purpose
        + " outing at "
        + report["territory"]
        + " involved "
        + names(report["participants"])
        + "."
    )
    if report["path"] == "decline":
        summary += " The group chose not to attempt the encounter."
    elif report["success"] is True:
        summary += " The patrol reported a successful outcome."
    elif report["success"] is False:
        summary += " The patrol reported that the attempt did not go as planned."
    return summary

KNOWN = "ww_known_deaths"
EPOCH = "ww_death_episode"


def episode(cat):
    from .death_episodes import token

    return token(cat)


def last_group(cat):
    return str(cat.status.get_last_living_group())


def reports(game):
    return (
        (game.clan.your_cat.history.beginning or {})
        .get("brook_gatherings", {})
        .get("reports", [])
    )


def subject(fact):
    key = str(fact.get("key", ""))
    return (
        key.split("|")[1]
        if key.startswith("death|") and len(key.split("|")) >= 2
        else None
    )


def knowledge_groups(cause, game):
    groups = set()
    token = episode(cause)
    legacy = (
        EPOCH not in (cause.history.beginning or {})
        and getattr(cause, "revives", 0) == 0
    )
    for report in reports(game):
        if not report.get("delivered") or report.get("superseded"):
            continue
        if any(
            subject(fact) == str(cause.ID)
            and (
                fact.get("ww_death_episode") == token
                or fact.get("ww_death_episode") is None
                and legacy
            )
            for fact in report.get("facts", [])
        ):
            groups.update(
                str(group)
                for group, ids in report.get("delegations", {}).items()
                if ids
            )
    return groups


def known(recipient, cause, game):
    if str(recipient.status.group_ID) == last_group(cause):
        return True
    if episode(cause) in (recipient.history.beginning or {}).get(KNOWN, {}):
        return True
    return str(recipient.status.group_ID) in knowledge_groups(cause, game)


def recorded_receipt(recipient, tag):
    from .conversation_deaths import valid_receipt

    if valid_receipt(recipient.history.beginning, str(recipient.ID), tag):
        return True
    receipt = (recipient.history.beginning or {}).get(KNOWN, {}).get(tag)
    if isinstance(receipt, dict):
        if (
            receipt.get("source") == "Gathering"
            and isinstance(receipt.get("report"), str)
            and receipt["report"]
        ):
            return True
        if (
            receipt.get("source") == "private_message"
            and receipt.get("recipient") == str(recipient.ID)
            and isinstance(receipt.get("messenger"), str)
            and receipt["messenger"]
            and type(receipt.get("tick")) is int
            and type(receipt.get("death_tick")) is int
            and 0 <= receipt["death_tick"] <= receipt["tick"]
        ):
            return True
    return False


def known_episode(recipient, cause, tag, game):
    if recorded_receipt(recipient, tag):
        return True

    return tag == episode(cause) and known(recipient, cause, game)


def known_memory(recipient, row, owner, game):

    if row.get("schema") != 1:
        return False
    if str(recipient.ID) in row.get("known_by", []):
        return True
    if recorded_receipt(recipient, row["episode"]):
        return True
    cause = owner.all_cats.get(row["cause"])
    return cause is not None and known_episode(recipient, cause, row["episode"], game)

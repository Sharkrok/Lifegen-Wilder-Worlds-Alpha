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


def death_reports(cause, game):
    token = episode(cause)
    legacy = (
        EPOCH not in (cause.history.beginning or {})
        and getattr(cause, "revives", 0) == 0
    )
    for report in reports(game):
        if not report.get("delivered") or report.get("superseded"):
            continue
        if any(
            (
                subject(f) == str(cause.ID)
                and (
                    f.get("ww_death_episode") == token
                    or (f.get("ww_death_episode") is None and legacy)
                )
                for f in report.get("facts", [])
            )
        ):
            yield report


def knowledge_groups(cause, game):
    return {str(group) for report in death_reports(cause, game)
            for group, ids in report.get("delegations", {}).items() if ids}


def player_source(recipient, cause, game):
    from .personal_feed import gathering_source

    for report in death_reports(cause, game):
        speaker = gathering_source(report, recipient, report.get("player_group", "1"))
        if speaker:
            return speaker
    return None


def known(recipient, cause, game, groups=None):
    if str(recipient.status.group_ID) == last_group(cause):
        return True
    tag = episode(cause)
    if recipient is game.clan.your_cat:
        if confirmed_receipt(recipient, tag, game):
            return True
        return player_source(recipient, cause, game) is not None
    if tag in (recipient.history.beginning or {}).get(KNOWN, {}):
        return True
    return str(recipient.status.group_ID) in (
        knowledge_groups(cause, game) if groups is None else groups
    )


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


def confirmed_receipt(recipient, tag, game):
    if not recorded_receipt(recipient, tag):
        return False
    receipt = (recipient.history.beginning or {}).get(KNOWN, {}).get(tag, {})
    if game is not None and recipient is game.clan.your_cat and receipt.get("source") == "Gathering":
        from .personal_feed import gathering_source

        for report in reports(game):
            if report.get("id") == receipt["report"]:
                return bool(report.get("delivered") and not report.get("superseded")
                            and gathering_source(report, recipient, report.get("player_group", "1")))
    return True


def known_episode(recipient, cause, tag, game):
    if confirmed_receipt(recipient, tag, game):
        return True

    return tag == episode(cause) and known(recipient, cause, game)


def known_memory(recipient, row, owner, game):

    if row.get("schema") != 1:
        return False
    if str(recipient.ID) in row.get("known_by", []):
        return True
    if confirmed_receipt(recipient, row["episode"], game):
        return True
    cause = owner.all_cats.get(row["cause"])
    return cause is not None and known_episode(recipient, cause, row["episode"], game)

import re
from html import unescape
from .state import ensure, read
from .transaction import changing
from .feed_attendance import identity as feed_identity

KNOWN = "ww_known_deaths"
EPOCH = "ww_death_episode"
LEGACY_MEMORIAL = " The Clan asks those gathered to honor their memory."


def episode(cat):
    from wilder_worlds_core.death_episodes import token

    return token(cat)


def _delivered(event, game):
    identifier = feed_identity(event)
    return identifier is not None and any(
        row.get("id") == identifier
        and row.get("delivered")
        and not row.get("superseded")
        for row in reports(game)
    )


def collect(owner, game, *, check_world=None):
    read(game)
    with changing(owner, game, check_world=check_world):
        removed = _collect(owner, game)

        for row in (read(game) or {}).get("pending_foreign_deaths", {}).values():
            if isinstance(row, dict) and isinstance(row.get("text"), str):
                row["text"] = row["text"].removesuffix(LEGACY_MEMORIAL)
        return removed


def queue_outsider_death(owner, game, cause, group, *, auto):

    if (
        owner.all_cats.get(str(cause.ID)) is not cause
        or not cause.dead
        or last_group(cause) != group
        or not any(str(clan.group_ID) == group for clan in game.clan.all_other_clans)
    ):
        raise ValueError("Foreign death news requires a confirmed Clan death.")
    if str(game.clan.your_cat.status.group_ID) == group:
        return False
    token = episode(cause)
    key = "death|" + str(cause.ID) + "|" + token
    entry = dict(
        group=group,
        text=str(cause.name) + " has died.",
        key=key,
        ids=[str(cause.ID)],
        moon=game.clan.age,
        ww_death_episode=token,
    )
    state = read(game)
    if state is not None and (
        not isinstance(state.get("pending_foreign_deaths", {}), dict)
        or not isinstance(state.get("announced_facts", []), list)
    ):
        raise ValueError("Saved foreign death news needs review")
    state = ensure(game, auto=auto)
    if key not in state.get("announced_facts", []):
        state.setdefault("pending_foreign_deaths", {}).setdefault(key, entry)
    return True


def beginning(cat):
    if cat.history.beginning is None:
        cat.history.beginning = {}
    return cat.history.beginning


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
            (
                subject(f) == str(cause.ID)
                and (
                    f.get("ww_death_episode") == token
                    or (f.get("ww_death_episode") is None and legacy)
                )
                for f in report.get("facts", [])
            )
        ):
            groups.update(
                (
                    str(group)
                    for group, ids in report.get("delegations", {}).items()
                    if ids
                )
            )
    return groups


def known(recipient, cause, game, groups=None):
    if str(recipient.status.group_ID) == last_group(cause):
        return True
    if episode(cause) in (recipient.history.beginning or {}).get(KNOWN, {}):
        return True
    return str(recipient.status.group_ID) in (
        knowledge_groups(cause, game) if groups is None else groups
    )


def recorded_receipt(recipient, tag):
    from wilder_worlds_core.conversation_deaths import valid_receipt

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


def recovery_context(
    event, owner, game, *, historical_lookup=None, require_player=True
):

    fields = getattr(event, "_ww_event_unknown_fields", {})
    keys = [
        key for key in ("ww_grief_recovery", "ww_grief_progression") if key in fields
    ]
    if len(keys) != 1:
        return False
    row = fields[keys[0]]
    if (
        not isinstance(row, dict)
        or set(row) != {"schema", "recipient", "cause", "episode"}
        or type(row.get("schema")) is not int
        or row["schema"] != 1
        or any(
            not isinstance(row.get(key), str) or not row[key]
            for key in ("recipient", "cause", "episode")
        )
        or row["recipient"] == row["cause"]
        or "health" not in event.types
        or "birth_death" in event.types
    ):
        return False
    historical = None

    def participant(identifier, role):
        nonlocal historical
        current = owner.all_cats.get(identifier)
        if current is not None:
            return current if role is current else None
        if (
            getattr(role, "ID", None) != identifier
            or not getattr(role, "faded", False)
            or not getattr(role, "dead", False)
        ):
            return None
        try:
            if historical_lookup is not None:
                return role if historical_lookup(identifier) is not None else None
            from pathlib import Path
            from scripts.housekeeping.datadir import get_save_dir
            from wilder_worlds_core.historical_cats import HistoricalCats

            if historical is None:
                historical = HistoricalCats(Path(get_save_dir()) / game.clan.name)
            return role if historical.get(identifier) is not None else None
        except (ValueError, TypeError, KeyError, OSError):
            return None

    recipient = participant(row["recipient"], event.cat_dict.get("m_c"))
    cause = participant(row["cause"], event.cat_dict.get("ww_grief_cause"))
    if recipient is None or cause is None:
        return False
    from wilder_worlds_core.death_record_review import token_subject

    try:
        if token_subject(row["episode"]) != cause.ID:
            return False
        from wilder_worlds_core.death_episodes import saved

        serial = row["episode"].rpartition("@")[2]
        record = saved(cause)
        if serial.startswith("legacy:"):
            if row["episode"] != episode(cause) or record is not None:
                return False
        elif record is None or not 1 <= int(serial) <= record["serial"]:
            return False
        return known_episode(recipient, cause, row["episode"], game) and (
            not require_player
            or known_episode(game.clan.your_cat, cause, row["episode"], game)
        )
    except (ValueError, TypeError, KeyError):
        return False


def death_subjects(event, owner):

    fields = getattr(event, "_ww_event_unknown_fields", {})
    if "ww_battle_deaths" in fields:
        rows = fields["ww_battle_deaths"]
        if not isinstance(rows, list) or any(
            not isinstance(row, dict)
            or set(row) != {"id", "episode"}
            or any(not isinstance(row[key], str) or not row[key] for key in row)
            for row in rows
        ):
            raise ValueError("The recorded battle deaths need review")
        return [
            cat
            for row in rows
            if (cat := owner.all_cats.get(row["id"])) is not None
            and cat.dead
            and episode(cat) == row["episode"]
        ]
    text = unescape(re.sub("<[^>]*>", " ", str(event.text)))
    if not re.search(
        "\\b(?:death|died|passing|passed away|killed|dead)\\b", text, re.I
    ):
        return []
    found = {}

    def add(cat):

        if (cat.history.beginning or {}).get(
            "brook_soul_lost"
        ) and f"{cat.name}'s spirit was destroyed" in text:
            return
        found[str(cat.ID)] = cat

    for role, cat in (getattr(event, "cat_dict", {}) or {}).items():
        if cat is None or not getattr(cat, "dead", False):
            continue
        if (
            re.search("(?<!\\w)" + re.escape(role) + "(?!\\w)", text)
            or str(cat.name) in text
        ):
            add(cat)
    for identifier in getattr(event, "cats_involved", ()) or ():
        cat = owner.all_cats.get(str(identifier))
        if cat is not None and cat.dead and (str(cat.name) in text):
            add(cat)
    if not found:
        for cat in owner.all_cats.values():
            if cat.dead and re.search(
                "(?<!\\w)" + re.escape(str(cat.name)) + "(?!\\w)", text
            ):
                add(cat)
    return list(found.values())


def _legacy_collect(owner, game):
    import re, html

    mc = game.clan.your_cat
    if mc.history.beginning is None:
        mc.history.beginning = {}
    state = mc.history.beginning.setdefault("brook_gatherings", {})
    pending = state.setdefault("pending_foreign_deaths", {})
    groups = {str(c.group_ID) for c in game.clan.all_other_clans}
    removed = 0
    for event in list(game.cur_events_list):
        if _delivered(event, game):
            continue
        if "other_clans" not in (getattr(event, "types", []) or []):
            continue
        text = html.unescape(re.sub("<[^>]*>", " ", str(event.text)))
        if not re.search("\\b(passing|death|died|passed away)\\b", text, re.I):
            continue
        if getattr(event, "_brook_private_news", False):
            continue
        if (
            "ww_battle_deaths" in getattr(event, "_ww_event_unknown_fields", {})
            or "spirit was destroyed" in text
        ):
            cats = death_subjects(event, owner)
        else:
            cats = [
                owner.fetch_cat(i) for i in getattr(event, "cats_involved", []) or []
            ]
            if not cats:
                cats = [
                    c
                    for c in owner.all_cats_list
                    if re.search("(?<!\\w)" + re.escape(str(c.name)) + "(?!\\w)", text)
                ]
        reported = []
        for cat in cats:
            if not cat or not cat.dead:
                continue
            last = cat.status.get_last_living_group()
            group = str(last)
            if group not in groups:
                continue
            key = "death|" + str(cat.ID)
            if key not in state.get("announced_facts", []):
                pending.setdefault(
                    key,
                    {
                        "group": group,
                        "text": str(cat.name) + " has died.",
                        "key": key,
                        "ids": [str(cat.ID)],
                        "moon": game.clan.age,
                    },
                )
            reported.append(cat)
        if reported:
            game.cur_events_list.remove(event)
            removed += 1
    return removed


def _collect(owner, game):
    mc = game.clan.your_cat
    pending = (
        beginning(mc)
        .setdefault("brook_gatherings", {})
        .setdefault("pending_foreign_deaths", {})
    )
    groups = {str(c.group_ID) for c in game.clan.all_other_clans}
    remove = set()
    protect = []
    protected_ids = set()
    for event in game.cur_events_list:
        from .private_lives import is_notice

        if is_notice(event) or getattr(event, "_brook_private_news", False):
            continue
        if recovery_context(event, owner, game):
            protected_ids.add(id(event))
            protect.append(
                (
                    event,
                    hasattr(event, "_brook_private_news"),
                    getattr(event, "_brook_private_news", None),
                )
            )
            event._brook_private_news = True
            continue
        if recovery_context(event, owner, game, require_player=False):
            remove.add(id(event))
            continue
        report_id = feed_identity(event)
        if report_id is not None and any(
            (
                r.get("id") == report_id
                and r.get("delivered")
                and (not r.get("superseded"))
                for r in reports(game)
            )
        ):
            continue
        text = unescape(re.sub("<[^>]*>", " ", str(event.text)))
        if re.search(
            "\\b(?:death|died|passing|passed away)\\b", text, re.I
        ) and re.search(
            "all the (?:surrounding|other) Clans|surrounding Clans", text, re.I
        ):
            remove.add(id(event))
        for cause in death_subjects(event, owner):
            if last_group(cause) not in groups or str(mc.status.group_ID) == last_group(
                cause
            ):
                continue
            token = episode(cause)
            record = (mc.history.beginning or {}).get(KNOWN, {}).get(token, {})
            personal = (
                getattr(event, "_ww_private_death_delivery", None) == token
                and record.get("source") == "private_message"
            )
            reaction = bool({"relation", "health"} & set(event.types)) and known(
                mc, cause, game
            )
            if (personal or reaction) and id(event) not in remove:
                if id(event) not in protected_ids:
                    protected_ids.add(id(event))
                    protect.append(
                        (
                            event,
                            hasattr(event, "_brook_private_news"),
                            getattr(event, "_brook_private_news", None),
                        )
                    )
                    event._brook_private_news = True
                continue
            if not knowledge_groups(cause, game):
                key = "death|" + str(cause.ID) + "|" + token
                pending.setdefault(
                    key,
                    dict(
                        group=last_group(cause),
                        text=str(cause.name) + " has died.",
                        key=key,
                        ids=[str(cause.ID)],
                        moon=game.clan.age,
                    ),
                )
            remove.add(id(event))
    if remove:
        game.cur_events_list[:] = [
            e for e in game.cur_events_list if id(e) not in remove
        ]
    try:
        return len(remove) + _legacy_collect(owner, game)
    finally:
        for event, existed, old in protect:
            if existed:
                event._brook_private_news = old
            else:
                delattr(event, "_brook_private_news")

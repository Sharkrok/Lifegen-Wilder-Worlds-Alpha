from copy import deepcopy
from functools import wraps
from hashlib import sha256
from html import escape

from .selection import tick
from .state import living_player_group
from .private_deaths import available
from .social import relationship, log_exchange
from .transaction import changing
from wilder_worlds_core.leader_lives import counter
from wilder_worlds_core.life_events import brook_record_life
from wilder_worlds_core.services import rank

KEY = "ww_leader_life_losses"
NOTICE = "ww_private_leader_life"


def review(cat, now):
    beginning = cat.history.beginning or {}
    if KEY not in beginning:
        return None
    value = beginning[KEY]
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("events"), list)
    ):
        raise ValueError("Saved leader life losses need review")
    keys = set()
    for serial, row in enumerate(value["events"], 1):
        if (
            not isinstance(row, dict)
            or row.get("key") != f"{cat.ID}@life:{serial}"
            or row["key"] in keys
            or not isinstance(row.get("group"), str)
            or not row["group"]
            or type(row.get("tick")) is not int
            or not 0 <= row["tick"] <= now
            or any(
                type(row.get(k)) is not int
                for k in ("before", "after", "history_start")
            )
            or not 0 < row["after"] < row["before"] <= 9
            or row["history_start"] < 0
            or type(row.get("confirmed")) is not bool
            or not isinstance(row.get("attempts"), dict)
        ):
            raise ValueError("Saved leader life-loss event needs review")
        keys.add(row["key"])
        if "history" in row:
            index = row.get("history_index")
            if (
                type(index) is not int
                or index < row["history_start"]
                or index >= len(cat.history.died_by or [])
                or row["history"] != cat.history.died_by[index]
                or row["history"].get("moon") != row["tick"] // 4
            ):
                raise ValueError("Saved leader life-loss cause needs review")
        for recipient, receipt in row["attempts"].items():
            if (
                not isinstance(recipient, str)
                or not recipient
                or recipient == str(cat.ID)
                or not isinstance(receipt, dict)
                or type(receipt.get("chosen")) is not bool
                or type(receipt.get("tick")) is not int
                or not row["tick"] <= receipt["tick"] <= now
                or receipt["chosen"]
                and not row["confirmed"]
            ):
                raise ValueError("Saved private life-loss receipt needs review")
    return value


def start(cat, game, before, after):

    now = tick(game)
    value = review(cat, now)
    if value is None:
        value = dict(schema=1, events=[])
        if cat.history.beginning is None:
            cat.history.beginning = {}
        cat.history.beginning[KEY] = value
    value["events"].append(
        dict(
            key=f"{cat.ID}@life:{len(value['events']) + 1}",
            group=str(cat.status.group_ID),
            tick=now,
            before=before,
            after=after,
            history_start=len(cat.history.died_by or []),
            confirmed=False,
            attempts={},
        )
    )


def pending(cat, game):
    value = review(cat, tick(game))
    if value is None or not value["events"]:
        return None
    row = value["events"][-1]
    if (
        row["tick"] == tick(game)
        and row["group"] == str(cat.status.group_ID)
        and not cat.dead
        and row["after"] == counter(cat, game).remaining
    ):
        return row
    return None


def install(owner, history_type, game):
    if owner.__dict__.get("_ww_private_leader_lives"):
        return
    native_die, native_history = owner.die, history_type.add_death

    @wraps(native_die)
    def die(cat, *args, **kwargs):
        row = pending(cat, game) if getattr(game, "clan", None) is not None else None
        key = row["key"] if row is not None else None
        result = native_die(cat, *args, **kwargs)
        current = pending(cat, game) if key is not None else None
        if current is not None and current["key"] == key:
            current["confirmed"] = True
        return result

    @wraps(native_history)
    def add_death(history, death_text, condition=None, other_cat=None):
        before = len(history.died_by or [])
        result = native_history(
            history, death_text, condition=condition, other_cat=other_cat
        )
        cat = history.cat
        if (
            cat is not None
            and getattr(game, "clan", None) is not None
            and len(history.died_by or []) == before + 1
        ):
            row = pending(cat, game)
            entry = history.died_by[-1]
            if (
                row is not None
                and "history" not in row
                and before >= row["history_start"]
                and entry.get("text") != "multi_lives"
                and entry.get("moon") == row["tick"] // 4
            ):
                row["history_index"] = before
                row["history"] = deepcopy(entry)
        return result

    owner.die, history_type.add_death = die, add_death
    owner._ww_private_leader_lives = True


def close(first, second):
    relation = first.relationships.get(str(second.ID))
    return bool(
        relation is not None
        and relation.trust >= 60
        and relation.comfort >= 60
        and max(relation.like, relation.romance) >= 70
    )


def chance(save, key, recipient):
    return (
        int(
            sha256(f"{save}|private-life|{key}|{recipient}".encode()).hexdigest()[:8],
            16,
        )
        % 100
        < 5
    )


def is_notice(event):
    from wilder_worlds_core.leader_event_privacy import public_news

    return not public_news(event)


def known_accounts(owner, game, leader, recipient):

    if leader is recipient or any(
        owner.all_cats.get(str(cat.ID)) is not cat for cat in (leader, recipient)
    ):
        return ()
    try:
        value = review(leader, tick(game))
    except (ValueError, KeyError, TypeError):
        return ()
    beginning = recipient.history.beginning
    memories = (
        beginning.get("brook_life_events", ()) if isinstance(beginning, dict) else ()
    )
    if value is None or not isinstance(memories, (list, tuple)):
        return ()
    from wilder_worlds_core.personal_history import WITNESSES

    accounts = []
    for loss in value["events"]:
        receipt = loss["attempts"].get(str(recipient.ID))
        if (
            not loss["confirmed"]
            or "history" not in loss
            or not receipt
            or not receipt["chosen"]
        ):
            continue
        key = loss["key"] + "|private|" + str(recipient.ID)
        matching = [
            row for row in memories if isinstance(row, dict) and row.get("key") == key
        ]
        if len(matching) != 1:
            continue
        row = matching[0]
        details, witness = row.get("details"), row.get(WITNESSES)
        if (
            row.get("kind") != "Private leader news"
            or not isinstance(row.get("text"), str)
            or type(row.get("moon")) is not int
            or row["moon"] != receipt["tick"] // 4
            or not isinstance(row.get("involved"), list)
            or any(not isinstance(value, str) for value in row["involved"])
            or len(row["involved"]) != 2
            or set(row["involved"]) != {leader.ID, recipient.ID}
            or not isinstance(details, dict)
            or details.get("private") is not True
            or details.get("source_loss") != loss["key"]
            or type(details.get("ww_tick")) is not int
            or details["ww_tick"] != receipt["tick"]
            or not isinstance(witness, dict)
            or type(witness.get("schema")) is not int
            or witness["schema"] != 1
            or not isinstance(witness.get("ids"), list)
            or any(not isinstance(value, str) for value in witness["ids"])
            or len(witness["ids"]) != 2
            or set(witness["ids"]) != {leader.ID, recipient.ID}
        ):
            continue
        accounts.append(dict(text=row["text"], moon=row["moon"]))
    return tuple(accounts)


def notice_visible(owner, game, text, marker, viewer):

    if marker is None:
        if (
            not isinstance(text, str)
            or viewer is None
            or owner.all_cats.get(str(viewer.ID)) is not viewer
        ):
            return False
        return any(
            row["text"].strip() == text.strip()
            for leader in owner.all_cats.values()
            if leader is not viewer
            for row in known_accounts(owner, game, leader, viewer)
        )
    if (
        not isinstance(marker, dict)
        or set(marker) != {"leader", "recipient", "loss", "tick"}
        or any(
            not isinstance(marker[k], str) or not marker[k]
            for k in ("leader", "recipient", "loss")
        )
        or type(marker["tick"]) is not int
        or not 0 <= marker["tick"] <= tick(game)
        or viewer is None
        or marker["recipient"] != str(viewer.ID)
        or owner.all_cats.get(str(viewer.ID)) is not viewer
    ):
        return False
    leader = owner.all_cats.get(marker["leader"])
    if leader is None:
        return False
    try:
        value = review(leader, tick(game))
    except (ValueError, KeyError, TypeError):
        return False
    loss = (
        next((r for r in value["events"] if r["key"] == marker["loss"]), None)
        if value
        else None
    )
    receipt = loss["attempts"].get(str(viewer.ID)) if loss else None
    return bool(
        isinstance(text, str)
        and receipt
        and receipt["chosen"]
        and receipt["tick"] == marker["tick"]
        and any(
            row["text"].strip() == text.strip() and row["moon"] == marker["tick"] // 4
            for row in known_accounts(owner, game, leader, viewer)
        )
    )


def _advance(owner, game, *, event_factory):
    from .disclosures import history_cause

    home, now = living_player_group(game), tick(game)
    if home is None:
        return []
    groups = {"1"} | {str(clan.group_ID) for clan in game.clan.all_other_clans}
    new = []
    for leader in sorted(owner.all_cats.values(), key=lambda cat: str(cat.ID)):
        value = review(leader, now)
        if (
            value is None
            or leader.dead
            or rank(leader) != "leader"
            or str(leader.status.group_ID) not in groups - {home}
            or not available(game, leader)
        ):
            continue
        # A leader must actually know and meet the recipient. No random patrol
        # or inferred third-party confidant receives this information.
        recipients = [
            cat
            for cat in owner.all_cats.values()
            if str(cat.status.group_ID) == home
            and not cat.dead
            and available(game, cat)
            and close(leader, cat)
            and close(cat, leader)
        ]
        if not recipients:
            continue
        if any(
            receipt["chosen"] and receipt["tick"] == now
            for row in value["events"]
            for receipt in row["attempts"].values()
        ):
            continue
        for row in value["events"]:
            if (
                not row["confirmed"]
                or row["group"] != str(leader.status.group_ID)
                or "history" not in row
            ):
                continue
            cause = history_cause(leader, row["history"])
            if cause is None:
                continue
            for recipient in sorted(recipients, key=lambda cat: str(cat.ID)):
                identifier = str(recipient.ID)
                if identifier in row["attempts"]:
                    continue
                chosen = chance(game.clan.name, row["key"], identifier)
                row["attempts"][identifier] = dict(tick=now, chosen=chosen)
                if not chosen:
                    continue
                lost = row["before"] - row["after"]
                count = "one life" if lost == 1 else f"{lost} lives"
                text = (
                    f"During a private meeting near the border, {escape(str(leader.name))} tells "
                    f"{escape(str(recipient.name))} that {escape(str(leader.name))} lost {count} from {cause}. "
                    f"{escape(str(leader.name))} survived, and asks that the news stay between them."
                )
                relationship(recipient, leader, {"trust": 4, "comfort": 3})
                relationship(leader, recipient, {"trust": 3, "comfort": 4})
                log_exchange(
                    leader,
                    recipient,
                    f"{escape(str(leader.name))} and {escape(str(recipient.name))} pause for a quiet conversation.",
                )
                brook_record_life(
                    [leader, recipient],
                    game.clan.age,
                    game.clan.name,
                    "Private leader news",
                    text,
                    dict(ww_tick=now, source_loss=row["key"], private=True),
                    key=row["key"] + "|private|" + identifier,
                    recipients=[identifier],
                    observers=[str(leader.ID), identifier],
                )
                if recipient is game.clan.your_cat:
                    event = event_factory(
                        text,
                        ["other_clans", "relation"],
                        cats_involved=[leader.ID, recipient.ID],
                    )
                    event._ww_event_unknown_fields = {
                        NOTICE: dict(
                            leader=str(leader.ID),
                            recipient=identifier,
                            loss=row["key"],
                            tick=now,
                        )
                    }
                    game.cur_events_list.append(event)
                    new.append(event)
                break
            else:
                continue
            if chosen:
                break
    return new


def advance(owner, game, *, event_factory):
    with changing(owner, game):
        return _advance(owner, game, event_factory=event_factory)

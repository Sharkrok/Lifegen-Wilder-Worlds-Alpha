from copy import deepcopy
from hashlib import sha256
from html import escape
from . import death_news as news, grief
from .transaction import changing
from .selection import tick
from .social import log_exchange, relationship
from .state import living_player_group

BONDS = "ww_known_bonds"


def bond_key(first, second):
    return "|".join(sorted((str(first.ID), str(second.ID))))


def close(first, second):
    relation = first.relationships.get(str(second.ID))
    return bool(
        relation is not None
        and getattr(relation, "trust", 0) >= 30
        and getattr(relation, "comfort", 0) >= 30
        and (
            getattr(relation, "like", 0) >= 60 or getattr(relation, "romance", 0) >= 60
        )
    )


def present(game, cat):
    if not getattr(cat, "in_camp", False):
        return False
    from wilder_worlds_core.services import optional_callback

    traveling = optional_callback(game, "native.camp.away_on_journey")
    if traveling is not None and traveling(cat):
        return False
    namespace = getattr(game.clan, "ww_clan_expeditions", None)
    if namespace is None:
        return True
    if (
        not isinstance(namespace, dict)
        or namespace.get("schema") != 1
        or not isinstance(namespace.get("store"), dict)
    ):
        raise ValueError("Saved travel availability needs review")
    value = namespace["store"].get("ww_report_expeditions")
    if value is None:
        return True
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("leads"), dict)
    ):
        raise ValueError("Saved travel availability needs review")
    for lead in value["leads"].values():
        if lead.get("status") == "in_progress":
            attempts = lead.get("attempts", [])
            if attempts and str(cat.ID) in map(str, attempts[-1].get("party", [])):
                return False
    return True


def available(game, cat):
    from wilder_worlds_core.hearing_jurisdiction import current_group, shunned

    group = current_group(cat, game.clan)
    return (
        group is not None
        and not getattr(cat, "faded", False)
        and cat.moons >= 6
        and not cat.status.is_lost(group)
        and not shunned(cat, group)
        and not cat.not_working()
        and present(game, cat)
    )


def bond_evidence(messenger, recipient, cause, game, death_tick):
    records = (messenger.history.beginning or {}).get(BONDS, {})
    if not isinstance(records, dict):
        raise ValueError("Saved confidant knowledge needs review")
    row = records.get(bond_key(recipient, cause))
    if (
        isinstance(row, dict)
        and row.get("source") in ("witnessed_interaction", "direct_disclosure")
        and type(row.get("tick")) is int
        and 0 <= row["tick"] <= death_tick
        and row.get("observer") == str(messenger.ID)
        and sorted(row.get("cats", [])) == sorted((str(recipient.ID), str(cause.ID)))
    ):
        return deepcopy(row)
    namespace = getattr(game.clan, "ww_clan_expeditions", None) or {}
    world = namespace.get("store", {}).get("neighbor_life", {})
    for event in world.get("events", []):
        if (
            event.get("kind") == "relationship_revealed"
            and event.get("public") is True
            and isinstance(event.get("id"), str)
            and event["id"]
            and type(event.get("tick")) is int
            and 0 <= event["tick"] <= death_tick
            and sorted(map(str, event.get("cats", [])))
            == sorted((str(recipient.ID), str(cause.ID)))
            and str(messenger.status.group_ID) in map(str, event.get("clans", []))
        ):
            return dict(
                source="relationship_revealed", event=event["id"], tick=event["tick"]
            )
    return None


def record_disclosure(owner, game, speaker, listener, partner):
    if (
        len({str(cat.ID) for cat in (speaker, listener, partner)}) != 3
        or any(
            owner.all_cats.get(str(cat.ID)) is not cat or cat.dead
            for cat in (speaker, listener, partner)
        )
        or speaker.status.group_ID != listener.status.group_ID
        or not available(game, speaker)
        or not available(game, listener)
        or not close(speaker, partner)
    ):
        raise ValueError(
            "A present living participant must disclose their own close bond"
        )
    review(listener.history.beginning or {}, str(listener.ID), tick(game))
    news.beginning(listener).setdefault(BONDS, {})[bond_key(speaker, partner)] = dict(
        source="direct_disclosure",
        observer=str(listener.ID),
        speaker=str(speaker.ID),
        cats=sorted((str(speaker.ID), str(partner.ID))),
        tick=tick(game),
    )


def disclose(owner, game, value, now):
    if now <= value.get("last_disclosure_tick", -1):
        return
    value["last_disclosure_tick"] = now
    home = living_player_group(game)
    if home is None:
        return
    other_groups = (
        {"1"} | {str(clan.group_ID) for clan in game.clan.all_other_clans}
    ) - {home}
    for speaker in sorted(owner.all_cats.values(), key=lambda cat: str(cat.ID)):
        if str(speaker.status.group_ID) not in other_groups or not available(
            game, speaker
        ):
            continue
        for partner_id in sorted(speaker.relationships):
            partner = owner.all_cats.get(partner_id)
            if (
                partner is None
                or partner.dead
                or str(partner.status.group_ID) != home
                or not close(speaker, partner)
                or not close(partner, speaker)
            ):
                continue
            options = [
                cat
                for cat in owner.all_cats.values()
                if cat is not speaker
                and cat is not partner
                and cat.status.group_ID == speaker.status.group_ID
                and close(speaker, cat)
                and close(cat, speaker)
                and available(game, cat)
                and bond_evidence(cat, partner, speaker, game, now) is None
            ]
            if not options:
                continue
            listener = sorted(options, key=lambda cat: str(cat.ID))[0]
            seed = f"{game.clan.name}|confide|{now}|{speaker.ID}|{partner.ID}|{listener.ID}"
            threshold = (
                2
                if str(speaker.personality.trait) in ("reserved", "secretive", "cold")
                else 8
            )
            if int(sha256(seed.encode()).hexdigest()[:8], 16) % 100 >= threshold:
                continue
            record_disclosure(owner, game, speaker, listener, partner)
            value.setdefault("disclosures", []).append(
                dict(
                    tick=now,
                    speaker=str(speaker.ID),
                    listener=str(listener.ID),
                    partner=str(partner.ID),
                    source="direct_disclosure",
                )
            )
            return


def eligible(messenger, recipient, cause, game, death_tick):
    return (
        messenger is not recipient
        and messenger is not cause
        and not messenger.dead
        and not recipient.dead
        and str(messenger.status.group_ID) == news.last_group(cause)
        and str(recipient.status.group_ID) == str(game.clan.your_cat.status.group_ID)
        and str(recipient.status.group_ID) != news.last_group(cause)
        and close(recipient, cause)
        and close(cause, recipient)
        and close(messenger, cause)
        and (
            str(getattr(cause.status, "rank", "")) != "leader"
            or (
                close(cause, messenger)
                and close(messenger, recipient)
                and close(recipient, messenger)
            )
        )
        and bond_evidence(messenger, recipient, cause, game, death_tick) is not None
    )


def chance(save, episode, recipient):
    return (
        int(sha256(f"{save}|{episode}|{recipient}".encode()).hexdigest()[:8], 16) % 100
        < 5
    )


def review(beginning, owner_id, current_tick):
    def require(condition, field):
        if not condition:
            raise ValueError(field)

    records = beginning.get(BONDS, {})
    require(isinstance(records, dict), BONDS)
    for key, row in records.items():
        require(
            isinstance(key, str)
            and isinstance(row, dict)
            and row.get("source") in ("direct_disclosure", "witnessed_interaction"),
            BONDS + ".record",
        )
        cats = row.get("cats")
        require(
            isinstance(cats, list)
            and len(cats) == 2
            and all(isinstance(i, str) and i for i in cats)
            and len(set(cats)) == 2
            and key == "|".join(sorted(cats))
            and row.get("observer") == owner_id,
            BONDS + ".participants",
        )
        require(
            type(row.get("tick")) is int and 0 <= row["tick"] <= current_tick,
            BONDS + ".tick",
        )
        if row["source"] == "direct_disclosure":
            require(row.get("speaker") in cats, BONDS + ".speaker")
    value = beginning.get(grief.KEY)
    if value is None:
        return
    require(isinstance(value, dict), grief.KEY)
    for name in ("last_disclosure_tick", "last_private_tick"):
        if name in value:
            require(type(value[name]) is int and 0 <= value[name] <= current_tick, name)
    attempts = value.get("private_attempts", {})
    require(isinstance(attempts, dict), "private_attempts")
    from wilder_worlds_core.death_record_review import token_subject

    for key, row in attempts.items():
        require(isinstance(key, str) and "|" in key, "private_attempts.key")
        token, recipient = key.rsplit("|", 1)
        token_subject(token)
        require(
            bool(recipient)
            and isinstance(row, dict)
            and isinstance(row.get("messenger"), str)
            and row["messenger"]
            and type(row.get("chosen")) is bool
            and type(row.get("tick")) is int
            and 0 <= row["tick"] <= current_tick,
            "private_attempts.record",
        )
    disclosures = value.get("disclosures", [])
    require(isinstance(disclosures, list), "disclosures")
    for row in disclosures:
        require(
            isinstance(row, dict)
            and row.get("source") == "direct_disclosure"
            and all(
                isinstance(row.get(k), str) and row[k]
                for k in ("speaker", "listener", "partner")
            )
            and len({row["speaker"], row["listener"], row["partner"]}) == 3
            and type(row.get("tick")) is int
            and 0 <= row["tick"] <= current_tick,
            "disclosures.record",
        )


class LinkError(ValueError):
    def __init__(self, cat, field):
        self.cat = str(cat)
        super().__init__(field)


def retained_history(owner, identifier):

    if identifier in owner.all_cats:
        return owner.all_cats[identifier]
    import random

    rng = random.getstate()
    existed = hasattr(owner, "disable_random")
    flag = getattr(owner, "disable_random", None)
    try:
        return owner.fetch_cat(identifier)
    finally:
        random.setstate(rng)
        if existed:
            owner.disable_random = flag
        elif hasattr(owner, "disable_random"):
            delattr(owner, "disable_random")


def review_links(cats, current_tick, *, historical_lookup=None):

    cats = tuple(cats)
    registry = {str(cat.ID): cat for cat in cats}
    roots = {}
    attempts = {}
    owners = {}

    def beginning(cat):
        value = cat.history.beginning
        if value is None:
            return {}
        if not isinstance(value, dict):
            raise LinkError(cat.ID, "private.history")
        return value

    def lookup(identifier):
        if identifier in registry:
            return registry[identifier]
        value = historical_lookup(identifier) if historical_lookup is not None else None
        if value is not None and str(value.ID) == identifier:
            registry[identifier] = value
            return value
        return None

    def knowledge(cat):
        value = beginning(cat).get(news.KNOWN, {})
        if not isinstance(value, dict) or any(
            not isinstance(row, dict)
            or row.get("source") not in ("Gathering", "private_message", "conversation")
            for row in value.values()
        ):
            raise LinkError(cat.ID, "private.knowledge_records")
        from wilder_worlds_core.conversation_deaths import valid_receipt

        for token, row in value.items():
            if row["source"] == "conversation" and not valid_receipt(
                beginning(cat), str(cat.ID), token, current_tick=current_tick
            ):
                raise LinkError(cat.ID, "conversation.knowledge_record")
        return value

    for cat in cats:
        value = beginning(cat)
        try:
            review(value, str(cat.ID), current_tick)
        except (ValueError, TypeError, KeyError) as error:
            raise LinkError(cat.ID, str(error)) from error
        roots[str(cat.ID)] = value

    for cat in cats:
        for row in knowledge(cat).values():
            if (
                not isinstance(row, dict)
                or row.get("source") != "private_message"
                or "attempt_owner" not in row
            ):
                continue
            identifier = row["attempt_owner"]
            if not isinstance(identifier, str) or not identifier:
                raise LinkError(cat.ID, "private_receipt.attempt_owner")
            holder = lookup(identifier)
            if holder is None:
                raise LinkError(cat.ID, "private_receipt.missing_ledger_owner")
            value = beginning(holder)
            try:
                review(value, identifier, current_tick)
            except (ValueError, TypeError, KeyError) as error:
                raise LinkError(cat.ID, str(error)) from error
            roots[identifier] = value
    from wilder_worlds_core.death_record_review import (
        token_subject,
        review as review_death,
    )

    for identifier, root in roots.items():
        for key, row in (root.get(grief.KEY) or {}).get("private_attempts", {}).items():
            token, recipient = key.rsplit("|", 1)
            cause = token_subject(token)
            if row["messenger"] in (recipient, cause):
                raise LinkError(identifier, "private_attempt.participants")
            if key in attempts and attempts[key] != row:
                raise LinkError(identifier, "private_attempt.conflicting_ledgers")
            attempts[key] = row
            owners.setdefault(key, set()).add(identifier)

    def check_receipt(recipient, token, row, attempt=None):
        try:
            review_death(
                {news.KNOWN: {token: row}}, str(recipient.ID), current_tick, []
            )
        except (ValueError, TypeError, KeyError) as error:
            raise LinkError(recipient.ID, str(error)) from error
        if attempt is not None and (
            attempt["chosen"] is not True
            or row["messenger"] != attempt["messenger"]
            or row["tick"] != attempt["tick"]
        ):
            raise LinkError(recipient.ID, "private_attempt.receipt_mismatch")
        key = token + "|" + str(recipient.ID)
        if "attempt_owner" in row:
            if attempt is None or row["attempt_owner"] not in owners.get(key, set()):
                raise LinkError(recipient.ID, "private_receipt.missing_attempt")
        cause = lookup(token_subject(token))
        if cause is not None:
            dated = (beginning(cause)).get(news.EPOCH)
            if (
                isinstance(dated, dict)
                and news.episode(cause) == token
                and "tick" in dated
                and dated["tick"] != row["death_tick"]
            ):
                raise LinkError(recipient.ID, "private_receipt.death_date")

    for key, attempt in attempts.items():
        token, identifier = key.rsplit("|", 1)
        recipient = lookup(identifier)
        if attempt["chosen"]:
            if recipient is None:
                raise LinkError(
                    next(iter(owners[key])), "private_attempt.missing_recipient_history"
                )
            row = knowledge(recipient).get(token)
            if not isinstance(row, dict) or row.get("source") != "private_message":
                raise LinkError(identifier, "private_attempt.missing_receipt")
            check_receipt(recipient, token, row, attempt)
        elif recipient is not None:
            row = knowledge(recipient).get(token)
            if isinstance(row, dict) and row.get("source") == "private_message":
                raise LinkError(identifier, "private_attempt.failed_but_delivered")
    for cat in cats:
        for token, row in knowledge(cat).items():
            if isinstance(row, dict) and row.get("source") == "private_message":
                check_receipt(cat, token, row, attempts.get(token + "|" + str(cat.ID)))
    return attempts


def _advance(owner, game, *, event_factory):
    now = tick(game)
    existing = review_links(
        owner.all_cats.values(),
        now,
        historical_lookup=lambda identifier: retained_history(owner, identifier),
    )
    value = grief.state(game, create=True)
    if now <= value.get("last_private_tick", -1):
        return []
    value["last_private_tick"] = now
    disclose(owner, game, value, now)
    new = []
    attempts = value.setdefault("private_attempts", {})
    home = living_player_group(game)
    if home is None:
        return new
    other_groups = (
        {"1"} | {str(clan.group_ID) for clan in game.clan.all_other_clans}
    ) - {home}
    for token, pending in list(value["pending"].items()):
        cause = owner.all_cats.get(pending["cause"])
        if cause is None or not cause.dead or news.episode(cause) != token:
            continue
        dated = (cause.history.beginning or {}).get(news.EPOCH, {})
        death_tick = dated.get("tick")
        if type(death_tick) is not int or not 0 <= death_tick <= now:
            continue
        if news.last_group(cause) not in other_groups:
            continue
        for identifier in pending["recipients"]:
            recipient = owner.all_cats.get(identifier)
            key = token + "|" + identifier
            if (
                key in existing
                or key in attempts
                or recipient is None
                or news.known(recipient, cause, game)
                or not available(game, recipient)
            ):
                continue
            options = sorted(
                (
                    cat
                    for cat in owner.all_cats.values()
                    if eligible(cat, recipient, cause, game, death_tick)
                    and available(game, cat)
                ),
                key=lambda cat: str(cat.ID),
            )
            if not options:
                continue
            messenger = options[0]
            selected = chance(game.clan.name, token, identifier)
            attempts[key] = dict(tick=now, messenger=str(messenger.ID), chosen=selected)
            if not selected:
                continue
            proof = bond_evidence(messenger, recipient, cause, game, death_tick)
            news.beginning(recipient).setdefault(news.KNOWN, {})[token] = dict(
                source="private_message",
                messenger=str(messenger.ID),
                recipient=identifier,
                tick=now,
                death_tick=death_tick,
                bond_evidence=proof,
                attempt_owner=str(game.clan.your_cat.ID),
            )
            relationship(recipient, messenger, {"trust": 6, "respect": 3})
            relationship(messenger, recipient, {"like": 2, "comfort": 4})
            log_exchange(
                messenger,
                recipient,
                f"{escape(str(messenger.name))} takes a moment to check on {escape(str(recipient.name))}.",
            )
            if recipient is game.clan.your_cat:
                text = (
                    escape(str(messenger.name))
                    + " makes a special journey from their Clan to speak with "
                    + escape(str(recipient.name))
                    + " in private. Knowing how close "
                    + escape(str(recipient.name))
                    + " and "
                    + escape(str(cause.name))
                    + " were, they bring the news that "
                    + escape(str(cause.name))
                    + " has died."
                )
                event = event_factory(
                    text,
                    ["birth_death", "relation"],
                    cats_involved=[messenger.ID, recipient.ID, cause.ID],
                )
                event._ww_private_death_delivery = token
                game.cur_events_list.append(event)
                new.append(event)
    return new


def advance(owner, game, *, event_factory):
    with changing(owner, game):
        return _advance(owner, game, event_factory=event_factory)

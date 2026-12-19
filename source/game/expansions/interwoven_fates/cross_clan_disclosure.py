from copy import deepcopy
import random
from . import courtship, cross_clan_records as records
from .joining_native import _credit_exchange, _event, _relation
from .transfer_transaction import moving


def reaction_kind(mate, partner, new_partner):
    from scripts.game_structure import constants
    from scripts.events_module.relationship.romantic_events import RomanticEvents

    rel = _relation(mate, partner)
    config = constants.CONFIG["mates"]["poly"]
    conditions = (
        (mate, partner, "current_mate_condition"),
        (partner, mate, "current_mate_condition"),
        (mate, new_partner, "mates_to_each_other"),
        (new_partner, mate, "mates_to_each_other"),
    )
    allowed = all(
        RomanticEvents.relationship_fulfill_condition(_relation(a, b), config[key])
        for a, b, key in conditions
    )
    trait = str(mate.personality.trait).lower()
    trust = rel.trust
    bond = (rel.like + rel.romance + rel.comfort) / 3
    if allowed and trust >= 40:
        return "welcome"
    if (
        trust < 25
        or bond < 30
        or (trait in ("vengeful", "bloodthirsty", "strict", "cold") and trust < 55)
    ):
        return "breakup"
    return "argument"


def _breakup(mate, partner, text):
    fields = ("romance", "like", "trust", "comfort")
    opinions = {
        cat.ID: _relation(cat, other)
        for cat, other in ((mate, partner), (partner, mate))
    }
    before = {
        identifier: {stat: getattr(rel, stat) for stat in fields}
        for identifier, rel in opinions.items()
    }
    mate.unset_mate(partner, breakup=True, fight=True)
    for rel in opinions.values():
        rel.log.append(text)
    return {
        identifier: {
            stat: getattr(rel, stat) - before[identifier][stat] for stat in fields
        }
        for identifier, rel in opinions.items()
    }


def _react(mate, partner, new_partner, kind):
    if kind == "breakup":
        text = (
            f'"You let me find out about {new_partner.name} like this?" '
            f'{mate.name} steps away from {partner.name}. "I can’t be your mate anymore."'
        )
        local = _breakup(mate, partner, text)
        foreign = _credit_exchange(
            mate, new_partner, text, {"trust": -6, "like": -4}, {"comfort": -4}
        )
    elif kind == "welcome":
        text = (
            f'{mate.name} brushes against {partner.name}. "I’m happy for you and '
            f'{new_partner.name}. I just wish you’d told me sooner."'
        )
        local = _credit_exchange(
            mate, partner, text, {"trust": -3}, {"trust": 3, "comfort": 2}
        )
        foreign = _credit_exchange(
            mate, new_partner, text, {"like": 3, "trust": 4}, {"like": 3, "comfort": 3}
        )
    else:
        text = (
            f'"How long have you been seeing {new_partner.name}?" {mate.name} demands. '
            f'After a long argument, {mate.name} and {partner.name} agree to stay together. '
            '"No more secrets. Promise me."'
        )
        local = _credit_exchange(
            mate, partner, text, {"trust": -15, "comfort": -8}, {"comfort": -3}
        )
        foreign = _credit_exchange(
            mate, new_partner, text, {"trust": -5}, {"comfort": -3}
        )
    return text, {"existing_partners": local, "cross_clan": foreign}


def apply(pair, first, second, owner, game, *, announced=False):

    updated = deepcopy(pair)
    if updated["revealed"]:
        return updated
    kit_ids = updated.get("kit_ids", [])
    if not isinstance(kit_ids, list) or any(
        not isinstance(value, str) for value in kit_ids
    ):
        raise ValueError("Saved cross-Clan family identities need review")
    kits = []
    for identifier in dict.fromkeys(kit_ids):
        kit = owner.all_cats.get(identifier)
        if kit is None:
            raise ValueError(
                "A saved family participant is unavailable; disclosure was retained without changes"
            )
        kits.append(kit)
        beginning = kit.history.beginning
        if beginning is not None and not isinstance(beginning, dict):
            raise ValueError("Saved cross-Clan parentage needs review")
        info = (beginning or {}).get("brook_cross_parentage")
        if "brook_cross_parentage" in (beginning or {}) and not isinstance(info, dict):
            raise ValueError("Saved cross-Clan parentage needs review")
        if (
            isinstance(info, dict)
            and "known_to_clans" in info
            and type(info["known_to_clans"]) is not bool
        ):
            raise ValueError("Saved cross-Clan parentage disclosure needs review")
        from wilder_worlds_core.parentage_visibility import KEY

        returned = (beginning or {}).get(KEY)
        if returned is not None and (
            not isinstance(returned, dict)
            or type(returned.get("version")) is not int
            or returned["version"] != 1
            or type(returned.get("known_to_clan")) is not bool
            or {returned.get("public_parent"), returned.get("other_parent")}
            != {first.ID, second.ID}
        ):
            raise ValueError("The returned litter’s parentage needs review")
    pending = []
    for parent in (first, second):
        pregnancy = game.clan.pregnancy_data.get(parent.ID, {})
        if not isinstance(pregnancy, dict):
            raise ValueError("Saved cross-Clan pregnancy needs review")
        info = pregnancy.get("brook_cross_birth")
        if "brook_cross_birth" in pregnancy and not isinstance(info, dict):
            raise ValueError("Saved cross-Clan pregnancy parentage needs review")
        if (
            isinstance(info, dict)
            and "known_to_clans" in info
            and type(info["known_to_clans"]) is not bool
        ):
            raise ValueError("Saved cross-Clan pregnancy disclosure needs review")
        if info and info.get("pair_key") == updated["key"]:
            pending.append(info)
    updated["revealed"] = True
    updated["revealed_moon"] = game.clan.age
    for info in pending:
        info["known_to_clans"] = True
    if announced and getattr(game.clan, "your_cat", None) in (first, second):
        from .family_plans import current, consequence, notify
        actor = game.clan.your_cat
        mate = second if actor is first else first
        story, _ = current(actor, mate, game)
        if story and story.get("promise") == "quiet" and story.get("decision") != "tell":
            story.pop("decision", None)
            line = consequence(story, actor, mate, "tell", game)
            if line:
                notify(game, actor, line.strip(), story, "broken")
    for kit in kits:
        info = (kit.history.beginning or {}).get("brook_cross_parentage")
        if info is not None:
            info["known_to_clans"] = True
        from wilder_worlds_core.parentage_visibility import KEY

        returned = (kit.history.beginning or {}).get(KEY)
        if returned is not None:
            returned["known_to_clan"] = True
        if not kit.status.is_outsider:
            kit.backstory = "halfclan1"
    details = dict(
        pair_key=updated["key"], kit_ids=[kit.ID for kit in kits], known_to_clans=True
    )
    news = {
        "secret_mates": ("we’re mates", "are mates"),
        "secret_meetings": ("we’ve been meeting in secret", "have been meeting in secret"),
        "friends": ("we’re friends", "are friends"),
        "ended": ("we used to be close", "used to be close"),
    }.get(updated["stage"], ("we’re together", "are together"))
    if announced:
        text = f'{first.name} and {second.name} tell both Clans, "Yes, {news[0]}."'
        gains = {"trust": 3, "comfort": 2}
        details["relationship_changes"] = _credit_exchange(
            first, second, text, gains, gains
        )
    else:
        text = f"Word reaches both Clans that {first.name} and {second.name} {news[1]}."
    if kits:
        from html import escape
        from wilder_worlds_core.litter_news import joined_names

        names = joined_names([escape(str(kit.name)) for kit in kits])
        text += f" Both Clans now know they’re the parents of {names}."
    from .bond_announcements import describe

    response, reactions = describe(updated, first, second, owner, game)
    text += response
    details["clan_reactions"] = reactions
    _event(game, [first, second, *kits], "cross_clan_bond_revealed", text, details)
    reactions = updated.setdefault("mate_reactions", {})
    for partner, new_partner in ((first, second), (second, first)):
        for identifier in list(partner.mate):
            mate = owner.all_cats.get(identifier)
            if (
                mate is None
                or mate.dead
                or mate.faded
                or mate.status.is_outsider
                or mate is new_partner
                or partner.ID not in mate.mate
                or str(mate.status.group_ID) != str(partner.status.group_ID)
            ):
                continue
            key = str(partner.ID) + "|" + str(mate.ID)
            if key in reactions:
                continue
            kind = reaction_kind(mate, partner, new_partner)
            text, changes = _react(mate, partner, new_partner, kind)
            reactions[key] = dict(moon=game.clan.age, reaction=kind)
            _event(
                game,
                [mate, partner, new_partner],
                "cross_clan_mate_reaction",
                text,
                dict(
                    reaction=kind, pair_key=updated["key"], relationship_changes=changes
                ),
            )
    return updated


def reveal(
    game,
    first,
    second,
    *,
    expected_clan,
    expected_tick,
    expected_revision,
    stay_separate=False,
    rng=random,
):
    from scripts.cat.cats import Cat
    from .native import available, tick

    if not available(game):
        raise ValueError("Interwoven Fates is not selected")
    if (
        game.clan is not expected_clan
        or type(expected_tick) is not int
        or tick(game) != expected_tick
        or type(expected_revision) is not int
    ):
        raise ValueError("The active game changed. Reopen the disclosure choice.")
    if first is second or any(
        Cat.all_cats.get(str(cat.ID)) is not cat for cat in (first, second)
    ):
        raise ValueError("The cross-Clan pair changed")
    if game.clan.your_cat is not first and game.clan.your_cat is not second:
        raise ValueError("This disclosure entry requires the player's own pair")
    pair = records.find(first, second)
    if stay_separate:
        pair = courtship.player_bond(pair, first, second, game.clan.age)
    if pair is None or pair.get("revision", 0) != expected_revision:
        raise ValueError("The saved cross-Clan pair changed")
    if any(cat.dead or cat.faded or cat.status.is_outsider for cat in (first, second)):
        return dict(status="participants_unavailable")
    if stay_separate:
        from .joining_state import _trial

        if (
            pair["stage"] != "secret_mates"
            or str(first.status.group_ID) == str(second.status.group_ID)
            or pair.get("trials") is not None
            and not _trial(pair, game.clan.age)["complete"]
        ):
            return dict(status="request_unavailable")
        if pair["revealed"] and pair.get("stay_separate"):
            return dict(status="already_revealed", pair=pair)
    elif pair["revealed"]:
        return dict(status="already_revealed", pair=pair)
    with moving(game, Cat, rng=rng):
        updated = apply(pair, first, second, Cat, game, announced=True)
        if stay_separate:
            updated["stay_separate"] = True
            _event(
                game,
                [first, second],
                "cross_clan_bond_stays_separate",
                f"{first.name} and {second.name} choose to stay mates. Neither wants to leave their Clan.",
                dict(pair_key=updated["key"], known_to_clans=True),
            )
        saved = records.store(
            updated, first, second, expected_revision=expected_revision
        )
        return dict(
            status="staying_separate" if stay_separate else "revealed", pair=saved
        )

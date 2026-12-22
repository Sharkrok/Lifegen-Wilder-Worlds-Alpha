from copy import deepcopy
import random
from . import courtship, cross_clan_records as records
from .joining_native import _credit_exchange, _event
from .transfer_transaction import moving


def react_to_bond(pair, first, second, owner, game, *, witness=None):
    from wilder_worlds_core.social_residence import home_mate_reactions, household_news

    if pair["stage"] != "secret_mates" or not (pair["revealed"] or witness is not None):
        return
    reactions = pair.setdefault("mate_reactions", {})
    if pair["revealed"] and "cats" in pair:
        from .meeting_questions import admission

        for partner in (first, second):
            for identifier in partner.mate:
                mate = owner.all_cats.get(identifier)
                if mate is None or mate is first or mate is second:
                    continue
                row = admission(pair, mate, owner, game)
                if row and row["speaker"] == partner.ID and row.get("reply") in ("stay", "space"):
                    reactions.setdefault(f"{partner.ID}|{identifier}", dict(
                        moon=row["tick"] // 4, reaction="welcome" if row["reply"] == "stay" else "argument"
                    ))
    for cats, text, details in home_mate_reactions(
        first, second, owner.all_cats, game, reactions, witness=witness
    ):
        details.update(pair_key=pair["key"], known_to_clans=pair["revealed"])
        if witness is None:
            household_news(cats, text, details, game)
        else:
            _event(game, cats, "private_mate_reaction", text, details)


def managed_courtship(first, second):
    try:
        pair = records.find(first, second)
    except records.PairError:
        return True
    return pair is not None and pair["stage"] in ("secret_meetings", "secret_mates")


def public_separation(first, second):
    try:
        pair = records.find(first, second)
    except records.PairError:
        return
    if pair and pair["stage"] == "secret_mates" and pair["revealed"]:
        pair["stage"] = "ended"
        records.store(pair, first, second, expected_revision=pair["revision"])


def public_mates(first, second, owner, game):
    try:
        pair = records.find(first, second)
    except records.PairError:
        return False
    pair = pair or courtship.new_acquaintance(
        first, second, game.clan.age
    )
    if pair["stage"] == "ended":
        pair.pop("trials", None)
        pair.pop("last_trial_attempt", None)
        pair.pop("stay_separate", None)
    if pair.get("trials") is not None or pair["stage"] == "united":
        return False
    if pair["stage"] == "secret_mates" and pair["revealed"]:
        return True
    pair["stage"] = "secret_mates"
    pair.setdefault("mates_since", game.clan.age)
    if pair["revealed"]:
        react_to_bond(pair, first, second, owner, game)
    else:
        pair = apply(pair, first, second, owner, game, reported=True)
    records.store(pair, first, second, expected_revision=pair["revision"])
    return True


def apply(pair, first, second, owner, game, *, announced=False, reported=False):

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
    broken = family_breach = False
    if announced and getattr(game.clan, "your_cat", None) in (first, second):
        from .family_plans import current, consequence, notify
        actor = game.clan.your_cat
        mate = second if actor is first else first
        meeting = updated.get("ww_weekly_meeting") or {}
        broken = meeting.get("keep_private") == actor.ID
        story, _ = current(actor, mate, game)
        if story and story.get("promise") == "quiet" and story.get("decision") != "tell":
            story.pop("decision", None)
            line = consequence(story, actor, mate, "tell", game)
            if line:
                notify(game, actor, line.strip(), story, "broken")
                family_breach = True
        if broken and not family_breach:
            meeting["broken_by"] = actor.ID
        meeting.pop("keep_private", None)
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
    if broken or family_breach:
        from dialogue.voices import disposition, temperament

        text = f'Facing both Clans, {actor.name} says, “{mate.name} and I {news[1]}.”'
        close = disposition(mate, actor) in ("close", "devoted")
        loss = 12 if close or temperament(mate) == "blunt" else 8
        details["relationship_changes"] = _credit_exchange(
            actor, mate, text, {}, {} if family_breach else {"trust": -loss, "comfort": -4}
        )
    elif announced:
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
    if not reported or kits:
        from .bond_announcements import describe

        response, reactions = describe(updated, first, second, owner, game)
        text += response
        details["clan_reactions"] = reactions
        _event(game, [first, second, *kits], "cross_clan_bond_revealed", text, details)
    react_to_bond(updated, first, second, owner, game)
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

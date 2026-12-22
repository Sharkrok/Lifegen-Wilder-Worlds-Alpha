from copy import deepcopy
from functools import wraps
import random, re
from . import cross_clan_records as records
from .birth_transaction import birth as transaction
from wilder_worlds_core.life_events import brook_record_life as _record

CONTEXT = "_ww_cross_birth_context"
RECEIPTS = "ww_cross_births"


def review_pregnancy(row, mother_id, pair, lookup):

    info = row.get("brook_cross_birth")
    if (
        not isinstance(info, dict)
        or "schema" in info
        or "version" in info
        or info.get("mother_id") != mother_id
        or not isinstance(info.get("father_id"), str)
        or row.get("second_parent") != info["father_id"]
        or type(info.get("known_to_clans")) is not bool
    ):
        raise ValueError("Saved cross-Clan birth parentage needs review")
    if (
        pair is None
        or info.get("pair_key") != pair["key"]
        or mother_id == info["father_id"]
        or set(pair["cats"]) != {mother_id, info["father_id"]}
    ):
        raise ValueError("The saved birth pair needs review")
    for identifier in (mother_id, info["father_id"]):
        parent = lookup(identifier)
        if parent is None or getattr(parent, "faded", False):
            raise ValueError(
                "Archived or unavailable birth parent needs review before childbirth"
            )
    for key in ("moons", "amount"):
        if type(row.get(key)) is not int or row[key] < 0:
            raise ValueError("Saved native gestation needs review")
    if info["known_to_clans"] != pair["revealed"]:
        raise ValueError("Pregnancy and pair disclosure disagree")
    for key in ("mother_group", "father_group"):
        if not isinstance(info.get(key), str) or not info[key]:
            raise ValueError("The saved conception Clan needs review")
    if info["mother_group"] == info["father_group"]:
        raise ValueError("Saved cross-Clan conception groups disagree")
    if not isinstance(info.get("kit_ids"), list) or info["kit_ids"]:
        raise ValueError("A pending pregnancy already lists born kits")
    return info


def _info(row, mother, owner):
    info = row.get("brook_cross_birth")
    if not isinstance(info, dict) or not isinstance(info.get("father_id"), str):
        raise ValueError("Saved cross-Clan birth parentage needs review")
    father = owner.all_cats.get(info["father_id"])
    pair = records.find(mother, father) if father is not None else None
    review_pregnancy(row, mother.ID, pair, owner.all_cats.get)
    return info, father, pair


def _kits_created(kits, mother, father, clan, game, owner):
    context = getattr(game, CONTEXT, None)
    if context is None:
        return
    if (
        mother is not context["mother"]
        or father is not context["father"]
        or clan is not game.clan
    ):
        raise ValueError("Native litter parent identities changed")
    if (
        not isinstance(kits, list)
        or not kits
        or len({kit.ID for kit in kits}) != len(kits)
    ):
        raise ValueError("Native litter identities need review")
    info = context["info"]
    pair = records.find(mother, father)
    info["kit_ids"] = [kit.ID for kit in kits]
    pair["kit_ids"] = list(dict.fromkeys(pair.get("kit_ids", []) + info["kit_ids"]))
    for kit in kits:
        if (
            owner.all_cats.get(kit.ID) is not kit
            or kit.moons != 0
            or kit.status.group_ID != context["birth_group"]
            or kit.status.is_outsider != context["birth_outside"]
        ):
            raise ValueError("Newborn registration, age or Clan changed")
        if {kit.parent1, kit.parent2} != {mother.ID, father.ID}:
            raise ValueError("Native newborn ancestry changed")
        if kit.history.beginning is None:
            kit.history.beginning = {}
        if (
            not isinstance(kit.history.beginning, dict)
            or "brook_cross_parentage" in kit.history.beginning
        ):
            raise ValueError("Newborn parentage already exists or needs review")
        kit.history.beginning["brook_cross_parentage"] = deepcopy(info)
        if not context["birth_outside"]:
            kit.backstory = "halfclan1" if info["known_to_clans"] else "clanborn"
        if context["birth_group"] == "1" and not context["birth_outside"]:
            owner.outside_cats.pop(kit.ID, None)
        else:
            owner.outside_cats[kit.ID] = kit
        _record(
            [kit, mother, father] if info["known_to_clans"] else [kit, mother],
            game.clan.age,
            game.clan.name,
            "cross_clan_kit_parentage",
            (
                f"{kit.name} was born to {mother.name} and {father.name}. Both Clans know who the parents are."
                if info["known_to_clans"]
                else f"{mother.name} gave birth to {kit.name}."
            ),
            deepcopy(info) if info["known_to_clans"] else dict(known_to_clans=False),
        )
    records.store(pair, mother, father, expected_revision=pair.get("revision", 0))


def private_event(event, father):
    text = re.sub(r"<a\b[^>]*>(.*?)</a>", r"\1", str(event.text), flags=re.I | re.S)
    event.text = re.sub(
        r"(?<!\w)" + re.escape(str(father.name)) + r"(?!\w)", "an unnamed cat", text
    )
    event.cats_involved = [
        value for value in event.cats_involved if str(value) != str(father.ID)
    ]
    event.cat_dict = {
        key: value
        for key, value in event.cat_dict.items()
        if str(getattr(value, "ID", value)) != str(father.ID)
    }


def review_receipts(pair, moon, lookup):
    receipts = pair.get(RECEIPTS, {})
    if not isinstance(receipts, dict):
        raise ValueError("Saved birth receipts need review")
    required = {
        "schema",
        "mother_id",
        "father_id",
        "moon",
        "kit_ids",
        "birth_group",
        "known_to_clans",
        "followup",
    }
    for key, row in receipts.items():
        if (
            not isinstance(row, dict)
            or not required <= set(row)
            or set(row)
            - required
            - {
                "resolved_moon",
                "revelation",
                "custody",
                "request",
                "checked_moon",
                "later_custody",
                "later_custody_moon",
                "birth_outside",
            }
        ):
            raise ValueError("Unsupported birth receipt schema")
        if (
            type(row["schema"]) is not int
            or row["schema"] not in (1, 2)
            or type(row["moon"]) is not int
            or not 0 <= row["moon"] <= moon
        ):
            raise ValueError("Unsupported birth receipt version or date")
        if (
            row["schema"] == 1
            and "birth_outside" in row
            or row["schema"] == 2
            and row.get("birth_outside") is not True
        ):
            raise ValueError("Unsupported outside birth receipt")
        if (
            not isinstance(row["mother_id"], str)
            or not isinstance(row["father_id"], str)
            or {row["mother_id"], row["father_id"]} != set(pair["cats"])
        ):
            raise ValueError("Unsupported birth receipt parents")
        kits = row["kit_ids"]
        if (
            not isinstance(kits, list)
            or not kits
            or any(not isinstance(value, str) or not value for value in kits)
            or len(set(kits)) != len(kits)
            or any(
                value not in pair.get("kit_ids", []) or lookup(value) is None
                for value in kits
            )
        ):
            raise ValueError("Unsupported birth receipt litter")
        if key != row["mother_id"] + "|" + str(row["moon"]) + "|" + kits[0]:
            raise ValueError("Birth receipt identity changed")
        if "checked_moon" in row and (
            type(row["checked_moon"]) is not int
            or not row["moon"] <= row["checked_moon"] <= moon
        ):
            raise ValueError("Unsupported birth follow-up check date")
        if (
            (not isinstance(row["birth_group"], str) or not row["birth_group"])
            and not (row["schema"] == 2 and row["birth_group"] is None)
            or type(row["known_to_clans"]) is not bool
        ):
            raise ValueError("Unsupported birth group or disclosure")
        if "revelation" in row:
            if row["revelation"] not in (
                "already_known",
                "revealed",
                "kept_secret",
                "no_living_kits",
            ):
                raise ValueError("Unsupported birth revelation")
            if (
                row["revelation"] in ("already_known", "revealed")
                and not row["known_to_clans"]
                or row["revelation"] == "kept_secret"
                and row["known_to_clans"]
            ):
                raise ValueError(
                    "Birth revelation disagrees with historical disclosure"
                )
        if row["followup"] not in ("pending", "complete"):
            raise ValueError("Unsupported birth follow-up")
        if "request" in row:
            from .birth_followup import review_request

            review_request(row["request"])
        if "custody" in row:
            from .birth_custody import review as review_custody

            review_custody(row["custody"])
            if (
                row["custody"]["status"]
                in ("placed", "undisputed", "already_checked", "awaiting_leaders")
                and not row["known_to_clans"]
            ):
                raise ValueError("Secret litter has a public custody outcome")
            if row["custody"]["status"] == "placed":
                for identifier in row["custody"]["leader_ids"]:
                    if lookup(identifier) is None:
                        raise ValueError("Missing historical custody leader")
            if (
                "request" in row
                and row["request"]["destination"] is not None
                and row["request"]["destination"] != row["custody"]["father_group"]
            ):
                raise ValueError("Saved postbirth request direction changed")
        if row["followup"] == "complete" and (
            row.get("request", {}).get("status") == "pending"
            or row.get("custody", {}).get("status") == "awaiting_leaders"
            or row.get("later_custody", {}).get("status") == "awaiting_leaders"
        ):
            raise ValueError("Completed birth still has unresolved work")
        if "later_custody" in row or "later_custody_moon" in row:
            from .birth_custody import review as review_custody

            review_custody(row.get("later_custody"))
            later = row["later_custody"]
            date = row.get("later_custody_moon")
            if (
                not pair["revealed"]
                or row.get("custody", {}).get("status") != "hidden"
                or type(date) is not int
                or not max(row["moon"], pair.get("revealed_moon", 0)) <= date <= moon
                or later["status"] == "hidden"
            ):
                raise ValueError("Later custody lacks a later public disclosure")
            if any(
                later[name] != row["custody"][name]
                for name in ("mother_group", "father_group")
            ):
                raise ValueError("Later custody changed the birth Clans")
            for identifier in later.get("leader_ids", []):
                if lookup(identifier) is None:
                    raise ValueError("Missing historical later-custody leader")
        if row["followup"] == "pending":
            if "resolved_moon" in row:
                raise ValueError("Pending birth has a final resolution date")
        elif (
            type(row.get("resolved_moon")) is not int
            or not row["moon"] <= row["resolved_moon"] <= moon
        ):
            raise ValueError("Unsupported birth resolution date")


def guess_words(text, story):
    # Keep the cat’s own guess, including wrong guesses. The litter size is private.
    if "small litter" in text:
        estimate = "A flutter, then nothing. A small litter, you think. Maybe just one?"
    elif any(word in text for word in ("big litter", "large litter", "bloated")):
        estimate = "A kick on one side. Another on the other. Just how many kits are in there?"
    else:
        estimate = "You lie still, trying to count the little kicks. You lose track and start again."
    if not story.get("shared"):
        return estimate + " How much longer can you keep this to yourself?"
    if story.get("decision") in ("quiet", "lie"):
        return estimate + " You turn your nose into the moss. You almost let the other parent’s name slip."
    return estimate + " You wish the two of you could feel this together."


def local_news(game, mother, start, *, birth_group=None):
    """Native reports describe what happens in the nursery, not across a border."""
    from .birth_revelation import hears_birth_news

    if hears_birth_news(game, mother, birth_group or mother.status.group_ID):
        return
    game.cur_events_list[start:] = [
        event for event in game.cur_events_list[start:]
        if not ("birth_death" in getattr(event, "types", ())
                and (getattr(event, "cat_dict", None) or {}).get("m_c") is mother)
    ]


def _finish(context, game, owner):
    mother, father, info = context["mother"], context["father"], context["info"]
    kits = [owner.all_cats.get(identifier) for identifier in info["kit_ids"]]
    if not kits or any(kit is None for kit in kits):
        raise ValueError("The native birth did not retain its litter")
    local_news(game, mother, context["event_start"], birth_group=context["birth_group"])
    pair = records.find(mother, father)
    from .birth_revelation import apply as reveal_at_birth
    from .parentage_birth import hidden

    if (hidden(mother, kits) or context.get("protected") and any(not kit.dead for kit in kits)) and not pair["revealed"]:
        revelation = "kept_secret"
    else:
        pair, revelation = reveal_at_birth(
            pair,
            mother,
            father,
            kits,
            owner,
            game,
            random,
            birth_group=context["birth_group"],
            birth_outside=context["birth_outside"],
        )
    known = pair["revealed"]
    from .family_plans import archive
    archive(context.get("conversation"), mother, father, game, known, kits)
    for kit in kits:
        kit.history.beginning["brook_cross_parentage"]["known_to_clans"] = known
        if not context["birth_outside"]:
            kit.backstory = "halfclan1" if known else "clanborn"
    if not known:
        for event in game.cur_events_list[context["event_start"] :]:
            if father.ID in event.cats_involved:
                private_event(event, father)
    from .birth_custody import apply as settle_custody

    pair, custody = settle_custody(
        pair, mother, father, kits, info, owner, game, random
    )
    receipt = dict(
        schema=1,
        mother_id=mother.ID,
        father_id=father.ID,
        moon=game.clan.age,
        kit_ids=list(info["kit_ids"]),
        birth_group=context["birth_group"],
        known_to_clans=known,
        followup="pending",
        revelation=revelation,
        custody=custody,
    )
    if context["birth_outside"]:
        receipt.update(schema=2, birth_outside=True)
    key = mother.ID + "|" + str(game.clan.age) + "|" + kits[0].ID
    existing = pair.setdefault(RECEIPTS, {})
    if not isinstance(existing, dict) or key in existing:
        raise ValueError("Saved birth follow-up conflicts with this litter")
    existing[key] = receipt
    records.store(pair, mother, father, expected_revision=pair.get("revision", 0))
    from .birth_followup import process as follow_up

    follow_up(game, mother, father, key, owner, random)


def install(pregnancy, game):
    if getattr(pregnancy, "_ww_cross_birth_installed", False):
        raise ValueError("Cross-Clan birth hooks already installed")
    original_kits = pregnancy.get_kits
    original_birth = pregnancy.handle_two_moon_pregnant
    original_guess = pregnancy.handle_one_moon_pregnant

    @wraps(original_guess)
    def guess(cat, clan=None):
        clan = game.clan if clan is None else clan
        if clan is not game.clan or not clan.pregnancy_data.get(cat.ID, {}).get("brook_cross_birth"):
            return original_guess(cat, clan)
        start = len(game.cur_events_list)
        result = original_guess(cat, clan)
        local_news(game, cat, start)
        family = clan.pregnancy_data.get(cat.ID, {}).get("ww_private_visit_family")
        if family and cat is game.clan.your_cat:
            for event in game.cur_events_list[start:]:
                if ("birth_death" in event.types and event.cat_dict.get("m_c") is cat):
                    event.text = guess_words(event.text, family)
        return result

    @wraps(original_kits)
    def kits(
        kits_amount,
        cat=None,
        other_cat=None,
        clan=None,
        adoptive_parents=None,
        **kwargs,
    ):
        from scripts.cat.cats import Cat

        clan = game.clan if clan is None else clan
        result = original_kits(
            kits_amount, cat, other_cat, clan, adoptive_parents, **kwargs
        )
        _kits_created(result, cat, other_cat, clan, game, Cat)
        return result

    @wraps(original_birth)
    def born(cat, clan=None):
        from scripts.cat.cats import Cat
        from .native import available

        clan = game.clan if clan is None else clan
        row = clan.pregnancy_data.get(cat.ID, {})
        if not isinstance(row, dict):
            raise ValueError("Saved pregnancy needs review")
        if not available(game) or "brook_cross_birth" not in row:
            return original_birth(cat, clan)
        if clan is not game.clan:
            raise ValueError("The active birth Clan changed")
        if cat.dead:
            return original_birth(cat, clan)
        info, father, pair = _info(row, cat, Cat)
        if hasattr(game, CONTEXT):
            raise ValueError("A cross-Clan birth is already active")
        with transaction(Cat, game, pregnancy, random):
            group = cat.status.group_ID
            outside = cat.status.is_outsider
            if (
                group is None
                and not outside
                or group is not None
                and (not isinstance(group, str) or not group)
            ):
                raise ValueError("The native birth residence needs review")
            context = dict(
                mother=cat,
                father=father,
                info=info,
                birth_group=group,
                birth_outside=outside,
                event_start=len(game.cur_events_list),
                conversation=row.get("ww_private_visit_family"),
                protected=row.get("ww_private_visit_family", {}).get("answer") in ("quiet", "lie"),
            )
            setattr(game, CONTEXT, context)
            try:
                from . import parentage_covers, parentage_birth

                plan = parentage_covers.current(cat, row)
                if plan is not None and plan["stage"] == "planned":
                    result = parentage_birth.deliver(
                        plan, Cat, game, pregnancy, lambda: original_birth(cat, clan)
                    )
                else:
                    result = original_birth(cat, clan)
                _finish(context, game, Cat)
                return result
            finally:
                delattr(game, CONTEXT)

    pregnancy.handle_one_moon_pregnant = staticmethod(guess)
    pregnancy.get_kits = staticmethod(kits)
    pregnancy.handle_two_moon_pregnant = staticmethod(born)
    pregnancy._ww_cross_birth_installed = True

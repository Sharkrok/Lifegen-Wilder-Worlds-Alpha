from copy import deepcopy
import random
import re

from integration.quarter_moon.cooldowns import set_birth
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.life_events import brook_record_life
from wilder_worlds_core.parentage_visibility import KEY
from wilder_worlds_core.services import optional_callback, register_optional_callbacks
from . import parentage_records as records

ATTEMPTS = "ww_secret_litter_attempts"


def established(first, second, game):

    from . import cross_clan_records as cross

    key = cross.pair_key(first, second)
    for actor in (first, second):
        public = (actor.history.beginning or {}).get("brook_public_outsider_bonds", {})
        if not isinstance(public, dict):
            raise ValueError("Public outsider bonds need review.")
        if key in public:
            return False
    if not first.status.is_outsider and not second.status.is_outsider:
        if current_group(first, game.clan) != current_group(second, game.clan):
            return records.secret_pair(first, second, game)
        if second.ID in first.mate and first.ID in second.mate:
            return False
    if any(
        isinstance(
            (actor.history.beginning or {})
            .get("brook_affair_partners", {})
            .get(partner.ID),
            dict,
        )
        and (actor.history.beginning or {})["brook_affair_partners"][partner.ID].get(
            "discovered"
        )
        is True
        for actor, partner in ((first, second), (second, first))
    ):
        return False
    for actor, partner in ((first, second), (second, first)):
        beginning = actor.history.beginning or {}
        affair = beginning.get("brook_affair_partners", {}).get(partner.ID)
        if isinstance(affair, dict):
            if affair.get("discovered") is True:
                return False
            if (
                affair.get("discovered") is False
                and type(affair.get("tick")) is int
                and 0 <= affair["tick"] <= records.tick(game) - 8
            ):
                return True
        if type(affair) in (int, float) and 0 <= affair <= game.clan.age - 2:
            return True
        relation = actor.relationships.get(partner.ID)
        for line in getattr(relation, "log", ()):
            match = re.fullmatch(
                r"At moon (\d+), .+ shared a secret meeting with "
                + re.escape(str(partner.name))
                + r"\.",
                str(line),
            )
            if match and int(match[1]) <= game.clan.age - 2:
                return True
    if first.status.is_outsider == second.status.is_outsider:
        return False
    if second.ID not in first.mate or first.ID not in second.mate:
        return False
    for actor, partner in ((first, second), (second, first)):
        row = (
            (actor.history.beginning or {})
            .get("brook_outsider_mates", {})
            .get(partner.ID)
        )
        if (
            isinstance(row, dict)
            and not {"version", "schema"} & row.keys()
            and type(row.get("since")) is int
            and 0 <= row["since"] <= game.clan.age - 2
        ):
            return True
    return False


def available(cat, owner, game, *, returning=False):
    if (
        cat is None
        or owner.all_cats.get(cat.ID) is not cat
        or cat.dead
        or cat.faded
        or cat.moons < 15
        or cat.not_working()
        or cat.ID in game.clan.pregnancy_data
        or cat.birth_cooldown > 0
    ):
        return False
    if returning and (
        cat.status.is_outsider
        or current_group(cat, game.clan) is None
        or not cat.in_camp
    ):
        return False
    if cat.status.is_lost():
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    return not (away is not None and away(cat))


def candidates(actor, owner, game, pregnancy, same_sex, affair):
    if not available(actor, owner, game, returning=True):
        return []
    if not pregnancy.check_if_can_have_kits(actor, False, True, affair):
        return []
    result = []
    for partner in owner.all_cats.values():
        if partner is actor or not available(partner, owner, game):
            continue
        if actor.gender == partner.gender and not same_sex:
            continue
        direct = partner.ID in actor.mate and actor.ID in partner.mate
        if (
            not affair
            and not direct
            and any(
                identifier != other.ID
                for cat, other in ((actor, partner), (partner, actor))
                for identifier in cat.mate
            )
        ):
            continue
        if not (
            actor.is_dateable(partner, _ww_local_outsider=True)
            and partner.is_dateable(actor, _ww_local_outsider=True)
        ):
            continue
        if not pregnancy.check_if_can_have_kits(partner, False, True, affair):
            continue
        if not all(
            getattr(cat.relationships.get(other.ID), "romance", 0) >= 30
            for cat, other in ((actor, partner), (partner, actor))
        ):
            continue
        if established(actor, partner, game):
            result.append(partner)
    return result


def attempt_book(actor, moon):
    value = (actor.history.beginning or {}).get(ATTEMPTS, {"version": 1})
    if (
        not isinstance(value, dict)
        or type(value.get("version")) is not int
        or value["version"] != 1
        or "checked_moon" in value
        and (
            type(value["checked_moon"]) is not int
            or not 0 <= value["checked_moon"] <= moon
        )
    ):
        raise ValueError("Saved secret-litter attempts need review.")
    legacy = (actor.history.beginning or {}).get("brook_secret_litters", {})
    if not isinstance(legacy, dict):
        raise ValueError("Retained secret-litter attempts need review.")
    checked = legacy.get("checked_moon")
    if checked is not None and (type(checked) is not int or not 0 <= checked <= moon):
        raise ValueError("Retained secret-litter chronology needs review.")
    return deepcopy(value), checked == moon or value.get("checked_moon") == moon


def create(actor, partner, owner, game, pregnancy, rng):
    from scripts.game_structure import constants
    from scripts.event_class import Single_Event
    from scripts.events_module.consequences import change_relationship_values
    from wilder_worlds_core import litter_news, kit_reception
    from . import cross_clan_records as cross

    amount = pregnancy.get_amount_of_kits(actor)
    kits = pregnancy.get_kits(amount, actor, partner, game.clan)
    if (
        not kits
        or len({kit.ID for kit in kits}) != len(kits)
        or any(
            owner.all_cats.get(kit.ID) is not kit
            or kit.moons != 0
            or {kit.parent1, kit.parent2} != {actor.ID, partner.ID}
            or current_group(kit, game.clan) != current_group(actor, game.clan)
            for kit in kits
        )
    ):
        raise ValueError(
            "The returned litter changed native identities, ancestry or residence."
        )
    info = dict(
        version=1,
        public_parent=actor.ID,
        other_parent=partner.ID,
        known_to_clan=False,
        moon=game.clan.age,
        tick=records.tick(game),
        kit_ids=[kit.ID for kit in kits],
        basis="established_secret_relationship",
    )
    pair = None
    if not partner.status.is_outsider and current_group(
        actor, game.clan
    ) != current_group(partner, game.clan):
        pair = cross.find(actor, partner)
        pair["kit_ids"] = list(
            dict.fromkeys([*pair.get("kit_ids", []), *info["kit_ids"]])
        )
        mother, father = (
            (partner, actor)
            if actor.gender == "male" and partner.gender == "female"
            else (actor, partner)
        )
        for kit in kits:
            kit.history.beginning["brook_cross_parentage"] = dict(
                mother_id=mother.ID, father_id=father.ID, known_to_clans=False
            )
        cross.store(pair, actor, partner, expected_revision=pair["revision"])
    for parent in (actor, partner):
        set_birth(game, parent, constants.CONFIG["pregnancy"]["birth_cooldown"])
    for kit in kits:
        kit.history.beginning[KEY] = deepcopy(info)
    litter_news.record(kits, "arrival", game.clan.age, carers=[actor], unexplained=True)
    private = (
        f"{actor.name} and {partner.name} have had "
        + ("a kit" if len(kits) == 1 else "a litter")
        + f" together. They keep {partner.name}’s name out of it."
    )
    brook_record_life(
        [actor, partner],
        game.clan.age,
        game.clan.name,
        "Secret litter parentage",
        private,
        dict(info, private=True),
        recipients=[actor.ID, partner.ID],
        observers=[actor.ID, partner.ID],
    )
    group = current_group(actor, game.clan)
    text = (
        f"{records.name(actor)} returns to camp with "
        + ("a kit" if len(kits) == 1 else f"{len(kits)} kits")
        + (". “This is my kit." if len(kits) == 1 else ". “These are my kits.")
        + " Please don’t ask me about the other parent.”"
    )
    text = kit_reception.describe(
        text, kits, owner, game, rng.choice, change_relationship_values, group=group
    )
    residents = [
        cat
        for cat in owner.all_cats.values()
        if records.present(cat, owner, game) and current_group(cat, game.clan) == group
    ]
    brook_record_life(
        [*residents, *kits],
        game.clan.age,
        game.clan.name,
        "Secret litter arrival",
        text,
        dict(
            kit_ids=info["kit_ids"],
            carer=actor.ID,
            group=group,
            ww_tick=records.tick(game),
        ),
        recipients=[cat.ID for cat in residents],
        observers=[cat.ID for cat in residents],
    )
    if current_group(game.clan.your_cat, game.clan) == group:
        game.cur_events_list.append(
            Single_Event(
                text,
                ["birth_death"],
                list(
                    dict.fromkeys(
                        [actor.ID, *info["kit_ids"], *kit_reception.involved([kits])]
                    )
                ),
                cat_dict={"m_c": actor},
            )
        )
    return info


def attempt(
    actor,
    clan,
    pregnancy,
    same_sex,
    owner,
    game,
    settings,
    *,
    rng=random,
    preferred=None,
):
    from .native import available as selected
    from .birth_transaction import birth

    if not selected(game) or clan is not game.clan or type(same_sex) is not bool:
        return False
    book, checked = attempt_book(actor, game.clan.age)
    if checked:
        return False
    affair = settings("affair")
    if type(affair) is not bool:
        raise ValueError("The secret-litter affair setting needs review.")

    with birth(owner, game, pregnancy, rng):
        eligible = candidates(actor, owner, game, pregnancy, same_sex, affair)
        if preferred is not None:
            eligible = [cat for cat in eligible if cat is preferred]
        if not eligible:
            return False
        book["checked_moon"] = game.clan.age
        if actor.history.beginning is None:
            actor.history.beginning = {}
        actor.history.beginning[ATTEMPTS] = book
        if rng.random() >= 0.08:
            return False
        partner = rng.choice(eligible)
        if not any(partner is cat for cat in eligible):
            raise ValueError("The secret litter’s selected partner changed.")
        book["last_birth"] = create(actor, partner, owner, game, pregnancy, rng)
    return True


def install(game):
    from scripts.cat.cats import Cat
    from scripts.clan_package.settings import get_clan_setting

    register_optional_callbacks(
        game,
        {
            "native.pregnancy.anonymous_litter": lambda actor, clan, pregnancy, same_sex: (
                attempt(actor, clan, pregnancy, same_sex, Cat, game, get_clan_setting)
            ),
            "native.pregnancy.outsider_litter": lambda actor, partner, clan, pregnancy, same_sex: (
                attempt(
                    actor,
                    clan,
                    pregnancy,
                    same_sex,
                    Cat,
                    game,
                    get_clan_setting,
                    preferred=partner,
                )
            ),
        },
    )

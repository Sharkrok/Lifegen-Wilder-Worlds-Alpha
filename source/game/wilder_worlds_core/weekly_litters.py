"""Resolve accepted encounters together, once per possible mother and week."""
import random

from .hearing_jurisdiction import current_group
from .young_parenthood import tick

KEY = "ww_weekly_partners"
MYSTERY = "ww_possible_parents"


def pending(game):
    actor = getattr(game.clan, "your_cat", None)
    history = getattr(actor, "history", None)
    return (getattr(history, "beginning", None) or {}).get(KEY)


def parents(first, second):
    if first.gender == "male" and second.gender == "female":
        return second, first
    return first, second


def add(first, second, game, kind, *, inverse=None):
    from .services import history_beginning

    mother, partner = parents(first, second)
    now = tick(game)
    history = history_beginning(game.clan.your_cat)
    if (history.get(KEY) or {}).get("week") != now:
        history[KEY] = dict(week=now, mothers={})
    group = history[KEY]["mothers"].setdefault(mother.ID, {})
    group.setdefault(partner.ID, dict(kind=kind, inverse=inverse,
                                     home=current_group(mother, game.clan),
                                     other=current_group(partner, game.clan)))


def participating(game, first, second):
    book = pending(game)
    if not book or not first or not second:
        return None
    mother, partner = parents(first, second)
    return book["mothers"].get(mother.ID, {}).get(partner.ID, {}).get("kind")


def monthly_pair(game, first, second, inverse):
    """Include actual monthly pairings, never every mate on a profile."""
    book = pending(game)
    if (not book or not first or not second or first.gender == second.gender
            or book["week"] + 1 != tick(game)):
        return
    mother, partner = parents(first, second)
    group = book["mothers"].get(mother.ID)
    home = current_group(mother, game.clan)
    if group and home and current_group(partner, game.clan) == home:
        group.setdefault(partner.ID, dict(kind="monthly", inverse=inverse, home=home, other=home))


def defer_monthly(game, first, second):
    if first is None or second is None or not pending(game) or not getattr(game, "_ww_weekly_turn_processing", False):
        return False
    if not participating(game, first, second):
        return False
    mother, partner = parents(first, second)
    book = pending(game)
    if book["week"] + 1 != tick(game):
        return False
    book["mothers"][mother.ID][partner.ID]["conceived"] = True
    return True


def eligible(cat, home, game):
    return (cat and home and not cat.dead and not cat.faded and cat.moons >= 14
            and current_group(cat, game.clan) == home and not cat.no_kits
            and not cat.birth_cooldown and cat.ID not in game.clan.pregnancy_data
            and "recovering from birth" not in cat.injuries)


def resolve(game, pregnancy, cats, *, rng=random):
    book = pending(game)
    if not book or book["week"] >= tick(game):
        return
    if book["week"] + 1 != tick(game):
        game.clan.your_cat.history.beginning.pop(KEY, None)
        return
    from .partner_kits import affair, direct
    from scripts.clan_package.settings import get_clan_setting as settings

    for identifier, entries in list(book["mothers"].items()):
        mother = cats.get(identifier)
        options = []
        for other, row in entries.items():
            partner = cats.get(other)
            if (not eligible(mother, row["home"], game)
                    or not eligible(partner, row["other"], game)
                    or (row["kind"] == "mate" and not direct(mother, partner))):
                continue
            if row["kind"] in ("visit", "courtship"):
                options.append((partner, row, .06, False))
                continue
            allowed, adopt = pregnancy.check_second_parent(
                mother, partner, settings("single parentage"), True, settings("affair"),
                settings("same sex birth"), settings("same sex adoption") and direct(mother, partner))
            if not allowed:
                continue
            inverse = row["inverse"] or pregnancy.get_balanced_kit_chance(
                mother, partner, affair(mother, partner), game.clan)
            options.append((partner, row, 1 / max(1, inverse), adopt))
        # Remove this group before entering the normal pregnancy and birth hooks.
        del book["mothers"][identifier]
        if not options:
            continue
        # Roll for the litter separately so a higher individual fertility rate
        # cannot bias the identity of the father.
        if (not any(row.get("conceived") for _, row, _, _ in options)
                and rng.random() >= sum(option[2] for option in options) / len(options)):
            continue
        partner, row, _, adopt = rng.choice(options)
        if adopt:
            pregnancy.handle_adoption(mother, partner, game.clan)
            continue
        possible = [cat.ID for cat, _, _, adoption in options if not adoption]
        start = len(game.cur_events_list)
        if row["kind"] in ("visit", "courtship"):
            from scripts.cat.cats import Cat
            from expansions.interwoven_fates import cross_clan_records, cross_clan_pregnancy

            actor = game.clan.your_cat
            other = mother if actor is partner else partner
            pair = cross_clan_records.find(actor, other)
            if pair:
                courting = row["kind"] == "courtship"
                meeting = dict(pair, ww_meeting_kind="courtship" if courting else "mates")
                cross_clan_pregnancy.private_visit(
                    meeting, actor, other, Cat, game, rng, courtship_attempt=courting,
                    selected=True, uncertain=len(possible) > 1)
        else:
            pregnancy.handle_zero_moon_pregnant(mother, partner, game.clan)
        result = game.clan.pregnancy_data.get(identifier)
        if result:
            result["ww_parents_mates"] = direct(mother, partner)
            if len(possible) > 1:
                result[MYSTERY] = sorted(possible)
                if "ww_private_visit_family" in result:
                    result["ww_unconfirmed_visit"] = result.pop("ww_private_visit_family")
                uncertainty(game, mother, possible, start)
    game.clan.your_cat.history.beginning.pop(KEY, None)


def uncertainty(game, mother, possible, start):
    from scripts.event_class import Single_Event

    actor = game.clan.your_cat
    if actor is mother:
        words = ("You count back the nights twice. Until the kits come, "
                 "you can only wonder who their father might be.")
        for notice in game.cur_events_list[start:]:
            if "birth_death" in notice.types and (notice.cat_dict or {}).get("m_c") is actor:
                notice.text += "<br>" + words
                return
    elif actor.ID in possible and current_group(actor, game.clan) == current_group(mother, game.clan):
        words = (f"Could {mother.name} be expecting your kits? You count the days since you were together. "
                 "The timing fits, but that’s all you know.")
    else:
        return
    event = Single_Event(words, ["birth_death"], list(dict.fromkeys([actor.ID, mother.ID])))
    event._ww_event_unknown_fields = {"ww_private_thought": actor.ID}
    game.cur_events_list.append(event)

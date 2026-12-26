from copy import deepcopy
import random

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import member
from .life_events import brook_record_life
from .services import optional_callback

KEY = "brook_early_pregnancy"
SHUNS = "brook_temporary_birth_shuns"
FLIRTS = "ww_age_courtship"
PENDING = "_ww_age_flirt"


def apprentice(cat):
    rank = cat.status.rank
    check = getattr(rank, "is_any_apprentice_rank", None)
    return check() if check is not None else "apprentice" in str(rank)


def young(cat):
    return cat.moons < 12


def apprentice_bond_required(cat):

    return young(cat) or apprentice(cat)


def apprentice_peers(first, second):

    if (
        first is None
        or second is None
        or first is second
        or min(first.moons, second.moons) < 6
        or not apprentice(first)
        or not apprentice(second)
        or abs(first.moons - second.moons) > 3
    ):
        return False
    for cat, other in ((first, second), (second, first)):
        if (
            getattr(cat, "mentor", None) == other.ID
            or other.ID in getattr(cat, "apprentice", ())
            or other.ID in getattr(cat, "former_mentor", ())
            or other.ID in getattr(cat, "former_apprentices", ())
        ):
            return False
    return True


def courtship_age_allowed(first, second):
    """Check new pairings even when manual selection bypasses automatic limits."""
    if min(first.moons, second.moons) < 6:
        return False
    if young(first) or young(second):
        return apprentice_peers(first, second)
    if second.ID in first.mate and first.ID in second.mate:
        return True
    if apprentice(first) or apprentice(second):
        return apprentice_peers(first, second)
    younger, older = sorted((first, second), key=lambda cat: cat.moons)
    senior = older.age == "senior" or older.moons >= 120
    retired = older.status.rank == "elder" and older.moons >= 48
    return younger.moons >= 24 or not (senior or retired)


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def flirt_allowed(first, second):

    return bool(
        first is not None
        and second is not None
        and first is not second
        and min(first.moons, second.moons) >= 6
        and not first.dead
        and not second.dead
        and (not (young(first) or young(second)) or apprentice_peers(first, second))
        and first.is_dateable(second)
        and second.is_dateable(first)
    )


def established_apprentice_pair(first, second):

    if (
        not apprentice_peers(first, second)
        or not flirt_allowed(first, second)
        or second.ID not in first.mate
        or first.ID not in second.mate
    ):
        return False
    for cat, other in ((first, second), (second, first)):
        rel = cat.relationships.get(other.ID)
        if (
            rel is None
            or rel.cat_from is not cat
            or rel.cat_to is not other
            or rel.romance < 40
            or rel.like < 30
            or rel.trust < 30
            or not rel.log
        ):
            return False
    return True


def parent_pair(first, second):
    if (
        first is None
        or second is None
        or min(first.moons, second.moons) < 6
        or first.dead
        or second.dead
        or first.no_kits
        or second.no_kits
    ):
        return False
    if apprentice_bond_required(first) or apprentice_bond_required(second):
        return established_apprentice_pair(first, second)
    return first.is_potential_mate(second, for_love_interest=True)


def recovering(cat):
    return bool(getattr(cat, "birth_cooldown", 0)
                or "recovering from birth" in (getattr(cat, "injuries", None) or {})
                or "recovering_from_birth" in (getattr(cat, "temporary_conditions", None) or {}))


def conception_allowed(first, second):
    return compatible_parents(first, second) and not recovering(first) and not recovering(second)


def compatible_parents(first, second):
    if first is None or first.moons < 6 or first.dead or first.no_kits:
        return False
    if second is None:
        return False
    if second.moons < 6 or second.dead or second.no_kits:
        return False
    return not (
        apprentice_bond_required(first) or apprentice_bond_required(second)
    ) or established_apprentice_pair(first, second)


def install_conception_guard(pregnancy, owner, game=None):

    from functools import wraps

    if getattr(pregnancy, "_ww_apprentice_conception_guard", False):
        raise ValueError("The apprentice conception guard was already installed.")
    native_check = pregnancy.check_if_can_have_kits
    native_second = pregnancy.check_second_parent

    @wraps(native_check)
    def check(cat, *args, **kwargs):
        if (
            cat is not None
            and apprentice_bond_required(cat)
            and not any(
                conception_allowed(cat, owner.all_cats.get(identifier))
                for identifier in cat.mate
            )
        ):
            return False
        return native_check(cat, *args, **kwargs)

    @wraps(native_second)
    def second(cat, other_cat, *args, **kwargs):
        if not conception_allowed(cat, other_cat):
            return False, False
        return native_second(cat, other_cat, *args, **kwargs)

    def guarded(native):
        @wraps(native)
        def start(cat, other_cat=None, *args, **kwargs):
            if not conception_allowed(cat, other_cat):
                return None
            return native(cat, other_cat, *args, **kwargs)

        return staticmethod(start)

    pregnancy.check_if_can_have_kits = staticmethod(check)
    pregnancy.check_second_parent = staticmethod(second)
    for name in ("handle_zero_moon_pregnant", "_ww_native_zero_moon_pregnant"):
        setattr(pregnancy, name, guarded(getattr(pregnancy, name)))
    pregnancy._ww_apprentice_conception_guard = True
    if game is not None:
        from .conception_sources import install

        install(pregnancy, owner, game)


def highest_relation(relations, **kwargs):

    eligible = [
        rel
        for rel in relations
        if rel.romance > 0
        and rel.cat_to.ID not in rel.cat_from.mate
        and parent_pair(rel.cat_from, rel.cat_to)
    ]
    return max(eligible, key=lambda rel: rel.romance, default=None)


def present(game, cat, group):
    away = optional_callback(game, "native.camp.away_on_journey")
    return (
        member(cat, group)
        and bool(cat.in_camp)
        and not cat.status.is_lost()
        and not cat.status.is_shunned(group)
        and not cat.not_working()
        and (away is None or not away(cat))
    )


def stage_flirt(game, profile):
    first, second = game.clan.your_cat, profile.the_cat
    setattr(game, PENDING, None)
    group = str(first.status.group_ID)
    if (
        flirt_allowed(first, second)
        and profile.validate_flirt(second, first)
        and present(game, first, group)
        and present(game, second, group)
    ):
        setattr(game, PENDING, (game.clan, first, second, tick(game), group))


def waiting_line(first, second, accepted):

    if (
        accepted is not True
        or young(first)
        or young(second)
        or first.dead
        or second.dead
        or first.mate
        or second.mate
        or str(first.status.group_ID) != str(second.status.group_ID)
        or getattr(second.personality, "lawfulness", 0) < 8
    ):
        return None
    for cat, other in ((first, second), (second, first)):
        rel = cat.relationships.get(other.ID)
        if (
            rel is None
            or rel.cat_from is not cat
            or rel.cat_to is not other
            or rel.romance < 30
            or rel.like < 20
            or rel.trust < 20
        ):
            return None
    first_training = str(first.status.rank) == "apprentice"
    second_training = str(second.status.rank) == "apprentice"
    if first_training and second_training:
        return "I like you. I'd like to wait until we've both earned our warrior names before we call ourselves mates."
    if first_training:
        return "I like being with you. I'd like to wait until you've earned your warrior name before we make it official."
    if second_training:
        return (
            "I care about you. I want to earn my warrior name before we become mates."
        )
    return None


def adjust(observer, actor, deltas, text):
    if actor.ID not in observer.relationships:
        observer.create_one_relationship(actor)
    rel = observer.relationships[actor.ID]
    actual = {}
    for name, amount in deltas.items():
        before = getattr(rel, name)
        setattr(rel, name, before + amount)
        actual[name] = getattr(rel, name) - before
    rel.log.append(text)
    return actual


def record(cats, game, kind, text, details, key, *, private=False, clan_name=None):
    brook_record_life(
        cats,
        game.clan.age,
        game.clan.name if clan_name is None else clan_name,
        kind,
        text,
        dict(details, ww_tick=tick(game), private=private),
        key=key,
    )


def resolve_flirt(game, talk, category, *, rng=random):
    attempt = getattr(game, PENDING, None)
    setattr(game, PENDING, None)
    if category != "flirt" or attempt is None:
        return
    clan, first, second, now, group = attempt
    if (
        clan is not game.clan
        or first is not clan.your_cat
        or second is not talk.the_cat
        or talk.dialogue_class.you is not first
        or now != tick(game)
        or not present(game, first, group)
        or not present(game, second, group)
    ):
        return
    first.history.beginning = first.history.beginning or {}
    receipt = first.history.beginning.setdefault(FLIRTS, {})
    uid = f"flirt:{first.ID}:{second.ID}:{now}"
    if uid in receipt:
        return
    tags = talk.chosen_text_value.get("tags", ())
    accepted = False if "reject" in tags else True if "accept" in tags else None
    details = dict(
        actor=first.ID,
        target=second.ID,
        actor_age=first.moons,
        target_age=second.moons,
        accepted=accepted,
        witnesses=[],
    )
    waiting = waiting_line(first, second, accepted)
    if waiting is not None and isinstance(talk.chosen_text_value.get("intro"), list):
        value = deepcopy(talk.chosen_text_value)
        value["intro"].append(waiting)
        talk.chosen_text_value = value
        details.update(waiting_for_warrior_names=True, waiting_speaker=second.ID)

    if 6 <= second.moons < 12 and first.moons > second.moons + 3:
        from scripts.cat.cats import Cat
        from scripts.event_class import Single_Event

        for cat in Cat.all_cats.values():
            if (
                cat not in (first, second)
                and cat.moons >= 12
                and present(game, cat, group)
                and rng.random() < 0.65
            ):
                text = f"{cat.name} disapproves of {first.name} pursuing the young apprentice {second.name}."
                changes = adjust(
                    cat, first, dict(like=-8, trust=-12, respect=-10), text
                )
                details["witnesses"].append(cat.ID)
                record(
                    [cat, first, second],
                    game,
                    "Courtship disapproval",
                    text,
                    dict(details, observer=cat.ID, actual_change=changes),
                    uid + ":" + cat.ID,
                )
        if details["witnesses"]:
            names = ", ".join(str(Cat.all_cats[i].name) for i in details["witnesses"])
            game.cur_events_list.append(
                Single_Event(
                    f"{names} notice {first.name} flirting with the much younger {second.name} and disapprove.",
                    ["relation"],
                    [first.ID, second.ID, *details["witnesses"]],
                )
            )
    receipt[uid] = details
    record(
        [first, second],
        game,
        "Flirt",
        f"{first.name} flirted with {second.name}.",
        details,
        uid,
        private=True,
    )


def info(cat, clan):
    row = clan.pregnancy_data.get(cat.ID)
    return row.get(KEY) if row is not None else None


def conception(first, second, owner, game, clan, before):
    for cat in (first, second):
        if cat is None or cat.ID in before or not 6 <= cat.moons < 12:
            continue
        row = clan.pregnancy_data.get(cat.ID)
        if row is None or KEY in row:
            continue
        father = owner.all_cats.get(row.get("second_parent"))
        data = dict(
            mother_age=cat.moons,
            conception_moon=clan.age,
            conception_tick=tick(game),
            mother_group_at_conception=str(cat.status.group_ID),
            father_age=father.moons if father else None,
            father_id=father.ID if father else None,
            father_known=bool(
                father
                and father.status.group_ID == cat.status.group_ID
                and not row.get("brook_secret")
            ),
        )
        row[KEY] = data
        record(
            [cat, father],
            game,
            "Young pregnancy",
            f"{cat.name} became pregnant at {cat.moons} moons. The young pregnancy carries a smaller litter and elevated birth risks.",
            dict(
                data,
                maternal_birth_risk=0.25,
                newborn_birth_risk=0.30,
                litter_range=[1, 2],
            ),
            f"young-pregnancy:{cat.ID}:{tick(game)}",
            private=True,
        )


def birth_info(cat, clan):
    data = deepcopy(info(cat, clan))
    if data is not None:
        row = clan.pregnancy_data[cat.ID]
        cross = row.get("brook_cross_birth")
        if row.get("brook_secret") or (
            cross and cross.get("known_to_clans") is not True
        ):
            data["father_known"] = False
    return data


def newborns(kits, mother, data, game, clan, rng):
    if data is None:
        return
    from scripts.event_class import Single_Event

    data.update(kit_ids=[k.ID for k in kits], dead_kit_ids=[])
    for kit in kits:
        if kit.dead or rng.random() >= 0.30:
            continue
        text = f"{kit.name} died at birth during {mother.name}’s high-risk young pregnancy."
        kit.die(grief_allowed=False)
        kit.history.add_death(death_text=text)
        data["dead_kit_ids"].append(kit.ID)
        record(
            [kit, mother],
            game,
            "Young-pregnancy newborn loss",
            text,
            dict(mother_age_at_conception=data["mother_age"], newborn_birth_risk=0.30),
            f"young-birth-loss:{kit.ID}",
        )
    if data["dead_kit_ids"]:
        names = ", ".join(str(k.name) for k in kits if k.ID in data["dead_kit_ids"])
        game.cur_events_list.append(
            Single_Event(
                names + " did not survive the high-risk birth.",
                ["birth_death"],
                [mother.ID, *data["dead_kit_ids"]],
            )
        )


def birth_result(mother, father, data, owner, game, clan, rng):
    if data is None:
        return
    from scripts.event_class import Single_Event

    young_pair = data.get("father_age") is not None and 6 <= data["father_age"] < 12
    outcome = "died during childbirth" if mother.dead else "survived childbirth"
    text = (
        f"{mother.name} {outcome} after becoming pregnant at {data['mother_age']} moons. "
        f"The litter contained {len(data.get('kit_ids', []))} kittens; "
        f"{len(data.get('dead_kit_ids', []))} died at birth."
    )
    record(
        [mother, father],
        game,
        "High-risk young birth",
        text,
        dict(data, mother_died=mother.dead, apprentice_pair_exempt=young_pair),
        f"young-birth:{mother.ID}:{data.get('conception_tick', data['conception_moon'])}",
        private=True,
    )
    group = data.get("mother_group_at_conception")
    if (
        not mother.dead
        or father is None
        or young_pair
        or not data.get("father_known")
        or not member(father, group)
    ):
        return
    for cat in owner.all_cats.values():
        if cat in (mother, father) or cat.moons < 12 or not member(cat, group):
            continue
        reaction = f"{cat.name} blames {father.name}, the known older father, after {mother.name} died in a young pregnancy."
        changes = adjust(cat, father, dict(like=-15, trust=-20, respect=-15), reaction)
        record(
            [cat, father, mother],
            game,
            "Young mother death reaction",
            reaction,
            dict(
                mother_age_at_conception=data["mother_age"],
                father_age_at_conception=data["father_age"],
                actual_change=changes,
            ),
            f"young-birth-blame:{mother.ID}:{tick(game)}:{cat.ID}",
        )
    shunned = False
    if not father.status.is_shunned(group) and rng.random() < 0.35:
        father.status.shun_from_group(group_ID=group)
        standing = father.status.get_standing_with_group(group)
        father.history.beginning = father.history.beginning or {}
        father.history.beginning.setdefault(SHUNS, []).append(
            dict(
                group=group,
                until_tick=tick(game) + 8,
                standing_length=len(standing),
                token=deepcopy(standing[-1]),
                mother_id=mother.ID,
            )
        )
        shunned = True
    text = f"{father.name} faces Clan disapproval after the death of the young mother {mother.name}."
    if shunned:
        text += " The Clan shuns them for two moons."
    game.cur_events_list.append(
        Single_Event(text, ["relation", "birth_death"], [father.ID, mother.ID])
    )
    record(
        [father, mother],
        game,
        "Father consequence after young mother death",
        text,
        dict(temporary_shun=shunned, duration_weeks=8 if shunned else 0),
        f"young-father-consequence:{mother.ID}:{tick(game)}",
    )


def expire_shuns(owner, game):
    from scripts.event_class import Single_Event

    for cat in owner.all_cats.values():
        for row in (cat.history.beginning or {}).get(SHUNS, []):
            if row.get("resolved") or tick(game) < row.get(
                "until_tick", row.get("until", 0) * 4
            ):
                continue
            group = row["group"]
            standing = cat.status.get_standing_with_group(group)
            owns = bool(
                standing
                and len(standing) == row["standing_length"]
                and standing[-1] == row["token"]
            )
            if owns and member(cat, group) and cat.status.is_shunned(group):
                cat.status.unshun_from_group(group_ID=group)
                text = f"{cat.name}’s temporary shunning after a young mother’s death ends after two moons."
                record(
                    [cat],
                    game,
                    "Temporary birth-related shunning ended",
                    text,
                    dict(mother_id=row["mother_id"], duration_weeks=8),
                    f"birth-shun-expiry:{cat.ID}:{tick(game)}",
                )
                game.cur_events_list.append(Single_Event(text, ["relation"], [cat.ID]))
            row["resolved"] = True


def after_turn(game):
    from scripts.cat.cats import Cat

    expire_shuns(Cat, game)

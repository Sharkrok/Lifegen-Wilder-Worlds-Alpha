from copy import copy
from html import escape
from wilder_worlds_core.medical_care import (
    herb_store_bound,
    patient_scope,
    presence_scope,
    residents,
)
from .recovery import Recovery

KEY = "ww_flea_control"
HEALTH_KEY = "ww_weekly_recovery"
CARE_WEEKS = 4
ROUTINE_RECOVERIES = {
    "fleas": "are free of fleas at last.",
    "running nose": "no longer have runny noses.",
    "kittencough": "have recovered from kittencough.",
    "whitecough": "have recovered from whitecough.",
    "greencough": "have recovered from greencough.",
    "yellowcough": "have recovered from yellowcough.",
    "stomachache": "no longer have stomachaches.",
    "diarrhea": "have recovered from diarrhea.",
    "small cut": "have healed from their small cuts.",
    "scrapes": "have healed from their scrapes.",
    "bruises": "have healed from their bruises.",
    "sprain": "have healed from their sprains.",
}


def routine_recovery(cat, previous, event, herb_notice, *, injury=False):

    group = cat.status.group_ID
    current = cat.injuries if injury else cat.illnesses
    if (
        group is None
        or cat.dead
        or not cat.in_camp
        or event.types != ["health"]
        or getattr(event, "_ww_combined_recovery", False)
        or event.cats_involved != [cat.ID]
        or event.text != herb_notice
        or current.keys() - previous
    ):
        return None
    resolved = previous - current.keys()
    if len(resolved) == 1 and (condition := resolved.pop()) in ROUTINE_RECOVERIES:
        return group, condition
    return None


def group_recovery_notices(events, herb_log, recoveries, list_names, make_event):

    replacements, remove_events, remove_notices = {}, set(), set()
    replace_notice = getattr(herb_log, "replace_notice", herb_log.__setitem__)
    for (_, condition), rows in recoveries.items():
        if len(rows) < 2:
            continue
        names = list_names([escape(str(cat.name)) for _, cat, _ in rows])
        text = f"{names} {ROUTINE_RECOVERIES[condition]}"
        first_event, _, first_notice = rows[0]
        combined = make_event(text, ["health"], [cat.ID for _, cat, _ in rows])
        from wilder_worlds_core.personal_feed import ATTENDANCE

        audience = list(dict.fromkeys(
            identifier for event, _, _ in rows
            for identifier in (getattr(event, "_ww_event_unknown_fields", {}) or {}).get(ATTENDANCE, ())
        ))
        if audience:
            combined._ww_event_unknown_fields = {ATTENDANCE: audience}
        replacements[id(first_event)] = combined
        if first_notice is not None:
            replace_notice(first_notice, text)
        remove_events.update(id(event) for event, _, _ in rows[1:])
        remove_notices.update(index for _, _, index in rows[1:] if index is not None)
    if replacements:
        events[:] = [
            replacements.get(id(event), event)
            for event in events
            if id(event) not in remove_events
        ]
        herb_log[:] = [
            notice
            for index, notice in enumerate(herb_log)
            if index not in remove_notices
        ]


def episode(row):
    course = Recovery.load(row[HEALTH_KEY]["recovery"])
    if course.kind != "illness" or course.name != "fleas":
        raise ValueError("Flea care belongs to its recorded illness episode.")
    return [course.kind, course.name, course.onset, course.quantile]


def receipt(row, *, now=None):
    if KEY not in row:
        return None
    value = row[KEY]
    fields = {
        "schema",
        "cat",
        "group",
        "episode",
        "start",
        "through",
        "herb",
        "units",
        "actions",
        "staff",
    }
    if (
        not isinstance(value, dict)
        or set(value) != fields
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or any(
            not isinstance(value[key], str) or not value[key]
            for key in ("cat", "group", "herb")
        )
        or type(value["start"]) is not int
        or value["start"] < 0
        or type(value["through"]) is not int
        or value["through"] != value["start"] + CARE_WEEKS - 1
        or type(value["units"]) is not int
        or value["units"] not in (0, 1)
        or (value["herb"] == "classic-care") != (value["units"] == 0)
        or value["episode"] != episode(row)
        or value["actions"] != ["treatment", "bedding"]
        or not isinstance(value["staff"], list)
        or not value["staff"]
        or any(not isinstance(value, str) or not value for value in value["staff"])
        or now is not None
        and value["start"] > now
    ):
        raise ValueError("The saved flea treatment and bedding record needs review.")
    return value


def owns_condition(game, name):
    return name == "fleas" and getattr(game, "_ww_weekly_health_enabled", False) is True


def in_clan_camp(cat):
    return (
        not cat.dead
        and not getattr(cat, "faded", False)
        and cat.in_camp
        and str(cat.status.group) in ("player_clan", "other_clan")
    )


def present(cat):
    return in_clan_camp(cat) and "fleas" in cat.illnesses


def clinic_visible(game, population):
    player = game.clan.your_cat
    if player is not None and not player.dead:
        return any(cat is player for cat in population)
    if not population or not population[0].status.alive_in_player_clan:
        return False
    physical = getattr(game, "_ww_medical_population_filter", None)
    return physical is None or bool(physical(player, population))


def current(cat, now, mode):
    row = cat.illnesses.get("fleas")
    if row is None:
        return False
    value = receipt(row, now=now)
    return bool(
        value
        and value["cat"] == cat.ID
        and value["group"] == cat.status.group_ID
        and value["start"] <= now <= value["through"]
        and (value["units"] == 0) == (mode == "classic")
    )


def supported(game, cat, owner, now):

    return present(cat) and current(cat, now, game.clan.game_mode)


def outbreak_rate(game, cat, rate):
    """Treated cats and changed bedding reduce the risk of fleas spreading."""
    if not owns_condition(game, "fleas"):
        return rate
    if not in_clan_camp(cat) or not cat.status.alive_in_player_clan:
        return 0
    from .native_health import tick

    return rate * 4 if current(cat, tick(game), game.clan.game_mode) else rate


def clinics(game, owner, patients):
    pending = {cat.ID: cat for cat in patients}
    while pending:
        anchor = next(iter(pending.values()))
        population = residents(owner, game, anchor)
        cases = [
            pending.pop(cat.ID)
            for cat in sorted(population, key=lambda cat: cat.ID)
            if cat.ID in pending
        ]
        yield population, cases


def clinic_supply(game, patient):
    supply = game.clan.herb_supply
    if getattr(game, "_ww_medical_resource_scope", None) is not None:
        return supply if herb_store_bound(game, patient) else None
    if not patient.status.alive_in_player_clan:
        return None
    admission = getattr(game, "_ww_medical_store_admission", None)
    if admission is not None and not admission(patient):
        return None

    supply = copy(supply)
    supply._mc_outside_group = lambda: None
    return supply


def treat_clinic(game, native, population, patients, permitted, now):
    from scripts.event_class import Single_Event
    from scripts.events_module.text_adjust import adjust_list_text, event_text_adjust
    from wilder_worlds_core.services import health_visible, retain_health
    import i18n

    with presence_scope(game, population):
        doctors = [
            cat
            for cat in population
            if in_clan_camp(cat)
            and cat.status.rank.is_any_medicine_rank()
            and not cat.not_working()
        ]
    if not doctors:
        return
    doctor = min(doctors, key=lambda cat: cat.ID)
    classic = game.clan.game_mode == "classic"
    supply = None if classic else clinic_supply(game, patients[0])
    if not classic and supply is None:
        return
    local = clinic_visible(game, population)
    public_treatments = []
    for cat in patients:
        permission = getattr(game, "_ww_campaign_care", None)
        if current(cat, now, game.clan.game_mode) or (permission is not None and not permission(cat.ID)):
            continue

        if classic:
            herb, units = "classic-care", 0
        else:
            available = [
                herb for herb in permitted if supply.get_single_herb_total(herb) >= 1
            ]
            if not available:
                continue
            herb, units = supply.get_highest_herb_in_group(available), 1
            before = supply.get_single_herb_total(herb)
            supply.remove_herb(herb, units)
            if supply.get_single_herb_total(herb) != before - units:
                raise RuntimeError("Flea care did not consume its recorded supply.")
        row = cat.illnesses["fleas"]
        row[KEY] = dict(
            schema=1,
            cat=cat.ID,
            group=cat.status.group_ID,
            episode=episode(row),
            start=now,
            through=now + CARE_WEEKS - 1,
            herb=herb,
            units=units,
            actions=["treatment", "bedding"],
            staff=[doctor.ID],
        )
        from wilder_worlds_core.medicine_knowledge import record, MedicineError

        try:
            record(doctor, cat, "fleas", game, "native coat treatment and bedding")
        except MedicineError:
            pass
        if not health_visible(game, cat, native.Cat.all_cats):
            text = event_text_adjust(
                native.Cat, i18n.t("general.weekly_flea_care"), main_cat=cat
            )
            event_start, herb_start = (
                len(game.cur_events_list),
                len(game.herb_events_list),
            )
            game.herb_events_list.append(text)
            game.cur_events_list.append(
                Single_Event(text, ["health"], cat_dict={"m_c": cat})
            )
            retain_health(game, cat, event_start, herb_start)
        elif local:
            public_treatments.append(cat)

    if len(public_treatments) == 1:
        cat = public_treatments[0]
        text = event_text_adjust(
            native.Cat, i18n.t("general.weekly_flea_care"), main_cat=cat
        )
        event = Single_Event(text, ["health"], cat_dict={"m_c": cat})
    elif public_treatments:
        names = adjust_list_text([escape(str(cat.name)) for cat in public_treatments])
        text = f"{names} receive flea treatment and fresh bedding."
        event = Single_Event(
            text, ["health"], cats_involved=[cat.ID for cat in public_treatments]
        )
    else:
        return
    from wilder_worlds_core.event_records import clan_announcement

    clan_announcement(event, game, str(doctor.status.group_ID))
    game.cur_events_list.append(event)
    game.herb_events_list.append(text)


def prepare(game, cats):
    from . import native_health
    from scripts.cat import cats as native

    now = native_health.tick(game)
    patients = sorted((cat for cat in cats if present(cat)), key=lambda cat: cat.ID)

    for cat in patients:
        receipt(cat.illnesses["fleas"], now=now)
    cohorts = list(clinics(game, native.Cat, patients))
    permitted = sorted(
        {
            herb
            for level in native.ILLNESSES["fleas"]["herbs"].values()
            for herb in level
        }
    )
    for population, cases in cohorts:
        with patient_scope(native.Cat, game, cases[0]):
            treat_clinic(game, native, population, cases, permitted, now)

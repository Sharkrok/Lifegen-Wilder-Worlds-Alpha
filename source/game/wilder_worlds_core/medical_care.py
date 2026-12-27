from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from collections import Counter
from functools import wraps

_PATIENT = ContextVar("ww_medical_patient", default=None)
_DEN_PATIENT_TABS = ("in_den", "out_den", "minor")
_OUT_OF_DEN_INJURIES = frozenset(
    ("pregnant", "recovering from birth", "sprain", "lingering shock")
)

PATROL_TREATMENTS = {
    "life_med_og2": (("r_c:0", "sprain", "poppy", "duration"),),
    "life_med_og5": (
        ("r_c:0", "whitecough", "catmint", "risks"),
        ("r_c:1", "whitecough", "catmint", "risks"),
    ),
    "lg_medcat_shunned_J1": (("r_c:0", "scrapes", "cobwebs", "risks"),),
    "life_medcat_rad1": (("r_c:0", "scrapes", "marigold", "risks"),),
}
PATROL_HERB_LOSSES = {"life_med_og1": "marigold", "life_med_og6": "poppy"}
MARIGOLD_SEARCH = "life_med_og3"


MEDICINE_BEDS = 6
OVERFLOW_NOTICE = ("There aren’t enough nests in the medicine den. The apprentices have moved "
                   "into the warriors’ den so the sick can rest in isolation in the apprentices’ den.")


def contagious(cat):
    for name, row in getattr(cat, "illnesses", {}).items():
        rate = row.get("infectiousness")
        if rate is None:
            from sys import modules
            definitions = getattr(modules.get("scripts.cat.constants"), "ILLNESSES", {})
            rate = definitions.get(name, {}).get("infectiousness", 0)
        if rate and rate > 0:
            return True
    return False


def wards(game, owner=None):
    """Assign beds from the current camp roster. Never change a cat’s rank or home."""
    owner = owner or getattr(game, "cat_class", None)
    if owner is None or not getattr(game.clan, "your_cat", None):
        return {}
    from .warrior_den_work import present
    from .services import optional_callback
    provider = optional_callback(game, "native.camp.physical-presence")
    check = provider() if provider else None
    beds, infectious = {}, []
    for cat in owner.all_cats.values():
        if not (getattr(cat, "injuries", None) or getattr(cat, "illnesses", None)):
            continue
        if not present(cat, owner, game, check=check) or getattr(cat, "moons", 0) < 0:
            continue
        if contagious(cat):
            infectious.append(cat)
        elif patient_tab(cat) == "in_den":
            beds[cat.ID] = "medicine"
    # Leave injured cats in the main den and keep the sickest close to the healers.
    for cat in sorted(infectious, key=lambda c: (
            not any(v.get("severity") == "severe" for v in c.illnesses.values()), c.ID)):
        beds[cat.ID] = "medicine" if len(beds) < MEDICINE_BEDS else "overflow"
    return beds


def patient_tab(cat):
    if contagious(cat):
        return "in_den"
    needs_den = any(
        row["severity"] != "minor" and name not in _OUT_OF_DEN_INJURIES
        for name, row in getattr(cat, "injuries", {}).items()
    )
    needs_den = needs_den or any(
        row["severity"] != "minor" and name != "grief stricken"
        for name, row in getattr(cat, "illnesses", {}).items()
    )
    if needs_den:
        return "in_den"
    if (
        _OUT_OF_DEN_INJURIES.intersection(getattr(cat, "injuries", {}))
        or "grief stricken" in getattr(cat, "illnesses", {})
    ):
        return "out_den"
    return "minor"


def outing_stock(game, event_id):
    treatments = PATROL_TREATMENTS.get(event_id, ())
    loss = PATROL_HERB_LOSSES.get(event_id)
    if not treatments and loss is None and event_id != MARIGOLD_SEARCH:
        return True
    supply = game.clan.herb_supply
    if supply is None or game.clan.game_mode == "classic":
        return False
    if event_id == MARIGOLD_SEARCH:
        return supply.get_single_herb_total("marigold") <= 1
    required = Counter(herb for _, _, herb, _ in treatments)
    if loss is not None:
        required[loss] = 1
    return all(
        supply.get_single_herb_total(herb) >= amount
        for herb, amount in required.items()
    )


def outing_treatments(game, patrol):
    from scripts.cat.constants import ILLNESSES, INJURIES
    from scripts.clan_resources.herb.herb_effects import HerbEffect

    event = patrol.patrol_event
    player = game.clan.your_cat
    catalog = INJURIES | ILLNESSES
    treatments = []
    for alias, condition, herb, effect in PATROL_TREATMENTS.get(event.patrol_id, ()):
        patient = event._ww_location_actors[alias]
        if not any(player is cat for cat in residents(game.cat_class, game, patient)):
            raise ValueError("The patient no longer shares the medicine den.")
        row = patient.injuries.get(condition, patient.illnesses.get(condition))
        if not row or not row.get(effect):
            raise ValueError("The patient no longer needs this treatment.")
        (strength,) = (
            int(level)
            for level, herbs in catalog[condition]["herbs"].items()
            if herb in herbs
        )
        with patient_scope(game.cat_class, game, patient):
            if not can_treat(game.cat_class, game, patient, game.clan.herb_supply):
                raise ValueError("The patient no longer has access to treatment.")
        treatments.append((patient, condition, herb, HerbEffect(effect), strength))
    return treatments


def install_patrol_care(outcome_class, game):
    original = outcome_class.execute_outcome

    @wraps(original)
    def execute(outcome, patrol, *args, **kwargs):
        treatments = (
            getattr(patrol, "_ww_outing_treatments", ()) if outcome.success else ()
        )
        loss = (
            getattr(patrol, "_ww_outing_herb_loss", None)
            if not outcome.success
            else None
        )
        if not treatments and loss is None:
            return original(outcome, patrol, *args, **kwargs)
        narrative, result, relationships, art = original(
            outcome, patrol, *args, **kwargs
        )
        supply = game.clan.herb_supply
        notices = []
        from .medicine_knowledge import intervention

        with intervention("patrol herb intervention", provider=patrol.patrol_leader):
            for patient, condition, herb, effect, strength in treatments:
                with patient_scope(game.cat_class, game, patient):
                    index = len(supply.log)
                    supply.apply_patrol_herb(patient, condition, herb, effect, strength)
                    notices.extend(supply.log[index:])
        if len(notices) > 1:
            import i18n
            from scripts.events_module.text_adjust import adjust_list_text
            from .treatment_notices import group_treatments

            if i18n.config.get("locale") == "en":
                group_treatments(notices, adjust_list_text)
        if loss is not None:
            supply.remove_herb(loss, 1)
            notices.append(f"The {supply.herb[loss].singular_display} was discarded.")
        return narrative, " ".join(filter(None, (result, *notices))), relationships, art

    outcome_class.execute_outcome = execute


def capture_den_view(screen):
    from integration.core_features.journal_ui import reading_position

    tab = next(
        (
            name
            for name in _DEN_PATIENT_TABS
            if screen.tab_showing is getattr(screen, f"{name}_tab")
        ),
        "in_den",
    )
    log = screen.log_box
    medic = next(iter(screen.display_med), None)
    scroll = reading_position(log) if log is not None and log.alive() else None
    return tab, screen.current_page, medic, screen.open_tab, scroll


def restore_den_view(screen, view):
    from integration.core_features.journal_ui import restore_reading_position

    tab, page, medic, open_tab, scroll = view
    for number, cat in enumerate(screen.meds, 1):
        if cat is medic:
            if number != screen.current_med:
                screen.current_med = number
                screen.update_med_cat()
            break
    if screen.log_box is None or not screen.log_box.alive():
        return
    if tab != "in_den" or page != 1:
        screen.tab_showing.enable()
        screen.tab_showing = getattr(screen, f"{tab}_tab")
        screen.tab_showing.disable()
        screen.tab_list = getattr(screen, f"{tab}_cats")
        screen.current_page = page
        screen.update_sick_cats()
    if open_tab == "log":
        screen.open_tab = "log"
        screen.cats_tab.enable()
        screen.log_tab.disable()
        screen.handle_tab_toggles()
    if scroll is not None:
        restore_reading_position(screen.log_box, scroll)


def remember_patient_profile(screen, game):
    from .den_navigation import remember_profile_visit

    screen._ww_patient_profile_view = capture_den_view(screen)
    remember_profile_visit(screen, game)


def restore_patient_profile(screen, game):
    from .den_navigation import restore_profile_visit

    view = screen.__dict__.pop("_ww_patient_profile_view", None)
    if restore_profile_visit(screen, game) and view is not None:
        restore_den_view(screen, view)


@contextmanager
def patient_scope(owner, game, patient):

    population = residents(owner, game, patient)
    token = _PATIENT.set((owner, game, patient))
    try:
        resource_scope = getattr(game, "_ww_medical_resource_scope", None)
        with (
            resource_scope(patient)
            if resource_scope is not None and population
            else nullcontext()
        ):
            yield
    finally:
        _PATIENT.reset(token)


def active_coverage(game, native_capacity, amount_per_med):
    context = _PATIENT.get()
    if context is None:
        return None
    owner, bound_game, patient = context
    if game is not bound_game:
        raise ValueError("Medical patient context belongs to another world.")
    permission = getattr(game, "_ww_campaign_care", None)
    return supported(owner, game, patient, native_capacity, amount_per_med) and (
        permission is None or permission(patient.ID)
    )


def residents(owner, game, patient):
    if owner.all_cats.get(patient.ID) is not patient:
        raise ValueError("Medical care requires a registered patient.")
    if patient.dead or getattr(patient, "faded", False):
        return []
    kind, group = str(patient.status.group), patient.status.group_ID
    if kind == "player_clan":
        valid = group == "1"
    elif kind == "other_clan":
        valid = (
            isinstance(group, str)
            and group != "1"
            and game.used_group_IDs.get(group) == kind
            and sum(str(clan.group_ID) == group for clan in game.clan.all_other_clans)
            == 1
        )
    elif kind in ("loner_group", "rogue_group", "household"):
        valid = isinstance(group, str) and game.used_group_IDs.get(group) == kind
    else:
        valid = kind == "" and group is None
    if not valid:
        raise ValueError("The patient medical residence needs review.")
    result = []
    for identifier, cat in owner.all_cats.items():
        if identifier != cat.ID:
            raise ValueError("Medical care requires registered resident identities.")
        if cat.dead or getattr(cat, "faded", False):
            continue
        if str(cat.status.group) == kind and cat.status.group_ID == group:
            if group is not None or cat is patient:
                result.append(cat)
    filter_population = getattr(game, "_ww_medical_population_filter", None)
    if filter_population is not None:
        filtered = list(filter_population(patient, result))
        if (
            len({id(cat) for cat in filtered}) != len(filtered)
            or any(not any(cat is resident for resident in result) for cat in filtered)
            or not any(cat is patient for cat in filtered)
        ):
            raise ValueError(
                "Physical medical population must retain the patient and only local residents."
            )
        result = filtered
    return result


@contextmanager
def presence_scope(game, population):
    scope = getattr(game, "_ww_medical_presence_scope", None)
    with scope(population) if scope is not None else nullcontext():
        yield


def supported(owner, game, patient, native_capacity, amount_per_med):
    population = residents(owner, game, patient)
    with presence_scope(game, population):
        return bool(population) and native_capacity(
            population, amount_per_med, _ww_residence_bound=True
        ) >= len(population)


def medics(owner, game, patient, ranks, working=False, sort=False):

    population = residents(owner, game, patient)
    permission = getattr(game, "_ww_campaign_care", None)
    if permission is not None and not permission(patient.ID):
        return []
    with presence_scope(game, population):
        result = [
            cat
            for cat in population
            if cat.status.rank in ranks and (not working or not cat.not_working())
        ]
    return sorted(result, key=lambda cat: cat.moons, reverse=True) if sort else result


def available_herbs(game, patient):

    return (
        game.clan.herb_supply.entire_supply if herb_store_bound(game, patient) else {}
    )


def herb_store_bound(game, patient):
    supply = game.clan.herb_supply
    context = _PATIENT.get()
    if context is None or context[1] is not game or context[2] is not patient:
        raise ValueError("Herb treatment requires its actual patient context.")
    admission = getattr(game, "_ww_medical_store_admission", None)
    if admission is not None and not admission(patient):
        return False
    if getattr(game, "_ww_medical_resource_scope", None) is not None and (
        not getattr(game, "_ww_clan_herbs_only", False)
        or str(patient.status.group) in ("player_clan", "other_clan")
    ):
        return True
    if (
        str(patient.status.group) == "player_clan"
        and supply.active_key == "player_clan"
    ):
        return True
    player = game.clan.your_cat
    if (
        supply.active_key == "mc_outside_group"
        and str(patient.status.group) == str(player.status.group)
        and patient.status.group_ID == player.status.group_ID
        and (patient.status.group_ID is not None or patient is player)
    ):
        return True
    return False


def can_treat(owner, game, patient, supply):
    if supply is not game.clan.herb_supply:
        raise ValueError("Treatment supply belongs to another world.")
    if patient.dead or getattr(patient, "faded", False):
        return False
    if not herb_store_bound(game, patient):
        return False
    permission = getattr(game, "_ww_campaign_care", None)
    if permission is not None and not permission(patient.ID):
        return False

    population = residents(owner, game, patient)
    with presence_scope(game, population):
        return patient.status.rank.is_any_medicine_rank() or any(
            cat.status.rank.is_any_medicine_rank() and not cat.not_working()
            for cat in population
        )


def duration_treatment(game, patient, name, before, after):

    from dataclasses import replace
    from fractions import Fraction
    from integration.quarter_moon import native_health as health
    from integration.quarter_moon.recovery import Recovery

    row = patient.illnesses.get(name, patient.injuries.get(name))
    if (
        row is None
        or health.KEY not in row
        or not health.enabled(game)
        or after >= before
    ):
        return
    meta = health.metadata(row)
    state = Recovery.load(meta["recovery"])
    if state.name != name or state.severity != row["severity"]:
        raise ValueError("Herb treatment condition identity needs review.")
    if health.tick(game) < state.last_tick:
        raise ValueError("Herb treatment cannot precede saved recovery.")
    if state.catalog[name].mode != "recovery":
        return
    original = max(Fraction(1), Fraction(str(meta["native_duration_moons"])))
    credit = Fraction(str(before - after)) / original
    meta["recovery"] = replace(
        state, progress=min(Fraction(1), state.progress + credit)
    ).encode()

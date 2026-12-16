from copy import deepcopy
from functools import wraps
from math import isfinite
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar

from .medicine_recipes import RECIPES
from .services import rank

MEDICAL = "brook_medical_experience"
PERSONAL = "brook_personal_knowledge"
_UNBOUND = object()
_INTERVENTION = ContextVar("ww_medical_intervention", default=None)


class MedicineError(ValueError):
    pass


@contextmanager
def intervention(method="native herb intervention", *, provider=_UNBOUND):

    value = dict(method=method, provider=provider, patients={}, receipts={})
    token = _INTERVENTION.set(value)
    try:
        yield value
    finally:
        _INTERVENTION.reset(token)


@contextmanager
def transaction(owner, game, rng):
    from .leadership_journey import savepoint
    from .object_graph import Graph

    resources = Graph()
    resources.object(game.clan.herb_supply)
    resources.object(game.clan.freshkill_pile)
    for nutrition in getattr(game.clan.freshkill_pile, "nutrition_info", {}).values():
        resources.object(nutrition)
    with savepoint(owner, game, rng):
        try:
            yield
        except BaseException:
            resources.restore()
            raise


def stamp(game):
    from integration.quarter_moon.clock import Calendar

    return Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))


def state(cat):
    beginning = cat.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        raise MedicineError("This cat’s recorded medical knowledge needs review.")
    value = (beginning or {}).get(MEDICAL, {})
    if not isinstance(value, dict) or value.get("schema", 1) != 1:
        raise MedicineError(
            "This cat’s recorded medical knowledge has been preserved for review."
        )
    value = deepcopy(value)
    for key in (
        "successes",
        "interventions",
        "known",
        "learning",
        "attempts",
        "received_attempts",
    ):
        value.setdefault(key, {})
        if not isinstance(value[key], dict):
            raise MedicineError("A saved medical record needs review.")
    if any(
        not isinstance(key, str) or type(count) is not int or count < 0
        for key, count in value["successes"].items()
    ):
        raise MedicineError("A saved treatment experience total needs review.")
    if (
        type(value.get("native_sequence", 0)) is not int
        or value.get("native_sequence", 0) < 0
    ):
        raise MedicineError("A saved treatment sequence needs review.")
    value["schema"] = 1
    return value


def write(cat, value):
    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[MEDICAL] = deepcopy(value)


def known(cat):
    result = set(state(cat)["known"])
    personal = (cat.history.beginning or {}).get(PERSONAL, {})
    if not isinstance(personal, dict) or personal.get("version", 1) != 1:
        raise MedicineError(
            "This cat’s personal knowledge has been preserved for review."
        )
    topics = personal.get("known", {})
    if not isinstance(topics, dict):
        raise MedicineError("A saved personal knowledge record needs review.")
    result.update(topics)

    from .medical_learning import professional_topics

    result.update(professional_topics(cat))
    return frozenset(result)


def staff(owner, game, patient, *, working=False):
    from scripts.cat.enums import CatRank
    from .medical_care import medics
    from .hearing_jurisdiction import shunned

    return [
        cat
        for cat in medics(
            owner,
            game,
            patient,
            [CatRank.MEDICINE_CAT, CatRank.MEDICINE_APPRENTICE],
            working=working,
        )
        if not working or not shunned(cat, str(cat.status.group_ID))
    ]


def bonus(owner, game, patient, illness):
    from .hearing_jurisdiction import shunned

    total = sum(
        state(cat)["successes"].get(illness, 0)
        * (0.5 if shunned(cat, str(cat.status.group_ID)) else 1)
        for cat in staff(owner, game, patient)
    )
    from .clinical_progress import expertise

    skill_bonus = max(
        (
            2 * expertise(cat) * (0.5 if shunned(cat, str(cat.status.group_ID)) else 1)
            for cat in staff(owner, game, patient, working=True)
        ),
        default=0,
    )
    return min(30, 2 * total + skill_bonus)


def key(game, patient, illness):
    return str(stamp(game).moon) + "|" + patient.ID + "|" + illness


def record(provider, patient, illness, game, method, *, source=None):

    provider_state = state(provider)
    scope = _INTERVENTION.get()
    actors = provider.ID, patient.ID, illness
    if source is None:
        identity = scope["receipts"].get(actors) if scope is not None else None
        if identity is None:
            sequence = provider_state.get("native_sequence", 0) + 1
            while "native:" + str(sequence) in provider_state["interventions"]:
                sequence += 1
            identity = "native:" + str(sequence)
            provider_state["native_sequence"] = sequence
    else:
        identity = source
        legacy = provider_state["interventions"].get(key(game, patient, illness))
        if (
            source == "prepared:" + key(game, patient, illness)
            and isinstance(legacy, dict)
            and legacy.get("method") == "prepared remedy"
        ):
            return False
    if identity in provider_state["interventions"]:
        return False
    row = dict(
        moon=stamp(game).moon,
        tick=stamp(game).tick,
        patient=patient.ID,
        provider=provider.ID,
        illness=illness,
        method=method,
        intervention=identity,
    )
    provider_state["interventions"][identity] = row
    provider_state["successes"][illness] = (
        provider_state["successes"].get(illness, 0) + 1
    )
    provider_state["known"]["illness:" + illness] = row
    write(provider, provider_state)
    if source is None and scope is not None:
        scope["receipts"][actors] = identity
    return True


def learn(learner, illness, owner, game, teacher=None, *, meeting=None):

    from integration.quarter_moon.acute_boundary import world_lock
    from scripts.game_structure.game.switches import Switch, switch_set_value
    import random

    if (
        illness not in RECIPES
        or learner is None
        or owner.all_cats.get(learner.ID) is not learner
        or learner not in staff(owner, game, learner, working=True)
    ):
        raise MedicineError("Choose an available medicine cat or apprentice.")
    recipe = RECIPES[illness]
    value = state(learner)
    if "remedy:" + illness in known(learner):
        raise MedicineError("This cat already knows this preparation.")
    if value["learning"].get("moon") == stamp(game).moon:
        raise MedicineError("This cat has already studied a remedy this moon.")
    if teacher is None:
        if not all("herb:" + herb in known(learner) for herb in recipe["ingredients"]):
            raise MedicineError(
                "Gather each ingredient during routine medical duties or a medicine patrol, "
                "or ask a knowledgeable teacher first."
            )
        method = "prepared recipe from known herbs"
    else:
        if (
            teacher is learner
            or owner.all_cats.get(teacher.ID) is not teacher
            or teacher not in staff(owner, game, teacher, working=True)
            or "remedy:" + illness not in known(teacher)
        ):
            raise MedicineError(
                "That knowledgeable teacher is not present and available."
            )
        if meeting is None and str(teacher.status.group_ID) != str(
            learner.status.group_ID
        ):
            raise MedicineError(
                "Meet this medicine cat at a Gathering before asking for instruction."
            )
        if meeting is None and teacher not in staff(owner, game, learner, working=True):
            raise MedicineError(
                "That knowledgeable teacher is not present in this medicine den."
            )
        method = "instruction from " + str(teacher.name)
    with world_lock(game), transaction(owner, game, random):
        source, remember = None, None
        if meeting is not None:
            from .services import optional_callback

            present = optional_callback(game, "medicine.instruction.present")
            remember = optional_callback(game, "medicine.instruction.remember")
            if teacher is None or present is None or remember is None:
                raise MedicineError("No medical instruction meeting is available here.")
            source = present(learner, teacher, meeting)
        row = dict(
            method=method,
            moon=stamp(game).moon,
            tick=stamp(game).tick,
            teacher_id=teacher.ID if teacher else None,
        )
        if source is not None:
            row["meeting"] = source
        value["known"]["remedy:" + illness] = row
        value["known"]["illness:" + illness] = row
        for herb in recipe["ingredients"]:
            value["known"]["herb:" + herb] = row
        value["learning"] = dict(value["learning"], moon=stamp(game).moon)
        write(learner, value)
        switch_set_value(Switch.saved_clan, False)
        text = (
            str(learner.name)
            + " learns "
            + recipe["name"]
            + ". "
            + recipe["preparation"]
        )
        from . import clinical_progress as practice

        progress = practice.reward(
            learner,
            owner,
            game,
            "remedy-study|" + str(stamp(game).moon) + "|" + illness,
            "Remedy study",
            teacher=teacher,
        )
        text += " " + practice.describe(learner, progress)
        if teacher is not None and rank(teacher) == "medicine cat":
            teaching = practice.reward(
                teacher,
                owner,
                game,
                "remedy-instruction|"
                + str(stamp(game).moon)
                + "|"
                + learner.ID
                + "|"
                + illness,
                "Remedy instruction",
            )
            text += " " + practice.describe(teacher, teaching)
        if remember is not None:
            text = remember(learner, teacher, illness, meeting, text)
    return text


def _treatment_parties(provider, patient, illness, owner, game):
    if (
        illness not in RECIPES
        or patient is None
        or patient.dead
        or owner.all_cats.get(patient.ID) is not patient
        or illness not in patient.illnesses
        or provider not in staff(owner, game, patient, working=True)
    ):
        raise MedicineError("The patient or medicine cat is no longer eligible.")
    if "remedy:" + illness not in known(provider):
        raise MedicineError("This medicine cat has not learned this preparation yet.")
    recipe = RECIPES[illness]
    identity = key(game, patient, illness)
    if identity in state(patient)["received_attempts"]:
        raise MedicineError(
            "This patient has already received an attempt for this illness this moon."
        )
    return recipe, identity


def _treatment_conditions(patient, illness, recipe, owner, game):

    from .medical_care import can_treat

    supply = game.clan.herb_supply
    if not can_treat(owner, game, patient, supply):
        raise MedicineError("This patient has no access to this medicine den.")
    if any(supply.get_single_herb_total(herb) < 1 for herb in recipe["ingredients"]):
        raise MedicineError("The medicine den does not have all required ingredients.")
    info = patient.illnesses[illness]
    mode = recipe["effect"]
    field, nutrition = None, None
    if mode == "exposure":
        from integration.quarter_moon import exposure

        if not exposure.owns_condition(game, illness):
            raise MedicineError(
                "This condition needs its existing parasite-care rules."
            )
        exposure.episode(info)
        if exposure.current(patient, stamp(game).tick, game.clan.game_mode):
            raise MedicineError(
                "This cat already has current coat treatment and fresh bedding."
            )
    elif mode == "feeding":
        pile = game.clan.freshkill_pile
        nutrition = pile.nutrition_info.get(patient.ID) if pile is not None else None
        if nutrition is None or nutrition.current_score >= nutrition.max_score:
            raise MedicineError("This cat does not currently need feeding support.")
        if pile.total_amount <= 0:
            raise MedicineError(
                "The medicine den needs actual prey for feeding support. Herbs cannot replace food."
            )
    else:
        field = "mortality" if mode == "support" else "duration"
        amount = info.get(field)
        if not isinstance(amount, (int, float)) or not isfinite(amount) or amount <= 0:
            raise MedicineError(
                "This condition cannot benefit from that preparation now."
            )
    return info, field, nutrition


def treatment_preview(provider, patient, illness, owner, game):

    from integration.quarter_moon.acute_boundary import world_lock
    from .medical_care import patient_scope

    ingredients, reason = [], ""
    with world_lock(game):
        try:
            recipe, _ = _treatment_parties(provider, patient, illness, owner, game)
            with patient_scope(owner, game, patient):
                ingredients = [
                    dict(
                        herb=herb,
                        available=game.clan.herb_supply.get_single_herb_total(herb),
                        needed=1,
                    )
                    for herb in recipe["ingredients"]
                ]
                _treatment_conditions(patient, illness, recipe, owner, game)
        except MedicineError as error:
            reason = str(error)
    return dict(available=not reason, reason=reason, ingredients=ingredients)


def treat(provider, patient, illness, owner, game, rng):

    from integration.quarter_moon.acute_boundary import world_lock
    from .medical_care import patient_scope, duration_treatment
    from scripts.event_class import Single_Event
    from scripts.game_structure.game.switches import Switch, switch_set_value

    recipe, identity = _treatment_parties(provider, patient, illness, owner, game)
    with (
        world_lock(game),
        patient_scope(owner, game, patient),
        transaction(owner, game, rng),
    ):
        supply = game.clan.herb_supply
        info, field, nutrition = _treatment_conditions(
            patient, illness, recipe, owner, game
        )
        mode = recipe["effect"]
        chance = min(90, recipe["base_success"] + bonus(owner, game, patient, illness))
        for herb in recipe["ingredients"]:
            supply.remove_herb(herb, 1)
        passed = rng.random() * 100 < chance
        if passed:
            if mode == "exposure":
                from integration.quarter_moon import exposure

                now = stamp(game).tick
                info[exposure.KEY] = dict(
                    schema=1,
                    cat=patient.ID,
                    group=patient.status.group_ID,
                    episode=exposure.episode(info),
                    start=now,
                    through=now + exposure.CARE_WEEKS - 1,
                    herb=recipe["ingredients"][0],
                    units=1,
                    actions=["treatment", "bedding"],
                    staff=[provider.ID],
                )
            elif mode == "feeding":
                pile = game.clan.freshkill_pile
                score = nutrition.current_score
                previous_fed = list(pile.already_fed)
                try:
                    pile.already_fed[:] = [
                        cat for cat in previous_fed if cat is not patient
                    ]
                    pile.feed_cats([patient], is_manual_feeding=True)
                finally:
                    pile.already_fed[:] = previous_fed + (
                        [] if patient in previous_fed else [patient]
                    )
                passed = nutrition.current_score > score
            elif field == "mortality":
                info[field] += 1
            else:
                before = info[field]
                info[field] = max(0, before - 1)
                duration_treatment(game, patient, illness, before, info[field])
            if passed:
                record(
                    provider,
                    patient,
                    illness,
                    game,
                    "prepared remedy",
                    source="prepared:" + identity,
                )
        row = dict(
            moon=stamp(game).moon,
            tick=stamp(game).tick,
            illness=illness,
            provider=provider.ID,
            patient=patient.ID,
            chance=chance,
            success=passed,
            ingredients=list(recipe["ingredients"]),
        )
        provider_state = state(provider)
        provider_state["attempts"][identity] = row
        if provider is patient:
            provider_state["received_attempts"][identity] = row
        else:
            patient_state = state(patient)
            patient_state["received_attempts"][identity] = row
            write(patient, patient_state)
        write(provider, provider_state)
        outcome = (
            "The coat treatment and fresh bedding help control exposure; infected campmates also need care."
            if mode == "exposure"
            else "The patient manages a supporting meal from the Clan’s prey."
            if mode == "feeding"
            else "The treatment eases the illness and supports recovery."
        )
        text = (
            str(provider.name)
            + " prepares "
            + recipe["name"]
            + " for "
            + str(patient.name)
            + ". "
            + (
                outcome
                if passed
                else "Despite careful preparation, the treatment brings no improvement this time."
            )
        )
        from . import clinical_progress as practice

        progress = practice.reward(
            provider,
            owner,
            game,
            "prepared-treatment|" + identity,
            "Prepared treatment",
            teacher=practice.supervisor(provider, owner, game),
            successful=passed,
        )
        text += " " + practice.describe(provider, progress)
        game.cur_events_list.append(
            Single_Event(text, ["health"], cat_dict={"m_c": patient, "r_c": provider})
        )
        switch_set_value(Switch.saved_clan, False)
        return text


def install_herbs(cls, game):
    if cls.__dict__.get("_ww_medical_experience", False):
        return
    native = cls._HerbSupply__apply_herb_effect

    def apply_care(
        supply, treated_cat, condition, herb_used, effect, amount_used, strength
    ):
        from scripts.cat.cats import Cat as owner
        from .medical_care import patient_scope, can_treat

        patient, herb = treated_cat, herb_used
        with patient_scope(owner, game, patient):
            before = deepcopy(patient.illnesses.get(condition))
            provider, boost = None, 0
            if (
                before is not None
                and condition in RECIPES
                and amount_used > 0
                and strength > 0
            ):
                try:
                    state(patient)
                    scope = _INTERVENTION.get()
                    care_key = patient.ID, condition
                    care = scope["patients"].get(care_key)
                    if care is None:
                        local = staff(owner, game, patient)
                        requested = scope["provider"]
                        if requested is _UNBOUND:
                            providers = [cat for cat in local if not cat.not_working()]
                            provider = max(
                                providers,
                                key=lambda cat: (
                                    state(cat)["successes"].get(condition, 0),
                                    cat.experience,
                                    cat.ID,
                                ),
                                default=None,
                            )
                            if provider is None and patient in local:
                                provider = patient
                        elif requested in local and not requested.not_working():
                            provider = requested
                        if provider is not None:
                            state(provider)
                            boost = bonus(owner, game, patient, condition)
                        care = dict(provider=provider, boost=boost)
                        scope["patients"][care_key] = care
                    provider, boost = care["provider"], care["boost"]
                    if provider is None or not can_treat(owner, game, patient, supply):
                        provider, boost = None, 0
                except MedicineError:
                    provider = None
            result = native(
                supply,
                patient,
                condition,
                herb,
                effect,
                amount_used,
                strength * (1 + boost / 100) if boost else strength,
            )
            after = patient.illnesses.get(condition)
            if (
                before is not None
                and after is not None
                and before.get("mortality") == 0
            ):
                after["mortality"] = 0
            if provider is not None and before is not None and after is not None:
                improved = (
                    after.get("duration", 0) < before.get("duration", 0)
                    or before.get("mortality", 0) > 0
                    and after.get("mortality", 0) > before["mortality"]
                    or after.get("risks") != before.get("risks")
                )
                if improved:
                    record(
                        provider,
                        patient,
                        condition,
                        game,
                        _INTERVENTION.get()["method"],
                    )
            return result

    @wraps(native)
    def apply(supply, *args, **kwargs):
        with intervention() if _INTERVENTION.get() is None else nullcontext():
            return apply_care(supply, *args, **kwargs)

    cls._HerbSupply__apply_herb_effect = apply
    native_use = cls._use_herbs

    @wraps(native_use)
    def use(supply, *args, **kwargs):
        with intervention():
            return native_use(supply, *args, **kwargs)

    cls._use_herbs = use
    cls._ww_medical_experience = True


def remember_patrol(cat, patrol, game, found):
    beginning = cat.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        return
    value = deepcopy((beginning or {}).get(PERSONAL, {}))
    if not isinstance(value, dict) or value.get("version", 1) != 1:
        return
    value.setdefault("known", {})
    if not isinstance(value["known"], dict):
        return
    value["version"] = 1
    event = patrol.patrol_event
    identity = str(getattr(event, "patrol_id", ""))
    source = "patrol:" + str(stamp(game).tick) + ":" + identity
    details = dict(
        method="patrol participation",
        patrol_id=identity,
        tick=stamp(game).tick,
        herbs_returned=deepcopy(found),
    )
    for topic in ["patrol:" + identity, *("herb:" + herb for herb in found)]:
        row = value["known"].setdefault(
            topic, dict(learned_moon=stamp(game).moon, sources={})
        )
        if not isinstance(row, dict) or not isinstance(row.get("sources"), dict):
            return
        row["sources"].setdefault(source, details)
    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[PERSONAL] = value


def install_patrol(cls, owner, game):
    if cls.__dict__.get("_ww_personal_patrol_knowledge", False):
        return
    native = cls.execute_outcome

    @wraps(native)
    def execute(outcome, patrol, *args, **kwargs):
        supply = game.clan.herb_supply
        before = dict(supply.entire_supply)
        origin = supply.active_key
        result = native(outcome, patrol, *args, **kwargs)
        found = {
            herb: amount - before.get(herb, 0)
            for herb, amount in supply.entire_supply.items()
            if supply.active_key == origin and amount > before.get(herb, 0)
        }
        context = getattr(patrol, "_ww_public_patrol_context", None)
        if found and context is not None and all(
            owner.all_cats.get(cat.ID) is cat for cat in patrol.patrol_cats
        ):
            from .hunting_log import clock

            identity = (
                id(game.clan), clock(game), id(outcome), id(patrol.patrol_event),
                tuple(id(cat) for cat in patrol.patrol_cats),
            )
            context["_gathered"] = (identity, origin, found)
        for cat in patrol.patrol_cats:
            if owner.all_cats.get(cat.ID) is cat and not cat.faded:
                remember_patrol(cat, patrol, game, found if not cat.dead else {})
        return result

    cls.execute_outcome = execute
    cls._ww_personal_patrol_knowledge = True

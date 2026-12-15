from math import isfinite

from . import clan_focus
from .hearing_jurisdiction import current_group, official
from .medical_care import residents, patient_scope
from .medicine_den_work import staff
from .object_graph import Graph
from .recovery_moments import present, conditions
from .services import rank


def food(owner, game):

    with patient_scope(owner, game, game.clan.your_cat):
        pile = game.clan.freshkill_pile
        if pile is None:
            return None
        graph = Graph()
        graph.object(pile)
        for nutrition in pile.nutrition_info.values():
            graph.object(nutrition)
        try:
            pile.update_total_amount()
            stock = pile.total_amount
            need = pile.amount_food_needed() / 4
        finally:
            graph.restore()
    if any(
        type(value) not in (int, float) or not isfinite(value) or value < 0
        for value in (stock, need)
    ):
        raise ValueError("The current food supply needs review.")
    return dict(stock=stock, weekly_need=need, short=stock < need)


def patients(owner, game):
    from integration.quarter_moon.health import ILLNESSES, INJURIES

    result = []
    for cat in residents(owner, game, game.clan.your_cat):
        if not present(cat, owner, game):
            continue
        active = []
        for condition in conditions(cat):
            catalog = ILLNESSES if condition["kind"] == "illness" else INJURIES
            course = catalog[condition["name"]]
            if (
                condition["severity"] != "minor"
                and course.mode != "gestation"
                and course.weeks(condition["severity"], supported=True) is not None
            ):
                active.append(condition)
        if active:
            result.append(dict(cat=cat.ID, name=str(cat.name), conditions=active))
    return sorted(result, key=lambda row: row["cat"])


def sources(owner, game):
    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    if group is None or actor.moons < 6 or not present(actor, owner, game):
        return []
    if actor.status.is_shunned(group):
        return []

    def available(cat):
        return (
            cat is not None
            and present(cat, owner, game)
            and not cat.status.is_shunned(group)
        )

    leader = official(owner, game.clan, group, "leader")
    deputy = official(owner, game.clan, group, "deputy")
    leader = leader if available(leader) else None
    deputy = deputy if available(deputy) else None
    role = clan_focus.authority(owner, game)
    working = staff(owner, game)
    doctors = [cat for cat in working if rank(cat) == "medicine cat"]
    doctor = (
        actor
        if actor in doctors
        else next((cat for cat in doctors if cat is not actor), None)
    )
    supply = food(owner, game)
    result = []

    if doctor is not None and (doctor is actor or role is not None):
        sick = patients(owner, game)
        issuer = leader or deputy
        if sick and issuer is not None:
            crew = list(dict.fromkeys([actor.ID, doctor.ID, issuer.ID]))
            if len(crew) > 1:
                result.append(
                    dict(
                        kind="care",
                        title="Care and recovery",
                        target="rest_and_recover",
                        reporter=doctor.ID,
                        issuer=issuer.ID,
                        crew=crew,
                        patients=sick,
                        food=supply,
                    )
                )
    if supply is not None and supply["short"]:
        issuer = leader or deputy
        if issuer is actor:
            reporter = (
                deputy
                if deputy is not actor
                else next((cat for cat in doctors if cat is not actor), None)
            )
        else:
            reporter = actor
        if issuer is not None and reporter is not None:
            crew = list(dict.fromkeys([actor.ID, reporter.ID, issuer.ID]))
            if len(crew) > 1:
                result.append(
                    dict(
                        kind="food",
                        title="Prey for the coming week",
                        target="hunting",
                        reporter=reporter.ID,
                        issuer=issuer.ID,
                        crew=crew,
                        patients=[],
                        food=supply,
                    )
                )
    return result

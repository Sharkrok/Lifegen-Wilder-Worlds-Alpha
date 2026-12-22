from copy import deepcopy
from html import escape

from . import social_news as news
from .close_gifts import known_family
from .hearing_jurisdiction import current_group, member
from .medical_care import patient_tab
from .recovery_moments import conditions, present
from .services import rank


def snapshot(subject, owner, game, event):

    group = current_group(subject, game.clan)
    if (
        event is None
        or not isinstance(getattr(event, "text", None), str)
        or not isinstance(getattr(event, "cats_involved", None), list)
        or subject.ID not in event.cats_involved
        or not present(subject, owner, game)
        or patient_tab(subject) == "in_den"
    ):
        return None
    doctors = [
        cat
        for cat in owner.all_cats.values()
        if cat is not subject
        and member(cat, group)
        and rank(cat) == "medicine cat"
        and present(cat, owner, game)
        and not cat.not_working()
    ]
    doctor = min(doctors, key=lambda cat: (-cat.moons, cat.ID), default=None)
    if doctor is None:
        return None
    family = []
    for cat in owner.all_cats.values():
        if (
            cat in (subject, doctor, game.clan.your_cat)
            or not member(cat, group)
            or not present(cat, owner, game)
            or patient_tab(cat) != "in_den"
            or not known_family(subject, cat)
        ):
            continue
        relation = subject.relationships.get(cat.ID)
        if relation is None or max(relation.like, relation.comfort) < 20:
            continue
        family.append((-(relation.like + relation.comfort), cat.ID, cat))
    absentees = [
        dict(
            cat=cat.ID,
            name=str(cat.name),
            reason="medicine_den_rest",
            conditions=conditions(cat),
        )
        for _, _, cat in sorted(family)[:2]
    ]
    if not absentees:
        return None
    value = dict(
        schema=1,
        world=str(game.clan.name),
        tick=news.tick(game),
        group=group,
        subject=subject.ID,
        doctor=doctor.ID,
        doctor_name=str(doctor.name),
        absentees=absentees,
    )
    value["contract"] = news.seal(value)
    return value


def valid(value, subject, owner, game):
    if (
        not isinstance(value, dict)
        or set(value)
        != {
            "schema",
            "world",
            "tick",
            "group",
            "subject",
            "doctor",
            "doctor_name",
            "absentees",
            "contract",
        }
        or value.get("schema") != 1
        or value.get("world") != str(game.clan.name)
        or value.get("subject") != subject.ID
        or type(value.get("tick")) is not int
        or not 0 <= value["tick"] <= news.tick(game)
        or not isinstance(value.get("group"), str)
        or not isinstance(value.get("doctor_name"), str)
        or not isinstance(value.get("doctor"), str)
        or value["doctor"] == subject.ID
        or not isinstance(value.get("absentees"), list)
        or not 1 <= len(value["absentees"]) <= 2
    ):
        return False
    source = {key: item for key, item in value.items() if key != "contract"}
    if value.get("contract") != news.seal(source):
        return False
    seen = {subject.ID, value["doctor"]}
    for item in value["absentees"]:
        if (
            not isinstance(item, dict)
            or set(item) != {"cat", "name", "reason", "conditions"}
            or not isinstance(item.get("cat"), str)
            or item["cat"] in seen
            or not isinstance(item.get("name"), str)
            or not item["name"]
            or item.get("reason") != "medicine_den_rest"
            or not isinstance(item.get("conditions"), list)
            or not item["conditions"]
        ):
            return False
        for condition in item["conditions"]:
            if (
                not isinstance(condition, dict)
                or set(condition) != {"kind", "name", "severity", "onset"}
                or condition.get("kind") not in ("illness", "injury")
                or not isinstance(condition.get("name"), str)
                or not condition["name"]
                or condition.get("severity") not in ("minor", "major", "severe")
                or condition.get("onset") is not None
                and (
                    type(condition["onset"]) is not int
                    or not 0 <= condition["onset"] <= value["tick"]
                )
            ):
                return False
        seen.add(item["cat"])

    return all(
        identifier in owner.all_cats
        and not getattr(owner.all_cats[identifier], "faded", False)
        for identifier in seen
    )


def text(value, *, first_person=False):
    from .litter_news import joined_names

    names = joined_names([item["name"] for item in value["absentees"]])
    if first_person:
        return (
            f"{value['doctor_name']} said {names} had to stay in the medicine den. "
            "I wish they could've been there."
        )
    return (
        f"{value['doctor_name']} explains why {names} missed the ceremony. "
        "They needed to rest in the medicine den."
    )


def annotate(event, value, subject, viewer):
    end = getattr(event, "_ww_before_vigil", len(event.text))
    from .litter_news import joined_names

    family = joined_names([escape(item["name"]) for item in value["absentees"]])
    search = "You look" if subject is viewer else escape(str(subject.name)) + " looks"
    doctor = escape(value["doctor_name"])
    event.text = (
        event.text[:end].rstrip()
        + f" {search} for {family} in the crowd. "
        + f"{doctor} explains that they had to miss the ceremony to rest in the medicine den."
        + event.text[end:]
    )
    event.cats_involved = list(
        dict.fromkeys(
            [
                *event.cats_involved,
                value["doctor"],
                *(item["cat"] for item in value["absentees"]),
            ]
        )
    )


def account(fact, speaker, owner, game):

    from .ceremony_news import read, valid as ceremony_valid

    value = read(speaker)
    if value is None:
        return None
    origin = {
        key: item
        for key, item in fact.get("origin", {}).items()
        if key not in ("kind", "absence_contract")
    }
    for row in reversed(value["records"]):
        if not ceremony_valid(row) or row["origin"] != origin:
            continue
        absent = row.get("announced_absences")
        if (
            valid(absent, speaker, owner, game)
            and absent["tick"] == origin["tick"]
            and absent["group"] == origin["group"]
            and fact["origin"].get("absence_contract") == absent["contract"]
        ):
            return deepcopy(absent)
    return None

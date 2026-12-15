from copy import deepcopy
from . import social_news as news
from .hearing_jurisdiction import current_group
from .services import rank

KEY = "ww_completed_ceremonies"
ROLES = frozenset(
    (
        "apprentice",
        "medicine cat apprentice",
        "mediator apprentice",
        "queen apprentice",
        "queen's apprentice",
        "warrior",
        "medicine cat",
        "mediator",
        "queen",
        "elder",
    )
)


def read(cat):
    beginning = news.history(cat)
    if beginning is None:
        return None
    value = beginning.get(KEY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("records"), list)
    ):
        return None
    return value


def valid(row):
    if (
        not isinstance(row, dict)
        or not isinstance(row.get("origin"), dict)
        or any(
            not isinstance(row.get(key), str) or not row[key]
            for key in ("id", "name", "old_name")
        )
    ):
        return False
    origin = row["origin"]
    return (
        set(origin)
        == {
            "world",
            "group",
            "subject",
            "previous",
            "role",
            "tick",
            "ceremony",
            "source_contract",
        }
        and all(
            isinstance(origin.get(key), str) and origin[key]
            for key in origin
            if key != "tick"
        )
        and origin["role"] in ROLES
        and origin["role"] != origin["previous"]
        and type(origin["tick"]) is int
        and origin["tick"] >= 0
        and row["id"] == news.seal(origin)
    )


def record(
    cat,
    previous,
    old_name,
    identifier,
    templates,
    owner,
    game,
    *,
    event=None,
    participants=(),
    observers=(),
):

    group = current_group(cat, game.clan)
    role = rank(cat)
    previous = str(getattr(previous, "value", previous))
    if (
        owner.all_cats.get(cat.ID) is not cat
        or cat.dead
        or group is None
        or role not in ROLES
        or previous == role
        or identifier not in templates
    ):
        return False
    value = read(cat)
    if value is None or any(not valid(row) for row in value["records"]):
        return False
    origin = dict(
        world=str(game.clan.name),
        group=group,
        subject=cat.ID,
        previous=previous,
        role=role,
        tick=news.tick(game),
        ceremony=identifier,
        source_contract=news.seal(templates[identifier]),
    )
    identifier = news.seal(origin)
    if any(row["id"] == identifier for row in value["records"]):
        return False
    from . import ceremony_absences

    absence = ceremony_absences.snapshot(cat, owner, game, event)
    row = dict(id=identifier, origin=origin, name=str(cat.name), old_name=old_name)
    if absence is not None:
        row["announced_absences"] = absence
    updated = deepcopy(value)
    updated["records"].append(row)
    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[KEY] = updated
    if absence is not None:
        ceremony_absences.annotate(event, absence)
    from .remembrance import ceremony_moment

    ceremony_moment(cat, row, event, (cat, *participants), observers, owner, game)
    return True


def facts(speaker, owner, game):
    value = read(speaker)
    if value is None:
        return []
    result = []
    for row in value["records"]:
        if not valid(row):
            continue
        origin = row["origin"]
        when = origin["tick"]
        role = origin["role"]
        if (
            origin["world"] != str(game.clan.name)
            or origin["subject"] != speaker.ID
            or not 0 <= news.tick(game) - when <= news.MAX_NEWS_AGE
        ):
            continue
        words = (
            "I have retired to the elders’ den."
            if role == "elder"
            else "I have been made "
            + ("an " if role[0] in "aeiou" else "a ")
            + role
            + "."
        )

        if rank(speaker) != role:
            words = (
                "I retired to the elders’ den."
                if role == "elder"
                else "At that ceremony, I was made "
                + ("an " if role[0] in "aeiou" else "a ")
                + role
                + "."
            )
        source = dict(kind="ceremony", **origin)
        actors = [speaker.ID]
        from . import ceremony_absences

        absence = row.get("announced_absences")
        if (
            ceremony_absences.valid(absence, speaker, owner, game)
            and absence["tick"] == when
            and absence["group"] == origin["group"]
        ):
            source["absence_contract"] = absence["contract"]
            words += " " + ceremony_absences.text(absence, first_person=True)
            actors += [
                absence["doctor"],
                *(item["cat"] for item in absence["absentees"]),
            ]
        fact = dict(
            schema=1,
            uid=news.seal(source),
            origin=source,
            world=str(game.clan.name),
            kind="ceremony",
            private=False,
            tick=when,
            actors=list(dict.fromkeys(actors)),
            title=row["name"] + "’s ceremony",
            statement=words,
            source_text="I took part in my own ceremony.",
            chain=[],
            firsthand=True,
            topic="role",
        )
        if news.valid(fact, game, owner):
            result.append(fact)
    return result

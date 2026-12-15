from copy import deepcopy
from html import escape

from integration.quarter_moon.clock import Calendar
from . import omen_observations, social_news
from .personal_knowledge import learn
from .services import history_beginning, optional_callback
from .clan_relations import groups

EVENT = "gen_misc_any_medicinecatotherclan2"
KEY = "ww_omen_consultations"
FIELDS = {
    "schema",
    "uid",
    "observer",
    "world",
    "tick",
    "kind",
    "description",
    "source",
    "private",
    "firsthand",
}


def fact(observer, world, tick, kind, description, source, *, private, firsthand):
    row = dict(
        schema=1,
        observer=observer,
        world=world,
        tick=tick,
        kind=kind,
        description=description,
        source=deepcopy(source),
        private=private,
        firsthand=firsthand,
    )
    row["uid"] = social_news.seal(row)
    return row


def valid(row, speaker, owner, game):
    if not isinstance(row, dict) or set(row) != FIELDS:
        return False
    return (
        type(row["schema"]) is int
        and row["schema"] == 1
        and row["observer"] == speaker.ID
        and owner.all_cats.get(speaker.ID) is speaker
        and row["world"] == str(game.clan.name)
        and type(row["tick"]) is int
        and 0 <= row["tick"] <= social_news.tick(game)
        and row["kind"] in ("physical_sign", "dream", "report")
        and isinstance(row["description"], str)
        and bool(row["description"])
        and isinstance(row["source"], dict)
        and bool(row["source"])
        and isinstance(row["source"].get("originator"), str)
        and row["source"]["originator"] in owner.all_cats
        and type(row["private"]) is bool
        and type(row["firsthand"]) is bool
        and (not row["firsthand"] or row["source"]["originator"] == speaker.ID)
        and row["uid"]
        == social_news.seal({key: value for key, value in row.items() if key != "uid"})
    )


def sources(speaker, owner, game):
    result = []
    registered = groups(game.clan)
    for row in omen_observations.recent(speaker, owner, game):
        place = registered.get(row["group"])
        if place is None:
            continue
        name = str(getattr(place, "displayname", None) or place.name)
        name = name if name.endswith("Clan") else name + "Clan"
        result.append(
            fact(
                speaker.ID,
                row["world"],
                row["tick"],
                "physical_sign",
                "In " + name + ": " + row["description"],
                dict(
                    provider="core",
                    observation=row["uid"],
                    group=row["group"],
                    originator=speaker.ID,
                ),
                private=False,
                firsthand=True,
            )
        )
    provider = optional_callback(game, "native.omen.consultation-sources")
    if provider is not None:
        extra = provider(speaker)
        if not isinstance(extra, list):
            raise ValueError("The healer’s recorded sign sources need review.")
        result.extend(extra)
    if any(not valid(row, speaker, owner, game) for row in result):
        raise ValueError("A healer’s sign discussion lost its actual source.")
    return list({row["uid"]: row for row in result}.values())


def book(cat):
    value = (cat.history.beginning or {}).get(KEY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("records"), list)
    ):
        raise ValueError(
            "The healer consultation history needs review. Its original data was preserved."
        )
    seen = set()
    for row in value["records"]:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("source"), dict)
            or row.get("id") != social_news.seal(row["source"])
            or row["id"] in seen
            or cat.ID
            not in (row["source"].get("speaker"), row["source"].get("listener"))
            or not isinstance(row.get("fact"), dict)
            or not isinstance(row.get("text"), str)
        ):
            raise ValueError(
                "A recorded healer consultation needs review. Its original data was preserved."
            )
        seen.add(row["id"])
    return deepcopy(value)


def prepare(event, speaker, listener, owner, game, rng):
    event._ww_omen_consultation = None
    if event.event_id != EVENT:
        return True
    choices = []
    prior = book(speaker)["records"]
    for row in sources(speaker, owner, game):
        if row["private"] and (
            speaker is game.clan.your_cat or not social_news.confides(speaker, listener)
        ):
            continue
        source = dict(
            world=str(game.clan.name),
            speaker=speaker.ID,
            listener=listener.ID,
            fact=row["uid"],
        )
        identity = social_news.seal(source)
        if not any(old["id"] == identity for old in prior):
            choices.append((row, source, identity))
    if not choices:
        return False
    newest = max(row["tick"] for row, _, _ in choices)
    row, source, identity = rng.choice(
        [choice for choice in choices if choice[0]["tick"] == newest]
    )
    description = escape(row["description"])
    if row["firsthand"]:
        account = (
            "m_c describes a sign {PRONOUN/m_c/subject} saw: "
            if row["kind"] == "physical_sign"
            else "m_c recounts a dream {PRONOUN/m_c/subject} received: "
        )
    else:
        originator = owner.all_cats[row["source"]["originator"]]
        account = (
            "m_c passes on a report from "
            + escape(str(originator.name))
            + ", making clear that this is an account rather than something "
            + "{PRONOUN/m_c/subject} witnessed: "
        )
    event.text = (
        "m_c visits o_c_n to compare an account with n_c:0, a medicine cat there. "
        + account
        + description
        + " The two discuss possible meanings without claiming certainty."
    )
    event._ww_omen_consultation = dict(
        id=identity,
        source=source,
        tick=social_news.tick(game),
        fact=deepcopy(row),
        text=event.text,
    )
    return True


def remember(event, game):
    row = getattr(event, "_ww_omen_consultation", None)
    participants = getattr(event, "_ww_foreign_short", None)
    if row is None or participants is None:
        return
    row = deepcopy(row)
    row["text"] = event.text
    speaker, listener = participants
    for cat in participants:
        value = book(cat)
        if not any(old["id"] == row["id"] for old in value["records"]):
            value["records"].append(deepcopy(row))
            history_beginning(cat)[KEY] = value
    date = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    changed = learn(
        listener,
        ("omen:" + row["fact"]["uid"],),
        date.moon,
        "omen-consultation:" + row["id"],
        dict(
            method="heard from healer",
            speaker=speaker.ID,
            listener=listener.ID,
            description=row["fact"]["description"],
            private=row["fact"]["private"],
            firsthand=False,
            source=deepcopy(row["fact"]["source"]),
        ),
    )
    if not changed:
        raise ValueError("The discussed sign could not be recorded for its listener.")


def details(event):
    row = getattr(event, "_ww_omen_consultation", None)
    return (
        {}
        if row is None
        else dict(
            omen_consultation=row["id"],
            private=row["fact"]["private"],
            firsthand=row["fact"]["firsthand"],
        )
    )

from copy import deepcopy
from hashlib import sha256

from . import social_news as news
from .hearing_jurisdiction import current_group

EVENT = "gen_death_curious_any1"
LEADER = "gen_death_curious_anylead1"
EVENTS = frozenset((EVENT, LEADER))
MARKER = "_ww_origin_search_review"
SOURCES = {
    EVENT: (
        "m_c snuck out of camp, intending to discover more about {PRONOUN/m_c/poss} origins. After a long morning search, c_n found {PRONOUN/m_c/poss} cooling body.",
        "Curiosity killed this cat.",
    ),
    LEADER: (
        "m_c snuck out of camp to investigate {PRONOUN/m_c/poss} origins. {PRONOUN/m_c/subject/CAP} returned in the morning, haggard and haunted.",
        "Curiosity killed m_c.",
    ),
}
TEXT = (
    "m_c wonders whether a search could reveal more about {PRONOUN/m_c/poss} origins."
)


def normalize(event):
    source = SOURCES.get(event.event_id)
    if (
        source is None
        or event.text_template != source[0]
        or event.m_c.get("dies") is not True
        or event.m_c.get("age")
        != (
            ["young adult"]
            if event.event_id == LEADER
            else ["adolescent", "young adult"]
        )
        or event.m_c.get("status")
        != (
            ["leader"] if event.event_id == LEADER else ["-kitten", "-leader", "-elder"]
        )
        or event.m_c.get("backstory") != ["abandoned1", "abandoned2", "abandoned3"]
        or event.tags != (["some_lives"] if event.event_id == LEADER else [])
        or event.history != [dict(cats=["m_c"], death=source[1])]
        or any(
            getattr(event, key, None)
            for key in (
                "r_c",
                "sub_type",
                "injury",
                "new_cat_attributes",
                "new_accessory",
                "relationships",
                "outsider",
                "other_clan",
                "supplies",
                "new_gender",
                "future_event",
                "exclude_involved",
            )
        )
    ):
        return False
    event.m_c = dict(event.m_c, dies=False)
    event.history = []
    event.tags = [tag for tag in event.tags if tag != "some_lives"]
    event.text = event.text_template = TEXT
    setattr(event, MARKER, sha256(source[0].encode()).hexdigest())
    return True


def reviewed(event):
    return (
        event.event_id in EVENTS
        and getattr(event, MARKER, None)
        == sha256(SOURCES[event.event_id][0].encode()).hexdigest()
        and event.text_template == TEXT
        and event.m_c.get("dies") is False
        and not event.history
    )


def valid(row):
    if (
        not isinstance(row, dict)
        or set(row)
        != {
            "schema",
            "event",
            "world",
            "actor",
            "group",
            "tick",
            "short",
            "ground",
            "incident",
            "decision",
            "seal",
        }
        or type(row["schema"]) is not int
        or row["schema"] != 1
        or not isinstance(row["event"], str)
        or row["event"] not in EVENTS
        or any(
            not isinstance(row[key], str) or not row[key]
            for key in ("world", "actor", "group")
        )
        or type(row["tick"]) is not int
        or row["tick"] < 0
        or type(row["short"]) is not bool
        or not isinstance(row["ground"], dict)
        or row["ground"].get("world") != row["world"]
        or row["ground"].get("group") != row["group"]
        or row["ground"].get("tick") != row["tick"]
        or row["decision"] is not None
        and (not isinstance(row["decision"], str) or not row["decision"])
    ):
        return False
    incident = row["incident"]
    if incident is not None:
        if (
            not isinstance(incident, dict)
            or set(incident) != {"kind", "animal", "warning", "condition", "text"}
            or not row["short"]
            or not isinstance(incident["kind"], str)
            or incident["kind"] not in ("slip", "predator")
            or not isinstance(incident["condition"], str)
            or incident["condition"] not in ("scrapes", "sprain")
            or not isinstance(incident["text"], str)
            or not incident["text"]
        ):
            return False
        if incident["kind"] == "slip":
            if (
                incident["animal"] is not None
                or incident["warning"] is not None
                or not row["ground"].get("sources")
                or not any(
                    row["ground"].get(key) is True for key in ("wet", "frozen", "snow")
                )
            ):
                return False
        else:
            warning = incident["warning"]
            if (
                not isinstance(incident["animal"], str)
                or incident["animal"] not in ("fox", "badger", "dog")
                or not isinstance(warning, dict)
                or warning.get("animal") != incident["animal"]
                or type(warning.get("tick")) is not int
                or not 0 <= row["tick"] - warning["tick"] <= 4
            ):
                return False
    return row["seal"] == news.seal(
        {key: value for key, value in row.items() if key != "seal"}
    )


def prepare(cat, event, owner, game, rng, *, short=False, decision=None):
    from .ground_conditions import snapshot
    from . import wildlife_sightings as wildlife

    group = current_group(cat, game.clan)
    ground = snapshot(game, group, cat)
    incident = None

    if str(getattr(game.clan, "game_mode", "")) != "classic":
        habitat = wildlife.habitat(cat, game)
        animals = wildlife.animals(" ".join(habitat["predators"])) if habitat else ()
        for animal in ("fox", "badger", "dog"):
            warning = (
                wildlife.warning(animal, cat, owner, game)
                if animal in animals
                else None
            )
            if warning is None or "scrapes" in cat.injuries:
                continue
            if rng.random() < 0.02:
                action = {
                    "fox": "a fox bursts from cover and gives chase",
                    "badger": "a badger lunges across the path",
                    "dog": "a dog charges along the path",
                }[animal]
                incident = dict(
                    kind="predator",
                    animal=animal,
                    warning=deepcopy(warning),
                    condition="scrapes",
                    text=f"On a path leading out of Clan territory, {action}. {cat.name} escapes through thorny cover, scraping their legs.",
                )
                break
        if (
            incident is None
            and "sprain" not in cat.injuries
            and ground["sources"]
            and any(ground[key] for key in ("wet", "frozen", "snow"))
            and rng.random() < 0.12
        ):
            surface = (
                "snow-covered"
                if ground["snow"]
                else "frozen"
                if ground["frozen"]
                else "rain-soaked"
            )
            incident = dict(
                kind="slip",
                animal=None,
                warning=None,
                condition="sprain",
                text=f"On the {surface} ground near the Clan boundary, {cat.name} loses their footing and twists a foreleg.",
            )
    if incident is not None:
        cat.get_injured(incident["condition"], event_triggered=True, lethal=False)
        if incident["condition"] not in cat.injuries:
            raise ValueError("The search incident did not retain its actual condition.")
        short = True
    row = dict(
        schema=1,
        event=event,
        world=str(game.clan.name),
        actor=cat.ID,
        group=group,
        tick=news.tick(game),
        short=bool(short or event == LEADER),
        ground=ground,
        incident=incident,
        decision=decision,
    )
    row["seal"] = news.seal(row)
    if not valid(row):
        raise ValueError("The origin-search departure cannot be recorded.")
    return row


def short_text(cat, source):
    incident = source["incident"]
    ground = source["ground"]
    if incident is not None:
        return (
            incident["text"]
            + f" {cat.name} turns back to the Clan and asks for care instead of continuing the search."
        )
    if ground.get("snow") or ground.get("frozen"):
        return f"{cat.name} checks the paths near the Clan boundary, but the wintry footing makes a longer search unwise. They return without finding a clear lead about their origins."
    if ground.get("wet"):
        return f"{cat.name} checks the paths near the Clan boundary, then turns back from the wet, slippery ground. Their questions about their origins are still unanswered."
    return f"{cat.name} looks for clues about their origins near the Clan boundary, then returns without finding a clear answer."

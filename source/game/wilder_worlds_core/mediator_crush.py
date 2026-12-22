from copy import deepcopy
from functools import wraps

from . import social_news as news
from .hearing_jurisdiction import current_group
from .services import history_beginning, rank

EVENT = "gen_misc_any_mediatortoadult"
KEY = "ww_mediator_confidences"
FIELD = "ww_mediator_confidence"
FIELDS = {
    "schema",
    "world",
    "tick",
    "group",
    "event",
    "mediator",
    "speaker",
    "crush",
    "names",
    "id",
}


def valid(row):
    return (
        isinstance(row, dict)
        and set(row) == FIELDS
        and type(row["schema"]) is int
        and row["schema"] == 1
        and row["event"] == EVENT
        and type(row["tick"]) is int
        and row["tick"] >= 0
        and all(
            isinstance(row[key], str) and row[key]
            for key in ("world", "group", "mediator", "speaker", "crush", "id")
        )
        and len({row["mediator"], row["speaker"], row["crush"]}) == 3
        and isinstance(row["names"], dict)
        and set(row["names"]) == {row["mediator"], row["speaker"], row["crush"]}
        and all(isinstance(name, str) and name for name in row["names"].values())
        and row["id"]
        == news.seal({key: value for key, value in row.items() if key != "id"})
    )


def book(cat):
    value = (cat.history.beginning or {}).get(KEY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("records"), list)
        or any(
            not valid(row) or cat.ID not in (row["mediator"], row["speaker"])
            for row in value["records"]
        )
    ):
        raise ValueError("The saved mediator confidences need review.")
    return value


def named(event):
    return event.event_id == EVENT


def present(cat, owner, game):
    from .childhood import present as in_camp
    from .recovery_moments import contagious

    return (
        in_camp(cat, owner, game)
        and not contagious(cat)
        and not cat.status.is_shunned(cat.status.group_ID)
    )


def bind(event, owner, game):
    event._ww_mediator_confidence = None
    mediator, speaker = event.main_cat, event.random_cat
    group = current_group(mediator, game.clan) if mediator is not None else None
    if (
        mediator is None
        or speaker is None
        or mediator is speaker
        or group is None
        or rank(mediator) not in ("mediator", "mediator apprentice")
        or current_group(speaker, game.clan) != group
        or not present(mediator, owner, game)
        or not present(speaker, owner, game)
        or not news.confides(speaker, mediator)
        or event.new_cat_attributes
    ):
        return False
    willingness = mediator.relationships.get(speaker.ID)
    if willingness is not None and (willingness.like < 0 or willingness.trust < 0):
        return False
    if mediator is game.clan.your_cat and not news.eligible(
        speaker, mediator, owner, game
    ):
        return False
    from .young_parenthood import flirt_allowed
    from .player_crushes import selected

    chosen = (
        set(selected(speaker, owner.all_cats))
        if speaker is game.clan.your_cat
        else None
    )
    pool = []
    for identifier, relationship in speaker.relationships.items():
        target = owner.all_cats.get(identifier)
        if (
            target is None
            or target is mediator
            or target.faded
            or target.ID in speaker.mate
            or speaker.ID in target.mate
            or current_group(target, game.clan) != group
            or relationship.romance < 20
            or chosen is not None
            and identifier not in chosen
            or not flirt_allowed(speaker, target)
        ):
            continue
        pool.append(target)
    if not pool:
        return False
    pool.sort(key=lambda cat: (-speaker.relationships[cat.ID].romance, cat.ID))
    target = pool[0]
    source = dict(
        schema=1,
        world=str(game.clan.name),
        tick=news.tick(game),
        group=group,
        event=EVENT,
        mediator=mediator.ID,
        speaker=speaker.ID,
        crush=target.ID,
        names={cat.ID: str(cat.name) for cat in (mediator, speaker, target)},
    )
    source["id"] = news.seal(source)
    if not valid(source):
        raise ValueError("The mediator conversation lost its actual participants.")
    for cat in (mediator, speaker):
        if any(row["id"] == source["id"] for row in book(cat)["records"]):
            return False

    event.new_cats.append([target])
    if target.ID not in event.all_involved_cat_ids:
        event.all_involved_cat_ids.append(target.ID)
    event.text = (
        "r_c asks m_c for a private word and confides that "
        "{PRONOUN/r_c/subject} {VERB/r_c/have/has} feelings for n_c:0. "
        "m_c listens without involving n_c:0 in the conversation. "
        "r_c feels more comfortable after talking through {PRONOUN/r_c/poss} feelings."
    )
    event.relationships = deepcopy(event.relationships)
    for change in event.relationships:
        if "log" in change and "cats_from" in change["log"]:
            change["log"]["cats_from"] = (
                "cat_to listened while cat_from shared a personal concern in private."
            )
    event._ww_mediator_confidence = source
    return True


def fact(row):
    origin = dict(
        kind="mediator_confidence",
        world=row["world"],
        source=row["id"],
        speaker=row["speaker"],
        listener=row["mediator"],
        subject=row["crush"],
    )
    return dict(
        schema=1,
        uid=news.seal(origin),
        origin=origin,
        world=row["world"],
        kind="confidence",
        private=True,
        tick=row["tick"],
        actors=[row["speaker"], row["crush"]],
        title="A confidence about romantic feelings",
        statement="I have feelings for "
        + row["names"][row["crush"]]
        + ". I wanted to talk them through privately.",
        source_text="These are my own feelings, shared with you in confidence.",
        chain=[],
        firsthand=True,
        topic="mediator_confidence",
        subject=row["crush"],
    )


def confidences(speaker, player, owner, game):
    result = []
    for row in book(speaker)["records"]:
        if (
            row["speaker"] == speaker.ID
            and row["mediator"] == player.ID
            and row["world"] == str(game.clan.name)
            and 0 <= news.tick(game) - row["tick"] <= news.MAX_NEWS_AGE
        ):
            value = fact(row)
            if news.valid(value, game, owner):
                result.append(value)
    return result


def attach(event, published, owner, game):
    row = getattr(event, "_ww_mediator_confidence", None)
    if row is None:
        return
    if (
        not valid(row)
        or row["world"] != str(game.clan.name)
        or row["tick"] != news.tick(game)
        or row["mediator"] != event.main_cat.ID
        or row["speaker"] != event.random_cat.ID
    ):
        raise ValueError("The private mediator account changed before publication.")
    mediator, speaker = event.main_cat, event.random_cat
    for cat in (mediator, speaker):
        value = deepcopy(book(cat))
        value["records"].append(deepcopy(row))
        history_beginning(cat)[KEY] = value
    fields = deepcopy(getattr(published, "_ww_event_unknown_fields", {}))
    fields[FIELD] = deepcopy(row)
    published._ww_event_unknown_fields = fields
    event._ww_mediator_crush_published = published
    if game.clan.your_cat is mediator:
        value = fact(row)
        if not news.knows(mediator, value["uid"]) and not news.heard(
            speaker, mediator, owner, game, value
        ):
            raise ValueError("The personally heard confidence could not be retained.")


def boundary(original, owner, game, rng):
    @wraps(original)
    def execute(event, *args, **kwargs):
        if not named(event):
            return original(event, *args, **kwargs)
        from .leadership_journey import savepoint

        with savepoint(owner, game, rng):
            event._ww_mediator_crush_published = None
            result = original(event, *args, **kwargs)
            published = getattr(event, "_ww_mediator_crush_published", None)
            if (
                published is not None
                and game.clan.your_cat not in (event.main_cat, event.random_cat)
                and published in game.cur_events_list
            ):
                game.cur_events_list.remove(published)
            return result

    return execute

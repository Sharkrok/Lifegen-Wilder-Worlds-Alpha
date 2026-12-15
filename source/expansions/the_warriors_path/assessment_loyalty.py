from copy import deepcopy
import random

from wilder_worlds_core import social_news as news, social_news_ui as ui
from wilder_worlds_core.services import history_beginning, rank
from wilder_worlds_core.hearing_jurisdiction import current_group, official
from .assessment_acquaintance import BOOK as ENCOUNTERS, valid_source

KEY = "ww_training_greeting_reports"


def read(cat):
    value = (cat.history.beginning or {}).get(KEY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("records"), list)
    ):
        raise ValueError("The saved training greeting reports need review.")
    return value


def valid(row):
    source = row.get("source") if isinstance(row, dict) else None
    return (
        isinstance(source, dict)
        and set(source)
        == {"encounter", "reporter", "leader", "report", "tick", "saw", "identified"}
        and valid_source(source["encounter"])
        and source["reporter"] == source["encounter"]["assessor"]
        and isinstance(source["leader"], str)
        and bool(source["leader"])
        and isinstance(source["report"], str)
        and bool(source["report"])
        and type(source["tick"]) is int
        and source["tick"] >= source["encounter"]["tick"]
        and type(source["saw"]) is bool
        and type(source["identified"]) is bool
        and row.get("id") == news.seal(source)
        and row.get("response") in (None, "friendship", "boundary", "practice")
    )


def on_report(learner, assessor, leader, receipt, owner, game):
    if (
        receipt["source"]["recipient_role"] != "leader"
        or learner is not game.clan.your_cat
        or rank(leader) != "leader"
    ):
        return ""
    records = (assessor.history.beginning or {}).get(ENCOUNTERS, {}).get("records", [])
    from . import activities

    booking = next(
        (
            item
            for item in (activities.current(game) or {}).get("personal_outings", [])
            if item["id"] == receipt["source"]["account"]["origin"]["record"]
        ),
        None,
    )
    actual = (
        (booking or {})
        .get("assessment_result", {})
        .get("acquaintance_encounter", {})
        .get("source")
    )
    if not valid_source(actual):
        return ""
    encounter = next(
        (
            row
            for row in records
            if row.get("source") == actual
            and row["source"]["learner"] == learner.ID
            and row["source"]["tick"] == receipt["source"]["account"]["origin"]["tick"]
            and row["source"]["assessor"] == assessor.ID
            and row.get("seal")
            == news.seal({key: value for key, value in row.items() if key != "seal"})
        ),
        None,
    )
    if encounter is None or not valid_source(encounter["source"]):
        return ""
    source = dict(
        encounter=deepcopy(encounter["source"]),
        reporter=assessor.ID,
        leader=leader.ID,
        report=receipt["id"],
        tick=news.tick(game),
        saw=encounter["saw"],
        identified=encounter["identified"],
    )
    row = dict(id=news.seal(source), source=source, response=None)
    if not valid(row):
        raise ValueError("The reported training greeting could not be retained.")
    for cat in (learner, leader):
        book = deepcopy(read(cat))
        if any(not valid(old) for old in book["records"]):
            raise ValueError("The saved training greeting reports need review.")
        if not any(old["id"] == row["id"] for old in book["records"]):
            book["records"].append(deepcopy(row))
        history_beginning(cat)[KEY] = book
    target = (
        source["encounter"]["visitor_name"]
        if source["identified"]
        else "a cat from outside the Clan"
    )
    basis = (
        "saw you greeting "
        if source["saw"]
        else "heard your account of stopping to greet "
    )
    return (
        f" {assessor.name} also tells {leader.name} that they "
        + basis
        + target
        + ". They do not repeat your private conversation. You can discuss the stop with your leader in camp."
    )


def offer(speaker, player, owner, game):
    from .assessment_reports import present

    if (
        player is not game.clan.your_cat
        or not present(player, owner, game)
        or not present(speaker, owner, game)
    ):
        return None
    for row in reversed(read(player)["records"]):
        if not valid(row):
            raise ValueError("The saved training greeting reports need review.")
        source = row["source"]
        encounter = source["encounter"]
        if (
            row["response"] is not None
            or source["leader"] != speaker.ID
            or encounter["learner"] != player.ID
            or encounter["world"] != str(game.clan.name)
            or not 0 <= news.tick(game) - source["tick"] <= news.MAX_NEWS_AGE
            or current_group(player, game.clan) != encounter["group"]
            or official(owner, game.clan, encounter["group"], "leader") is not speaker
            or rank(speaker) != "leader"
            or not any(old == row for old in read(speaker)["records"])
        ):
            continue
        return dict(
            mode="training_greeting",
            record=row["id"],
            speaker=speaker.ID,
            listener=player.ID,
            tick=news.tick(game),
            label="About the stop during my training hunt...",
        )
    return None


def resolve(speaker, player, owner, game, offered):
    if offer(speaker, player, owner, game) != offered:
        return None
    return next(
        (row for row in read(player)["records"] if row["id"] == offered["record"]), None
    )


def open_topic(speaker, player, owner, game, offered):
    row = resolve(speaker, player, owner, game, offered)
    if row is None:
        return dict(
            block={
                ui.META: {},
                "intro": ["That training report is no longer available."],
            },
            actors=[],
        )
    source = row["source"]
    encounter = source["encounter"]
    assessor = owner.all_cats.get(source["reporter"])
    reporter = str(assessor.name) if assessor is not None else "Your assessor"
    target = (
        encounter["visitor_name"]
        if source["identified"]
        else "a cat from outside the Clan"
    )
    basis = (
        "saw you greet " if source["saw"] else "says you reported stopping to greet "
    )
    intro = (
        f"{speaker.name} refers to the report from {reporter}: “"
        + reporter
        + " "
        + basis
        + target
        + ". What did that stop mean for your work here?” The question concerns the greeting, not what you discussed privately."
    )
    block = {
        ui.META: dict(lesson=deepcopy(offered), lesson_completed=False),
        "intro": [intro],
        "intro_choices": {
            "friendship": ui.choice(
                "Explain that caring about an old friend does not change my commitment to the Clan.",
                "friendship",
            ),
            "boundary": ui.choice(
                "Explain the stop, but keep my friend’s personal matters private.",
                "boundary",
            ),
            "practice": ui.choice(
                "Ask to review my actual hunting work and next training goal.",
                "practice",
            ),
        },
        "friendship": [
            f"You explain your friendship and your commitment to the Clan. {speaker.name} acknowledges that a friendship alone does not decide your loyalty; your actions and Clan work matter."
        ],
        "boundary": [
            f"You explain the brief stop without repeating a confidence. {speaker.name} accepts that distinction and asks you to keep your assigned work and return time in mind."
        ],
        "practice": [
            f"You ask {speaker.name} to consider your recorded hunting work. You agree to discuss the assessor’s actual feedback and your next practice goal, rather than treating a greeting as proof of disloyalty."
        ],
    }
    return dict(block=block, actors=[speaker.ID, player.ID])


def apply(dialogue, scene, block, owner, game):
    meta = block[ui.META]
    if scene not in ("friendship", "boundary", "practice") or meta.get(
        "lesson_completed"
    ):
        return
    leader, player = dialogue.cat, dialogue.you
    row = resolve(leader, player, owner, game, meta.get("lesson"))
    if row is None:
        return
    from wilder_worlds_core.leadership_journey import savepoint, change
    from wilder_worlds_core.life_events import brook_record_life

    with savepoint(owner, game, random):
        for cat in (leader, player):
            book = deepcopy(read(cat))
            stored = next(item for item in book["records"] if item["id"] == row["id"])
            stored["response"] = scene
            history_beginning(cat)[KEY] = book
        words = block[scene][0]
        change(player, leader, (("trust", 1), ("comfort", 1)), words)
        change(leader, player, (("trust", 1),), words)
        brook_record_life(
            [leader, player],
            int(game.clan.age),
            str(game.clan.name),
            "Training-hunt report discussion",
            words,
            dict(private=True, ww_tick=news.tick(game), source=row["id"]),
            key="training-greeting-discussion|" + row["id"],
            recipients=[leader.ID, player.ID],
        )
    meta["lesson_completed"] = True
    from scripts.game_structure.game.switches import Switch, switch_set_value

    switch_set_value(Switch.saved_clan, False)

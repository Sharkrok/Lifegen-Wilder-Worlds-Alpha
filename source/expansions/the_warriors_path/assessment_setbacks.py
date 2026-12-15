from copy import deepcopy
import random

from wilder_worlds_core import social_news as news, social_news_ui as ui
from wilder_worlds_core.services import history_beginning
from wilder_worlds_core.hearing_jurisdiction import current_group

KEY = "ww_assessment_setbacks"
CASE = "recover_disturbed_hunt"
REPLIES = ("acknowledge", "apologise", "blame", "explain", "leave")


def valid(source):
    return (
        isinstance(source, dict)
        and set(source)
        == {
            "schema",
            "world",
            "group",
            "tick",
            "booking",
            "learner",
            "helper",
            "assessor",
            "names",
            "choices",
            "blamed",
            "passed",
            "outcome",
            "id",
        }
        and type(source["schema"]) is int
        and source["schema"] == 1
        and all(
            isinstance(source[key], str) and source[key]
            for key in (
                "world",
                "group",
                "booking",
                "learner",
                "helper",
                "assessor",
                "outcome",
                "id",
            )
        )
        and len({source["learner"], source["helper"], source["assessor"]}) == 3
        and type(source["tick"]) is int
        and source["tick"] >= 0
        and type(source["blamed"]) is bool
        and type(source["passed"]) is bool
        and isinstance(source["choices"], list)
        and any(
            row.get("stage") == "disturbed"
            for row in source["choices"]
            if isinstance(row, dict)
        )
        and all(
            isinstance(row, dict)
            and isinstance(row.get("stage"), str)
            and isinstance(row.get("choice"), str)
            and isinstance(row.get("account"), str)
            for row in source["choices"]
        )
        and source["blamed"]
        == any(
            (row["stage"], row["choice"])
            in (("disturbed", "blame"), ("debrief", "excuse"))
            for row in source["choices"]
        )
        and isinstance(source["names"], dict)
        and set(source["names"])
        == {source["learner"], source["helper"], source["assessor"]}
        and all(isinstance(name, str) and name for name in source["names"].values())
        and source["id"]
        == news.seal({key: value for key, value in source.items() if key != "id"})
    )


def read(cat):
    value = (cat.history.beginning or {}).get(
        KEY, dict(schema=1, incidents=[], talks=[])
    )
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("incidents"), list)
        or not isinstance(value.get("talks"), list)
        or any(
            not valid(row) or cat.ID not in (row["learner"], row["helper"])
            for row in value["incidents"]
        )
    ):
        raise ValueError("The saved hunting-setback conversations need review.")
    sources = {row["id"]: row for row in value["incidents"]}
    seen = set()
    if len(sources) != len(value["incidents"]):
        raise ValueError("A hunting-setback source was saved more than once.")
    for row in value["talks"]:
        if (
            not isinstance(row, dict)
            or set(row)
            != {"source", "tick", "player", "speaker", "reply", "text", "changes"}
            or row.get("reply") not in REPLIES
            or row.get("source") not in sources
            or row["source"] in seen
            or not isinstance(row.get("text"), str)
            or not isinstance(row.get("changes"), dict)
            or type(row.get("tick")) is not int
            or row["tick"] < 0
            or not isinstance(row.get("player"), str)
            or not isinstance(row.get("speaker"), str)
        ):
            raise ValueError("A completed hunting-setback conversation needs review.")
        source = sources[row["source"]]
        if {row["player"], row["speaker"]} != {
            source["learner"],
            source["helper"],
        } or row["tick"] < source["tick"]:
            raise ValueError(
                "The hunting-setback response lost its actual participants or date."
            )
        seen.add(row["source"])
    return value


def record(row, result, owner, game):
    if row["case"] != CASE or not any(
        step["stage"] == "disturbed" for step in row["log"]
    ):
        return
    plan = row["plan"]
    ids = [plan["actor"], plan.get("helper_id"), plan["assessor"]]
    if len(set(ids)) != 3 or any(
        identifier not in owner.all_cats for identifier in ids
    ):
        raise ValueError("The disturbed hunt lost its actual participants.")
    source = dict(
        schema=1,
        world=str(game.clan.name),
        group=plan["group"],
        tick=plan["tick"],
        booking=row["booking"],
        learner=ids[0],
        helper=ids[1],
        assessor=ids[2],
        names={identifier: str(owner.all_cats[identifier].name) for identifier in ids},
        choices=deepcopy(row["log"]),
        blamed=row["evidence"].get("peer_blame", 0) > 0,
        passed=result["passed"],
        outcome=result["outcome"],
    )
    source["id"] = news.seal(source)
    if not valid(source):
        raise ValueError("The hunting disturbance lost its witnessed choices.")
    for identifier in ids[:2]:
        cat = owner.all_cats[identifier]
        value = deepcopy(read(cat))
        if not any(old["id"] == source["id"] for old in value["incidents"]):
            value["incidents"].append(deepcopy(source))
            history_beginning(cat)[KEY] = value


def offer(speaker, player, owner, game):
    from .activity_conversation import available
    from wilder_worlds_core.recovery_moments import contagious

    if not available(speaker, player, owner, game) or any(
        contagious(cat) for cat in (speaker, player)
    ):
        return None
    for source in reversed(read(player)["incidents"]):
        if (
            {speaker.ID, player.ID} != {source["learner"], source["helper"]}
            or source["world"] != str(game.clan.name)
            or not 0 <= news.tick(game) - source["tick"] <= news.MAX_NEWS_AGE
            or any(
                current_group(cat, game.clan) != source["group"]
                for cat in (speaker, player)
            )
            or source not in read(speaker)["incidents"]
        ):
            continue
        if any(row["source"] == source["id"] for row in read(player)["talks"]):
            return None
        return dict(
            mode="hunting_setback",
            record=source["id"],
            speaker=speaker.ID,
            listener=player.ID,
            label="About the disturbed hunt...",
            signature=news.seal(
                dict(
                    world=id(game.clan),
                    tick=news.tick(game),
                    source=source,
                    speaker=speaker.ID,
                    listener=player.ID,
                )
            ),
        )
    return None


def resolve(speaker, player, owner, game, ticket):
    if not isinstance(ticket, dict) or offer(speaker, player, owner, game) != ticket:
        return None
    return next(
        (row for row in read(player)["incidents"] if row["id"] == ticket["record"]),
        None,
    )


def open_topic(speaker, player, owner, game, ticket):
    source = resolve(speaker, player, owner, game, ticket)
    if source is None:
        return dict(
            block={ui.META: {}, "intro": ["We can’t revisit that hunt right now."]},
            actors=[],
        )
    learner = player.ID == source["learner"]
    text = (
        source["names"][source["helper"]]
        + " recalls disturbing the bird during your hunt. "
        if learner
        else source["names"][source["learner"]]
        + " remembers the bird that your footsteps disturbed. "
    )
    text += (
        "The apprentice snapped about the interruption."
        if source["blamed"]
        else "The apprentice went on to look for another opportunity."
    )
    options = {"leave": ui.choice("Leave the subject alone.", "leave")}
    if learner:
        options["acknowledge"] = ui.choice(
            "Acknowledge that losing one bird was a setback, not the whole hunt.",
            "acknowledge",
        )
        if source["blamed"]:
            options["apologise"] = ui.choice(
                "Apologise for snapping and blaming them.", "apologise"
            )
        options["blame"] = ui.choice("Insist that they spoiled the hunt.", "blame")
    else:
        options["apologise"] = ui.choice(
            "Apologise for disturbing the stalk.", "apologise"
        )
        options["explain"] = ui.choice(
            "Explain that the disturbance was accidental.", "explain"
        )
    block = {
        ui.META: dict(
            lesson=deepcopy(ticket), setback_finished=False, lesson_action=True
        ),
        "intro": [text],
        "intro_choices": options,
    }
    for key in options:
        block[key] = ["[Continuing the conversation.]"]
    return dict(block=block, actors=[source["learner"], source["helper"]])


def apply(dialogue, scene, block, owner, game):
    meta = block[ui.META]
    if meta.get("setback_finished") or scene not in REPLIES:
        return
    speaker, player = dialogue.cat, dialogue.you
    from integration.quarter_moon.acute_boundary import world_lock
    from wilder_worlds_core.leadership_journey import savepoint, change
    from wilder_worlds_core.life_events import brook_record_life
    from scripts.event_class import Single_Event

    with world_lock(game), savepoint(owner, game, random):
        source = resolve(speaker, player, owner, game, meta["lesson"])
        if source is None:
            raise ValueError(
                "The cats or the hunting-setback conversation have changed. Review it again."
            )
        available = open_topic(speaker, player, owner, game, meta["lesson"])["block"][
            "intro_choices"
        ]
        if scene not in available:
            raise ValueError("Choose one of the current replies about the hunt.")
        learner = player.ID == source["learner"]
        changes = {}
        if scene == "leave":
            text = "You leave the disturbed hunt in the past without discussing it further."
        elif scene == "blame":
            text = (
                str(speaker.name)
                + " draws back as you blame them for the whole hunt. The disagreement remains."
            )
            changes[speaker.ID] = change(
                speaker, player, (("trust", -1), ("comfort", -1)), text
            )
        elif scene == "apologise":
            edge = speaker.relationships.get(player.ID)
            chance = 0.65 + (0.15 if edge is not None and edge.trust >= 40 else 0)
            if str(speaker.personality.trait) in (
                "vengeful",
                "stubborn",
                "abrasive",
                "strict",
            ):
                chance -= 0.2
            accepted = random.random() < chance
            text = (
                str(speaker.name)
                + " accepts your apology. You agree to be more careful with one another."
                if accepted
                else str(speaker.name)
                + " hears your apology but still needs time to settle their feelings."
            )
            changes[speaker.ID] = change(
                speaker,
                player,
                (("trust", 1),) if accepted else (("respect", 1),),
                text,
            )
            changes[player.ID] = change(
                player,
                speaker,
                (("comfort", 1),) if accepted else (("respect", 1),),
                text,
            )
        else:
            text = (
                str(speaker.name)
                + " agrees that the lost bird did not determine every later attempt. You talk about continuing after a setback."
                if learner
                else str(speaker.name)
                + " listens as you explain the accidental disturbance. You agree to give future hunters more room."
            )
            for one, two in ((speaker, player), (player, speaker)):
                changes[one.ID] = change(one, two, (("respect", 1),), text)
        text += " The assessment result and any catches remain as originally recorded."
        saved = dict(
            source=source["id"],
            tick=news.tick(game),
            player=player.ID,
            speaker=speaker.ID,
            reply=scene,
            text=text,
            changes=changes,
        )
        for cat in (speaker, player):
            value = deepcopy(read(cat))
            value["talks"].append(deepcopy(saved))
            history_beginning(cat)[KEY] = value
        if scene != "leave":
            brook_record_life(
                [speaker, player],
                game.clan.age,
                str(game.clan.name),
                "A hunting setback revisited",
                text,
                dict(
                    private=True,
                    ww_tick=news.tick(game),
                    source=source["id"],
                    response=scene,
                    relationship_changes=changes,
                ),
                key="hunting-setback|" + source["id"],
                recipients=[speaker.ID, player.ID],
                observers=[speaker.ID, player.ID],
            )
            game.cur_events_list.append(
                Single_Event(text, ["misc", "relation"], [speaker.ID, player.ID])
            )
        from scripts.game_structure.game.switches import Switch, switch_set_value

        switch_set_value(Switch.saved_clan, False)
    block[scene] = [text]
    block.pop(scene + "_choices", None)
    meta["setback_finished"] = True

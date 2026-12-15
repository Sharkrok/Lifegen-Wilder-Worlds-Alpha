from html import escape
import json

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core import clan_relations, clan_wars
from wilder_worlds_core.expedition_archive import NEWS_FIELD

from .social import effect_text, log_exchange, relationship
from .state import KEY, NEWS_HEADING, NO_PUBLIC_NEWS, player_group


CAPABILITY = "beyond-the-borders.expedition-gathering-reports"
COMMISSION = "beyond-the-borders.gathering-commission"
COMMISSION_THANKS = {
    "path_cleared": "reopening the shared path",
    "foxes_driven_off": "getting the foxes away from the shared path",
    "badger_driven_off": "clearing the shared bend",
    "commission_border_agreement": "settling which markers both Clans should use",
}
UNSETTLED_TALKS = {
    "talks_inconclusive",
    "marker_witnesses_requested",
    "marker_review_inconclusive",
}


def _receipts(world):
    value = getattr(world, NEWS_FIELD, {})
    if not isinstance(value, dict) or any(
        not isinstance(key, str)
        or not isinstance(groups, list)
        or not groups
        or any(not isinstance(group, str) or not group for group in groups)
        or len(groups) != len(set(groups))
        for key, groups in value.items()
    ):
        raise ValueError("Saved expedition announcements need review")
    return dict(value)


def _delegate(rows):
    return next(
        (row for role in ("leader", "deputy") for row in rows if row["role"] == role),
        rows[0],
    )


def _answer(owner, game, speaker, respondent, group, neighbor, status):
    first = owner.all_cats[speaker["id"]]
    second = owner.all_cats[respondent["id"]]
    guarded = (
        clan_wars.at_war_with(game.clan, group, neighbor)
        or clan_relations.score(game.clan, group, neighbor) < 6
    )
    if guarded:
        reply = f"{respondent['name']} asks both Clans' patrols to keep their distance at the boundary."
        speaker_change, respondent_change = {"comfort": -2}, {"respect": 1}
    elif status in COMMISSION_THANKS:
        reply = f"{respondent['name']} thanks {speaker['name']} for {COMMISSION_THANKS[status]}."
        speaker_change, respondent_change = {"like": 1}, {"trust": 2, "respect": 1}
        clan_relations.change(game, group, neighbor, 1)
    elif status == "border_agreement":
        reply = f"{respondent['name']} thanks {speaker['name']} for confirming the agreed boundary."
        speaker_change, respondent_change = {"trust": 2}, {"trust": 2, "respect": 1}
    elif status in ("followed", "driven_away"):
        reply = f"{respondent['name']} thanks {speaker['name']} for passing on what the patrol found."
        speaker_change, respondent_change = {"like": 1}, {"trust": 1, "respect": 1}
    elif status in UNSETTLED_TALKS:
        reply = f"{respondent['name']} tells {speaker['name']} that their Clan still reads the old marks differently."
        speaker_change = respondent_change = {"trust": -1}
    elif status.startswith(("talks_", "markers_", "marker_")):
        reply = f"{respondent['name']} says the two Clans can bring the markings up again when both sides are ready."
        speaker_change, respondent_change = {"trust": 1}, {"respect": 1}
    elif status.startswith(("survey_", "clearance_")) or status == "blockage_surveyed":
        reply = f"{respondent['name']} tells {speaker['name']} their patrols will keep clear of the blockage."
        speaker_change, respondent_change = {"trust": 1}, {"respect": 1}
    else:
        reply = f"{respondent['name']} tells {speaker['name']} that their Clan will watch for more tracks."
        speaker_change, respondent_change = {"trust": 1}, {"respect": 1}
    actual = [
        relationship(first, second, speaker_change),
        relationship(second, first, respondent_change),
    ]
    reply += " " + effect_text([str(first.name), str(second.name)], actual)
    log_exchange(first, second, reply)
    return reply


def publish(owner, game, report):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None or CAPABILITY not in runtime.capabilities:
        return
    delegates = {group: rows for group, rows in report["attendance"].items() if rows}
    if len(delegates) < 2:
        return
    world = game.clan
    clock = Calendar.load(world.age, getattr(world, "_ww_weekly_clock", None))
    try:
        previous = _receipts(world)
        reports = runtime.get(CAPABILITY)(set(delegates), clock)
    except ValueError:
        return
    received = player_group(report)
    facts = []
    changed = False
    for group, rows in reports.items():
        speaker = _delegate(delegates[group])
        for row in rows:
            status = row["status"]
            key = json.dumps(
                (group, row["source"], row["attempt"], status), separators=(",", ":")
            )
            listeners = set(delegates) - set(previous.get(key, ()))
            if not listeners:
                continue
            changed = True
            previous[key] = sorted(listeners | set(previous.get(key, ())))
            text = (
                f"{speaker['name']} of {report['labels'][group]} reports that {row['warning']} "
                f"near {row['location']} in Moon {row['moon']}. {row['account']}"
            )
            ids = [speaker["id"]]
            neighbor = row["neighbor"]
            if neighbor != group and neighbor in listeners:
                respondent = _delegate(delegates[neighbor])
                text += " " + _answer(
                    owner, game, speaker, respondent, group, neighbor, status
                )
                ids.append(respondent["id"])
            if received in listeners:
                facts.append(
                    dict(
                        group=group,
                        key="expedition|" + key,
                        text=text,
                        ids=ids,
                        moon=row["moon"],
                    )
                )
    if changed:
        setattr(world, NEWS_FIELD, previous)
    if facts:
        _publish_facts(report, facts)


def _publish_facts(report, facts):
    report.setdefault("facts", []).extend(facts)
    text = "<br><br>".join(escape(fact["text"]) for fact in facts)
    existing = report["summary"].removeprefix(NEWS_HEADING)
    report["summary"] = NEWS_HEADING + text
    if existing and existing != NO_PUBLIC_NEWS:
        report["summary"] += "<br><br>" + existing


def offer_commission(owner, game, report, rng):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if (
        runtime is None
        or COMMISSION not in runtime.capabilities
        or report["moon"] != game.clan.age
    ):
        return
    group = player_group(report)
    local = report["attendance"].get(group)
    if not local:
        return
    listener = _delegate(local)
    delegates = {
        neighbor: (_delegate(rows), listener)
        for neighbor, rows in report["attendance"].items()
        if neighbor != group and rows
    }
    if not delegates:
        return
    player = game.clan.your_cat
    meeting_history = player.history.beginning[KEY]
    try:
        fact = runtime.get(COMMISSION)(group, report["id"], delegates, rng)
    except ValueError:
        return
    if fact is not None:
        player.history.beginning[KEY] = meeting_history
        first, second = (owner.all_cats[identifier] for identifier in fact["ids"])
        log = (
            f"{first.name} asks {second.name} to bring a patrol to their shared border."
        )
        actual = [
            relationship(first, second, {"respect": 1}),
            relationship(second, first, {"trust": 1}),
        ]
        feedback = effect_text([str(first.name), str(second.name)], actual)
        log += " " + feedback
        log_exchange(first, second, log)
        _publish_facts(report, [dict(fact, text=fact["text"] + " " + feedback)])

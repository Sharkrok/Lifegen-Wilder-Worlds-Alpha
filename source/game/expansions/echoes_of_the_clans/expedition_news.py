from wilder_worlds_core.clan_foundation import calendar_moon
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
    "path_cleared": "We can take the short way home again. Pass my thanks on to your patrol.",
    "foxes_driven_off": "Both of them? Give your patrol my thanks. I’ll have our cats check the bracken before they go through.",
    "badger_driven_off": "My thanks to the cats who cleared that bend. We’ll watch for fresh digging.",
    "commission_border_agreement": "Give my thanks to the cats who remembered the split stone. We’ll show our apprentices where to turn.",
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


_BORDER_REPLIES = {
    "skirmish_unreturned": "I hope they give that sett plenty of room. Send word when they’re back.",
    "skirmish_inconclusive": "No sense risking another fight over a shortcut. We’ll go round.",
    "talks_unreturned": "I’d like to hear both sides when they’re back.",
    "talks_unattempted": "Then we should pick a time while we’re both here.",
    "survey_unattempted": "How soon can you spare a pair of scouts? Our cats use that path too.",
    "survey_unreturned": "Ask them about the roots when they’re back. If those give way, the whole tree could roll.",
    "survey_inconclusive": "Good thing they stopped. One loose branch could bring the rest down on them.",
    "clearance_unreturned": "Tell us when they’re back. We’ll use the detour until then.",
    "clearance_withdrawn": "Do your apprentices know the way round? Ours will need showing.",
    "clearance_inconclusive": "Then it’s a long walk for both our Clans. At least we know now.",
    "fox_search_unattempted": "How soon can you send someone? Those prints won’t last forever.",
    "fox_search_unreturned": "Find me when they’re back. I want to know how close those tracks come to our camp.",
    "fox_search_withdrawn": "Did they notice how fresh the prints were before they turned back?",
    "fox_response_unreturned": "Two foxes are a lot to ask of one patrol. Let me know when they’re back.",
    "fox_response_inconclusive": "I’d sooner walk all night than lose a cat to those two.",
    "badger_search_unattempted": "Until someone’s had a look, I’m treating it like an occupied sett.",
    "badger_search_unreturned": "Ask them when they’re back if the earth was still damp. That might tell us how fresh it was.",
    "badger_search_withdrawn": "Where does that detour start? I’d like to show our patrols.",
    "badger_search_inconclusive": "It might only come out after dark. We’ll warn the night patrol.",
    "badger_response_unreturned": "Let me know when they’re back. I hope the badger’s moved on.",
    "badger_response_withdrawn": "We’ll pass the warning along. No one needs to meet a badger nose to nose.",
    "markers_unattempted": "I’d like to walk that stretch with you. We can point out where each of us turns.",
    "markers_unreturned": "Let’s hear what the cats at the bend remember when they’re back.",
    "markers_withdrawn": "Did something happen at the bend? I thought our patrols were going to talk.",
    "marker_review_unreturned": "Let’s see what they remember when they’re back. I’m curious about that stone.",
    "marker_review_withdrawn": "Then we’ll have to try again. Those old scratches won’t last forever.",
    "marker_review_inconclusive": "We’ve heard every version of that story. I still say your patrols are crossing the line.",
}


def _reply(status, kind, guarded, stage=None):
    if guarded:
        return "Keep your patrols on your side of the border. We’ll do the same."
    if status == "commission_border_agreement" and stage == "gathering_marker_witnesses":
        return "My thanks to everyone who came back for a second look. Those roots settled an old argument."
    if status in COMMISSION_THANKS:
        return COMMISSION_THANKS[status]
    if status in _BORDER_REPLIES:
        return _BORDER_REPLIES[status]
    if status.endswith("unreturned"):
        return "Send word when they’re back, will you? I’d like to know they made it home."
    if status == "border_agreement":
        return "Good. Now our apprentices won’t learn two different borders."
    if status == "withdrawn" and kind == "small_dog_reported":
        return "Could you show our scouts that last print? I’d like them to know what to look for."
    if status == "withdrawn" and kind == "possible_badger_sett":
        return "Tell me where you left the mark. I don’t want an apprentice stumbling into that burrow."
    if status == "followed":
        if kind == "possible_badger_sett":
            return "A badger that close? My thanks to your scouts. We’ll give the sett a wide berth."
        if kind == "small_dog_reported":
            return "Back to its Twoleg, then. Give your scouts my thanks for keeping an eye on it."
        return "Please give your scouts my thanks. I’ll tell the next patrol."
    if status == "driven_away":
        return "My thanks to your patrol. We’ll watch our side in case the badger comes this way."
    if status == "marker_witnesses_requested":
        return "I’ll ask who remembers marking that stretch by the split stone."
    if status in UNSETTLED_TALKS:
        return "That’s not where our cats remember the border. I won’t tell them to move it."
    if status.startswith(("talks_", "markers_", "marker_")):
        return "Let’s leave the marks alone until both patrols can walk the border together."
    if status == "blockage_surveyed":
        return "Firm ground helps. How many cats do you think it’ll take to move those branches?"
    if status.startswith(("survey_", "clearance_")):
        return "We’ll take the long way round. I don’t want anyone caught under that tree."
    if status == "foxes_spotted":
        return "Two of them? I’ll warn the cats who use that path."
    if status.startswith("fox_response_"):
        return "If both foxes are still there, we’ll keep our patrols well away."
    if status.startswith("fox_search_"):
        return "If our scouts pick up the fox trail, I’ll send word."
    if status == "badger_seen":
        return "Right on the path? I’ll tell our patrols to go round the burrow."
    if status == "badger_response_inconclusive":
        return "How badly was your patrol leader hurt? We’ll stay well clear of that bend."
    if status.startswith(("badger_response_", "skirmish_")):
        return "Then we’ll use the detour too. That badger can keep the path for now."
    if status.startswith("badger_search_") or kind == "possible_badger_sett":
        return "We’ll give the burrow some space until we know what’s in there."
    if kind == "small_dog_reported":
        return "If anyone catches that dog’s scent again, let us know."
    return "I’ll ask our patrols to keep an eye out too."


def _answer(owner, game, speaker, respondent, group, neighbor, status, *, kind=None, stage=None):
    first = owner.all_cats[speaker["id"]]
    second = owner.all_cats[respondent["id"]]
    guarded = (
        clan_wars.at_war_with(game.clan, group, neighbor)
        or clan_relations.score(game.clan, group, neighbor) < 6
    )
    words = _reply(status, kind, guarded, stage)
    if "?" in words:
        reply = f"{respondent['name']} turns to {speaker['name']}. “{words}”"
    else:
        reply = f"{respondent['name']} tells {speaker['name']}, “{words}”"
    if guarded:
        speaker_change, respondent_change = {"comfort": -2}, {"respect": 1}
    elif status in COMMISSION_THANKS:
        speaker_change, respondent_change = {"like": 1}, {"trust": 2, "respect": 1}
        clan_relations.change(game, group, neighbor, 1)
    elif status == "border_agreement":
        speaker_change, respondent_change = {"trust": 2}, {"trust": 2, "respect": 1}
    elif status in ("followed", "driven_away"):
        speaker_change, respondent_change = {"like": 1}, {"trust": 1, "respect": 1}
    elif status in UNSETTLED_TALKS:
        speaker_change = respondent_change = {"trust": -1}
    else:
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
                f"{speaker['name']} of {report['labels'][group]} speaks up about {row['location']}. "
                f"“In moon {calendar_moon(game.clan, row['moon'])}, {row['warning']}. {row['account']}”"
            )
            ids = [speaker["id"]]
            neighbor = row["neighbor"]
            if neighbor != group and neighbor in listeners:
                respondent = _delegate(delegates[neighbor])
                text += " " + _answer(
                    owner, game, speaker, respondent, group, neighbor, status,
                    kind=row.get("kind"), stage=row.get("stage"),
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

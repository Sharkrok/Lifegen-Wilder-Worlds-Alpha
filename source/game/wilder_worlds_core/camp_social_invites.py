from random import Random
from html import escape

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group, member
from .services import history_beginning
from . import mate_time, personal_friend_stories


KEY = "ww_camp_social_invite"
MAX_INVITATIONS = 3
ACTIONS = {"accept_invitation": "Spend time with them",
           "decline_invitation": "Politely decline",
           **mate_time.ANNIVERSARY_ACTIONS,
           **personal_friend_stories.ACTIONS}
OPENINGS = {
    "mate": (
        "“I've hardly had a chance to see you this week. Could we have a little time together?”",
        "“I saved you a spot beside me. Will you come sit for a while?”",
        "“Come find me when you're free. I want to hear how your week's been.”",
    ),
    "friend": (
        "“I have a story I wanted to tell you. Got a moment?”",
        "“I was just looking for you. Feel like sitting with me for a little while?”",
        "“I've been itching for a good conversation. Help me out?”",
    ),
    "family": (
        "“We haven't talked properly in a while. Let's change that.”",
        "“Want to sit with me for a bit? I'd like to hear what you've been up to.”",
        "“I've missed your company lately. Are you free?”",
    ),
    "resting": (
        "“Do you have a little time? I've been getting lonely lying here.”",
        "“I could really use some company today.”",
        "“I'm tired of watching everyone pass by. Will you stay with me for a while?”",
    ),
}


INVITATION_VOICES = {
    "mate": {
        "quiet": ("I missed you while you were out. Would you sit beside me for a little while?",
                  "There’s a quiet spot by my nest. I’d like to share it with you."),
        "blunt": ("We need some time to ourselves. Come and sit with me when you can.",
                  "I want to see you for more than a passing nose touch today. Are you free?"),
        "wry": ("I can see you’re busy being terribly important. Could you spare a moment for your mate?",
                "I’ve reserved the finest patch of moss in camp for you. Very exclusive. Care to join me?"),
    },
    "friend": {
        "quiet": ("Would you like some company? I was hoping to sit with a friend for a while.",
                  "I thought of something I wanted to tell you, but only if you have time."),
        "blunt": ("Come sit with me. I’m curious how your week went.",
                  "I’ve got something to get off my chest. Are you free for a chat?"),
        "wry": ("I have a story to tell you, and I refuse to waste it on a cat who won’t laugh.",
                "Come keep me company before I start arguing with the prey pile."),
    },
    "family": {
        "quiet": ("I’ve been thinking about our family today. I’d love to spend a little time together.",
                  "I know we’re both busy. It would mean a lot to see you for a while."),
        "blunt": ("We keep passing each other without a word. Sit with me and tell me how you’re doing.",
                  "I want to hear what you’ve been getting up to lately. Make time for me when you can."),
        "wry": ("Come sit with me. I need somebody who understands this particular family of ours.",
                "I’m claiming a little family time before everybody disappears on patrol again."),
    },
    "resting": {
        "quiet": ("I don’t want to trouble you, but it gets awfully lonely lying here. Would you mind staying?",
                  "You needn’t say anything. I’d just like a familiar cat beside me."),
        "blunt": ("I’m bored out of my mind. Come tell me what’s happening out there.",
                  "I can’t be on my paws today. At least let me hear some decent news."),
        "wry": ("I’ve counted every twig in this den. Save me from counting them again?",
                "The moss hasn’t been much of a conversationalist. Fancy keeping me company?"),
    },
}


ORDINARY_REPLIES = {
    "resting": {
        "quiet": "You sit beside {name}. When the conversation falls quiet, they settle more comfortably, glad you stayed.",
        "blunt": "You tell {name} what’s been happening beyond their nest. They ask plenty of questions, reluctant to let the conversation end.",
        "wry": "You trade silly observations with {name} until they’re laughing. Even the long wait feels a little less tedious.",
        "plain": "You sit beside {name} while they rest. They tell you how grateful they are to have a familiar face nearby.",
    },
    "mate": {
        "quiet": "You settle beside {name}. They lean into you, and the two of you talk in low voices until you have to part.",
        "blunt": "{name} nudges you closer and asks you to tell them honestly how your week has gone. They listen closely, occasionally brushing your cheek.",
        "wry": "{name} makes a show of being indignant about how little time you’ve had together. The teasing soon gives way to a contented purr.",
        "plain": "{name} relaxes against your shoulder, purring as you take turns telling each other about your week.",
    },
    "family": {
        "quiet": "You sit with {name} and swap news. They seem pleased that you came to find them, even when neither of you has much to say.",
        "blunt": "{name} immediately asks about your duties and how you’ve been getting on. You end up talking much longer than either of you expected.",
        "wry": "{name} brings up an old family story and the two of you laugh over it, each insisting the other has remembered it wrong.",
        "plain": "{name} catches you up on their week and asks about yours. You spend a little time together before heading back to your duties.",
    },
    "friend": {
        "quiet": "You and {name} find a quiet corner to talk. They open up a little as you sit, and the time slips by unnoticed.",
        "blunt": "{name} tells you exactly what’s been on their mind this week. You trade opinions and leave in good spirits.",
        "wry": "You and {name} try to outdo each other with absurd stories until you’re both struggling to keep a straight face.",
        "plain": "{name} brightens when you come over. You share a few stories and laugh together before leaving for your next duties.",
    },
}


def opening(cat, kind, rng):
    from dialogue.voices import temperament

    lines = INVITATION_VOICES[kind].get(temperament(cat))
    return f'“{rng.choice(lines)}”' if lines else rng.choice(OPENINGS[kind])


def ordinary_reply(cat, kind):
    from dialogue.voices import temperament

    lines = ORDINARY_REPLIES[kind]
    return lines.get(temperament(cat), lines["plain"]).format(name=cat.name)


def tick(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick


def pending(actor, target, game):
    state = (actor.history.beginning or {}).get(KEY, {})
    now = tick(game)
    if not isinstance(state, dict) or state.get("tick") != now:
        return None
    rows = state.get("offers", [state])
    if not isinstance(rows, list):
        return None
    for row in rows:
        if (not isinstance(row, dict) or row.get("tick") != now or row.get("status") != "pending"
                or row.get("partner") != target.ID):
            continue
        if row.get("kind") == "mate" and not mate_time.mates(actor, target):
            return None
        if row.get("kind") in OPENINGS:
            return row
        if row.get("kind") == "anniversary":
            occasion = mate_time.anniversary(actor, target, now)
            if occasion and occasion["year"] == row.get("year") and occasion["started"] == row.get("started"):
                return row
        if row.get("kind") == "story" and personal_friend_stories.valid(actor, target, row.get("story"), now):
            return row


def choices(row):
    if row is None:
        return {}
    if row["kind"] == "anniversary":
        return {**mate_time.ANNIVERSARY_ACTIONS, "decline_invitation": ACTIONS["decline_invitation"]}
    if row["kind"] == "story":
        return {key: ACTIONS[key] for key in (*row["story"]["choices"], "decline_invitation")}
    return {key: ACTIONS[key] for key in ("accept_invitation", "decline_invitation")}


def offer(owner, game):
    from .sneaking import present
    from .affectionate_gifts import public_parents
    from dialogue.voices import temperament

    player = game.clan.your_cat
    if player is None:
        return
    group = current_group(player, game.clan)
    if (player.moons < 6 or group is None
            or not present(player, owner, game)):
        return
    now = tick(game)
    previous = (player.history.beginning or {}).get(KEY, {})
    if not isinstance(previous, dict) or previous.get("tick") == now:
        return
    if "interwoven-fates" in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ()):
        from expansions.interwoven_fates.weekly_meetings import remind

        remind(owner, game)
    prior = previous.get("recent", {})
    if not isinstance(prior, dict):
        return
    recent = {key: when for key, when in prior.items()
              if type(when) is int and now - when < 4}
    rng = Random(f"{game.clan.name}|camp-company|{player.ID}|{now}")
    candidates = []
    anniversaries = []
    continuing = []
    mate_stories = []
    patrol_stories = []
    rivalries = []
    shared_patrols = personal_friend_stories.shared_patrols(player, owner, game)
    player_parents = public_parents(player)
    for cat in owner.all_cats.values():
        if (cat is player or cat.moons < 6 or not member(cat, group)
                or not present(cat, owner, game)):
            continue
        edge = cat.relationships.get(player.ID)
        if edge is None or cat.ID not in player.relationships:
            continue
        mate = player.ID in cat.mate and cat.ID in player.mate
        if mate and (occasion := mate_time.anniversary(player, cat, now)):
            anniversaries.append((cat, occasion))
        cat_parents = public_parents(cat)
        family = cat.ID in player_parents or player.ID in cat_parents or bool(player_parents & cat_parents)
        patrols = shared_patrols.get(cat.ID, ())
        company = mate or family or max(edge.like, edge.trust) >= 20 or patrols and min(edge.like, edge.trust) >= -10
        conflict = personal_friend_stories.rival(player, cat)
        prior_story = personal_friend_stories.read(player, cat)
        ongoing_conflict = prior_story and prior_story["kind"] == "rivalry" and not prior_story.get("closed")
        if not company and not conflict and not ongoing_conflict:
            continue
        if story := personal_friend_stories.proposal(player, cat, now, rng, continuing=True, patrols=patrols):
            continuing.append((cat, story))
        elif mate or patrols or conflict:
            story = personal_friend_stories.proposal(player, cat, now, rng, patrols=patrols)
            if story and story["kind"] in personal_friend_stories.MATE_STORIES:
                mate_stories.append((cat, story))
            elif story and story["kind"] == "patrol":
                patrol_stories.append((cat, story))
            elif story and story["kind"] == "rivalry":
                rivalries.append((cat, story))
        if not company or conflict:
            continue
        kind = ("resting" if cat.not_working() else "mate" if mate else "family" if family else "friend")
        weight = max(2, 12 + edge.like + edge.trust + edge.comfort // 2)
        if mate:
            weight += 25
        elif kind == "friend":
            style = temperament(cat)
            if style == "quiet":
                weight = max(2, weight * 3 // 4)
            elif style == "wry":
                weight = weight * 5 // 4
        if cat.ID in recent:
            weight = max(1, weight // 5)
        candidates.append((cat, kind, weight))
    offers = []
    used = set()

    def invite(cat, kind, words, **details):
        if cat.ID in used or len(offers) >= MAX_INVITATIONS:
            return
        offers.append(dict(tick=now, partner=cat.ID, kind=kind, status="pending", words=words, **details))
        used.add(cat.ID)
        recent[cat.ID] = now

    rng.shuffle(anniversaries)
    for cat, occasion in anniversaries:
        invite(cat, "anniversary", mate_time.anniversary_words(occasion), **occasion)
    rng.shuffle(continuing)
    continuing.sort(key=lambda entry: entry[1]["next_tick"])
    rng.shuffle(mate_stories)
    mate_stories.sort(key=lambda entry: entry[1]["kind"] != "mate_rift")
    rng.shuffle(patrol_stories)
    for cat, story in (*continuing, *mate_stories, *patrol_stories):
        invite(cat, "story", story["words"], story=story)
    if rivalries and rng.random() < .65:
        cat, story = rng.choice(rivalries)
        invite(cat, "story", story["words"], story=story)

    # Leave room for ordinary conversations even when one relationship has an ongoing story.
    available = [item for item in candidates if item[0].ID not in used]
    everyday_limit = min(2, len(available))
    for _ in range(everyday_limit):
        if not available or len(offers) >= MAX_INVITATIONS or offers and rng.random() >= .85:
            break
        selected = rng.choices(available, weights=[item[2] for item in available])[0]
        available.remove(selected)
        cat, kind, _ = selected
        if story := personal_friend_stories.proposal(player, cat, now, rng, patrols=shared_patrols.get(cat.ID, ())):
            invite(cat, "story", story["words"], story=story)
        else:
            invite(cat, kind, opening(cat, kind, rng))
    history_beginning(player)[KEY] = dict(tick=now, recent=recent, offers=offers)
    from scripts.event_class import Single_Event

    for row in offers:
        cat = owner.all_cats[row["partner"]]
        approach = (f"{cat.name} calls you over to their nest." if cat.not_working() else
                    f"{cat.name} catches your eye in the clearing." if row["kind"] == "anniversary" else
                    f"{cat.name} comes over to you in camp.")
        event = Single_Event(escape(f"{approach} {row['words']}"), ["misc", "relation"], [player.ID, cat.ID])
        game.cur_events_list.append(event)


def outcome(row, actor, other, accept, action="accept_invitation"):
    if not accept:
        if row["kind"] == "anniversary":
            return {}, f"You tell {other.name} you would rather leave the anniversary uncelebrated this year. They respect your answer."
        if row["kind"] == "story":
            return {}, f"You tell {other.name} you can't give this conversation the time it deserves today. They nod and leave you to your duties."
        return {}, f"You tell {other.name} you need to do something else first. They nod and leave you to it."
    if row["kind"] == "anniversary":
        return mate_time.anniversary_outcome(other, action)
    if row["kind"] == "story":
        return personal_friend_stories.outcome(other, row["story"], action)
    if row["kind"] == "resting":
        return {"trust": 4, "comfort": 5}, ordinary_reply(other, "resting")
    if row["kind"] == "mate" and other.ID in actor.mate and actor.ID in other.mate:
        return {"romance": 5, "comfort": 4}, ordinary_reply(other, "mate")
    if row["kind"] == "family":
        return {"like": 3, "trust": 4}, ordinary_reply(other, "family")
    return {"like": 4, "comfort": 3}, ordinary_reply(other, "friend")


def resolve(actor, target, game, accept, action="accept_invitation"):
    row = pending(actor, target, game)
    if row is None:
        raise ValueError("That invitation has already passed.")
    if action not in choices(row):
        raise ValueError("Choose an available response to this invitation.")
    if row["kind"] == "anniversary":
        mate_time.celebrate(actor, target, row, action)
    elif row["kind"] == "story":
        personal_friend_stories.resolve(actor, target, row["story"], action, tick(game))
    row["status"] = "accepted" if accept else "declined"

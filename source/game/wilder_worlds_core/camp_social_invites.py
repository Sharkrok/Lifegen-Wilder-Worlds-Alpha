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
        "“I was hoping we could have a little time to ourselves. Will you stay?”",
        "“I kept hoping you’d come over. Do you have some time for me?”",
    ),
    "friend": (
        "“I have a story I wanted to tell you. Got a moment?”",
        "“I was just looking for you. Feel like sitting with me for a little while?”",
        "“I've been itching for a good conversation. Help me out?”",
        "“Feel like trading stories? I’ve been saving a good one for you.”",
        "“Do you have a moment to catch up? I’d like that.”",
    ),
    "family": (
        "“We haven't talked properly in a while. Let's change that.”",
        "“Want to sit with me for a bit? I'd like to hear what you've been up to.”",
        "“I've missed your company lately. Are you free?”",
        "“I’d like to spend a little time with family today. Would you?”",
        "“Come sit beside me. I’ve been meaning to ask about your week.”",
    ),
    "resting": (
        "“Do you have a little time? I've been getting lonely lying here.”",
        "“I could really use some company today.”",
        "“I'm tired of watching everyone pass by. Will you stay with me for a while?”",
        "“I’ve been hoping you’d come by. Can you stay for a bit?”",
        "“What’s going on in camp? I’d love to hear about it.”",
    ),
}


INVITATION_VOICES = {
    "mate": {
        "quiet": ("I missed you while you were out. Would you sit beside me for a little while?",
                  "There’s a quiet spot by my nest. I’d like to share it with you.",
                  "I saved the warm side of my nest for you. Come here?",
                  "I keep catching your scent on the breeze and looking up for you. Stay a little?"),
        "blunt": ("We need some time to ourselves. Come and sit with me when you can.",
                  "I want to see you for more than a passing nose touch today. Are you free?",
                  "I miss you. Can the rest of the Clan spare you for a bit?",
                  "I’ve got time now, and I want to spend it with you. What do you say?"),
        "wry": ("I can see you’re busy being terribly important. Could you spare a moment for your mate?",
                "I’ve reserved the finest patch of moss in camp for you. Very exclusive. Care to join me?",
                "I’m short one very good reason to stay in camp. Care to join me?",
                "I seem to have misplaced my mate. About your height. Lovely eyes. Seen them?"),
    },
    "friend": {
        "quiet": ("Would you like some company? I was hoping to sit with a friend for a while.",
                  "I thought of something I wanted to tell you, but only if you have time.",
                  "I’ve got a story for you. I’d rather tell it where it’s quiet.",
                  "There’s room for two over here, if you want a break from the noise."),
        "blunt": ("Come sit with me. I’m curious how your week went.",
                  "I’ve got something to get off my chest. Are you free for a chat?",
                  "I want your opinion on something. Have you got a moment?",
                  "Come sit down. We keep getting interrupted, and I want to hear the rest."),
        "wry": ("I have a story to tell you, and I refuse to waste it on a cat who won’t laugh.",
                "Come keep me company before I start arguing with the prey pile.",
                "I need a friend who can keep a straight face. You’ll do in a pinch.",
                "Quick, come sit with me before someone finds us something useful to do."),
    },
    "family": {
        "quiet": ("I’ve been thinking about our family today. I’d love to spend a little time together.",
                  "I know we’re both busy. It would mean a lot to see you for a while.",
                  "Could we talk somewhere quiet? I miss hearing how you’re doing.",
                  "I was thinking about our family. Can I sit with you?"),
        "blunt": ("We keep passing each other without a word. Sit with me and tell me how you’re doing.",
                  "I want to hear what you’ve been getting up to lately. Make time for me when you can.",
                  "I’d rather hear your news from you. Got a moment?",
                  "Come here. I want to know how you’re really getting on."),
        "wry": ("Come sit with me. I need somebody who understands this particular family of ours.",
                "I’m claiming a little family time before everybody disappears on patrol again.",
                "Tell me I’m not the only one in this family who needs a quiet moment.",
                "Can I borrow your ears? I promise to give them both back."),
    },
    "resting": {
        "quiet": ("I don’t want to trouble you, but it gets awfully lonely lying here. Would you mind staying?",
                  "You needn’t say anything. I’d just like a familiar cat beside me.",
                  "I keep waking up to an empty patch of moss. Could you sit there a while?",
                  "If you’ve a little time, I’d like to hear your voice."),
        "blunt": ("I’m bored out of my mind. Come tell me what’s happening out there.",
                  "I can’t be on my paws today. At least let me hear some decent news.",
                  "I’ve had enough of lying here by myself. Stay a bit, will you?",
                  "Tell me what I’ve missed. And don’t leave out the interesting bits."),
        "wry": ("I’ve counted every twig in this den. Save me from counting them again?",
                "The moss hasn’t been much of a conversationalist. Fancy keeping me company?",
                "I’m about to name the twigs in my nest. Please distract me.",
                "I’m getting very good at lying still. Come admire my technique?"),
    },
}


ORDINARY_REPLIES = {
    "resting": {
        "quiet": (
            "You sit beside {name}. When the conversation falls quiet, they settle more comfortably, glad you stayed.",
            "You keep your voice low. {name}’s eyes drift shut, but the tip of their tail taps your paw whenever you pause.",
            "You sit where {name} can see you without lifting their head. They ask for a story, and you pick one with a happy ending.",
        ),
        "blunt": (
            "You tell {name} what’s been happening beyond their nest. They ask plenty of questions, reluctant to let the conversation end.",
            "“Start with the good news,” {name} tells you. A moment later they add, “Then tell me what everyone else left out.”",
            "You get as far as the first patrol before {name} starts asking questions. By the time you leave, they know more about it than you do.",
        ),
        "wry": (
            "You trade silly observations with {name} until they’re laughing. Even the long wait feels a little less tedious.",
            "{name} shows you the twig they blame for every bad night’s sleep. You carry it off with all the dignity of a warrior escorting a prisoner.",
            "You ask {name} how the moss is treating them. “We’ve had words,” they say, and kick a loose tuft at your nose.",
        ),
        "plain": (
            "You sit beside {name} while they rest. They tell you how grateful they are to have a familiar face nearby.",
            "You straighten the edge of {name}’s nest as you talk. When you start to rise, they ask for one more story.",
            "You describe the bustle outside the den. {name} listens with their chin on their paws, purring softly.",
        ),
    },
    "mate": {
        "quiet": (
            "You settle beside {name}. They lean into you, and the two of you talk in low voices until you have to part.",
            "{name} rests their chin against your shoulder. You feel each word through your fur as they tell you about a dream.",
            "You tuck a stray tuft of fur behind {name}’s ear. “There,” they murmur. “Now I can see you properly.”",
        ),
        "blunt": (
            "{name} nudges you closer and asks you to tell them honestly how your week has gone. They listen closely, occasionally brushing your cheek.",
            "“Closer,” {name} insists. You shuffle over until there’s no space between you. “Much better.”",
            "{name} asks what kept you busy today. Halfway through your answer you realise they’ve groomed every burr out of your tail.",
        ),
        "wry": (
            "{name} makes a show of being indignant about how little time you’ve had together. The teasing soon gives way to a contented purr.",
            "{name} tries to steal a nose touch. You turn your head at just the right moment and bump foreheads instead. Their whiskers shake against yours.",
            "“You’re on my tail,” {name} whispers. When you shift away, they promptly lay it across your paws again.",
        ),
        "plain": (
            "{name} relaxes against your shoulder, purring as you take turns telling each other about your week.",
            "You rest your head against {name}. For a while you can hear their purr better than you can hear the chatter around you.",
            "You tell {name} about a little thing that made you think of them today. “You remembered that?” Their eyes soften.",
        ),
    },
    "family": {
        "quiet": (
            "You sit with {name} and swap news. They seem pleased that you came to find them, even when neither of you has much to say.",
            "You ask {name} what they remember most about the nursery. Their answer comes softly. “The sound of everyone sleeping.”",
            "You sit close enough for your fur to brush. {name} starts to say something twice before they find the words, and you give them time.",
        ),
        "blunt": (
            "{name} immediately asks about your duties and how you’ve been getting on. You end up talking much longer than either of you expected.",
            "“Start at the beginning,” {name} says. You do. They interrupt twice to make sure you haven’t left out anything important.",
            "{name} takes one look at your face and asks the very question you were trying to avoid. It feels good to answer it at last.",
        ),
        "wry": (
            "{name} brings up an old family story and the two of you laugh over it, each insisting the other has remembered it wrong.",
            "{name} claims you wrinkle your nose exactly the way they do. You both try it at once and immediately prove them right.",
            "You and {name} trade family stories. Each time one of you adds a detail, the other swears it was twice as ridiculous.",
        ),
        "plain": (
            "{name} catches you up on their week and asks about yours. You spend a little time together before heading back to your duties.",
            "You tell {name} about a small success. They look so pleased that you find yourself telling the whole story again.",
            "You and {name} piece together a half-remembered family tale. Between you, you finally find the ending.",
        ),
    },
    "friend": {
        "quiet": (
            "You and {name} find a quiet corner to talk. They open up a little as you sit, and the time slips by unnoticed.",
            "{name} waits until the nearest cats have drifted away to tell you about an embarrassing slip. By the end, you’ve admitted to a worse one.",
            "You trace a meandering path in the dust as {name} talks. When you pause, they reach over and carry the line on.",
        ),
        "blunt": (
            "{name} tells you exactly what’s been on their mind this week. You trade opinions and leave in good spirits.",
            "{name} cuts straight to the question they’ve been saving for you. You argue both sides until the light shifts across the clearing.",
            "You barely get a word in at first. Then {name} stops mid-sentence. “Hang on. What do you think?” They wait for your answer.",
        ),
        "wry": (
            "You and {name} try to outdo each other with absurd stories until you’re both struggling to keep a straight face.",
            "You give {name} your sternest look. They copy it so perfectly that you have to bury your nose in your paws.",
            "{name} gives a solemn account of a beetle’s journey across camp. You supply the beetle’s side of the story.",
        ),
        "plain": (
            "{name} brightens when you come over. You share a few stories and laugh together before leaving for your next duties.",
            "You settle next to {name}. One story leads to another until you’ve forgotten which of you started it.",
            "{name} tells you about a dream. You spend the rest of your time together trying to work out why the mice had feathers.",
        ),
    },
}


# Rotate across the whole Clan. Different friends can have the same temperament.
FRIEND_PLANS = {
    "quiet": (
        "Could you save me a place beside you? I never know where to sit once everyone’s settled.",
        "I miss talking to you after the others have gone to sleep. Could we do that again?",
        "You know how we can sit for ages without saying a word? I could do with that.",
        "I keep thinking of things to tell you. Then you’re gone again. Can we make a little time?",
    ),
    "blunt": (
        "I miss you. There, I’ve said it. When can we catch up?",
        "I’m tired of only seeing your tail as you leave camp. When are you free?",
        "If I hear what you’ve been up to from one more cat before I hear it from you, I’ll yowl.",
        "You and me, as soon as we’re both free. Agreed?",
    ),
    "wry": (
        "I know that face. Wait, don’t tell me. We used to be friends, didn’t we?",
        "Do I have to put a burr in my fur to get you to sit with me for a while?",
        "If we get any busier I’ll have to start leaving messages in your nest. When can we talk?",
        "I’ve got enough gossip saved up to last till dawn. When can you help me get rid of it?",
    ),
    "plain": (
        "I nearly sat down beside you earlier. Then someone called my name. Shall we try again?",
        "Do you miss the times we used to share tongues? I do. Let’s find a moment for it.",
        "I want to know what’s been on your mind lately. When could we have a good long talk?",
        "I like it when we’re the last two left in the clearing. Can we keep an evening free?",
    ),
}
DUTY_PLANS = {
    "apprentice": "Some days I think my denmates count every mistake I make. Could we sit together after training?",
    "medicine cat apprentice": "I shut my eyes and see rows of leaves. Can we talk about something that doesn’t grow out of the ground?",
    "warrior": "I can tell you who’s on the next patrol. I couldn’t tell you how you’ve been. I’d like to change that.",
    "medicine cat": "I keep pricking my ears for a cough, even when camp’s quiet. Will you come sit with me when I’m free?",
    "elder": "I’d like some company that stays a little longer than it takes to drop off a mouse. How about you?",
    "deputy": "I miss talking to you without having to think about who’s going on patrol. Can we find time for that?",
    "leader": "I’d like to hear you say my name without half the clearing turning to listen. Can we talk alone later?",
    "queen": "I miss hearing what happens outside the nursery. Will you come and tell me when you have time?",
}


def friend_plan(cat, original, turns):
    from dialogue.voices import temperament
    from .services import rank

    style = temperament(cat)
    key = "friend_plan." + style
    index = turns.get(key, 0)
    if type(index) is not int:
        index = 0
    options = [original, *(f"“{line}”" for line in FRIEND_PLANS[style])]
    if not cat.not_working() and (duty := DUTY_PLANS.get(rank(cat))):
        options.insert(2, f"“{duty}”")
    turns[key] = (index + 1) % len(options)
    return options[index % len(options)]


def opening(cat, kind, rng, turn=None):
    from dialogue.voices import temperament

    lines = INVITATION_VOICES[kind].get(temperament(cat))
    pool = lines or OPENINGS[kind]
    words = rng.choice(pool) if turn is None else pool[turn % len(pool)]
    return f'“{words}”' if lines else words


def ordinary_reply(cat, kind, turn=0):
    from dialogue.voices import temperament

    lines = ORDINARY_REPLIES[kind]
    pool = lines.get(temperament(cat), lines["plain"])
    return pool[turn % len(pool)].format(name=cat.name)


def next_turn(turns, kind, style, rng):
    # A single counter per voice and topic keeps even a large Clan's memory small.
    key = f"{kind}.{style}"
    value = turns.get(key)
    if type(value) is not int:
        value = rng.randrange(60)
    turns[key] = (value + 1) % 60
    return value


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


def requests(owner, game):
    """List current offers without rolling new ones or marking any answered."""
    player = game.clan.your_cat
    book = (player.history.beginning or {}).get(KEY)
    if not isinstance(book, dict) or player.dead:
        return []
    rows = book.get("offers", [book])
    if not isinstance(rows, list):
        return []
    result = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("partner"), str):
            continue
        cat = owner.all_cats.get(row["partner"])
        if (cat is None or cat.dead or getattr(cat, "faded", False)
                or cat.status.group_ID != player.status.group_ID
                or not isinstance(row.get("words"), str)):
            continue
        if pending(player, cat, game) is row:
            result[cat.ID] = (cat, row)
    return list(result.values())[:MAX_INVITATIONS]


def choices(row):
    if row is None:
        return {}
    if row["kind"] == "anniversary":
        return {**mate_time.ANNIVERSARY_ACTIONS, "decline_invitation": ACTIONS["decline_invitation"]}
    if row["kind"] == "story":
        return {key: ACTIONS[key] for key in (*row["story"]["choices"], "decline_invitation")}
    return {key: ACTIONS[key] for key in ("accept_invitation", "decline_invitation")}


def new_patrol_topic(story, discussed, now):
    # Let a promise come due even if someone else mentioned the same outing.
    if story.get("kind") != "patrol" or story.get("stage") or story.get("last_tick") != now:
        return True
    source = story.get("source_id")
    if not isinstance(source, str) or not source:
        return True
    if source in discussed:
        return False
    discussed[source] = now
    return True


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
    saved = previous.get("turns")
    turns = dict(saved) if isinstance(saved, dict) else {}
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
    prior_topics = previous.get("patrol_topics")
    discussed = {uid: when for uid, when in prior_topics.items()
                 if type(when) is int and 0 <= now - when <= 2} if isinstance(prior_topics, dict) else {}

    def invite(cat, kind, words, **details):
        if cat.ID in used or len(offers) >= MAX_INVITATIONS:
            return
        if kind == "story" and details["story"]["kind"] == "friendship" and not details["story"]["stage"]:
            words = friend_plan(cat, words, turns)
            details["story"]["words"] = words
        if any(row["words"] == words for row in offers):
            return
        if not new_patrol_topic(details.get("story", {}), discussed, now):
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
            style = temperament(cat)
            turn = next_turn(turns, kind, style, rng)
            words = opening(cat, kind, rng, turn)
            if kind == "family":
                if cat.ID in player_parents and player.moons < 12:
                    lines = (
                        "Have your paws stopped aching yet? Come tell me about training.",
                        "I want to hear what you learned today. Show me?",
                        "You’ve grown again. Stand next to me and let me see.",
                    ) if style == "blunt" else (
                        "You’ve been so busy since you left the nursery. Have you got time for me?",
                        "I saw you coming across camp and nearly called you by your kit name. Can we talk?",
                        "I hope you still like having me fuss over you a little. Come sit with me?",
                    )
                    words = f'“{lines[turn % len(lines)]}”'
                elif player.ID in public_parents(cat) and cat.moons < 12:
                    lines = (
                        "Can we sit together? I’d rather the others didn’t hear.",
                        "I was hoping you’d be here. Can I tell you something?",
                        "Will you stay with me for a bit? I’ve missed you.",
                    ) if cat.relationships[player.ID].trust >= 15 else (
                        "Will you let me finish before you tell me what I ought to do?",
                        "I want to tell you something. Can you promise you won’t laugh?",
                        "Can we talk? Please don’t tell the others what I say.",
                    )
                    words = f'“{lines[turn % len(lines)]}”'
                elif player_parents & public_parents(cat):
                    lines = (
                        "Quick, before someone else wants a favour. Can I borrow my sibling?",
                        "There you are. I need someone who knows all my worst stories already.",
                        "I could use a little sibling rivalry. Think you’re up to it?",
                    ) if style == "wry" else (
                        "It’s been ages since we sat together, just the two of us. Shall we?",
                        "I’d like to know what my sibling’s been up to lately. Have you got a moment?",
                        "I’ve missed you. Can we find a quiet corner for ourselves?",
                    )
                    words = f'“{lines[turn % len(lines)]}”'
            invite(cat, kind, words, turn=turn)
    history_beginning(player)[KEY] = dict(tick=now, recent=recent, offers=offers,
                                          patrol_topics=discussed, turns=turns)
    from scripts.event_class import Single_Event

    for index, row in enumerate(offers):
        cat = owner.all_cats[row["partner"]]
        if cat.not_working():
            approach = f"{cat.name} calls you over to their nest."
        elif row["kind"] == "anniversary":
            approach = f"{cat.name} catches your eye in the clearing."
        else:
            approach = (
                f"{cat.name} comes over to you in camp.",
                f"With a flick of their tail, {cat.name} beckons you closer.",
                f"{cat.name} settles beside you and lowers their voice.",
            )[(now + index) % 3]
        words = escape(f"{approach} {row['words']}", quote=False)
        if row is offers[0]:
            words += "<br><i>Open Clan activities and choose Requests to reply.</i>"
        event = Single_Event(words, ["misc", "relation"], [player.ID, cat.ID])
        game.cur_events_list.append(event)


def outcome(row, actor, other, accept, action="accept_invitation"):
    turn = row.get("turn") if type(row.get("turn")) is int else 0
    if not accept:
        if row["kind"] == "anniversary":
            return {}, f"You tell {other.name} you would rather leave the anniversary uncelebrated this year. They respect your answer."
        if row["kind"] == "story":
            return {}, f"You tell {other.name} you can't give this conversation the time it deserves today. They nod and leave you to your duties."
        return {}, (
            f"You tell {other.name} you need to do something else first. They nod and leave you to it.",
            f"“Another time,” you tell {other.name}. Their ears dip for a moment. “All right.”",
            f"You shake your head. {other.name} gives your shoulder a light tap with their tail before you go.",
        )[turn % 3]
    if row["kind"] == "anniversary":
        return mate_time.anniversary_outcome(other, action)
    if row["kind"] == "story":
        return personal_friend_stories.outcome(other, row["story"], action)
    if row["kind"] == "resting":
        return {"trust": 4, "comfort": 5}, ordinary_reply(other, "resting", turn)
    if row["kind"] == "mate" and other.ID in actor.mate and actor.ID in other.mate:
        return {"romance": 5, "comfort": 4}, ordinary_reply(other, "mate", turn)
    if row["kind"] == "family":
        return {"like": 3, "trust": 4}, ordinary_reply(other, "family", turn)
    return {"like": 4, "comfort": 3}, ordinary_reply(other, "friend", turn)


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

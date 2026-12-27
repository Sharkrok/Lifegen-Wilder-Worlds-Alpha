from copy import deepcopy
from hashlib import sha256
import json
import re

FIELD = "reported_account"
SECOND_PERSON = re.compile(r"\b(?:you|your|yours|yourself|yourselves)\b", re.I)


def seal(value):
    return sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()


def define(raw, text, participants, actors):

    value = dict(
        schema=1,
        source_contract=sha256(raw.encode()).hexdigest(),
        text=text,
        participants=list(participants),
        actors=list(actors),
    )
    value["contract"] = seal(value)
    if not valid(value):
        raise ValueError("The authored patrol account needs review.")
    return value


def valid(value):
    if (
        not isinstance(value, dict)
        or set(value)
        != {"schema", "source_contract", "text", "participants", "actors", "contract"}
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("source_contract"), str)
        or re.fullmatch("[0-9a-f]{64}", value["source_contract"]) is None
        or not isinstance(value.get("text"), str)
        or not value["text"].strip()
    ):
        return False
    for key in ("participants", "actors"):
        rows = value.get(key)
        if (
            not isinstance(rows, list)
            or not rows
            or any(not isinstance(i, str) or not i for i in rows)
            or len(rows) != len(set(rows))
        ):
            return False
    return set(value["actors"]) <= set(value["participants"]) and value.get(
        "contract"
    ) == seal({key: item for key, item in value.items() if key != "contract"})


def matches(account, report):
    return (
        valid(account)
        and account["source_contract"] == report.get("source_contract")
        and account["participants"]
        == [cat["id"] for cat in report.get("participants", ())]
    )


def project(patrol, report):
    definitions = getattr(patrol.patrol_event, "_ww_public_accounts", None)
    if definitions is None:
        return
    if not isinstance(definitions, dict):
        raise ValueError("The patrol accounts need review.")
    account = definitions.get(report["source_contract"])
    if not matches(account, report):
        raise ValueError(
            "The public account does not match the witnessed patrol and its participants."
        )
    report[FIELD] = deepcopy(account)


def names(party):
    values = [cat["name"] for cat in party]
    return (
        values[0] if len(values) == 1 else ", ".join(values[:-1]) + " and " + values[-1]
    )


def text(report):
    from . import border_accounts

    border = border_accounts.account(report)
    if border:
        return border[1]
    if report.get("public_outcome"):
        return report["public_outcome"]
    account = report.get(FIELD)
    if account is not None:
        if not matches(account, report):
            raise ValueError("The saved public patrol account needs review.")
        return account["text"]
    original = report["outcome"]
    if SECOND_PERSON.search(original) is None:
        return original

    kinds = report.get("patrol_types", ())
    purpose = (
        "herb-gathering"
        if any(kind in ("med", "herb_gathering") for kind in kinds)
        else "training"
        if "training" in kinds
        else "hunting"
        if "hunting" in kinds
        else "border"
        if "border" in kinds
        else "Clan"
    )
    summary = (
        "The "
        + purpose
        + " outing at "
        + report["territory"]
        + " involved "
        + names(report["participants"])
        + "."
    )
    if report["path"] == "decline":
        summary += " The group chose not to attempt the encounter."
    elif report["success"] is True:
        summary += " The patrol reported a successful outcome."
    elif report["success"] is False:
        summary += " The patrol reported that the attempt did not go as planned."
    return summary


# Keep the actual report in the journal. A listener only hears the shareable part.
_RESCUE = re.compile(
    r"([^.]+?) carries the kit back to camp\. The medicine den nurses the kit back "
    r"to health, and the Clan makes room in the nursery\. Their name is ([^.]+)\."
)


def rescue(account):
    match = _RESCUE.match(account)
    return match.groups() if match else None


_PRACTICE = {
    "read the wind": ("circled downwind and caught the {prey}", "let the wind carry cat scent straight to the {prey}", "circle downwind"),
    "choose the pounce": ("waited one more heartbeat and caught the {prey}", "sprang a whisker short of the {prey}", "judge the length of a leap"),
    "time pawsteps with the surf": ("moved with the surf and caught the {prey}", "disturbed the shells and startled the {prey}", "step as the waves break"),
    "approach a preening bird": ("waited for the {prey} to look away and caught it", "let the {prey} spot the last step", "watch for one bright eye among the feathers"),
    "move quietly": ("picked a way past the dry twigs and caught the {prey}", "snapped a twig and scared off the {prey}", "set each hind paw where a forepaw landed"),
    "follow the trail": ("followed the trail right to the {prey}", "lost the trail where the {prey} doubled back", "pick up a trail after a sharp turn"),
    "read the markers": ("found the faintest scent mark on the trail", "walked right past a faded scent mark", "tell an old scent mark from a fresh one"),
    "recognize the boundary": ("picked out every turn along the boundary", "hesitated where the border turned", "follow the bends in the border"),
    "report clearly": ("recalled every turn on the way back", "left out part of the route", "describe the route one turn at a time"),
    "observe before picking": ("spotted the difference between two similar leaves", "mixed up two leaf shapes", "check the stem before picking a leaf"),
    "plan a careful harvest": ("explained which roots to leave alone", "missed the new shoots under the leaves", "leave enough shoots for the patch to grow back"),
    "check a supply bundle": ("chose a broad, sturdy leaf for the bundle", "picked a leaf with a tear in it", "fold a leaf so nothing spills out"),
    "block a strike": ("blocked the blow and landed squarely", "lifted a paw too late to block the blow", "turn a blow aside"),
    "time a counter": ("saw an opening and tapped a shoulder with a sheathed paw", "struck back too soon", "wait for an opening"),
    "keep a balanced stance": ("turned neatly without a stumble", "stumbled on the turn", "turn without crossing paws"),
    "recover a stable stance": ("sidestepped and steadied in one breath", "needed another step to steady up", "find a steady stance after a sidestep"),
    "choose suitable cover": ("crept right up to the practice target unseen", "rustled the cover on the way in", "creep through cover without stirring it"),
    "keep a shadow from revealing an approach": ("kept low and reached the target unseen", "gave away the approach with a flicker of shadow", "keep a shadow out of sight"),
    "break a hold": ("twisted free without showing a claw", "pushed the wrong way against the hold", "slip out of a hold"),
    "stay upright through a feint": ("kept steady through the feint", "started to topple during the feint", "balance through a sudden feint"),
}


def lesson_view(report, actor):
    account = report.get(FIELD)
    if (not account or not matches(account, report) or len(account["actors"]) != 2
            or actor not in account["actors"] or not report["patrol_id"].startswith("ww_mentor_")):
        return None
    pupil, teacher = account["actors"]
    names = {cat["id"]: cat["name"] for cat in report["participants"]}
    if pupil not in names or teacher not in names:
        return None
    prefix = f"{names[pupil]} practised how to "
    end = f" at {report['territory']}, with {names[teacher]} supervising. "
    if not account["text"].startswith(prefix):
        return None
    skill, separator, notes = account["text"][len(prefix):].partition(end)
    if not separator or skill not in _PRACTICE:
        return None
    caught, missed, lesson = _PRACTICE[skill]
    prey = ""
    if report["patrol_id"].startswith("ww_mentor_hunting_"):
        match = _LESSON.fullmatch(account["text"])
        if not match:
            return None
        prey = report["patrol_id"].split("_", 4)[-1].replace("_", " ")
        if (match["prey"] or match["left"] or prey).lower() != prey:
            return None
        prey = match["prey"] or match["left"] or prey
    elif "{prey}" in caught:
        return None
    if report["path"] == "decline":
        if not notes.startswith(f"{names[teacher]} demonstrated how to "):
            return None
        if actor == teacher:
            return f"You slowed down to show {names[pupil]} how to {lesson}."
        return f"You watched as {names[teacher]} showed you how to {lesson}."
    if report["path"] != "proceed":
        return None
    if report.get("success") is True and notes.startswith((f"{names[pupil]} caught the ", f"{names[pupil]} completed the exercise,")):
        action = caught.format(prey=prey)
        if actor == teacher:
            return f"{names[pupil]} {action}. You went over it together on the way back."
        return f"You {action}. On the way home, {names[teacher]} pointed out what you’d done right."
    if report.get("success") is False and notes.startswith(f"{names[pupil]} needed a correction."):
        action = missed.format(prey=prey)
        if actor == teacher:
            return f"{names[pupil]} {action}. You slowed down to show how to {lesson}, then tried again together."
        return f"You {action}. {names[teacher]} showed you how to {lesson}, then gave you another try."
    return None


def on_patrol(report, viewer, *, marker=None):
    raw = report["outcome"]
    actor = str(viewer.ID)
    if actor not in report["witnesses"]:
        return raw
    first, space, rest = raw.partition("\n\n")
    attack = flank_attack(first)
    if attack and first == attack[0]:
        victims = [cat["id"] for cat in report["participants"] if cat["name"] == attack["victim"]]
        if victims == [actor]:
            first = (f"You catch a glimpse of {attack['attacker']}. Claws rake your flank. "
                     "You whip around, but all that’s left is a fading scent.")
    elif (report["patrol_id"] == "fst_bord_story1"
            and report.get("intro_contract") == "cfd836f0b19d094cec73f5479339ba9f25bddc82ce3c354d505701934f42d64c"
            and report["source_contract"] == "1edad1c4bbe62fb4548db49ed62864320b33764c155418ff8aa5101b2feaf174"
            and first == "It keeps the cats' minds off their long shady walk. The patrol goes quickly and easily."):
        leader = next((cat for cat in report["participants"] if cat["id"] == report.get("leader_id")), None)
        if leader:
            if actor == leader["id"]:
                first = "You’re halfway through a tale about your ancestors when the last stretch of border comes into view. For once, nobody’s complained about the long walk."
            else:
                first = f"You’re so caught up in {leader['name']}’s tale about your ancestors that you nearly walk past the last scent mark."
    else:
        first = lesson_view(report, actor) or first
    if space and marker == actor:
        names = [cat["name"] for cat in report["participants"] if cat["id"] == actor]
        body, gap, last = rest.rpartition("\n\n")
        if len(names) == 1 and last == names[0] + " refreshes the border scent marks on the return journey.":
            rest = body + gap + "On the way back, you stop to renew the scent marks."
    return first + space + rest


_FLANK = re.compile(
    r"(?P<victim>.+?) barely catches a glimpse of (?P<attacker>.+?) before claws catch \S+ flank\. "
    r"By the time (?P=victim) turns, there['’]s only the sting of the wound and a fading scent\."
)
_SUMMARY = re.compile(
    r"The (?P<purpose>herb-gathering|training|hunting|border|Clan) outing at (?P<site>.+?) involved .+?\. "
    r"(?:The patrol reported (?P<success>a successful outcome|that the attempt did not go as planned)"
    r"|The group chose not to attempt the encounter)\."
)


def flank_attack(account):
    return _FLANK.fullmatch(account.partition("\n\n")[0])


def _border(place):
    side, _, neighbor = place.partition(" - ")
    return "the " + side.lower() + (" with " + neighbor if neighbor.endswith("Clan") else "")


def short_account(fact, direct):
    summary = _SUMMARY.fullmatch(fact["account"])
    if not summary:
        return None
    place = summary["site"]
    if " border - " in place:
        place = _border(place)
    solo = len(fact.get("witnesses", ())) == 1
    group = ("I" if solo else "We") if direct else "They"
    purpose = {"hunting": "to hunt", "training": "to practice", "herb-gathering": "to look for herbs",
               "border": "to check the scent marks", "Clan": "on patrol"}[summary["purpose"]]
    start = f"{group} went out {purpose} at {place}."
    if not summary["success"]:
        return f"{start} {group} decided to leave it alone."
    pronoun = group if group == "I" else group.lower()
    if summary["success"] == "a successful outcome":
        return f"{start} For once, everything went just the way {pronoun} hoped."
    return f"{start} It didn’t go the way {pronoun} hoped."


def trail_story(account, speaker, direct, close, guarded, voice):
    story = re.sub(r"\n\n[^\n]+ refreshes the border scent marks on the return journey\.$", "", account)
    name = str(getattr(speaker, "name", ""))
    pair = re.fullmatch(
        r"(\S+) tells (\S+) about an embarrassing moment from a recent patrol\. "
        r"\2 laughs, and \1 is laughing too by the time they part ways\.", story
    )
    if pair:
        first, other = pair.groups()
        if direct and first == name:
            return f"I told {other} about my last patrol. I thought I’d die of embarrassment, but then we both started laughing."
        if direct and other == name:
            return f"{first} told me what happened on that last patrol. I tried to keep a straight face. I really did."
        if guarded:
            return f"{first} told {other} about that last patrol. Ask them if you want the whole story."
        if direct and (close or voice == "wry"):
            return (f"{first} told {other} about that last patrol. "
                    "I couldn’t tell which of them was laughing harder!")
        return f"{first} told {other} what went wrong on that last patrol. They were still laughing when they parted."
    if story == "It keeps the cats' minds off their long shady walk. The patrol goes quickly and easily.":
        return ("We got to talking under the trees. I barely noticed how far we’d walked."
                if direct else "They were talking the whole way. Sounds like the walk flew by.")
    lesson = re.fullmatch(r"(\S+) completes the lesson with (\S+) watching and giving advice\.", story)
    if lesson:
        apprentice, mentor = lesson.groups()
        if direct and apprentice == name:
            return f"I did it! {mentor} talked me through the last bit."
        if direct and mentor == name:
            return f"{apprentice} got it. I only had to give a few pointers."
        return f"{apprentice} did it! {mentor} was there to help."
    retry = re.fullmatch(r"(\S+) needs another attempt\. (\S+) explains the correction and the group practises it together\.", story)
    if retry:
        apprentice, mentor = retry.groups()
        if direct and apprentice == name:
            return f"I didn’t get it the first time. {mentor} showed me where I went wrong, and we all tried again."
        if direct and mentor == name:
            return f"{apprentice} needed another go. I showed them how, and we all had a turn."
        return f"{mentor} showed {apprentice} what to do differently. Then everyone had another go."
    rabbit = re.fullmatch(r"(\S+) catches the rabbit hiding in its burrow\.", story)
    if rabbit:
        hunter = rabbit[1]
        return ("I caught a rabbit right in its burrow!" if direct and hunter == name
                else f"{hunter} caught a rabbit right in its burrow!")
    return story


_LESSON = re.compile(
    r"(?P<pupil>.+?) practised how to (?P<skill>.+?) at (?P<site>.+?), with (?P<mentor>.+?) supervising\. "
    r"(?:(?P=pupil) needed a correction\. (?P=mentor) explained it before the group practised again\."
    r"|(?P=pupil) caught the (?P<prey>.+?); (?P=mentor) reviewed the attempt\."
    r"|(?P=mentor) demonstrated how to (?P=skill) for (?P=pupil)\. The group practised together\. "
    r"They did not attempt to catch the (?P<left>.+?)\.)"
)
_MISSES = {
    "choose the pounce": ("sprang too soon", "wait till it comes a whisker closer"),
    "read the wind": ("let the wind carry the scent straight to the prey", "circle round into the wind"),
    "time pawsteps with the surf": ("made the shells grind together", "step as the waves break"),
    "approach a preening bird": ("moved while the bird was watching", "wait until its eye disappears under its wing"),
    "move quietly": ("stepped on a twig", "put each hind paw where the front paw went"),
    "follow the trail": ("lost the trail where it doubled back", "go back to the last clear scent"),
}


def hunting_lesson(fact, speaker, owner, direct, guarded, close):
    if "hunting" not in fact.get("outing", ()):
        return None
    match = _LESSON.fullmatch(fact["account"])
    if not match or match["skill"] not in _MISSES:
        return None
    pupil, mentor, site = match["pupil"], match["mentor"], match["site"]
    name = str(speaker.name)
    witnesses = fact.get("witnesses", ())
    cats = getattr(owner, "all_cats", {})
    personal = (direct and speaker.ID in witnesses and pupil != mentor
                and sum(str(cats[i].name) == name for i in witnesses if i in cats) == 1)
    teacher = personal and name == mentor
    student = personal and name == pupil
    learner = "I" if student else pupil
    guide = "I" if teacher else mentor
    mistake, advice = _MISSES[match["skill"]]
    if match["prey"]:
        prey = match["prey"]
        if teacher:
            return f"You should’ve seen {pupil} at {site}. That {prey} never stood a chance."
        if student:
            return f"I caught a {prey} at {site}! {mentor} saw me do it."
        return f"{pupil} caught a {prey} out at {site} with {mentor}."
    target = "me" if student else pupil
    if match["left"]:
        group = "We" if direct else "They"
        return f"{guide} showed {target} how to {advice} at {site}. {group} let the {match['left']} go."
    if guarded and teacher:
        return f"{pupil} and I went over it again at {site}. That’s between us."
    start = f"{learner} {mistake} at {site}."
    if student and close:
        start += " I could’ve sunk into the ground."
    return f"{start} {guide} showed {target} how to {advice}."


# Only retell the witnessed outcome, never a different branch of the same patrol.
_RETURN_STORIES = {
    "b0a896a9c28c9a22a74e6a5a7be9b4998675b2d5940aaa939b619398a953f795": "squirrels",
    "bcdac7a4da51e85d3c7dd1e0607359e1ad3b59dc142a140ea9f49e30343014b3": "awkward",
    "f0aacfae63daa5126b81f7fbf0334b922a7fda1766893ee5316b8ed26a1ace4f": "contest",
    "bfb816bee4a6d6f25db85ec9ef89943d59787416371f341d54408c7f0690cc1c": "ragwort",
    "68c92e191d90b6f41c6d7209ab083d04801d6127cacde2bd4d2001147d635bcc": "scent",
}


def return_story(fact, speaker, owner, direct, close, guarded, voice):
    origin = fact.get("origin")
    if not isinstance(origin, dict) or not isinstance(origin.get("source_contract"), str):
        return None
    story = _RETURN_STORIES.get(origin["source_contract"])
    if not story:
        return None
    account = fact["account"]
    witnesses = fact.get("witnesses", ())
    cats = getattr(owner, "all_cats", {})
    direct = direct and speaker.ID in witnesses
    name = str(speaker.name)
    personal = direct and sum(str(cats[i].name) == name for i in witnesses if i in cats) == 1
    party = "We" if direct else "They"
    if story == "squirrels":
        hunter, found, _ = account.partition(" waits until the ground squirrels ")
        if not found:
            return None
        if guarded:
            return f"{party} caught a few ground squirrels. The rest got away."
        if personal and hunter == name:
            if close:
                return "You’d have been proud of me. I waited until those ground squirrels were well clear of their holes before I gave the signal. We caught several!"
            return "I waited until the ground squirrels were a good leap from their burrows. One flick of my tail and we all sprang together. We caught several that way."
        return f"{hunter} gave the signal just as the ground squirrels moved away from their holes. {party} caught several before the rest dived underground."
    if story == "awkward" and "hastily dismisses the idea" in account:
        if personal and f", {name} hastily dismisses" in account:
            return ("Next time I suggest a hunting contest, stuff a mouse in my mouth, will you? No one said a word."
                    if close or voice == "wry" else
                    "I asked who could catch the most prey. You should’ve seen their faces. I dropped it.")
        proposer = account.split("hastily dismisses the idea", 1)[0].rpartition(", ")[2].strip()
        if proposer:
            return (f"{proposer} suggested a hunting contest. No one took them up on it."
                    if not direct else f"{proposer} suggested a hunting contest. After that, none of us knew what to say.")
    if story == "contest" and "agrees to the competition" in account:
        if direct and not guarded:
            return "We split up to see who could catch the most. I’d have liked to win, but you should’ve seen what we all brought back!"
        return f"{party} made a contest of it. Every cat came back loaded with prey."
    if story == "ragwort" and "Ragwort" in account:
        if personal and f"{name} has it safely stored" in account:
            if guarded:
                return "I got the ragwort under cover before the storm."
            return "Ragwort’s easy to find, even this late in the season. Follow your nose. I got it put away before the thunder started, and I can still taste it."
        return "The ragwort was safely tucked away by the time the thunder started."
    if story == "scent" and "disperses the scent" in account:
        if personal and f"before {name} can investigate" in account:
            return "I caught a scent on the border. Then the wind shifted and it was gone. I couldn’t tell you what it was."
        return "A gust blew the scent away before anyone could tell what had left it."


def spoken(fact, speaker, listener, owner=None):
    """Give the story and a separate answer to a question about its source."""
    from dialogue.voices import disposition, temperament, upbringing

    account = fact["account"]
    if fact.get("quoted_report"):
        return account, "Did you see it happen?", fact["source_text"]
    chain = fact.get("chain", ())
    source = fact.get("source_text", "")
    if not chain and fact.get("topic") == "patrol_warning":
        return fact["statement"], "Did you see it yourself?", source
    if not chain and fact.get("recovered"):
        return account, "How did you find out?", source
    direct = fact.get("firsthand") and not chain
    bond = disposition(speaker, listener)
    close = bond in ("close", "devoted")
    guarded = bond in ("guarded", "hostile")
    voice = temperament(speaker)
    home = upbringing(speaker)
    if chain:
        teller = getattr(owner, "all_cats", {}).get(chain[-1])
        if teller is not None:
            name = str(teller.name)
        else:
            name, sep, _ = fact["statement"].partition(" told me what happened. ")
            if not sep:
                name = ""
        lead = "Word gets around." if guarded else "I wasn’t out there myself."
        question = "Who told you?"
        answer = (f"{name} did." if name else source)
        if name and source == f"{name} was on that patrol.":
            answer = f"{name} did. They went along."
    elif direct:
        lead = ("You’ll want to hear this." if close and voice == "blunt" else
                "Come sit with me a moment." if close else
                "All right. Once." if guarded else "Did I tell you about our patrol?")
        question = "Where did you go?"
        prefix = "I was on that patrol in "
        answer = source.removeprefix(prefix)
        if source.startswith(prefix) and " border - " in answer:
            answer = "Along " + _border(answer.removesuffix(".")) + "."
        elif answer in ("Huge boulder.", "Bat cave.", "Well."):
            answer = "Out by the " + answer.lower()
        elif answer == "Training hollow.":
            answer = "To the training hollow."
        if not source.startswith(prefix):
            question, answer = "Did anyone see it happen?", source
    else:
        lead = ("I kept an ear out for you." if close else
                "I’ll tell you what I heard." if not guarded else "Only heard a little.")
        question = "Were you there?"
        answer = "No. I heard it from the patrol when they got back."
    if source.startswith("The death was reported"):
        return account, "Did anyone see who did it?", "No one’s been able to say who did it."

    found = rescue(account)
    if found:
        rescuer, kit = found
        if direct:
            brought = ("We brought the little one home from patrol." if str(getattr(speaker, "name", "")) == rescuer
                       else f"{rescuer} carried the little one back with us.")
        elif chain:
            brought = f"I heard {rescuer} carried the little one home."
        else:
            brought = f"The patrol said {rescuer} carried the little one home."
            answer = "No. I heard about it when they got back."
        if guarded:
            ending = "Give the little one room."
        elif close and home == "kittypet":
            ending = "If I had my old blanket, I’d tuck you both into it." if getattr(listener, "moons", 12) < 6 else "I wish I still had my old blanket. It’d make a lovely nest."
        elif close and home in ("loner", "rogue"):
            ending = "I remember my first night with a roof of thorns over my head. I hardly slept."
        elif close and voice == "wry" and getattr(listener, "moons", 12) < 6:
            ending = "Think you can teach our new denmate to pounce on a tail? Somebody else’s, please."
        else:
            ending = "The medicine cats got the little one back on their paws."
        return f"The new kit’s called {kit}. {brought} {ending}", question, answer
    attack = flank_attack(account)
    if attack:
        victim, attacker = attack.groups()
        witnesses = fact.get("witnesses", ())
        cats = getattr(owner, "all_cats", {})
        injured = (direct and speaker.ID in witnesses and str(speaker.name) == victim
                   and sum(str(cats[i].name) == victim for i in witnesses if i in cats) == 1)
        if injured:
            words = f"I barely saw {attacker}. By the time I felt claws in my flank, they were gone."
            if guarded:
                words = f"{attacker[0].upper() + attacker[1:]} caught me in the flank. That’s all."
            elif close and voice == "wry":
                words += " I’ll turn faster next time."
            elif close:
                words += " I keep looking over my shoulder."
        else:
            words = f"{attacker[0].upper() + attacker[1:]} caught {victim} in the flank and vanished."
        return (words if direct else f"{lead} {words}"), question, answer
    summary = short_account(fact, direct)
    if summary:
        return (summary if direct else f"{lead} {summary}"), question, answer
    lesson = hunting_lesson(fact, speaker, owner, direct, guarded, close)
    if lesson:
        return (lesson if direct else f"{lead} {lesson}"), question, answer
    memory = return_story(fact, speaker, owner, direct, close, guarded, voice)
    if memory:
        return (memory if direct else f"{lead} {memory}"), question, answer
    story = trail_story(account, speaker, direct, close, guarded, voice)
    if direct and story != account and not guarded:
        return story, question, answer
    return f"{lead} {story}", question, answer


def for_kit(fact, speaker, listener, owner=None):
    """A kit can hear a small part of the story. Never read the patrol log aloud."""
    words, question, answer = _nursery_words(fact, speaker, listener, owner)
    chain = fact.get("chain")
    source = chain[-1] if chain else fact.get("origin", {}).get("reporter")
    teller = getattr(owner, "all_cats", {}).get(source)
    if teller is not None and teller is not speaker:
        words = f"I heard it from {teller.name}. " + words
    return words, question, answer


def _nursery_words(fact, speaker, listener, owner):
    from dialogue.voices import disposition, temperament, upbringing

    bond = disposition(speaker, listener)
    close = bond in ("close", "devoted")
    guarded = bond in ("guarded", "hostile")
    voice = temperament(speaker)
    direct = fact.get("firsthand") and not fact.get("chain")
    account = fact.get("account", "")
    if rescue(account):
        words, _, _ = spoken(fact, speaker, listener, owner)
        return words, "Can we play together?", (
            "Let the little one sleep." if guarded else
            "When you’re both ready. And no pouncing on sleeping kits. That goes for me, too." if close
            else "Give our new denmate a little time to settle in first."
        )
    if fact.get("recovered") or fact.get("source_text", "").startswith("The death was reported"):
        victim = getattr(owner, "all_cats", {}).get(fact.get("recovered"))
        name = str(victim.name) if victim is not None else "One of our Clanmates"
        return (f"{name} died. That’s why it’s so quiet.",
                "Can I sit with you?", "Of course. Come here." if not guarded else "There’s room beside me.")
    party = ("I" if len(fact.get("witnesses", ())) == 1 else "We") if direct else "The patrol"
    if fact.get("topic") == "border_report":
        return ("A rabbit can hop over the border whenever it likes. We can’t.",
                "Why can’t we follow it?",
                "Because the cats on the other side need to eat too. Their kits get hungry just like you.")
    if fact.get("nursery_topic") == "loss":
        return ("Someone died out there. That’s why the grown cats are so quiet.",
                "Can I stay here?", "Of course. Tuck your paws under mine." if close else "You can sit here.")
    warning = fact.get("warning_animal")
    if warning:
        animal, state = warning
        creature = ("an " if animal[0] in "aeiou" else "a ") + animal
        if state == "chased":
            words = f"{party} chased {creature} away."
        elif state == "gone":
            words = f"There was {creature} out there. It can’t hurt anyone now."
        else:
            words = f"The patrol brought back a warning about {creature}."
        if animal in ("hawk", "owl", "eagle"):
            return (words, "What if there’s another one?" if state == "gone" else "Can it see me in here?",
                    "The roof hides you. Stay under cover and call for a grown cat.")
        return (words, "What if it comes here?" if state != "gone" else "What if there’s another one?",
                "Stay in the nursery. I’ll come and find you." if close else "Call out and stay inside. Let the warriors look.")
    if fact.get("nursery_topic") == "food":
        return (f"{party} brought home fresh-kill. I can hear your belly all the way over here.",
                "Was I that loud?", "Louder than a monster on the road!" if close and voice == "wry" else "Only a little. Come and have a bite.")
    if fact.get("nursery_topic") == "leaves":
        return (f"{party} brought some leaves home for the medicine den.",
                "Can I help?", "You can help by keeping those little paws off the piles. It takes ages to sort them.")

    if re.search(r"\bfox(?:es)?\b", account, re.I):
        if re.search(r"\b(?:drove|chased) (?:a |the )?fox (?:away|off)\b", account, re.I):
            lead = f"{party} chased a fox away."
        else:
            lead = "Let me tell you about foxes."
        return (lead + " Picture a warrior with every hair standing on end. A fox can be bigger than that.",
                "Even bigger than you?", "Even bigger than me. If one ever comes near camp, stay in the nursery.")
    kinds = fact.get("outing", ())
    if "training" in kinds:
        return (f"{party} went out to practice. Even warriors miss a pounce sometimes.",
                "Can I try?", "Try landing without waking the whole den." if guarded else
                "Crouch down. Tuck your tail in. Now see if you can catch mine!")
    if "med" in kinds or "herb_gathering" in kinds:
        return (f"{party} went looking for herbs. Some leaves can help a sore paw feel better.",
                "Can I pick some?", "Ask a medicine cat to show you first. Two leaves can look alike and one can make you sick.")
    if "border" in kinds:
        return (f"{party} went to check the edge of our territory. That’s where our land ends.",
                "Is there a wall?", "No fence like the one round my old garden. Cats leave their scent there." if upbringing(speaker) == "kittypet"
                else "No. We leave our scent there so the other Clans know where to stop.")
    if "hunting" in kinds:
        return (f"{party} went hunting. It takes a lot of little mice to feed a whole Clan.",
                "Could I catch one?", "Let’s see you creep up on my tail first." if close else "When you’re an apprentice, you’ll learn how.")
    if guarded:
        return "They’re back. Keep out from under their paws.", "Why?", "They need room to get through."
    if close and voice == "wry":
        return "Want to know what a patrol does? First we check our tails for kits.", "What if you find one?", "Then I have to do this. Got you!"
    return ("A patrol’s a few cats who go out together. It’s easier to look after each other that way.",
            "Can I go too?", "When you’re six moons old. For now, will you keep watch over this nest for me?")

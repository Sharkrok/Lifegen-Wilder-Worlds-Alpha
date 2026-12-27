"""Disagreements in camp. Only refer back to conversations that took place."""
from dialogue.voices import temperament, voice

OPEN = {
    "abrasive": "I’m sick of having to bite my tongue when you walk past. Can we get this over with?",
    "bloodthirsty": "I’d rather settle this with claws. Is there a good reason we shouldn’t?",
    "bold": "Let’s have it out, you and me. What is it about me that bothers you?",
    "clever": "I can think of six ways to start an argument with you. Do you know a way to finish one?",
    "compassionate": "I don’t like how I feel after we quarrel. Do you feel it too?",
    "dark_minded": "We could keep the whole Clan guessing which of us will snap first. Or we could talk.",
    "disciplined": "If we’re on watch together, I need to know you’ll listen. Can we settle a few things?",
    "eccentric": "I just caught myself telling a beetle what I ought to say to you. Have you got a moment?",
    "gentle": "Could we start again? Even if all we do is say good morning without bristling.",
    "gloomy": "We’ll probably end up hissing at each other again. I’d still like to try talking.",
    "honest": "I don’t like the way we treat each other. There, I’ve said it. What do you think?",
    "insecure": "I keep thinking I must have done something. Will you tell me if I have?",
    "loyal": "If a fox came through that entrance, we’d fight side by side. Why can’t we share a clearing?",
    "playful": "I nearly tried to make you laugh just now. Then I thought you might think I was laughing at you.",
    "proud": "I’m not asking you to like me. But I’d like to know why we rub each other the wrong way.",
    "reserved": "Can we talk out of earshot? I don’t want the whole den joining in.",
    "shy": "Please let me get this out before I lose my nerve. I hate it when we fight.",
    "sociable": "Ever notice how quiet it gets when we sit near each other? I’d like that to change.",
    "wise": "We’re both good at explaining why we’re right. What if we took turns listening?",
}


def opening(other, bond, now):
    tags = voice(getattr(getattr(other, "personality", None), "trait", ""))
    line = OPEN.get(next(iter(tags), ""), "Can we talk about why we keep snapping at each other?")
    if now // 4 % 2:
        if bond.like > 0 and bond.trust < 0:
            line = "I like your company. It’s trusting you that’s hard. Can we talk about why?"
        elif bond.trust > 0 and bond.like < 0:
            line = "I’d trust you to watch my back. I just wish we could stand one another in camp."
        else:
            line = {
                "quiet": "I’ve been going the long way round the clearing to avoid you. Could we talk?",
                "wry": "Are we going to spend the rest of our lives growling at each other? My throat’s getting sore.",
                "blunt": "I’d rather hear what you think of me from your own mouth. Go on.",
                "plain": "I’m tired of taking the long way round camp to keep out of your way. Can we talk?",
            }[temperament(other)]
    return f"“{line}”"


def hurt_words(other):
    return {
        "quiet": "“I waited until we were alone to ask. Did you mean what you said to me?”",
        "blunt": "“I’m still angry about what you said. You’ve had time to think. Have you got anything to add?”",
        "wry": "“I thought of a fine answer to that insult. A bit late now, isn’t it?”",
        "plain": "“I keep going over what you said to me. What did I do to deserve that?”",
    }[temperament(other)]


def approach(other, bond, now, previous):
    if previous and now - previous[0] < 8:
        return None
    words = opening(other, bond, now)
    if previous and words == previous[1]:
        # Switch between personal and situational openings without suggesting
        # the player actually answered the last invitation.
        words = opening(other, bond, now + 4)
    return words


def delay(other, action):
    tags = voice(getattr(getattr(other, "personality", None), "trait", ""))
    if action == "story_rival_space":
        return 4
    if action == "story_rival_pushback":
        return 3 if tags & {"reserved", "shy", "insecure", "dark_minded"} else 2
    return 2 if tags & {"reserved", "shy", "gloomy"} else 1


def truce_visit(other, row, *, isolated=False):
    truce = row["truce"]
    if not truce["patrols"]:
        if isolated:
            return ("“Three moons and we never got sent out together. Are we still keeping that promise?”",
                    "“I’ll watch your back,” you call. A voice comes through the brambles. “And I’ll watch yours.”")
        return ("“Three moons and we never did get put on the same patrol. Does our promise still count?”",
                "“Even if it takes three more,” you say. {cat} settles beside your nest. “I can wait.”")
    if row["resolved"]:
        if isolated:
            return ("“I miss hearing our names called together for patrol. Can you hear me from there?”",
                    "“I can pick out your pawsteps from here,” you say. {cat} takes a few loud steps. “Even now?”")
        return ("“I’ve missed hearing our names called together. Can I keep you company here instead?”",
                "You scoot over. {cat} tucks cold paws under the edge of your nest, just as if you’d always been friends.")
    if not truce["worked"]:
        return ("“We kept our truce, but I still can’t tell when you want me to stop. Show me again?”",
                "You twitch one ear. {cat} stops halfway through a step and holds a paw in the air until you nod.")
    if truce["worked"] < truce["patrols"]:
        return ("“When our patrol went well, what did we do differently?”",
                "“We waited for each other,” you say. {cat} thinks for a while. “I can do that again.”")
    if isolated:
        question = {
            "quiet": "I felt safe with you on patrol. It’s easier to say it with a wall of thorns between us.",
            "blunt": "Our truce is up. I’d still pick you for my patrol. Would you pick me?",
            "wry": "Three moons on patrol together, and now we need a wall of thorns to keep us apart?",
            "plain": "I liked being on patrol with you. Do you think we could keep doing that?",
        }[temperament(other)]
        return (f"“{question}”", "“Save me a place on the next patrol we can both join,” you call. "
                "“Right beside me,” {cat} calls back.")
    question = {
        "quiet": "I felt safe with you out there. I thought it might be easier to say that here.",
        "blunt": "Our three moons are up. I still want you beside me on patrol. Surprised?",
        "wry": "Three moons of watching each other’s backs. Mind if I take a turn watching your nest?",
        "plain": "We worked well together out there. I’d like to try getting along in camp too.",
    }[temperament(other)]
    return (f"“{question}”", "“Save me a spot when I’m well again,” you say. {cat} nods. “Right beside me.”")


def late_truce(other, row):
    truce = row["truce"]
    if not truce["patrols"]:
        return "“We never got sent out together during our truce. I meant what I promised. Did you?”"
    if row["resolved"]:
        return "“That truce ended a while ago. I still look for you when they call the patrols. Will you eat with me?”"
    if not truce["worked"]:
        return "“I keep thinking about that patrol. Could we try the signals again, just here in camp?”"
    if truce["worked"] < truce["patrols"]:
        return "“Remember our truce? We worked well together sometimes. What made the difference?”"
    return {
        "quiet": "“I never quite found the words when our truce ended. I felt safe with you out there.”",
        "blunt": "“Our three moons are long past. I’d still pick you for my patrol. Would you pick me?”",
        "wry": "“We survived a truce. Feeling brave enough to share a mouse?”",
        "plain": "“Our truce is over, but I miss working together. Can we share a meal?”",
    }[temperament(other)]


def patrol_again(other, duty, worked, *, apart):
    last = "last hunt" if duty["kind"] == "hunting" else "last border patrol"
    if duty["worked"]:
        start = f"On your {last} together you knew just when to move. You look to {other.name} again."
    else:
        start = f"After the muddle on your {last} together, you make sure {other.name} can see you."
    if apart:
        start += " You keep a few tail-lengths apart as you agreed."
    if worked and duty["worked"]:
        replies = {
            "quiet": "This time {cat} answers straight away, with the smallest flick of a whisker.",
            "blunt": "“Saw it.” {cat} catches your eye. “I was watching for you.”",
            "wry": "“Twice in a row,” {cat} whispers. “We’ll have to keep this quiet.”",
            "plain": "You barely have to signal before {cat} slips into place.",
        }
    elif worked:
        replies = {
            "quiet": "You hold still until {cat} nods. Only then do you realize you’ve been holding your breath.",
            "blunt": "“There!” {cat} whispers. “That’s what I needed you to do last time.”",
            "wry": "“Ah, so that’s what you meant.” {cat} gives you a sheepish grin.",
            "plain": "“I see you.” {cat} waits for you to move first. This time it works.",
        }
    elif duty["worked"]:
        replies = {
            "quiet": "{cat} looks away. “I thought I knew what you meant this time.”",
            "blunt": "“You got it right last time,” {cat} hisses. “What happened?”",
            "wry": "“So much for having that figured out.” {cat}’s ears flatten.",
            "plain": "You both stop. “I thought we had it,” {cat} mutters. So did you.",
        }
    else:
        replies = {
            "quiet": "{cat} takes a step back, looking as frustrated as you feel.",
            "blunt": "“Again?” {cat} bites back the rest, digging claws into the ground.",
            "wry": "“Getting in the way again. At least we’re both good at it,” {cat} mutters.",
            "plain": "“Let me go first,” {cat} whispers. “We can’t keep doing this.”",
        }
    return start, replies[temperament(other)]


def revisit(other, row):
    intent = row.get("intent")
    if truce := row.get("truce"):
        if not truce["patrols"]:
            return "“Three moons, and we never went out together once. I’d still watch your back if you needed me. Would you watch mine?”"
        if row["resolved"]:
            return "“I used to dread hearing our names called together. Yesterday I caught myself hoping for it. Will you share a meal with me?”"
        if not truce["worked"]:
            return "“We kept our quarrel in camp, like we promised. I still can’t tell what you’re going to do out there. Can we practise together?”"
        if truce["worked"] < truce["patrols"]:
            return "“Some days I could tell what you meant with one glance. Other days I might as well have been watching a tree. What changed?”"
        if temperament(other) == "quiet":
            return "“I felt safer with you beside me. I wanted you to know that, even if we still don’t agree.”"
        return "“We make a good patrol. Do you suppose we could manage a whole meal without arguing, too?”"
    duty = row.get("duty")
    if duty:
        if duty.get("signal"):
            if duty["worked"]:
                return "“That little ear flick worked. I saw it and knew just what to do. We should keep it.”"
            return "“I missed your signal. Next time, wait till you see me nod before you move.”"
        if not row["resolved"] and duty.get("previous") is not None:
            if duty["worked"] and not duty["previous"]:
                return "“I dreaded going on patrol with you after the way we got tangled up. This time we worked together. Can we try that here?”"
            if not duty["worked"] and duty["previous"]:
                return "“On one patrol I knew exactly what you meant. On the next I couldn’t read you at all. What did I miss?”"
        if duty["worked"]:
            if row["resolved"]:
                return "“When we were out together, I knew I could count on you. I want it to feel like that in camp, too.”"
            if intent == "story_rival_space":
                return "“We managed to work together on patrol without getting under each other’s paws. Could we try sitting together now?”"
            if duty["kind"] == "hunting":
                return "“I saw your signal on that hunt. You could have left me to blunder on. I’m glad you didn’t.”"
            return "“You picked up that trail before I did. I should have said so at the border.”"
        if intent == "story_rival_space":
            return "“I tried to give you room on patrol. I think we gave each other so much room we forgot to listen.”"
        return "“I keep thinking about how we got in each other’s way on patrol. Can we agree on a signal for next time?”"
    if row.get("signal") and intent == "story_rival_listen":
        return "“I caught myself practising that ear flick in my nest. Think the others will wonder what we’re up to?”"
    if intent == "story_rival_space":
        return "“I’ve been keeping my distance like we agreed. Would you mind if I sat with you now?”"
    if row["resolved"]:
        if intent == "story_rival_apology":
            return "“I wasn’t sure you meant it when you said you were sorry. I believe you now.”"
        return "“Do you know, I saw you coming across camp and I was actually glad to see you.”"
    if intent == "story_rival_pushback":
        pool = ("I still think you were wrong. I’d like to know why you see it so differently.",
                "We didn’t settle anything last time. Will you give me a chance to say my piece?",
                "I’m still bristling over what you said. I’d sooner hear you out than keep guessing what you meant.")
    elif intent == "story_rival_apology":
        pool = ("You said you were sorry. I’ve been wondering what I ought to say back.",
                "I know you meant it. Give me a little time to stop expecting a fight.",
                "I’ve been turning your apology over in my head. I could have handled things better too.")
    else:
        pool = ("You listened when I needed to talk. Is there something you’ve been wanting to say to me?",
                "I nearly snapped at you just now. Then I remembered you gave me a chance to speak.",
                "It’s easier to talk to you when the others can’t hear. Can we find somewhere quiet?",
                "Could we share a piece of prey without arguing yet, do you think?")
    return f"“{pool[(row['stage'] - 1) % len(pool)]}”"


def answer(other, row, action):
    style = temperament(other)
    if action == "story_rival_truce":
        reply = {
            "quiet": "“I’d like that. I hate wondering if you’ll come when I call.”",
            "wry": "“Three moons? That’s a long time to be civil. You’re lucky I like a challenge.”",
            "blunt": "“If you see danger, warn me. I’ll do the same for you.”",
            "plain": "“Agreed. Once we’re out of camp, we watch each other’s backs.”",
        }
        return {"respect": 2}, (f"“For the next three moons, can we leave our quarrel in camp?” you ask. "
                               f"{other.name} nods. {reply[style]}")
    if action == "story_rival_listen" and row.get("truce") and not row["resolved"]:
        if not row["truce"]["patrols"]:
            return {"respect": 2}, f"“Of course I would,” you tell {other.name}. “You’re my Clanmate.”"
        if not row["truce"]["worked"]:
            return {"trust": 2}, f"You and {other.name} spend a few minutes taking turns signalling when to stop and when to move."
        if row["truce"]["worked"] < row["truce"]["patrols"]:
            return {"trust": 2, "respect": 2}, f"“We waited for each other,” you tell {other.name}. “The times we got it right, I mean.” A slow nod. “Let’s keep doing that.”"
        if style == "quiet":
            return {"trust": 3, "comfort": 2}, f"“You can still count on me,” you tell {other.name}. For once, the silence that follows feels easy."
        if style == "blunt" and row.get("late_truce"):
            return {"trust": 3, "respect": 2}, f"“I would,” you tell {other.name}. “Even if we argue all the way home.”"
        return {"trust": 3, "comfort": 2}, f"You and {other.name} share a meal. It’s almost gone before either of you remembers to be wary."
    if action == "story_rival_space":
        return {"respect": 3}, f"“Let’s give each other some space,” you suggest. {other.name} nods. “A moon, then.”"
    if action == "story_rival_listen" and row.get("duty"):
        if row["duty"].get("signal"):
            return {"respect": 2, "trust": 2}, f"You and {other.name} practise the signal again. This time you both wait for a nod in reply."
        return {"trust": 4, "comfort": 2}, (
            f"“If I flick my ear like this, will you wait for me?” you ask. {other.name} tries it. "
            "You stop mid-stride. “Good. Now we both know what it means.”")
    if row["resolved"]:
        return {"like": 3, "comfort": 3}, f"You make room beside you. {other.name} sits close enough that your tails almost touch."
    if action == "story_rival_apology":
        lines = {
            "quiet": "“I’m sorry,” you say. {cat} looks up. “I thought it was all my fault.”",
            "blunt": "“I was wrong to take it out on you,” you admit. {cat} studies your face. “Then show me you mean it.”",
            "wry": "“I’m sorry,” you tell {cat}. “I had a very good retort ready,” comes the surprised reply. “Now what do I do with it?”",
            "plain": "You tell {cat} what you wish you’d done differently. “I needed to hear that. Thank you.”",
        }
        gains = {"trust": 3, "respect": 2} if style == "blunt" else {"trust": 5, "like": 2}
    elif action == "story_rival_pushback":
        lines = {
            "quiet": "You tell {cat} what hurt you. A reply seems to catch in their throat. You wait, but none comes.",
            "blunt": "“And what about the way you treat me?” you demand. {cat}’s tail lashes. “I knew we’d get nowhere.”",
            "wry": "“It isn’t funny to me,” you tell {cat}. For once, there’s no quick answer.",
            "plain": "“I’ve got just as much cause to be angry,” you say. {cat} turns away, ears flat.",
        }
        gains = {"comfort": -3, "trust": -1} if style == "quiet" else {"like": -3, "trust": -3}
    else:
        lines = {
            "quiet": "You wait through a long silence. At last {cat} murmurs, “I hate having to wonder which of us will say the wrong thing.”",
            "blunt": "“I want you to hear me out for once,” {cat} says. You do. By the time it’s your turn, both your pelts lie flat.",
            "wry": "You let {cat} talk until there’s nothing left to say. “Well,” comes a faint purr. “We managed that without losing any fur.”",
            "plain": "“I keep expecting you to interrupt,” {cat} admits. You flick an ear. “Go on. I’m listening.”",
        }
        gains = {"trust": 4, "comfort": 2}
    return gains, lines[style].format(cat=other.name)

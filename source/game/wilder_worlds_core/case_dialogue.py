"""Private replies on the trail of a Clanmate's death."""
from dialogue.voices import disposition, temperament, upbringing


def willing(cat, player):
    """A cat with second thoughts can keep a secret even if they still like you."""
    rel = cat.relationships.get(player.ID)
    return (rel is not None and rel.trust >= 25 and rel.like >= 20
            and disposition(cat, player) not in ("hostile", "guarded"))


def help_offer(cat, player, victim):
    name = cat.name
    if disposition(cat, player) == "devoted":
        return f"“You’ve been out there alone all this time?” {name} gets up. “Move over. I’m coming.”"
    if upbringing(cat) == "kittypet":
        return f"“My housefolk used to walk right over things they’d dropped. Let’s go back and look again.” {name} falls in beside you."
    if temperament(cat) == "quiet":
        return f"{name} presses a shoulder to yours. “Show me where you last picked up {victim.name}’s scent.”"
    if temperament(cat) == "blunt":
        return f"“Fine. I’ll take one side of the trail, you take the other.” {name} is already on the way out of camp."
    return f"“I keep thinking about {victim.name} too.” {name} flicks an ear toward the entrance. “Where do we start?”"


def reply(cat, player, victim, culprit, *, share=False, repeat=False):
    """Only pass a name through to speech when the speaker can actually share it."""
    feeling = disposition(cat, player)
    manner = temperament(cat)
    name = cat.name
    if feeling == "hostile":
        return f"“You’ve got some nerve coming to me.” {name} shoulders past you."
    if feeling == "guarded":
        return f"{name} glances at the cats behind you. “Who else is going to hear what I tell you?”"
    if share and culprit and willing(cat, player):
        if cat is culprit:
            return f"{name} looks down at their paws. “I did it. I killed {victim.name}. I wanted you to hear it from me.”"
        if feeling == "devoted":
            return f"{name} leans in until your whiskers touch. “Promise you won’t go after {culprit.name} alone. Please. That’s who killed {victim.name}.”"
        if manner == "blunt":
            return f"“{culprit.name} killed {victim.name}.” {name} holds your gaze. “There. I’ve said it.”"
        if upbringing(cat) == "kittypet":
            return f"{name} draws you behind the den. “I’d give up a warm spot by the fire to be wrong about this. It was {culprit.name}.”"
        return f"“It was {culprit.name}.” {name} barely gets the words out. “I didn’t know how to tell you.”"
    if repeat:
        if feeling in ("devoted", "close"):
            return f"“I wish I had something else to give you.” {name} pats the moss beside them. “Stay a little while?”"
        return f"{name} sighs. “You asked me that already. What’s changed?”"
    if feeling in ("devoted", "close"):
        return f"“I’ve gone over it in my head so many times.” {name} rests a chin on your shoulder. “I can’t tell you anything for certain.”"
    if manner == "blunt":
        return f"“I won’t put a name to it on a hunch.” {name} goes back to washing."
    if manner == "quiet":
        return f"{name} keeps picking at a loose strand of moss. “Could we leave it for today?”"
    if upbringing(cat) in ("rogue", "loner"):
        return f"“Where I grew up, a careless word could get you chased off your own patch.” {name} shakes their head."
    return f"“I’m sorry about {victim.name}.” {name} hesitates. “That’s all I can say.”"


def challenge(cat, player, victim):
    # A failed challenge should never identify the murderer by the response alone.
    feeling = disposition(cat, player)
    if feeling in ("close", "devoted"):
        return f"{cat.name} takes a step back. “You really think I could do that? After everything you and I have been through?”"
    if feeling == "hostile":
        return f"“You want me out of your way so badly you’d use {victim.name} to do it?” {cat.name} bares their teeth."
    if temperament(cat) == "quiet":
        return f"“Is that what the others think, too?” {cat.name} slips away before you can answer."
    return f"“That’s all you’ve got?” {cat.name} lashes their tail. “Come back when you can prove it.”"


def confession(cat, player, victim):
    if cat is player:
        return f"You step into the clearing. “I killed {victim.name}.” The last murmurs die away."
    if disposition(cat, player) in ("devoted", "close"):
        return f"{cat.name} looks straight at you as the Clan gathers. “You were right. I killed {victim.name}. I’m sorry you had to drag it out of me.”"
    if temperament(cat) == "blunt":
        return f"“Stop asking the others.” {cat.name} raises their voice so the Clan can hear. “I killed {victim.name}.”"
    return f"The cats nearest {cat.name} fall quiet. “I did it,” {cat.name} says again, louder. “I killed {victim.name}.”"


def receptive(cat, player):
    return disposition(cat, player) not in ("hostile", "guarded")


def stand(cat, player, victim, killer, informed, promised):
    name = cat.name
    if not willing(cat, player):
        if disposition(cat, player) == "hostile":
            return f"“You want me to put my neck out for you?” {name} snorts. “Ask someone else.”", False
        return f"{name} looks away. “Before I say anything, I’d like to know who else you’ve asked.”", False
    if not informed:
        return f"“I could stand beside you,” {name} says slowly. “But if they ask me what happened to {victim.name}, what can I tell them?”", False
    if reluctance(cat, player, killer) >= 20:
        return f"{name} digs a claw into the earth. “I know what happened. I can’t be the one to say it in front of everyone.”", False
    if promised:
        return f"“You gave me your word.” {name} takes a long breath. “I’m giving it back. We’ll tell them together.”", True
    if temperament(cat) == "quiet":
        return f"“You’ll go first, won’t you?” {name} waits for your nod. “All right. I’ll speak after you.”", True
    if temperament(cat) == "blunt":
        return f"“About time.” {name} gets to their paws. “When you’re ready, come and find me.”", True
    return f"{name} brushes your shoulder with theirs. “When everyone turns to look at you, I’ll be right there.”", True


def reluctance(cat, player, killer):
    """Someone protecting a loved one may hesitate even with a friend."""
    if cat is killer:
        return 25 if temperament(cat) == "blunt" else 15
    if disposition(cat, killer) in ("close", "devoted"):
        return 10 if disposition(cat, player) == "devoted" else 25
    return 0


def opening(cat, player, victim, repeat):
    stance = disposition(cat, player)
    if stance == "hostile":
        return "You again? Make it quick." if repeat else "What do you want from me?"
    if stance == "guarded":
        return "Why are you asking me about this?"
    if repeat:
        return "Still keeping you awake, is it?" if stance in ("close", "devoted") else "Did you find something?"
    if stance == "devoted":
        return "Come here. You’ve got that look again. We can talk where it’s quiet."
    if upbringing(cat) == "kittypet":
        return "I used to sit up all night waiting for the flap to click. I’m doing it again, aren’t I?"
    if cat.moons < 12:
        return f"Is this about {victim.name}? I can stay a little while."
    return {"quiet": "Could we go a bit farther away from the others?",
            "blunt": "Go on. Ask me.",
            "wry": "I’d offer to share a mouse, but I doubt either of us is hungry.",
            "plain": f"You wanted to talk about {victim.name}?"}[temperament(cat)]


def listen(cat, player, victim):
    if not receptive(cat, player):
        return f"“You can sit there all night.” {cat.name} turns away. “I’m done talking.”"
    if disposition(cat, player) in ("devoted", "close"):
        return f"You sit flank to flank until {cat.name} speaks. “I hate how quiet it gets when someone says {victim.name}.”"
    if upbringing(cat) == "kittypet":
        return f"“When someone went missing, my housefolk used to call and call.” {cat.name} swallows. “I keep wanting to do that.”"
    if temperament(cat) == "blunt":
        return f"“I haven’t got an answer for you.” After a pause, {cat.name} adds, “Thanks for waiting, though.”"
    return f"“I keep going over it.” {cat.name} lets out a long breath. “It helps to have someone here.”"


def compare(cat, player, matches):
    """Compare only what the MC has actually collected. Never certify a suspect."""
    if not receptive(cat, player):
        return f"“Find somebody else to do your sniffing.” {cat.name} flicks the hairs back at you."
    if not matches:
        return f"{cat.name} turns the tuft over with one claw. “Could’ve blown in from anywhere.”"
    if len(matches) > 2:
        return f"“Half the Clan, at a guess.” {cat.name} nudges the tuft back. “Have you got anything else?”"
    names = " or ".join("me" if c is cat else str(c.name) for c in matches)
    if any(c is cat for c in matches):
        return f"“That could be from {names}.” {cat.name} lifts a paw. “See? Same color. It doesn’t tell you what happened.”"
    if temperament(cat) == "quiet":
        return f"{cat.name} lowers their voice. “Maybe {names}? Please don’t tell anyone I said that. I could be wrong.”"
    return f"“Looks like it could be from {names}.” {cat.name} sniffs again. “I wouldn’t swear to it.”"


def private_confession(cat, player, victim):
    if disposition(cat, player) in ("devoted", "close"):
        return f"“I kept hoping you’d stop asking.” {cat.name} leans close. “I killed {victim.name}. What are you going to do?”"
    if temperament(cat) == "blunt":
        return f"{cat.name} steps between you and the clearing. “Yes. I killed {victim.name}. Now what?”"
    return f"“I did it.” You almost miss the words. {cat.name} won’t meet your eyes. “I killed {victim.name}.”"


def reminder(cat, player, victim):
    if not receptive(cat, player):
        return f"“I’ve said enough.” {cat.name} brushes past you."
    if disposition(cat, player) == "devoted":
        return f"“I told you because I trust you.” {cat.name} touches noses with you. “You don’t have to decide tonight.”"
    return f"{cat.name} glances around. “I already told you what happened to {victim.name}. Have you told anyone else?”"


def answer(cat, player, choice, confession):
    close = disposition(cat, player) in ("close", "devoted")
    if choice == "promise":
        if confession:
            reply = "I don’t deserve that. I’m glad it was you I told." if close else "I’ll hold you to that."
        else:
            reply = "Thank you. I’m scared of what’ll happen if they find out who told you."
        return f"You promise to keep quiet. {cat.name} lets out a breath. “{reply}”"
    if choice == "warn":
        reply = ("I know. I just wanted a little longer with you." if close else "Give me a moment first."
                 ) if confession else "Then leave my name out of it. Please."
        return f"You tell {cat.name} you mean to go to the Clan. “{reply}”"
    if temperament(cat) == "blunt":
        return f"You ask for time. “Fine.” {cat.name} rises to leave. “You know where to find me.”"
    return f"“I need to think.” You feel {cat.name} move away, giving you room."


def broken_word(cat, player):
    if disposition(cat, player) in ("devoted", "close"):
        return f"Later, {cat.name} catches you alone. “You could’ve told me you’d changed your mind. I trusted you.”"
    if temperament(cat) == "blunt":
        return f"“So much for your word.” {cat.name} brushes past you."
    return f"Across the clearing, {cat.name} mouths two words. “You promised.”"

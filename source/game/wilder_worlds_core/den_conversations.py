"""Player-facing choices in the medicine den. Reading them never advances the world."""
from random import Random

from dialogue.voices import disposition, temperament
from .services import rank


def pick(options, prior, kind, cat, tick):
    """Prefer new subjects, then the one the player chose longest ago."""
    last = {row.get("topic"): row["tick"] for row in prior if row["kind"] == kind}
    rng = Random(f"den|{kind}|{cat.ID}|{tick}")
    return min(options, key=lambda scene: (last.get(scene[0], -1), rng.random()))


def colleague_scene(kind, other, actor, prior, tick):
    name = str(other.name)
    voice = temperament(other)
    tense = disposition(other, actor) in ("hostile", "guarded")
    if kind == "mentor":
        challenge = {"wry": "I can see that eye opening.", "quiet": "Close your eyes. Take your time.",
                     "blunt": "Eyes shut. You won’t always have daylight."}.get(voice, "No peeking this time.")
        options = (
            ("scent", f"Your paws itch to be out with the other apprentices. {name} nudges a bundle under your nose. “{challenge}”",
             ("Try it by scent", f"You take your time. {name} makes you describe the scent before you give the name. This time it sticks."),
             ("Admit what you miss", f"“Sometimes I miss training with the others.” {name} is quiet for a moment. “I used to watch them leave, too.”")),
            ("listening", f"“Pretend I’m a patient,” {name} tells you, lifting one paw stiffly off the ground. “My paw’s fine.” Your mentor waits. “What would you ask me?”",
             ("Ask about the walk here", f"“How did you get down the slope?” {name} puts their paw down. “Backward, as it happens. Now you know which way it hurts to bend it.”"),
             ("Ask why they came", f"“My denmates made me,” {name} grumbles. You nearly believe it. “Good. Now you know who else might have seen me limp.”")),
            ("night_call", f"“Someone calls you out of your nest in the dark. I’m away gathering herbs. Where do you go first?” {name} waits for you to answer.",
             ("Find supplies in the dark", f"“I’d want to know where everything is.” You shut your eyes and feel your way to the cobwebs. When you open them, {name} is picking moss off your nose."),
             ("Find out who called", f"“I’d ask what happened before I went anywhere.” {name} nods. “And you’d know what to take with you.”")),
            ("uncertain", f"“You went very quiet when I asked you about those leaves.” {name} settles beside you. “Were you afraid of getting it wrong?”",
             ("Compare the leaves", f"You lay them side by side. {name} turns one over and you feel the fine down underneath it. No wonder they looked alike."),
             ("Ask about their first mistake", f"{name} sighs. “I carried a mouthful of wet moss all the way back to camp before I remembered where I’d left my herbs.” You start breathing a little easier.")))
    elif kind == "pupil":
        admission = {"quiet": "I did know that one. I was just thinking.", "blunt": "I could answer if you’d let me.",
                     "wry": "Do you want me to guess or shall I wait for you to tell me again?"}.get(voice, "I knew that one.")
        options = (
            ("answer", f"“{admission}” {name} stares at the leaves. You realise you’ve been answering your own questions before your apprentice gets a chance.",
             ("Let them lead", f"You put the next bundle down and wait. {name} tells you what it is and where to find more."),
             ("Admit your mistake", f"“I kept interrupting you.” That draws a surprised purr from {name}. “I was going to tell you that.”")),
            ("welcome", f"{name} crouches at the den entrance. “How do you get a frightened kit to come in? I tried telling one there was nothing to be scared of.”",
             ("Play the frightened kit", f"You hide behind a frond. {name} peers under it, then lies down and asks if there’s room for two. You wriggle over."),
             ("Tell them what scared you", f"“I hated the smell at first. Everyone kept asking which paw hurt.” {name} sniffs the air as though they’ve never been here before.")),
            ("damp", f"“I put the driest moss on top,” {name} tells you proudly. When you lift the top layer of moss, your pads come away wet.",
             ("Let them find the damp", f"You ask {name} to make a nest for you. Halfway through, they stop and begin spreading the moss out to dry."),
             ("Explain what you found", f"You turn the heap over together. “I checked the top twice,” {name} mutters. “I never thought to check underneath.”")),
            ("interrupt", f"“If I think you’ve missed something, do I tell you in front of the patient?” {name} asks. “I don’t want them to think you don’t know what you’re doing.”",
             ("Rehearse speaking up", f"You pretend to walk past a thorn in a pad. “Wait!” {name} calls. You wait. “Oh. That was easier than I thought.”"),
             ("Agree on a signal", f"You agree that a tap on your shoulder means you should look again. {name} tests it at once. You’ve got a burr behind your ear.")))
    else:
        opener = "You moved my bundles again." if tense else "You always put the oldest ones nearest the entrance."
        invitation = ("We can disagree about the rest later. Have you eaten?" if tense else
                      "I’ve brought enough for two. Are you going to let me eat it all?" if voice == "wry" else
                      "I saved you a bite. You missed the last meal.")
        options = (
            ("stores", f"{name} pauses by the herb stores. “{opener}” You want the older leaves used first. They’re worried about damp getting in.",
             ("Sort them together", f"You shift the oldest bundles to a dry ledge within reach. {name} nudges the last one into place beside yours."),
             ("Stand your ground", f"“I’ve thrown out too many good leaves already.” {name} flattens their ears. “And I’ve peeled too many wet ones apart.”")),
            ("watch", f"Twice now you’ve caught {name} lifting their head at the faintest stir from the nests. “I keep thinking I’ve heard someone call.”",
             ("Take the next watch", f"“Go on. I’ll wake you if I hear anything.” {name} mutters that they won’t sleep a wink. A few breaths later you hear a soft snore."),
             ("Listen together", f"You prick your ears. There it is again. A twig squeaks against the den wall. {name} lets out a long breath.")),
            ("meal", f"A mouse lands at your paws. {name} sits down across from you. “{invitation}”",
             ("Share the mouse", f"You split the mouse. For once you get all the way through a meal with {name} without either of you mentioning herbs."),
             ("Ask how they’re doing", f"{name} opens their mouth to give you a list of patients. “I meant you,” you say. The mouse is cold by the time you finish talking.")),
            ("dream", f"“I woke up smelling rain this morning,” {name} tells you. “I heard a voice, too. The words were gone as soon as I opened my eyes.”",
             ("Ask about the voice", f"“I think I knew the voice,” {name} says at last. You agree to remember it in case the dream comes back."),
             ("Leave it for now", f"“I’ve dreamed of rain when I was thirsty,” you tell {name}. “Let’s see what tonight brings before we trouble the leader.”")))
    return pick(options, prior, kind, other, tick)


def colleague_memory(row, other):
    echoes = {
        "scent": ("You recognise the first bundle by scent alone. {cat} lets you name it.",
                  "When the apprentices leave camp, {cat} makes room for you by the entrance to watch them go."),
        "listening": ("{cat} walks backwards down a slope. You nearly ask if their paw hurts before you see the glint in their eye.",
                      "“Who else was there?” You hear yourself asking the question just as {cat} taught you."),
        "night_call": ("Half asleep, you reach straight for the cobwebs. {cat} hears you purring.",
                       "This time when {cat} calls for you, you ask what to bring before you get to your paws."),
        "uncertain": ("You remember to turn the leaves over before {cat} can remind you.",
                      "You count your bundles twice. You’re still thinking about the herbs {cat} left behind."),
        "answer": ("{cat} has the herbs sorted before you think to ask.",
                   "You stop yourself halfway through an answer. {cat} finishes it for you."),
        "welcome": ("You catch {cat} peering under the bracken. “Your turn to be the kit again?”",
                    "{cat} pauses in the doorway. “I think I can tell which smell you meant.”"),
        "damp": ("{cat} shows you a pile of moss, dry all the way through.",
                 "As soon as you reach for the moss, {cat} lifts the top layer for you to check."),
        "interrupt": ("“Wait!” This time {cat} really has spotted something. You nearly stepped on a thorn.",
                      "A paw taps your shoulder. {cat} points to a bundle you’ve knocked loose."),
        "stores": ("{cat} leaves a space beside your bundles on the dry ledge.",
                   "You and {cat} pick up the same argument about where to keep the oldest herbs."),
        "watch": ("“Your turn to sleep,” {cat} tells you, settling down to listen for calls.",
                  "You notice that {cat} has wedged moss behind the squeaky twig."),
        "meal": ("You go looking for {cat} at mealtime. You could get used to eating together.",
                 "“And how are you?” {cat} asks before you can say a word about the patients."),
        "dream": ("You find yourself sniffing the air for rain, remembering what {cat} dreamed.",
                  "“Nothing last night,” {cat} says. It takes a moment to remember the dream you talked about."),
    }
    pair = echoes.get(row.get("topic"))
    return pair[row["choice"]].replace("{cat}", str(other.name)) if pair else ""


def returning(prior, patient, symptoms, group, tick):
    if not prior:
        return None
    row = prior[-1]
    if (row["kind"] == "patient" and row["other"] == patient.ID and row["group"] == group
            and row["tick"] == tick - 1 and any(
                s["name"] == row.get("condition") and s["onset"] == row.get("onset") for s in symptoms)):
        return row


def patient_scene(patient, actor, symptoms, prior, group, tick):
    name = str(patient.name)
    last = returning(prior, patient, symptoms, group, tick)
    if last and last.get("topic") == "scratching":
        if last["choice"] == 0:
            return ("ending", f"“You stopped just as the fox put its nose in the hole!” {name} protests. “I was still listening.”",
                    ("Finish the story", f"You let the mouse bite the fox’s nose. {name} squeals with delight, then asks you to tell it all over again."),
                    ("Let them finish", f"By the time {name} is done, the mouse has chased three foxes out of camp. You ask what it did with the fourth."))
        return ("leaf", f"{name} has tucked the dry leaf you found into the moss. “Listen. I can make it sound like a mouse.”",
                ("Play along", f"You pounce on the wrong side of the nest. {name} gives a very convincing squeak."),
                ("Try a new sound", f"You brush the leaf against the den wall. “Rain!” {name} guesses. “Do thunder next.”"))
    if last and last.get("topic") == "visitors":
        if last["choice"] == 0:
            return ("screen", f"You hear a soft call from behind the bracken you put up for {name}. “Could you leave a little gap? I miss seeing who comes in.”",
                    ("Open a little window", f"You part two fronds. {name} peers through. “Perfect. I can see the clearing and nobody can see my whiskers.”"),
                    ("Offer a different nest", f"You show {name} the view from the other side of the den. “I’ll stay here. Just take that tall bit down.”"))
        return ("visitor", f"“You asked who I wanted to see,” {name} says. “What if I want company but I can’t bear another question about how I feel?”",
                ("Agree on a signal", f"“Touch your ear when you’ve had enough. I’ll find a reason to send them off.” {name} tries it on you. You take the hint."),
                ("Practise saying it", f"“Tell me something about your day,” {name} tries. “Anything. Even what you had for breakfast.” You give a long account of a very small vole."))
    if last and last.get("topic") == "confidence":
        if last["choice"] == 0:
            return ("confidence_kept", f"“Nobody’s asked me about being afraid,” {name} says when you’re alone again. “You really did keep it to yourself.”",
                    ("Listen a little longer", f"You settle down. {name} tells you about a dream in which the others run ahead and never look back."),
                    ("Ask what would help", f"“Tell me what’s changed since yesterday,” {name} says. “Even if it’s only a little.” You go over it together."))
        return ("rehearsal", f"“I’ve been trying out those words,” {name} tells you. “They sound all right until I imagine someone answering.”",
                ("Play the listener", f"You let {name} start again three times. On the fourth try, they look you in the eye."),
                ("Offer to go along", f"“Would it help if I stood beside you?” {name} nods. “Only if you promise to let me speak first.”"))
    if last and last.get("topic") == "duties":
        detail = ("“I thought of one more thing I miss,”" if last["choice"] == 0 else
                  "“You said there’d be work left for me,”")
        return ("help", f"{detail} {name} says. “Is there anything I can do from here?”",
                ("Ask for their ears", f"You ask {name} to listen for callers. “Someone’s here!” they announce a moment later. It’s a thrush."),
                ("Give them a puzzle", f"You ask how to keep the wind from lifting the edge of the den wall. {name} draws an answer in the earth with one claw."))

    def choose(*options):
        return pick(options, prior, "patient", patient, tick)

    if patient.moons < 6:
        return choose(
            ("scratching", f"{name} backs into the moss. “Will you stay until I fall asleep? Every time I close my eyes I hear something scratching.”",
             ("Stay by the nest", f"You begin a story about a mouse who fooled a fox. Halfway through, {name}’s paw goes limp against yours."),
             ("Find the noise", f"You track the sound to a dry leaf caught in the den wall. {name} insists on keeping it.")),
            ("kit", f"“Can I have my old moss back?” {name} noses through the bedding. “This one doesn’t smell like home.”",
             ("Make a familiar nest", f"You ask how the nest in the nursery is shaped. {name} supervises every pawful of moss until you get the hollow just right."),
             ("Ask about home", f"{name} explains exactly which cat snores loudest. You try to copy the noise and get a whisker in the nose for your trouble.")),
            ("stars", f"“If I can’t see the stars from here, how can they see me?” {name} is peering up at the roof.",
             ("Look for a gap", f"You lie down beside {name}. Between two twigs you find a speck of light just big enough for one star."),
             ("Ask who should visit", f"“A cat who knows lots of stories,” {name} decides. “You’ll do until one comes.”")))
    voice = temperament(patient)
    mood = disposition(patient, actor)
    condition = symptoms[0]["name"]
    special = []
    if condition in ("fleas", "ticks", "ear mites"):
        special.append(("itch", f"{name} flattens an ear. “If one more cat asks why I keep scratching, I’ll tell them I caught it from them.”",
                        ("Share a joke", f"“Start with me,” you suggest. {name} buries their nose in the moss to muffle a purr."),
                        ("Offer clean bedding", f"You help {name} pull the bedding loose. For once you talk about something other than itching.")))
    elif "cough" in condition:
        special.append(("cough", f"{name} stops halfway through a sentence to cough. “I hate it when everyone stops talking to listen.”",
                        ("Pick up the story", f"“You’d just got to the part about the squirrel.” {name} manages a grateful nod before carrying on."),
                        ("Take a quiet break", f"You sit with {name} until they’re ready. This time you let them break the silence.")))
    elif condition == "recovering from birth":
        special.append(("nursery", f"“Every cat who comes in asks about the kits,” {name} murmurs. “I could have grown a second tail and nobody would know.”",
                        ("Ask about them", f"“All right. How are you?” {name} takes so long to answer that you settle down beside them to wait."),
                        ("Offer a moment alone", f"You keep watch at the entrance. When you glance back, {name} has finally closed their eyes.")))
    elif symptoms[0]["kind"] == "injury":
        special.append(("injury", f"“I know how I got hurt,” {name} mutters. “I wish I could stop going over it every time I shut my eyes.”",
                        ("Hear it out", f"You listen while {name} tells you what happened. This time they get to the part where they made it home."),
                        ("Listen for birds", f"“Listen. How many sparrows can you hear?” {name} counts three. By the time you hear the fourth, their breathing has steadied.")))
    if rank(patient) in ("apprentice", "medicine cat apprentice", "mediator apprentice"):
        special.append(("lessons", f"“What if the others finish their training before I do?” {name} asks. “They’ll all have their names.”",
                        ("Recall a hard lesson", f"You tell {name} how long it took you to tell two herbs apart. “Really? I thought you’d always known.”"),
                        ("Let them teach you", f"“Show me the last thing you learned.” {name} starts slowly, then corrects you twice before you can get a word in.")))
    if rank(patient) in ("warrior", "deputy", "leader", "medicine cat", "mediator"):
        special.append(("duties", f"{name} glances towards the clearing. “I can hear them dividing up my duties. Do they think I won’t be coming back?”",
                        ("Ask what they miss", f"{name} tells you about the little things they used to grumble about. Now they’d give anything to do them again."),
                        ("Reassure them", f"You remind {name} that the work will still be there once they’re fit. “More than enough of it,” they sigh.")))
    if mood in ("devoted", "close") or (getattr(getattr(patient, "relationships", {}).get(actor.ID), "trust", 0) > 25 and mood not in ("guarded", "hostile")):
        special.append(("confidence", f"{name} waits until the den empties. “I’m frightened I’ll never be as quick as I was. Please don’t tell everyone.”",
                        ("Listen in private", f"“It stays between us.” You sit with {name} while the rest comes out."),
                        ("Offer to speak together", f"“You decide who hears it,” you promise. {name} tries out the words with you first.")))
    if mood in ("hostile", "guarded"):
        special.append(("guarded", f"“Who sent you?” {name} asks as you approach. “Or do you want to hear me say you were right?”",
                        ("Give them room", f"“I came to see how you slept.” You step back. After a moment {name} admits, “Badly.”"),
                        ("Ask for a truce", f"“Can we leave our quarrel outside for a little while?” {name} considers. “Until I get out of this nest.”")))
    elif voice == "wry":
        special.append(("bored", f"{name} bats a tuft of moss at your paw. “That’s the third time I’ve caught that one. Much easier than hunting.”",
                        ("Let it escape", f"You flick the moss over your shoulder. {name} sighs. “There goes the best catch of the day.”"),
                        ("Ask for a lesson", f"{name} explains the finer points of stalking moss until you’re both shaking with laughter.")))
    return choose(*special,
        ("visitors", f"{name} catches your eye. “Everyone keeps peering in. Am I supposed to look better every time someone asks?”",
         ("Give them some peace", f"You draw a screen of bracken around the nest. {name} stretches out with a sigh."),
         ("Ask who can visit", f"You ask {name} whose company they’d welcome and agree to turn the others away for now.")),
        ("dawn", f"“I’ve learned which cats snore,” {name} whispers. “And which birds wake up first. Want to know how early?”",
         ("Trade a story", f"You and {name} swap stories about sleepless nights. Neither of you can decide whether the owl counts as the first bird up or the last to bed."),
         ("Ask what keeps them up", f"“It’s the waiting,” {name} says. “Every time I wake up I wonder if it’s morning yet.” You stay a while.")))
